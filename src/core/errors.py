"""Stable application exceptions shared across layers."""

class MindLoomError(Exception):
    """Base exception for expected application failures."""

class ConfigurationError(MindLoomError):
    """Raised when required configuration is missing or invalid."""

class EngineUnavailableError(MindLoomError):
    """Raised when no suitable subject engine can handle a request."""

class LessonValidationError(MindLoomError):
    """Raised when a generated lesson does not match the lesson contract."""
