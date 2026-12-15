"""Live 100-case complex benchmark for the three permitted MindLoom engines.

Run from repository root: python benchmarks/run_complex_benchmark.py
Requires GROQ_API_KEY. Reports are saved in benchmark-results/.
This is a heuristic screening suite, not expert certification of correctness.
"""
from __future__ import annotations
import argparse, json, os, statistics, time
from datetime import datetime, timezone
from pathlib import Path

# Make direct execution work from any current working directory. Python sets
# sys.path[0] to benchmarks/ when this file is launched by path.
import sys
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.engines.subject_engines import MathematicsEngine, PhysicsEngine, ChemistryEngine
from benchmarks.dataset_validation import validate_dataset
CASES=json.loads(Path(__file__).with_name("complex_topics.json").read_text(encoding="utf-8"))
DATASET_VALIDATION=validate_dataset(CASES)
print(f"Dataset validated: {DATASET_VALIDATION['case_count']} unique cases; {DATASET_VALIDATION['subject_distribution']}")
ENGINE_TYPES={"mathematics":MathematicsEngine,"physics":PhysicsEngine,"chemistry":ChemistryEngine}

def flatten(lesson):
    parts=[str(lesson.get("title",""))]
    for step in lesson.get("steps",[]):
        parts.append(str(step.get("say","")))
        draw=step.get("draw",{})
        if isinstance(draw,dict):
            parts.extend([str(draw.get("content","")),str(draw.get("expression",""))])
    return " ".join(parts).casefold()

def evaluate(case,lesson):
    steps=lesson.get("steps",[]) if isinstance(lesson,dict) else []
    text=flatten(lesson)
    required=case["required"]
    matched=[x for x in required if x.casefold() in text]
    relevance=len(matched)/max(1,len(required))
    structure=bool(lesson.get("title")) and 3<=len(steps)<=14
    spoken=sum(bool(str(s.get("say","")).strip()) for s in steps)/max(1,len(steps))
    board=sum(bool((s.get("draw") or {}).get("content") or (s.get("draw") or {}).get("expression")) for s in steps if isinstance(s.get("draw"),dict))/max(1,len(steps))
    real_model=lesson.get("_model")!="fallback"
    score=round(25*structure+45*relevance+15*spoken+15*board,2)
    return {"score":score,"passed":score>=75 and structure and real_model,
            "matched_terms":matched,"missing_terms":[x for x in required if x not in matched],
            "step_count":len(steps),"model":lesson.get("_model","unknown"),"fallback":not real_model}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--limit",type=int,default=100)
    parser.add_argument("--output-dir",default="benchmark-results")
    args=parser.parse_args()
    if not os.getenv("GROQ_API_KEY"):
        raise SystemExit("GROQ_API_KEY is required for live model benchmarking; no additional plugin is required.")
    cases=CASES[:max(1,min(args.limit,len(CASES)))]
    engines={name:cls() for name,cls in ENGINE_TYPES.items()}
    results=[]
    for i,case in enumerate(cases,1):
        start=time.perf_counter()
        try:
            lesson=engines[case["subject"]].generate_lesson(case["subject"],case["prompt"],"English","advanced",intent=case["intent"])
            item=evaluate(case,lesson)
            item.update({"title":lesson.get("title","")})
        except Exception as exc:
            item={"score":0,"passed":False,"error":f"{type(exc).__name__}: {str(exc)[:250]}"}
        item.update({"id":i,"subject":case["subject"],"prompt":case["prompt"],"latency_seconds":round(time.perf_counter()-start,2)})
        results.append(item)
        print(f"[{i:03}/{len(cases)}] {item.get('score',0):5.1f} {'PASS' if item.get('passed') else 'FAIL'} {case['subject']}: {case['prompt'][:65]}")
    scores=[r.get("score",0) for r in results]
    passed=sum(bool(r.get("passed")) for r in results)
    report={"created_at":datetime.now(timezone.utc).isoformat(),"benchmark":"MindLoom 100 complex topics",
            "engines":list(ENGINE_TYPES),"case_count":len(results),"passed":passed,"failed":len(results)-passed,
            "pass_rate_percent":round(100*passed/max(1,len(results)),2),
            "mean_score":round(statistics.mean(scores),2),"median_score":round(statistics.median(scores),2),
            "mean_latency_seconds":round(statistics.mean(r["latency_seconds"] for r in results),2),
            "results":results,
            "limitation":"Heuristic keyword/structure score; not proof of numerical correctness. Expert verification and exact answer/unit checking are required."}
    out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    jp=out/f"complex-benchmark-{stamp}.json"; mp=out/f"complex-benchmark-{stamp}.md"
    jp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    lines=["# MindLoom 100-topic complex benchmark","",f"- Cases: {len(results)}",f"- Passed: {passed}",f"- Failed: {len(results)-passed}",f"- Pass rate: {report['pass_rate_percent']}%",f"- Mean score: {report['mean_score']}",f"- Median score: {report['median_score']}",f"- Mean latency: {report['mean_latency_seconds']} s","","| # | Engine | Score | Result | Seconds | Topic |","|---:|---|---:|---|---:|---|"]
    lines += [f"| {r['id']} | {r['subject']} | {r.get('score',0)} | {'PASS' if r.get('passed') else 'FAIL'} | {r['latency_seconds']} | {r['prompt'].replace('|','/')} |" for r in results]
    lines += ["","> Heuristic screening only; an expert must verify correctness."]
    mp.write_text("\n".join(lines),encoding="utf-8")
    print(f"\nRESULT: {passed}/{len(results)} passed ({report['pass_rate_percent']}%); mean score {report['mean_score']}")
    print(f"Reports: {jp} and {mp}")
    if passed<len(results): raise SystemExit(1)
if __name__=="__main__": main()
