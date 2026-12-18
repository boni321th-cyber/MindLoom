import re
import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations, implicit_multiplication_application, convert_xor)

_ALLOWED_WORDS = {"x", "sin", "cos", "tan", "sqrt", "exp", "log", "abs", "pi", "e"}
_TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)


def _clean(expression):
    if not isinstance(expression, str):
        return None
    s = expression
    s = s.replace("^", "**").replace("−", "-").replace("×", "*").replace("÷", "/").replace("X", "x")
    if "=" in s:
        s = s.split("=", 1)[1]
    s = s.strip()
    if not s or len(s) > 80:
        return None
    if re.search(r"[^0-9a-zA-Z+\-*/().\s]", s) or "__" in s:
        return None
    if any(w not in _ALLOWED_WORDS for w in re.findall(r"[a-zA-Z_]+", s)):
        return None
    if any(len(n) > 6 for n in re.findall(r"\d+", s)):
        return None
    if re.search(r"\*\*\s*-?\d+\s*\*\*", s):
        return None
    if len(re.findall(r"\)\s*\*\*", s)) > 2:
        return None
    for m in re.finditer(r"\*\*", s):
        if not re.match(r"\s*(\(\s*-?\d\s*\)|-?\d)(?![\d.])", s[m.end():]):
            return None
    return s


def _fmt(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def build_graph(expression, xmin=-5, xmax=5, n=240):
    """Validate with SymPy, sample with NumPy. Returns a plain dict or None."""
    expr_s = _clean(expression)
    if (expr_s is None or type(n) is not int or not 2 <= n <= 2000
            or isinstance(xmin, bool) or isinstance(xmax, bool)
            or not isinstance(xmin, (int, float))
            or not isinstance(xmax, (int, float))):
        return None
    try:
        xmin, xmax = float(xmin), float(xmax)
        if not (np.isfinite(xmin) and np.isfinite(xmax)):
            return None
        if not (xmin < xmax) or xmax - xmin > 200:
            xmin, xmax = -5.0, 5.0
        x = sp.Symbol("x", real=True)
        names = {"x": x, "pi": sp.pi, "e": sp.E, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
                 "sqrt": sp.sqrt, "exp": sp.exp, "log": sp.log, "abs": sp.Abs}
        expr = parse_expr(expr_s, local_dict=names, transformations=_TRANSFORMS)

        xs = np.linspace(xmin, xmax, n)
        ys = np.array(sp.lambdify(x, expr, "numpy")(xs), dtype=float)
        if ys.shape == ():
            ys = np.full_like(xs, float(ys))
        if not np.all(np.isfinite(ys)) or np.abs(ys).max() > 1e6:
            return None

        points = []
        if expr.is_polynomial(x):
            poly = sp.Poly(expr, x)
            if 1 <= poly.degree() <= 4:
                for r in sp.Poly(expr, x).nroots():
                    rv = complex(r)
                    if abs(rv.imag) < 1e-9 and xmin <= rv.real <= xmax:
                        points.append({"x": round(rv.real, 4), "y": 0.0, "label": "x = " + _fmt(rv.real), "kind": "root"})
            if poly.degree() == 2:
                a, b = poly.all_coeffs()[0], poly.all_coeffs()[1]
                vx = float(-b / (2 * a))
                vy = float(expr.subs(x, vx))
                if xmin <= vx <= xmax:
                    points.append({"x": round(vx, 4), "y": round(vy, 4),
                                   "label": "(" + _fmt(vx) + ", " + _fmt(vy) + ")", "kind": "vertex"})
        if xmin <= 0 <= xmax:
            y0 = float(expr.subs(x, 0))
            points.append({"x": 0.0, "y": round(y0, 4), "label": "(0, " + _fmt(y0) + ")", "kind": "intercept"})

        ymin, ymax = min(float(ys.min()), 0.0), max(float(ys.max()), 0.0)
        if ymax - ymin < 1e-6:
            ymin, ymax = ymin - 1, ymax + 1
        return {"xs": [round(float(v), 4) for v in xs], "ys": [round(float(v), 4) for v in ys],
                "xmin": xmin, "xmax": xmax, "ymin": ymin, "ymax": ymax,
                "points": points, "expr": expr_s}
    except Exception:
        return None
