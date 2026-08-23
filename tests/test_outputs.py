from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np

from sleep_kit.outputs import validate_output


class OutputValidationTests(unittest.TestCase):
    def test_empty_output_is_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            report = validate_output(Path(folder))
        self.assertFalse(report.valid)
        self.assertIn("no record NPZ", report.errors[0])

    def test_corrupt_record_reports_filename_without_raising(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            records = root / "records"
            records.mkdir()
            np.savez_compressed(
                records / "broken.npz",
                x=np.zeros((2, 100), dtype=np.float64),
                y=np.asarray([0, 1], dtype=np.int8),
            )
            report = validate_output(root)
        self.assertFalse(report.valid)
        self.assertTrue(any("broken.npz" in error for error in report.errors))


if __name__ == "__main__":
    unittest.main()
