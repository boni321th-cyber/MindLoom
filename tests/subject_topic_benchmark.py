"""Live, sequential topic benchmark for MindLoom's three dedicated subject engines and the shared Global AI Engine.

Run with GROQ_API_KEY set:
    python -m tests.subject_topic_benchmark --output subject-topic-benchmark.json

The prompts are ephemeral test inputs only. They are never ingested into knowledge,
saved as lessons, or registered as engine capabilities. Each subject receives ten
consecutive model requests. The JSON report preserves every response for human review.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ai_engine import AIEngine
from src.engines.global_core import GlobalCore

TOPIC_CASES = {
    "biology": [
        "Explain how membrane structure controls selective transport, comparing diffusion, facilitated diffusion and active transport.",
        "Trace how genetic information becomes a functional protein, including transcription, translation and regulation.",
        "Compare innate and adaptive immunity and explain how their components coordinate during infection.",
        "Explain how natural selection changes allele frequencies and distinguish it from genetic drift.",
        "Analyze how cellular respiration couples oxidation-reduction reactions to ATP production.",
        "Compare the roles of DNA replication, repair and recombination in genome stability and variation.",
        "Explain how feedback loops maintain homeostasis, using endocrine regulation as an example.",
        "Analyze the ecological consequences of removing a keystone species from a food web.",
        "Compare mitosis and meiosis by purpose, chromosome behaviour and genetic outcome.",
        "Explain how experimental controls and sample size affect the strength of a biological conclusion.",
    ],
    "chemistry": [
        "Explain how molecular geometry and electron-pair repulsion determine bond angles, including limitations of the simple model.",
        "Compare ionic, covalent and metallic bonding in terms of electron behaviour and resulting properties.",
        "Explain how equilibrium responds to changes in concentration, pressure and temperature, and distinguish kinetics from equilibrium.",
        "Analyze the relationship between intermolecular forces, boiling point and vapour pressure.",
        "Explain oxidation and reduction using electron transfer and oxidation states, then identify both processes in a reaction.",
        "Compare strong and weak acids using dissociation, concentration and pH without confusing strength with amount.",
        "Explain how reaction mechanisms and activation energy affect reaction rate and catalyst action.",
        "Analyze periodic trends using effective nuclear charge, shielding and atomic structure.",
        "Explain why solubility depends on both enthalpy and entropy, not only a memorized rule.",
        "Describe how spectroscopy can be used to infer molecular structure and state what the evidence cannot establish alone.",
    ],
    "physics": [
        "Derive the work-energy theorem and explain when mechanical energy is conserved.",
        "Compare inertial and non-inertial reference frames and explain the role of fictitious forces.",
        "Explain how electric fields and electric potential are related but physically distinct.",
        "Analyze a damped oscillator and compare underdamped, critically damped and overdamped motion.",
        "Explain conservation of momentum in collisions and distinguish elastic from inelastic collisions.",
        "Describe how wave superposition produces interference and explain the conditions for stable patterns.",
        "Explain the microscopic basis of resistance and how temperature can change conductivity.",
        "Compare heat, internal energy and temperature using a thermodynamic system.",
        "Explain why orbital motion is continuous free fall and relate gravitational force to centripetal acceleration.",
        "Discuss the assumptions and limits of the ideal gas model when predicting real-gas behaviour.",
    ],
    "mathematics": [
        "Explain why a continuous function on a closed bounded interval attains a maximum and minimum.",
        "Compare algebraic, geometric and numerical approaches to solving a nonlinear equation.",
        "Derive the chain rule from the limit definition and interpret it as composition of rates.",
        "Explain linear independence, span and basis, and how these ideas determine dimension.",
        "Analyze convergence of an infinite series and distinguish necessary from sufficient tests.",
        "Explain eigenvalues and eigenvectors geometrically and connect them to linear transformations.",
        "Compare conditional probability, independence and mutually exclusive events.",
        "Explain the role of assumptions in a proof by induction and show why the base case matters.",
        "Discuss numerical error, conditioning and stability when solving a system of equations.",
        "Explain how integration can represent accumulated change and compare definite and indefinite integrals.",
    ],
    "geography": [
        "Explain how atmospheric circulation, ocean currents and landforms interact to shape regional climate.",
        "Compare weather and climate and discuss how observations across different time scales are used.",
        "Analyze how urban heat islands form and evaluate planning strategies that can reduce their intensity.",
        "Explain the physical processes behind river meanders, floodplains and delta formation.",
        "Compare demographic transition, migration and urbanization as drivers of population change.",
        "Explain how plate boundaries produce different tectonic hazards and why risk varies by location.",
        "Analyze how remote sensing and GIS complement field surveys while introducing uncertainty.",
        "Explain the links between soil formation, vegetation, topography and land-use change.",
        "Compare absolute and relative location and explain why map projections distort spatial properties.",
        "Evaluate how watershed characteristics influence flood response and water-resource planning.",
    ],
    "ict": [
        "Explain how an operating system manages processes, memory and device access, including trade-offs.",
        "Compare recursion and iteration in terms of correctness, memory use and computational complexity.",
        "Explain how public-key cryptography enables secure communication and why key management matters.",
        "Analyze how database normalization reduces anomalies and when denormalization may be justified.",
        "Explain how network routing, addressing and transport protocols work together to deliver data.",
        "Compare time and space complexity and explain why asymptotic notation does not predict every runtime.",
        "Explain how race conditions arise in concurrent programs and compare common prevention strategies.",
        "Describe the software development lifecycle and how testing strategies reduce different classes of defects.",
        "Explain how error detection differs from error correction in digital communication.",
        "Analyze privacy and security risks in an AI-enabled application and propose layered mitigations.",
    ],
    "statistics": [
        "Compare sampling bias, measurement error and random sampling variation, with implications for inference.",
        "Explain the central limit theorem and clarify what it does and does not say about raw data.",
        "Compare confidence intervals and prediction intervals and interpret their uncertainty correctly.",
        "Explain p-values, significance levels and effect sizes without treating them as interchangeable.",
        "Analyze how confounding can distort an observed association and how study design can address it.",
        "Compare linear regression assumptions and diagnose what residual patterns may indicate.",
        "Explain Bayesian updating and how prior information combines with observed evidence.",
        "Discuss multiple testing and why unadjusted repeated hypothesis tests inflate false-positive risk.",
        "Compare mean, median and robust estimators when distributions contain outliers.",
        "Explain statistical power and how sample size, variability and effect size influence it.",
    ],
    "economics": [
        "Explain how price elasticity, income and cross-price elasticity describe different market responses.",
        "Compare monetary and fiscal policy transmission channels and their time lags.",
        "Analyze how a binding price ceiling changes shortages, allocation and non-price costs.",
        "Explain comparative advantage and why trade can benefit parties with different productivity levels.",
        "Compare market failure from externalities, public goods and asymmetric information.",
        "Explain the relationship between inflation, nominal interest rates and real purchasing power.",
        "Analyze how market structure affects pricing, output and incentives for innovation.",
        "Compare GDP, real GDP per capita and broader measures of welfare, including their limitations.",
        "Explain how unemployment is measured and distinguish frictional, structural and cyclical unemployment.",
        "Analyze how exchange-rate changes can affect import prices, exports and domestic inflation.",
    ],
    "bangla": [
        "বাংলা ভাষার ধ্বনি, বর্ণ ও উচ্চারণের পার্থক্য উদাহরণসহ বিশ্লেষণ করো এবং ধ্বনিতত্ত্বের সীমা ব্যাখ্যা করো।",
        "বাংলা বাক্যে কারক ও বিভক্তির সম্পর্ক বিশ্লেষণ করো; একই বিভক্তি ভিন্ন কারকে কীভাবে ব্যবহৃত হয় দেখাও।",
        "বাংলা সাহিত্যে রূপক, উপমা ও উৎপ্রেক্ষার কার্যগত পার্থক্য উদাহরণসহ ব্যাখ্যা করো।",
        "বাংলা গদ্যের সাধু ও চলিত রীতির ঐতিহাসিক বিকাশ এবং আধুনিক ব্যবহারের পার্থক্য আলোচনা করো।",
        "একটি কবিতার ছন্দ, মাত্রা, যতি ও অন্ত্যমিল বিশ্লেষণের পদ্ধতি ব্যাখ্যা করো।",
        "বাংলা শব্দগঠনে উপসর্গ, প্রত্যয়, সমাস ও সন্ধির পার্থক্য উদাহরণসহ দেখাও।",
        "বাংলা সাহিত্যের কোনো রচনার বর্ণনাকারী, দৃষ্টিকোণ ও চরিত্র-নির্মাণ বিশ্লেষণ করার কাঠামো দাও।",
        "বাংলা ভাষায় প্রমিত বানান নির্ধারণে ধ্বনি, ব্যুৎপত্তি ও প্রচলনের ভূমিকা তুলনা করো।",
        "বাংলা অনুচ্ছেদের যুক্তির ধারাবাহিকতা, সংযোগ ও বিষয়বাক্য মূল্যায়নের মানদণ্ড ব্যাখ্যা করো।",
        "বাংলা অনুবাদে অর্থ, রেজিস্টার, সাংস্কৃতিক ইঙ্গিত ও বাক্যগঠনের ভারসাম্য কীভাবে রাখা যায় বিশ্লেষণ করো।",
    ],
    "english": [
        "Compare restrictive and non-restrictive relative clauses and explain how punctuation changes meaning.",
        "Analyze how tense, aspect and modality interact in English to express time, completion and speaker stance.",
        "Explain the difference between cohesion and coherence and evaluate how reference and substitution support a text.",
        "Compare metaphor, metonymy and synecdoche, including cases where interpretation depends on context.",
        "Explain how information structure and word order affect emphasis in English sentences.",
        "Analyze the difference between a phoneme, allophone and minimal pair with clear diagnostic reasoning.",
        "Compare reported speech and free indirect discourse in narrative writing.",
        "Explain how modal verbs express epistemic and deontic meanings and why context matters.",
        "Evaluate an argumentative paragraph for claim, evidence, warrant, counterargument and logical fallacies.",
        "Discuss translation choices involving idiom, register, ambiguity and culturally specific meaning.",
    ],
}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="subject-topic-benchmark.json")
    args = parser.parse_args()
    if not os.getenv("GROQ_API_KEY"):
        raise SystemExit("GROQ_API_KEY is required; no live topic tests were run.")
    ai = AIEngine()
    if not ai.client:
        raise SystemExit("Groq client initialization failed; no live topic tests were run.")
    core = GlobalCore()
    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "mode": "sequential_live_model_topic_benchmark",
        "rounds_per_subject": 10,
        "subject_count": len(TOPIC_CASES),
        "dedicated_subject_engine_count": len(core.subjects),
        "global_ai_subject_count": len(core.global_ai_subjects),
        "test_inputs_persisted_as_knowledge": False,
        "cases": [],
    }
    for subject, questions in TOPIC_CASES.items():
        # Missing-field validation instantiates the existing engine without
        # invoking retrieval or writing any test content to the knowledge store.
        route = core.route(subject, "domain_query", {})
        is_core = subject in core.subjects
        engine_ready = (
            route.get("status") == "invalid_input" and route.get("missing_fields") == ["query"]
            if is_core else route.get("status") == "global_ai_required"
        )
        routing_engine = "subject_engine" if is_core else "global_ai_engine"
        for index, question in enumerate(questions, 1):
            started = time.monotonic()
            response = ai.generate_response(
                subject=subject, question=question, voice_lang="English",
                level=("beginner", "intermediate", "advanced")[(index - 1) % 3],
                intent="analyze" if index % 3 == 0 else "explain",
                reference=None,
            )
            elapsed = round(time.monotonic() - started, 3)
            blocks = response.get("blocks", []) if response.get("ok") else []
            report["cases"].append({
                "subject": subject, "round": index, "question": question,
                "engine_initialized": bool(engine_ready and is_core),
                "routing_engine": routing_engine,
                "model_response_ok": bool(response.get("ok")),
                "model": response.get("model"),
                "block_count": len(blocks),
                "response": response if response.get("ok") else None,
                "error": response.get("error") if not response.get("ok") else None,
                "elapsed_seconds": elapsed,
                "requires_human_domain_accuracy_review": True,
            })
            print(f"[{subject} {index}/10] {'PASS' if response.get('ok') else 'FAIL'} ({elapsed}s)", flush=True)
    report["summary"] = {
        "total": len(report["cases"]),
        "passed": sum(bool(case["model_response_ok"]) for case in report["cases"]),
        "failed": sum(not case["model_response_ok"] for case in report["cases"]),
        "per_subject": {
            subject: {
                "passed": sum(c["model_response_ok"] for c in report["cases"] if c["subject"] == subject),
                "failed": sum(not c["model_response_ok"] for c in report["cases"] if c["subject"] == subject),
            } for subject in TOPIC_CASES
        },
        "note": "PASS means valid structured model output only, not factual correctness. Expert review is required.",
    }
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return 0 if report["summary"]["failed"] == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
