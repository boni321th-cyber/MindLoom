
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
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import streamlit as st

from src.ui.theme import apply_theme
from src.ui.builder_panel import render_builder_panel
from src.ui.response_renderer import render_response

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
from src.engines.graph_topic import graph_topic_lesson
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
        "cache": CacheManager(),
        "rate_limiter": RateLimiter(
            max_requests=15,
            time_window=60
        ),
        "voice": VoiceEngine()
    }


managers = init_managers()


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

# Start with an empty workspace. A lesson is created only after a student submits a question.
if "lesson" not in st.session_state:
    st.session_state.lesson = None

if "response" not in st.session_state:
    st.session_state.response = None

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

    path = managers["voice"].generate_voice(
        item["say"],
        lang="bengali"
    )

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

        mp = managers["voice"].generate_voice(
            more["say"],
            lang="bengali"
        )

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

def _render_trusted_sources():
    sources = st.session_state.get("trusted_sources") or []
    verification = st.session_state.get("evidence_verification") or {}
    if not sources:
        st.warning("বিশ্বস্ত live source পাওয়া যায়নি। কোনো citation তৈরি করা হয়নি।")
        return
    with st.expander("উৎস ও যাচাইয়ের তথ্য", expanded=True):
        for index, source in enumerate(sources, 1):
            st.write(f"{index}. {source['title']}")
            st.link_button("উৎসটি খুলুন", source["url"])
            st.caption(
                f"{source['domain']} · Retrieved: {source['retrieved_at']} · "
                f"Revision: {source.get('revision_timestamp') or 'unknown'} · "
                f"Age: {source.get('age_days') if source.get('age_days') is not None else 'unknown'} days"
            )
            st.caption(f"License: {source['license']} · SHA-256: {source['sha256'][:16]}…")
        for result in verification.get("results", []):
            st.write(
                f"Source integrity: {'passed' if result['integrity_passed'] else 'failed'} · "
                f"Freshness: {result['freshness']}"
            )
        st.warning(verification.get(
            "warning",
            "Source metadata and lexical overlap are not independent proof that every claim is true."
        ))


def _render_rag_citations(result):
    if not isinstance(result, dict):
        return
    citations = result.get("citations") or []
    comparison = result.get("comparison") or {}
    with st.expander("আপলোড করা Knowledge থেকে Citation", expanded=bool(citations)):
        if not citations:
            st.info("এই উত্তরের জন্য uploaded knowledge base-এ approved evidence পাওয়া যায়নি।")
        for index, source in enumerate(citations, 1):
            st.write(f"{index}. {source.get('title', 'Source')} — {source.get('filename', '')}")
            st.caption(
                f"{source.get('locator', '')} · Reviewer: {source.get('reviewer', '')} · "
                f"Document SHA-256: {str(source.get('document_sha256', ''))[:16]}…"
            )
        if comparison.get("has_potential_conflicts"):
            st.warning(
                "একাধিক approved source-এ সম্ভাব্য সংখ্যাগত বিরোধ শনাক্ত হয়েছে। "
                "এটি স্বয়ংক্রিয় সিদ্ধান্ত নয়; মূল প্রেক্ষাপট মিলিয়ে দেখা প্রয়োজন।"
            )


def _render_claim_audit(audit):
    if not isinstance(audit, dict):
        return
    claims = audit.get("claims") or []
    counts = audit.get("counts") or {}
    with st.expander("দাবিভিত্তিক Evidence Audit", expanded=False):
        st.write(f"পরীক্ষিত দাবি: {len(claims)} · Integrity-checked source: {audit.get('integrity_checked_sources', 0)}")
        if not claims:
            st.info("এই উত্তরে আলাদা করে audit করার মতো তথ্যভিত্তিক বাক্য পাওয়া যায়নি।")
        for index, item in enumerate(claims, 1):
            status = item.get("status")
            label = {
                "text_overlap_candidate": "উৎসের লেখার সঙ্গে মিল পাওয়া গেছে; সত্যতা প্রমাণিত নয়",
                "not_sufficiently_supported_by_retrieved_text": "উপলব্ধ উৎসে যথেষ্ট সমর্থন পাওয়া যায়নি",
                "no_integrity_checked_source": "যাচাইকৃত উৎস পাওয়া যায়নি",
            }.get(status, status or "unknown")
            st.write(f"{index}. {item.get('claim', '')}")
            st.caption(label)
            source = item.get("best_source")
            if source and source.get("url"):
                st.caption(f"সম্ভাব্য উৎস: {source.get('title', 'Source')} · Text overlap: {source.get('term_overlap', 0):.0%}")
                st.link_button("উৎস খুলুন", source["url"], key=f"claim_source_{index}_{hash(source['url'])}")
        st.warning(audit.get("warning", "Text overlap সত্যতা প্রমাণ করে না।"))

def render_teaching_stage():

    plan = st.session_state.get("task_plan")
    if plan and plan.get("actions"):
        with st.expander("MindLoom execution trace", expanded=False):
            st.write(f"Subject: {plan.get('subject')} · Intent: {plan.get('intent')}")
            for action in plan["actions"]:
                st.write(f"• {action['capability']} — {action.get('status', 'planned')}")
            st.caption("Candidate or not_executed status means the corresponding tool was not run.")

    response = st.session_state.get("response")
    if response is not None:
        evidence_result = st.session_state.get("knowledge_evidence") or {}
        evidence = evidence_result.get("evidence")
        if evidence:
            st.caption(f"স্থানীয় নোট: {evidence['source_path']} · SHA-256: {evidence['sha256'][:12]}…")
            st.warning("স্থানীয় নোট ব্যবহৃত হয়েছে; এটি শিক্ষক-পর্যালোচিত বা স্বাধীনভাবে যাচাইকৃত বলে প্রমাণিত নয়।")
        else:
            st.warning("এই উত্তরের সঙ্গে মিল থাকা স্থানীয় উৎস পাওয়া যায়নি; AI উত্তরটি স্বাধীনভাবে যাচাই করা হয়নি।")
        _render_trusted_sources()
        _render_rag_citations(st.session_state.get("rag_evidence"))
        _render_claim_audit(response.get("claim_audit"))
        render_response(st, response)
        return

    lesson = st.session_state.get("lesson")

    if lesson and lesson.get("steps"):

        tool_results = lesson.get("_tool_results") or {}
        arithmetic = tool_results.get("safe_arithmetic")
        if arithmetic:
            st.success(f"গণিত যাচাই: {arithmetic['expression']} = {arithmetic['value']}")
        symbolic = tool_results.get("symbolic_math")
        if symbolic:
            roots = ", ".join(item["exact"] for item in symbolic.get("solutions", [])) or "কোনো বাস্তব সমাধান নেই"
            st.success(f"সমীকরণের সমাধান: {symbolic['equation']} → x = {roots}")
            st.caption(symbolic.get("verification", ""))

        evidence_meta = lesson.get("_evidence") or {}
        if evidence_meta.get("source_path"):
            st.caption(f"তথ্যসূত্র: {evidence_meta['source_path']} · SHA-256: {evidence_meta.get('sha256', '')[:12]}…")
        elif lesson.get("_source_supported"):
            st.warning("স্থানীয় নোটের সঙ্গে বক্তব্য মিলিয়ে দেখা হয়েছে, কিন্তু নোটটি শিক্ষক-পর্যালোচিত বলে স্বাধীন প্রমাণ নেই।")
        elif lesson.get("_grounded"):
            st.caption("এই পাঠটি সংযুক্ত reference material-এর সঙ্গে যাচাই করা হয়েছে।")
        else:
            st.warning("এই পাঠের জন্য স্থানীয় যাচাইকৃত উৎস সংযুক্ত নেই; তথ্য স্বাধীনভাবে যাচাই করে নাও।")

        _render_trusted_sources()
        _render_claim_audit(lesson.get("_claim_audit"))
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

                with ThreadPoolExecutor(max_workers=4) as pool:
                    items = list(
                        pool.map(_add_audio, raw)
                    )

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
            height=1000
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











