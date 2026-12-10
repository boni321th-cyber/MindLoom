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

from src.engines.registry import SUBJECTS as SUBJECT_REGISTRY

# Diagrams are a shared rendering capability, not a standalone subject.
SUBJECTS = [
    {"id": key, "name": value["label"], "engine": value["engine"], "status": "engine_present"}
    for key, value in SUBJECT_REGISTRY.items()
]
DIAGRAM_CAPABILITIES = ["photosynthesis", "watercycle"]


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
    from fastapi import HTTPException
    from src.engines import biology, statistics, geography, economics, ict, language, astronomy, music, history
    from src.engines.physics_lesson import physics_lesson
    from src.engines.chem_lesson import chem_lesson
    from src.engines.concepts import concept_lesson
    from src.engines.equation_lesson import equation_lesson
    from src.engines.graph_topic import graph_topic_lesson
    from src.engines.graph_lesson import graph_lesson_steps

    subject = payload.subject.strip().lower()
    topic = payload.topic.strip()
    if subject not in SUBJECT_REGISTRY:
        raise HTTPException(status_code=404, detail="Unknown subject")
    level = "beginner"
    lesson = None
    if subject == "math":
        lesson = graph_topic_lesson(topic) or equation_lesson(topic, level)
        if lesson is None:
            steps = graph_lesson_steps(topic)
            lesson = {"title": topic, "steps": steps, "_model": "GraphLesson"} if steps else None
    elif subject == "physics":
        lesson = physics_lesson(topic, level)
    elif subject == "chemistry":
        lesson = chem_lesson(topic, level)
    elif subject == "biology":
        lesson = biology.biology_lesson(topic, level)
    elif subject == "statistics":
        lesson = statistics.statistics_lesson(topic, level)
    elif subject == "geography":
        lesson = geography.geography_lesson(topic, level)
    elif subject == "economics":
        lesson = economics.economics_lesson(topic, level)
    elif subject == "computer":
        lesson = ict.ict_lesson(topic, level)
    elif subject in {"english", "bangla"}:
        lesson = language.language_lesson(subject, topic, level)
    elif subject == "science":
        lesson = concept_lesson(topic, level)
    elif subject == "history":
        lesson = history.history_lesson(topic, level)
    elif subject == "astronomy":
        lesson = astronomy.astronomy_lesson(topic, level)
    elif subject == "music":
        lesson = music.music_lesson(topic, level)
    if not lesson:
        return {
            "accepted": False,
            "subject": subject,
            "topic": topic,
            "message": "এই বিষয়ের জন্য নির্দিষ্ট topic এখনো engine-এ সমর্থিত নয়। অন্যভাবে topic লিখুন।",
            "diagrams_available": DIAGRAM_CAPABILITIES,
        }
    return {
        "accepted": True,
        "subject": subject,
        "topic": topic,
        "language": payload.language,
        "lesson": lesson,
        "diagrams_available": DIAGRAM_CAPABILITIES,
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
.panel{background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:24px;margin-top:28px}
label{display:block;font-size:13px;font-weight:650;margin:14px 0 7px}
input,select,button{font:inherit;width:100%;padding:12px;border:1px solid #d1d5db;border-radius:10px;background:white;color:#17191c}
button{margin-top:16px;background:#17191c;color:#fff;cursor:pointer;font-weight:650}
#lesson-result{white-space:pre-wrap;line-height:1.65;margin-top:18px;color:#303640}
.step{border-top:1px solid #e5e7eb;padding:14px 0}
@media(max-width:600px){.wrap{padding:28px 16px}nav{margin-bottom:48px}}
footer{margin-top:52px;color:#777;font-size:13px}
</style></head><body><main class="wrap">
<nav><div class="brand">◉ MindLoom</div><span class="pill">Interactive learning platform</span></nav>
<h1>Understand more.<br>Learn by exploring.</h1>
<p class="lead">A learning workspace for clear explanations, visual reasoning and interactive subject tools. The platform foundation is being connected to its subject engines.</p>
<div class="grid" id="subjects"><article class="card"><h2>Mathematics</h2><p>Equations, graphs and symbolic reasoning</p></article><article class="card"><h2>Physics</h2><p>Concepts, units and simulations</p></article><article class="card"><h2>Chemistry</h2><p>Reactions, molecules and calculations</p></article><article class="card"><h2>Biology</h2><p>Living systems and visual learning</p></article></div>
<section class="panel"><h2>Start a lesson</h2><form id="lesson-form"><label for="subject">Subject</label><select id="subject" required></select><label for="topic">Topic</label><input id="topic" maxlength="240" placeholder="e.g. কোষের গঠন অথবা y = x² - 3x + 2" required><button type="submit">Generate lesson</button></form><div id="lesson-result" aria-live="polite"></div></section>
<footer>MindLoom · Preview foundation · API health: <span id="health">checking…</span></footer>
</main><script>fetch('/api/health').then(r=>r.json()).then(d=>document.getElementById('health').textContent=d.ok?'online':'unavailable').catch(()=>document.getElementById('health').textContent='unavailable');
fetch('/api/subjects').then(r=>r.json()).then(d=>{
 const root=document.getElementById('subjects'),sel=document.getElementById('subject');
 root.innerHTML=d.subjects.map(s=>'<article class="card"><h2>'+s.name+'</h2><p>Subject engine available</p></article>').join('');
 sel.innerHTML=d.subjects.map(s=>'<option value="'+s.id+'">'+s.name+'</option>').join('');
}).catch(()=>{});
document.getElementById('lesson-form').addEventListener('submit',async e=>{
 e.preventDefault();const out=document.getElementById('lesson-result');out.textContent='Generating lesson…';
 try{const r=await fetch('/api/lesson/preview',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject:document.getElementById('subject').value,topic:document.getElementById('topic').value,language:'Bengali'})});const d=await r.json();
 if(!r.ok)throw new Error(d.detail||'Request failed');
 if(!d.accepted){out.textContent=d.message;return}
 out.innerHTML='<h3>'+d.lesson.title+'</h3>'+d.lesson.steps.map((s,i)=>'<div class="step"><strong>Step '+(i+1)+': '+(s.say||'')+'</strong><div>'+String(s.text||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\\n/g,'<br>')+'</div></div>').join('');
 }catch(err){out.textContent='Lesson error: '+err.message}
});</script>
</body></html>""")
