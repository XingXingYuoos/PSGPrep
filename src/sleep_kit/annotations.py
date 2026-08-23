"""Annotation readers returning one canonical label per epoch."""

from __future__ import annotations

import csv
import math
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from .errors import AnnotationError
from .models import AnnotationRecord, AnnotationSpec
from .stages import StageMapper, normalize_stage_label


def _raw_counts(values: Iterable[object]) -> dict[str, int]:
    return dict(sorted(Counter(normalize_stage_label(value) for value in values).items()))


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _read_nsrr_xml(path: Path, spec: AnnotationSpec) -> AnnotationRecord:
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        raise AnnotationError(f"Cannot parse NSRR XML {path.name}: {exc}") from exc
    raw = [
        element.text
        for element in root.iter()
        if _local_tag(element.tag).lower() == "sleepstage" and element.text is not None
    ]
    if not raw:
        raise AnnotationError(f"No SleepStage elements found in {path.name}")
    mapper = StageMapper(spec.stage_map)
    labels, counts = mapper.map_many(raw)
    epoch_seconds = float(spec.options.get("epoch_seconds", 30.0))
    return AnnotationRecord(np.asarray(labels, dtype=np.int8), 0.0, epoch_seconds, counts)


def _read_epoch_text(path: Path, spec: AnnotationSpec) -> AnnotationRecord:
    options = spec.options
    skip_rows = int(options.get("skip_rows", 0))
    delimiter = options.get("delimiter")
    column = int(options.get("label_column", 0))
    encoding = str(options.get("encoding", "utf-8-sig"))
    raw: list[str] = []
    try:
        lines = path.read_text(encoding=encoding).splitlines()[skip_rows:]
    except (OSError, UnicodeError) as exc:
        raise AnnotationError(f"Cannot read annotation text {path.name}: {exc}") from exc
    for line in lines:
        if not line.strip():
            continue
        fields = line.split(delimiter) if delimiter is not None else [line.strip()]
        if column >= len(fields):
            raise AnnotationError(f"Missing label column {column} in {path.name}: {line!r}")
        raw.append(fields[column].strip())
    if not raw:
        raise AnnotationError(f"No epoch labels found in {path.name}")
    mapper = StageMapper(spec.stage_map)
    labels, counts = mapper.map_many(raw)
    epoch_seconds = float(options.get("epoch_seconds", 30.0))
    return AnnotationRecord(np.asarray(labels, dtype=np.int8), 0.0, epoch_seconds, counts)


def _read_rows(path: Path, options: dict[str, Any]) -> list[list[str]]:
    delimiter = str(options.get("delimiter", ","))
    encoding = str(options.get("encoding", "utf-8-sig"))
    skip_rows = int(options.get("skip_rows", 0))
    try:
        with path.open("r", encoding=encoding, newline="") as handle:
            rows = list(csv.reader(handle, delimiter=delimiter))
    except (OSError, UnicodeError, csv.Error) as exc:
        raise AnnotationError(f"Cannot parse annotation table {path.name}: {exc}") from exc
    return rows[skip_rows:]


def _read_epoch_table(path: Path, spec: AnnotationSpec) -> AnnotationRecord:
    options = dict(spec.options)
    column = int(options.get("label_column", 0))
    raw: list[str] = []
    for row in _read_rows(path, options):
        if not row or all(not cell.strip() for cell in row):
            continue
        if column >= len(row):
            raise AnnotationError(f"Missing label column {column} in {path.name}: {row!r}")
        raw.append(row[column].strip())
    if not raw:
        raise AnnotationError(f"No epoch labels found in {path.name}")
    mapper = StageMapper(spec.stage_map)
    labels, counts = mapper.map_many(raw)
    return AnnotationRecord(
        np.asarray(labels, dtype=np.int8),
        float(options.get("offset_seconds", 0.0)),
        float(options.get("epoch_seconds", 30.0)),
        counts,
    )


def _clock_seconds(value: str, signal_start: datetime | None) -> float:
    if signal_start is None:
        raise AnnotationError("Clock-time annotations require the EDF measurement start time")
    parts = value.strip().split(":")
    if len(parts) != 3:
        raise AnnotationError(f"Invalid clock time: {value!r}")
    seconds = int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    start = signal_start.hour * 3600 + signal_start.minute * 60 + signal_start.second
    difference = seconds - start
    if difference < 0:
        difference += 24 * 3600
    return difference


def _events_to_timeline(
    events: list[tuple[float, float, int, str]],
    epoch_seconds: float,
    offset: float | None = None,
    end: float | None = None,
) -> AnnotationRecord:
    if not events:
        raise AnnotationError("No mapped sleep-stage events were found")
    events.sort(key=lambda item: item[0])
    offset = events[0][0] if offset is None else offset
    max_end = max(onset + max(duration, epoch_seconds) for onset, duration, _, _ in events)
    if end is not None:
        max_end = min(max_end, end)
    if max_end <= offset:
        raise AnnotationError("Annotation end does not follow its start")
    n_epochs = int(math.ceil((max_end - offset) / epoch_seconds - 1e-9))
    labels = np.full(n_epochs, 5, dtype=np.int8)
    raw_values: list[str] = []
    for onset, duration, stage, raw in events:
        event_end = min(onset + max(duration, epoch_seconds), max_end)
        if event_end <= offset or onset >= max_end:
            continue
        start_index = max(0, int(round((onset - offset) / epoch_seconds)))
        stop_index = min(
            n_epochs,
            max(start_index + 1, int(round((event_end - offset) / epoch_seconds))),
        )
        labels[start_index:stop_index] = stage
        raw_values.extend([raw] * max(0, stop_index - start_index))
    return AnnotationRecord(labels, float(offset), epoch_seconds, _raw_counts(raw_values))


def _read_event_table(
    path: Path, spec: AnnotationSpec, signal_start: datetime | None
) -> AnnotationRecord:
    options = dict(spec.options)
    onset_column = int(options.get("onset_column", 0))
    duration_column = int(options.get("duration_column", 1))
    label_column = int(options.get("label_column", 2))
    onset_format = str(options.get("onset_format", "seconds"))
    epoch_seconds = float(options.get("epoch_seconds", 30.0))
    mapper = StageMapper(spec.stage_map)
    start_markers = {normalize_stage_label(value) for value in options.get("start_markers", [])}
    end_markers = {normalize_stage_label(value) for value in options.get("end_markers", [])}
    marker_start: float | None = None
    marker_end: float | None = None
    events: list[tuple[float, float, int, str]] = []
    needed = max(onset_column, duration_column, label_column)
    for row in _read_rows(path, options):
        if not row or all(not cell.strip() for cell in row):
            continue
        if needed >= len(row):
            raise AnnotationError(f"Missing event-table columns in {path.name}: {row!r}")
        raw_label = row[label_column].strip()
        normalized = normalize_stage_label(raw_label)
        mapped = mapper.maybe_map(raw_label)
        is_start_marker = normalized in start_markers
        is_end_marker = normalized in end_markers
        if mapped is None and not is_start_marker and not is_end_marker:
            continue
        try:
            onset = (
                _clock_seconds(row[onset_column], signal_start)
                if onset_format == "clock"
                else float(row[onset_column])
            )
            duration = (
                float(row[duration_column]) if row[duration_column].strip() else epoch_seconds
            )
        except ValueError as exc:
            raise AnnotationError(f"Invalid onset/duration in {path.name}: {row!r}") from exc
        if is_start_marker and marker_start is None:
            marker_start = onset
            continue
        if is_end_marker:
            marker_end = onset
            continue
        if mapped is not None:
            events.append((onset, duration, mapped, raw_label))
    use_markers = bool(options.get("use_markers", False))
    return _events_to_timeline(
        events,
        epoch_seconds,
        offset=marker_start if use_markers else None,
        end=marker_end if use_markers else None,
    )


def _read_mne_annotations(path: Path, spec: AnnotationSpec) -> AnnotationRecord:
    try:
        import mne
    except ImportError as exc:
        raise AnnotationError("MNE is required for EDF annotations") from exc
    try:
        annotations = mne.read_annotations(path)
    except Exception as exc:
        raise AnnotationError(f"Cannot read EDF annotations {path.name}: {exc}") from exc
    mapper = StageMapper(spec.stage_map)
    events: list[tuple[float, float, int, str]] = []
    epoch_seconds = float(spec.options.get("epoch_seconds", 30.0))
    for onset, duration, raw in zip(
        annotations.onset, annotations.duration, annotations.description, strict=True
    ):
        mapped = mapper.maybe_map(raw)
        if mapped is not None:
            events.append((float(onset), float(duration), mapped, str(raw)))
    return _events_to_timeline(events, epoch_seconds)


def _read_hdf5_hypnogram(path: Path, spec: AnnotationSpec) -> AnnotationRecord:
    try:
        import h5py
    except ImportError as exc:
        raise AnnotationError("h5py is required for HDF5 annotations") from exc
    key = str(spec.options.get("dataset", "hypnogram"))
    try:
        with h5py.File(path, "r") as handle:
            values = np.asarray(handle[key]).reshape(-1).tolist()
    except Exception as exc:
        raise AnnotationError(f"Cannot read HDF5 annotation {path.name}:{key}: {exc}") from exc
    raw = [value.decode() if isinstance(value, bytes) else str(value) for value in values]
    mapper = StageMapper(spec.stage_map)
    labels, counts = mapper.map_many(raw)
    return AnnotationRecord(
        np.asarray(labels, dtype=np.int8),
        float(spec.options.get("offset_seconds", 0.0)),
        float(spec.options.get("epoch_seconds", 30.0)),
        counts,
    )


def _read_physionet2018(path: Path, spec: AnnotationSpec) -> AnnotationRecord:
    try:
        import h5py
    except ImportError as exc:
        raise AnnotationError("h5py is required for PhysioNet 2018 annotations") from exc
    names = ("wake", "nonrem1", "nonrem2", "nonrem3", "rem", "undefined")
    try:
        with h5py.File(path, "r") as handle:
            group = handle["data"]["sleep_stages"]
            arrays = [np.asarray(group[name]).reshape(-1) for name in names]
    except Exception as exc:
        raise AnnotationError(f"Cannot read PhysioNet 2018 labels {path.name}: {exc}") from exc
    lengths = {len(array) for array in arrays}
    if len(lengths) != 1:
        raise AnnotationError("PhysioNet 2018 stage timelines have inconsistent lengths")
    timeline = np.full(len(arrays[0]), 5, dtype=np.int8)
    stacked = np.vstack(arrays)
    active = stacked > 0
    single = active.sum(axis=0) == 1
    timeline[single] = np.argmax(active[:, single], axis=0).astype(np.int8)
    sfreq = float(spec.options.get("timeline_sfreq", 200.0))
    epoch_seconds = float(spec.options.get("epoch_seconds", 30.0))
    known = np.flatnonzero(timeline != 5)
    if not known.size:
        raise AnnotationError("PhysioNet 2018 timeline contains no scored stage")
    offset_sample = int(known[0])
    samples = int(round(sfreq * epoch_seconds))
    labels: list[int] = []
    for start in range(offset_sample, len(timeline) - samples + 1, samples):
        values, counts = np.unique(timeline[start : start + samples], return_counts=True)
        labels.append(int(values[np.argmax(counts)]))
    raw_counts = {
        str(key): int(value)
        for key, value in zip(*np.unique(labels, return_counts=True), strict=True)
    }
    return AnnotationRecord(
        np.asarray(labels, dtype=np.int8), offset_sample / sfreq, epoch_seconds, raw_counts
    )


def read_annotation(
    path: str | Path,
    spec: AnnotationSpec,
    signal_start: datetime | None = None,
) -> AnnotationRecord:
    path = Path(path)
    readers = {
        "nsrr_xml": lambda: _read_nsrr_xml(path, spec),
        "mne_edf_annotations": lambda: _read_mne_annotations(path, spec),
        "epoch_text": lambda: _read_epoch_text(path, spec),
        "epoch_table": lambda: _read_epoch_table(path, spec),
        "event_table": lambda: _read_event_table(path, spec, signal_start),
        "hdf5_hypnogram": lambda: _read_hdf5_hypnogram(path, spec),
        "physionet2018": lambda: _read_physionet2018(path, spec),
    }
    try:
        reader = readers[spec.reader]
    except KeyError as exc:
        raise AnnotationError(f"Unsupported annotation reader: {spec.reader}") from exc
    result = reader()
    if result.labels.ndim != 1 or result.labels.size == 0:
        raise AnnotationError("Annotation reader returned an empty or non-vector label array")
    if not np.isin(result.labels, np.arange(6)).all():
        raise AnnotationError("Annotation reader returned labels outside 0..5")
    return result
