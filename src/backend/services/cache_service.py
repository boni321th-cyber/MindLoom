"""Bounded two-tier lesson cache with TTL and atomic disk writes."""

import hashlib
import json
import threading
import time
from collections import OrderedDict
from datetime import datetime, timedelta
from pathlib import Path


class CacheManager:
    """Thread-safe LRU memory cache backed by persistent JSON lesson files."""

    def __init__(self, max_size_mb=1000, disk_cache_dir="cache", max_disk_size_mb=250, max_disk_files=2000, cleanup_interval=25):
        self.max_size_bytes = max(1, int(float(max_size_mb) * 1024 * 1024))
        self.max_disk_bytes = max(1, int(float(max_disk_size_mb) * 1024 * 1024))
        self.max_disk_files = max(1, int(max_disk_files))
        self.cleanup_interval = max(1, int(cleanup_interval))
        self._writes_since_cleanup = 0
        self._disk_lock = threading.RLock()
        self.memory_cache = OrderedDict()
        self.memory_bytes = 0
        self.lock = threading.RLock()
        self._factory_locks = {}
        self.base_dir = Path(disk_cache_dir)
        self.lessons_dir = self.base_dir / "lessons"
        self.audio_dir = self.base_dir / "audio"
        self.lessons_dir.mkdir(parents=True, exist_ok=True)
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    def _hash_key(self, key: str) -> str:
        return hashlib.sha256(str(key).encode("utf-8")).hexdigest()

    @staticmethod
    def _size(value) -> int:
        try:
            return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        except (TypeError, ValueError):
            return 0

    def get(self, key: str):
        h_key = self._hash_key(key)
        with self.lock:
            item = self.memory_cache.get(h_key)
            if item is not None:
                if item["expires"] and datetime.now() > item["expires"]:
                    self.memory_bytes -= item["size"]
                    del self.memory_cache[h_key]
                else:
                    self.memory_cache.move_to_end(h_key)
                    return item["value"]

        disk_file = self.lessons_dir / f"{h_key}.json"
        if disk_file.exists():
            try:
                with disk_file.open("r", encoding="utf-8") as handle:
                    data = json.load(handle)
                if isinstance(data, dict) and "_mindloom_cache_value" in data:
                    expires_at = data.get("expires_at")
                    if expires_at and datetime.now() > datetime.fromisoformat(expires_at):
                        disk_file.unlink(missing_ok=True)
                        return None
                    value = data["_mindloom_cache_value"]
                    ttl = max(1, int((datetime.fromisoformat(expires_at) - datetime.now()).total_seconds())) if expires_at else None
                    self.set(key, value, ttl_seconds=ttl)
                    return value
                # Backward compatibility with legacy cache files.
                self.set(key, data, ttl_seconds=86400)
                return data
            except (OSError, json.JSONDecodeError, TypeError, ValueError):
                return None
        return None

    def set(self, key: str, value, ttl_seconds=86400):
        h_key = self._hash_key(key)
        serialized = None
        try:
            serialized = json.dumps(value, ensure_ascii=False, indent=2)
        except (TypeError, ValueError):
            return False

        size = len(serialized.encode("utf-8"))
        expires = datetime.now() + timedelta(seconds=ttl_seconds) if ttl_seconds else None
        with self.lock:
            previous = self.memory_cache.pop(h_key, None)
            if previous:
                self.memory_bytes -= previous["size"]
            if size <= self.max_size_bytes:
                self.memory_cache[h_key] = {"value": value, "expires": expires, "size": size}
                self.memory_bytes += size
                while self.memory_bytes > self.max_size_bytes and self.memory_cache:
                    _, removed = self.memory_cache.popitem(last=False)
                    self.memory_bytes -= removed["size"]

        expires_at = expires.isoformat() if expires else None
        envelope = json.dumps(
            {"_mindloom_cache_value": value, "expires_at": expires_at},
            ensure_ascii=False,
            indent=2,
        )
        disk_file = self.lessons_dir / f"{h_key}.json"
        temporary = disk_file.with_suffix(".json.tmp")
        try:
            with self._disk_lock:
                temporary.write_text(envelope, encoding="utf-8")
                temporary.replace(disk_file)
                self._writes_since_cleanup += 1
                if self._writes_since_cleanup >= self.cleanup_interval:
                    self.cleanup_disk()
            return True
        except OSError:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            return False

    def cleanup_disk(self):
        """Remove expired cache entries and enforce disk byte/file limits safely."""
        with self._disk_lock:
            now = datetime.now()
            files = []
            total = 0
            for path in self.lessons_dir.glob("*.json"):
                try:
                    size = path.stat().st_size
                    with path.open("r", encoding="utf-8") as handle:
                        payload = json.load(handle)
                    expiry = payload.get("expires_at") if isinstance(payload, dict) else None
                    if expiry and now > datetime.fromisoformat(expiry):
                        path.unlink(missing_ok=True)
                        continue
                    files.append((path.stat().st_mtime, path, size))
                    total += size
                except (OSError, json.JSONDecodeError, TypeError, ValueError):
                    try:
                        path.unlink(missing_ok=True)
                    except OSError:
                        pass
            files.sort(key=lambda item: item[0])
            while files and (total > self.max_disk_bytes or len(files) > self.max_disk_files):
                _, path, size = files.pop(0)
                try:
                    path.unlink(missing_ok=True)
                    total -= size
                except OSError:
                    pass
            for temporary in self.lessons_dir.glob("*.json.tmp"):
                try:
                    if time.time() - temporary.stat().st_mtime > 300:
                        temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            self._writes_since_cleanup = 0

    def get_or_create(self, key: str, factory, ttl_seconds=86400):
        """Return a cached value or create it once per key across concurrent callers."""
        if not callable(factory):
            raise TypeError("factory must be callable")
        cached = self.get(key)
        if cached is not None:
            return cached

        h_key = self._hash_key(key)
        with self.lock:
            entry = self._factory_locks.get(h_key)
            if entry is None:
                factory_lock = threading.Lock()
                users = 1
            else:
                factory_lock, users = entry
                users += 1
            self._factory_locks[h_key] = (factory_lock, users)

        try:
            with factory_lock:
                cached = self.get(key)
                if cached is not None:
                    return cached
                value = factory()
                self.set(key, value, ttl_seconds=ttl_seconds)
                return value
        finally:
            with self.lock:
                entry = self._factory_locks.get(h_key)
                if entry is not None:
                    current_lock, users = entry
                    if users <= 1:
                        self._factory_locks.pop(h_key, None)
                    else:
                        self._factory_locks[h_key] = (current_lock, users - 1)

    def clear(self):
        with self.lock:
            self.memory_cache.clear()
            self.memory_bytes = 0
        try:
            for file_path in self.lessons_dir.glob("*.json"):
                file_path.unlink(missing_ok=True)
            for file_path in self.lessons_dir.glob("*.json.tmp"):
                file_path.unlink(missing_ok=True)
        except OSError:
            pass
