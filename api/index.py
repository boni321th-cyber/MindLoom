from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from src.ai_engine import AIEngine
from src.engines.question_router import QuestionRouter
from src.engines.task_planner import TaskPlanner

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

class LessonRequest(BaseModel):
    question: str = Field(min_length=1, max_length=6000)
    level: str | None = Field(default=None, pattern="^(beginner|intermediate|advanced)$")

@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "mindloom-api",
        "ai_provider_configured": bool(os.getenv("GROQ_API_KEY")),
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

    # Keep the first serverless deployment lean. Deterministic subject engines
    # are being moved behind separately scoped endpoints to avoid importing the
    # complete scientific-computing stack into every Python Function.
    lesson = ai.generate_lesson(
        route.get("subject", "general"),
        route.get("topic") or payload.question,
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
        }

    return {
        "ok": True,
        "route": route,
        "plan": plan,
        "engine_execution": {
            "ok": False,
            "status": "deferred_to_subject_engine_services",
            "executions": [],
        },
        "lesson": lesson,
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
