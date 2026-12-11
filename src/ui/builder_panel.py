import streamlit as st

from src.engines.question_router import QuestionRouter
from src.engines.task_planner import TaskPlanner


def render_builder_panel(managers):
    st.subheader("MindLoom-কে যেকোনো প্রশ্ন করো")
    st.caption(
        "কোনো আগে থেকে বাছাই করা subject বা topic নেই। তোমার প্রশ্ন বুঝে MindLoom নিজেই বিষয়, "
        "কাজের ধরন ও শেখানোর স্তর নির্ধারণ করবে।"
    )

    question = st.text_area(
        "তোমার প্রশ্ন",
        key="mindloom_student_question",
        placeholder="যেমন: বৃষ্টির পানি কীভাবে মেঘে ফিরে যায়? অথবা 2x² - 5x + 2 = 0 সমাধান করো।",
        height=130,
        max_chars=6000,
    )

    if st.button("প্রশ্ন বুঝে কাজ শুরু করো", type="primary", use_container_width=True):
        if not question.strip():
            st.warning("আগে তোমার প্রশ্নটি লিখো।")
            return

        if not managers["rate_limiter"].can_request("user"):
            st.warning("একটু অপেক্ষা করে আবার চেষ্টা করো।")
            return

        with st.spinner("প্রশ্নের উদ্দেশ্য ও বিষয় বুঝছি..."):
            route = QuestionRouter(managers["ai"]).understand(question)

        if not route.get("ok"):
            if route.get("needs_clarification"):
                st.info(route["error"])
            else:
                st.error(route.get("error", "প্রশ্নটি বোঝা যায়নি।"))
            return

        plan = TaskPlanner().plan(route)
        if not plan.get("ok"):
            st.error(plan.get("error", "কাজের পরিকল্পনা তৈরি করা যায়নি।"))
            return

        st.session_state.question_route = route
        st.session_state.task_plan = plan
        with st.expander("MindLoom-এর কাজের পরিকল্পনা", expanded=False):
            st.write(f"বিষয়: {plan['subject']} · কাজ: {plan['intent']}")
            for action in plan["actions"]:
                st.write(f"• {action['capability']}: {action['purpose']}")
            st.caption("এটি পরিকল্পনা; candidate capability-গুলো এখনো স্বয়ংক্রিয়ভাবে execute হয় না।")

        with st.spinner("তোমার প্রশ্ন অনুযায়ী উত্তর ও পাঠ তৈরি হচ্ছে..."):
            lesson = managers["ai"].generate_lesson(
                route["subject"],
                route["topic"],
                route["language"],
                route["level"],
            )

        st.session_state.lesson = lesson
        st.session_state.step_idx = 0
        st.session_state.player_key = None
        st.rerun()
