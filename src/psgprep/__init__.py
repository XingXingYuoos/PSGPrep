"""Compatibility namespace for PSGPrep 2.0 users."""

from __future__ import annotations

import warnings

warnings.warn(
    "The 'psgprep' import is deprecated; use 'sleep_kit' instead",
    DeprecationWarning,
    stacklevel=2,
)

from sleep_kit import *  # noqa: F401,F403,E402
from sleep_kit import __all__ as __all__  # noqa: E402
from sleep_kit import __version__ as __version__  # noqa: E402
