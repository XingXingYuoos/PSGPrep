"""Deterministic, offline demonstration data and workflow."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np

from .api import preprocess
from .config import profile_from_mapping
from .models import DatasetProfile, RunSummary, ValidationReport
from .outputs import validate_output

_DEMO_PROFILE = {
    "schema_version": 1,
    "name": "sleepkit_demo",
    "display_name": "SleepKit PSG offline demo",
    "description": "Deterministic synthetic EEG/EOG record for installation checks.",
    "validation_status": "core-tested",
    "signal": {
        "reader": "npz",
        "glob": "*.npz",
        "options": {
            "data_key": "data",
            "channels_key": "channels",
            "sfreq_key": "sfreq",
            "input_unit": "uV",
        },
    },
    "annotation": {
        "reader": "epoch_text",
        "glob": "*.stages.txt",
        "stage_map": {str(value): value for value in range(6)},
        "options": {"epoch_seconds": 30},
    },
    "pairing": {
        "psg_regex": r"^(?P<record_id>DEMO[0-9]+)\.npz$",
        "annotation_regex": r"^(?P<record_id>DEMO[0-9]+)\.stages\.txt$",
        "subject_regex": r"^(?P<subject_id>DEMO)[0-9]+$",
    },
    "channels": [
        {
            "name": "EEG",
            "kind": "eeg",
            "sources": ["EEG-C4-M1"],
            "pre_referenced": ["EEG-C4-M1"],
        },
        {
            "name": "EOG",
            "kind": "eog",
            "sources": ["EOG-E1-M2"],
            "pre_referenced": ["EOG-E1-M2"],
        },
    ],
    "processing": {
        "target_sfreq": 100,
        "epoch_seconds": 30,
        "filters": {"eeg": [0.3, 35], "eog": [0.3, 35]},
        "line_frequency": 50,
        "normalization": "none",
        "sequence_length": 20,
        "trim_unknown_edges": True,
        "alignment_policy": "strict",
        "max_epoch_mismatch": 0,
        "min_epochs": 5,
        "min_distinct_stages": 3,
        "max_unknown_fraction": 0.5,
        "drop_unknown_sequences": True,
    },
}


def demo_profile() -> DatasetProfile:
    """Return the validated profile used by the offline demo and benchmark."""

    return profile_from_mapping(_DEMO_PROFILE, source_path="builtin:offline-demo")


def write_demo_record(root: str | Path, record_id: str = "DEMO01") -> tuple[Path, Path]:
    """Write one deterministic synthetic PSG record and its stage labels.

    Args:
        root: Existing directory that receives the temporary NPZ and text files.
        record_id: Identifier matching ``DEMO`` followed by one or more digits.

    Returns:
        Paths to the signal and annotation files.
    """

    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Demo input root is not a directory: {root}")
    if not record_id.startswith("DEMO") or not record_id[4:].isdigit():
        raise ValueError("record_id must match DEMO followed by digits")
    sfreq = 100.0
    labels = np.asarray([0, 1, 2, 3, 4] * 4, dtype=np.int8)
    sample_count = int(len(labels) * 30 * sfreq)
    time = np.arange(sample_count, dtype=np.float64) / sfreq
    slow_envelope = 1.0 + 0.15 * np.sin(2.0 * np.pi * 0.01 * time)
    data = np.stack(
        [
            slow_envelope * 25.0 * np.sin(2.0 * np.pi * 8.0 * time)
            + 4.0 * np.sin(2.0 * np.pi * 1.2 * time),
            11.0 * np.sin(2.0 * np.pi * 0.8 * time) + 2.0 * np.sin(2.0 * np.pi * 4.0 * time),
        ]
    ).astype(np.float32)
    signal_path = root / f"{record_id}.npz"
    annotation_path = root / f"{record_id}.stages.txt"
    np.savez_compressed(
        signal_path,
        data=data,
        channels=np.asarray(["EEG-C4-M1", "EOG-E1-M2"]),
        sfreq=np.asarray(sfreq),
        unit=np.asarray("uV"),
    )
    annotation_path.write_text(
        "\n".join(str(int(label)) for label in labels) + "\n",
        encoding="utf-8",
    )
    return signal_path, annotation_path


def run_demo(output_root: str | Path) -> tuple[RunSummary, ValidationReport]:
    """Run the installed, network-free demo and validate its output.

    Args:
        output_root: Dedicated output directory. The normal output ownership and
            overwrite protections apply.

    Returns:
        The preprocessing summary and independent artifact validation report.
    """

    profile = demo_profile()
    with tempfile.TemporaryDirectory(prefix="sleepkit-demo-input-") as folder:
        input_root = Path(folder)
        write_demo_record(input_root)
        summary = preprocess(profile, input_root, output_root)
    return summary, validate_output(output_root)
