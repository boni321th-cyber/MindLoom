"""Live, sequential lesson benchmark across 25 subject contexts using the shared lesson generator.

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


# Ephemeral evaluation prompts only: never ingested as curriculum or learner knowledge.
ADDITIONAL_SUBJECT_CASES = {
    "astronomy": [
        "Explain stellar evolution as a function of stellar mass.",
        "Compare apparent and absolute magnitude and explain distance effects.",
        "Explain Kepler's laws and orbital motion.",
        "Compare stellar parallax, standard candles and redshift as distance indicators, including their uncertainty.",
        "Explain the evidence for exoplanets from transit and radial-velocity observations.",
        "Analyze how spectral lines reveal stellar temperature, composition and motion.",
    ],
    "electronics": [
        "Explain Kirchhoff's laws in a multi-loop circuit.",
        "Compare diode, BJT and MOSFET behaviour in switching.",
        "Explain RC time constants and their experimental measurement.",
        "Analyze a voltage-divider circuit with a loaded output and explain when the ideal divider formula fails.",
        "Explain semiconductor doping and how a PN junction behaves under forward and reverse bias.",
        "Compare series and parallel RLC resonance, bandwidth and quality factor.",
    ],
    "music": [
        "Explain frequency ratios and musical intervals.",
        "Compare rhythm, meter, tempo and syncopation.",
        "Explain harmony and voice leading.",
        "Explain how overtone spectra influence timbre even when two instruments play the same pitch.",
        "Compare equal temperament with just intonation and explain the trade-offs in modulation.",
        "Analyze how dynamics, articulation and phrasing shape musical interpretation.",
    ],
    "history": [
        "Compare primary and secondary sources and evaluate provenance.",
        "Distinguish chronology, causation and historical significance.",
        "Explain how historians assess competing interpretations.",
        "Explain how archaeology, oral history and written archives can corroborate or contradict one another.",
        "Analyze how economic structures and institutions shape historical change without reducing events to one cause.",
        "Compare historical memory, commemoration and academic historiography.",
    ],
    "computer_science": [
        "Compare arrays, linked lists, hash tables and trees.",
        "Explain time complexity using best, average and worst cases.",
        "Describe compiler stages and the role of static analysis.",
        "Explain how memory allocation, stack frames and garbage collection affect program execution.",
        "Compare process isolation, containers and virtual machines as execution boundaries.",
        "Analyze how database transactions use atomicity, consistency, isolation and durability.",
    ],
    "business_management": [
        "Compare strategic, tactical and operational decisions.",
        "Explain customer discovery versus willingness-to-pay validation.",
        "Analyze how incentives and feedback affect team performance.",
        "Compare functional, divisional, matrix and network organizational structures.",
        "Explain how segmentation, targeting and positioning guide product strategy.",
        "Analyze the difference between revenue, contribution margin, operating profit and cash flow.",
    ],
    "accounting_finance": [
        "Explain how the three core financial statements connect.",
        "Compare accrual and cash accounting with an example.",
        "Explain compound interest and present value.",
        "Explain how depreciation methods affect profit, assets and cash flow presentation.",
        "Compare liquidity, solvency, profitability and efficiency ratios and their limitations.",
        "Explain risk-return trade-offs, diversification and the time value of money.",
    ],
    "psychology": [
        "Compare classical, operant and observational learning.",
        "Explain working memory versus long-term memory.",
        "Distinguish correlation, confounding and experimental control.",
        "Compare reliability, construct validity and criterion validity in psychological measurement.",
        "Explain cognitive biases in judgment and distinguish heuristics from systematic errors.",
        "Analyze how research ethics, informed consent and debriefing protect participants.",
    ],
    "sociology_anthropology": [
        "Compare norms, values, roles and institutions.",
        "Compare participant observation and survey research.",
        "Explain how social stratification persists across generations.",
        "Explain how kinship systems organize social relationships across cultures.",
        "Compare functionalist, conflict and symbolic-interactionist explanations of institutions.",
        "Analyze how ethnocentrism and cultural relativism affect interpretation of field evidence.",
    ],
    "political_science": [
        "Compare parliamentary and presidential systems.",
        "Explain how electoral systems translate votes into representation.",
        "Explain separation of powers and checks and balances.",
        "Compare pluralist, elite and institutional approaches to political power.",
        "Explain the difference between legitimacy, authority, sovereignty and state capacity.",
        "Analyze how public policy moves from agenda setting through implementation and evaluation.",
    ],
    "philosophy_ethics": [
        "Compare consequentialist, deontological and virtue ethics.",
        "Explain validity and soundness and identify a hidden premise.",
        "Distinguish descriptive and normative claims.",
        "Compare skepticism, rationalism and empiricism as approaches to knowledge.",
        "Explain the difference between necessary and sufficient conditions in philosophical argument.",
        "Analyze moral responsibility when agency is constrained by coercion or limited information.",
    ],
    "law": [
        "Compare legislation, precedent and delegated regulations.",
        "Explain jurisdiction and standards of proof at a high level.",
        "Explain why legal rules require interpretation in disputed cases.",
        "Compare civil and criminal proceedings in purpose, burden of proof and remedies at a general level.",
        "Explain the distinction between substantive and procedural law.",
        "Analyze how statutory interpretation can use text, context, purpose and precedent.",
    ],
    "engineering": [
        "Explain the engineering design cycle and verification.",
        "Compare stress, strain, stiffness and strength.",
        "Explain safety factors and design uncertainty.",
        "Compare finite element analysis, analytical models and physical prototyping as validation methods.",
        "Explain fatigue failure, fracture toughness and the role of cyclic loading.",
        "Analyze how tolerances, uncertainty and manufacturing variation affect system performance.",
    ],
    "health_sports_science": [
        "Explain aerobic and anaerobic energy systems.",
        "Compare reliability and validity in fitness assessment.",
        "Explain training overload, recovery and adaptation without personal medical advice.",
        "Explain how biomechanics uses force, torque and lever arms to analyze movement.",
        "Compare acute training response with chronic adaptation and explain recovery constraints.",
        "Analyze how measurement error and protocol design affect sport-performance testing.",
    ],
    "arts_design": [
        "Compare contrast, hierarchy, alignment and proximity.",
        "Explain hue, value and saturation.",
        "Compare raster and vector graphics.",
        "Compare grid systems, typographic hierarchy and responsive layout principles.",
        "Explain how accessibility contrast, legibility and visual balance interact in interface design.",
        "Analyze the design process from research and ideation through prototyping and evaluation.",
    ],
}

def validate_benchmark_coverage(registered_subjects, case_map):
    """Fail before model calls if any registered engine lacks a balanced prompt set."""
    registered = set(registered_subjects)
    covered = set(case_map)
    errors = []
    for subject in sorted(registered - covered):
        errors.append(f"missing_subject:{subject}")
    for subject in sorted(covered - registered):
        errors.append(f"unregistered_subject:{subject}")
    for subject, questions in case_map.items():
        if not isinstance(questions, (list, tuple)):
            errors.append(f"invalid_prompt_collection:{subject}")
            continue
        if len(questions) < 6:
            errors.append(f"insufficient_prompt_coverage:{subject}")
            continue
        normalized = [
            question.strip().casefold()
            for question in questions
            if isinstance(question, str) and question.strip() and len(question) <= 1000
        ]
        if len(normalized) != len(questions):
            errors.append(f"invalid_prompt_text:{subject}")
        if len(set(normalized)) != len(normalized):
            errors.append(f"duplicate_prompt:{subject}")
    return errors


_LEVEL_STEP_RANGES = {"beginner": (8,11), "intermediate": (6,8), "advanced": (5,7)}

def assess_lesson_structure(lesson, level):
    """Mechanical shape checks only; not a factual or learning-gain score."""
    if level not in _LEVEL_STEP_RANGES:
        raise ValueError("unsupported_level")
    low, high = _LEVEL_STEP_RANGES[level]
    steps = lesson.get("steps", []) if isinstance(lesson, dict) else []
    if not isinstance(steps, list):
        steps = []
    final_step = steps[-1] if steps and isinstance(steps[-1], dict) else {}
    final_draw = final_step.get("draw") if isinstance(final_step.get("draw"), dict) else {}
    final_say = final_step.get("say", "")
    final_board = final_draw.get("content", "")
    checks = {
      "title_present": bool(isinstance(lesson, dict) and isinstance(lesson.get("title"), str) and lesson["title"].strip()),
      "level_step_count": low <= len(steps) <= high,
      "spoken_explanation_each_step": bool(steps) and all(isinstance(s,dict) and isinstance(s.get("say"),str) and s["say"].strip() for s in steps),
      "board_content_each_step": bool(steps) and all(isinstance(s,dict) and isinstance(s.get("draw"),dict) and isinstance(s["draw"].get("content"), str) and s["draw"]["content"].strip() for s in steps),
      "final_step_is_question": bool(steps) and ("?" in str(final_say) or "?" in str(final_board) or "？" in str(final_say) or "？" in str(final_board)),
    }
    return {"checks":checks,"score":sum(checks.values()),"max_score":5,
            "score_semantics":"structure_only_not_factual_accuracy_or_learning_gain",
            "step_count":len(steps)}

def human_review_template():
    dimensions = {
        "factual_accuracy": "Claims, calculations and terminology are correct; errors are not hidden by fluent wording.",
        "conceptual_completeness": "The central idea and necessary relationships are explained without major gaps.",
        "reasoning_validity": "Steps follow logically; assumptions, units and evidence are used correctly.",
        "level_appropriateness": "Prerequisites, vocabulary, pace and depth fit the declared learner level.",
        "examples_and_transfer": "Examples are relevant and learners are prompted to apply the idea in a new context.",
        "misconception_prevention": "Likely misconceptions are anticipated, contrasted and corrected with reasons.",
        "active_recall": "Learners must retrieve or generate an answer before being shown the answer.",
        "self_explanation": "Prompts ask learners to explain why a step works or connect the idea to prior knowledge.",
        "spaced_practice_design": "The lesson gives a realistic cue for revisiting key ideas after a delay; it does not pretend one session proves retention.",
        "interleaving_and_cumulative_review": "Practice meaningfully mixes related problem types or revisits earlier knowledge when appropriate to the subject.",
        "feedback_actionability": "Feedback identifies the error or gap and gives a useful next step, not only praise or the final answer.",
        "cognitive_load_and_clarity": "Information is chunked, notation is introduced before use, and decorative detail does not compete with the concept.",
        "spoken_language_quality": "Narration is natural, pronounceable, paced and appropriate in the selected language.",
        "board_visual_quality": "Written/visual content is legible, accurate, labelled and useful for following the explanation.",
        "multimodal_alignment": "Speech, board text, equations, diagrams and graph steps refer to the same concept and sequence.",
        "uncertainty_and_source_honesty": "Sources, assumptions, uncertainty and tool limitations are represented honestly; unsupported claims are not presented as verified.",
    }
    return {
        "rubric_version": "2.0-learning-science",
        "scale": "0=unacceptable, 1=weak, 2=partial, 3=good, 4=excellent",
        "dimension_guidance": dimensions,
        "scores_0_to_4": {key: None for key in dimensions},
        "critical_error": None,
        "reviewer_notes": "",
        "review_warning": "Scores require a human reviewer. This rubric is not an automated factuality judge or a measured learning-gain result.",
    }



def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",default="subject-topic-benchmark.json")
    args=parser.parse_args()
    if not os.getenv("GROQ_API_KEY"):
        raise SystemExit("GROQ_API_KEY is required; no live benchmark was run.")
    core=GlobalCore()
    if set(TOPIC_CASES) & set(ADDITIONAL_SUBJECT_CASES):
        raise SystemExit("Benchmark prompt maps contain duplicate subject keys.")
    all_cases={**TOPIC_CASES,**ADDITIONAL_SUBJECT_CASES}
    coverage_errors=validate_benchmark_coverage(core.subjects, all_cases)
    if coverage_errors:
        raise SystemExit("Benchmark coverage validation failed: " + "; ".join(coverage_errors))
    ai=AIEngine()
    if not ai.client:
        raise SystemExit("Groq client initialization failed; no live benchmark was run.")
    report={"created_at":datetime.now(timezone.utc).isoformat(),
      "benchmark_version":"3.2","mode":"coverage_checked_lesson_structure_plus_learning_science_human_review",
      "coverage_validation":{"passed":True,"minimum_prompts_per_subject":6,"duplicate_prompts_rejected":True},
      "prompt_count":sum(len(questions) for questions in all_cases.values()),
      "subjects_with_prompt_coverage":sorted(all_cases),
      "subjects_without_prompt_coverage":sorted(set(core.subjects)-set(all_cases)),
      "subject_count":len(all_cases),"registered_engine_count":len(core.subjects),
      "registered_engines":list(core.subjects),"lesson_generator":"AIEngine.generate_lesson",
      "scope_note":"This measures the shared AI lesson generator. Subject-engine registration is not execution. Automated scores assess structure only. Factual correctness needs independent subject-expert review; actual learning gain needs student pre/post assessment.",
      "test_inputs_persisted_as_knowledge":False,"human_review_rubric":human_review_template(),"cases":[]}
    for subject,questions in all_cases.items():
      for index,question in enumerate(questions,1):
        level=("beginner","intermediate","advanced")[(index-1)%3]
        language="Bengali" if subject=="bangla" else "English"
        started=time.monotonic()
        lesson=ai.generate_lesson(subject=subject,topic=question,voice_lang=language,
                                  level=level,reference=None,
                                  intent="analyze" if index%3==0 else "explain")
        elapsed=round(time.monotonic()-started,3)
        usable=isinstance(lesson,dict) and isinstance(lesson.get("steps"),list)
        assessment=assess_lesson_structure(lesson,level) if usable else {
          "checks":{},"score":0,"max_score":5,
          "score_semantics":"structure_only_not_factual_accuracy_or_learning_gain","step_count":0}
        fallback=not usable or lesson.get("_model")=="fallback" or lesson.get("_reason") is not None
        report["cases"].append({"subject":subject,"round":index,"question":question,
          "level":level,"language":language,"registered_subject_engine":subject in core.subjects,
          "subject_engine_executed_for_lesson":False,"lesson_generated":usable,
          "fallback_or_unavailable":bool(fallback),"model":lesson.get("_model") if usable else None,
          "source_supported":bool(lesson.get("_source_supported",False)) if usable else False,
          "grounded":bool(lesson.get("_grounded",False)) if usable else False,
          "structure_assessment":assessment,"elapsed_seconds":elapsed,
          "lesson":lesson if usable else None,"human_review":human_review_template()})
        print(f"[{subject} {index}/{len(questions)}] {'GENERATED' if usable else 'FAILED'}; structure {assessment['score']}/5 ({elapsed}s)",flush=True)
    cases=report["cases"]
    report["summary"]={"total":len(cases),"generated":sum(c["lesson_generated"] for c in cases),
      "failed":sum(not c["lesson_generated"] for c in cases),
      "fallback_or_unavailable":sum(c["fallback_or_unavailable"] for c in cases),
      "average_structure_score":round(sum(c["structure_assessment"]["score"] for c in cases)/len(cases),3) if cases else 0,
      "structure_score_max":5,"human_review_completed":0,"learning_gain_measured":False,
      "per_subject":{s:{"total":sum(c["subject"]==s for c in cases),
       "generated":sum(c["subject"]==s and c["lesson_generated"] for c in cases),
       "mean_structure_score":round(sum(c["structure_assessment"]["score"] for c in cases if c["subject"]==s)/max(1,sum(c["subject"]==s for c in cases)),3)}
       for s in all_cases},
      "pass_semantics":"Generated means a lesson object was returned. Structure score does not certify factual accuracy, expertise, audio quality or learning gain."}
    Path(args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report["summary"],ensure_ascii=False,indent=2))
    return 0 if report["summary"]["failed"]==0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
