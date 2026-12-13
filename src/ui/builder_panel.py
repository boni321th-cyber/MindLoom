import json
import streamlit as st

from src.engines.question_router import QuestionRouter
from src.engines.task_planner import TaskPlanner
from src.engines.knowledge_retriever import KnowledgeRetriever
from src.engines.trusted_source_retriever import TrustedSourceRetriever
from src.engines.evidence_verifier import EvidenceVerifier
from src.engines.claim_evidence_auditor import ClaimEvidenceAuditor, extract_claims

from src.engines.rag_knowledge_base import RAGKnowledgeBase
from src.engines.rag_reasoning import SharedRAGReasoner


def _render_knowledge_upload():
    """Document upload and explicit review controls for the persistent shared RAG store."""
    st.markdown("#### Knowledge ভান্ডার")
    store = RAGKnowledgeBase()
    stats = store.stats()
    st.caption(
        f"ডকুমেন্ট: {stats['documents']} · Chunks: {stats['chunks']} · "
        f"Approved: {stats['approved_chunks']} · Pending review: {stats['pending_chunks']}"
    )
    uploaded = st.file_uploader(
        "ডকুমেন্ট আপলোড",
        type=["pdf", "docx", "txt", "md", "markdown"],
        key="mindloom_knowledge_upload",
        help="PDF, DOCX, TXT বা Markdown। আপলোডের পর প্রতিটি chunk review না হওয়া পর্যন্ত RAG উত্তরে ব্যবহার হবে না।",
    )
    subject = st.selectbox(
        "ডকুমেন্টের বিষয় (ঐচ্ছিক)",
        ["general", "biology", "geography", "chemistry", "physics",
         "mathematics", "ict", "statistics", "economics"],
        key="mindloom_upload_subject",
        format_func=lambda value: "সাধারণ / সব বিষয়" if value == "general" else value.title(),
    )
    if st.button("Knowledge ভান্ডারে যোগ করো", disabled=uploaded is None,
                 use_container_width=True, key="mindloom_ingest_document"):
        try:
            result = store.ingest(uploaded.name, uploaded.getvalue(), subject=subject)
            if result.get("duplicate"):
                st.info("এই একই ডকুমেন্ট আগে থেকেই ভান্ডারে আছে।")
            else:
                st.success(
                    f"ডকুমেন্ট সংরক্ষিত: {result['chunks_added']}টি chunk তৈরি হয়েছে। "
                    "মানব review সম্পন্ন না হওয়া পর্যন্ত এগুলো search evidence হবে না।"
                )
                if result.get("pages_needing_ocr"):
                    st.warning(f"{result['pages_needing_ocr']}টি PDF page-এ selectable text নেই; OCR প্রয়োজন।")
            st.rerun()
        except Exception as exc:
            st.error(f"ডকুমেন্ট process করা যায়নি: {type(exc).__name__}: {exc}")

    pending = store.pending_documents()
    if pending:
        with st.expander(f"Review queue ({len(pending)})", expanded=False):
            reviewer = st.text_input("Reviewer পরিচয়", key="mindloom_rag_reviewer")
            rationale = st.text_area(
                "Review rationale",
                key="mindloom_rag_review_rationale",
                placeholder="মূল ডকুমেন্টের সঙ্গে মিলিয়ে কী যাচাই করেছেন লিখুন।",
                height=70,
            )
            for document in pending:
                st.write(
                    f"**{document['title']}** · {document['subject']} · "
                    f"{document['chunk_count']} chunks"
                )
                st.caption(f"{document['filename']} · SHA-256: {document['sha256'][:16]}…")
                previews = store.pending_chunks(document["document_id"], limit=3)
                for preview in previews:
                    st.caption(f"{preview['locator']} · chunk {preview['ordinal']} · SHA-256: {preview['content_sha256'][:12]}…")
                    st.write(preview["content"][:500] + ("…" if len(preview["content"]) > 500 else ""))
                if document["chunk_count"] > len(previews):
                    st.caption(f"আরও {document['chunk_count'] - len(previews)}টি chunk আছে; review-এর আগে মূল ডকুমেন্ট মিলিয়ে দেখো।")
                left, right = st.columns(2)
                with left:
                    if st.button("Approve", key=f"rag_approve_{document['document_id']}",
                                 disabled=not reviewer.strip() or not rationale.strip(),
                                 use_container_width=True):
                        try:
                            store.review_document(document["document_id"], True, reviewer, rationale)
                            st.success("Review সম্পন্ন; approved chunks এখন retrieval-এ আসবে।")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Review ব্যর্থ: {type(exc).__name__}")
                with right:
                    if st.button("Reject", key=f"rag_reject_{document['document_id']}",
                                 disabled=not reviewer.strip() or not rationale.strip(),
                                 use_container_width=True):
                        try:
                            store.review_document(document["document_id"], False, reviewer, rationale)
                            st.warning("ডকুমেন্টের chunks reject করা হয়েছে।")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Review ব্যর্থ: {type(exc).__name__}")




def render_builder_panel(managers):
    _render_knowledge_upload()
    st.divider()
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

        original_question = route.get("original_question") or route["topic"]
        evidence_result = KnowledgeRetriever().retrieve(
            route["subject"], route.get("original_question") or route["topic"]
        )
        evidence = evidence_result.get("evidence")
        rag_result = SharedRAGReasoner().retrieve(original_question, route["subject"])
        rag_matches = rag_result.get("matches", [])

        with st.spinner("বিশ্বস্ত প্রকাশ্য উৎস খুঁজছি..."):
            trusted_result = TrustedSourceRetriever().retrieve(original_question)
        trusted_sources = trusted_result.get("sources", [])
        evidence_verification = EvidenceVerifier().verify(trusted_sources)
        reference_parts = []
        for source in trusted_sources:
            reference_parts.append(
                f"[WEB SOURCE: {source['title']}]\nURL: {source['url']}\n"
                f"Revision: {source.get('revision_timestamp') or 'unknown'}\n"
                f"Content: {source['content'][:900]}"
            )
        if evidence:
            reference_parts.append("LOCAL COURSE NOTE (repository placement is not proof of teacher review):\n" + evidence["content"][:1000])
        if rag_result.get("context"):
            reference_parts.append("APPROVED UPLOADED DOCUMENT EVIDENCE:\n" + rag_result["context"])
        for item in engine_execution.get("executions", []):
            capability = item.get("capability")
            computed = item.get("result")
            if capability and isinstance(computed, dict) and computed.get("ok") is True:
                reference_parts.append(
                    f"COMPUTED SUBJECT ENGINE OUTPUT [{capability}] (calculation output, not a textbook citation):\\n"
                    + json.dumps(computed, ensure_ascii=False, default=str)[:4000]
                )
        if rag_result.get("comparison", {}).get("has_potential_conflicts"):
            reference_parts.append(
                "EVIDENCE CONFLICT WARNING: approved passages contain potentially inconsistent numeric claims. "
                "Do not silently choose one; explain the conflict and cite both sources."
            )
        reference_material = "\n\n".join(reference_parts)[:12000] or None

        st.session_state.question_route = route
        st.session_state.task_plan = plan
        st.session_state.knowledge_evidence = evidence_result
        st.session_state.rag_evidence = rag_result
        st.session_state.trusted_sources = trusted_sources
        st.session_state.evidence_verification = evidence_verification
        st.session_state.math_result = math_result
        subject_engine_runs = [
            item for item in engine_execution.get("executions", [])
            if item.get("capability") not in {"safe_arithmetic", "symbolic_math", "graph_engine"}
        ]
        if subject_engine_runs:
            with st.expander("Subject Engine-এর ফলাফল ও evidence", expanded=True):
                for item in subject_engine_runs:
                    st.write(f"**{item.get('subject', route['subject'])} · {item.get('capability')}**")
                    if item.get("capability") == "domain_query" and item.get("ok"):
                        matches = item.get("result", {}).get("matches", [])
                        st.caption(f"এই প্রশ্নের জন্য যাচাইকৃত source match: {len(matches)}")
                        if not matches:
                            st.warning("এই Subject Engine-এর অনুমোদিত উৎসে মিল পাওয়া যায়নি। AI-কে এই বিষয়ে যাচাইহীন তথ্য বানাতে দেওয়া উচিত নয়।")
                    if item.get("ok"):
                        st.caption(f"Output validation: {item.get('release_status', 'needs_review')}")
                        st.code(json.dumps(item.get("result"), ensure_ascii=False, indent=2, default=str)[:5000])
                    else:
                        st.warning(item.get("error") or item.get("status") or "এই capability চালানো যায়নি।")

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


        if rag_matches:
            st.success(f"RAG থেকে {len(rag_matches)}টি approved evidence chunk পাওয়া গেছে।")
            for citation in rag_result.get("citations", []):
                st.caption(
                    f"Citation: {citation['title']} · {citation['filename']} · {citation['locator']} "
                    f"· Reviewer: {citation['reviewer']}"
                )
            if rag_result.get("comparison", {}).get("has_potential_conflicts"):
                st.warning("একাধিক উৎসে সম্ভাব্য সংখ্যাগত বিরোধ আছে; উত্তর তৈরির সময় তা আলাদা করে উল্লেখ করতে হবে।")
        else:
            st.info("আপলোড করা Knowledge ভান্ডারে এই প্রশ্নের জন্য approved evidence নেই।")
        if evidence:
            st.success(f"স্থানীয় নোট পাওয়া গেছে: {evidence['source_path']}")
            st.caption(f"SHA-256: {evidence['sha256']}")
            st.caption(evidence["verification_note"])
        else:
            st.info("এই প্রশ্নের সঙ্গে মেলা স্থানীয় নোট পাওয়া যায়নি।")

        if symbolic_result and symbolic_result.get("ok"):
            for action in plan["actions"]:
                if action["capability"] == "symbolic_math":
                    action["status"] = "executed_and_substitution_verified"
        elif symbolic_result is not None:
            for action in plan["actions"]:
                if action["capability"] == "symbolic_math":
                    action["status"] = "execution_failed"
        for capability in ("graph_engine",):
            execution = execution_by_name.get(capability)
            for action in plan["actions"]:
                if action["capability"] == capability:
                    action["status"] = (
                        "executed" if execution and execution.get("ok")
                        else "execution_failed"
                    )
        for action in plan["actions"]:
            capability = action.get("capability")
            if capability in execution_by_name and capability not in {
                "safe_arithmetic", "symbolic_math", "graph_engine"
            }:
                action["status"] = (
                    "executed_needs_review" if execution_by_name[capability].get("ok")
                    else "execution_failed"
                )
        if any(action.get("status", "").startswith("executed") for action in plan["actions"]):
            plan["execution_status"] = "partially_executed"

        if route["intent"] in {"explain", "solve", "calculate", "prove", "translate", "summarize", "compare", "analyze", "create", "other"}:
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
                if action["capability"] == "response_generation":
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

