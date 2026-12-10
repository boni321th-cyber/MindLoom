"""Stable application exceptions shared across layers."""

class MindLoomError(Exception):
    """Base exception for expected application failures."""


class ConfigurationError(MindLoomError, ValueError):
    """Raised when required configuration is missing or invalid."""


class EngineUnavailableError(MindLoomError, RuntimeError):
    """Raised when no suitable subject engine can handle a request."""


class LessonValidationError(MindLoomError, ValueError):
    """Raised when a generated lesson does not match the lesson contract."""
