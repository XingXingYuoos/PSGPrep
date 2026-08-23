"""Compatibility command for the PSGPrep 2.0 CLI."""

from __future__ import annotations

import warnings

from sleep_kit.cli import main as _main


def main(argv: list[str] | None = None) -> int:
    """Run the canonical CLI under its deprecated command name."""

    warnings.warn(
        "The 'psgprep' command is deprecated; use 'sleepkit-psg' instead",
        FutureWarning,
        stacklevel=1,
    )
    return _main(argv, prog="psgprep")
