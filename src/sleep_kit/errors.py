"""Public exception hierarchy used by SleepKit PSG."""


class SleepKitError(Exception):
    """Base class for expected, user-actionable SleepKit PSG failures."""


class ConfigurationError(SleepKitError):
    """A dataset profile is incomplete or inconsistent."""


class PairingError(SleepKitError):
    """PSG and annotation files cannot be paired unambiguously."""


class ChannelResolutionError(SleepKitError):
    """Required channels cannot be resolved unambiguously."""


class AnnotationError(SleepKitError):
    """Sleep-stage annotations cannot be parsed or mapped."""


class SignalReadError(SleepKitError):
    """A signal file cannot be read under its declared contract."""


class ProcessingError(SleepKitError):
    """Signal/annotation alignment or preprocessing failed."""


class OutputValidationError(SleepKitError):
    """Generated artifacts do not satisfy the output contract."""


# Compatibility for code written against PSGPrep 2.0.
PSGPrepError = SleepKitError
