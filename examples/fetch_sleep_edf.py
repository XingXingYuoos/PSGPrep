#!/usr/bin/env python3
"""Download one public Sleep-EDF cassette record through MNE."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    """Fetch subject 0, recording 1, and print the local paths."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="download/cache directory; existing verified MNE downloads are reused",
    )
    args = parser.parse_args(argv)
    output = args.output.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    from mne.datasets.sleep_physionet.age import fetch_data

    records = fetch_data(subjects=[0], recording=[1], path=output, on_missing="raise")
    paths = [Path(path) for record in records for path in record]
    result = {
        "dataset": "Sleep-EDF Expanded sleep cassette",
        "records": len(records),
        "files": [path.relative_to(output).as_posix() for path in paths],
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
