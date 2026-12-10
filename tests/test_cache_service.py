import json
from datetime import datetime, timedelta

from src.backend.services.cache_service import CacheManager


def test_cache_memory_and_disk_round_trip(tmp_path):
    cache = CacheManager(max_size_mb=1, disk_cache_dir=tmp_path)
    payload = {"title": "lesson", "steps": [{"say": "hello", "text": "world"}]}
    assert cache.set("lesson-key", payload) is True
    assert cache.get("lesson-key") == payload

    restored = CacheManager(max_size_mb=1, disk_cache_dir=tmp_path)
    assert restored.get("lesson-key") == payload


def test_cache_expires_disk_entry(tmp_path):
    cache = CacheManager(max_size_mb=1, disk_cache_dir=tmp_path)
    cache.set("expiring", {"title": "old"}, ttl_seconds=60)
    path = cache.lessons_dir / f"{cache._hash_key('expiring')}.json"
    envelope = json.loads(path.read_text(encoding="utf-8"))
    envelope["expires_at"] = (datetime.now() - timedelta(days=1)).isoformat()
    path.write_text(json.dumps(envelope), encoding="utf-8")

    fresh = CacheManager(max_size_mb=1, disk_cache_dir=tmp_path)
    assert fresh.get("expiring") is None
    assert not path.exists()


def test_cache_clear_removes_memory_and_disk(tmp_path):
    cache = CacheManager(max_size_mb=1, disk_cache_dir=tmp_path)
    cache.set("key", {"value": 1})
    cache.clear()
    assert cache.get("key") is None
    assert not list(cache.lessons_dir.glob("*.json"))
