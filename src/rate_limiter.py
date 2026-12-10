"""Backward-compatible import for RateLimiter; implementation lives in backend.services."""
from src.backend.services.rate_limit_service import RateLimiter

__all__ = ["RateLimiter"]
