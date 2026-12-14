# MindLoom

MindLoom is an adaptive learning workspace: students ask questions in chat, then follow a lesson on a large teaching board with spoken explanations.

## Product direction

- **One Global AI Engine:** one shared `AIEngine` handles all subjects. Subject and level are contextual guidance, not separate subject-engine services.
- **Chat + teaching board:** a compact conversation panel sits on the left; the main area is a large, readable board on the right.
- **Progressive writing:** lesson board content is revealed gradually while the current explanation is spoken.
- **Voice:** browser speech synthesis reads the current step. Bengali and English language hints are selected from the text.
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
- The board progressively reveals the lesson text with a pen-style caret while speech synthesis narrates the current step. This is paced text reveal, not a true animated pen-stroke renderer.
- If speech synthesis is unavailable, the lesson board remains readable and the interface reports that voice is unsupported.
- Voice starts only after the learner presses **শুরু করুন**, respecting browser autoplay/user-gesture restrictions.
- Speech synthesis depends on the browser, operating system, installed voices, and language support. Bengali voice availability is not guaranteed on every device.
- Reduced-motion preferences, keyboard focus visibility, semantic labels, scrollable chat history, and touch-friendly controls are included.
- External font downloads are not required; local system font fallbacks keep the interface readable offline.

## Device compatibility targets

| Device class | Layout behavior | Input / output |
|---|---|---|
| Desktop / laptop | Fixed left chat panel + large right board | Keyboard, mouse, browser speech |
| Tablet | Narrower split panes where space permits | Touch targets, scrollable panels |
| Mobile | Chat and board stack vertically; composer remains usable | Touch-first controls, responsive text |
| Assistive settings | Visible focus and reduced-motion support | Semantic regions and status messages |

Voice quality and available languages vary by browser/device. The interface remains usable without speech synthesis.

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
- Slowed browser speech playback and decoupled speech completion from board-text completion so a shorter voice utterance does not prematurely stop the writing animation.
- The browser's built-in Speech Synthesis remains the voice provider; available Bengali voices vary by operating system and browser. This is synchronized playback at lesson-step level, not phoneme-perfect word alignment.
- Device QA still required: keyboard/touch selection, narrow mobile layout, and Bengali/English speech tests.


### Backend startup hotfix (2026-12-14)

- Fixed an accidental literal `\\n` sequence in `api/index.py` that caused a Python `SyntaxError` during Uvicorn startup.
- Added the optional validated `subject` field to `LessonRequest`, matching the frontend subject selector and the Global AI Engine contextual routing flow.
- Local verification required after pulling: Python compile check, direct FastAPI `/api/health`, and Next.js `/api/health` proxy check.
