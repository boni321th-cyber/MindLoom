from src.ai_engine import AIEngine
from src.engines.diagram_lesson import generate_spec

ai = AIEngine()
for t in ["কার্বন চক্র", "নাইট্রোজেন চক্র", "রক্ত সঞ্চালন", "খাদ্যশৃঙ্খল", "হজম প্রক্রিয়া"]:
    print("=" * 50, t)
    try:
        spec = generate_spec(t, "beginner", ai, use_cache=False)
        print("layout:", spec["layout"])
        print("nodes :", [n["label"] + " (" + n["icon"] + ")" for n in spec["nodes"]])
        print("edges :", [(e["from"], e["to"], e["label"], e["step"]) for e in spec["edges"]])
        for s in spec["steps"]:
            print(" ", s["step"], s["say"])
        print("সতর্কতা:", spec.get("warnings"))
    except Exception as ex:
        print("FAILED:", ex)
