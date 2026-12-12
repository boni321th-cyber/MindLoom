import math
import re

_BN_TO_EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_EN_TO_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _number(value):
    rendered = f"{value:.4f}".rstrip("0").rstrip(".")
    return rendered.translate(_EN_TO_BN)


def _parse(topic):
    text = str(topic or "").translate(_BN_TO_EN).replace(" ", "").upper()
    if len(text) > 240:
        return None
    demand = re.search(r"QD=([0-9]+(?:\.[0-9]+)?)-([0-9]+(?:\.[0-9]+)?)P", text)
    supply = re.search(r"QS=([0-9]+(?:\.[0-9]+)?)\+([0-9]+(?:\.[0-9]+)?)P", text)
    if not demand or not supply:
        return None
    a, b = float(demand.group(1)), float(demand.group(2))
    c, d = float(supply.group(1)), float(supply.group(2))
    if not all(math.isfinite(x) for x in (a,b,c,d)) or not (0 <= a <= 1_000_000 and 0 < b <= 100_000 and 0 <= c <= 1_000_000 and 0 < d <= 100_000):
        return None
    return a, b, c, d


def economics_lesson(topic, level="beginner"):
    """Solve a linear demand/supply equilibrium from explicit Qd=a-bP and Qs=c+dP curves."""
    parsed = _parse(topic)
    if parsed is None:
        return None
    a, b, c, d = parsed
    price = (a - c) / (b + d)
    quantity = a - b * price
    if price < 0 or quantity < 0 or not math.isfinite(price + quantity):
        return None
    lv = level if level in ("beginner", "intermediate", "advanced") else "beginner"
    demand = lambda p: a - b * p
    supply = lambda p: c + d * p
    max_price = max(price * 1.5, a / b * 0.75, 1.0)
    sample_prices = [max_price * i / 10 for i in range(11)]
    graph_data = {
        "x_label": "Price (P)",
        "y_label": "Quantity (Q)",
        "demand": [{"price": round(p, 6), "quantity": round(demand(p), 6)} for p in sample_prices],
        "supply": [{"price": round(p, 6), "quantity": round(supply(p), 6)} for p in sample_prices],
        "equilibrium": {"price": round(price, 6), "quantity": round(quantity, 6)},
    }
    formula = (
        f"সমতা বিন্দুতে Qd = Qs\n"
        f"{a:g} − {b:g}P = {c:g} + {d:g}P\n"
        f"P* = ({a:g} − {c:g}) ÷ ({b:g} + {d:g}) = {_number(price)}\n"
        f"Q* = {a:g} − {b:g} × {_number(price)} = {_number(quantity)}"
    )
    steps = [
        {"say": "চাহিদা রেখা সাধারণত দামের সঙ্গে বিপরীত এবং যোগান রেখা একই দিকে পরিবর্তিত হয়।", "text": "চাহিদা ও যোগান", "prev": "", "note": "ধারণা", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "প্রদত্ত চাহিদা ও যোগানের সমীকরণ লিখি।", "text": f"Qd = {a:g} − {b:g}P\nQs = {c:g} + {d:g}P", "prev": "চাহিদা ও যোগান", "note": "সমীকরণ", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "সমতা বিন্দুতে চাহিদার পরিমাণ ও যোগানের পরিমাণ সমান হয়। তাই দুটি সমীকরণ সমান করি।", "text": formula, "prev": "", "note": "সমতা নির্ণয়", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "এই দামে বাজারের চাহিদা ও যোগান সমান।", "text": f"সমতা মূল্য P* = {_number(price)}\nসমতা পরিমাণ Q* = {_number(quantity)}", "prev": formula, "note": "ফলাফল", "graph": None, "hold": False, "answers": None, "more": None},
    ]
    return {"title": "চাহিদা–যোগানের বাজার সমতা", "steps": steps, "_model": "Python linear equilibrium (deterministic)",
            "_level": lv, "_graph_data": graph_data}
