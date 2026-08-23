"""Auditable polysomnography preprocessing for sleep-staging workflows."""

__version__ = "2.1.0"

from .api import fast_preprocess, list_profiles, preprocess, scan
from .config import list_builtin_profiles, load_profile
from .errors import (
    AnnotationError,
    ChannelResolutionError,
    ConfigurationError,
    OutputValidationError,
    PairingError,
    ProcessingError,
    SignalReadError,
    SleepKitError,
)
from .models import (
    DatasetProfile,
    DiscoveryReport,
    ProcessedRecord,
    RecordPair,
    RunOptions,
    RunSummary,
    ValidationReport,
)
from .outputs import validate_output
from .pipeline import run_pipeline

__all__ = [
    "AnnotationError",
    "ChannelResolutionError",
    "ConfigurationError",
    "DatasetProfile",
    "DiscoveryReport",
    "OutputValidationError",
    "PairingError",
    "ProcessedRecord",
    "ProcessingError",
    "RecordPair",
    "RunOptions",
    "RunSummary",
    "SignalReadError",
    "SleepKitError",
    "ValidationReport",
    "fast_preprocess",
    "list_builtin_profiles",
    "list_profiles",
    "load_profile",
    "preprocess",
    "run_pipeline",
    "scan",
    "validate_output",
    "__version__",
]
