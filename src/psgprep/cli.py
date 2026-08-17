"""Command-line interface for scan, preprocess, and validation workflows."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .config import list_builtin_profiles, load_profile, profile_as_dict
from .discovery import discover_records
from .errors import PSGPrepError
from .models import RunOptions
from .outputs import atomic_jsonl, validate_output
from .pipeline import run_pipeline


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="psgprep",
        description="Config-driven, auditable PSG sleep-staging preprocessing.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    profiles = commands.add_parser("profiles", help="List built-in dataset profiles")
    profiles.add_argument("--json", action="store_true", help="Emit machine-readable JSON")

    show = commands.add_parser("show-profile", help="Print a validated profile as JSON")
    show.add_argument("profile", help="Built-in profile name or YAML path")

    scan = commands.add_parser("scan", help="Discover and pair source files without reading signals")
    scan.add_argument("--profile", required=True, help="Built-in profile name or YAML path")
    scan.add_argument("--input-root", required=True, type=Path)
    scan.add_argument("--annotation-root", type=Path)
    scan.add_argument("--write-manifest", type=Path)
    scan.add_argument("--details", action="store_true")
    scan.add_argument("--require-complete-pairing", action="store_true")

    preprocess = commands.add_parser("preprocess", help="Run the preprocessing pipeline")
    preprocess.add_argument("--profile", required=True, help="Built-in profile name or YAML path")
    preprocess.add_argument("--input-root", required=True, type=Path)
    preprocess.add_argument("--annotation-root", type=Path)
    preprocess.add_argument("--output-root", required=True, type=Path)
    preprocess.add_argument("--workers", type=int, default=1)
    preprocess.add_argument("--limit", type=int)
    preprocess.add_argument("--overwrite", action="store_true")
    preprocess.add_argument("--fail-fast", action="store_true")
    preprocess.add_argument("--output-format", choices=("npz", "legacy", "both"), default="npz")
    preprocess.add_argument("--sequence-length", type=int)
    preprocess.add_argument(
        "--normalization",
        choices=("none", "recording_zscore", "epoch_zscore"),
    )
    preprocess.add_argument("--channels", nargs="+", default=())
    preprocess.add_argument("--hash-ids", action="store_true")
    preprocess.add_argument("--require-complete-pairing", action="store_true")
    preprocess.add_argument(
        "--id-salt-file",
        type=Path,
        help="Secret salt file used only when --hash-ids is enabled; never copied to output.",
    )

    validate = commands.add_parser("validate", help="Validate generated record artifacts")
    validate.add_argument("--output-root", required=True, type=Path)
    return parser


def _scan(args: argparse.Namespace) -> int:
    profile = load_profile(args.profile)
    report = discover_records(profile, args.input_root, args.annotation_root)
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


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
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
            print(json.dumps(profile_as_dict(load_profile(args.profile)), ensure_ascii=False, indent=2))
            return 0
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
            options = RunOptions(
                workers=args.workers,
                limit=args.limit,
                overwrite=args.overwrite,
                output_format=args.output_format,
                sequence_length=args.sequence_length,
                normalization=args.normalization,
                selected_channels=tuple(args.channels),
                fail_fast=args.fail_fast,
                hash_ids=args.hash_ids,
                hash_salt=salt,
                require_complete_pairing=args.require_complete_pairing,
            )
            summary = run_pipeline(
                load_profile(args.profile),
                args.input_root,
                args.output_root,
                args.annotation_root,
                options,
            )
            print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
            return 1 if summary["failed_records"] else 0
        if args.command == "validate":
            result = validate_output(args.output_root)
            print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
            return 0 if result["valid"] else 1
    except (PSGPrepError, OSError) as exc:
        print(f"psgprep: error: {exc}", file=sys.stderr)
        return 2
    parser.error(f"Unsupported command: {args.command}")
    return 2
