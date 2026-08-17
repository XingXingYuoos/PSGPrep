"""Public exception hierarchy used by PSGPrep."""


class PSGPrepError(Exception):
    """Base class for expected PSGPrep failures."""


class ConfigurationError(PSGPrepError):
    """A dataset profile is incomplete or inconsistent."""


class PairingError(PSGPrepError):
    """PSG and annotation files cannot be paired unambiguously."""


class ChannelResolutionError(PSGPrepError):
    """Required channels cannot be resolved unambiguously."""


class AnnotationError(PSGPrepError):
    """Sleep-stage annotations cannot be parsed or mapped."""


class SignalReadError(PSGPrepError):
    """A signal file cannot be read under its declared contract."""


class ProcessingError(PSGPrepError):
    """Signal/annotation alignment or preprocessing failed."""


class OutputValidationError(PSGPrepError):
    """Generated artifacts do not satisfy the output contract."""
