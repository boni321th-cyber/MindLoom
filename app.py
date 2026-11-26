"""
MindLoom - Live Teaching Platform (Text + Voice Sync)
Strict Rules Compliance:
1. audio.currentTime is the sole clock (zero setTimeout / setInterval).
2. Exactly one 'say' and one 'draw' per step.
3. Draw type: 'text' (focused on text + voice sync first).
4. No unrequested libraries, extra colors, or decorative effects.
5. Max 1-2 sentences spoken slowly like a teacher.
6. Pure text + voice lockstep synchronization.
"""

import sys
import base64
from pathlib import Path
import streamlit as st

# Setup Root Workspace Import Path
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.ai_engine import AIEngine
from src.cache_manager import CacheManager
from src.rate_limiter import RateLimiter
from src.engines.handwriting_engine import HandwritingEngine
from src.engines.voice_engine import VoiceEngine
from src.engines.lesson_player import LessonPlayer
from src.engines.equation_lesson import equation_lesson
from src.engines.quadratic_lesson import quadratic_lesson
from src.engines.graph_topic import graph_topic_lesson
from src.engines.physics_lesson import physics_lesson
from src.engines.chem_lesson import chem_lesson
from src.engines.concepts import concept_lesson
from src.engines.diagram_lesson import diagram_lesson
from src.engines.diagrams import DIAGRAMS
from src.engines.graph_spec import build_graph

# Page Config
st.set_page_config(
    page_title="MindLoom - Live Teaching",
    page_icon="🧠",
    layout="wide"
)

# Minimal, clean CSS
st.markdown("""
<style>
    .stApp {
        background-color: #0f111a;
        color: #ffffff;
    }
    .header-box {
        text-align: center;
        padding: 12px;
        margin-bottom: 16px;
        border-bottom: 2px solid #00d4aa;
    }
    .say-box {
        background: rgba(255, 255, 255, 0.05);
        border-left: 4px solid #00d4aa;
        padding: 14px 18px;
        border-radius: 6px;
        font-size: 1.15rem;
        line-height: 1.6;
        margin-top: 14px;
        margin-bottom: 14px;
        color: #f1f5f9;
    }
</style>
""", unsafe_allow_html=True)

# Initialize Core Services (Cached)
@st.cache_resource
def init_managers():
    return {
        'ai': AIEngine(),
        'cache': CacheManager(),
        'rate_limiter': RateLimiter(max_requests=15, time_window=60),
        'voice': VoiceEngine()
    }

managers = init_managers()

# Session State
if 'lesson' not in st.session_state:
    st.session_state.lesson = (graph_topic_lesson("y = x² - 3x + 2") or managers['ai'].generate_lesson("math", "y = x² - 3x + 2", "Bengali"))

if 'step_idx' not in st.session_state:
    st.session_state.step_idx = 0

# (হেডার বাদ) পুরো পর্দার উচ্চতা, স্ক্রল ছাড়া
st.markdown("""<style>
[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer {display:none !important;}
.block-container, [data-testid="stMainBlockContainer"] {padding-top:.4rem !important; padding-bottom:0 !important; max-width:100% !important;}
[data-testid="stVerticalBlock"] {gap:0 !important;}
iframe {height: calc(100vh - 20px) !important;}
</style>""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.subheader("পাঠ প্রস্তুতকারক")
    subject = st.selectbox(
        "বিষয়",
        ["math", "physics", "chemistry", "science", "history", "bangla", "english"],
        format_func=lambda s: {
            "math": "গণিত (Math)",
            "physics": "পদার্থবিজ্ঞান (Physics)",
            "chemistry": "রসায়ন (Chemistry)",
            "science": "বিজ্ঞান (Science)",
            "history": "ইতিহাস (History)",
            "bangla": "বাংলা (Bengali)",
            "english": "ইংরেজি (English)"
        }.get(s, s)
    )
    
    preset_topics = {
        "math": "y = x² - 3x + 2",
        "physics": "20 m/s বেগে 30° কোণে ছোড়া বল",
        "chemistry": "H2 + O2 -> H2O",
        "science": "সালোকসংশ্লেষণ",
        "history": "১৯৭১ সালের মুক্তিযুদ্ধ",
        "bangla": "আমার সোনার বাংলা",
        "english": "Action and Reaction"
    }
    
    topic = st.text_input("বিষয়বস্তু লিখুন", value=preset_topics.get(subject, "y = x² - 3x + 2"))
    
    level = st.selectbox("শিক্ষার্থীর স্তর", ["beginner", "intermediate", "advanced"], format_func=lambda k: {"beginner": "একেবারে নতুন", "intermediate": "মাঝারি", "advanced": "উন্নত"}[k])

    if st.button("✨ নতুন পাঠ তৈরি করুন", type="primary", use_container_width=True):
        if not managers['rate_limiter'].can_request("user"):
            st.warning("অপেক্ষা করুন, অনেক রিকোয়েস্ট করা হয়েছে।")
        else:
            with st.spinner("পাঠ প্রস্তুত হচ্ছে..."):
                new_lesson = ((equation_lesson(topic, level) or quadratic_lesson(topic, level) or graph_topic_lesson(topic, level)) if subject == "math" else (physics_lesson(topic, level) if subject == "physics" else (chem_lesson(topic, level) if subject == "chemistry" else ((concept_lesson(topic, level) or diagram_lesson(topic, level, managers['ai'])) if subject == "science" else None)))) or managers['ai'].generate_lesson(subject, topic, "Bengali", level)
                st.session_state.lesson = new_lesson
                st.session_state.step_idx = 0
                st.rerun()

# Main Teaching Stage (auto-playing lesson player)
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from src.engines.graph_lesson import graph_lesson_steps

def _expand(step):
    if isinstance(step, dict) and "draw" not in step and "text" in step:
        return [step]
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
    more = item.get("more")
    if more:
        mp = managers["voice"].generate_voice(more["say"], lang="bengali")
        mb = ""
        if mp and Path(mp).name != "test_output.mp3" and Path(mp).exists():
            mb = base64.b64encode(Path(mp).read_bytes()).decode("utf-8")
        more = {**more, "audio": mb}
    return {**item, "audio": audio_b64, "more": more}

lesson = st.session_state.get("lesson")
if lesson and lesson.get("steps"):
    raw = []
    for step_ in lesson["steps"]:
        raw.extend(_expand(step_))
    meta = f"{lesson.get('title', '')} • {lesson.get('_model', '?')}"
    key = hashlib.md5(json.dumps(raw, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    if st.session_state.get("player_key") != key:
        with st.spinner("কণ্ঠ প্রস্তুত হচ্ছে..."):
            with ThreadPoolExecutor(max_workers=4) as pool:
                items = list(pool.map(_add_audio, raw))
        st.session_state.player_html = LessonPlayer.generate_html(items, meta, {**DIAGRAMS, **lesson.get("_diagrams", {})})
        st.session_state.player_key = key
    st.components.v1.html(st.session_state.player_html, height=820)
else:
    st.info("পাঠ তৈরি হয়নি। বাঁ পাশ থেকে নতুন পাঠ তৈরি করুন।")
