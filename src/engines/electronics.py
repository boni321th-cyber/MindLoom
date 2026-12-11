"""Rule-based Electronics engine with real Ohm's-law calculation support."""
import re


def _value(topic, symbol, unit_pattern):
    match = re.search(rf"\\b{symbol}\\s*=\\s*(\\d+(?:\\.\\d+)?)\\s*{unit_pattern}", topic, re.I)
    return float(match.group(1)) if match else None


def electronics_lesson(topic, level="beginner"):
    raw = (topic or "").strip()
    t = raw.lower()
    if not any(k in t for k in ("ওহম", "ohm", "বিদ্যুৎ", "current", "voltage", "resistance", "রোধ", "বর্তনী", "circuit", "v=", "i=", "r=")):
        return None

    voltage = _value(raw, "V", r"(?:V|ভোল্ট)?")
    current = _value(raw, "I", r"(?:A|amp(?:ere)?|অ্যাম্পিয়ার)?")
    resistance = _value(raw, "R", r"(?:ohm|Ω|ওহম)?")
    calculation = None
    if voltage is not None and resistance is not None and resistance > 0:
        current = voltage / resistance
        calculation = {"known": {"voltage_V": voltage, "resistance_ohm": resistance},
                       "unknown": "current_A", "result": current, "formula": "I = V / R"}
    elif voltage is not None and current is not None and current > 0:
        resistance = voltage / current
        calculation = {"known": {"voltage_V": voltage, "current_A": current},
                       "unknown": "resistance_ohm", "result": resistance, "formula": "R = V / I"}
    elif current is not None and resistance is not None:
        voltage = current * resistance
        calculation = {"known": {"current_A": current, "resistance_ohm": resistance},
                       "unknown": "voltage_V", "result": voltage, "formula": "V = I × R"}

    parts = [
        ("বর্তনী", "বিদ্যুৎ প্রবাহের জন্য বন্ধ পরিবাহী পথকে বৈদ্যুতিক বর্তনী বলে।"),
        ("ভোল্টেজ", "বিভব পার্থক্য চার্জকে চলার জন্য শক্তি প্রদান করে; একক ভোল্ট (V)।"),
        ("কারেন্ট", "প্রতি সেকেন্ডে প্রবাহিত বৈদ্যুতিক চার্জের পরিমাণকে তড়িৎ প্রবাহ বলে; একক অ্যাম্পিয়ার (A)।"),
        ("রোধ", "পরিবাহকের যে ধর্ম তড়িৎ প্রবাহে বাধা দেয় তাকে রোধ বলে; একক ওহম (Ω)।"),
        ("ওহমের সূত্র", "তাপমাত্রা অপরিবর্তিত থাকলে V = I × R।"),
    ]
    steps = [{"say": name, "text": detail, "note": ""} for name, detail in parts]
    if calculation:
        result = f"{calculation['result']:.4f}".rstrip("0").rstrip(".")
        steps.append({"say": "প্রদত্ত মান থেকে অজানা রাশি নির্ণয়",
                      "text": f"সূত্র: {calculation['formula']}\nপ্রাপ্ত ফল: {calculation['unknown']} = {result}",
                      "note": "এককসহ উত্তর যাচাই করো।"})
    else:
        steps.append({"say": "গণনা পরীক্ষা", "text": "যেমন V=12V এবং R=4Ω দিলে I=3A হবে। নির্দিষ্ট মান দিলে ইঞ্জিন অজানা রাশি গণনা করবে।", "note": ""})
    return {"title": "ওহমের সূত্র ও বৈদ্যুতিক বর্তনী", "steps": steps,
            "_model": "OhmsLawEngine", "_level": level, "_calculation": calculation}
