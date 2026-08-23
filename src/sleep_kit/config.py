"""Safe YAML profile loading and schema-level validation."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections.abc import Mapping
from importlib import resources
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    from importlib.resources.abc import Traversable
else:
    from importlib.abc import Traversable

import yaml

from .errors import ConfigurationError
from .models import (
    AnnotationSpec,
    ChannelSpec,
    DatasetProfile,
    PairingSpec,
    ProcessingSpec,
    SignalSpec,
)

SUPPORTED_SIGNAL_READERS = {"edf", "npz", "physionet_mat", "dod_hdf5"}
SUPPORTED_ANNOTATION_READERS = {
    "nsrr_xml",
    "mne_edf_annotations",
    "epoch_text",
    "epoch_table",
    "event_table",
    "hdf5_hypnogram",
    "physionet2018",
}
VALIDATION_STATUSES = {
    "core-tested",
    "bounded-smoke-tested",
    "locally-verified",
    "migrated-unverified",
}


def _mapping(value: Any, where: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ConfigurationError(f"{where} must be a mapping")
    return value


def _required(data: Mapping[str, Any], key: str, where: str) -> Any:
    if key not in data:
        raise ConfigurationError(f"Missing required field {where}.{key}")
    return data[key]


def _tuple_strings(value: Any, where: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ConfigurationError(f"{where} must be a string or list of strings")
    return tuple(value)


def _parse_filters(value: Any) -> dict[str, tuple[float | None, float | None]]:
    if value is None:
        return dict(ProcessingSpec().filters)
    mapping = _mapping(value, "processing.filters")
    parsed: dict[str, tuple[float | None, float | None]] = {}
    for kind, bounds in mapping.items():
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise ConfigurationError(f"Filter for {kind!r} must be [low, high]")
        low = None if bounds[0] is None else float(bounds[0])
        high = None if bounds[1] is None else float(bounds[1])
        if low is not None and low < 0:
            raise ConfigurationError(f"Filter low cutoff for {kind!r} must be nonnegative")
        if low is not None and high is not None and low >= high:
            raise ConfigurationError(f"Filter bounds for {kind!r} are not increasing")
        parsed[str(kind)] = (low, high)
    return parsed


def _validate_relative_glob(pattern: str, where: str) -> None:
    normalized = pattern.replace("\\", "/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:/", normalized):
        raise ConfigurationError(f"{where} must be relative to its runtime root")
    if ".." in normalized.split("/"):
        raise ConfigurationError(f"{where} cannot traverse outside its runtime root")


def profile_from_mapping(data: Mapping[str, Any], source_path: str | None = None) -> DatasetProfile:
    schema_version = int(_required(data, "schema_version", "profile"))
    if schema_version != 1:
        raise ConfigurationError(f"Unsupported profile schema_version: {schema_version}")

    name = str(_required(data, "name", "profile"))
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
        raise ConfigurationError("profile.name must use lowercase letters, numbers, '_' or '-'")

    status = str(data.get("validation_status", "migrated-unverified"))
    if status not in VALIDATION_STATUSES:
        raise ConfigurationError(f"Unsupported validation_status: {status}")

    signal_data = _mapping(_required(data, "signal", "profile"), "signal")
    signal = SignalSpec(
        reader=str(_required(signal_data, "reader", "signal")),
        glob=str(_required(signal_data, "glob", "signal")),
        options=dict(_mapping(signal_data.get("options", {}), "signal.options")),
    )
    if signal.reader not in SUPPORTED_SIGNAL_READERS:
        raise ConfigurationError(f"Unsupported signal reader: {signal.reader}")
    _validate_relative_glob(signal.glob, "signal.glob")

    ann_data = _mapping(_required(data, "annotation", "profile"), "annotation")
    annotation = AnnotationSpec(
        reader=str(_required(ann_data, "reader", "annotation")),
        glob=str(_required(ann_data, "glob", "annotation")),
        required=bool(ann_data.get("required", True)),
        stage_map={
            str(k): int(v)
            for k, v in _mapping(ann_data.get("stage_map", {}), "annotation.stage_map").items()
        },
        options=dict(_mapping(ann_data.get("options", {}), "annotation.options")),
    )
    if annotation.reader not in SUPPORTED_ANNOTATION_READERS:
        raise ConfigurationError(f"Unsupported annotation reader: {annotation.reader}")
    _validate_relative_glob(annotation.glob, "annotation.glob")
    if any(value not in range(6) for value in annotation.stage_map.values()):
        raise ConfigurationError("annotation.stage_map values must be in 0..5")

    pair_data = _mapping(_required(data, "pairing", "profile"), "pairing")
    annotation_regex = pair_data.get("annotation_regex")
    pairing = PairingSpec(
        psg_regex=str(_required(pair_data, "psg_regex", "pairing")),
        annotation_regex=None if annotation_regex is None else str(annotation_regex),
        subject_regex=None
        if pair_data.get("subject_regex") is None
        else str(pair_data["subject_regex"]),
    )
    for label, pattern in (
        ("psg_regex", pairing.psg_regex),
        ("annotation_regex", pairing.annotation_regex),
    ):
        if pattern is None:
            continue
        try:
            compiled = re.compile(pattern)
        except re.error as exc:
            raise ConfigurationError(f"Invalid pairing.{label}: {exc}") from exc
        if "record_id" not in compiled.groupindex:
            raise ConfigurationError(f"pairing.{label} must define a named 'record_id' group")
    if pairing.subject_regex is not None:
        compiled = re.compile(pairing.subject_regex)
        if "subject_id" not in compiled.groupindex:
            raise ConfigurationError("pairing.subject_regex must define a named 'subject_id' group")

    raw_channels = data.get("channels")
    if not isinstance(raw_channels, list) or not raw_channels:
        raise ConfigurationError("profile.channels must be a non-empty list")
    channels: list[ChannelSpec] = []
    for index, raw in enumerate(raw_channels):
        item = _mapping(raw, f"channels[{index}]")
        channel = ChannelSpec(
            name=str(_required(item, "name", f"channels[{index}]")),
            kind=str(_required(item, "kind", f"channels[{index}]")).lower(),
            sources=_tuple_strings(
                _required(item, "sources", f"channels[{index}]"), f"channels[{index}].sources"
            ),
            references=_tuple_strings(item.get("references"), f"channels[{index}].references"),
            pre_referenced=_tuple_strings(
                item.get("pre_referenced"), f"channels[{index}].pre_referenced"
            ),
            required=bool(item.get("required", True)),
            reference_required=bool(item.get("reference_required", False)),
            match=str(item.get("match", "normalized")),
        )
        if channel.kind not in {"eeg", "eog", "emg", "misc"}:
            raise ConfigurationError(f"Unsupported channel kind: {channel.kind}")
        if channel.match not in {"exact", "normalized", "regex"}:
            raise ConfigurationError(f"Unsupported channel match method: {channel.match}")
        channels.append(channel)
    names = [channel.name for channel in channels]
    if len(names) != len(set(names)):
        raise ConfigurationError("Canonical channel names must be unique")

    process_data = _mapping(data.get("processing", {}), "processing")
    clip = process_data.get("clip_uv")
    clip_uv = None
    if clip is not None:
        if not isinstance(clip, list) or len(clip) != 2 or float(clip[0]) >= float(clip[1]):
            raise ConfigurationError("processing.clip_uv must be [minimum, maximum]")
        clip_uv = (float(clip[0]), float(clip[1]))
    processing = ProcessingSpec(
        target_sfreq=float(process_data.get("target_sfreq", 100.0)),
        epoch_seconds=float(process_data.get("epoch_seconds", 30.0)),
        filters=_parse_filters(process_data.get("filters")),
        line_frequency=None
        if process_data.get("line_frequency") is None
        else float(process_data["line_frequency"]),
        normalization=str(process_data.get("normalization", "none")),
        clip_uv=clip_uv,
        trim_unknown_edges=bool(process_data.get("trim_unknown_edges", True)),
        wake_trim_minutes=None
        if process_data.get("wake_trim_minutes") is None
        else float(process_data["wake_trim_minutes"]),
        unknown_stage=int(process_data.get("unknown_stage", 5)),
        alignment_policy=str(process_data.get("alignment_policy", "strict")),
        max_epoch_mismatch=int(process_data.get("max_epoch_mismatch", 1)),
        min_epochs=int(process_data.get("min_epochs", 5)),
        min_distinct_stages=int(process_data.get("min_distinct_stages", 3)),
        max_unknown_fraction=float(process_data.get("max_unknown_fraction", 0.5)),
        sequence_length=int(process_data.get("sequence_length", 20)),
        drop_unknown_sequences=bool(process_data.get("drop_unknown_sequences", True)),
    )
    if processing.target_sfreq <= 0 or processing.epoch_seconds <= 0:
        raise ConfigurationError("target_sfreq and epoch_seconds must be positive")
    if processing.line_frequency is not None and processing.line_frequency <= 0:
        raise ConfigurationError("line_frequency must be positive when provided")
    if processing.normalization not in {"none", "recording_zscore", "epoch_zscore"}:
        raise ConfigurationError(f"Unsupported normalization: {processing.normalization}")
    if processing.alignment_policy not in {"strict", "truncate"}:
        raise ConfigurationError(f"Unsupported alignment_policy: {processing.alignment_policy}")
    if not 0 <= processing.max_unknown_fraction <= 1:
        raise ConfigurationError("max_unknown_fraction must be in [0, 1]")
    if processing.sequence_length <= 0:
        raise ConfigurationError("sequence_length must be positive")
    if processing.min_epochs <= 0:
        raise ConfigurationError("min_epochs must be positive")
    if not 1 <= processing.min_distinct_stages <= 5:
        raise ConfigurationError("min_distinct_stages must be in 1..5")
    if processing.max_epoch_mismatch < 0:
        raise ConfigurationError("max_epoch_mismatch must be nonnegative")
    if processing.unknown_stage not in range(6):
        raise ConfigurationError("unknown_stage must be in 0..5")
    if processing.wake_trim_minutes is not None and processing.wake_trim_minutes < 0:
        raise ConfigurationError("wake_trim_minutes must be nonnegative")

    return DatasetProfile(
        schema_version=schema_version,
        name=name,
        display_name=str(data.get("display_name", name)),
        description=str(data.get("description", "")),
        validation_status=status,
        signal=signal,
        annotation=annotation,
        pairing=pairing,
        channels=tuple(channels),
        processing=processing,
        source_path=source_path,
    )


def _profile_resource(name: str) -> Traversable:
    filename = name if name.endswith((".yaml", ".yml")) else f"{name}.yaml"
    return resources.files("sleep_kit").joinpath("profiles").joinpath(filename)


def load_profile(name_or_path: str | Path) -> DatasetProfile:
    """Load and validate a built-in profile or YAML profile file.

    Args:
        name_or_path: Built-in profile name such as ``"shhs1"`` or a filesystem
            path supplied as :class:`str` or :class:`pathlib.Path`.

    Returns:
        An immutable :class:`DatasetProfile` with all defaults resolved.

    Raises:
        ConfigurationError: If the profile is missing, malformed, unsafe, or uses
        unsupported readers or scientific settings.
    """

    path = Path(name_or_path).expanduser()
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        source = str(path.resolve())
    else:
        looks_like_path = (
            isinstance(name_or_path, Path)
            or path.is_absolute()
            or len(path.parts) > 1
            or path.suffix.lower() in {".yaml", ".yml"}
        )
        if looks_like_path:
            raise ConfigurationError(f"Dataset profile file not found: {path}")
        resource = _profile_resource(str(name_or_path))
        if not resource.is_file():
            raise ConfigurationError(f"Dataset profile not found: {name_or_path}")
        text = resource.read_text(encoding="utf-8")
        source = f"builtin:{resource.name}"
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ConfigurationError(f"Invalid YAML in {source}: {exc}") from exc
    return profile_from_mapping(_mapping(data, "profile"), source_path=source)


def list_builtin_profiles() -> list[str]:
    """Return sorted names for all packaged dataset profiles."""

    folder = resources.files("sleep_kit").joinpath("profiles")
    return sorted(
        item.name.rsplit(".", 1)[0] for item in folder.iterdir() if item.name.endswith(".yaml")
    )


def profile_as_dict(profile: DatasetProfile) -> dict[str, Any]:
    from dataclasses import asdict

    return asdict(profile)


def profile_digest(profile: DatasetProfile) -> str:
    data = profile_as_dict(profile)
    data.pop("source_path", None)
    payload = json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
