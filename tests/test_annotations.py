from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np

from sleep_kit.annotations import read_annotation
from sleep_kit.models import AnnotationSpec


class AnnotationTests(unittest.TestCase):
    def test_nsrr_xml_numeric_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "record.xml"
            path.write_text(
                "<PSGAnnotation><SleepStages>"
                "<SleepStage>0</SleepStage><SleepStage>1</SleepStage>"
                "<SleepStage>4</SleepStage><SleepStage>5</SleepStage>"
                "</SleepStages></PSGAnnotation>",
                encoding="utf-8",
            )
            spec = AnnotationSpec(
                reader="nsrr_xml",
                glob="*.xml",
                stage_map={"0": 0, "1": 1, "4": 3, "5": 4},
            )
            result = read_annotation(path, spec)
            np.testing.assert_array_equal(result.labels, [0, 1, 3, 4])
            self.assertEqual(result.raw_label_counts["0"], 1)

    def test_event_table_uses_markers_and_expands_durations(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "events.tsv"
            path.write_text(
                "onset\tduration\tlabel\n"
                "0\t0\tLights Off\n"
                "0\t30\tWake\n"
                "30\t60\tN1\n"
                "90\t30\tREM\n"
                "120\t0\tLights On\n",
                encoding="utf-8",
            )
            spec = AnnotationSpec(
                reader="event_table",
                glob="*.tsv",
                options={
                    "delimiter": "\t",
                    "skip_rows": 1,
                    "onset_column": 0,
                    "duration_column": 1,
                    "label_column": 2,
                    "start_markers": ["Lights Off"],
                    "end_markers": ["Lights On"],
                    "use_markers": True,
                    "epoch_seconds": 30,
                },
            )
            result = read_annotation(path, spec)
            np.testing.assert_array_equal(result.labels, [0, 1, 1, 4])
            self.assertEqual(result.offset_seconds, 0)

    def test_epoch_table_numeric_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "stages.txt"
            path.write_text("header\n0\n1\n5\n", encoding="utf-8")
            spec = AnnotationSpec(
                reader="epoch_table",
                glob="*.txt",
                stage_map={"0": 0, "1": 1, "5": 4},
                options={"skip_rows": 1, "label_column": 0},
            )
            result = read_annotation(path, spec)
            np.testing.assert_array_equal(result.labels, [0, 1, 4])


if __name__ == "__main__":
    unittest.main()
