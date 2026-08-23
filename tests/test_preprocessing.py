from __future__ import annotations

import unittest
from dataclasses import replace

import numpy as np

from sleep_kit.errors import ProcessingError
from sleep_kit.models import (
    AnnotationRecord,
    ChannelMatch,
    ProcessingSpec,
    SignalRecord,
)
from sleep_kit.preprocessing import preprocess_record


def _inputs(n_epochs: int = 12):
    sfreq = 10.0
    samples = int(n_epochs * 30 * sfreq)
    time = np.arange(samples) / sfreq
    data = np.stack([20 * np.sin(2 * np.pi * 1.0 * time), 8 * np.cos(2 * np.pi * 0.2 * time)])
    matches = (
        ChannelMatch("EEG", "eeg", "EEG", None, True),
        ChannelMatch("EOG", "eog", "EOG", None, True),
    )
    signal = SignalRecord(data, sfreq, ("EEG", "EOG"), ("eeg", "eog"), matches)
    labels = np.asarray(([0, 1, 2, 3, 4, 2] * 2)[:n_epochs], dtype=np.int8)
    annotation = AnnotationRecord(labels, 0.0, 30.0, {})
    processing = ProcessingSpec(
        target_sfreq=10.0,
        filters={"eeg": (None, None), "eog": (None, None)},
        line_frequency=None,
        normalization="none",
        min_epochs=5,
        min_distinct_stages=3,
        max_epoch_mismatch=0,
    )
    return signal, annotation, processing


class PreprocessingTests(unittest.TestCase):
    def test_shape_labels_and_dtype(self) -> None:
        signal, annotation, processing = _inputs()
        result = preprocess_record(signal, annotation, processing)
        self.assertEqual(result.x.shape, (12, 2, 300))
        self.assertEqual(result.x.dtype, np.float32)
        self.assertEqual(result.y.dtype, np.int8)
        self.assertEqual(result.qc["label_counts"]["4"], 2)
        self.assertEqual(result.qc["raw_label_counts"], {})

    def test_recording_zscore_is_explicit(self) -> None:
        signal, annotation, processing = _inputs()
        result = preprocess_record(
            signal, annotation, replace(processing, normalization="recording_zscore")
        )
        np.testing.assert_allclose(result.x.mean(axis=(0, 2)), 0.0, atol=1e-5)
        np.testing.assert_allclose(result.x.std(axis=(0, 2)), 1.0, atol=1e-5)

    def test_strict_mismatch_fails(self) -> None:
        signal, annotation, processing = _inputs()
        annotation.labels = annotation.labels[:-2]
        with self.assertRaises(ProcessingError):
            preprocess_record(signal, annotation, processing)

    def test_unknown_edges_are_trimmed(self) -> None:
        signal, annotation, processing = _inputs()
        annotation.labels[0] = 5
        annotation.labels[-1] = 5
        result = preprocess_record(signal, annotation, processing)
        self.assertEqual(len(result.y), 10)
        self.assertNotEqual(result.y[0], 5)
        self.assertNotEqual(result.y[-1], 5)

    def test_wake_is_bounded_around_sleep(self) -> None:
        signal, annotation, processing = _inputs(n_epochs=12)
        annotation.labels[:] = np.asarray([0, 0, 0, 1, 2, 3, 4, 2, 0, 0, 0, 0])
        result = preprocess_record(
            signal,
            annotation,
            replace(processing, wake_trim_minutes=0.5),
        )
        # 0.5 minute at 30 seconds/epoch retains one Wake epoch on each side.
        np.testing.assert_array_equal(result.y, [0, 1, 2, 3, 4, 2, 0])


if __name__ == "__main__":
    unittest.main()
