#!/usr/bin/env python3
"""Measure deterministic NPZ preprocessing throughput without network or private data."""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import tempfile
import time
from pathlib import Path

import mne
import numpy as np
import scipy

from sleep_kit import __version__, preprocess
from sleep_kit.demo import demo_profile, write_demo_record
from sleep_kit.outputs import validate_output


def _measure(records: int, workers: int) -> tuple[float, int, int, bool]:
    with tempfile.TemporaryDirectory(prefix="sleepkit-benchmark-") as folder:
        root = Path(folder)
        input_root = root / "input"
        output_root = root / "output"
        input_root.mkdir()
        for index in range(1, records + 1):
            write_demo_record(input_root, f"DEMO{index:04d}")
        started = time.perf_counter()
        summary = preprocess(
            demo_profile(),
            input_root,
            output_root,
            workers=workers,
        )
        elapsed_seconds = time.perf_counter() - started
        validation = validate_output(output_root)
    return (
        elapsed_seconds,
        summary.processed_records,
        summary.total_epochs,
        summary.succeeded and validation.valid,
    )


def main(argv: list[str] | None = None) -> int:
    """Generate inputs, time preprocessing, validate outputs, and print JSON."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", type=int, default=8)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args(argv)
    if args.records < 1:
        parser.error("--records must be positive")
    if args.workers < 1:
        parser.error("--workers must be positive")
    if args.runs < 1:
        parser.error("--runs must be positive")
    measurements = [_measure(args.records, args.workers) for _ in range(args.runs)]
    samples = [measurement[0] for measurement in measurements]
    median_seconds = statistics.median(samples)
    processed_records = {measurement[1] for measurement in measurements}
    epoch_counts = {measurement[2] for measurement in measurements}
    valid = all(measurement[3] for measurement in measurements)
    if processed_records != {args.records} or len(epoch_counts) != 1:
        valid = False
    result = {
        "benchmark": "synthetic-npz-preprocessing",
        "records": args.records,
        "workers": args.workers,
        "runs": args.runs,
        "processed_records_per_run": min(processed_records),
        "epochs_per_run": min(epoch_counts),
        "samples_seconds": [round(value, 6) for value in samples],
        "median_seconds": round(median_seconds, 6),
        "median_records_per_second": round(args.records / median_seconds, 6),
        "valid": valid,
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "sleep_kit": __version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "mne": mne.__version__,
        },
        "scope": "generated NPZ input; excludes EDF decoding and input generation",
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
