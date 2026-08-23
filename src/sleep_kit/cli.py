"""Command-line interface for discovery, preprocessing, and validation."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from . import __version__
from .api import preprocess, scan
from .config import list_builtin_profiles, load_profile, profile_as_dict
from .demo import run_demo
from .errors import SleepKitError
from .outputs import atomic_jsonl, validate_output


def _parser(*, prog: str = "sleepkit-psg") -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Prepare PSG recordings and hypnograms as checked sleep-staging arrays.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    profiles = commands.add_parser("profiles", help="list built-in dataset profiles")
    profiles.add_argument("--json", action="store_true", help="emit machine-readable JSON")

    show = commands.add_parser("show-profile", help="print a validated profile as JSON")
    show.add_argument("profile", help="built-in profile name or YAML path")

    demo = commands.add_parser(
        "demo", help="run a deterministic synthetic PSG example without network access"
    )
    demo.add_argument("--output", required=True, type=Path, help="dedicated empty output directory")

    scan_parser = commands.add_parser(
        "scan", help="discover and pair source files without reading signals"
    )
    scan_parser.add_argument("--profile", required=True, help="built-in profile name or YAML path")
    scan_parser.add_argument("--input-root", required=True, type=Path, help="signal search root")
    scan_parser.add_argument("--annotation-root", type=Path, help="optional annotation search root")
    scan_parser.add_argument(
        "--write-manifest", type=Path, help="write paired relative paths as JSONL"
    )
    scan_parser.add_argument("--details", action="store_true", help="include every unmatched path")
    scan_parser.add_argument(
        "--require-complete-pairing",
        action="store_true",
        help="exit 1 when any signal or annotation is unmatched",
    )

    process = commands.add_parser("preprocess", help="run the preprocessing pipeline")
    process.add_argument("--profile", required=True, help="built-in profile name or YAML path")
    process.add_argument("--input-root", required=True, type=Path, help="signal search root")
    process.add_argument("--annotation-root", type=Path, help="optional annotation search root")
    process.add_argument(
        "--output-root", required=True, type=Path, help="dedicated output directory"
    )
    process.add_argument(
        "--workers", type=int, default=1, help="record worker processes (default: 1)"
    )
    process.add_argument("--limit", type=int, help="process the first N records after ID sorting")
    process.add_argument(
        "--overwrite", action="store_true", help="reprocess completed records under this contract"
    )
    process.add_argument(
        "--fail-fast", action="store_true", help="stop after the first failure; requires one worker"
    )
    process.add_argument(
        "--output-format",
        choices=("npz", "legacy", "both"),
        default="npz",
        help="artifact layout (default: npz)",
    )
    process.add_argument("--sequence-length", type=int, help="epochs per model sequence")
    process.add_argument("--target-sfreq", type=float, help="target sampling frequency in hertz")
    process.add_argument(
        "--normalization",
        choices=("none", "recording_zscore", "epoch_zscore"),
        help="explicit signal normalization override",
    )
    process.add_argument(
        "--channels", nargs="+", default=None, help="canonical channels in desired output order"
    )
    process.add_argument(
        "--hash-ids", action="store_true", help="pseudonymize record and subject IDs"
    )
    process.add_argument(
        "--require-complete-pairing",
        action="store_true",
        help="reject any unmatched signal or annotation",
    )
    process.add_argument(
        "--id-salt-file",
        type=Path,
        help="secret salt file required by --hash-ids; never copied to output",
    )
    process.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        default="INFO",
        help="progress logging threshold (default: INFO)",
    )
    process.add_argument(
        "--log-file",
        type=Path,
        help="append logs to a file outside output-root in addition to stderr",
    )

    validate = commands.add_parser("validate", help="validate generated record artifacts")
    validate.add_argument("--output-root", required=True, type=Path)
    return parser


@contextmanager
def _configured_logging(level: str, log_file: Path | None) -> Iterator[None]:
    """Configure package logging for one CLI call and restore prior state."""

    logger = logging.getLogger("sleep_kit")
    previous_level = logger.level
    previous_propagate = logger.propagate
    previous_disabled = logger.disabled
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    try:
        if log_file is not None:
            log_file = log_file.expanduser().resolve()
            log_file.parent.mkdir(parents=True, exist_ok=True)
            handlers.append(logging.FileHandler(log_file, mode="a", encoding="utf-8"))
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        for handler in handlers:
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        logger.setLevel(getattr(logging, level))
        logger.propagate = False
        logger.disabled = False
        yield
    finally:
        for handler in handlers:
            logger.removeHandler(handler)
            handler.close()
        logger.setLevel(previous_level)
        logger.propagate = previous_propagate
        logger.disabled = previous_disabled


def _scan(args: argparse.Namespace) -> int:
    profile = load_profile(args.profile)
    report = scan(profile, args.input_root, args.annotation_root)
    result = report.as_dict()
    result.update({"profile": profile.name, "validation_status": profile.validation_status})
    if args.details:
        result["unmatched_signal_paths"] = report.unmatched_signals
        result["unmatched_annotation_paths"] = report.unmatched_annotations
    if args.write_manifest:
        signal_root = args.input_root.expanduser().resolve()
        annotation_root = (
            signal_root
            if args.annotation_root is None
            else args.annotation_root.expanduser().resolve()
        )
        rows = [
            {
                "record_id": record.record_id,
                "subject_id": record.subject_id,
                "signal": record.signal_path.relative_to(signal_root).as_posix(),
                "annotation": None
                if record.annotation_path is None
                else record.annotation_path.relative_to(annotation_root).as_posix(),
            }
            for record in report.records
        ]
        atomic_jsonl(args.write_manifest, rows)
        result["manifest"] = str(args.write_manifest)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    incomplete = report.unmatched_signals or report.unmatched_annotations
    return 1 if args.require_complete_pairing and incomplete else 0


def main(argv: list[str] | None = None, *, prog: str = "sleepkit-psg") -> int:
    """Run the CLI and return a process-compatible exit status.

    Exit codes are ``0`` for success, ``1`` for completed runs with data or
    validation failures, and ``2`` for invocation/configuration errors.
    """

    parser = _parser(prog=prog)
    args = parser.parse_args(argv)
    try:
        if args.command == "profiles":
            names = list_builtin_profiles()
            if args.json:
                rows = [
                    {
                        "name": name,
                        "display_name": load_profile(name).display_name,
                        "validation_status": load_profile(name).validation_status,
                    }
                    for name in names
                ]
                print(json.dumps(rows, ensure_ascii=False, indent=2))
            else:
                for name in names:
                    profile = load_profile(name)
                    print(f"{name}\t{profile.validation_status}\t{profile.display_name}")
            return 0
        if args.command == "show-profile":
            print(
                json.dumps(
                    profile_as_dict(load_profile(args.profile)), ensure_ascii=False, indent=2
                )
            )
            return 0
        if args.command == "demo":
            summary, validation = run_demo(args.output)
            demo_result = {
                "output": str(args.output),
                "processed_records": summary.processed_records,
                "total_epochs": summary.total_epochs,
                "total_sequences": summary.total_sequences,
                "valid": validation.valid,
            }
            print(json.dumps(demo_result, ensure_ascii=False, indent=2, sort_keys=True))
            return 0 if summary.succeeded and validation.valid else 1
        if args.command == "scan":
            return _scan(args)
        if args.command == "preprocess":
            salt = None
            if args.hash_ids:
                if args.id_salt_file is None:
                    parser.error("--hash-ids requires --id-salt-file")
                salt = args.id_salt_file.read_bytes().strip()
                if not salt:
                    parser.error("--id-salt-file is empty")
            if args.log_file is not None:
                log_path = args.log_file.expanduser().resolve()
                output_path = args.output_root.expanduser().resolve()
                if log_path == output_path or log_path.is_relative_to(output_path):
                    parser.error("--log-file must be outside --output-root")
            with _configured_logging(args.log_level, args.log_file):
                summary = preprocess(
                    args.profile,
                    args.input_root,
                    args.output_root,
                    annotation_root=args.annotation_root,
                    channels=args.channels,
                    target_sfreq=args.target_sfreq,
                    normalization=args.normalization,
                    sequence_length=args.sequence_length,
                    output_format=args.output_format,
                    workers=args.workers,
                    limit=args.limit,
                    overwrite=args.overwrite,
                    fail_fast=args.fail_fast,
                    hash_ids=args.hash_ids,
                    hash_salt=salt,
                    require_complete_pairing=args.require_complete_pairing,
                )
            print(json.dumps(summary.as_dict(), ensure_ascii=False, indent=2, sort_keys=True))
            return 0 if summary.succeeded else 1
        if args.command == "validate":
            validation_report = validate_output(args.output_root)
            print(
                json.dumps(
                    validation_report.as_dict(), ensure_ascii=False, indent=2, sort_keys=True
                )
            )
            return 0 if validation_report.valid else 1
    except (SleepKitError, OSError) as exc:
        print(f"{prog}: error: {exc}", file=sys.stderr)
        return 2
    parser.error(f"Unsupported command: {args.command}")
    return 2
