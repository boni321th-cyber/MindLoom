from __future__ import annotations

import os
import tempfile
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from src.ai_engine import AIEngine
from src.engines.question_router import QuestionRouter
from src.engines.voice_engine import VoiceEngine
from src.engines.subject_engines import MathematicsEngine, PhysicsEngine, ChemistryEngine

app = FastAPI(title="MindLoom API", version="1.0.1")
origins = [v.strip() for v in os.getenv("MINDLOOM_ALLOWED_ORIGINS", "").split(",") if v.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

@lru_cache(maxsize=1)
def _ai() -> AIEngine:
    return AIEngine()

@lru_cache(maxsize=3)
def _subject_engine(subject: str):
    engines = {
        "mathematics": MathematicsEngine,
        "physics": PhysicsEngine,
        "chemistry": ChemistryEngine,
    }
    engine_class = engines.get(subject)
    if engine_class is None:
        raise ValueError("Only Mathematics, Physics, and Chemistry engines are supported.")
    return engine_class()

@lru_cache(maxsize=1)
def _voice() -> VoiceEngine:
    cache = os.getenv("MINDLOOM_AUDIO_CACHE_DIR") or os.path.join(tempfile.gettempdir(), "mindloom-audio")
    return VoiceEngine(cache_dir=cache, timeout=24)

class LessonRequest(BaseModel):
    question: str = Field(min_length=1, max_length=6000)
    level: str | None = Field(default=None, pattern="^(beginner|intermediate|advanced)$")
    subject: str | None = Field(
        default=None,
        pattern="^(mathematics|math|physics|chemistry)$",
    )

@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "mindloom-api",
        "ai_provider_configured": bool(os.getenv("GROQ_API_KEY")),
        "engine_architecture": "exactly_three_subject_engines_shared_reasoning_core",
        "subject_engines": ["Mathematics Engine", "Physics Engine", "Chemistry Engine"],
    }

def _create_lesson(payload: LessonRequest) -> dict[str, Any]:
    ai = _ai()
    route = QuestionRouter(ai).understand(payload.question)
    if not route.get("ok"):
        return {
            "ok": False,
            "stage": "question_routing",
            "error": route.get("error", "প্রশ্নটি বোঝা যায়নি।"),
            "needs_clarification": bool(route.get("needs_clarification")),
        }

    level = payload.level or route.get("level") or "beginner"
    route["level"] = level

    # Exactly three subject engines are permitted; each shares the AI reasoning core.
    subject = payload.subject or route.get("subject") or "mathematics"
    if subject == "math":
        subject = "mathematics"
    if subject not in {"mathematics", "physics", "chemistry"}:
        return {
            "ok": False,
            "stage": "subject_engine_selection",
            "error": "বর্তমানে Mathematics, Physics ও Chemistry-এর জন্য নির্দিষ্ট Engine উপলভ্য।",
            "route": route,
        }
    route["subject"] = subject
    language = route.get("language") or "Bengali"
    intent = route.get("intent") or "explain"
    selected_engine = _subject_engine(subject)
    lesson = selected_engine.generate_lesson(
        subject,
        payload.question,
        language,
        level,
        intent=intent,
    )
    if not isinstance(lesson, dict) or len(lesson.get("steps", [])) < 3:
        return {
            "ok": False,
            "stage": "subject_engine_generation",
            "error": "এই মুহূর্তে নির্ভরযোগ্য পাঠ তৈরি করা যায়নি।",
            "route": route,
        }

    return {
        "ok": True,
        "route": route,
        "engine_execution": {
            "ok": True,
            "status": "subject_engine_completed",
            "engine": {"mathematics": "Mathematics Engine", "physics": "Physics Engine", "chemistry": "Chemistry Engine"}[subject],
            "architecture": "exactly_three_subject_engines_shared_reasoning_core",
            "executions": 1,
        },
        "lesson": lesson,
    }


from typing import Literal
from fastapi import Header
import httpx

class SessionCreate(BaseModel):
    subject: Literal["mathematics", "physics", "chemistry"]
    topic_key: str = Field(min_length=1, max_length=120)
    topic_title: str = Field(min_length=1, max_length=180)
    level: Literal["beginner", "intermediate", "advanced"] = "beginner"

class AttemptCreate(BaseModel):
    session_id: str | None = Field(default=None, max_length=36)
    subject: Literal["mathematics", "physics", "chemistry"]
    topic_key: str = Field(min_length=1, max_length=120)
    skill_key: str = Field(min_length=1, max_length=120)
    is_correct: bool
    error_code: Literal["concept", "formula", "calculation", "unit", "reasoning", "careless", "other"] | None = None
    difficulty: Literal["beginner", "intermediate", "advanced"] = "beginner"
    response_time_ms: int | None = Field(default=None, ge=0, le=3600000)

def _supabase_settings() -> tuple[str, str, str]:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    public_key = os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv("SUPABASE_ANON_KEY", "")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if not url or not public_key or not service_key:
        raise HTTPException(status_code=503, detail="Student data service is not configured.")
    return url, public_key, service_key

def _verified_student(authorization: str | None) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sign in is required.")
    token = authorization[7:].strip()
    if not token or len(token) > 8192:
        raise HTTPException(status_code=401, detail="Invalid access token.")
    url, public_key, _ = _supabase_settings()
    try:
        response = httpx.get(
            f"{url}/auth/v1/user",
            headers={"apikey": public_key, "Authorization": f"Bearer {token}"},
            timeout=8.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Identity verification is temporarily unavailable.") from exc
    if response.status_code != 200:
        raise HTTPException(status_code=401, detail="Your session is invalid or expired.")
    user = response.json()
    if not isinstance(user, dict) or not user.get("id"):
        raise HTTPException(status_code=401, detail="Could not verify your account.")
    return {"id": user["id"], "token": token}

def _db_request(method: str, path: str, *, params=None, json_body=None, prefer=None):
    url, _, service_key = _supabase_settings()
    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer
    try:
        response = httpx.request(
            method, f"{url}/rest/v1/{path}", params=params,
            json=json_body, headers=headers, timeout=10.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Student data storage is temporarily unavailable.") from exc
    if response.status_code >= 400:
        # Never expose database responses, SQL, credentials, or user data to clients.
        raise HTTPException(status_code=503, detail="Could not save or load student progress.")
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError:
        return None

def _create_learning_session(payload: SessionCreate, student_id: str):
    rows = _db_request("POST", "learning_sessions", json_body={
        "student_id": student_id, "subject": payload.subject,
        "topic_key": payload.topic_key.strip(), "topic_title": payload.topic_title.strip(),
        "level": payload.level,
    }, prefer="return=representation")
    return rows[0] if isinstance(rows, list) and rows else None

def _record_assessment(payload: AttemptCreate, student_id: str):
    if payload.session_id:
        owned = _db_request("GET", "learning_sessions",
            params={"id": f"eq.{payload.session_id}", "student_id": f"eq.{student_id}", "select": "id", "limit": "1"})
        if not owned:
            raise HTTPException(status_code=404, detail="Learning session was not found.")
    base = {
        "student_id": student_id, "session_id": payload.session_id,
        "subject": payload.subject, "topic_key": payload.topic_key.strip(),
        "skill_key": payload.skill_key.strip(), "is_correct": payload.is_correct,
        "error_code": payload.error_code, "difficulty": payload.difficulty,
        "response_time_ms": payload.response_time_ms,
    }
    _db_request("POST", "assessment_attempts", json_body=base, prefer="return=minimal")
    attempts = _db_request("GET", "assessment_attempts", params={
        "student_id": f"eq.{student_id}", "subject": f"eq.{payload.subject}",
        "skill_key": f"eq.{payload.skill_key.strip()}",
        "select": "is_correct,error_code,created_at", "order": "created_at.desc", "limit": "50",
    }) or []
    total = len(attempts)
    correct = sum(1 for item in attempts if item.get("is_correct") is True)
    mastery = round((correct / total) * 100, 2) if total else 0.0
    _db_request("POST", "skill_mastery", json_body={
        "student_id": student_id, "subject": payload.subject,
        "skill_key": payload.skill_key.strip(), "attempts_total": total,
        "correct_total": correct, "mastery_score": mastery,
    }, params={"on_conflict": "student_id,subject,skill_key"},
       prefer="resolution=merge-duplicates,return=minimal")
    if payload.error_code and not payload.is_correct:
        pattern = _db_request("GET", "error_patterns", params={
            "student_id": f"eq.{student_id}", "subject": f"eq.{payload.subject}",
            "skill_key": f"eq.{payload.skill_key.strip()}",
            "error_code": f"eq.{payload.error_code}", "select": "id,occurrences", "limit": "1",
        }) or []
        next_count = (int(pattern[0].get("occurrences", 0)) + 1) if pattern else 1
        _db_request("POST", "error_patterns", json_body={
            "student_id": student_id, "subject": payload.subject,
            "skill_key": payload.skill_key.strip(), "error_code": payload.error_code,
            "occurrences": next_count, "last_seen_at": datetime.now(timezone.utc).isoformat(),
        }, params={"on_conflict": "student_id,subject,skill_key,error_code"},
           prefer="resolution=merge-duplicates,return=minimal")
        if next_count >= 3:
            recurring_pending = _db_request("GET", "learning_recommendations", params={
                "student_id": f"eq.{student_id}", "subject": f"eq.{payload.subject}",
                "skill_key": f"eq.{payload.skill_key.strip()}",
                "reason_code": "eq.repeated_error", "status": "eq.pending",
                "select": "id", "limit": "1",
            }) or []
            if not recurring_pending:
                _db_request("POST", "learning_recommendations", json_body={
                    "student_id": student_id, "subject": payload.subject,
                    "skill_key": payload.skill_key.strip(),
                    "recommendation_type": "review", "reason_code": "repeated_error",
                }, prefer="return=minimal")
    # Avoid labeling a learner weak from one or two mistakes.
    if total >= 3 and mastery < 60:
        pending = _db_request("GET", "learning_recommendations", params={
            "student_id": f"eq.{student_id}", "subject": f"eq.{payload.subject}",
            "skill_key": f"eq.{payload.skill_key.strip()}", "status": "eq.pending",
            "select": "id", "limit": "1",
        }) or []
        if not pending:
            _db_request("POST", "learning_recommendations", json_body={
                "student_id": student_id, "subject": payload.subject,
                "skill_key": payload.skill_key.strip(),
                "recommendation_type": "practice", "reason_code": "low_mastery",
            }, prefer="return=minimal")
    return {"attempts_total": total, "correct_total": correct, "mastery_score": mastery,
            "needs_review": total >= 3 and mastery < 60}

def _load_roadmap(student_id: str):
    sessions = _db_request("GET", "learning_sessions", params={
        "student_id": f"eq.{student_id}", "select": "id,subject,topic_key,topic_title,level,status,started_at,completed_at",
        "order": "started_at.desc", "limit": "100",
    }) or []
    mastery = _db_request("GET", "skill_mastery", params={
        "student_id": f"eq.{student_id}", "select": "subject,skill_key,attempts_total,correct_total,mastery_score,last_practiced_at",
        "order": "updated_at.desc", "limit": "100",
    }) or []
    errors = _db_request("GET", "error_patterns", params={
        "student_id": f"eq.{student_id}", "select": "subject,skill_key,error_code,occurrences,last_seen_at",
        "order": "last_seen_at.desc", "limit": "100",
    }) or []
    recommendations = _db_request("GET", "learning_recommendations", params={
        "student_id": f"eq.{student_id}", "status": "eq.pending",
        "select": "id,subject,skill_key,recommendation_type,reason_code,created_at",
        "order": "created_at.desc", "limit": "50",
    }) or []
    completed = sum(1 for item in sessions if item.get("status") == "completed")
    return {"sessions": sessions, "mastery": mastery, "recurring_errors": errors,
            "recommendations": recommendations,
            "summary": {"sessions_total": len(sessions), "sessions_completed": completed,
                        "skills_tracked": len(mastery)}}

@app.post("/api/progress/sessions")
async def create_progress_session(payload: SessionCreate, authorization: str | None = Header(default=None)):
    student = await run_in_threadpool(_verified_student, authorization)
    row = await run_in_threadpool(_create_learning_session, payload, student["id"])
    if not row:
        raise HTTPException(status_code=503, detail="Learning session could not be created.")
    return {"ok": True, "session": row}

@app.post("/api/progress/attempts")
async def create_progress_attempt(payload: AttemptCreate, authorization: str | None = Header(default=None)):
    student = await run_in_threadpool(_verified_student, authorization)
    result = await run_in_threadpool(_record_assessment, payload, student["id"])
    return {"ok": True, "progress": result}

@app.post("/api/progress/sessions/{session_id}/complete")
async def complete_progress_session(session_id: str, authorization: str | None = Header(default=None)):
    student = await run_in_threadpool(_verified_student, authorization)
    rows = await run_in_threadpool(
        _db_request, "PATCH", "learning_sessions",
        params={"id": f"eq.{session_id}", "student_id": f"eq.{student['id']}"},
        json_body={"status": "completed", "completed_at": datetime.now(timezone.utc).isoformat()},
        prefer="return=representation",
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Learning session was not found.")
    return {"ok": True, "session": rows[0]}

@app.get("/api/progress/roadmap")
async def get_progress_roadmap(authorization: str | None = Header(default=None)):
    student = await run_in_threadpool(_verified_student, authorization)
    roadmap = await run_in_threadpool(_load_roadmap, student["id"])
    return {"ok": True, "roadmap": roadmap}

class VoiceRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    language: str = Field(default="bengali", pattern="^(bengali|english|bn|en)$")

@app.post("/api/voice")
async def create_voice(payload: VoiceRequest):
    try:
        audio_path = await run_in_threadpool(_voice().generate_voice, payload.text, payload.language)
        if audio_path is None:
            raise HTTPException(status_code=503, detail=f"বাংলা/ইংরেজি ভয়েস তৈরি করা যায়নি: {_voice().last_error or 'voice provider unavailable'}")
        return FileResponse(str(audio_path), media_type="audio/mpeg", filename="mindloom-narration.mp3")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Voice service unavailable ({type(exc).__name__}).") from exc

@app.post("/api/lesson")
async def create_lesson(payload: LessonRequest) -> dict[str, Any]:
    if not payload.question.strip():
        raise HTTPException(status_code=422, detail="প্রশ্নটি খালি রাখা যাবে না।")
    try:
        return await run_in_threadpool(_create_lesson, payload)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"MindLoom lesson service unavailable ({type(exc).__name__}).",
        ) from exc
