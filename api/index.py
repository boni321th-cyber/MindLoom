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
    subject: str | None = Field(
        default=None,
        pattern="^(mathematics|math|physics|chemistry|biology|geography|ict|economics|statistics|history|bangla|english|science|general)$",
    )

@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "mindloom-api",
        "ai_provider_configured": bool(os.getenv("GROQ_API_KEY")),
        "engine_architecture": "single_global_engine",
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

    # One shared AIEngine handles every subject. Subject is contextual guidance,
    # never a separate engine/service.
    subject = payload.subject or route.get("subject") or "general"
    if subject == "math":
        subject = "mathematics"
    route["subject"] = subject
    language = route.get("language") or "Bengali"
    intent = route.get("intent") or "explain"
    lesson = ai.generate_lesson(
        subject,
        payload.question,
        language,
        level,
        intent=intent,
    )
    if not isinstance(lesson, dict) or len(lesson.get("steps", [])) < 3:
        return {
            "ok": False,
            "stage": "global_engine_generation",
            "error": "এই মুহূর্তে নির্ভরযোগ্য পাঠ তৈরি করা যায়নি।",
            "route": route,
        }

    return {
        "ok": True,
        "route": route,
        "engine_execution": {
            "ok": True,
            "status": "global_engine_completed",
            "engine": "AIEngine",
            "architecture": "single_global_engine",
            "executions": 1,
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
