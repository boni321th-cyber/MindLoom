from __future__ import annotations

import os
import tempfile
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
