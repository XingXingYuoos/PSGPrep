"""Atomic artifact writing and contract validation."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, BinaryIO, cast

import numpy as np

from .errors import OutputValidationError
from .models import ProcessedRecord, ValidationReport


def safe_identifier(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._-") or "record"
    if cleaned != value:
        cleaned = f"{cleaned}-{hashlib.sha1(value.encode('utf-8')).hexdigest()[:8]}"
    return cleaned


def _atomic_replace(path: Path, writer: Callable[[BinaryIO], object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w+b",
            prefix=f".{path.name}.",
            suffix=".tmp",
            dir=path.parent,
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            writer(cast(BinaryIO, handle))
            handle.flush()
            os.fsync(handle.fileno())
        assert temporary is not None
        os.replace(temporary, path)
    except Exception:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        raise


def atomic_json(path: Path, value: Any) -> None:
    payload = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode(
        "utf-8"
    )
    _atomic_replace(path, lambda handle: handle.write(payload))


def atomic_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    payload = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
        for row in rows
    ).encode("utf-8")
    _atomic_replace(path, lambda handle: handle.write(payload))


def _atomic_npy(path: Path, array: np.ndarray) -> None:
    _atomic_replace(path, lambda handle: np.save(handle, array, allow_pickle=False))


def write_record_npz(
    path: Path,
    record: ProcessedRecord,
    record_id: str,
    subject_id: str,
    redact_sources: bool = False,
) -> None:
    metadata = {
        "schema_version": 1,
        "record_id": record_id,
        "subject_id": subject_id,
        "sfreq": record.sfreq,
        "epoch_seconds": record.epoch_seconds,
        "channels": list(record.channels),
        "channel_kinds": list(record.channel_kinds),
        "channel_mapping": [
            {
                "name": match.name,
                "kind": match.kind,
                "source": None if redact_sources else match.source,
                "reference": None if redact_sources else match.reference,
                "operation": match.operation,
            }
            for match in record.channel_matches
        ],
        "qc": record.qc,
    }

    def writer(handle: BinaryIO) -> None:
        np.savez_compressed(
            handle,
            x=record.x,
            y=record.y,
            channels=np.asarray(record.channels),
            channel_kinds=np.asarray(record.channel_kinds),
            sfreq=np.asarray(record.sfreq, dtype=np.float64),
            epoch_seconds=np.asarray(record.epoch_seconds, dtype=np.float64),
            metadata_json=np.asarray(json.dumps(metadata, sort_keys=True)),
        )

    _atomic_replace(path, writer)


def sequence_arrays(
    record: ProcessedRecord, sequence_length: int, drop_unknown: bool, unknown_stage: int = 5
) -> tuple[np.ndarray, np.ndarray]:
    count = len(record.y) // sequence_length
    if count == 0:
        return (
            np.empty((0, sequence_length, *record.x.shape[1:]), dtype=np.float32),
            np.empty((0, sequence_length), dtype=np.int8),
        )
    x: np.ndarray = record.x[: count * sequence_length].reshape(
        count, sequence_length, *record.x.shape[1:]
    )
    y: np.ndarray = record.y[: count * sequence_length].reshape(count, sequence_length)
    if drop_unknown:
        keep = np.all(y != unknown_stage, axis=1)
        x, y = x[keep], y[keep]
    return x, y


def write_sequence_npz(
    path: Path,
    record: ProcessedRecord,
    sequence_length: int,
    drop_unknown: bool,
) -> int:
    x, y = sequence_arrays(record, sequence_length, drop_unknown)

    def writer(handle: BinaryIO) -> None:
        np.savez_compressed(
            handle,
            x=x,
            y=y,
            channels=np.asarray(record.channels),
            sfreq=np.asarray(record.sfreq, dtype=np.float64),
            epoch_seconds=np.asarray(record.epoch_seconds, dtype=np.float64),
            sequence_length=np.asarray(sequence_length, dtype=np.int64),
        )

    _atomic_replace(path, writer)
    return int(len(y))


def write_legacy_npy(
    root: Path,
    record: ProcessedRecord,
    record_id: str,
    subject_id: str,
    sequence_length: int,
    drop_unknown: bool,
) -> int:
    x, y = sequence_arrays(record, sequence_length, drop_unknown)
    record_safe = safe_identifier(record_id)
    subject_safe = safe_identifier(subject_id)
    sequence_dir = root / "legacy" / "seq" / subject_safe
    label_dir = root / "legacy" / "label" / subject_safe
    expected_sequences: set[Path] = set()
    expected_labels: set[Path] = set()
    for index, (sequence, labels) in enumerate(zip(x, y, strict=True)):
        stem = f"{record_safe}-{index:04d}"
        sequence_path = sequence_dir / f"{stem}-seq.npy"
        label_path = label_dir / f"{stem}-label.npy"
        _atomic_npy(sequence_path, sequence)
        _atomic_npy(
            label_path,
            labels.astype(np.int64, copy=False),
        )
        expected_sequences.add(sequence_path)
        expected_labels.add(label_path)
    for stale in sequence_dir.glob(f"{record_safe}-*-seq.npy"):
        if stale not in expected_sequences:
            stale.unlink()
    for stale in label_dir.glob(f"{record_safe}-*-label.npy"):
        if stale not in expected_labels:
            stale.unlink()
    return int(len(y))


def validate_output(root: str | Path) -> ValidationReport:
    """Validate generated arrays without loading pickled Python objects.

    Args:
        root: Output directory produced by :func:`sleep_kit.preprocess`.

    Returns:
        A typed report containing artifact counts and every validation error.
        Invalid data is reported rather than raised so batch validation can show
        all affected files in one invocation.
    """

    root = Path(root).expanduser().resolve()
    record_files = sorted((root / "records").glob("*.npz"))
    errors: list[str] = []
    total_epochs = 0
    for path in record_files:
        try:
            with np.load(path, allow_pickle=False) as archive:
                x = archive["x"]
                y = archive["y"]
                channels = archive["channels"]
                channel_kinds = archive["channel_kinds"]
                sfreq = float(archive["sfreq"].item())
                epoch_seconds = float(archive["epoch_seconds"].item())
                if x.ndim != 3:
                    raise OutputValidationError(
                        f"x shape must be [epochs, channels, samples], got {x.shape}"
                    )
                if y.ndim != 1 or len(x) != len(y):
                    raise OutputValidationError(f"x/y epoch mismatch: {x.shape}, {y.shape}")
                if x.shape[1] != len(channels):
                    raise OutputValidationError("channel metadata does not match x")
                if len(channel_kinds) != len(channels):
                    raise OutputValidationError("channel kind metadata does not match channels")
                if x.dtype != np.float32:
                    raise OutputValidationError(f"x dtype is {x.dtype}, expected float32")
                if y.dtype != np.int8:
                    raise OutputValidationError(f"y dtype is {y.dtype}, expected int8")
                if not np.isfinite(x).all():
                    raise OutputValidationError("x contains NaN or infinite values")
                if not np.isin(y, np.arange(6)).all():
                    raise OutputValidationError("y contains labels outside 0..5")
                if sfreq <= 0 or epoch_seconds <= 0:
                    raise OutputValidationError("sampling rate and epoch duration must be positive")
                if x.shape[2] != int(round(sfreq * epoch_seconds)):
                    raise OutputValidationError("sample count does not match sfreq * epoch_seconds")
                json.loads(str(archive["metadata_json"].item()))
                total_epochs += len(y)
        except Exception as exc:
            errors.append(f"{path.name}: {exc}")
    sequence_files = sorted((root / "sequences").glob("*.npz"))
    total_sequences = 0
    for path in sequence_files:
        try:
            with np.load(path, allow_pickle=False) as archive:
                x = archive["x"]
                y = archive["y"]
                channels = archive["channels"]
                sequence_length = int(archive["sequence_length"].item())
                if x.ndim != 4 or y.ndim != 2:
                    raise OutputValidationError(
                        f"sequence x/y ranks must be 4/2, got {x.shape}, {y.shape}"
                    )
                if x.shape[:2] != y.shape or x.shape[2] != len(channels):
                    raise OutputValidationError("sequence shape metadata mismatch")
                if x.dtype != np.float32 or not np.isfinite(x).all():
                    raise OutputValidationError("sequence x must be finite float32")
                if y.dtype != np.int8:
                    raise OutputValidationError("sequence y must be int8")
                if not np.isin(y, np.arange(6)).all():
                    raise OutputValidationError("sequence y contains labels outside 0..5")
                if x.shape[1] != sequence_length:
                    raise OutputValidationError("sequence_length metadata does not match x")
                total_sequences += len(y)
        except Exception as exc:
            errors.append(f"{path.name}: {exc}")

    legacy_sequences = sorted((root / "legacy" / "seq").glob("**/*-seq.npy"))
    legacy_labels = sorted((root / "legacy" / "label").glob("**/*-label.npy"))
    if len(legacy_sequences) != len(legacy_labels):
        errors.append(
            f"legacy sequence/label file count mismatch: "
            f"{len(legacy_sequences)} vs {len(legacy_labels)}"
        )
    sequence_keys = {
        path.relative_to(root / "legacy" / "seq").as_posix().removesuffix("-seq.npy")
        for path in legacy_sequences
    }
    label_keys = {
        path.relative_to(root / "legacy" / "label").as_posix().removesuffix("-label.npy")
        for path in legacy_labels
    }
    if sequence_keys != label_keys:
        errors.append("legacy sequence and label filenames do not form identical pairs")
    for sequence_path, label_path in zip(legacy_sequences, legacy_labels, strict=False):
        try:
            sequence = np.load(sequence_path, allow_pickle=False)
            labels = np.load(label_path, allow_pickle=False)
            if sequence.ndim != 3 or labels.ndim != 1 or len(sequence) != len(labels):
                raise OutputValidationError(
                    f"invalid legacy shapes: {sequence.shape}, {labels.shape}"
                )
            if sequence.dtype != np.float32 or not np.isfinite(sequence).all():
                raise OutputValidationError("legacy sequence must be finite float32")
            if labels.dtype != np.int64 or not np.isin(labels, np.arange(6)).all():
                raise OutputValidationError("legacy labels must be int64 in 0..5")
        except Exception as exc:
            errors.append(f"{sequence_path.name}: {exc}")
    if not record_files and not legacy_sequences:
        errors.append("no record NPZ or legacy NPY artifacts were found")
    return ValidationReport(
        valid=not errors,
        record_files=len(record_files),
        total_epochs=int(total_epochs),
        sequence_files=len(sequence_files),
        total_sequences=int(total_sequences),
        legacy_sequence_files=len(legacy_sequences),
        errors=tuple(errors),
    )
