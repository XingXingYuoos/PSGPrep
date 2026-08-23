"""Deterministic file discovery and regex-based record pairing."""

from __future__ import annotations

import re
from pathlib import Path

from .errors import PairingError
from .models import DatasetProfile, DiscoveryReport, RecordPair


def _extract(pattern: str, path: Path, root: Path, group: str) -> str | None:
    compiled = re.compile(pattern)
    for candidate in (path.name, path.relative_to(root).as_posix()):
        match = compiled.search(candidate)
        if match is not None:
            value = match.group(group)
            return value.strip() if value else None
    return None


def _index_files(
    files: list[Path], root: Path, pattern: str, role: str
) -> tuple[dict[str, Path], list[str]]:
    index: dict[str, Path] = {}
    ignored: list[str] = []
    for path in files:
        record_id = _extract(pattern, path, root, "record_id")
        relative = path.relative_to(root).as_posix()
        if record_id is None:
            ignored.append(relative)
            continue
        if record_id in index:
            first = index[record_id].relative_to(root).as_posix()
            raise PairingError(
                f"Duplicate {role} record_id {record_id!r}: {first!r} and {relative!r}"
            )
        index[record_id] = path
    return index, ignored


def discover_records(
    profile: DatasetProfile,
    signal_root: str | Path,
    annotation_root: str | Path | None = None,
) -> DiscoveryReport:
    """Discover and pair records under runtime roots without reading signal data.

    Args:
        profile: A validated dataset profile.
        signal_root: Directory searched with ``profile.signal.glob``.
        annotation_root: Optional independent annotation directory. Defaults to
            ``signal_root``.

    Returns:
        A deterministic report sorted by record ID. Paths in unmatched-file lists
        are relative to their corresponding roots.

    Raises:
        PairingError: If roots are invalid, no signals match, or IDs are ambiguous.
    """

    signal_root = Path(signal_root).expanduser().resolve()
    annotation_root = (
        signal_root if annotation_root is None else Path(annotation_root).expanduser().resolve()
    )
    if not signal_root.is_dir():
        raise PairingError(f"Signal root is not a directory: {signal_root}")
    if not annotation_root.is_dir():
        raise PairingError(f"Annotation root is not a directory: {annotation_root}")

    signal_files = sorted(path for path in signal_root.glob(profile.signal.glob) if path.is_file())
    if not signal_files:
        raise PairingError(f"No signal files matched {profile.signal.glob!r} under {signal_root}")
    signal_index, ignored_signals = _index_files(
        signal_files, signal_root, profile.pairing.psg_regex, "signal"
    )

    annotation_index: dict[str, Path] = {}
    ignored_annotations: list[str] = []
    if profile.pairing.annotation_regex is not None:
        annotation_files = sorted(
            path for path in annotation_root.glob(profile.annotation.glob) if path.is_file()
        )
        annotation_index, ignored_annotations = _index_files(
            annotation_files,
            annotation_root,
            profile.pairing.annotation_regex,
            "annotation",
        )
    elif profile.annotation.required:
        raise PairingError("A required annotation needs pairing.annotation_regex")

    records: list[RecordPair] = []
    unmatched_signals = list(ignored_signals)
    for record_id in sorted(signal_index):
        annotation = annotation_index.get(record_id)
        if annotation is None and profile.annotation.required:
            unmatched_signals.append(signal_index[record_id].relative_to(signal_root).as_posix())
            continue
        subject_id = record_id
        if profile.pairing.subject_regex:
            subject_match = re.search(profile.pairing.subject_regex, record_id)
            if subject_match is None:
                raise PairingError(f"record_id {record_id!r} did not match pairing.subject_regex")
            subject_id = subject_match.group("subject_id")
        records.append(
            RecordPair(
                record_id=record_id,
                subject_id=subject_id,
                signal_path=signal_index[record_id],
                annotation_path=annotation,
            )
        )

    signal_ids = set(signal_index)
    unmatched_annotations = list(ignored_annotations)
    unmatched_annotations.extend(
        annotation_index[key].relative_to(annotation_root).as_posix()
        for key in sorted(set(annotation_index) - signal_ids)
    )
    return DiscoveryReport(
        records=records,
        unmatched_signals=sorted(unmatched_signals),
        unmatched_annotations=sorted(unmatched_annotations),
    )
