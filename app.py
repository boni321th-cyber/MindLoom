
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
import hashlib
import json
import logging
from pathlib import Path

import streamlit as st

# Setup Root Workspace Import Path before importing project modules.
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.frontend.theme import apply_theme
from src.frontend.builder_panel import render_builder_panel

from src.backend.services.ai_service import AIEngine
from src.backend.services.cache_service import CacheManager
from src.backend.services.rate_limit_service import RateLimiter
from src.backend.services.task_queue_service import QueueManager
from src.config.settings import settings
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
from src.engines.graph_lesson import graph_lesson_steps
from src.engines.graph_spec import build_graph


# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------

st.set_page_config(
    page_title="MindLoom - Live Teaching",
    page_icon="🧠",
    layout="wide"
)


# --------------------------------------------------
# CSS
# --------------------------------------------------

apply_theme()


# --------------------------------------------------
# CORE SERVICES
# --------------------------------------------------

@st.cache_resource
def init_managers():
    return {
        "ai": AIEngine(),
        "cache": CacheManager(disk_cache_dir=settings.cache_dir),
        "rate_limiter": RateLimiter(
            max_requests=settings.rate_limit_requests,
            time_window=settings.rate_limit_window
        ),
        "voice": VoiceEngine(),
        "queue": QueueManager(max_workers=4)
    }


managers = init_managers()


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "lesson" not in st.session_state:
    st.session_state.lesson = (
        graph_topic_lesson("y = x² - 3x + 2")
        or managers["ai"].generate_lesson(
            "math",
            "y = x² - 3x + 2",
            "Bengali"
        )
    )

if "step_idx" not in st.session_state:
    st.session_state.step_idx = 0

if "builder_open" not in st.session_state:
    st.session_state.builder_open = True


# --------------------------------------------------
# CUSTOM PANEL TOGGLE
# --------------------------------------------------

toggle_icon = (
    ":material/left_panel_close:"
    if st.session_state.builder_open
    else ":material/left_panel_open:"
)

if st.button(
    " ",
    key="builder_toggle",
    icon=toggle_icon,
    width=44
):
    st.session_state.builder_open = (
        not st.session_state.builder_open
    )

# LESSON BUILDER PANEL
# Rendered by src.ui.builder_panel


# LESSON STEP EXPANSION
# --------------------------------------------------

def _expand(step):

    if (
        isinstance(step, dict)
        and "draw" not in step
        and "text" in step
    ):
        return [step]

    if not isinstance(step, dict):
        return []

    say = step.get("say", "")
    draw = step.get("draw", "")

    if (
        isinstance(draw, dict)
        and draw.get("type") == "graph"
    ):
        staged = graph_lesson_steps(
            draw.get("expression", ""),
            draw.get("xmin", -5),
            draw.get("xmax", 5)
        )

        if staged:
            return staged

    text = (
        draw.get("content", "")
        if isinstance(draw, dict)
        else str(draw or "")
    )

    if not text and isinstance(draw, dict):
        text = str(draw.get("expression", ""))

    return [{
        "say": say,
        "text": text,
        "graph": None,
        "hold": False
    }]


# --------------------------------------------------
# AUDIO GENERATION
# --------------------------------------------------

def _add_audio(item):

    audio_b64 = ""

    try:
        path = managers["voice"].generate_voice(
            item["say"],
            lang="auto"
        )
    except Exception:
        logging.getLogger(__name__).exception("Voice generation failed")
        path = None

    if (
        path
        and Path(path).name != "test_output.mp3"
        and Path(path).exists()
    ):
        audio_b64 = base64.b64encode(
            Path(path).read_bytes()
        ).decode("utf-8")

    more = item.get("more")

    if more:

        try:
            mp = managers["voice"].generate_voice(
                more["say"],
                lang="auto"
            )
        except Exception:
            logging.getLogger(__name__).exception("Supplementary voice generation failed")
            mp = None

        mb = ""

        if (
            mp
            and Path(mp).name != "test_output.mp3"
            and Path(mp).exists()
        ):
            mb = base64.b64encode(
                Path(mp).read_bytes()
            ).decode("utf-8")

        more = {
            **more,
            "audio": mb
        }

    return {
        **item,
        "audio": audio_b64,
        "more": more
    }


# --------------------------------------------------
# MAIN TEACHING STAGE
# --------------------------------------------------

def render_teaching_stage():

    lesson = st.session_state.get("lesson")

    if lesson and lesson.get("steps"):

        raw = []

        for step_ in lesson["steps"]:
            raw.extend(_expand(step_))

        meta = (
            f"{lesson.get('title', '')} "
            f"• {lesson.get('_model', '?')}"
        )

        key = hashlib.md5(
            json.dumps(
                raw,
                ensure_ascii=False,
                sort_keys=True
            ).encode("utf-8")
        ).hexdigest()

        if st.session_state.get("player_key") != key:

            with st.spinner("কণ্ঠ প্রস্তুত হচ্ছে..."):

                queue = managers["queue"]
                task_ids = [f"audio:{key}:{index}" for index in range(len(raw))]
                futures = [
                    queue.submit_task(task_id, _add_audio, item)
                    for task_id, item in zip(task_ids, raw)
                ]
                try:
                    items = [future.result(timeout=60) for future in futures]
                finally:
                    for task_id in task_ids:
                        queue.forget_task(task_id)

            st.session_state.player_html = (
                LessonPlayer.generate_html(
                    items,
                    meta,
                    {
                        **DIAGRAMS,
                        **lesson.get("_diagrams", {})
                    }
                )
            )

            st.session_state.player_key = key

        st.components.v1.html(
            st.session_state.player_html,
            height=860
        )

    else:
        st.info(
            "পাঠ তৈরি হয়নি। বাম পাশ থেকে নতুন পাঠ তৈরি করুন।"
        )


# --------------------------------------------------
# RESPONSIVE WORKSPACE LAYOUT
# --------------------------------------------------

if st.session_state.builder_open:

    builder_col, teaching_col = st.columns(
        [1, 5],
        gap="small"
    )

    with builder_col:
        render_builder_panel(managers)

    with teaching_col:
        render_teaching_stage()

else:

    render_teaching_stage()











