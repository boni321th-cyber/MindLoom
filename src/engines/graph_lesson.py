import math
import re
import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr
from src.engines.graph_spec import build_graph, _TRANSFORMS, _fmt

_X = sp.Symbol("x", real=True)
_NAMES = {"x": _X, "pi": sp.pi, "e": sp.E, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
          "sqrt": sp.sqrt, "exp": sp.exp, "log": sp.log, "abs": sp.Abs}
_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _bn(v):
    if abs(v - round(v)) < 1e-9:
        s = str(int(round(v)))
    else:
        s = f"{v:.2f}".rstrip("0").rstrip(".")
    neg = s.startswith("-")
    return ("মাইনাস " if neg else "") + s.lstrip("-").translate(_BN)


def _title(expr_s):
    t = expr_s.replace("**2", "²").replace("**3", "³").replace("**", "^")
    t = re.sub(r"(?<=\d)\*(?=x)", "", t).replace("*", "·")
    return "y = " + t


def _table_xs(xmin, xmax):
    ints = list(range(math.ceil(xmin), math.floor(xmax) + 1))
    if len(ints) > 6:
        ints = sorted(sorted(ints, key=lambda v: (abs(v), v))[:6])
    if len(ints) < 2:
        ints = [round(float(v), 1) for v in np.linspace(xmin, xmax, 4)]
    return ints


def _unique(points):
    seen, out = set(), []
    for p in points:
        k = round(p["x"], 3)
        if k not in seen:
            seen.add(k)
            out.append(p)
    return out


def graph_lesson_steps(expression, xmin=-5, xmax=5):
    """A function graph taught in stages. Numbers come from SymPy; wording comes from this code."""
    full = build_graph(expression, xmin, xmax)
    if full is None:
        return None
    try:
        expr = parse_expr(full["expr"], local_dict=_NAMES, transformations=_TRANSFORMS)
        base = {k: full[k] for k in ("xs", "ys", "xmin", "xmax", "ymin", "ymax")}
        base["title"] = _title(full["expr"])

        table = []
        for xv in _table_xs(full["xmin"], full["xmax"]):
            yv = float(expr.subs(_X, xv))
            if math.isfinite(yv):
                table.append((float(xv), yv))
        if len(table) < 2:
            return None

        roots = _unique([p for p in full["points"] if p.get("kind") == "root"])
        vertex = next((p for p in full["points"] if p.get("kind") == "vertex"), None)
        deg = sp.Poly(expr, _X).degree() if expr.is_polynomial(_X) else None

        def state(plotted, new=None, curve="none", old=None, newmarks=None, explore=False):
            return {**base, "plotted": list(plotted), "newIdx": new, "curve": curve,
                    "marksOld": old or [], "marksNew": newmarks or [], "explore": explore}

        def item(say, g, hold=False):
            return {"say": say, "text": base["title"], "graph": g, "hold": hold}

        steps = [item("এখন আমরা এই ফাংশনের গ্রাফ আঁকব। প্রথমে দুটি অক্ষ আঁকি। "
                      "আড়াআড়ি রেখাটা হলো এক্স অক্ষ, আর খাড়া রেখাটা হলো ওয়াই অক্ষ।", state([]))]

        plotted = []
        for k, (xv, yv) in enumerate(table):
            plotted.append({"x": xv, "y": yv, "label": "(" + _fmt(xv) + ", " + _fmt(yv) + ")"})
            if k == 0:
                say = ("ফাংশনে এক্স-এর জায়গায় " + _bn(xv) + " বসালে ওয়াই-এর মান হয় " + _bn(yv) +
                       "। অর্থাৎ বোর্ডের এই জায়গায় একটা বিন্দু বসবে। বিন্দুটা বসাই।")
            else:
                say = "এক্স সমান " + _bn(xv) + " হলে ওয়াই সমান " + _bn(yv) + "। এই বিন্দুটাও বসাই।"
            steps.append(item(say, state(plotted, new=k)))

        say = "এবার এই বিন্দুগুলো একটা মসৃণ রেখা দিয়ে জুড়ে দিই। খেয়াল করো, রেখাটা কীভাবে বাঁক নিচ্ছে।"
        if deg == 2:
            say += " এই বাঁকা আকৃতির রেখাকে বলে পরাবৃত্ত।"
        steps.append(item(say, state(plotted, curve="draw")))

        if roots:
            where = " আর ".join("এক্স সমান " + _bn(p["x"]) for p in roots)
            steps.append(item("দেখো, রেখাটা এক্স অক্ষকে " + where + " এ ছুঁয়েছে। "
                              "এই জায়গাগুলোতে ওয়াই-এর মান শূন্য। তাই এগুলোই সমীকরণের সমাধান।",
                              state(plotted, curve="full", newmarks=roots)))

        if vertex is not None:
            a = sp.Poly(expr, _X).all_coeffs()[0]
            word = "সবচেয়ে নিচের" if a > 0 else "সবচেয়ে উপরের"
            steps.append(item("রেখাটার " + word + " বিন্দু হলো এক্স সমান " + _bn(vertex["x"]) +
                              ", ওয়াই সমান " + _bn(vertex["y"]) + "। একে বলে শীর্ষবিন্দু।",
                              state(plotted, curve="full", old=roots, newmarks=[vertex])))

        old = roots + ([vertex] if vertex else [])
        steps.append(item("এবার তুমি নিজে চেষ্টা করো। লাল বিন্দুটা রেখার ওপর টেনে সরাও, "
                          "আর দেখো এক্স বদলালে ওয়াই কীভাবে বদলায়। দেখা হলে পরের ধাপে যাও।",
                          state(plotted, curve="full", old=old, explore=True), hold=True))
        return steps
    except Exception:
        return None
