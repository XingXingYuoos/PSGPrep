"""Filtering, resampling, epoch alignment, normalization, and QC."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
from typing import Any

import numpy as np
from scipy import signal as scipy_signal

from .errors import ProcessingError
from .models import AnnotationRecord, ProcessedRecord, ProcessingSpec, SignalRecord


def _filter_channel(
    values: np.ndarray,
    sfreq: float,
    low: float | None,
    high: float | None,
    line_frequency: float | None,
) -> np.ndarray:
    output = np.asarray(values, dtype=np.float64)
    nyquist = sfreq / 2.0
    if low is not None and low >= nyquist:
        raise ProcessingError(f"Low cutoff {low} Hz is not below Nyquist {nyquist} Hz")
    if high is not None and high >= nyquist:
        raise ProcessingError(f"High cutoff {high} Hz is not below Nyquist {nyquist} Hz")
    if low is not None or high is not None:
        if low is not None and high is not None:
            sos = scipy_signal.butter(4, [low, high], btype="bandpass", fs=sfreq, output="sos")
        elif low is not None:
            sos = scipy_signal.butter(4, low, btype="highpass", fs=sfreq, output="sos")
        else:
            sos = scipy_signal.butter(4, high, btype="lowpass", fs=sfreq, output="sos")
        try:
            output = scipy_signal.sosfiltfilt(sos, output)
        except ValueError as exc:
            raise ProcessingError(f"Signal is too short for zero-phase filtering: {exc}") from exc
    if line_frequency is not None and 0 < line_frequency < nyquist:
        b, a = scipy_signal.iirnotch(line_frequency, 30.0, fs=sfreq)
        try:
            output = scipy_signal.filtfilt(b, a, output)
        except ValueError as exc:
            raise ProcessingError(f"Signal is too short for notch filtering: {exc}") from exc
    return output


def _resample(data: np.ndarray, source: float, target: float) -> np.ndarray:
    if np.isclose(source, target, rtol=0, atol=1e-9):
        return data
    ratio = Fraction(target / source).limit_denominator(10_000)
    resampled = scipy_signal.resample_poly(data, ratio.numerator, ratio.denominator, axis=-1)
    expected = int(round(data.shape[-1] * target / source))
    if resampled.shape[-1] > expected:
        resampled = resampled[..., :expected]
    elif resampled.shape[-1] < expected:
        pad = expected - resampled.shape[-1]
        resampled = np.pad(resampled, ((0, 0), (0, pad)), mode="edge")
    return resampled


def _channel_qc(data: np.ndarray, channels: tuple[str, ...]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for index, channel in enumerate(channels):
        values = data[index]
        q25, q75 = np.percentile(values, [25, 75])
        differences = np.diff(values)
        result[channel] = {
            "mean_uv": float(np.mean(values)),
            "std_uv": float(np.std(values)),
            "iqr_uv": float(q75 - q25),
            "minimum_uv": float(np.min(values)),
            "maximum_uv": float(np.max(values)),
            "flat_diff_fraction": float(np.mean(np.isclose(differences, 0.0)))
            if differences.size
            else 1.0,
        }
    return result


def _normalize(x: np.ndarray, method: str) -> np.ndarray:
    if method == "none":
        return x
    if method == "recording_zscore":
        mean = x.mean(axis=(0, 2), keepdims=True)
        std = x.std(axis=(0, 2), keepdims=True)
    elif method == "epoch_zscore":
        mean = x.mean(axis=2, keepdims=True)
        std = x.std(axis=2, keepdims=True)
    else:
        raise ProcessingError(f"Unsupported normalization method: {method}")
    if np.any(std < 1e-12):
        raise ProcessingError("Cannot z-score a constant channel")
    return (x - mean) / std


def preprocess_record(
    signal: SignalRecord,
    annotation: AnnotationRecord | None,
    spec: ProcessingSpec,
) -> ProcessedRecord:
    if signal.data_uv.ndim != 2:
        raise ProcessingError("Signal data must have shape [channels, samples]")
    if not np.isfinite(signal.data_uv).all():
        raise ProcessingError("Signal contains NaN or infinite values")

    filtered: list[np.ndarray] = []
    for values, kind in zip(signal.data_uv, signal.channel_kinds, strict=True):
        low, high = spec.filters.get(kind, (None, None))
        filtered.append(_filter_channel(values, signal.sfreq, low, high, spec.line_frequency))
    data = np.stack(filtered)
    data = _resample(data, signal.sfreq, spec.target_sfreq)
    if spec.clip_uv is not None:
        data = np.clip(data, spec.clip_uv[0], spec.clip_uv[1])

    samples_per_epoch = int(round(spec.target_sfreq * spec.epoch_seconds))
    if samples_per_epoch <= 0:
        raise ProcessingError("samples_per_epoch resolved to zero")

    labels: np.ndarray
    if annotation is None:
        n_epochs = data.shape[1] // samples_per_epoch
        labels = np.full(n_epochs, spec.unknown_stage, dtype=np.int8)
        offset_samples = 0
    else:
        if not np.isclose(annotation.epoch_seconds, spec.epoch_seconds, atol=1e-6):
            raise ProcessingError(
                f"Annotation epoch={annotation.epoch_seconds}s does not match "
                f"profile epoch={spec.epoch_seconds}s"
            )
        labels = np.asarray(annotation.labels, dtype=np.int8)
        if annotation.offset_seconds >= 0:
            offset_samples = int(round(annotation.offset_seconds * spec.target_sfreq))
        else:
            drop_labels = int(np.ceil(-annotation.offset_seconds / spec.epoch_seconds))
            labels = labels[drop_labels:]
            offset_samples = int(
                round(
                    (annotation.offset_seconds + drop_labels * spec.epoch_seconds)
                    * spec.target_sfreq
                )
            )
            offset_samples = max(0, offset_samples)
    if offset_samples >= data.shape[1]:
        raise ProcessingError("Annotation offset starts after the signal ends")
    data = data[:, offset_samples:]

    n_signal_epochs = data.shape[1] // samples_per_epoch
    if annotation is None:
        n_epochs = n_signal_epochs
    else:
        mismatch = n_signal_epochs - len(labels)
        if spec.alignment_policy == "strict" and abs(mismatch) > spec.max_epoch_mismatch:
            raise ProcessingError(
                f"Signal/annotation mismatch is {mismatch} epochs "
                f"(signal={n_signal_epochs}, annotation={len(labels)})"
            )
        n_epochs = min(n_signal_epochs, len(labels))
    if n_epochs <= 0:
        raise ProcessingError("No complete aligned epoch remains")
    data = data[:, : n_epochs * samples_per_epoch]
    labels = labels[:n_epochs]
    x: np.ndarray = data.reshape(data.shape[0], n_epochs, samples_per_epoch).transpose(1, 0, 2)

    if spec.trim_unknown_edges:
        known = np.flatnonzero(labels != spec.unknown_stage)
        if not known.size:
            raise ProcessingError("All aligned epochs are UNKNOWN")
        start, stop = int(known[0]), int(known[-1]) + 1
        x = x[start:stop]
        labels = labels[start:stop]

    if spec.wake_trim_minutes is not None:
        sleep = np.flatnonzero(np.isin(labels, [1, 2, 3, 4]))
        if not sleep.size:
            raise ProcessingError("Wake trimming requested but no sleep epoch is present")
        buffer_epochs = int(round(spec.wake_trim_minutes * 60.0 / spec.epoch_seconds))
        start = max(0, int(sleep[0]) - buffer_epochs)
        stop = min(len(labels), int(sleep[-1]) + 1 + buffer_epochs)
        x = x[start:stop]
        labels = labels[start:stop]

    if len(labels) < spec.min_epochs:
        raise ProcessingError(f"Only {len(labels)} epochs remain; minimum is {spec.min_epochs}")
    known_labels = labels[labels != spec.unknown_stage]
    distinct = len(set(int(value) for value in known_labels))
    if distinct < spec.min_distinct_stages:
        raise ProcessingError(
            f"Only {distinct} canonical sleep stages are present; "
            f"minimum is {spec.min_distinct_stages}"
        )
    unknown_fraction = float(np.mean(labels == spec.unknown_stage))
    if unknown_fraction > spec.max_unknown_fraction:
        raise ProcessingError(
            f"UNKNOWN fraction {unknown_fraction:.3f} exceeds {spec.max_unknown_fraction:.3f}"
        )

    qc_channel_data = x.transpose(1, 0, 2).reshape(x.shape[1], -1)
    x = _normalize(x, spec.normalization).astype(np.float32, copy=False)
    labels = labels.astype(np.int8, copy=False)
    label_counts = Counter(int(value) for value in labels)
    qc = {
        "source_sfreq": float(signal.sfreq),
        "target_sfreq": float(spec.target_sfreq),
        "offset_samples": int(offset_samples),
        "n_epochs": int(len(labels)),
        "label_counts": {str(key): int(label_counts.get(key, 0)) for key in range(6)},
        "raw_label_counts": {} if annotation is None else dict(annotation.raw_label_counts),
        "unknown_fraction": unknown_fraction,
        "normalization": spec.normalization,
        "wake_trim_minutes": spec.wake_trim_minutes,
        "channel_statistics_before_normalization": _channel_qc(qc_channel_data, signal.channels),
    }
    return ProcessedRecord(
        x=x,
        y=labels,
        sfreq=spec.target_sfreq,
        epoch_seconds=spec.epoch_seconds,
        channels=signal.channels,
        channel_kinds=signal.channel_kinds,
        channel_matches=signal.matches,
        qc=qc,
    )
