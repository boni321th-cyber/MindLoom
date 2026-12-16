from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from src.ai_engine import AIEngine
from src.engines.execution_orchestrator import ExecutionOrchestrator
from src.engines.global_core import get_global_core
from src.engines.question_router import QuestionRouter
from src.engines.task_planner import TaskPlanner

app = FastAPI(title="MindLoom API", version="1.1.0")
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
def _orchestrator() -> ExecutionOrchestrator:
    return ExecutionOrchestrator()


class LessonRequest(BaseModel):
    question: str = Field(min_length=1, max_length=6000)
    level: str | None = Field(default=None, pattern="^(beginner|intermediate|advanced)$")


@app.get("/api/health")
async def health() -> dict[str, Any]:
    core = get_global_core()
    return {
        "status": "ok",
        "service": "mindloom-api",
        "version": "1.1.0",
        "ai_provider_configured": bool(os.getenv("GROQ_API_KEY")),
        "supabase_configured": bool(
            os.getenv("SUPABASE_URL") and
            (os.getenv("SUPABASE_ANON_KEY") or os.getenv("SUPABASE_PUBLISHABLE_KEY"))
        ),
        "engine_architecture": core.health(),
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
    plan = TaskPlanner().plan(route)

    # Run only shared deterministic tools and the three permitted subject engines.
    execution = _orchestrator().execute(route)
    subject = str(route.get("subject") or "general").strip().lower()
    if subject == "math":
        subject = "mathematics"

    if execution.get("status") == "no_matching_capability":
        if subject in get_global_core().global_ai_subjects or subject not in get_global_core().subjects:
            execution = {
                "ok": True,
                "status": "handled_by_global_ai_engine",
                "engine": "global_ai_engine",
                "executions": [],
            }
        else:
            execution = {
                "ok": True,
                "status": "global_ai_lesson_fallback",
                "engine": "global_ai_engine",
                "executions": [],
            }

    # The one global AI teaching engine generates the lesson for every subject.
    # Core subject engines add checked calculations/evidence when a capability matches.
    lesson_subject = "math" if subject == "mathematics" else subject
    lesson = ai.generate_lesson(
        lesson_subject,
        payload.question,
        route.get("language") or "Bengali",
        level,
        intent=route.get("intent", "explain"),
    )
    if not isinstance(lesson, dict) or len(lesson.get("steps", [])) < 3:
        return {
            "ok": False,
            "stage": "lesson_generation",
            "error": "এই মুহূর্তে পাঠ তৈরি করা যাচ্ছে না।",
            "route": route,
            "plan": plan,
            "engine_execution": execution,
        }

    return {
        "ok": True,
        "route": route,
        "plan": plan,
        "engine_execution": execution,
        "lesson": lesson,
        "engine_architecture": "three_subject_engines_plus_one_global_ai",
    }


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
