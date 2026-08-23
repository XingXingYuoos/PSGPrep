#!/usr/bin/env python3
"""Run a self-contained SleepKit PSG preprocessing example."""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

import numpy as np

from sleep_kit import preprocess, validate_output

PROFILE = Path(__file__).with_name("custom_dataset.yaml")


def _write_example(root: Path) -> None:
    sfreq = 100.0
    labels = [0, 1, 2, 3, 4] * 4
    seconds = len(labels) * 30
    time = np.arange(int(seconds * sfreq), dtype=np.float64) / sfreq
    data = np.stack(
        [
            25.0 * np.sin(2.0 * np.pi * 8.0 * time),
            10.0 * np.sin(2.0 * np.pi * 1.0 * time),
        ]
    ).astype(np.float32)
    np.savez_compressed(
        root / "DEMO01.npz",
        data=data,
        channels=np.asarray(["EEG-C4-M1", "EOG-E1-M2"]),
        sfreq=np.asarray(sfreq),
        unit=np.asarray("uV"),
    )
    (root / "DEMO01.stages.txt").write_text(
        "\n".join(str(label) for label in labels) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    """Generate one synthetic record, preprocess it, and validate the output."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="empty output directory")
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="sleepkit-synthetic-input-") as folder:
        input_root = Path(folder)
        _write_example(input_root)
        summary = preprocess(PROFILE, input_root, args.output)
    validation = validate_output(args.output)
    print(
        json.dumps(
            {"summary": summary.as_dict(), "validation": validation.as_dict()},
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if summary.succeeded and validation.valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
