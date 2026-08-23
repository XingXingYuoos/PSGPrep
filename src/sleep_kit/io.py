"""Signal readers and explicit source/reference derivation."""

from __future__ import annotations

import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from .channels import resolve_channels
from .errors import SignalReadError
from .models import ChannelMatch, ChannelSpec, SignalRecord, SignalSpec


def _scale_to_uv(data: np.ndarray, unit: str) -> np.ndarray:
    normalized = unit.replace("µ", "u").replace("μ", "u").strip().lower()
    if normalized in {"v", "volt", "volts"}:
        return data * 1e6
    if normalized in {"mv", "millivolt", "millivolts"}:
        return data * 1e3
    if normalized in {"uv", "microvolt", "microvolts"}:
        return data
    raise SignalReadError(f"Unsupported signal unit: {unit!r}")


def _derive(
    raw_data_uv: np.ndarray,
    raw_names: Sequence[str],
    sfreq: float,
    matches: tuple[ChannelMatch, ...],
    start_time: datetime | None,
) -> SignalRecord:
    if raw_data_uv.ndim != 2 or raw_data_uv.shape[0] != len(raw_names):
        raise SignalReadError("Signal reader returned an invalid [channel, sample] array")
    by_name = {name: raw_data_uv[index] for index, name in enumerate(raw_names)}
    lengths = {len(values) for values in by_name.values()}
    if len(lengths) != 1:
        raise SignalReadError("Resolved channels have inconsistent sample counts")
    output: list[np.ndarray] = []
    for match in matches:
        values = np.asarray(by_name[match.source], dtype=np.float64)
        if match.operation == "subtract_reference":
            assert match.reference is not None
            values = values - np.asarray(by_name[match.reference], dtype=np.float64)
        output.append(values)
    return SignalRecord(
        data_uv=np.stack(output, axis=0),
        sfreq=float(sfreq),
        channels=tuple(match.name for match in matches),
        channel_kinds=tuple(match.kind for match in matches),
        matches=matches,
        start_time=start_time,
    )


@contextmanager
def _mne_edf_path(path: Path) -> Iterator[Path]:
    """Give EDF-compatible files such as ISRUC `.rec` a temporary `.edf` alias."""
    if path.suffix.lower() in {".edf", ".bdf"}:
        yield path
        return
    with tempfile.TemporaryDirectory(prefix="sleep_kit-edf-alias-") as folder:
        alias = Path(folder) / f"{path.stem}.edf"
        try:
            alias.symlink_to(path.resolve())
        except OSError as exc:
            raise SignalReadError(
                f"MNE requires an EDF extension and a temporary symlink could not be created "
                f"for {path.name}: {exc}"
            ) from exc
        yield alias


def _load_edf(path: Path, spec: SignalSpec, channels: Sequence[ChannelSpec]) -> SignalRecord:
    try:
        from mne.io import read_raw_edf
    except ImportError as exc:
        raise SignalReadError("MNE is required to read EDF/REC signals") from exc
    try:
        with _mne_edf_path(path) as mne_path:
            raw = read_raw_edf(mne_path, preload=False, stim_channel=None, verbose="ERROR")
            raw_names = tuple(raw.ch_names)
            matches = resolve_channels(raw_names, channels)
            selected_names = list(
                dict.fromkeys(
                    name
                    for match in matches
                    for name in (match.source, match.reference)
                    if name is not None
                )
            )
            data = raw.get_data(picks=selected_names)
            sfreq = float(raw.info["sfreq"])
            start_time = raw.info.get("meas_date")
            if start_time is not None and not isinstance(start_time, datetime):
                start_time = None
            raw.close()
    except Exception as exc:
        if isinstance(exc, SignalReadError):
            raise
        raise SignalReadError(f"Cannot read EDF signal {path.name}: {exc}") from exc
    unit = str(spec.options.get("output_from_mne_unit", "V"))
    return _derive(_scale_to_uv(data, unit), selected_names, sfreq, matches, start_time)


def _load_npz(path: Path, spec: SignalSpec, channels: Sequence[ChannelSpec]) -> SignalRecord:
    options = spec.options
    data_key = str(options.get("data_key", "data"))
    channels_key = str(options.get("channels_key", "channels"))
    sfreq_key = str(options.get("sfreq_key", "sfreq"))
    try:
        with np.load(path, allow_pickle=False) as archive:
            data = np.asarray(archive[data_key], dtype=np.float64)
            raw_names = tuple(str(item) for item in archive[channels_key].tolist())
            sfreq = float(np.asarray(archive[sfreq_key]).item())
            unit = str(np.asarray(archive.get("unit", options.get("input_unit", "uV"))).item())
    except Exception as exc:
        raise SignalReadError(f"Cannot read NPZ signal {path.name}: {exc}") from exc
    matches = resolve_channels(raw_names, channels)
    return _derive(_scale_to_uv(data, unit), raw_names, sfreq, matches, None)


def _load_physionet_mat(
    path: Path, spec: SignalSpec, channels: Sequence[ChannelSpec]
) -> SignalRecord:
    try:
        from scipy.io import loadmat
    except ImportError as exc:
        raise SignalReadError("SciPy is required to read MATLAB signals") from exc
    options = spec.options
    key = str(options.get("data_key", "val"))
    raw_names = tuple(str(value) for value in options.get("channel_names", []))
    if not raw_names:
        raise SignalReadError("physionet_mat requires signal.options.channel_names")
    try:
        data = np.asarray(loadmat(path)[key], dtype=np.float64)
    except Exception as exc:
        raise SignalReadError(f"Cannot read MATLAB signal {path.name}: {exc}") from exc
    if data.shape[0] < len(raw_names):
        raise SignalReadError("MATLAB signal has fewer rows than configured channel names")
    data = data[: len(raw_names)]
    matches = resolve_channels(raw_names, channels)
    return _derive(
        _scale_to_uv(data, str(options.get("input_unit", "uV"))),
        raw_names,
        float(options.get("sfreq", 200.0)),
        matches,
        None,
    )


def _load_dod_hdf5(path: Path, spec: SignalSpec, channels: Sequence[ChannelSpec]) -> SignalRecord:
    try:
        import h5py
    except ImportError as exc:
        raise SignalReadError("h5py is required to read DOD HDF5 signals") from exc
    variant = str(spec.options.get("variant", "auto"))
    if variant == "auto":
        variant = "dod-o" if "dod-o" in path.as_posix().lower() else "dod-h"
    try:
        with h5py.File(path, "r") as handle:
            if variant == "dod-o":
                values = {
                    "C3_M2": np.asarray(handle["signals/eeg/C3_M2"]),
                    "C4_M1": np.asarray(handle["signals/eeg/C4_M1"]),
                    "F3_M2": np.asarray(handle["signals/eeg/F3_M2"]),
                    "O1_M2": np.asarray(handle["signals/eeg/O1_M2"]),
                    "O2_M1": np.asarray(handle["signals/eeg/O2_M1"]),
                    "F4_M1": np.asarray(handle["signals/eeg/F4_O2"])
                    - np.asarray(handle["signals/eeg/O2_M1"]),
                    "EOG1": np.asarray(handle["signals/eog/EOG1"]),
                    "EOG2": np.asarray(handle["signals/eog/EOG2"]),
                    "EMG": np.asarray(handle["signals/emg/EMG"]),
                }
            elif variant == "dod-h":
                values = {
                    "C3_M2": np.asarray(handle["signals/eeg/C3_M2"]),
                    "F3_M2": np.asarray(handle["signals/eeg/F3_M2"]),
                    "F4_M1": np.asarray(handle["signals/eeg/F4_M1"]),
                    "O1_M2": -np.asarray(handle["signals/eeg/FP1_O1"]),
                    "O2_M1": -np.asarray(handle["signals/eeg/FP2_O2"]),
                    "EOG1": np.asarray(handle["signals/eog/EOG1"]),
                    "EOG2": np.asarray(handle["signals/eog/EOG2"]),
                    "EMG": np.asarray(handle["signals/emg/EMG"]),
                }
            else:
                raise SignalReadError(f"Unsupported DOD variant: {variant}")
    except Exception as exc:
        if isinstance(exc, SignalReadError):
            raise
        raise SignalReadError(f"Cannot read DOD HDF5 signal {path.name}: {exc}") from exc
    raw_names = tuple(values)
    data = np.stack([np.asarray(values[name]).reshape(-1) for name in raw_names])
    matches = resolve_channels(raw_names, channels)
    return _derive(
        _scale_to_uv(data, str(spec.options.get("input_unit", "uV"))),
        raw_names,
        float(spec.options.get("sfreq", 250.0)),
        matches,
        None,
    )


def load_signal(
    path: str | Path, spec: SignalSpec, channels: Sequence[ChannelSpec]
) -> SignalRecord:
    path = Path(path)
    readers: dict[str, Any] = {
        "edf": _load_edf,
        "npz": _load_npz,
        "physionet_mat": _load_physionet_mat,
        "dod_hdf5": _load_dod_hdf5,
    }
    try:
        reader = readers[spec.reader]
    except KeyError as exc:
        raise SignalReadError(f"Unsupported signal reader: {spec.reader}") from exc
    record = reader(path, spec, channels)
    if record.sfreq <= 0 or record.data_uv.shape[1] == 0:
        raise SignalReadError("Signal reader returned an invalid sampling rate or no samples")
    return record
