import json
import threading
import hashlib
from pathlib import Path
from datetime import datetime, timedelta

class CacheManager:
    """
    Two-Tier Cache Manager: Ultra-fast thread-safe memory cache + persistent disk cache.
    Optimized for high-concurrency educational platforms.
    """
    def __init__(self, max_size_mb=1000, disk_cache_dir="cache"):
        self.memory_cache = {}
        self.max_size_mb = max_size_mb
        self.lock = threading.Lock()
        
        # Disk paths
        self.base_dir = Path(disk_cache_dir)
        self.lessons_dir = self.base_dir / "lessons"
        self.audio_dir = self.base_dir / "audio"
        
        self.lessons_dir.mkdir(parents=True, exist_ok=True)
        self.audio_dir.mkdir(parents=True, exist_ok=True)
    
    def _hash_key(self, key: str) -> str:
        return hashlib.md5(key.encode('utf-8')).hexdigest()

    def get(self, key: str):
        """Retrieve from memory cache first, then disk cache if available."""
        h_key = self._hash_key(key)
        
        # 1. Check memory cache
        with self.lock:
            if h_key in self.memory_cache:
                item = self.memory_cache[h_key]
                if item['expires'] and datetime.now() > item['expires']:
                    del self.memory_cache[h_key]
                else:
                    return item['value']
        
        # 2. Check disk cache
        disk_file = self.lessons_dir / f"{h_key}.json"
        if disk_file.exists():
            try:
                with open(disk_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Restore to memory
                    self.set(key, data, ttl_seconds=86400)
                    return data
            except Exception:
                pass
        
        return None
    
    def set(self, key: str, value, ttl_seconds=86400):
        """Save to memory cache and persist to disk."""
        h_key = self._hash_key(key)
        expires = datetime.now() + timedelta(seconds=ttl_seconds) if ttl_seconds else None
        
        with self.lock:
            self.memory_cache[h_key] = {
                'value': value,
                'expires': expires
            }
        
        # Save to disk asynchronously or safely
        try:
            disk_file = self.lessons_dir / f"{h_key}.json"
            with open(disk_file, 'w', encoding='utf-8') as f:
                json.dump(value, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def clear(self):
        """Flush in-memory and disk cache."""
        with self.lock:
            self.memory_cache.clear()
        try:
            for f in self.lessons_dir.glob("*.json"):
                f.unlink(missing_ok=True)
        except Exception:
            pass

