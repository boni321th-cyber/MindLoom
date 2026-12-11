import streamlit as st

from src.engines.question_router import QuestionRouter
from src.engines.task_planner import TaskPlanner
from src.engines.knowledge_retriever import KnowledgeRetriever
from src.engines.safe_math_executor import SafeMathExecutor
from src.engines.symbolic_math_executor import SymbolicMathExecutor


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

        math_result = None
        symbolic_result = None
        if plan.get("subject") == "math" and route.get("equation"):
            symbolic_result = SymbolicMathExecutor().solve(route["equation"])
            if symbolic_result.get("ok"):
                roots = ", ".join(item["exact"] for item in symbolic_result["solutions"]) or "কোনো বাস্তব root নেই"
                st.success(f"প্রতীকী সমাধান: {symbolic_result['equation']} → x = {roots}")
                st.caption(symbolic_result["verification"])
            else:
                st.info(symbolic_result.get("error", "এই সমীকরণটি সমর্থিত solver দিয়ে সমাধান করা যায়নি।"))

        if plan.get("subject") == "math" and route.get("expression"):
            math_result = SafeMathExecutor().evaluate(route["expression"])
            if math_result.get("ok"):
                st.success(f"গণনা যাচাই: {math_result['expression']} = {math_result['value']}")
            else:
                st.info("এই প্রশ্নের গাণিতিক অংশটি নিরাপদ numeric calculator দিয়ে যাচাই করা যায়নি।")

        evidence_result = KnowledgeRetriever().retrieve(
            route["subject"], route.get("original_question") or route["topic"]
        )
        evidence = evidence_result.get("evidence")

        st.session_state.question_route = route
        st.session_state.task_plan = plan
        st.session_state.knowledge_evidence = evidence_result
        st.session_state.math_result = math_result
        with st.expander("MindLoom-এর কাজের পরিকল্পনা", expanded=False):
            st.write(f"বিষয়: {plan['subject']} · কাজ: {plan['intent']}")
            for action in plan["actions"]:
                st.write(f"• {action['capability']}: {action['purpose']}")
            st.caption("এটি পরিকল্পনা; candidate capability-গুলো এখনো স্বয়ংক্রিয়ভাবে execute হয় না।")

        if evidence:
            st.success(f"স্থানীয় নোট পাওয়া গেছে: {evidence['source_path']}")
            st.caption(f"SHA-256: {evidence['sha256']}")
            st.caption(evidence["verification_note"])
        else:
            st.info("এই প্রশ্নের সঙ্গে মেলা স্থানীয় নোট পাওয়া যায়নি।")

        with st.spinner("তোমার প্রশ্ন অনুযায়ী উত্তর ও পাঠ তৈরি হচ্ছে..."):
            lesson = managers["ai"].generate_lesson(
                route["subject"],
                route.get("original_question") or route["topic"],
                route["language"],
                route["level"],
                reference=evidence["content"] if evidence else None,
                intent=route["intent"],
            )

        tool_results = {}
        if math_result and math_result.get("ok"):
            tool_results["safe_arithmetic"] = {
                "expression": math_result["expression"],
                "value": math_result["value"],
                "verified_by": "SafeMathExecutor",
            }
        if symbolic_result and symbolic_result.get("ok"):
            tool_results["symbolic_math"] = symbolic_result
        if tool_results:
            lesson["_tool_results"] = tool_results

        if evidence:
            lesson["_evidence"] = {
                "source_type": evidence["source_type"],
                "source_name": evidence["source_name"],
                "source_path": evidence["source_path"],
                "sha256": evidence["sha256"],
                "verified_by": evidence["verified_by"],
            }
        else:
            lesson["_evidence"] = {
                "status": evidence_result["status"],
                "grounded": False,
            }

        st.session_state.lesson = lesson
        st.session_state.step_idx = 0
        st.session_state.player_key = None
        st.rerun()
