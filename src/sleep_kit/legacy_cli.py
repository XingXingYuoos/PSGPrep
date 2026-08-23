"""Deprecated SleepKit PSG 1.x command-line compatibility."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .api import fast_preprocess
from .errors import SleepKitError


def main(argv: list[str] | None = None) -> int:
    """Translate the 1.x ``sleepkit-process`` arguments to the 2.x pipeline."""

    parser = argparse.ArgumentParser(
        prog="sleepkit-process",
        description="Deprecated compatibility command; prefer 'sleepkit-psg preprocess'.",
    )
    parser.add_argument("--dataset", required=True, help="built-in dataset profile name")
    parser.add_argument("--data-root", required=True, type=Path, help="signal search root")
    parser.add_argument("--annotation-root", type=Path, help="optional annotation search root")
    parser.add_argument("--out-root", required=True, type=Path, help="parent output directory")
    parser.add_argument("--channels", nargs="+", help="canonical channels in output order")
    parser.add_argument("--fs", type=float, default=100.0, help="target sample rate")
    parser.add_argument("--seq-len", type=int, default=20, help="epochs per sequence")
    parser.add_argument("--max-subjects", type=int, help="deterministic record limit")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    try:
        summary = fast_preprocess(
            args.dataset,
            args.data_root,
            args.out_root,
            channels=args.channels,
            fs=args.fs,
            seq_len=args.seq_len,
            overwrite=args.overwrite,
            max_subjects=args.max_subjects,
            annotation_root=args.annotation_root,
        )
    except (SleepKitError, OSError) as exc:
        print(f"sleepkit-process: error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary.as_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if summary.succeeded else 1
