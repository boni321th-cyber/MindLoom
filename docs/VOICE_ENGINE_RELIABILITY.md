# Voice Engine Reliability

- Narration cache identity uses SHA-256 over normalized text, voice, rate, pitch, volume and cache schema.
- Writes go to a unique temporary file and are atomically renamed only after a non-empty MP3 is produced.
- Provider exceptions and timeouts are surfaced in `last_error`; a stale unrelated sample is never returned as if it were the requested narration.
- Per-key locks prevent duplicate simultaneous generation for the same cache key in one process.
- The synchronous `generate_voice(text, lang)` interface is retained for existing callers.

Limitations: Edge-TTS requires network access and provider availability. A timed-out daemon worker may finish after the caller returns; its temporary file is not promoted to the cache. Locks are process-local, not distributed across multiple workers.
