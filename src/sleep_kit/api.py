"""Workflow-oriented public Python API."""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from pathlib import Path

from .config import list_builtin_profiles, load_profile
from .discovery import discover_records
from .models import (
    DatasetProfile,
    DiscoveryReport,
    Normalization,
    OutputFormat,
    RunOptions,
    RunSummary,
)
from .pipeline import run_pipeline


def _profile(value: str | Path | DatasetProfile) -> DatasetProfile:
    return value if isinstance(value, DatasetProfile) else load_profile(value)


def list_profiles() -> tuple[str, ...]:
    """Return the names of all built-in dataset profiles in stable order."""

    return tuple(list_builtin_profiles())


def scan(
    profile: str | Path | DatasetProfile,
    input_root: str | Path,
    annotation_root: str | Path | None = None,
) -> DiscoveryReport:
    """Discover PSG recordings and pair annotations without reading signals.

    Args:
        profile: Built-in profile name, YAML path, or loaded profile.
        input_root: Root containing signal files.
        annotation_root: Optional separate root containing annotations.

    Returns:
        A deterministic report containing paired records and relative paths for
        every unmatched file.

    Raises:
        ConfigurationError: If the profile is invalid.
        PairingError: If roots are invalid or record IDs are ambiguous.
    """

    return discover_records(_profile(profile), input_root, annotation_root)


def preprocess(
    profile: str | Path | DatasetProfile,
    input_root: str | Path,
    output_root: str | Path,
    *,
    annotation_root: str | Path | None = None,
    channels: Sequence[str] | None = None,
    target_sfreq: float | None = None,
    normalization: Normalization | None = None,
    sequence_length: int | None = None,
    output_format: OutputFormat = "npz",
    workers: int = 1,
    limit: int | None = None,
    overwrite: bool = False,
    fail_fast: bool = False,
    hash_ids: bool = False,
    hash_salt: bytes | None = None,
    require_complete_pairing: bool = False,
) -> RunSummary:
    """Preprocess a dataset into validated, auditable arrays.

    Args:
        profile: Built-in profile name, YAML path, or loaded profile.
        input_root: Root containing signal files.
        output_root: Dedicated destination. Existing records resume by default;
            the directory cannot overlap either input root or contain unrelated
            files.
        annotation_root: Optional separate annotation root.
        channels: Canonical profile channel names in the desired output order.
            ``None`` selects every channel declared by the profile.
        target_sfreq: Optional positive sampling-rate override in hertz.
        normalization: ``none``, ``recording_zscore``, or ``epoch_zscore``.
        sequence_length: Positive number of epochs per model sequence.
        output_format: ``npz`` (recommended), ``legacy``, or ``both``.
        workers: Number of record-level worker processes.
        limit: Deterministic cap applied after sorting records by ID.
        overwrite: Reprocess completed records under the same run contract.
        fail_fast: Stop after the first record failure. Requires ``workers=1``.
        hash_ids: Replace record and subject IDs using salted HMAC-SHA256.
        hash_salt: Non-empty secret bytes required when ``hash_ids`` is true. It
            is never written to output.
        require_complete_pairing: Reject any unmatched signal or annotation.

    Returns:
        A :class:`RunSummary`. Per-record results and failures are also written to
        ``manifest.jsonl`` and ``errors.jsonl``.

    Raises:
        SleepKitError: For invalid configuration, pairing, or unsafe output paths.
        OSError: If a required file or directory cannot be read or written.

    Notes:
        Record-level data errors are isolated and counted in ``failed_records``;
        they do not raise unless the dataset cannot be started at all.
    """

    options = RunOptions(
        workers=workers,
        limit=limit,
        overwrite=overwrite,
        output_format=output_format,
        sequence_length=sequence_length,
        normalization=normalization,
        target_sfreq=target_sfreq,
        selected_channels=() if channels is None else tuple(channels),
        fail_fast=fail_fast,
        hash_ids=hash_ids,
        hash_salt=hash_salt,
        require_complete_pairing=require_complete_pairing,
    )
    return run_pipeline(
        _profile(profile),
        signal_root=input_root,
        annotation_root=annotation_root,
        output_root=output_root,
        options=options,
    )


def fast_preprocess(
    dataset_name: str,
    data_root: str | Path,
    out_root: str | Path,
    channels: Sequence[str] | None = None,
    fs: float = 100,
    seq_len: int = 20,
    overwrite: bool = False,
    max_subjects: int | None = None,
    *,
    annotation_root: str | Path | None = None,
) -> RunSummary:
    """Compatibility wrapper for SleepKit PSG 1.x.

    New code should call :func:`preprocess`. This wrapper selects legacy NPY
    output and recording-level z-score normalization to approximate the 1.x
    workflow while retaining deterministic pairing and structured failures.
    """

    warnings.warn(
        "fast_preprocess() is deprecated; use sleep_kit.preprocess() with an "
        "explicit profile and output contract",
        FutureWarning,
        stacklevel=2,
    )
    profile_name = dataset_name.strip().lower().replace("-", "_")
    destination = Path(out_root).expanduser() / profile_name
    return preprocess(
        profile_name,
        data_root,
        destination,
        annotation_root=annotation_root,
        channels=channels,
        target_sfreq=fs,
        normalization="recording_zscore",
        sequence_length=seq_len,
        output_format="legacy",
        limit=max_subjects,
        overwrite=overwrite,
    )
