"""Backward-compatible import for AIEngine; implementation lives in backend.services."""
from src.backend.services.ai_service import AIEngine

__all__ = ["AIEngine"]
