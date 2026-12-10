"""Backward-compatible import for CacheManager; implementation lives in backend.services."""
from src.backend.services.cache_service import CacheManager

__all__ = ["CacheManager"]
