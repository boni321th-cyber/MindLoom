# MindLoom

MindLoom is an adaptive learning workspace: students ask questions in chat, then follow a lesson on a large teaching board with spoken explanations.

## Product direction

- **One Global AI Engine:** one shared `AIEngine` handles all subjects. Subject and level are contextual guidance, not separate subject-engine services.
- **Chat + teaching board:** a compact conversation panel sits on the left; the main area is a large, readable board on the right.
- **Progressive writing:** lesson board content is revealed gradually while the current explanation is spoken.
- **Voice:** the FastAPI `/api/voice` endpoint generates MP3 narration through the Python Edge-TTS `VoiceEngine`; Bengali and English voice IDs are selected server-side. Voice quality and availability depend on the upstream voice service and network.
- **Step navigation:** students can start, stop, and move through lesson steps.

## Current implementation notes

### Global engine and routing

- `api/index.py` sends the original question, detected subject, language, level, and intent to the shared `AIEngine.generate_lesson()`.
- The API no longer reports execution as deferred to separate subject-engine services.
- `src/engines/question_router.py` keeps the model's clarification suggestion as metadata. A clarification flag by itself does not reject an otherwise usable question.
- Routing still has a genuine failure response if the model cannot produce a usable route. Do not treat the clarification metadata as proof that the question is fully understood.

### Frontend engineering

- `app/page.tsx` provides the responsive chat + board experience.
- `app/globals.css` defines desktop split-pane layout and compact mobile/tablet layouts.
- The board progressively reveals one character at a time at a slow teaching pace while speech synthesis narrates the same step.
- When a lesson response arrives, board writing and voice narration start automatically; after both finish, playback advances through the remaining lesson steps automatically.
- If speech synthesis is unavailable or the browser blocks speech, the board still writes automatically and remains readable; the interface reports unsupported voice where applicable.
- Playback controls remain available to pause, resume from the current step, or restart. Audio playback depends on browser autoplay policy; audio generation depends on the Edge-TTS service and network.
- The current voice provider is Edge-TTS, not browser `SpeechSynthesis`. It uses the configured Bengali and English neural voice IDs; it does not yet provide phoneme/word timestamps.
- Reduced-motion preferences, keyboard focus visibility, semantic labels, scrollable chat history, and touch-friendly controls are included.
- External font downloads are not required; local system font fallbacks keep the interface readable offline.

## Device compatibility targets

| Device class | Layout behavior | Input / output |
|---|---|---|
| Desktop / laptop | Fixed left chat panel + large right board | Keyboard, mouse, browser speech |
| Tablet | Narrower split panes where space permits | Touch targets, scrollable panels |
| Mobile | Chat and board stack vertically; composer remains usable | Touch-first controls, responsive text |
| Assistive settings | Visible focus and reduced-motion support | Semantic regions and status messages |

Voice quality depends on the Edge-TTS upstream service and selected voice. The interface remains usable when audio generation or playback fails.

## Local development

The root Next.js app is the web frontend. The FastAPI service exposes `/api/health` and `/api/lesson`.

1. Install the dependencies listed in `package.json`.
2. Start the FastAPI backend using the repository's configured Python environment.
3. Start the Next.js frontend with `npm run dev`.
4. Configure the AI provider key only in a local environment file or deployment environment; never commit secrets.

## Verification status

- The UI and responsive styles have been updated in this branch.
- GitHub source files were updated directly.
- Build, automated tests, real device/browser rendering, Bengali voice availability, and end-to-end lesson playback must still be verified in the project environment before calling this production-ready.

Release checklist:

- [ ] `npm run build` and TypeScript checks.
- [ ] Desktop, tablet, Android Chrome, iOS Safari, and 320px narrow viewport.
- [ ] Keyboard-only use, focus visibility, and reduced-motion behavior.
- [ ] Bengali and English speech voices, cancellation, and playback on supported browsers.
- [ ] Long lessons, long board text, slow requests, and API error states.
- [ ] Production deployment and browser smoke test.

## Change log

### 2026-12-14

- Added the single Global AI Engine API flow and removed the deferred Subject Engine execution status.
- Changed question routing so a model clarification flag is retained as metadata instead of automatically blocking the question.
- Replaced the centered single-column lesson page with a left chat panel and a large right-side teaching board.
- Added progressive board writing, spoken step narration, step navigation, responsive layouts, reduced-motion handling, keyboard focus styles, and device compatibility notes.


### Subject selection and teaching playback update

- Added a subject selector to the chat composer. "Auto" preserves router-based subject detection; an explicitly selected subject is sent as contextual guidance to the same shared Global AI Engine.
- No separate subject-engine services are introduced. The selected subject guides the shared lesson-generation prompt.
- Slowed board writing to a character-by-character reveal and browser speech to a slower narration rate.
- Lesson playback now starts automatically after generation and advances through steps after both writing and narration complete.
- The browser's built-in Speech Synthesis remains the voice provider; available Bengali voices vary by operating system and browser. Writing and narration run concurrently per step; this is not phoneme-perfect word alignment.
- Device QA still required: keyboard/touch selection, narrow mobile layout, and Bengali/English speech tests.


### Backend startup hotfix (2026-12-14)

- Fixed an accidental literal `\\n` sequence in `api/index.py` that caused a Python `SyntaxError` during Uvicorn startup.
- Added the optional validated `subject` field to `LessonRequest`, matching the frontend subject selector and the Global AI Engine contextual routing flow.
- Local verification required after pulling: Python compile check, direct FastAPI `/api/health`, and Next.js `/api/health` proxy check.


### Automatic teaching playback update (2026-12-14)

- Removed the requirement to press a separate play button after a lesson is generated.
- The right-side board automatically begins slow character-by-character writing and speaks the matching teacher narration at the same time.
- Once both writing and narration finish, the next lesson step starts automatically until the lesson ends.
- Pause/resume and restart controls remain available as manual overrides.
- Browser speech synthesis support, Bengali voice availability, and autoplay restrictions vary by device. When voice is unavailable, board writing continues automatically without audio.
- Verified by source review only; local browser/device playback and production deployment still require QA.

### Continuous board, slower writing, and narration update (2026-12-14)

- Reworked the right-hand workspace so the complete area outside the left chat is the teaching surface. Removed the inset paper frame, decorative board header, toolbar, and paper footer that reduced usable writing area; the lesson board now fills the available right pane.
- Removed the standalone M/N-style brand/avatar marks from the chat header and assistant message rows. The product name remains as plain text.
- Changed lesson rendering from a single replaceable step to a cumulative notebook/blackboard flow: completed steps remain visible above, and each new step is appended below instead of clearing the previous writing.
- Added a numbered vertical sequence for lesson steps, with the explanation associated with each written section.
- Slowed character-by-character writing from 180 ms to 320 ms per character. The existing whiteboard line grid and responsive typography remain, with mobile-specific spacing.
- Improved browser speech settings: full volume, slightly clearer pitch, slower-but-less-dragged speech rate, Bengali voice preference for Bengali text, and English voice preference for English text when the browser has a matching installed voice.
- Corrected Bengali Unicode range detection so Bengali utterances receive the Bengali language hint.
- Manual step navigation now reconstructs the already completed earlier board steps instead of leaving unrelated history visible.
- Important limitation: browser SpeechSynthesis does not provide reliable studio-quality Bengali voices or precise word/pen synchronization on every device. Voice quality, pronunciation, and available voice choices depend on the OS/browser. This implementation improves voice selection and runs speech alongside writing, but it is not phoneme-level synchronization. A consistently high-quality natural voice requires a separately configured speech/TTS provider.
- Verification status: source updated on this branch; local build, desktop/mobile browser rendering, and real Bengali audio playback are still pending. Do not treat the changes as production-verified until those checks pass.

- Corrected Bengali Unicode range detection to use the actual Bengali block escape in the source regex, ensuring Bengali speech is assigned the Bengali voice hint.


### 2026-12-14 voice and board correction

- Connected the existing Python `VoiceEngine` to a new `POST /api/voice` endpoint. It uses Edge-TTS neural voices (`bn-IN-TanishaaNeural` for Bengali and `en-US-AriaNeural` for English), instead of the browser's low-quality SpeechSynthesis voice.
- Added `edge-tts` to Python requirements. Voice generation requires outbound network access to the Edge-TTS provider and has a 24-second generation timeout to stay within the current serverless function budget; generated MP3 files are cached under the OS temporary directory by default. Serverless deployments may have ephemeral cache storage and provider/network limits.
- Frontend playback now requests board-text audio first, reveals board characters against the MP3 `currentTime / duration` clock, then plays the matching spoken explanation. This is a two-part teacher sequence, not phoneme-level handwriting animation.
- Slowed the Edge-TTS voice rate to -12% and neutralized pitch for clearer pronunciation.
- Removed the blue vertical explanation stripe and its paragraph from the board. The board uses a plain white background, smaller Bengali-friendly text, and a two-column left-to-right layout on wider screens; narrow screens collapse to one column.
- Confirmed that local subject reference notes are loaded by `AIEngine.generate_lesson()` from `knowledge/<subject>/*.md` or `.txt` when a filename/topic match exists. The current repository includes a history note; it does not yet contain a broad, complete library for every subject. No frontend handwriting/TTS npm libraries were previously installed.
- Verification status: source changes only. Run Python tests, install the new requirement, compile the API, build Next.js, and test actual Edge-TTS audio locally before deploying. Edge-TTS is network-dependent and is not guaranteed to work in offline or restricted hosting environments.


### 2026-12-14 — Lightweight subject toolkits and shared diagrams

- Added `src/engines/tool_registry.py` as a task-aware catalogue under the existing **single Global AI Engine**. It does not create separate subject engines and does not eagerly import every listed package.
- The registry checks optional Python imports and browser package declarations in package.json, then selects only a small relevant subset for the detected subject/question. Package availability is not represented as proof that a calculation or external service was executed.
- Added shared diagram guidance: native SVG, Mermaid and Graphviz are common presentation capabilities available to every subject. Diagram support is not restricted to Mathematics or any other subject.
- Mathematics, Physics, Chemistry, Biology, Geography, Astronomy, English, Bangla, Economics, Statistics, ICT and Music toolkits are catalogued with task tags. Large/browser-only packages remain optional until a tested adapter is implemented.
- Wired the selected toolkit context into the Global AI Engine lesson prompt. The model is explicitly prohibited from claiming that a library executed unless a real adapter result is provided.
- Added NumPy and SymPy to Python requirements because the existing graph specification module imports them. This makes the current math graph capability's runtime dependencies explicit.
- Remaining implementation work: add and test real execution adapters for additional packages, a structured cross-subject diagram renderer, and voice/board word-level timing. These are not claimed as completed by the catalogue alone.


### Shared diagram rendering update

- Added a structured `diagram` draw type to the single Global AI Engine lesson contract. It accepts 2–8 labelled nodes and validated directed edges.
- Added one reusable native SVG diagram renderer to the teaching board. It renders the same diagram contract for every subject; the renderer does not belong to a Mathematics or other subject engine.
- The lesson generator may request a diagram for processes, structures, circuits, timelines, geometry sketches and concept maps when a visual is useful. The AI output is validated before the frontend renders it.
- This is the first shared SVG renderer. Mermaid and Graphviz remain catalogued optional tools; their execution/rendering adapters are not yet integrated.
- Corrected voice documentation: the current backend uses Edge-TTS through `src/engines/voice_engine.py`, not browser SpeechSynthesis. The board reveal follows audio duration proportionally, not exact word/phoneme timestamps, so true word-level synchronization remains future work.


# STRICT ARCHITECTURE POLICY — ONE AUTONOMOUS GLOBAL ENGINE ONLY

> This section is authoritative. If any older README paragraph, code comment, prompt, test, or future proposal conflicts with this policy, this policy takes precedence and the conflicting implementation must be corrected.

1. **Exactly one engine exists:** one autonomous, cross-disciplinary Global AI Engine is responsible for understanding, reasoning, planning, tool selection, calculation, verification, and lesson generation for every topic.
2. **Subject-specific engines are prohibited:** never create, register, import, instantiate, call, deploy, or simulate a Mathematics Engine, Physics Engine, Chemistry Engine, Biology Engine, English Engine, Bangla Engine, or any other subject-owned engine/agent/pipeline. Renaming a subject engine or hiding it behind a router is also prohibited.
3. **No subject-to-library ownership map:** libraries are capabilities in one flat shared registry. The Global Engine chooses a capability from the requested operation and evidence needed—not from a hard-coded subject-to-tool table. The same library may serve many kinds of questions; a subject may use several tools or none.
4. **Subject is context, not architecture:** a subject label may help interpret terminology or retrieve relevant reference material, but it must never select or instantiate another engine or a fixed subject-specific toolchain.
5. **Autonomous means decide, then verify:** the Global Engine decides whether a tool is needed, checks whether a real adapter and dependency are available, invokes only supported tools, validates their output, and falls back safely when unavailable. It must never claim that a library ran merely because its name is in the registry or a package is installed.
6. **Diagrams are universal:** SVG, Mermaid, Graphviz and appropriate plotting/visualization tools are shared capabilities available to every topic. No subject owns the diagram system.
7. **No fake benchmark results:** unavailable packages, external APIs, and unimplemented adapters must be reported as not executed/not integrated. Never mark a topic as an accuracy pass based only on selecting a library.

## 128-topic Global Capability Benchmark

- Added `tests/test_global_toolkit_benchmark.py` with **128 distinct topic prompts** covering symbolic and numeric mathematics, plotting, geometry, mechanics, units, electronics, chemistry, molecular structures, biology, geography, weather, astronomy, English, Bangla, OCR, speech, economics, statistics, ICT, music, and universal diagrams.
- Each topic checks that the one Global Engine capability registry selects the expected operation capability without a subject-specific engine or subject-owned toolkit map.
- Additional tests check that diagrams are global, unmatched questions still use the same engine, and no subject-engine/toolchain registry exists.
- Real execution smoke tests are included for SymPy (quadratic roots and differentiation) and NumPy (dot product and mean). They are skipped with an explicit reason if the package is not installed.
- Run locally: `python -m unittest discover -s tests -p "test_global_toolkit_benchmark.py" -v`.
- **Benchmark scope limitation:** these 128 cases benchmark deterministic capability selection, not the factual accuracy of the LLM and not the execution quality of every external library. Only SymPy and NumPy currently have direct execution smoke checks in this suite. Other listed packages and remote APIs remain unverified until real adapters, credentials/data, and library-specific expected-output tests are added. No pass rate is claimed until the suite is actually run.

### Mandatory acceptance criteria for future changes

- [ ] Exactly one `AIEngine` instance/service handles all subjects and tasks.
- [ ] No subject-specific engine, agent, execution pipeline, or subject-to-library mapping is introduced.
- [ ] Tool choice is driven by operation/capability and actual runtime availability.
- [ ] Every tool adapter has deterministic input validation, output validation, failure handling, and tests.
- [ ] The 128-topic benchmark passes; report pass, fail, skip, and unavailable counts honestly.
- [ ] A live-model benchmark is kept separate from deterministic registry tests and records model/provider, prompt, expected criteria, output, latency, and error for reproducibility.
