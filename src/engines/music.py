"""Rule-based Music theory engine with tempo and meter calculations."""
import re


def music_lesson(topic, level="beginner"):
    raw = (topic or "").strip()
    t = raw.lower()
    ascii_topic = raw.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    normalized = ascii_topic.lower()
    if not any(k in t for k in ("স্বর", "তাল", "ছন্দ", "সঙ্গীত", "সংগীত", "music", "rhythm", "note", "scale", "bpm")):
        return None
    bpm_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:bpm|বিপিএম)", normalized, re.I)
    meter_match = re.search(r"(\d+)\s*/\s*(\d+)", normalized)
    bpm = float(bpm_match.group(1)) if bpm_match else None
    meter = (int(meter_match.group(1)), int(meter_match.group(2))) if meter_match else None
    parts = [
        ("স্বর", "সুরের নির্দিষ্ট উচ্চতাকে স্বর বলা হয়; স্বরের বিন্যাসে সুরের কাঠামো তৈরি হয়।"),
        ("তাল", "সময়ের নিয়মিত মাত্রাবিন্যাস সংগীতে তাল তৈরি করে।"),
        ("লয়", "গানের গতি ধীর, মধ্য বা দ্রুত হতে পারে; একে লয়ের ধরন বলা হয়।"),
        ("ছন্দ", "ধ্বনি ও বিরতির নিয়মিত বিন্যাস সংগীতের ছন্দকে গঠন করে।"),
    ]
    steps = [{"say": h + " বুঝে নিই।", "text": h + "\n" + d} for h, d in parts]
    calculation = None
    if bpm and bpm > 0 and meter and 1 <= meter[0] <= 16 and meter[1] in (2, 4, 8, 16):
        beat_seconds = 60.0 / bpm
        bar_seconds = beat_seconds * meter[0]
        calculation = {"bpm": bpm, "meter": f"{meter[0]}/{meter[1]}",
                       "beat_seconds": round(beat_seconds, 4), "bar_seconds": round(bar_seconds, 4)}
        steps.append({"say": "Tempo ও মাত্রার হিসাব",
                      "text": f"Tempo = {bpm:g} BPM\nএক বিটের সময় = 60 ÷ {bpm:g} = {beat_seconds:.3f} সেকেন্ড\n{meter[0]}/{meter[1]} মিটারে প্রতি বারে {meter[0]} বিট; বারের সময় ≈ {bar_seconds:.3f} সেকেন্ড",
                      "note": "এটি সমান বিট-দৈর্ঘ্যের প্রাথমিক হিসাব।"})
    return {"title": "সংগীতের স্বর, তাল ও ছন্দ", "steps": steps,
            "_model": "TempoMeterEngine", "_level": level, "_calculation": calculation}
