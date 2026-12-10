"""Backward-compatible import for QueueManager; implementation lives in backend.services."""
from src.backend.services.task_queue_service import QueueManager

__all__ = ["QueueManager"]
