import math
import re
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr
from src.engines.graph_spec import _clean, _TRANSFORMS
from src.engines.graph_lesson import graph_lesson_steps
from src.engines.equation_lesson import _BN2EN

_X = sp.Symbol("x", real=True)
_NAMES = {"x": _X, "pi": sp.pi, "e": sp.E, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
          "sqrt": sp.sqrt, "exp": sp.exp, "log": sp.log, "abs": sp.Abs}


def graph_topic_lesson(topic, level="beginner"):
    """Topics like 'y = x^2 - 3x + 2' become a staged graph lesson without any AI."""
    s = str(topic or "").translate(_BN2EN).replace("²", "**2").replace("³", "**3")
    m = re.match(r"^\s*(?:y|f\s*\(\s*x\s*\))\s*=\s*(.+)$", s, flags=re.I)
    if not m:
        return None
    expr_s = _clean(m.group(1))
    if expr_s is None:
        return None
    try:
        expr = parse_expr(expr_s, local_dict=_NAMES, transformations=_TRANSFORMS)
        lo, hi = -6.0, 6.0
        if expr.is_polynomial(_X) and 1 <= sp.Poly(expr, _X).degree() <= 4:
            poly = sp.Poly(expr, _X)
            xs = [0.0]
            for r in poly.nroots():
                rv = complex(r)
                if abs(rv.imag) < 1e-9:
                    xs.append(rv.real)
            if poly.degree() == 2:
                co = poly.all_coeffs()
                xs.append(float(-co[1] / (2 * co[0])))
            lo, hi = min(xs) - 2, max(xs) + 2
        steps = graph_lesson_steps(expr_s, math.floor(lo), math.ceil(hi))
        if not steps:
            return None
        return {"title": "গ্রাফ আঁকা: " + steps[0]["text"], "steps": steps,
                "_model": "SymPy + JSXGraph (কোড-ভিত্তিক)", "_level": level}
    except Exception:
        return None
