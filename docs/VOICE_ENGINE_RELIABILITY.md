# Voice Engine Reliability

- Narration cache identity uses SHA-256 over normalized text, voice, rate, pitch, volume and cache schema.
- Writes go to a unique temporary file and are atomically renamed only after a non-empty MP3 is produced.
- Provider exceptions and timeouts are surfaced in `last_error`; a stale unrelated sample is never returned as if it were the requested narration.
- Per-key locks prevent duplicate simultaneous generation for the same cache key in one process.
- The synchronous `generate_voice(text, lang)` interface is retained for existing callers.

Limitations: Edge-TTS requires network access and provider availability. A timed-out daemon worker may finish after the caller returns; its temporary file is not promoted to the cache. Locks are process-local, not distributed across multiple workers.


## Natural narration quality update (2026-12-18)

- Backend Bengali default changed from the India-locale `bn-IN-TanishaaNeural` to Bangladesh-locale `bn-BD-NabanitaNeural`. `MINDLOOM_BN_VOICE` may select the supported Bangladesh male voice `bn-BD-PradeepNeural` or the explicitly allowed India variants; `MINDLOOM_EN_VOICE` supports the documented English allowlist. Unsupported configured voice names fail at startup rather than silently selecting another accent.
- Removed the forced `+3Hz` pitch, which can make speech sound unnaturally bright; backend generation now uses neutral rate, pitch and volume.
- Browser speech previously forced `rate = 0.88` and selected the first voice with a matching two-letter language prefix. It now uses native rate/pitch/volume, prefers an exact locale match (`bn-BD` / `en-US`), and falls back to the language family only if necessary.
- Browser and backend text normalization preserve paragraph breaks and sentence punctuation for more natural pauses. The lesson-generation prompt now explicitly requests warm, conversational teacher speech rather than written-prose phrasing.
- Updated only the two existing default-voice assertions; no new test cases were added.
- Voice choice and prosody are materially improved, but perceived naturalness still depends on the playback device/browser voice inventory and provider audio. Human listening review on target Android, desktop and mobile browsers remains necessary before claiming production voice quality.


## Concurrent status and text-size hardening (2026-12-18)

- `last_error` now uses thread-local storage behind the same property API, preventing concurrent callers from observing another request's status.
- Raw narration length is checked before normalization, then normalized text is checked again after symbol and pronunciation expansion so the provider-facing text remains within `MAX_TEXT_CHARS`.
- No new tests were added; CI for the commit is pending.


## Language-aware operator pronunciation (2026-12-18)

- `prepare_text(text, lang=...)` now selects Bengali or English operator words based on the requested TTS language. This prevents English narration from unexpectedly speaking Bengali words for `=`, `+`, `×`, `÷`, `−` and `²`.
- Bengali pronunciation substitutions are restricted to Bengali narration. The default language remains Bengali for backward compatibility.
- No new test cases were added; CI for this change is pending.

## Voice audio cache boundary audit (2026-12-18)

The lesson-delivery pipeline rejects narration files larger than 8 MiB, but VoiceEngine previously accepted and cached any non-empty provider output. That mismatch allowed cache entries that could never be delivered and permitted oversized files to accumulate. VoiceEngine now applies the same 8 MiB per-file ceiling to cache hits and newly generated output; oversized generated files are rejected before atomic promotion, and empty/oversized stale entries are discarded. Symlink cache entries are unlinked rather than returned as trusted cache files. This is a per-file bound, not a total cache-quota or eviction policy.
