#!/usr/bin/env python3
"""Load SleepKit PSG sequence NPZ files in bounded NumPy batches."""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterator
from pathlib import Path

import numpy as np


def iter_sequence_batches(
    output_root: str | Path, batch_size: int
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Yield model inputs and labels without loading the full dataset at once.

    Args:
        output_root: SleepKit PSG output directory containing ``sequences``.
        batch_size: Positive maximum number of sequences per yielded batch.

    Yields:
        ``x`` as ``float32 [batch, epoch, channel, sample]`` and ``y`` as
        ``int8 [batch, epoch]``.
    """

    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    sequence_root = Path(output_root).expanduser().resolve() / "sequences"
    paths = sorted(sequence_root.glob("*.npz"))
    if not paths:
        raise FileNotFoundError(f"No sequence NPZ files found in {sequence_root}")
    for path in paths:
        with np.load(path, allow_pickle=False) as archive:
            x = np.asarray(archive["x"])
            y = np.asarray(archive["y"])
        if x.ndim != 4 or y.ndim != 2 or x.shape[:2] != y.shape:
            raise ValueError(f"Invalid sequence shapes in {path.name}: x={x.shape}, y={y.shape}")
        if x.dtype != np.float32 or y.dtype != np.int8:
            raise ValueError(f"Invalid sequence dtypes in {path.name}: x={x.dtype}, y={y.dtype}")
        for start in range(0, len(x), batch_size):
            yield x[start : start + batch_size], y[start : start + batch_size]


def main(argv: list[str] | None = None) -> int:
    """Inspect every batch and print a machine-readable summary."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_root", type=Path, help="validated SleepKit PSG output root")
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args(argv)
    batches = 0
    sequences = 0
    x_shape: list[int] | None = None
    y_shape: list[int] | None = None
    for x, y in iter_sequence_batches(args.output_root, args.batch_size):
        batches += 1
        sequences += len(x)
        x_shape = list(x.shape[1:])
        y_shape = list(y.shape[1:])
    print(
        json.dumps(
            {
                "batches": batches,
                "sequences": sequences,
                "x_per_sequence": x_shape,
                "x_dtype": "float32",
                "y_per_sequence": y_shape,
                "y_dtype": "int8",
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
