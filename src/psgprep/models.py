"""Typed contracts shared by discovery, readers, processing, and outputs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping

import numpy as np


@dataclass(frozen=True)
class SignalSpec:
    reader: str
    glob: str
    options: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AnnotationSpec:
    reader: str
    glob: str
    required: bool = True
    stage_map: Mapping[str, int] = field(default_factory=dict)
    options: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PairingSpec:
    psg_regex: str
    annotation_regex: str | None
    subject_regex: str | None = None


@dataclass(frozen=True)
class ChannelSpec:
    name: str
    kind: str
    sources: tuple[str, ...]
    references: tuple[str, ...] = ()
    pre_referenced: tuple[str, ...] = ()
    required: bool = True
    reference_required: bool = False
    match: str = "normalized"


@dataclass(frozen=True)
class ProcessingSpec:
    target_sfreq: float = 100.0
    epoch_seconds: float = 30.0
    filters: Mapping[str, tuple[float | None, float | None]] = field(
        default_factory=lambda: {
            "eeg": (0.3, 35.0),
            "eog": (0.3, 35.0),
            "emg": (10.0, 49.0),
        }
    )
    line_frequency: float | None = None
    normalization: str = "none"
    clip_uv: tuple[float, float] | None = None
    trim_unknown_edges: bool = True
    wake_trim_minutes: float | None = None
    unknown_stage: int = 5
    alignment_policy: str = "strict"
    max_epoch_mismatch: int = 1
    min_epochs: int = 5
    min_distinct_stages: int = 3
    max_unknown_fraction: float = 0.5
    sequence_length: int = 20
    drop_unknown_sequences: bool = True


@dataclass(frozen=True)
class DatasetProfile:
    schema_version: int
    name: str
    display_name: str
    description: str
    validation_status: str
    signal: SignalSpec
    annotation: AnnotationSpec
    pairing: PairingSpec
    channels: tuple[ChannelSpec, ...]
    processing: ProcessingSpec
    source_path: str | None = None


@dataclass(frozen=True)
class RecordPair:
    record_id: str
    subject_id: str
    signal_path: Path
    annotation_path: Path | None


@dataclass(frozen=True)
class ChannelMatch:
    name: str
    kind: str
    source: str
    reference: str | None
    pre_referenced: bool

    @property
    def operation(self) -> str:
        if self.pre_referenced:
            return "select_pre_referenced"
        if self.reference is None:
            return "select_as_recorded"
        return "subtract_reference"


@dataclass
class SignalRecord:
    data_uv: np.ndarray
    sfreq: float
    channels: tuple[str, ...]
    channel_kinds: tuple[str, ...]
    matches: tuple[ChannelMatch, ...]
    start_time: datetime | None = None


@dataclass
class AnnotationRecord:
    labels: np.ndarray
    offset_seconds: float
    epoch_seconds: float
    raw_label_counts: Mapping[str, int]


@dataclass
class ProcessedRecord:
    x: np.ndarray
    y: np.ndarray
    sfreq: float
    epoch_seconds: float
    channels: tuple[str, ...]
    channel_kinds: tuple[str, ...]
    channel_matches: tuple[ChannelMatch, ...]
    qc: Mapping[str, Any]


@dataclass(frozen=True)
class RunOptions:
    workers: int = 1
    limit: int | None = None
    overwrite: bool = False
    output_format: str = "npz"
    sequence_length: int | None = None
    normalization: str | None = None
    selected_channels: tuple[str, ...] = ()
    fail_fast: bool = False
    hash_ids: bool = False
    hash_salt: bytes | None = None
    require_complete_pairing: bool = False


@dataclass
class DiscoveryReport:
    records: list[RecordPair]
    unmatched_signals: list[str]
    unmatched_annotations: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "paired_records": len(self.records),
            "unmatched_signals": len(self.unmatched_signals),
            "unmatched_annotations": len(self.unmatched_annotations),
        }
