import hashlib
import json
import logging
import os
import tempfile
import threading
import time
from collections import OrderedDict
from pathlib import Path

log = logging.getLogger("mindloom.cache")
_MISSING = object()


class CacheManager:
    """Thread-safe two-tier cache: bounded LRU memory + atomic disk files."""

    def __init__(self, disk_cache_dir="cache", max_entries=500,
                 default_ttl=86400, seed_dir=None):
        self._mem = OrderedDict()
        self._lock = threading.Lock()
        self._inflight = {}
        self.max_entries = max_entries
        self.default_ttl = default_ttl

        self.base_dir = Path(disk_cache_dir)
        self.lessons_dir = self.base_dir / "lessons"
        self.audio_dir = self.base_dir / "audio"
        self.seed_dir = Path(seed_dir) if seed_dir else None  # read-only, committed to git

        self.lessons_dir.mkdir(parents=True, exist_ok=True)
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _hash_key(key: str) -> str:
        return hashlib.md5(key.encode("utf-8")).hexdigest()

    # ---- memory tier ----
    def _mem_get(self, h):
        with self._lock:
            item = self._mem.get(h)
            if item is None:
                return _MISSING
            value, expires = item
            if expires and time.time() > expires:
                del self._mem[h]
                return _MISSING
            self._mem.move_to_end(h)  # mark as recently used
            return value

    def _mem_set(self, h, value, ttl):
        expires = time.time() + ttl if ttl else None
        with self._lock:
            self._mem[h] = (value, expires)
            self._mem.move_to_end(h)
            while len(self._mem) > self.max_entries:
                self._mem.popitem(last=False)  # evict least recently used

    # ---- disk tier ----
    def _read_disk(self, h):
        for folder in (self.lessons_dir, self.seed_dir):
            if folder is None:
                continue
            f = folder / f"{h}.json"
            if f.exists():
                try:
                    return json.loads(f.read_text(encoding="utf-8"))
                except Exception:
                    log.warning("Corrupt cache file ignored: %s", f)
        return _MISSING

    def _write_disk(self, h, value):
        target = self.lessons_dir / f"{h}.json"
        tmp = None
        try:
            fd, tmp = tempfile.mkstemp(dir=self.lessons_dir, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(value, f, ensure_ascii=False)
            os.replace(tmp, target)  # atomic: readers never see half a file
        except Exception:
            log.exception("Disk cache write failed: %s", target)
            if tmp and os.path.exists(tmp):
                os.unlink(tmp)

    # ---- public API ----
    def get(self, key: str, default=None):
        h = self._hash_key(key)
        value = self._mem_get(h)
        if value is not _MISSING:
            return value
        value = self._read_disk(h)
        if value is not _MISSING:
            self._mem_set(h, value, self.default_ttl)  # memory only, no disk rewrite
            return value
        return default

    def set(self, key: str, value, ttl_seconds=86400):
        h = self._hash_key(key)
        self._mem_set(h, value, ttl_seconds)
        self._write_disk(h, value)

    def get_or_create(self, key: str, factory, ttl_seconds=86400):
        """Only one thread runs factory() per key; the others wait for its result."""
        value = self.get(key, _MISSING)
        if value is not _MISSING:
            return value

        h = self._hash_key(key)
        with self._lock:
            event = self._inflight.get(h)
            leader = event is None
            if leader:
                event = self._inflight[h] = threading.Event()

        if not leader:
            event.wait(timeout=120)
            value = self.get(key, _MISSING)
            if value is not _MISSING:
                return value
            return factory()  # leader failed or timed out, try ourselves

        try:
            value = factory()
            self.set(key, value, ttl_seconds)
            return value
        finally:
            with self._lock:
                self._inflight.pop(h, None)
            event.set()

    def clear(self):
        with self._lock:
            self._mem.clear()
        for f in self.lessons_dir.glob("*.json"):
            f.unlink(missing_ok=True)