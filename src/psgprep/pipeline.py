"""Dataset-level orchestration with resumable, per-record failure isolation."""

from __future__ import annotations

import hashlib
import hmac
import json
import platform
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .annotations import read_annotation
from .config import profile_digest
from .discovery import discover_records
from .errors import ConfigurationError, PairingError
from .io import load_signal
from .models import DatasetProfile, RecordPair, RunOptions
from .outputs import (
    atomic_json,
    atomic_jsonl,
    safe_identifier,
    write_legacy_npy,
    write_record_npz,
    write_sequence_npz,
)
from .preprocessing import preprocess_record


def pseudonymize(value: str, salt: bytes) -> str:
    return hmac.new(salt, value.encode("utf-8"), hashlib.sha256).hexdigest()[:20]


def _relative(path: Path | None, root: Path) -> str | None:
    if path is None:
        return None
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.name


def _process_one(
    pair: RecordPair,
    profile: DatasetProfile,
    output_root: Path,
    signal_root: Path,
    annotation_root: Path,
    options: RunOptions,
) -> dict[str, Any]:
    output_record_id = pair.record_id
    output_subject_id = pair.subject_id
    if options.hash_ids:
        if not options.hash_salt:
            raise ConfigurationError("hash_ids requires a non-empty hash_salt")
        output_record_id = pseudonymize(f"record:{profile.name}:{pair.record_id}", options.hash_salt)
        output_subject_id = pseudonymize(f"subject:{profile.name}:{pair.subject_id}", options.hash_salt)

    safe_record = safe_identifier(output_record_id)
    completion_path = output_root / "completion" / f"{safe_record}.json"
    record_path = output_root / "records" / f"{safe_record}.npz"
    sequence_path = output_root / "sequences" / f"{safe_record}.npz"
    if completion_path.is_file() and not options.overwrite:
        try:
            existing = json.loads(completion_path.read_text(encoding="utf-8"))
            existing["status"] = "skipped_existing"
            existing["output_completion"] = completion_path.relative_to(
                output_root
            ).as_posix()
            return existing
        except (OSError, json.JSONDecodeError, TypeError):
            # An invalid marker cannot prove completion; rebuild atomically.
            pass

    source_signal = None if options.hash_ids else _relative(pair.signal_path, signal_root)
    source_annotation = (
        None if options.hash_ids else _relative(pair.annotation_path, annotation_root)
    )
    try:
        signal = load_signal(pair.signal_path, profile.signal, profile.channels)
        annotation = (
            None
            if pair.annotation_path is None
            else read_annotation(pair.annotation_path, profile.annotation, signal.start_time)
        )
        processing = profile.processing
        if options.normalization is not None:
            processing = replace(processing, normalization=options.normalization)
        processed = preprocess_record(signal, annotation, processing)
        sequence_length = options.sequence_length or processing.sequence_length
        n_sequences = 0
        output_record: str | None = None
        output_sequences: str | None = None
        if options.output_format in {"npz", "both"}:
            write_record_npz(
                record_path,
                processed,
                output_record_id,
                output_subject_id,
                redact_sources=options.hash_ids,
            )
            n_sequences = write_sequence_npz(
                sequence_path,
                processed,
                sequence_length,
                processing.drop_unknown_sequences,
            )
            output_record = record_path.relative_to(output_root).as_posix()
            output_sequences = sequence_path.relative_to(output_root).as_posix()
        if options.output_format in {"legacy", "both"}:
            legacy_count = write_legacy_npy(
                output_root,
                processed,
                output_record_id,
                output_subject_id,
                sequence_length,
                processing.drop_unknown_sequences,
            )
            n_sequences = max(n_sequences, legacy_count)

        channel_mapping = {
            match.name: {
                "source": match.source,
                "reference": match.reference,
                "operation": match.operation,
            }
            for match in processed.channel_matches
        }
        if options.hash_ids:
            # Raw channel labels are not identifiers in public PSGs, but private sites
            # may encode identifiers in labels. Keep the pseudonymized manifest minimal.
            channel_mapping = {
                key: {"source": None, "reference": None, "operation": value["operation"]}
                for key, value in channel_mapping.items()
            }
        result = {
            "schema_version": 1,
            "dataset": profile.name,
            "record_id": output_record_id,
            "subject_id": output_subject_id,
            "status": "processed",
            "source_signal": source_signal,
            "source_annotation": source_annotation,
            "output_record": output_record,
            "output_sequences": output_sequences,
            "n_epochs": int(len(processed.y)),
            "n_sequences": int(n_sequences),
            "shape": list(processed.x.shape),
            "channels": list(processed.channels),
            "channel_mapping": channel_mapping,
            "sfreq": processed.sfreq,
            "epoch_seconds": processed.epoch_seconds,
            "qc": processed.qc,
        }
        atomic_json(completion_path, result)
        result["output_completion"] = completion_path.relative_to(output_root).as_posix()
        return result
    except Exception as exc:
        error_message = str(exc)
        if options.hash_ids:
            error_message = "Details redacted because identifier hashing is enabled"
        return {
            "schema_version": 1,
            "dataset": profile.name,
            "record_id": output_record_id,
            "subject_id": output_subject_id,
            "status": "failed",
            "source_signal": source_signal,
            "source_annotation": source_annotation,
            "error_type": type(exc).__name__,
            "error": error_message,
        }


def run_pipeline(
    profile: DatasetProfile,
    signal_root: str | Path,
    output_root: str | Path,
    annotation_root: str | Path | None = None,
    options: RunOptions | None = None,
) -> dict[str, Any]:
    options = options or RunOptions()
    if options.workers < 1:
        raise ConfigurationError("workers must be at least 1")
    if options.limit is not None and options.limit < 1:
        raise ConfigurationError("limit must be positive")
    if options.output_format not in {"npz", "legacy", "both"}:
        raise ConfigurationError("output_format must be npz, legacy, or both")
    if options.hash_ids and not options.hash_salt:
        raise ConfigurationError("--hash-ids requires --id-salt-file")

    if options.selected_channels:
        selected = set(options.selected_channels)
        available = {channel.name for channel in profile.channels}
        unknown = selected - available
        if unknown:
            raise ConfigurationError(
                f"Unknown selected channels {sorted(unknown)}; available={sorted(available)}"
            )
        profile = replace(
            profile,
            channels=tuple(channel for channel in profile.channels if channel.name in selected),
        )

    signal_root = Path(signal_root).expanduser().resolve()
    annotation_root = (
        signal_root
        if annotation_root is None
        else Path(annotation_root).expanduser().resolve()
    )
    output_root = Path(output_root).expanduser().resolve()
    for source_root, label in (
        (signal_root, "signal"),
        (annotation_root, "annotation"),
    ):
        if output_root == source_root or output_root.is_relative_to(source_root):
            raise ConfigurationError(
                f"output_root cannot be the {label} root or a directory inside it"
            )
    output_root.mkdir(parents=True, exist_ok=True)

    contract = {
        "tool_version": __version__,
        "profile_digest_sha256": profile_digest(profile),
        "output_format": options.output_format,
        "sequence_length": options.sequence_length or profile.processing.sequence_length,
        "normalization": options.normalization or profile.processing.normalization,
        "selected_channels": list(options.selected_channels),
        "hash_ids": options.hash_ids,
        "id_salt_fingerprint_sha256": None
        if not options.hash_ids or options.hash_salt is None
        else hashlib.sha256(options.hash_salt).hexdigest(),
    }
    run_contract_sha256 = hashlib.sha256(
        json.dumps(contract, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    provenance_path = output_root / "provenance.json"
    if provenance_path.is_file():
        try:
            existing_provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ConfigurationError(f"Existing provenance.json is invalid: {exc}") from exc
        if existing_provenance.get("run_contract_sha256") != run_contract_sha256:
            raise ConfigurationError(
                "output_root already belongs to a different processing contract; "
                "use a new output directory"
            )

    discovery = discover_records(profile, signal_root, annotation_root)
    if options.require_complete_pairing and (
        discovery.unmatched_signals or discovery.unmatched_annotations
    ):
        raise PairingError(
            "Incomplete pairing: "
            f"{len(discovery.unmatched_signals)} unmatched signals and "
            f"{len(discovery.unmatched_annotations)} unmatched annotations"
        )
    records = discovery.records[: options.limit] if options.limit else discovery.records
    if not records:
        raise PairingError("No paired records are available for preprocessing")

    provenance = {
        "schema_version": 1,
        "tool": "psgprep",
        "tool_version": __version__,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "profile": profile.name,
        "profile_digest_sha256": profile_digest(profile),
        "run_contract_sha256": run_contract_sha256,
        "run_contract": contract,
        "profile_source": profile.source_path if str(profile.source_path).startswith("builtin:") else Path(str(profile.source_path)).name,
        "validation_status": profile.validation_status,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "options": {
            "workers": options.workers,
            "limit": options.limit,
            "overwrite": options.overwrite,
            "output_format": options.output_format,
            "sequence_length": options.sequence_length or profile.processing.sequence_length,
            "normalization": options.normalization or profile.processing.normalization,
            "selected_channels": list(options.selected_channels),
            "hash_ids": options.hash_ids,
            "require_complete_pairing": options.require_complete_pairing,
        },
    }
    atomic_json(provenance_path, provenance)

    results: list[dict[str, Any]] = []
    if options.workers == 1:
        for pair in records:
            result = _process_one(
                pair, profile, output_root, signal_root, annotation_root, options
            )
            results.append(result)
            if options.fail_fast and result["status"] == "failed":
                break
    else:
        with ProcessPoolExecutor(max_workers=options.workers) as executor:
            future_map = {
                executor.submit(
                    _process_one,
                    pair,
                    profile,
                    output_root,
                    signal_root,
                    annotation_root,
                    options,
                ): pair.record_id
                for pair in records
            }
            for future in as_completed(future_map):
                result = future.result()
                results.append(result)
                if options.fail_fast and result["status"] == "failed":
                    for pending in future_map:
                        pending.cancel()
                    break
    results.sort(key=lambda item: (item.get("record_id", ""), item["status"]))
    atomic_jsonl(output_root / "manifest.jsonl", results)
    failures = [result for result in results if result["status"] == "failed"]
    atomic_jsonl(output_root / "errors.jsonl", failures)
    summary = {
        "schema_version": 1,
        "dataset": profile.name,
        "validation_status": profile.validation_status,
        "discovered_signal_files": len(discovery.records) + len(discovery.unmatched_signals),
        "paired_records": len(discovery.records),
        "selected_records": len(records),
        "processed_records": sum(result["status"] == "processed" for result in results),
        "skipped_records": sum(result["status"] == "skipped_existing" for result in results),
        "failed_records": len(failures),
        "total_epochs": sum(int(result.get("n_epochs", 0)) for result in results),
        "total_sequences": sum(int(result.get("n_sequences", 0)) for result in results),
        "unmatched_signals": len(discovery.unmatched_signals),
        "unmatched_annotations": len(discovery.unmatched_annotations),
    }
    atomic_json(output_root / "summary.json", summary)
    return summary
