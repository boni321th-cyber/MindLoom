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

# Page Config
st.set_page_config(
    page_title="MindLoom - Live Teaching",
    page_icon="🧠",
    layout="centered"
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
    st.session_state.lesson = managers['ai'].generate_lesson("math", "y = x² - 3x + 2", "Bengali")

if 'step_idx' not in st.session_state:
    st.session_state.step_idx = 0

# Header
st.markdown("""
<div class="header-box">
    <h2 style="margin:0; color:#ffffff;">🧠 MindLoom</h2>
    <div style="color:#00d4aa; font-size:0.9rem; margin-top:4px;">Text &amp; Voice Synchronization</div>
</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.subheader("পাঠ প্রস্তুতকারক")
    subject = st.selectbox(
        "বিষয়",
        ["math", "science", "history", "bangla", "english"],
        format_func=lambda s: {
            "math": "গণিত (Math)",
            "science": "বিজ্ঞান (Science)",
            "history": "ইতিহাস (History)",
            "bangla": "বাংলা (Bengali)",
            "english": "ইংরেজি (English)"
        }.get(s, s)
    )
    
    preset_topics = {
        "math": "y = x² - 3x + 2",
        "science": "পানির সংকেত: H₂O",
        "history": "১৯৭১ সালের মুক্তিযুদ্ধ",
        "bangla": "আমার সোনার বাংলা",
        "english": "Action and Reaction"
    }
    
    topic = st.text_input("বিষয়বস্তু লিখুন", value=preset_topics.get(subject, "y = x² - 3x + 2"))
    
    if st.button("✨ নতুন পাঠ তৈরি করুন", type="primary", use_container_width=True):
        if not managers['rate_limiter'].can_request("user"):
            st.warning("অপেক্ষা করুন, অনেক রিকোয়েস্ট করা হয়েছে।")
        else:
            with st.spinner("পাঠ প্রস্তুত হচ্ছে..."):
                new_lesson = managers['ai'].generate_lesson(subject, topic, "Bengali")
                st.session_state.lesson = new_lesson
                st.session_state.step_idx = 0
                st.rerun()

# Main Teaching Stage
if 'lesson' in st.session_state and st.session_state.lesson:
    lesson = st.session_state.lesson
    steps = lesson.get('steps', [])
    total_steps = len(steps)
    
    if total_steps > 0:
        step_idx = min(st.session_state.step_idx, total_steps - 1)
        step = steps[step_idx]
        
        # Title & Progress
        st.caption(f"পাঠ: {lesson.get('title', '')} &bull; ধাপ {step_idx + 1} / {total_steps} &bull; {lesson.get('_model', '?')}")
        st.progress((step_idx + 1) / total_steps)
        
        # Rule 2: Exactly one 'say' and one 'draw'
        say_text = step.get('say', '')
        draw_content = step.get('draw', {}).get('content', '')
        
        # Generate audio for the 'say' text
        audio_path = managers['voice'].generate_voice(say_text, lang='bengali')
        audio_b64 = ""
        if audio_path and Path(audio_path).exists():
            with open(audio_path, "rb") as f:
                audio_b64 = base64.b64encode(f.read()).decode("utf-8")
        
        # Rule 1 & 6: Blackboard Canvas animation driven SOLELY by audio.currentTime
        html_code = HandwritingEngine.generate_html(
            text=draw_content,
            audio_b64=audio_b64
        )
        st.components.v1.html(html_code, height=430)
        
        # Rule 5: Exactly 1-2 sentences displayed
        st.markdown(f'<div class="say-box">🎙 <strong>শিক্ষক:</strong> {say_text}</div>', unsafe_allow_html=True)
        
        # Navigation
        c1, c2, c3 = st.columns([1, 1, 1])
        with c1:
            if st.button("⏮️ আগের ধাপ", disabled=(step_idx == 0), use_container_width=True):
                st.session_state.step_idx -= 1
                st.rerun()
        with c2:
            if st.button("🔄 পুনরায় শুনুন", use_container_width=True):
                st.rerun()
        with c3:
            if st.button("পরের ধাপ ⏭️", disabled=(step_idx == total_steps - 1), use_container_width=True):
                st.session_state.step_idx += 1
                st.rerun()
