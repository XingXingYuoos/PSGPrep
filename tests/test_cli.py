from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout

from psgprep.cli import main
import psgprep


class CliTests(unittest.TestCase):
    def test_public_python_api(self) -> None:
        self.assertTrue(callable(psgprep.load_profile))
        self.assertTrue(callable(psgprep.run_pipeline))

    def test_profiles_json(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            code = main(["profiles", "--json"])
        self.assertEqual(code, 0)
        rows = json.loads(output.getvalue())
        self.assertGreaterEqual(len(rows), 20)
        self.assertIn("validation_status", rows[0])


if __name__ == "__main__":
    unittest.main()
