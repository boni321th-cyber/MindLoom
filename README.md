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


# STRICT ARCHITECTURE POLICY — EXACTLY THREE SUBJECT ENGINES

> This section is authoritative. It replaces the earlier, incorrect "one engine only" policy. If any older README paragraph, code comment, prompt, test, or future proposal conflicts with this section, this section takes precedence.

MindLoom is allowed to have **exactly these three subject engines**:

1. **Mathematics Engine**
2. **Physics Engine**
3. **Chemistry Engine**

No fourth subject engine is permitted.

## Prohibited engines

Do not create, register, import, instantiate, call, deploy, or simulate any additional subject-specific engine, including (but not limited to) Biology Engine, English Engine, Bangla Engine, Geography Engine, Environment Engine, Astronomy Engine, Economics Engine, Statistics Engine, Computer/ICT Engine, Music Engine, or Diagram Engine. Do not bypass this rule by renaming an extra engine as an agent, sub-engine, micro-engine, domain engine, or hidden pipeline.

## Shared capability and library policy

- The three permitted engines may use the same shared library/tool capability registry.
- Libraries are not engines. SymPy, NumPy, SciPy, RDKit, ChemPy, Cantera, Biopython, spaCy, BNLP, Plotly, Mermaid, Graphviz, SVG, and other approved packages remain reusable capabilities—not subject engines.
- Tool selection is based on the actual operation, available adapter, runtime dependency, and evidence needed. Do not create a separate engine just because a subject or library is new.
- Diagram, plotting, OCR, speech, data, and visualization capabilities are shared. There must be no standalone Diagram Engine.
- Biology, English, Bangla, Geography, Astronomy, Economics, Statistics, ICT, Music and other topics must not result in a fourth subject engine. They may be supported through the existing permitted engines' shared capabilities where appropriate; if a task cannot be handled reliably, the system must state the limitation rather than secretly creating another engine.
- Package availability is not proof of execution. A library can be reported as executed only when its real adapter returns a validated result.

## 128-topic Global Capability Benchmark

- Added `tests/test_global_toolkit_benchmark.py` with **128 distinct topic prompts** across mathematics, physics, chemistry, biology, geography, weather, astronomy, English, Bangla, OCR, speech, economics, statistics, ICT, music, and shared diagrams.
- The suite checks capability selection from a flat shared registry and verifies the architecture metadata names exactly three permitted subject engines.
- Additional tests check global diagram capability, unmatched topics, and the absence of subject-engine/toolchain registries.
- Real execution smoke tests cover SymPy (quadratic roots and differentiation) and NumPy (dot product and mean); they skip explicitly if dependencies are missing.
- Run locally: `python -m unittest discover -s tests -p "test_global_toolkit_benchmark.py" -v`.
- **Benchmark limitation:** 128 cases test deterministic capability selection, not LLM factual accuracy or real execution of every optional library. Only SymPy and NumPy have direct execution smoke checks in this suite. Other external services and packages remain unverified until adapters and expected-output tests are implemented. No pass rate is claimed until the tests are run.

## Mandatory acceptance criteria

- [ ] Exactly Mathematics Engine, Physics Engine, and Chemistry Engine exist as subject engines.
- [ ] No fourth subject engine, agent, or hidden subject-specific pipeline is introduced.
- [ ] All approved libraries are reusable capabilities, not engines.
- [ ] Shared diagram/plotting/rendering capability is available without creating a Diagram Engine.
- [ ] Tool adapters validate inputs and outputs and handle failures safely.
- [ ] The 128-topic benchmark passes; report pass, fail, skip, and unavailable counts honestly.
- [ ] Live-model factual-accuracy benchmarks are separate from deterministic tool-selection tests and record provider/model, prompts, expected criteria, output, latency, and errors.
