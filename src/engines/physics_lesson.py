import math
import re
import pint

try:
    import pymunk
except Exception:
    pymunk = None

from src.engines.equation_lesson import _BN2EN, _bn_int

_UR = pint.UnitRegistry()
_KEYS = ("projectile", "প্রক্ষেপ", "ছোড়", "ছুড়", "ছুঁড়", "নিক্ষ", "throw", "তির্যক")


def _fmt(v, nd=2):
    return f"{float(v):.{nd}f}".rstrip("0").rstrip(".").replace("-", "−")


def _spk(v):
    s = f"{abs(float(v)):.2f}".rstrip("0").rstrip(".")
    if "." in s:
        ip, fp = s.split(".")
        out = _bn_int(int(ip)) + " দশমিক " + " ".join(_bn_int(int(ch)) for ch in fp)
    else:
        out = _bn_int(int(s))
    return ("মাইনাস " if float(v) < 0 else "") + out


def _parse(topic):
    s = str(topic or "").translate(_BN2EN).lower()
    if not any(k in s for k in _KEYS) or "ঢাল" in s or "incline" in s:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)\s*(km\s*/\s*h|কিমি\s*/\s*ঘ[ণন]্টা|m\s*/\s*s|মি\s*/\s*সে)", s)
    a = re.search(r"(\d+(?:\.\d+)?)\s*(°|ডিগ্রি|deg)", s)
    if not m or not a:
        return None
    val, theta = float(m.group(1)), float(a.group(1))
    kmh = m.group(2).startswith("km") or m.group(2).startswith("কিমি")
    gm = re.search(r"\bg\s*=\s*(\d+(?:\.\d+)?)", s)
    g = float(gm.group(1)) if gm else 9.8
    if not (0 < val <= 300 and 0 < theta < 90 and 1 <= g <= 30):
        return None
    return val, kmh, theta, g


def _simulate(ux, uy, g, T):
    if pymunk is not None:
        try:
            dt, sample = T / 5000.0, T / 100.0
            space = pymunk.Space()
            space.gravity = (0, -g)
            body = pymunk.Body(1, pymunk.moment_for_circle(1, 0, 0.1))
            body.position, body.velocity = (0, 0), (ux, uy)
            space.add(body, pymunk.Circle(body, 0.1))
            t, pts, prev, nxt = 0.0, [(0.0, 0.0)], (0.0, 0.0, 0.0), sample
            ymax, xa = 0.0, 0.0
            for _ in range(20000):
                space.step(dt)
                t += dt
                x, y = body.position.x, body.position.y
                if y > ymax:
                    ymax, xa = y, x
                if y < 0 and t > 10 * dt:
                    frac = prev[1] / (prev[1] - y)
                    xl = prev[0] + frac * (x - prev[0])
                    tl = prev[2] + frac * dt
                    pts.append((xl, 0.0))
                    return {"pts": pts, "T": tl, "H": ymax, "R": xl, "xa": xa}
                if t >= nxt:
                    pts.append((x, y))
                    nxt += sample
                prev = (x, y, t)
            return None
        except Exception:
            pass

    # Pure Python numerical integration fallback (when pymunk DLL is blocked by OS policy)
    dt, sample = T / 5000.0, T / 100.0
    x, y = 0.0, 0.0
    vx, vy = float(ux), float(uy)
    t, pts, prev, nxt = 0.0, [(0.0, 0.0)], (0.0, 0.0, 0.0), sample
    ymax, xa = 0.0, 0.0
    for _ in range(20000):
        vy -= g * dt
        x += vx * dt
        y += vy * dt
        t += dt
        if y > ymax:
            ymax, xa = y, x
        if y < 0 and t > 10 * dt:
            frac = prev[1] / (prev[1] - y)
            xl = prev[0] + frac * (x - prev[0])
            tl = prev[2] + frac * dt
            pts.append((xl, 0.0))
            return {"pts": pts, "T": tl, "H": ymax, "R": xl, "xa": xa}
        if t >= nxt:
            pts.append((x, y))
            nxt += sample
        prev = (x, y, t)
    return None


def physics_lesson(topic, level="beginner"):
    """Projectile motion. Numbers come from Pint (units) + formulas, checked against a Pymunk simulation."""
    parsed = _parse(topic)
    if parsed is None:
        return None
    try:
        val, kmh, theta, g = parsed
        lv = level if level in ("beginner", "intermediate", "advanced") else "beginner"

        def pick(bg, im, ad):
            return {"beginner": bg, "intermediate": im, "advanced": ad}[lv]

        u = (val * (_UR("kilometer/hour") if kmh else _UR("meter/second"))).to("meter/second")
        gq = g * _UR("meter/second**2")
        rad = math.radians(theta)
        ux, uy = u * math.cos(rad), u * math.sin(rad)
        t_up = (uy / gq).to("second")
        T = (2 * t_up).to("second")
        H = (uy ** 2 / (2 * gq)).to("meter")
        R = (ux * T).to("meter")
        um, uxm, uym = u.magnitude, ux.magnitude, uy.magnitude
        tup, Tm, Hm, Rm = t_up.magnitude, T.magnitude, H.magnitude, R.magnitude
        if Tm > 100:
            return None
        sim = _simulate(uxm, uym, g, Tm)
        if sim is None or abs(sim["R"] - Rm) / Rm > 0.02 or abs(sim["H"] - Hm) / Hm > 0.02:
            return None

        steps, written = [], []

        def add(say, lines, note="", reset=False):
            if reset:
                written.clear()
            steps.append({"say": say, "text": "\n".join(lines), "prev": "\n".join(written[-5:]),
                          "note": note, "graph": None, "hold": False})
            written.extend(lines)

        def gstep(say, spec, hold=False):
            steps.append({"say": say, "text": "প্রক্ষেপক গতি", "prev": "", "note": "", "graph": spec, "hold": hold})

        def spec(**kw):
            d = {"xs": [], "ys": [], "xmin": 0.0, "xmax": 1.0, "ymin": 0.0, "ymax": 1.0, "title": "",
                 "plotted": [], "newIdx": None, "curve": "none", "marksOld": [], "marksNew": [],
                 "explore": False, "equal": True}
            d.update(kw)
            return d

        def ulines(s):
            return [s] if lv != "advanced" else []

        uname = "km/h" if kmh else "m/s"
        spoken_u = _spk(val) + (" কিলোমিটার প্রতি ঘণ্টা" if kmh else " মিটার প্রতি সেকেন্ড")
        given = ["u = " + _fmt(val) + " " + uname, "θ = " + _fmt(theta) + "°", "g = " + _fmt(g) + " m/s²"]

        add(pick("এখন আমরা প্রক্ষেপক গতি শিখব। একটা বলকে ওপরের দিকে বাঁকা করে, মানে তির্যকভাবে ছুঁড়লে তাকে প্রক্ষেপক বলে। ধরো, বলটা " + spoken_u + " বেগে, অনুভূমিকের সঙ্গে " + _spk(theta) + " ডিগ্রি কোণে ছোড়া হলো। অভিকর্ষজ ত্বরণ " + _spk(g) + " মিটার প্রতি সেকেন্ড স্কয়ার। ছোড়ার পর শুধু অভিকর্ষ বল কাজ করে, বাতাসের বাধা আমরা ধরছি না। আমরা বের করব, বলটা কতক্ষণ বাতাসে থাকবে, সর্বোচ্চ কত উপরে উঠবে, আর কত দূরে পড়বে।",
                 "বলটা " + spoken_u + " বেগে, " + _spk(theta) + " ডিগ্রি কোণে ছোড়া হলো। অভিকর্ষজ ত্বরণ " + _spk(g) + ", বাতাসের বাধা ধরছি না। বের করব উড্ডয়ন কাল, সর্বোচ্চ উচ্চতা আর পাল্লা।",
                 "প্রক্ষেপকের বেগ " + spoken_u + ", নিক্ষেপ কোণ " + _spk(theta) + " ডিগ্রি, বাতাসের বাধাহীন। উড্ডয়ন কাল, সর্বোচ্চ উচ্চতা আর পাল্লা বের করব।"),
            ["প্রক্ষেপক গতি"] + given)

        if kmh:
            add(pick("হিসাবে সব মান এসআই এককে লাগে। তাই কিলোমিটার প্রতি ঘণ্টাকে মিটার প্রতি সেকেন্ডে বদলাই। এক কিলোমিটার মানে এক হাজার মিটার, আর এক ঘণ্টা মানে তিন হাজার ছয়শো সেকেন্ড। তাই " + _spk(val) + " কিলোমিটার প্রতি ঘণ্টা সমান " + _spk(um) + " মিটার প্রতি সেকেন্ড।",
                     "কিলোমিটার প্রতি ঘণ্টাকে মিটার প্রতি সেকেন্ডে বদলাই। " + _spk(val) + " কিলোমিটার প্রতি ঘণ্টা সমান " + _spk(um) + " মিটার প্রতি সেকেন্ড।",
                     "এসআই এককে রূপান্তর: " + _spk(um) + " মিটার প্রতি সেকেন্ড।"),
                [f"{_fmt(val)} km/h = {_fmt(um)} m/s"], "একক রূপান্তর")

        gstep(pick("এখন বেগকে দুই ভাগে ভাঙি, একটা আনুভূমিক, আরেকটা উল্লম্ব। কারণ অভিকর্ষ শুধু নিচের দিকে টানে, তাই দুই দিকের গতি আলাদা করে ভাবলে সহজ হয়। আনুভূমিক উপাংশ ইউ এক্স সমান ইউ কস থিটা, মান " + _spk(uxm) + " মিটার প্রতি সেকেন্ড। উল্লম্ব উপাংশ ইউ ওয়াই সমান ইউ সাইন থিটা, মান " + _spk(uym) + " মিটার প্রতি সেকেন্ড।",
                   "বেগকে ভাঙি। আনুভূমিক ইউ এক্স সমান ইউ কস থিটা, মান " + _spk(uxm) + "। উল্লম্ব ইউ ওয়াই সমান ইউ সাইন থিটা, মান " + _spk(uym) + "। অভিকর্ষ শুধু উল্লম্বে কাজ করে।",
                   "ইউ এক্স সমান " + _spk(uxm) + ", ইউ ওয়াই সমান " + _spk(uym) + " মিটার প্রতি সেকেন্ড।"),
              spec(xmin=0.0, xmax=float(uxm * 1.25), ymin=0.0, ymax=float(uym * 1.4),
                   notes=["ux = u cosθ = " + _fmt(uxm) + " m/s", "uy = u sinθ = " + _fmt(uym) + " m/s"],
                   arrows=[{"from": [0, 0], "to": [float(uxm), float(uym)], "color": "#d32f2f", "label": "u"},
                           {"from": [0, 0], "to": [float(uxm), 0], "color": "#1565c0", "label": "ux"},
                           {"from": [float(uxm), 0], "to": [float(uxm), float(uym)], "color": "#2e7d32", "label": "uy"}]))

        add(pick("এবার বলটা কতক্ষণ ওপরে উঠবে দেখি। ওপরে উঠতে উঠতে উল্লম্ব বেগ কমতে থাকে, প্রতি সেকেন্ডে " + _spk(g) + " মিটার প্রতি সেকেন্ড করে। সর্বোচ্চ বিন্দুতে উল্লম্ব বেগ শূন্য। তাই শূন্য সমান ইউ ওয়াই বিয়োগ জি টি। এখান থেকে টি সমান ইউ ওয়াই ভাগ জি, মান " + _spk(tup) + " সেকেন্ড। একক মিলিয়ে দেখি: মিটার প্রতি সেকেন্ড ভাগ মিটার প্রতি সেকেন্ড স্কয়ার সমান সেকেন্ড। একক ঠিক আছে।",
                 "সর্বোচ্চ বিন্দুতে উল্লম্ব বেগ শূন্য। শূন্য সমান ইউ ওয়াই বিয়োগ জি টি, তাই টি সমান ইউ ওয়াই ভাগ জি, মান " + _spk(tup) + " সেকেন্ড।",
                 "সর্বোচ্চ বিন্দুতে ভি ওয়াই শূন্য, তাই টি সমান ইউ ওয়াই ভাগ জি, প্রায় " + _spk(tup) + " সেকেন্ড।"),
            [f"ux = {_fmt(uxm)} m/s,  uy = {_fmt(uym)} m/s", "সর্বোচ্চ বিন্দুতে vy = 0", "0 = uy − g·t",
             f"t = uy / g = {_fmt(uym)} / {_fmt(g)} ≈ {_fmt(tup, 3)} s"] + ulines("একক: (m/s) ÷ (m/s²) = s ✓"),
            "সর্বোচ্চ বিন্দুর সময়", reset=True)

        add(pick("ওঠার সময় আর নামার সময় সমান, কারণ বলটা যে উচ্চতা থেকে ছোড়া হয়েছে, সেখানেই নামছে। তাই পুরো সময় টি বড় সমান দুই গুণ টি। মান " + _spk(Tm) + " সেকেন্ড।",
                 "ওঠা আর নামার সময় সমান। তাই পুরো সময় সমান দুই গুণ " + _spk(tup) + ", মানে " + _spk(Tm) + " সেকেন্ড।",
                 "উড্ডয়ন কাল দুই গুণ ওঠার সময়, প্রায় " + _spk(Tm) + " সেকেন্ড।"),
            ["উঠতে ও নামতে সময় সমান", f"T = 2t ≈ 2 × {_fmt(tup, 3)} ≈ {_fmt(Tm, 3)} s"], "উড্ডয়ন কাল")

        add(pick("এবার সর্বোচ্চ উচ্চতা। সর্বোচ্চ বিন্দুতে বেগ শূন্য, তাই ভি স্কয়ার সমান ইউ ওয়াই স্কয়ার বিয়োগ দুই জি এইচ থেকে এইচ সমান ইউ ওয়াই স্কয়ার ভাগ দুই জি। মান বসালে এইচ প্রায় " + _spk(Hm) + " মিটার। একক: মিটার প্রতি সেকেন্ডের বর্গ ভাগ মিটার প্রতি সেকেন্ড স্কয়ার সমান মিটার, ঠিক আছে।",
                 "সর্বোচ্চ উচ্চতা এইচ সমান ইউ ওয়াই স্কয়ার ভাগ দুই জি, মান প্রায় " + _spk(Hm) + " মিটার।",
                 "এইচ সমান ইউ ওয়াই স্কয়ার ভাগ দুই জি, প্রায় " + _spk(Hm) + " মিটার।"),
            ["v² = uy² − 2gH, সর্বোচ্চ বিন্দুতে v = 0", "H = uy² / 2g",
             f"H = {_fmt(uym)}² / (2 × {_fmt(g)}) ≈ {_fmt(Hm)} m"] + ulines("একক: (m/s)² ÷ (m/s²) = m ✓"),
            "সর্বোচ্চ উচ্চতা")

        add(pick("আর পাল্লা মানে বলটা আনুভূমিকভাবে কত দূরে পড়ল। আনুভূমিক দিকে কোনো বল নেই, তাই ইউ এক্স ধ্রুব থাকে। দূরত্ব সমান বেগ গুণ সময়। তাই পাল্লা সমান ইউ এক্স গুণ টি বড়, মান প্রায় " + _spk(Rm) + " মিটার।",
                 "আনুভূমিক বেগ ধ্রুব, তাই পাল্লা সমান ইউ এক্স গুণ টি বড়, মান প্রায় " + _spk(Rm) + " মিটার।",
                 "পাল্লা সমান ইউ এক্স গুণ টি বড়, প্রায় " + _spk(Rm) + " মিটার।"),
            ["আনুভূমিক দিকে বেগ ধ্রুব", "R = ux × T",
             f"R = {_fmt(uxm)} × {_fmt(Tm, 3)} ≈ {_fmt(Rm)} m"] + ulines("একক: (m/s) × s = m ✓"),
            "পাল্লা")

        pts = sim["pts"]
        gstep("এবার দেখি, বলটা সত্যিই এই পথে যায় কি না। কম্পিউটারে এই গতির সিমুলেশন চালিয়েছি। দেখো, বলটা কীভাবে উঠে নামছে। সর্বোচ্চ বিন্দু আর পড়ার জায়গা চিহ্নিত হলো।",
              spec(xs=[round(p[0], 4) for p in pts], ys=[round(p[1], 4) for p in pts],
                   xmin=0.0, xmax=float(sim["R"]), ymin=0.0, ymax=float(sim["H"]),
                   curve="draw", ball=True,
                   marksNew=[{"x": round(sim["xa"], 3), "y": round(sim["H"], 3), "label": "সর্বোচ্চ: " + _fmt(sim["H"]) + " m"},
                             {"x": round(sim["R"], 3), "y": 0.0, "label": "পাল্লা: " + _fmt(sim["R"]) + " m"}],
                   notes=["সিমুলেশন (Pymunk)", "সময় = " + _fmt(sim["T"], 3) + " s",
                          "সর্বোচ্চ উচ্চতা = " + _fmt(sim["H"]) + " m", "পাল্লা = " + _fmt(sim["R"]) + " m"]))

        pct = max(abs(sim["T"] - Tm) / Tm, abs(sim["H"] - Hm) / Hm, abs(sim["R"] - Rm) / Rm) * 100
        add(pick("এবার সূত্রের উত্তর আর সিমুলেশন মিলিয়ে দেখি। দুটোই প্রায় এক। পার্থক্য শতকরা " + _spk(pct) + " ভাগের মতো। কম্পিউটার সময়কে ছোট ছোট ধাপে ভেঙে হিসাব করে, তাই সামান্য ফারাক হয়। বাতাসের বাধাহীন এই ক্ষেত্রে সূত্রের উত্তরই নিখুঁত।",
                 "সূত্র আর সিমুলেশন প্রায় এক, পার্থক্য শতকরা " + _spk(pct) + " ভাগের মতো। সিমুলেশনের সংখ্যাগত ত্রুটির কারণে।",
                 "সূত্র ও সিমুলেশনের পার্থক্য শতকরা " + _spk(pct) + " ভাগ, সংখ্যাগত ত্রুটির কারণে।"),
            [f"সূত্র: T ≈ {_fmt(Tm, 3)} s, H ≈ {_fmt(Hm)} m, R ≈ {_fmt(Rm)} m",
             f"সিমুলেশন: T ≈ {_fmt(sim['T'], 3)} s, H ≈ {_fmt(sim['H'])} m, R ≈ {_fmt(sim['R'])} m",
             f"সর্বোচ্চ পার্থক্য ≈ {_fmt(pct)}%"], "সূত্র বনাম সিমুলেশন", reset=True)

        rmax = um * um / g
        gstep("এবার তুমি নিজে করো। স্লাইডার টেনে কোণ বদলাও, আর দেখো পাল্লা কীভাবে বদলায়। দেখবে, পঁয়তাল্লিশ ডিগ্রিতে পাল্লা সবচেয়ে বেশি। আর কোণ আর তার পূরক কোণে, যেমন ত্রিশ আর ষাট ডিগ্রিতে, পাল্লা সমান। দেখা হলে পরের ধাপে যাও।",
              spec(xmin=0.0, xmax=float(rmax * 1.05), ymin=0.0, ymax=float(um * um / (2 * g)),
                   proj={"u": float(um), "g": float(g), "theta": float(theta)},
                   notes=["৪৫° এ পাল্লা সর্বোচ্চ = " + _fmt(rmax) + " m", "θ আর (90° − θ) এ পাল্লা সমান"]),
              hold=True)

        return {"title": "প্রক্ষেপক গতি: " + ", ".join(given), "steps": steps,
                "_model": "Pint + Pymunk (কোড-ভিত্তিক)", "_level": lv}
    except Exception:
        return None
