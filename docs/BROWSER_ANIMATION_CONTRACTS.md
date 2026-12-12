# Browser Animation and Synchronization Contracts

## Handwriting canvas
- Audio media time is the only progress clock.
- Initial render and media events schedule a frame; continuous animation frames are scheduled only while audio is playing.
- Pause, seek, metadata and end events repaint from the media element's current time.
- The audio element does not autoplay; browser autoplay restrictions and user intent are respected.
- Hidden tabs cancel the outstanding frame and repaint when visible.

## Lesson player
- The render loop updates typing and graph progress while narration is playing.
- A paused or ended audio element does not continuously schedule animation frames.
- Media events request a single repaint so pause, seek and end states are reflected.

These are source-level contracts. Real browser behavior, mobile audio policy, accessibility and timing accuracy still require Playwright/browser validation on target devices.
