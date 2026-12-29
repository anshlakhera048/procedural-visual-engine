"""Engine exception types."""


class EngineError(Exception):
    """Base class for all engine errors."""


class ConfigError(EngineError, ValueError):
    """Raised when a render configuration is invalid."""


class ThemeNotFoundError(EngineError, KeyError):
    """Raised when an unregistered theme is requested."""


class EncoderError(EngineError, RuntimeError):
    """Raised when FFmpeg is missing or encoding fails."""


class FrameValidationError(EngineError, ValueError):
    """Raised when a theme returns an invalid frame."""
