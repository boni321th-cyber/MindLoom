from __future__ import annotations

import json
import os
from datetime import datetime, timezone
import urllib.error
import urllib.parse
import urllib.request
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from src.ai_engine import AIEngine
from src.engines.execution_orchestrator import ExecutionOrchestrator
from src.engines.global_core import get_global_core
from src.engines.question_router import QuestionRouter
from src.engines.task_planner import TaskPlanner

app = FastAPI(title="MindLoom API", version="1.2.0")
origins = [v.strip() for v in os.getenv("MINDLOOM_ALLOWED_ORIGINS", "").split(",") if v.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@lru_cache(maxsize=1)
def _ai() -> AIEngine:
    return AIEngine()


@lru_cache(maxsize=1)
def _orchestrator() -> ExecutionOrchestrator:
    return ExecutionOrchestrator()


class LessonRequest(BaseModel):
    question: str = Field(min_length=1, max_length=6000)
    level: str | None = Field(default=None, pattern="^(beginner|intermediate|advanced)$")


def _supabase_config() -> tuple[str, str]:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv("SUPABASE_ANON_KEY", "")
    if not url or not key:
        raise HTTPException(status_code=503, detail="Supabase is not configured on the API server.")
    return url, key


def _sb_request(path: str, token: str, *, method: str = "GET", body: Any = None,
                service: bool = False, prefer: str | None = None) -> tuple[Any, str | None]:
    url, publishable = _supabase_config()
    service_key = (os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_SECRET_KEY", "")) if service else ""
    if service and not service_key:
        raise HTTPException(status_code=503, detail="Admin data access is not configured on the API server.")
    key = service_key or publishable
    headers = {"apikey": key, "Authorization": f"Bearer {key if service else token}",
               "Accept": "application/json"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    if prefer:
        headers["Prefer"] = prefer
    request = urllib.request.Request(f"{url}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            payload = response.read().decode("utf-8")
            content_range = response.headers.get("Content-Range")
            return (json.loads(payload) if payload else None), content_range
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        if exc.code in (401, 403):
            raise HTTPException(status_code=401, detail="Your session is invalid or no longer authorized.") from exc
        raise HTTPException(status_code=502, detail=f"Supabase request failed ({exc.code}).") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(status_code=503, detail="Supabase is temporarily unavailable.") from exc


def _authenticated_user(authorization: str | None) -> tuple[dict[str, Any], str]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    token = authorization[7:].strip()
    if not token or len(token) > 8192:
        raise HTTPException(status_code=401, detail="Invalid session.")
    user, _ = _sb_request("/auth/v1/user", token)
    if not isinstance(user, dict) or not user.get("id"):
        raise HTTPException(status_code=401, detail="Invalid session.")
    return user, token


def _rest_rows(table: str, query: str, token: str, limit: int = 100) -> list[dict[str, Any]]:
    path = f"/rest/v1/{table}?{query}&limit={limit}"
    rows, _ = _sb_request(path, token)
    return rows if isinstance(rows, list) else []


@app.get("/api/health")
async def health() -> dict[str, Any]:
    core = get_global_core()
    return {
        "status": "ok",
        "service": "mindloom-api",
        "version": "1.2.0",
        "ai_provider_configured": bool(os.getenv("GROQ_API_KEY")),
        "supabase_configured": bool(os.getenv("SUPABASE_URL") and
            (os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv("SUPABASE_ANON_KEY"))),
        "admin_data_configured": bool(os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_SECRET_KEY")),
        "engine_architecture": core.health(),
    }


def _create_lesson(payload: LessonRequest, token: str | None = None,
                   user: dict[str, Any] | None = None) -> dict[str, Any]:
    ai = _ai()
    route = QuestionRouter(ai).understand(payload.question)
    if not route.get("ok"):
        return {"ok": False, "stage": "question_routing",
                "error": route.get("error", "প্রশ্নটি বোঝা যায়নি।"),
                "needs_clarification": bool(route.get("needs_clarification"))}

    level = payload.level or route.get("level") or "beginner"
    route["level"] = level
    plan = TaskPlanner().plan(route)
    execution = _orchestrator().execute(route)
    subject = str(route.get("subject") or "general").strip().lower()
    if subject == "math":
        subject = "mathematics"

    if execution.get("status") == "no_matching_capability":
        execution = {"ok": True, "status": "handled_by_global_ai_engine",
                     "engine": "global_ai_engine", "executions": []}

    lesson = ai.generate_lesson(
        "math" if subject == "mathematics" else subject,
        payload.question, route.get("language") or "Bengali", level,
        intent=route.get("intent", "explain"),
    )
    if not isinstance(lesson, dict) or len(lesson.get("steps", [])) < 3:
        return {"ok": False, "stage": "lesson_generation",
                "error": "এই মুহূর্তে পাঠ তৈরি করা যাচ্ছে না।", "route": route,
                "plan": plan, "engine_execution": execution}

    result = {"ok": True, "route": route, "plan": plan, "engine_execution": execution,
              "lesson": lesson, "engine_architecture": "three_subject_engines_plus_one_global_ai"}
    if token and user:
        title = str(lesson.get("title") or payload.question[:160])[:180]
        topic = str(route.get("topic") or payload.question[:120]).strip()[:120] or "lesson"
        subject_value = subject if subject in {
            "mathematics", "physics", "chemistry", "biology", "geography", "ict",
            "statistics", "economics", "bangla", "english", "electronics", "astronomy", "music"
        } else "general"
        saved, _ = _sb_request(
            "/rest/v1/learning_sessions",
            token, method="POST",
            body={"student_id": user["id"], "subject": subject_value,
                  "topic_key": topic.lower().replace(" ", "-")[:120],
                  "topic_title": title, "level": level, "status": "started",
                  "lesson_content": lesson},
            prefer="return=representation",
        )
        if isinstance(saved, list) and saved:
            result["session"] = saved[0]
        _sb_request(
            "/rest/v1/activity_events", token, method="POST",
            body={"user_id": user["id"], "event_type": "lesson_started",
                  "subject": subject_value, "resource_key": topic[:120],
                  "metadata": {"level": level}},
            prefer="return=minimal",
        )
        result["saved"] = bool(result.get("session"))
    return result


@app.post("/api/lesson")
async def create_lesson(payload: LessonRequest,
                        authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not payload.question.strip():
        raise HTTPException(status_code=422, detail="প্রশ্নটি খালি রাখা যাবে না।")
    user = token = None
    if authorization:
        user, token = await run_in_threadpool(_authenticated_user, authorization)
    try:
        return await run_in_threadpool(_create_lesson, payload, token, user)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503,
            detail=f"MindLoom lesson service unavailable ({type(exc).__name__}).") from exc


@app.get("/api/progress")
async def student_progress(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user, token = await run_in_threadpool(_authenticated_user, authorization)
    uid = urllib.parse.quote(user["id"])
    profile = _rest_rows("student_profiles", f"select=user_id,display_name,grade_level,preferred_language,created_at&user_id=eq.{uid}", token, 1)
    sessions = _rest_rows("learning_sessions", f"select=id,subject,topic_key,topic_title,lesson_content,level,status,started_at,completed_at&student_id=eq.{uid}&order=started_at.desc", token, 100)
    mastery = _rest_rows("skill_mastery", f"select=subject,skill_key,attempts_total,correct_total,mastery_score,last_practiced_at&student_id=eq.{uid}&order=mastery_score.asc", token, 100)
    errors = _rest_rows("error_patterns", f"select=subject,skill_key,error_code,occurrences,last_seen_at&student_id=eq.{uid}&order=occurrences.desc", token, 100)
    recommendations = _rest_rows("learning_recommendations", f"select=subject,skill_key,recommendation_type,reason_code,status,created_at&student_id=eq.{uid}&status=eq.pending&order=created_at.desc", token, 50)
    completed = sum(1 for s in sessions if s.get("status") == "completed")
    return {"ok": True, "user": {"id": user["id"], "email": user.get("email")},
            "profile": profile[0] if profile else None,
            "stats": {"sessions": len(sessions), "completed": completed,
                      "completion_rate": round(completed / len(sessions) * 100) if sessions else 0,
                      "skills_tracked": len(mastery)},
            "sessions": sessions, "mastery": mastery, "weaknesses": errors,
            "recommendations": recommendations}


@app.patch("/api/sessions/{session_id}/complete")
async def complete_session(session_id: str,
                           authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user, token = await run_in_threadpool(_authenticated_user, authorization)
    safe_id = urllib.parse.quote(session_id, safe="")
    rows, _ = await run_in_threadpool(
        _sb_request, f"/rest/v1/learning_sessions?id=eq.{safe_id}&student_id=eq.{user['id']}",
        token, method="PATCH",
        body={"status": "completed", "completed_at": datetime.now(timezone.utc).isoformat()},
        prefer="return=representation",
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Session not found.")
    _sb_request("/rest/v1/activity_events", token, method="POST",
        body={"user_id": user["id"], "event_type": "lesson_completed",
              "subject": rows[0].get("subject"), "resource_key": rows[0].get("topic_key"),
              "metadata": {"session_id": session_id}}, prefer="return=minimal")
    return {"ok": True, "session": rows[0]}


@app.get("/api/admin/overview")
async def admin_overview(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user, token = await run_in_threadpool(_authenticated_user, authorization)
    app_metadata = user.get("app_metadata") or {}
    if app_metadata.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    service_token = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if not service_token:
        raise HTTPException(status_code=503, detail="Admin data access is not configured on the API server.")
    activity = _rest_rows("activity_events", "select=user_id,event_type,subject,resource_key,created_at&order=created_at.desc", service_token, 100)
    profiles = _rest_rows("student_profiles", "select=user_id,display_name,grade_level,preferred_language,created_at&order=created_at.desc", service_token, 100)
    sessions = _rest_rows("learning_sessions", "select=id,student_id,subject,topic_title,status,started_at&order=started_at.desc", service_token, 100)
    return {"ok": True, "admin": {"id": user["id"], "email": user.get("email")},
            "totals": {"students": len(profiles), "sessions": len(sessions),
                       "completed_sessions": sum(1 for x in sessions if x.get("status") == "completed")},
            "students": profiles, "recent_sessions": sessions[:30], "recent_activity": activity[:50]}
