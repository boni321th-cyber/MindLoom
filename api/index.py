"""MindLoom Vercel API entrypoint.

The existing Streamlit application remains in app.py. This ASGI app is the
separate Vercel web entrypoint so the legacy teaching app is not imported
during serverless startup.
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="MindLoom API", version="0.1.0")

SUBJECTS = [
    {"id": "math", "name": "Mathematics", "engine": "equation_lesson / graph_lesson", "status": "engine_present"},
    {"id": "physics", "name": "Physics", "engine": "physics_lesson", "status": "engine_present"},
    {"id": "chemistry", "name": "Chemistry", "engine": "chem_lesson", "status": "engine_present"},
    {"id": "biology", "name": "Biology", "engine": "biology", "status": "engine_present"},
    {"id": "statistics", "name": "Statistics", "engine": "statistics", "status": "engine_present"},
    {"id": "geography", "name": "Geography & Environment", "engine": "geography", "status": "engine_present"},
    {"id": "economics", "name": "Economics", "engine": "economics", "status": "engine_present"},
    {"id": "computer", "name": "Computer / ICT", "engine": "ict", "status": "engine_present"},
    {"id": "english", "name": "English", "engine": "language", "status": "engine_present"},
    {"id": "bangla", "name": "Bangla", "engine": "language", "status": "engine_present"},
    {"id": "history", "name": "History", "engine": "history", "status": "engine_present"},
    {"id": "science", "name": "General Science", "engine": "concepts", "status": "engine_present"},
    {"id": "astronomy", "name": "Astronomy", "engine": None, "status": "planned"},
    {"id": "music", "name": "Music", "engine": None, "status": "planned"},
    {"id": "diagram", "name": "Diagram & Visualisation", "engine": "diagrams", "status": "partial"},
]

class LessonRequest(BaseModel):
    subject: str = Field(min_length=1, max_length=40)
    topic: str = Field(min_length=1, max_length=240)
    language: str = Field(default="Bengali", pattern="^(Bengali|English)$")

@app.get("/api/health")
def health():
    return {"ok": True, "service": "mindloom-api", "version": app.version}

@app.get("/api/subjects")
def subjects():
    return {"subjects": SUBJECTS}

@app.post("/api/lesson/preview")
def lesson_preview(payload: LessonRequest):
    subject = payload.subject.strip().lower()
    allowed = {item["id"] for item in SUBJECTS}
    if subject not in allowed:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Unknown subject")
    # This endpoint validates the lesson request contract. Subject-specific
    # generation is deliberately delegated to the existing engines in later
    # integration steps; it does not invent lesson content.
    return {
        "accepted": True,
        "subject": subject,
        "topic": payload.topic.strip(),
        "language": payload.language,
        "engine_status": next(item["status"] for item in SUBJECTS if item["id"] == subject),
    }

@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse("""<!doctype html>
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
footer{margin-top:52px;color:#777;font-size:13px}
</style></head><body><main class="wrap">
<nav><div class="brand">◉ MindLoom</div><span class="pill">Interactive learning platform</span></nav>
<h1>Understand more.<br>Learn by exploring.</h1>
<p class="lead">A learning workspace for clear explanations, visual reasoning and interactive subject tools. The platform foundation is being connected to its subject engines.</p>
<div class="grid" id="subjects"><article class="card"><h2>Mathematics</h2><p>Equations, graphs and symbolic reasoning</p></article><article class="card"><h2>Physics</h2><p>Concepts, units and simulations</p></article><article class="card"><h2>Chemistry</h2><p>Reactions, molecules and calculations</p></article><article class="card"><h2>Biology</h2><p>Living systems and visual learning</p></article></div>
<footer>MindLoom · Preview foundation · API health: <span id="health">checking…</span></footer>
</main><script>fetch('/api/health').then(r=>r.json()).then(d=>document.getElementById('health').textContent=d.ok?'online':'unavailable').catch(()=>document.getElementById('health').textContent='unavailable');fetch('/api/subjects').then(r=>r.json()).then(d=>{const root=document.getElementById('subjects');root.innerHTML=d.subjects.map(s=>'<article class="card"><h2>'+s.name+'</h2><p>'+s.status.replaceAll('_',' ')+'</p></article>').join('')}).catch(()=>{});</script>
</body></html>""")
