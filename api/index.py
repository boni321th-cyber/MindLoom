"""MindLoom Vercel API entrypoint.

The existing Streamlit application remains in app.py. This ASGI app is the
separate Vercel web entrypoint so the legacy teaching app is not imported
during serverless startup.
"""
from __future__ import annotations

import io

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="MindLoom API", version="0.1.0")

from src.engines.registry import SUBJECTS as SUBJECT_REGISTRY

# Diagrams are a shared rendering capability, not a standalone subject.
SUBJECTS = [
    {"id": key, "name": value["label"], "engine": value["engine"], "status": "engine_present"}
    for key, value in SUBJECT_REGISTRY.items()
]
DIAGRAM_CAPABILITIES = ["photosynthesis", "watercycle"]

# Warm serverless instances reuse these objects; persistent cache files live in /tmp.
_api_cache = None
_api_rate_limiter = None
_ai_budget = None
_ai_engine = None


async def _read_limited_body(request: Request, limit: int, label: str) -> bytes:
    """Read an upload incrementally so oversized requests are rejected before buffering fully."""
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > limit:
                raise HTTPException(status_code=413, detail=f"{label} সর্বোচ্চ {limit // (1024 * 1024)} MB হতে পারে।")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid Content-Length header.")
    chunks = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise HTTPException(status_code=413, detail=f"{label} সর্বোচ্চ {limit // (1024 * 1024)} MB হতে পারে।")
        chunks.append(chunk)
    return b"".join(chunks)


def _ai_managers():
    """Create optional AI/cache services only when a provider key is configured."""
    global _api_cache, _api_rate_limiter, _ai_budget, _ai_engine
    from src.config.settings import settings

    if not settings.ai_enabled:
        return None
    if _ai_engine is None:
        from src.backend.services.ai_service import AIEngine
        _ai_engine = AIEngine()
    if _api_cache is None:
        from src.backend.services.cache_service import CacheManager
        _api_cache = CacheManager(disk_cache_dir="/tmp/mindloom-cache")
    shared_store = None
    if settings.shared_store_enabled:
        from src.backend.services.shared_store_service import UpstashRedisStore
        shared_store = UpstashRedisStore(
            settings.upstash_redis_rest_url, settings.upstash_redis_rest_token
        )
    if _api_rate_limiter is None:
        from src.backend.services.rate_limit_service import RateLimiter
        _api_rate_limiter = RateLimiter(
            max_requests=settings.rate_limit_requests,
            time_window=settings.rate_limit_window,
            shared_store=shared_store,
        )
    if _ai_budget is None:
        from src.backend.services.ai_budget_service import DailyAIBudget
        _ai_budget = DailyAIBudget(
            daily_limit=settings.ai_daily_budget, shared_store=shared_store
        )
    return {"ai": _ai_engine, "cache": _api_cache,
            "rate_limiter": _api_rate_limiter, "ai_budget": _ai_budget}


def _translate_lesson_payload(lesson, ai_engine):
    """Translate all learner-facing lesson strings while preserving lesson structure."""
    import json
    from src.core.contracts import validate_lesson

    prompt = (
        "Translate every learner-facing string in this JSON lesson into clear, age-appropriate English. "
        "Preserve all keys, step order, formulas, numbers, code, and diagram/graph data exactly. "
        "Do not add or remove steps. Return only valid JSON with the same structure.\n"
        + json.dumps(lesson, ensure_ascii=False)
    )
    last_error = None
    for model_name in ai_engine.models:
        try:
            response = ai_engine.client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": "You are a precise educational translator. Preserve mathematical and scientific notation exactly. Output valid JSON only."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.0,
                max_completion_tokens=2200,
                response_format={"type": "json_object"},
            )
            translated = json.loads(response.choices[0].message.content or "{}")
            translated.pop("_model", None)
            return validate_lesson(translated)
        except Exception as exc:
            last_error = exc
    if last_error:
        raise ValueError("Lesson translation failed") from last_error
    raise ValueError("No translation model is available")


class LessonRequest(BaseModel):
    subject: str = Field(min_length=1, max_length=40)
    topic: str = Field(min_length=1, max_length=240)
    language: str = Field(default="Bengali", pattern="^(Bengali|English)$")
    level: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")


class TutorRequest(BaseModel):
    subject: str = Field(min_length=1, max_length=40)
    topic: str = Field(min_length=1, max_length=240)
    question: str = Field(min_length=2, max_length=1000)
    context: str = Field(default="", max_length=4000)
    language: str = Field(default="Bengali", pattern="^(Bengali|English)$")
    level: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")

@app.get("/api/health")
def health():
    return {"ok": True, "service": "mindloom-api", "version": app.version}

@app.get("/api/subjects")
def subjects():
    return {"subjects": SUBJECTS}

@app.post("/api/lesson/preview")
def lesson_preview(payload: LessonRequest, request: Request):
    from src.engines.runner import run_subject_engine, get_shared_diagram

    subject = payload.subject.strip().lower()
    topic = payload.topic.strip()
    if subject not in SUBJECT_REGISTRY:
        raise HTTPException(status_code=404, detail="Unknown subject")

    try:
        lesson = run_subject_engine(subject, topic, payload.level)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="এই বিষয়ের lesson engine আপাতত কাজ করছে না। পরে আবার চেষ্টা করুন।") from exc
    source = "rule"
    if lesson is None:
        managers = _ai_managers()
        if managers is not None:
            client_ip = request.client.host if request.client else "unknown"
            if not managers["rate_limiter"].can_request(client_ip):
                raise HTTPException(status_code=429, detail="AI lesson request limit reached. Try again shortly.")
            if not managers["ai_budget"].consume():
                raise HTTPException(status_code=429, detail="Daily AI request budget exhausted. Try again tomorrow.")
            from src.backend.services.lesson_orchestrator import generate_lesson
            from src.core.errors import EngineUnavailableError
            try:
                lesson, source = generate_lesson(managers, subject, topic, payload.level)
            except EngineUnavailableError:
                lesson = None

    if not isinstance(lesson, dict) or not lesson.get("steps"):
        return {"accepted": False, "subject": subject, "topic": topic,
                "message": "এই topic-এর জন্য নির্দিষ্ট পাঠ পাওয়া যায়নি। টপিকটি আরও নির্দিষ্ট করে লিখুন।",
                "diagram": get_shared_diagram(topic)}

    content_language = "Bengali"
    language_fallback = payload.language == "English"
    if payload.language == "English":
        managers = _ai_managers()
        if managers is not None and managers["ai"].client is not None:
            if not managers["rate_limiter"].can_request(request.client.host if request.client else "unknown"):
                raise HTTPException(status_code=429, detail="Translation request limit reached. Try again shortly.")
            if not managers["ai_budget"].consume():
                raise HTTPException(status_code=429, detail="Daily AI request budget exhausted. Try again tomorrow.")
            try:
                lesson = _translate_lesson_payload(lesson, managers["ai"])
                content_language = "English"
                language_fallback = False
            except ValueError:
                pass
    return {"accepted": True, "subject": subject, "topic": topic,
            "language": payload.language, "content_language": content_language,
            "language_fallback": language_fallback,
            "level": payload.level, "source": source,
            "lesson": lesson, "diagram": get_shared_diagram(topic)}


@app.post("/api/voice/transcribe")
async def transcribe_voice(request: Request):
    """Transcribe a short learner recording; audio is not persisted by MindLoom."""
    mime = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    formats = {
        "audio/webm": ("mindloom-question.webm", "audio/webm"),
        "audio/ogg": ("mindloom-question.ogg", "audio/ogg"),
        "audio/mp4": ("mindloom-question.mp4", "audio/mp4"),
        "audio/wav": ("mindloom-question.wav", "audio/wav"),
        "audio/mpeg": ("mindloom-question.mp3", "audio/mpeg"),
    }
    if mime not in formats:
        raise HTTPException(status_code=415, detail="এই audio format সমর্থিত নয়।")
    data = await _read_limited_body(request, 10 * 1024 * 1024, "Voice recording")
    if not data:
        raise HTTPException(status_code=400, detail="কোনো audio পাওয়া যায়নি।")
    managers = _ai_managers()
    if managers is None or managers["ai"].client is None:
        raise HTTPException(status_code=503, detail="Voice transcription-এর জন্য GROQ_API_KEY configure করতে হবে।")
    client_ip = request.client.host if request.client else "unknown"
    if not managers["rate_limiter"].can_request(client_ip):
        raise HTTPException(status_code=429, detail="Voice request limit reached. Try again shortly.")
    if not managers["ai_budget"].consume():
        raise HTTPException(status_code=429, detail="Daily AI request budget exhausted. Try again tomorrow.")
    language = "en" if request.headers.get("x-voice-language") == "English" else "bn"
    filename, upload_mime = formats[mime]
    try:
        result = managers["ai"].client.audio.transcriptions.create(
            file=(filename, data, upload_mime),
            model="whisper-large-v3-turbo",
            language=language,
            response_format="json",
            temperature=0.0,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Voice transcription service unavailable.") from exc
    return {"text": (result.text or "").strip(), "stored": False, "model": "whisper-large-v3-turbo"}


@app.post("/api/tutor/ask")
def tutor_ask(payload: TutorRequest, request: Request):
    """Answer a learner's follow-up using the configured AI provider only."""
    subject = payload.subject.strip().lower()
    if subject not in SUBJECT_REGISTRY:
        raise HTTPException(status_code=404, detail="Unknown subject")
    managers = _ai_managers()
    if managers is None or managers["ai"].client is None:
        raise HTTPException(status_code=503, detail="AI tutor চালু করতে GROQ_API_KEY configure করতে হবে।")
    client_ip = request.client.host if request.client else "unknown"
    if not managers["rate_limiter"].can_request(client_ip):
        raise HTTPException(status_code=429, detail="AI tutor request limit reached. Try again shortly.")
    if not managers["ai_budget"].consume():
        raise HTTPException(status_code=429, detail="Daily AI request budget exhausted. Try again tomorrow.")
    ai = managers["ai"]
    prompt = (
        f"Subject: {subject}\nTopic: {payload.topic}\nStudent level: {payload.level}\n"
        f"Current lesson context: {payload.context}\nStudent question: {payload.question}\n"
        f"Answer in {payload.language}. Teach step by step, explain why, use age-appropriate language, "
        "and do not invent facts. If the context is insufficient, say what is missing."
    )
    for model_name in ai.models:
        try:
            response = ai.client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": "You are MindLoom, a careful, encouraging school tutor. Give accurate explanations and ask one focused check-for-understanding question at the end."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_completion_tokens=900,
            )
            answer = (response.choices[0].message.content or "").strip()
            if answer:
                return {"answer": answer, "model": model_name, "subject": subject}
        except Exception:
            continue
    raise HTTPException(status_code=503, detail="AI tutor আপাতত উত্তর দিতে পারছে না। পরে আবার চেষ্টা করুন।")


@app.get("/api/engines/test")
def test_all_engines():
    """Run every registered engine against its own smoke-test topic."""
    from src.engines.runner import run_subject_engine
    results = []
    for subject, config in SUBJECT_REGISTRY.items():
        topic = config["default_topic"]
        try:
            lesson = run_subject_engine(subject, topic, "beginner")
            valid = (isinstance(lesson, dict) and bool(lesson.get("title"))
                     and isinstance(lesson.get("steps"), list) and bool(lesson["steps"])
                     and all(isinstance(step, dict) for step in lesson["steps"]))
            results.append({"subject": subject, "label": config["label"], "topic": topic,
                            "passed": valid, "step_count": len(lesson.get("steps", [])) if isinstance(lesson, dict) else 0,
                            "message": "Lesson generated" if valid else "Engine returned no valid lesson"})
        except Exception as exc:
            results.append({"subject": subject, "label": config["label"], "topic": topic,
                            "passed": False, "step_count": 0,
                            "message": f"{type(exc).__name__}: {str(exc)[:180]}"})
    passed = sum(1 for item in results if item["passed"])
    return {"total": len(results), "passed": passed, "failed": len(results) - passed, "results": results}


@app.get("/api/diagrams")
def list_diagrams():
    from src.engines.diagrams import DIAGRAMS
    return {"capability": "shared", "diagrams": DIAGRAMS}


@app.post("/api/documents/extract")
async def extract_document(request: Request):
    """Extract readable text from a user-provided PDF without storing the file."""
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/pdf":
        raise HTTPException(status_code=415, detail="শুধু PDF ফাইল গ্রহণ করা হয়।")
    data = await _read_limited_body(request, 8 * 1024 * 1024, "PDF")
    if not data:
        raise HTTPException(status_code=400, detail="PDF ফাইলটি খালি।")
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            raise HTTPException(status_code=422, detail="Password-protected PDF এখন সমর্থিত নয়।")
        if len(reader.pages) > 100:
            raise HTTPException(status_code=413, detail="PDF সর্বোচ্চ 100 পৃষ্ঠা হতে পারে।")
        text = "\\n\\n".join((page.extract_text() or "") for page in reader.pages).strip()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail="PDF থেকে লেখা পড়া যায়নি। ফাইলটি পরীক্ষা করুন।") from exc
    if not text:
        raise HTTPException(status_code=422, detail="PDF-এ পড়ার মতো text নেই; scanned PDF এখনো সমর্থিত নয়।")
    return {"pages": len(reader.pages), "characters": len(text), "text": text[:60000],
            "truncated": len(text) > 60000, "stored": False}


@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse(r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MindLoom — Interactive Learning</title>
<style>
:root{color-scheme:light;font-family:Inter,ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif;background:#f7f8fa;color:#17191c}
*{box-sizing:border-box}body{margin:0}.wrap{max-width:1080px;margin:auto;padding:56px 24px}
nav{display:flex;justify-content:space-between;align-items:center;margin-bottom:72px}.brand{font-weight:800;font-size:21px;letter-spacing:-.6px}
.pill{font-size:13px;color:#4b5563;background:#eef0f3;padding:8px 12px;border-radius:999px}
h1{font-size:clamp(38px,6vw,64px);line-height:1.04;letter-spacing:-2.8px;max-width:760px;margin:0 0 18px}
.lead{font-size:18px;line-height:1.6;color:#5b616b;max-width:660px;margin-bottom:34px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin-top:44px}
.card{background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:22px;min-height:126px}
.card h2{font-size:17px;margin:0 0 8px}.card p{font-size:13px;color:#6b7280;margin:0}
.panel{background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:24px;margin-top:28px}
label{display:block;font-size:13px;font-weight:650;margin:14px 0 7px}
input,select,button{font:inherit;width:100%;padding:12px;border:1px solid #d1d5db;border-radius:10px;background:white;color:#17191c}
button{margin-top:16px;background:#17191c;color:#fff;cursor:pointer;font-weight:650}
#lesson-result{white-space:pre-wrap;line-height:1.65;margin-top:18px;color:#303640}
.step{border-top:1px solid #e5e7eb;padding:14px 0}
.lesson-card{border:1px solid #e5e7eb;border-radius:14px;padding:18px;margin-top:16px;background:#fff}
.lesson-toolbar{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:16px}
.lesson-toolbar button{width:auto;min-width:112px;margin:0}
.lesson-toolbar button:disabled{opacity:.45;cursor:not-allowed}
.voice-question-row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.voice-question-row button{width:auto;margin:0}.voice-status{font-size:12px;color:#64748b}
.progress-list{display:grid;gap:8px;margin-top:12px}.progress-item{padding:10px 12px;border:1px solid #e5e7eb;border-radius:10px;font-size:13px}.progress-actions{display:flex;gap:8px;flex-wrap:wrap}.progress-actions button{width:auto;margin:0}
.document-text{white-space:pre-wrap;max-height:320px;overflow:auto;padding:12px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;font-size:13px;line-height:1.6}
.voice-toggle{display:flex;align-items:center;gap:8px;font-size:13px;color:#475569}.voice-toggle input{width:auto}
.lesson-progress{height:6px;background:#edf0f3;border-radius:99px;overflow:hidden;margin:12px 0}
.lesson-progress span{display:block;height:100%;background:#20252b;width:0;transition:width .2s}
.diagram-panel{margin-top:18px;padding:16px;border:1px solid #e5e7eb;border-radius:14px;background:#fff;overflow:auto}
.diagram-panel svg{display:block;width:100%;min-width:560px;height:auto}
.diagram-panel .node-label{font-size:13px;fill:#20252b;text-anchor:middle}
.diagram-panel .diagram-node.active rect{fill:#dbeafe;stroke:#2563eb;stroke-width:4}
.graph-panel{margin-top:14px;border:1px solid #e5e7eb;border-radius:12px;padding:12px;overflow:auto;background:#fff}
.graph-panel svg{display:block;width:100%;min-width:520px;height:auto}
.graph-explorer{display:grid;gap:8px;margin-top:12px}
.graph-explorer input{padding:0}
.practice-check{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;margin-top:14px}
.practice-check input{min-width:0}
.practice-check button{width:auto;margin:0}
.practice-check p{grid-column:1/-1;margin:4px 0;font-weight:650}
@media(max-width:600px){.wrap{padding:28px 16px}nav{margin-bottom:48px}}
footer{margin-top:52px;color:#777;font-size:13px}
</style></head><body><main class="wrap">
<nav><div class="brand">◉ MindLoom</div><span class="pill">Interactive learning platform</span></nav>
<h1>Understand more.<br>Learn by exploring.</h1>
<p class="lead">একটি বিষয় বেছে নাও, নিজের স্তর অনুযায়ী পাঠ তৈরি করো, ধাপে ধাপে শিখো এবং প্রয়োজনীয় ডায়াগ্রাম দেখো।</p>
<div class="grid" id="subjects"><article class="card"><h2>Mathematics</h2><p>Equations, graphs and symbolic reasoning</p></article><article class="card"><h2>Physics</h2><p>Concepts, units and simulations</p></article><article class="card"><h2>Chemistry</h2><p>Reactions, molecules and calculations</p></article><article class="card"><h2>Biology</h2><p>Living systems and visual learning</p></article></div>
<section class="panel"><h2>একটি পাঠ শুরু করো</h2><form id="lesson-form"><label for="subject">বিষয় / Subject</label><select id="subject" required></select><label for="language">ভাষা / Language</label><select id="language"><option value="Bengali">বাংলা</option><option value="English">English</option></select><label for="level">শেখার স্তর</label><select id="level"><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select><label for="topic">টপিক / Topic</label><input id="topic" maxlength="240" placeholder="যেমন: x² − 6x + 30 solve it" required><div class="voice-question-row"><button id="voice-question" type="button">🎙️ কণ্ঠে প্রশ্ন বলুন</button><button id="voice-question-stop" type="button" disabled>থামুন</button><span id="voice-question-status" class="voice-status" aria-live="polite">বাংলায় প্রশ্ন বলুন; লেখা এখানে আসবে।</span><label id="voice-consent-wrap" class="voice-status" hidden><input id="voice-consent" type="checkbox"> Firefox fallback: voice audio Groq-এ পাঠিয়ে text হবে; MindLoom-এ রাখা হবে না।</label></div><button type="submit">পাঠ তৈরি করো</button></form><div id="lesson-result" aria-live="polite"></div></section>
<section class="panel" id="document-learning"><h2>PDF থেকে শেখার নোট</h2><p>সর্বোচ্চ 8 MB এবং 100 পৃষ্ঠার text-based PDF দিন। ফাইল server-এ সংরক্ষণ করা হবে না।</p><input id="pdf-file" type="file" accept="application/pdf,.pdf"><button id="extract-pdf" type="button">PDF-এর লেখা পড়ুন</button><div id="pdf-status" aria-live="polite"></div><pre id="pdf-text" class="document-text"></pre></section><section class="panel" id="student-progress"><h2>শেখার অগ্রগতি ও Revision</h2><p id="progress-summary">এই ব্রাউজারে সম্পন্ন পাঠের অগ্রগতি সংরক্ষিত হবে।</p><div class="progress-actions"><button id="enable-reminders" type="button">রিমাইন্ডার চালু করুন</button><button id="refresh-progress" type="button">অগ্রগতি আপডেট</button></div><div id="progress-items" class="progress-list" aria-live="polite"></div></section><section class="panel"><h2>Engine diagnostics</h2><p>প্রতিটি subject engine তার নির্ধারিত sample topic দিয়ে পরীক্ষা করুন।</p><button id="run-tests" type="button">Test all subject engines</button><div id="engine-results" aria-live="polite"></div></section>
<footer>MindLoom · Preview foundation · API health: <span id="health">checking…</span></footer>
</main><script>
const make=(tag,cls,txt)=>{const el=document.createElement(tag);if(cls)el.className=cls;if(txt!==undefined)el.textContent=txt;return el;};
const byId=id=>document.getElementById(id);
const PROGRESS_KEY='mindloom.learning.progress.v1';
function readProgress(){try{const value=JSON.parse(localStorage.getItem(PROGRESS_KEY)||'[]');return Array.isArray(value)?value:[];}catch(error){return [];}}
function renderProgress(){const items=readProgress(),now=Date.now(),due=items.filter(x=>x.nextReviewAt<=now);byId('progress-summary').textContent=items.length+'টি পাঠ সম্পন্ন · '+due.length+'টি revision বাকি (এই browser-এ সংরক্ষিত)।';const host=byId('progress-items');host.replaceChildren();items.slice().sort((a,b)=>a.nextReviewAt-b.nextReviewAt).forEach(item=>{const row=make('div','progress-item');row.append(make('strong','',item.title),make('div','',item.subject+' · '+item.topic),make('div','',item.nextReviewAt<=now?'Revision বাকি':'পরবর্তী revision: '+new Date(item.nextReviewAt).toLocaleString()));const reviewed=make('button','','Revision complete');reviewed.type='button';reviewed.addEventListener('click',()=>{const latest=readProgress(),entry=latest.find(x=>x.key===item.key);if(!entry)return;entry.reviewCount=(entry.reviewCount||0)+1;const days=[1,3,7,14,30][Math.min(entry.reviewCount,4)];entry.nextReviewAt=Date.now()+days*86400000;localStorage.setItem(PROGRESS_KEY,JSON.stringify(latest));renderProgress();});row.append(reviewed);host.append(row);});if(!items.length)host.append(make('p','pill','এখনো কোনো পাঠ সম্পন্ন হয়নি।'));}
function completeCurrentLesson(subject,topic,title){const items=readProgress(),key=subject+'::'+topic.toLowerCase();const now=Date.now(),existing=items.find(x=>x.key===key);if(existing){existing.completedAt=now;existing.nextReviewAt=now+86400000;existing.reviewCount=(existing.reviewCount||0)+1;existing.title=title;}else items.push({key,subject,topic,title,completedAt:now,nextReviewAt:now+86400000,reviewCount:0});try{localStorage.setItem(PROGRESS_KEY,JSON.stringify(items));renderProgress();return true;}catch(error){return false;}}
byId('refresh-progress').addEventListener('click',renderProgress);
byId('extract-pdf').addEventListener('click',async()=>{const file=byId('pdf-file').files[0],status=byId('pdf-status'),output=byId('pdf-text');output.textContent='';if(!file){status.textContent='আগে একটি PDF নির্বাচন করুন।';return;}if(file.size>8*1024*1024){status.textContent='PDF সর্বোচ্চ 8 MB হতে পারে।';return;}status.textContent='PDF পড়া হচ্ছে…';try{const response=await fetch('/api/documents/extract',{method:'POST',headers:{'Content-Type':'application/pdf'},body:await file.arrayBuffer()});const data=await response.json();if(!response.ok)throw new Error(data.detail||'PDF পড়া যায়নি');output.textContent=data.text;status.textContent=data.pages+' পৃষ্ঠা · '+data.characters+' characters'+(data.truncated?' · প্রথম 60,000 characters দেখানো হয়েছে':'')+' · server-এ সংরক্ষিত হয়নি।';}catch(error){status.textContent='সমস্যা: '+error.message;}});
byId('enable-reminders').addEventListener('click',async()=>{if(!('Notification' in window)){byId('progress-summary').textContent='এই browser notification সমর্থন করে না।';return;}const permission=await Notification.requestPermission();if(permission==='granted'){const due=readProgress().filter(x=>x.nextReviewAt<=Date.now());if(due.length)new Notification('MindLoom revision reminder',{body:due.length+'টি পাঠ revision করার সময় হয়েছে।'});byId('progress-summary').textContent='Browser reminder permission চালু হয়েছে। Reminder দেখাতে MindLoom খোলা থাকতে হবে।';}else byId('progress-summary').textContent='Notification permission দেওয়া হয়নি; revision তালিকা এখানেই দেখা যাবে।';});
renderProgress();
let questionRecognition=null,questionRecorder=null,recordedChunks=[];
const SpeechRecognitionAPI=window.SpeechRecognition||window.webkitSpeechRecognition;
async function startRecordedVoiceQuestion(){
 if(!byId('voice-consent').checked){byId('voice-question-status').textContent='আগে audio Groq-এ পাঠানোর অনুমতি দিন।';return;}
 try{const stream=await navigator.mediaDevices.getUserMedia({audio:true});recordedChunks=[];questionRecorder=new MediaRecorder(stream);questionRecorder.ondataavailable=event=>{if(event.data&&event.data.size)recordedChunks.push(event.data);};questionRecorder.onstop=async()=>{stream.getTracks().forEach(track=>track.stop());const blob=new Blob(recordedChunks,{type:questionRecorder.mimeType||'audio/webm'});if(!blob.size){byId('voice-question-status').textContent='কোনো audio রেকর্ড হয়নি।';return;}byId('voice-question-status').textContent='Audio থেকে লেখা তৈরি হচ্ছে…';try{const response=await fetch('/api/voice/transcribe',{method:'POST',headers:{'Content-Type':blob.type,'X-Voice-Language':byId('language').value},body:blob});const result=await response.json();if(!response.ok)throw new Error(result.detail||'Transcription failed');byId('topic').value=result.text;byId('voice-question-status').textContent=result.text?'কণ্ঠের প্রশ্ন লেখা হয়েছে। চাইলে পাঠ তৈরি করুন।':'কথা শনাক্ত হয়নি; আবার চেষ্টা করুন।';}catch(error){byId('voice-question-status').textContent='সমস্যা: '+error.message;}finally{byId('voice-question').disabled=false;byId('voice-question-stop').disabled=true;}};
 questionRecorder.start();byId('voice-question').disabled=true;byId('voice-question-stop').disabled=false;byId('voice-question-status').textContent='রেকর্ডিং চলছে… শেষ হলে থামুন চাপুন।';
 }catch(error){byId('voice-question-status').textContent='Microphone permission/recording সমস্যা: '+error.message;}
}
if(SpeechRecognitionAPI){questionRecognition=new SpeechRecognitionAPI();questionRecognition.lang='bn-BD';questionRecognition.continuous=false;questionRecognition.interimResults=true;questionRecognition.onstart=()=>{byId('voice-question').disabled=true;byId('voice-question-stop').disabled=false;byId('voice-question-status').textContent='শুনছি… এখন প্রশ্ন বলুন।';};questionRecognition.onresult=event=>{let transcript='';for(let i=event.resultIndex;i<event.results.length;i++)transcript+=event.results[i][0].transcript;byId('topic').value=transcript;};questionRecognition.onerror=event=>{byId('voice-question-status').textContent='Voice input সমস্যা: '+event.error;};questionRecognition.onend=()=>{byId('voice-question').disabled=false;byId('voice-question-stop').disabled=true;if(byId('topic').value.trim())byId('voice-question-status').textContent='কণ্ঠের প্রশ্ন লেখা হয়েছে। চাইলে পাঠ তৈরি করুন।';};}
else if(window.MediaRecorder&&navigator.mediaDevices){byId('voice-consent-wrap').hidden=false;byId('voice-question-status').textContent='এই browser-এ voice audio Groq-এ পাঠিয়ে text করা হবে; আগে অনুমতি দিন।';}
else{byId('voice-question').disabled=true;byId('voice-question-status').textContent='এই browser-এ voice recording সমর্থিত নয়।';}
byId('voice-question').addEventListener('click',()=>{if(questionRecognition){try{questionRecognition.lang=byId('language').value==='English'?'en-US':'bn-BD';questionRecognition.start();}catch(error){byId('voice-question-status').textContent='মাইক্রোফোন চালু করা যায়নি: '+error.message;}}else startRecordedVoiceQuestion();});
byId('voice-question-stop').addEventListener('click',()=>{if(questionRecognition)questionRecognition.stop();else if(questionRecorder&&questionRecorder.state!=='inactive')questionRecorder.stop();});
fetch('/api/health').then(r=>r.json()).then(d=>byId('health').textContent=d.ok?'online':'unavailable').catch(()=>byId('health').textContent='unavailable');
fetch('/api/subjects').then(r=>r.json()).then(d=>{
 const root=byId('subjects'),sel=byId('subject');root.replaceChildren();sel.replaceChildren();
 d.subjects.forEach(s=>{const card=make('article','card');card.append(make('h2','',s.name),make('p','','Subject engine available'));root.append(card);const option=make('option','',s.name);option.value=s.id;sel.append(option);});
}).catch(()=>{});
function renderGraph(host,spec){
 if(!spec||!Array.isArray(spec.xs)||!Array.isArray(spec.ys)||spec.xs.length!==spec.ys.length||!spec.xs.length)return;
 const panel=make('section','graph-panel');if(spec.title)panel.append(make('h4','',spec.title));
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 640 360');svg.setAttribute('role','img');svg.setAttribute('aria-label',spec.title||'Function graph');
 const left=48,right=612,top=24,bottom=318,xmin=Number(spec.xmin),xmax=Number(spec.xmax),ymin=Number(spec.ymin),ymax=Number(spec.ymax);
 if(![xmin,xmax,ymin,ymax].every(Number.isFinite)||xmax<=xmin||ymax<=ymin)return;
 const px=x=>left+(x-xmin)/(xmax-xmin)*(right-left),py=y=>bottom-(y-ymin)/(ymax-ymin)*(bottom-top);
 const line=(x1,y1,x2,y2,color,width)=>{const el=document.createElementNS(svg.namespaceURI,'line');el.setAttribute('x1',x1);el.setAttribute('y1',y1);el.setAttribute('x2',x2);el.setAttribute('y2',y2);el.setAttribute('stroke',color);el.setAttribute('stroke-width',width);svg.append(el);};
 if(ymin<=0&&ymax>=0)line(left,py(0),right,py(0),'#64748b','1.5');if(xmin<=0&&xmax>=0)line(px(0),top,px(0),bottom,'#64748b','1.5');
 if(spec.curve==='draw'||spec.curve==='full'){let d='';spec.xs.forEach((x,i)=>{const y=Number(spec.ys[i]);if(Number.isFinite(x)&&Number.isFinite(y))d+=(d?' L ':'M ')+px(x)+' '+py(y);});if(d){const path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d',d);path.setAttribute('fill','none');path.setAttribute('stroke','#2563eb');path.setAttribute('stroke-width','2.5');svg.append(path);}}
 const marks=[...(spec.plotted||[]),...(spec.marksOld||[]),...(spec.marksNew||[])];marks.forEach(p=>{if(!Number.isFinite(Number(p.x))||!Number.isFinite(Number(p.y)))return;const dot=document.createElementNS(svg.namespaceURI,'circle');dot.setAttribute('cx',px(Number(p.x)));dot.setAttribute('cy',py(Number(p.y)));dot.setAttribute('r',spec.marksNew&&spec.marksNew.includes(p)?6:4);dot.setAttribute('fill',spec.marksNew&&spec.marksNew.includes(p)?'#dc2626':'#0f766e');svg.append(dot);});
 if(spec.explore){
  const explorer=make('div','graph-explorer'),slider=make('input',''),readout=make('p','');slider.type='range';slider.min=xmin;slider.max=xmax;slider.step=Math.max((xmax-xmin)/200,0.01);slider.value=Math.max(xmin,Math.min(xmax,0));
  const cursor=document.createElementNS(svg.namespaceURI,'circle');cursor.setAttribute('r','6');cursor.setAttribute('fill','#dc2626');cursor.setAttribute('stroke','#fff');cursor.setAttribute('stroke-width','2');svg.append(cursor);
  function updateExplorer(){const x=Number(slider.value);let nearest=0;for(let i=1;i<spec.xs.length;i++){if(Math.abs(spec.xs[i]-x)<Math.abs(spec.xs[nearest]-x))nearest=i;}const y=Number(spec.ys[nearest]);cursor.setAttribute('cx',px(x));cursor.setAttribute('cy',py(y));readout.textContent='x ≈ '+x.toFixed(2)+'  ·  y ≈ '+y.toFixed(2);}
  slider.addEventListener('input',updateExplorer);let graphTimer=null;const animate=make('button','','▶ graph simulation');animate.type='button';animate.addEventListener('click',()=>{if(graphTimer){clearInterval(graphTimer);graphTimer=null;animate.textContent='▶ graph simulation';return;}animate.textContent='⏸ pause';graphTimer=setInterval(()=>{let next=Number(slider.value)+Number(slider.step);if(next>Number(slider.max)){clearInterval(graphTimer);graphTimer=null;slider.value=slider.min;animate.textContent='▶ graph simulation';}else slider.value=next;updateExplorer();},80);});explorer.append(slider,animate,readout);panel.append(explorer);updateExplorer();
 }
 panel.append(svg);host.append(panel);
}
function renderDiagram(host,diagram){
 if(!diagram||!Array.isArray(diagram.nodes)||!Array.isArray(diagram.edges))return;
 const panel=make('section','diagram-panel');panel.append(make('h4','',diagram.title||'Diagram'));
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 800 500');svg.setAttribute('role','img');svg.setAttribute('aria-label',diagram.title||'Learning diagram');
 const arranged=diagram.nodes.map((n,i)=>({...n,x:Number.isFinite(n.x)?n.x:400+260*Math.cos((i/diagram.nodes.length)*Math.PI*2-Math.PI/2),y:Number.isFinite(n.y)?n.y:250+180*Math.sin((i/diagram.nodes.length)*Math.PI*2-Math.PI/2)}));const nodes=new Map(arranged.map(n=>[n.id,n]));
 diagram.edges.forEach(edge=>{const a=nodes.get(edge.from),b=nodes.get(edge.to);if(!a||!b)return;const line=document.createElementNS(svg.namespaceURI,'line');line.setAttribute('x1',a.x);line.setAttribute('y1',a.y);line.setAttribute('x2',b.x);line.setAttribute('y2',b.y);line.setAttribute('stroke','#64748b');line.setAttribute('stroke-width','2');svg.append(line);if(edge.label){const label=document.createElementNS(svg.namespaceURI,'text');label.setAttribute('x',(a.x+b.x)/2);label.setAttribute('y',(a.y+b.y)/2-8);label.setAttribute('font-size','12');label.setAttribute('fill','#475569');label.setAttribute('text-anchor','middle');label.textContent=edge.label;svg.append(label);}});
 nodes.forEach(n=>{const group=document.createElementNS(svg.namespaceURI,'g');group.classList.add('diagram-node');const rect=document.createElementNS(svg.namespaceURI,'rect');rect.setAttribute('x',Number(n.x)-78);rect.setAttribute('y',Number(n.y)-31);rect.setAttribute('width','156');rect.setAttribute('height','62');rect.setAttribute('rx','12');rect.setAttribute('fill','#fff');rect.setAttribute('stroke',n.color||'#64748b');rect.setAttribute('stroke-width','2');group.append(rect);const label=document.createElementNS(svg.namespaceURI,'text');label.setAttribute('x',n.x);label.setAttribute('y',Number(n.y)+5);label.setAttribute('class','node-label');label.textContent=n.label||n.id;group.append(label);svg.append(group);});
 const diagramControls=make('div','progress-actions'),playDiagram=make('button','','▶ Diagram animation');playDiagram.type='button';let diagramTimer=null,nodeIndex=0;const diagramNodes=Array.from(svg.querySelectorAll('.diagram-node'));playDiagram.addEventListener('click',()=>{if(diagramTimer){clearInterval(diagramTimer);diagramTimer=null;diagramNodes.forEach(node=>node.classList.remove('active'));playDiagram.textContent='▶ Diagram animation';return;}if(!diagramNodes.length)return;playDiagram.textContent='⏸ Pause animation';diagramTimer=setInterval(()=>{diagramNodes.forEach(node=>node.classList.remove('active'));diagramNodes[nodeIndex].classList.add('active');nodeIndex=(nodeIndex+1)%diagramNodes.length;},850);});diagramControls.append(playDiagram);panel.append(diagramControls,svg);host.append(panel);
}
byId('lesson-form').addEventListener('submit',async e=>{
 e.preventDefault();const out=byId('lesson-result');out.textContent='পাঠ তৈরি হচ্ছে…';
 try{
  const r=await fetch('/api/lesson/preview',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject:byId('subject').value,topic:byId('topic').value,language:byId('language').value,level:byId('level').value})});
  const d=await r.json();if(!r.ok)throw new Error(d.detail||'Request failed');if(!d.accepted){out.textContent=d.message;return;}
  out.replaceChildren(make('h3','',d.lesson.title||'Lesson'));if(d.language_fallback)out.append(make('p','pill','English translation is unavailable right now; this lesson is currently in Bengali. Configure the AI provider or choose বাংলা.'));const steps=d.lesson.steps;let index=0;
  const card=make('section','lesson-card'),counter=make('div','pill'),progress=make('div','lesson-progress'),bar=make('span'),say=make('h4',''),body=make('div','');progress.append(bar);card.append(counter,progress,say,body);out.append(card);
  const toolbar=make('div','lesson-toolbar'),prev=make('button','','← আগের ধাপ'),next=make('button','','পরের ধাপ →'),speak=make('button','','🔊 শুনুন'),stopVoice=make('button','','কণ্ঠ বন্ধ');prev.type='button';next.type='button';speak.type='button';stopVoice.type='button';const autoVoice=make('label','voice-toggle'),autoVoiceInput=make('input','');autoVoiceInput.type='checkbox';autoVoice.append(autoVoiceInput,document.createTextNode('প্রতি ধাপে পড়ে শোনাও'));const autoAdvance=make('label','voice-toggle'),autoAdvanceInput=make('input','');autoAdvanceInput.type='checkbox';autoAdvance.append(autoAdvanceInput,document.createTextNode('শোনা শেষ হলে পরের ধাপ'));const complete=make('button','','✓ পাঠ সম্পন্ন');complete.type='button';toolbar.append(prev,next,speak,stopVoice,autoVoice,autoAdvance,complete);out.append(toolbar);complete.addEventListener('click',()=>{const saved=completeCurrentLesson(d.subject,d.topic,d.lesson.title||d.topic);complete.textContent=saved?'✓ অগ্রগতি সংরক্ষিত':'সংরক্ষণ হয়নি';});const tutor=make('section','lesson-card'),tutorTitle=make('h4','','AI Tutor — প্রশ্ন করো'),tutorQuestion=make('input',''),tutorAsk=make('button','','Tutor-কে জিজ্ঞেস করো'),tutorAnswer=make('div','');tutorQuestion.placeholder='এই ধাপটি কেন এমন হলো?';tutorAsk.type='button';tutor.append(tutorTitle,tutorQuestion,tutorAsk,tutorAnswer);out.append(tutor);tutorAsk.addEventListener('click',async()=>{const question=tutorQuestion.value.trim();if(question.length<2){tutorAnswer.textContent='একটি প্রশ্ন লিখুন।';return;}tutorAsk.disabled=true;tutorAnswer.textContent='উত্তর তৈরি হচ্ছে…';try{const response=await fetch('/api/tutor/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject:d.subject,topic:d.topic,question,context:steps.slice(0,index+1).map(step=>step.text||step.say||'').join('\\n').slice(0,4000),language:byId('language').value,level:byId('level').value})});const result=await response.json();if(!response.ok)throw new Error(result.detail||'Tutor unavailable');tutorAnswer.textContent=result.answer;}catch(error){tutorAnswer.textContent='সমস্যা: '+error.message;}finally{tutorAsk.disabled=false;}});let currentStep=null;
  function speakCurrentStep(){if(!window.speechSynthesis){body.append(make('p','pill','এই ব্রাউজারে voice playback সমর্থিত নয়।'));return;}if(!currentStep)return;window.speechSynthesis.cancel();const utterance=new SpeechSynthesisUtterance([currentStep.say,currentStep.text].filter(Boolean).join('. '));const targetLanguage=d.content_language==='English'?'en':'bn';utterance.lang=targetLanguage==='en'?'en-US':'bn-BD';utterance.rate=0.88;const voices=window.speechSynthesis.getVoices();const selected=voices.find(v=>v.lang.toLowerCase().startsWith(targetLanguage));if(selected)utterance.voice=selected;utterance.onend=()=>{if(autoAdvanceInput.checked&&index<steps.length-1){index++;showStep();}};window.speechSynthesis.speak(utterance);}
  speak.addEventListener('click',speakCurrentStep);stopVoice.addEventListener('click',()=>window.speechSynthesis&&window.speechSynthesis.cancel());autoVoiceInput.addEventListener('change',()=>{if(autoVoiceInput.checked)speakCurrentStep();else if(window.speechSynthesis)window.speechSynthesis.cancel();});autoAdvanceInput.addEventListener('change',()=>{if(autoAdvanceInput.checked&&!autoVoiceInput.checked)autoVoiceInput.checked=true;});
  function showStep(){if(window.speechSynthesis)window.speechSynthesis.cancel();const s=steps[index];currentStep=s;counter.textContent='ধাপ '+(index+1)+' / '+steps.length;bar.style.width=((index+1)/steps.length*100)+'%';say.textContent=s.say||'এই ধাপ';body.replaceChildren(make('div','',s.text||(s.draw&&s.draw.content)||' '));if(s.note)body.append(make('p','pill',s.note));if(s.hold&&Array.isArray(s.answers)&&s.answers.length){ const practice=make('form','practice-check'),answer=make('input',''),check=make('button','','উত্তর যাচাই'),feedback=make('p','');answer.type='text';answer.placeholder='তোমার উত্তর লিখো…';answer.required=true;check.type='submit';practice.append(answer,check,feedback); practice.addEventListener('submit',ev=>{ev.preventDefault();const actual=(answer.value.match(/-?\d+(?:\.\d+)?/g)||[]).map(Number).sort((a,b)=>a-b);const expected=s.answers.map(Number).sort((a,b)=>a-b);const correct=actual.length===expected.length&&actual.every((v,i)=>Number.isFinite(v)&&Math.abs(v-expected[i])<1e-6);feedback.textContent=correct?'সঠিক উত্তর! এবার পরের ধাপে গিয়ে মিলিয়ে নাও।':'এখনও মেলেনি। সহগ ও সূত্র আবার দেখে চেষ্টা করো।';feedback.style.color=correct?'#15803d':'#b45309';});body.append(practice);}if(s.graph)renderGraph(body,s.graph);prev.disabled=index===0;next.textContent=index===steps.length-1?'আবার শুরু':'পরের ধাপ →';if(autoVoiceInput.checked)speakCurrentStep();}
  prev.addEventListener('click',()=>{if(index>0){index--;showStep();}});next.addEventListener('click',()=>{index=index===steps.length-1?0:index+1;showStep();});showStep();
  if(d.diagram)renderDiagram(out,d.diagram);
 }catch(err){out.textContent='পাঠ তৈরি করতে সমস্যা হয়েছে: '+err.message;}
});
byId('run-tests').addEventListener('click',async()=>{
 const out=byId('engine-results'),btn=byId('run-tests');btn.disabled=true;btn.textContent='পরীক্ষা চলছে…';out.textContent='সব Subject Engine পরীক্ষা হচ্ছে…';
 try{const r=await fetch('/api/engines/test');const d=await r.json();if(!r.ok)throw new Error(d.detail||'Test request failed');out.replaceChildren(make('p','',d.passed+'/'+d.total+' passed · '+d.failed+' failed'));d.results.forEach(x=>{const row=make('div','step');row.append(make('strong','',x.label+' — '+(x.passed?'PASS':'FAIL')),make('div','',x.topic+' · '+x.step_count+' steps · '+x.message));out.append(row);});}
 catch(err){out.textContent='Test error: '+err.message;}
 finally{btn.disabled=false;btn.textContent='সব Subject Engine পরীক্ষা করো';}
});
</script>
</body></html>""")
