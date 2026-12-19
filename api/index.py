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
from src.engines.engine_dispatch import get_lesson_engine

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

@lru_cache(maxsize=1)
def _voice() -> VoiceEngine:
    cache = os.getenv("MINDLOOM_AUDIO_CACHE_DIR") or os.path.join(tempfile.gettempdir(), "mindloom-audio")
    return VoiceEngine(cache_dir=cache, timeout=24)

class LessonRequest(BaseModel):
    question: str = Field(min_length=1, max_length=6000)
    level: str | None = Field(default=None, pattern="^(beginner|intermediate|advanced)$")
    subject: str | None = Field(
        default=None,
        pattern="^(mathematics|math|physics|chemistry|biology|geography|geo|ict|statistics|economics|bangla|bengali|english|electronics|electronic|astronomy|music|song)$",
    )

@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "mindloom-api",
        "ai_provider_configured": bool(os.getenv("GROQ_API_KEY")),
        "engine_architecture": "three_subject_adapters_plus_global_learning_engine",
        "subject_engines": ["Mathematics Engine", "Physics Engine", "Chemistry Engine"],
        "global_engine_subjects": "All subjects other than Mathematics, Physics, and Chemistry",
        "shared_capabilities": ["Multilingual language detection", "Shared diagram capability"],
    }

@app.get("/api/health/ai")
async def ai_provider_health() -> dict[str, Any]:
    """Verify Groq authentication and configured model access without generating tokens."""
    ai = _ai()
    configured_models = list(ai.models)
    if not str(getattr(ai, "api_key", "") or "").strip():
        return {
            "status": "not_configured",
            "key_present": False,
            "client_initialized": bool(ai.client),
            "configured_models": configured_models,
        }
    if ai.client is None:
        return {
            "status": "client_initialization_failed",
            "key_present": True,
            "client_initialized": False,
            "configured_models": configured_models,
        }

    try:
        response = await run_in_threadpool(ai.client.models.list)
        available = {
            str(getattr(model, "id", "") or "")
            for model in getattr(response, "data", [])
        }
        available.discard("")
        matched = [name for name in configured_models if name in available]
        missing = [name for name in configured_models if name not in available]
        return {
            "status": "connected" if matched else "no_configured_models_available",
            "key_present": True,
            "client_initialized": True,
            "configured_models": configured_models,
            "available_configured_models": matched,
            "unavailable_configured_models": missing,
        }
    except Exception as exc:
        provider_code = getattr(exc, "status_code", None)
        if provider_code in (401, 403):
            status = "authentication_failed"
        elif provider_code == 429:
            status = "rate_limited"
        elif isinstance(provider_code, int) and provider_code >= 500:
            status = "provider_unavailable"
        else:
            status = "connection_failed"
        return {
            "status": status,
            "key_present": True,
            "client_initialized": True,
            "configured_models": configured_models,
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

    # Subject lessons share the AI reasoning core; deterministic capabilities route through GlobalCore.
    subject = payload.subject or route.get("subject") or "mathematics"
    if subject == "math":
        subject = "mathematics"
    if subject == "geo":
        subject = "geography"
    if subject == "bengali":
        subject = "bangla"
    if subject == "electronic":
        subject = "electronics"
    if subject == "song":
        subject = "music"
    # An explicit student selection wins, but a capability inferred for a different
    # subject must never be executed against the selected engine.
    if payload.subject:
        routed_subject = route.get("subject")
        if routed_subject != subject:
            route["engine_capability"] = ""
            route["engine_payload"] = {}
    supported_subjects = {"mathematics", "physics", "chemistry", "biology", "geography", "ict", "statistics", "economics", "bangla", "english", "electronics", "astronomy", "music"}
    if subject not in supported_subjects:
        return {
            "ok": False,
            "stage": "global_engine_subject_context",
            "error": "বিষয়টি MindLoom-এর সমর্থিত বিষয়গুলোর মধ্যে নেই।",
            "route": route,
        }
    route["subject"] = subject
    capability_execution = None
    capability_id = str(route.get("engine_capability") or "").strip()
    # domain_query is a semantic routing label, not a deterministic calculation.
    # It must continue through the same Global Learning Engine without a calculator.
    if capability_id and capability_id != "domain_query":
        from src.engines.global_capabilities import execute_global_capability
        capability_execution = execute_global_capability(
            capability_id, route.get("engine_payload") or {}
        )
        if capability_execution.get("status") != "executed" or not capability_execution.get("ok"):
            return {
                "ok": False,
                "stage": "global_capability_execution",
                "error": "এই নির্দিষ্ট হিসাবটি এখনো নির্ভরযোগ্যভাবে সম্পন্ন করা যাচ্ছে না।",
                "capability_execution": capability_execution,
                "route": route,
            }
    language = route.get("language") or "Bengali"
    intent = route.get("intent") or "explain"
    # The three core adapters lock the domain but delegate to this exact shared AI instance.
    # All other subjects call the same instance directly; no adapter creates a model client.
    lesson_engine = get_lesson_engine(subject, global_engine=ai)
    lesson = lesson_engine.generate_lesson(
        subject,
        payload.question,
        language,
        level,
        intent=intent,
        execution_evidence=capability_execution,
    )
    if (
        not isinstance(lesson, dict)
        or len(lesson.get("steps", [])) < 3
        or lesson.get("_reason") == "generation_failed"
        or lesson.get("_model") == "fallback"
    ):
        return {
            "ok": False,
            "stage": "global_engine_generation",
            "error": "এই মুহূর্তে নির্ভরযোগ্য পাঠ তৈরি করা যায়নি।",
            "route": route,
        }

    engine_name = getattr(lesson_engine, "ENGINE_NAME", None)
    if not isinstance(engine_name, str):
        engine_name = "Global Learning Engine"

    return {
        "ok": True,
        "route": route,
        "engine_execution": {
            "ok": True,
            "status": "subject_adapter_completed" if engine_name != "Global Learning Engine" else "global_engine_completed",
            "engine": engine_name,
            "architecture": "three_subject_adapters_plus_shared_global_learning_engine",
            "executions": 1,
        },
        "capability_execution": capability_execution,
        "lesson": lesson,
    }


from typing import Literal
from fastapi import Header
import httpx

class SessionCreate(BaseModel):
    subject: Literal["mathematics", "physics", "chemistry", "biology", "geography", "ict", "statistics", "economics", "bangla", "english", "electronics", "astronomy", "music"]
    topic_key: str = Field(min_length=1, max_length=120)
    topic_title: str = Field(min_length=1, max_length=180)
    level: Literal["beginner", "intermediate", "advanced"] = "beginner"

class StudentProfileUpdate(BaseModel):
    grade_level: Literal["6", "7", "8", "9", "10", "11", "12", "other"]
    display_name: str | None = Field(default=None, max_length=80)

class AttemptCreate(BaseModel):
    session_id: str | None = Field(default=None, max_length=36)
    subject: Literal["mathematics", "physics", "chemistry", "biology", "geography", "ict", "statistics", "economics", "bangla", "english", "electronics", "astronomy", "music"]
    topic_key: str = Field(min_length=1, max_length=120)
    skill_key: str = Field(min_length=1, max_length=120)
    is_correct: bool
    error_code: Literal["concept", "formula", "calculation", "unit", "reasoning", "careless", "other"] | None = None
    difficulty: Literal["beginner", "intermediate", "advanced"] = "beginner"
    response_time_ms: int | None = Field(default=None, ge=0, le=3600000)

def _supabase_settings() -> tuple[str, str, str]:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    public_key = os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv("SUPABASE_ANON_KEY", "")
    service_key = os.getenv("SUPABASE_SECRET_KEY") or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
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
    # Supabase's new sb_secret_* keys are opaque API keys, not JWTs.
    # Send them only via apikey; the API gateway maps the key to the server role.
    headers = {
        "apikey": service_key,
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
            params={"id": f"eq.{payload.session_id}", "student_id": f"eq.{student_id}",
                    "select": "id,subject,topic_key", "limit": "1"})
        if not owned:
            raise HTTPException(status_code=404, detail="Learning session was not found.")
        # Keep assessment metadata bound to the session that the student actually started.
        # This prevents attempts being silently attributed to another subject or topic.
        session = owned[0]
        if session.get("subject") != payload.subject or session.get("topic_key") != payload.topic_key.strip():
            raise HTTPException(status_code=409, detail="Assessment subject or topic does not match the learning session.")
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
    attempts = _db_request("GET", "assessment_attempts", params={
        "student_id": f"eq.{student_id}",
        "select": "subject,skill_key,is_correct,error_code,response_time_ms,created_at",
        "order": "created_at.desc", "limit": "200",
    }) or []
    error_labels = {
        "concept": "ধারণা বুঝতে সমস্যা",
        "formula": "সঠিক সূত্র বাছাই",
        "calculation": "হিসাবের ধাপ",
        "unit": "একক রূপান্তর বা ব্যবহার",
        "reasoning": "যুক্তির ধাপ",
        "careless": "অসাবধানতাজনিত ভুল",
        "other": "অন্যান্য ভুল",
    }
    weakness_analysis = []
    for item in mastery:
        recent = [a for a in attempts if a.get("subject") == item["subject"] and a.get("skill_key") == item["skill_key"]]
        recent = list(reversed(recent[:20]))
        total = len(recent)
        recent_accuracy = round(100 * sum(1 for a in recent[-10:] if a.get("is_correct")) / len(recent[-10:]), 1) if recent else None
        previous = recent[-20:-10]
        previous_accuracy = round(100 * sum(1 for a in previous if a.get("is_correct")) / len(previous), 1) if previous else None
        times = sorted(a["response_time_ms"] for a in recent if isinstance(a.get("response_time_ms"), int))
        median_time = (times[(len(times)-1)//2] + times[len(times)//2]) // 2 if times else None
        related_errors = [e for e in errors if e.get("subject") == item["subject"] and e.get("skill_key") == item["skill_key"]]
        related_errors.sort(key=lambda e: int(e.get("occurrences", 0)), reverse=True)
        top_error = related_errors[0] if related_errors else None
        score = float(item.get("mastery_score") or 0)
        if int(item.get("attempts_total") or 0) < 3:
            status, severity = "তথ্য অপর্যাপ্ত", "insufficient"
        elif score < 45:
            status, severity = "অধিক অনুশীলন দরকার", "high"
        elif score < 65:
            status, severity = "ধারণা আরও মজবুত করতে হবে", "medium"
        elif score < 80:
            status, severity = "উন্নতির পথে", "developing"
        else:
            status, severity = "ভালোভাবে আয়ত্ত", "secure"
        weakness_analysis.append({
            "subject": item["subject"], "skill_key": item["skill_key"],
            "mastery_score": score, "attempts_total": int(item.get("attempts_total") or 0),
            "status": status, "severity": severity,
            "recent_accuracy": recent_accuracy,
            "accuracy_change": round(recent_accuracy - previous_accuracy, 1) if recent_accuracy is not None and previous_accuracy is not None else None,
            "median_response_time_ms": median_time,
            "top_error": {"code": top_error["error_code"], "label": error_labels.get(top_error["error_code"], "অন্যান্য ভুল"), "occurrences": int(top_error.get("occurrences", 0))} if top_error else None,
            "confidence": "ভালো" if total >= 10 else ("মাঝারি" if total >= 5 else "প্রাথমিক"),
            "next_action": (
                "ভিত্তিগত ধারণা ও একটি সহজ উদাহরণ আবার শেখো" if severity == "high" else
                "সূত্র/একক/যুক্তির নির্দিষ্ট ভুলটি নিয়ে নির্দেশিত অনুশীলন করো" if severity == "medium" else
                "মিশ্র প্রশ্নে প্রয়োগ করে পুনরায় যাচাই করো" if severity == "developing" else
                "কিছুদিন পর নতুন প্রশ্নে দক্ষতা ধরে আছে কি না যাচাই করো" if severity == "secure" else
                "আরও ৩টি ভিন্ন প্রশ্নের উত্তর দাও; এখনই দুর্বল বলা যাবে না"
            ),
        })
    completed = sum(1 for item in sessions if item.get("status") == "completed")
    return {"sessions": sessions, "mastery": mastery, "recurring_errors": errors,
            "recommendations": recommendations, "weakness_analysis": weakness_analysis,
            "summary": {"sessions_total": len(sessions), "sessions_completed": completed,
                        "skills_tracked": len(mastery), "attempts_total": len(attempts)}}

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

def _load_student_position(student_id: str):
    profiles = _db_request("GET", "student_profiles", params={
        "user_id": f"eq.{student_id}", "select": "user_id,display_name,grade_level,preferred_language", "limit": "1",
    }) or []
    profile = profiles[0] if profiles else None
    if not profile:
        return {"profile": None, "position": {"available": False, "reason": "profile_missing"}}
    grade = profile.get("grade_level")
    own_rows = _db_request("GET", "skill_mastery", params={
        "student_id": f"eq.{student_id}", "select": "skill_key,attempts_total,mastery_score",
        "limit": "100",
    }) or []
    own_attempts = sum(int(x.get("attempts_total") or 0) for x in own_rows)
    eligible_own = [x for x in own_rows if int(x.get("attempts_total") or 0) >= 1]
    own_score = (sum(float(x.get("mastery_score") or 0) for x in eligible_own) / len(eligible_own)) if eligible_own else None
    base = {"available": False, "reason": "grade_required", "own_score": round(own_score, 1) if own_score is not None else None,
            "attempts_total": own_attempts, "skills_tracked": len(eligible_own)}
    if not grade:
        return {"profile": profile, "position": base}
    peers = _db_request("GET", "student_profiles", params={
        "grade_level": f"eq.{grade}", "select": "user_id", "limit": "500",
    }) or []
    peer_ids = [p["user_id"] for p in peers if p.get("user_id") and p["user_id"] != student_id][:499]
    # Always reserve one slot for the requesting student; never accidentally rank without them.
    peer_ids.append(student_id)
    if not peer_ids:
        return {"profile": profile, "position": {**base, "reason": "cohort_too_small"}}
    mastery_rows = _db_request("GET", "skill_mastery", params={
        "student_id": f"in.({','.join(peer_ids)})",
        "select": "student_id,skill_key,attempts_total,mastery_score", "limit": "5000",
    }) or []
    by_student = {}
    for row in mastery_rows:
        bucket = by_student.setdefault(row["student_id"], [])
        bucket.append(row)
    cohort = []
    for uid, rows in by_student.items():
        total = sum(int(r.get("attempts_total") or 0) for r in rows)
        valid = [r for r in rows if int(r.get("attempts_total") or 0) > 0]
        if total >= 10 and len(valid) >= 3:
            cohort.append({"id": uid, "score": sum(float(r.get("mastery_score") or 0) for r in valid) / len(valid)})
    me = next((x for x in cohort if x["id"] == student_id), None)
    if not me:
        return {"profile": profile, "position": {**base, "reason": "more_evidence_needed", "cohort_size": len(cohort)}}
    if len(cohort) < 10:
        return {"profile": profile, "position": {**base, "reason": "cohort_too_small", "cohort_size": len(cohort)}}
    rank = 1 + sum(1 for x in cohort if x["score"] > me["score"])
    percentile = round(100 * sum(1 for x in cohort if x["score"] <= me["score"]) / len(cohort), 1)
    return {"profile": profile, "position": {
        "available": True, "grade_level": grade, "cohort_size": len(cohort),
        "rank": rank, "percentile": percentile, "own_score": round(me["score"], 1),
        "attempts_total": own_attempts, "skills_tracked": len(eligible_own),
        "method": "same_grade_mastery_cohort_min_10_students_min_10_attempts_3_skills",
    }}

@app.post("/api/progress/profile")
async def update_progress_profile(payload: StudentProfileUpdate, authorization: str | None = Header(default=None)):
    student = await run_in_threadpool(_verified_student, authorization)
    body = {"grade_level": payload.grade_level, "updated_at": datetime.now(timezone.utc).isoformat()}
    if payload.display_name is not None:
        body["display_name"] = payload.display_name.strip() or None
    rows = await run_in_threadpool(
        _db_request, "PATCH", "student_profiles",
        params={"user_id": f"eq.{student['id']}", "select": "user_id,display_name,grade_level,preferred_language"},
        json_body=body, prefer="return=representation",
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Student profile was not found.")
    return {"ok": True, "profile": rows[0]}

@app.get("/api/progress/position")
async def get_progress_position(authorization: str | None = Header(default=None)):
    student = await run_in_threadpool(_verified_student, authorization)
    result = await run_in_threadpool(_load_student_position, student["id"])
    return {"ok": True, **result}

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
async def create_lesson(
    payload: LessonRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    if not payload.question.strip():
        raise HTTPException(status_code=422, detail="প্রশ্নটি খালি রাখা যাবে না।")
    # Guest requests are allowed without an identity and never create progress rows.
    # If a bearer token is supplied, it must be verified; an invalid/expired token
    # must not silently fall back to guest access.
    if authorization is not None:
        await run_in_threadpool(_verified_student, authorization)
    try:
        return await run_in_threadpool(_create_lesson, payload)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"MindLoom lesson service unavailable ({type(exc).__name__}).",
        ) from exc
