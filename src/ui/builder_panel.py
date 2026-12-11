import streamlit as st

from src.engines.question_router import QuestionRouter
from src.engines.task_planner import TaskPlanner
from src.engines.knowledge_retriever import KnowledgeRetriever
from src.engines.safe_math_executor import SafeMathExecutor
from src.engines.symbolic_math_executor import SymbolicMathExecutor
from src.engines.chem_lesson import chem_lesson
from src.engines.physics_lesson import physics_lesson
from src.engines.graph_lesson import graph_lesson_steps
from src.engines.trusted_source_retriever import TrustedSourceRetriever
from src.engines.evidence_verifier import EvidenceVerifier
from src.engines.claim_evidence_auditor import ClaimEvidenceAuditor, extract_claims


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

        st.session_state.response = None
        st.session_state.lesson = None
        st.session_state.task_plan = None
        st.session_state.question_route = None
        st.session_state.knowledge_evidence = None
        st.session_state.trusted_sources = []
        st.session_state.evidence_verification = None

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

        from src.engines.execution_orchestrator import ExecutionOrchestrator

        engine_execution = ExecutionOrchestrator().execute(route)
        plan["engine_execution"] = {
            "status": engine_execution["status"],
            "executions": engine_execution["executions"],
        }
        execution_by_name = {
            item.get("capability"): item
            for item in engine_execution.get("executions", [])
        }
        math_result = None
        symbolic_result = None
        for name, target in (("safe_arithmetic", "math"), ("symbolic_math", "symbolic")):
            item = execution_by_name.get(name)
            if item and item.get("ok"):
                if target == "math":
                    math_result = item["result"]
                else:
                    symbolic_result = item["result"]

        if symbolic_result:
            roots = ", ".join(item["exact"] for item in symbolic_result["solutions"]) or "কোনো বাস্তব root নেই"
            st.success(f"প্রতীকী সমাধান: {symbolic_result['equation']} → x = {roots}")
            st.caption(symbolic_result["verification"])
        elif "symbolic_math" in execution_by_name:
            st.info(execution_by_name["symbolic_math"].get("error", "এই সমীকরণটি সমর্থিত solver দিয়ে সমাধান করা যায়নি।"))

        if math_result:
            st.success(f"গণনা যাচাই: {math_result['expression']} = {math_result['value']}")
        elif "safe_arithmetic" in execution_by_name:
            st.info("এই প্রশ্নের গাণিতিক অংশটি নিরাপদ numeric calculator দিয়ে যাচাই করা যায়নি।")

        for capability in ("statistics_engine", "economics_engine", "ict_engine", "biology_engine", "geography_engine"):
            item = execution_by_name.get(capability)
            if item and item.get("ok"):
                result = item["result"]
                st.success(f"{capability.replace('_', ' ').title()} — {result.get('operation', 'completed')}")
                st.json(result.get("result", {}))
                with st.expander("গণনার ধাপ দেখো", expanded=False):
                    for step in result.get("steps", []):
                        st.write("• " + step)
            elif item:
                st.info(item.get("error") or item.get("result", {}).get("error") or "এই প্রশ্নটি বর্তমান bounded engine-এর আওতার বাইরে।")

        original_question = route.get("original_question") or route["topic"]
        evidence_result = KnowledgeRetriever().retrieve(
            route["subject"], route.get("original_question") or route["topic"]
        )
        evidence = evidence_result.get("evidence")

        with st.spinner("বিশ্বস্ত প্রকাশ্য উৎস খুঁজছি..."):
            trusted_result = TrustedSourceRetriever().retrieve(original_question)
        trusted_sources = trusted_result.get("sources", [])
        evidence_verification = EvidenceVerifier().verify(trusted_sources)
        reference_parts = []
        for source in trusted_sources:
            reference_parts.append(
                f"LIVE SOURCE: {source['title']}\nURL: {source['url']}\n"
                f"Revision: {source.get('revision_timestamp') or 'unknown'}\n"
                f"Content: {source['content'][:900]}"
            )
        if evidence:
            reference_parts.append("LOCAL COURSE NOTE (repository placement is not proof of teacher review):\n" + evidence["content"][:1000])
        reference_material = "\n\n".join(reference_parts)[:4000] or None

        st.session_state.question_route = route
        st.session_state.task_plan = plan
        st.session_state.knowledge_evidence = evidence_result
        st.session_state.trusted_sources = trusted_sources
        st.session_state.evidence_verification = evidence_verification
        st.session_state.math_result = math_result
        with st.expander("MindLoom-এর কাজের পরিকল্পনা", expanded=False):
            st.write(f"বিষয়: {plan['subject']} · কাজ: {plan['intent']}")
            for action in plan["actions"]:
                st.write(f"• {action['capability']}: {action['purpose']}")
            st.caption("পরিকল্পনার প্রতিটি action-এর status execution-এর ফল অনুযায়ী দেখানো হয়েছে; candidate মানে engine execute হয়নি।")
            for execution in engine_execution.get("executions", []):
                validation = execution.get("validation")
                if validation:
                    st.write(f"Output validation — {execution.get('capability')}: {validation.get('release_decision')}")
                    st.caption(validation.get("warning", ""))


        if evidence:
            st.success(f"স্থানীয় নোট পাওয়া গেছে: {evidence['source_path']}")
            st.caption(f"SHA-256: {evidence['sha256']}")
            st.caption(evidence["verification_note"])
        else:
            st.info("এই প্রশ্নের সঙ্গে মেলা স্থানীয় নোট পাওয়া যায়নি।")

        specialized_lesson = None
        for capability, lesson_key in (
            ("chemical_equation_balancer", "lesson"),
            ("physics_projectile_engine", "lesson"),
        ):
            item = execution_by_name.get(capability)
            if item and item.get("ok"):
                specialized_lesson = item["result"].get(lesson_key)
                break
        graph_item = execution_by_name.get("graph_engine")
        if specialized_lesson is None and graph_item and graph_item.get("ok"):
            specialized_lesson = {
                "title": "ফাংশনের গ্রাফ: " + route["graph_expression"],
                "steps": graph_item["result"].get("steps", []),
                "_model": "SymPy graph engine",
            }

        if symbolic_result and symbolic_result.get("ok"):
            for action in plan["actions"]:
                if action["capability"] == "symbolic_math":
                    action["status"] = "executed_and_substitution_verified"
        elif symbolic_result is not None:
            for action in plan["actions"]:
                if action["capability"] == "symbolic_math":
                    action["status"] = "execution_failed"
        for capability in ("graph_engine", "chemical_equation_balancer", "physics_projectile_engine"):
            execution = execution_by_name.get(capability)
            for action in plan["actions"]:
                if action["capability"] == capability:
                    action["status"] = (
                        "executed" if execution and execution.get("ok")
                        else "execution_failed"
                    )
        if any(action.get("status", "").startswith("executed") for action in plan["actions"]):
            plan["execution_status"] = "partially_executed"

        if specialized_lesson is None and route["intent"] in {"translate", "summarize", "compare", "analyze", "create", "other"}:
            with st.spinner("তোমার অনুরোধ অনুযায়ী উত্তর তৈরি হচ্ছে..."):
                response = managers["ai"].generate_response(
                    route["subject"],
                    original_question,
                    route["language"],
                    route["level"],
                    intent=route["intent"],
                    reference=reference_material,
                )
            if response.get("ok"):
                response["claim_audit"] = ClaimEvidenceAuditor().audit(
                    extract_claims(response), trusted_sources
                )
            for action in plan["actions"]:
                if action["capability"] == "lesson_generation":
                    action["status"] = "executed" if response.get("ok") else "execution_failed"
            plan["execution_status"] = "executed" if response.get("ok") else "execution_failed"
            st.session_state.response = response
            st.session_state.lesson = None
            st.session_state.question_route = route
            st.session_state.task_plan = plan
            st.session_state.knowledge_evidence = evidence_result
            st.session_state.trusted_sources = trusted_sources
            st.session_state.evidence_verification = evidence_verification
            st.session_state.player_key = None
            st.rerun()

        with st.spinner("তোমার প্রশ্ন অনুযায়ী উত্তর ও পাঠ তৈরি হচ্ছে..."):
            lesson = specialized_lesson or managers["ai"].generate_lesson(
                route["subject"],
                original_question,
                route["language"],
                route["level"],
                reference=reference_material,
                intent=route["intent"],
            )

        for action in plan["actions"]:
            if action["capability"] == "lesson_generation":
                action["status"] = "executed" if lesson.get("steps") else "execution_failed"
        if any(action.get("status") == "executed" for action in plan["actions"]):
            plan["execution_status"] = "executed"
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

        lesson_claims = [
            str(step.get("say") or "")
            for step in lesson.get("steps", [])
            if isinstance(step, dict) and str(step.get("say") or "").strip()
        ]
        lesson_audit_response = {
            "blocks": [{"type": "paragraph", "content": claim} for claim in lesson_claims]
        }
        lesson["_claim_audit"] = ClaimEvidenceAuditor().audit(
            extract_claims(lesson_audit_response), trusted_sources
        )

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

        st.session_state.task_plan = plan
        st.session_state.response = None
        st.session_state.lesson = lesson
        st.session_state.step_idx = 0
        st.session_state.player_key = None
        st.rerun()
