import pathlib
p = pathlib.Path("app.py")
s = p.read_text(encoding="utf-8")
marker = "# Main Teaching Stage"
print("marker matches:", s.count(marker))

NEW_STAGE = r"""# Main Teaching Stage (auto-playing lesson player)
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from src.engines.graph_lesson import graph_lesson_steps

def _expand(step):
    if not isinstance(step, dict):
        return []
    say = step.get("say", "")
    draw = step.get("draw", "")
    if isinstance(draw, dict) and draw.get("type") == "graph":
        staged = graph_lesson_steps(draw.get("expression", ""), draw.get("xmin", -5), draw.get("xmax", 5))
        if staged:
            return staged
    text = draw.get("content", "") if isinstance(draw, dict) else str(draw or "")
    if not text and isinstance(draw, dict):
        text = str(draw.get("expression", ""))
    return [{"say": say, "text": text, "graph": None, "hold": False}]

def _add_audio(item):
    audio_b64 = ""
    path = managers["voice"].generate_voice(item["say"], lang="bengali")
    if path and Path(path).name != "test_output.mp3" and Path(path).exists():
        audio_b64 = base64.b64encode(Path(path).read_bytes()).decode("utf-8")
    return {**item, "audio": audio_b64}

lesson = st.session_state.get("lesson")
if lesson and lesson.get("steps"):
    raw = []
    for step_ in lesson["steps"]:
        raw.extend(_expand(step_))
    st.caption(f"পাঠ: {lesson.get('title', '')} • মোট {len(raw)} ধাপ • {lesson.get('_model', '?')}")
    key = hashlib.md5(json.dumps(raw, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    if st.session_state.get("player_key") != key:
        with st.spinner("কণ্ঠ প্রস্তুত হচ্ছে..."):
            with ThreadPoolExecutor(max_workers=4) as pool:
                items = list(pool.map(_add_audio, raw))
        st.session_state.player_html = LessonPlayer.generate_html(items)
        st.session_state.player_key = key
    st.components.v1.html(st.session_state.player_html, height=640)
else:
    st.info("পাঠ তৈরি হয়নি। বাঁ পাশ থেকে নতুন পাঠ তৈরি করুন।")
"""

if s.count(marker) == 1:
    import shutil
    shutil.copy("app.py", "app_backup2.py")
    p.write_text(s[:s.index(marker)] + NEW_STAGE, encoding="utf-8")
    print("app.py updated")
