#!/usr/bin/env python3
"""Render the social preview from the deterministic installed demo output."""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402

from sleep_kit.demo import run_demo  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """Run the demo and render its processed signals and hypnogram."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    destination = args.output.expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="sleepkit-preview-") as folder:
        output_root = Path(folder) / "demo-output"
        summary, validation = run_demo(output_root)
        if not summary.succeeded or not validation.valid:
            raise RuntimeError("offline demo failed; refusing to render a success preview")
        with np.load(output_root / "records" / "DEMO01.npz", allow_pickle=False) as archive:
            x = np.asarray(archive["x"])
            y = np.asarray(archive["y"])
            channels = [str(value) for value in archive["channels"].tolist()]
            sfreq = float(archive["sfreq"].item())

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 12,
            "axes.linewidth": 0.8,
            "axes.edgecolor": "#7B858C",
            "axes.labelcolor": "#344047",
            "xtick.color": "#526068",
            "ytick.color": "#526068",
        }
    )
    figure = plt.figure(figsize=(12.8, 6.4), dpi=100, facecolor="#F5F7F8")
    figure.add_artist(plt.Line2D([0.055, 0.945], [0.91, 0.91], color="#087E8B", linewidth=5))
    figure.text(0.055, 0.79, "SleepKit PSG", fontsize=40, weight="bold", color="#172126")
    figure.text(
        0.055,
        0.685,
        "PSG recordings and hypnograms\ninto checked NumPy arrays",
        fontsize=20,
        color="#344047",
        linespacing=1.35,
    )
    figure.text(
        0.055,
        0.485,
        "INPUT\nEDF / BDF / NPZ + scored stages",
        fontsize=12,
        color="#56636A",
        linespacing=1.65,
    )
    figure.text(0.055, 0.365, "↓", fontsize=26, color="#087E8B")
    figure.text(
        0.055,
        0.245,
        "OUTPUT\nEpochs + sequences + QC + provenance",
        fontsize=12,
        color="#56636A",
        linespacing=1.65,
    )
    figure.text(
        0.055,
        0.085,
        "sleepkit-psg demo  ·  20 epochs  ·  2 channels  ·  valid",
        fontsize=11,
        color="#172126",
    )

    samples = x[:2].transpose(1, 0, 2).reshape(x.shape[1], -1)
    time = np.arange(samples.shape[1], dtype=np.float64) / sfreq
    colors = ("#087E8B", "#D1495B")
    axes = []
    for index, (channel, color) in enumerate(zip(channels, colors, strict=True)):
        axis = figure.add_axes([0.48, 0.625 - index * 0.205, 0.465, 0.145])
        axis.set_facecolor("#FFFFFF")
        axis.plot(time, samples[index], color=color, linewidth=0.75)
        axis.set_xlim(0, time[-1])
        axis.set_ylabel(f"{channel}\nµV", rotation=0, ha="right", va="center")
        axis.grid(axis="x", color="#D9DEE1", linewidth=0.6)
        axis.spines[["top", "right"]].set_visible(False)
        if index == 0:
            axis.tick_params(labelbottom=False)
        else:
            axis.set_xlabel("Processed demo signal · seconds")
        axes.append(axis)

    hypnogram = figure.add_axes([0.48, 0.10, 0.465, 0.17])
    hypnogram.set_facecolor("#FFFFFF")
    stage_x = np.arange(len(y) + 1) * 0.5
    stage_y = np.r_[y, y[-1]]
    hypnogram.step(stage_x, stage_y, where="post", color="#F4A261", linewidth=2.2)
    hypnogram.set_xlim(0, stage_x[-1])
    hypnogram.set_ylim(4.4, -0.4)
    hypnogram.set_yticks(range(5), labels=["W", "N1", "N2", "N3", "REM"])
    hypnogram.set_xlabel("Scored demo hypnogram · minutes")
    hypnogram.grid(color="#D9DEE1", linewidth=0.6)
    hypnogram.spines[["top", "right"]].set_visible(False)

    figure.savefig(
        destination,
        dpi=100,
        facecolor=figure.get_facecolor(),
        metadata={"Software": "SleepKit PSG deterministic preview renderer"},
    )
    plt.close(figure)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
