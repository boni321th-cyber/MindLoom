import pathlib, shutil
shutil.copy("app.py", "app_backup.py")
p = pathlib.Path("app.py")
s = p.read_text(encoding="utf-8")
imp_old = "from src.engines.voice_engine import VoiceEngine"
marker = "# Main Teaching Stage"
print("import matches:", s.count(imp_old), "| marker matches:", s.count(marker))

NEW_STAGE = r"""# Main Teaching Stage (auto-playing lesson player)
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor

def _build_item(step):
    say = step.get("say", "") if isinstance(step, dict) else ""
    draw = step.get("draw", "") if isinstance(step, dict) else ""
    text = draw.get("content", "") if isinstance(draw, dict) else str(draw or "")
    audio_b64 = ""
    path = managers["voice"].generate_voice(say, lang="bengali")
    if path and Path(path).name != "test_output.mp3" and Path(path).exists():
        audio_b64 = base64.b64encode(Path(path).read_bytes()).decode("utf-8")
    return {"say": say, "text": text, "audio": audio_b64}

lesson = st.session_state.get("lesson")
if lesson and lesson.get("steps"):
    steps = lesson["steps"]
    st.caption(f"পাঠ: {lesson.get('title', '')} • মোট {len(steps)} ধাপ • {lesson.get('_model', '?')}")
    key = hashlib.md5(json.dumps(steps, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    if st.session_state.get("player_key") != key:
        with st.spinner("কণ্ঠ প্রস্তুত হচ্ছে..."):
            with ThreadPoolExecutor(max_workers=4) as pool:
                items = list(pool.map(_build_item, steps))
        st.session_state.player_html = LessonPlayer.generate_html(items)
        st.session_state.player_key = key
    st.components.v1.html(st.session_state.player_html, height=640)
else:
    st.info("পাঠ তৈরি হয়নি। বাঁ পাশ থেকে নতুন পাঠ তৈরি করুন।")
"""

if s.count(imp_old) == 1 and s.count(marker) == 1:
    s = s.replace(imp_old, imp_old + "\nfrom src.engines.lesson_player import LessonPlayer")
    head = s[:s.index(marker)]
    p.write_text(head + NEW_STAGE, encoding="utf-8")
    print("app.py updated")
