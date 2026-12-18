"""Bounded symbolic equation solver for one-variable polynomial equations.

The parser accepts only arithmetic AST nodes and the symbol x. It never calls eval,
exec, or SymPy's string parser. Solutions are checked by substitution.
"""
from __future__ import annotations

import ast
import re
import sympy as sp


_X = sp.Symbol("x", real=True)
_BINOPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.Pow: lambda a, b: a ** b,
}
_MAX_LENGTH = 160
_MAX_DEGREE = 4
_MAX_ABS_NUMBER = 10**9


def _normalise(equation: str) -> str:
    value = str(equation or "").strip()
    value = value.replace("−", "-").replace("×", "*").replace("÷", "/").replace("X", "x")
    value = value.replace("²", "**2").replace("³", "**3")
    value = value.replace("^", "**")
    value = re.sub(r"(?<=\d)(?=x)|(?<=x)(?=\d)|(?<=\))(?=x)|(?<=x)(?=\()", "*", value)
    return value


def _node(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        if abs(node.value) > _MAX_ABS_NUMBER:
            raise ValueError("সংখ্যাটি অনুমোদিত সীমার বাইরে।")
        return sp.Rational(str(node.value))
    if isinstance(node, ast.Name) and node.id == "x":
        return _X
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _node(node.operand)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        left, right = _node(node.left), _node(node.right)
        if isinstance(node.op, ast.Div):
            # This executor promises polynomial equations. A variable denominator
            # changes the domain and can create excluded points that Poly/solve
            # would otherwise silently lose during rational simplification.
            if right.has(_X):
                raise ValueError("চলকযুক্ত হর সমর্থিত নয়; শুধু polynomial equation দিন।")
            if right == 0:
                raise ValueError("শূন্য দিয়ে ভাগ করা যাবে না।")
        if isinstance(node.op, ast.Pow):
            if right.is_Integer is not True or abs(int(right)) > _MAX_DEGREE:
                raise ValueError("ঘাত ০ থেকে ৪-এর মধ্যে পূর্ণসংখ্যা হতে হবে।")
            if left.has(_X) and int(right) < 0:
                raise ValueError("চলকযুক্ত ঋণাত্মক ঘাত সমর্থিত নয়।")
            if left.has(_X):
                left_degree = sp.Poly(left, _X).degree()
                if left_degree * int(right) > _MAX_DEGREE:
                    raise ValueError("সমীকরণের polynomial degree ৪-এর বেশি হতে পারবে না।")
        elif isinstance(node.op, ast.Mult) and left.has(_X) and right.has(_X):
            left_degree = sp.Poly(left, _X).degree()
            right_degree = sp.Poly(right, _X).degree()
            if left_degree + right_degree > _MAX_DEGREE:
                raise ValueError("সমীকরণের polynomial degree ৪-এর বেশি হতে পারবে না।")
        result = _BINOPS[type(node.op)](left, right)
        if isinstance(node.op, (ast.Add, ast.Sub)) and result.has(_X):
            if sp.Poly(result, _X).degree() > _MAX_DEGREE:
                raise ValueError("সমীকরণের polynomial degree ৪-এর বেশি হতে পারবে না।")
        return result
    raise ValueError("শুধু x এবং মৌলিক গাণিতিক অপারেটর ব্যবহার করা যাবে।")


class SymbolicMathExecutor:
    """Solve a single-variable polynomial equation of degree at most four."""

    def solve(self, equation: str) -> dict:
        if not isinstance(equation, str):
            return {"ok": False, "status": "invalid_input",
                    "error": "equation_must_be_text"}
        source = equation.strip()
        if not source or len(source) > _MAX_LENGTH or source.count("=") != 1:
            return {"ok": False, "status": "unsupported_equation", "error": "একটি সংক্ষিপ্ত সমীকরণ দিন, যেখানে একটি মাত্র '=' থাকবে।"}
        normalized = _normalise(source)
        if re.fullmatch(r"[0-9xX.+*/()=\-\s²³−×÷]+", normalized) is None:
            return {"ok": False, "status": "unsupported_characters", "error": "এই সমীকরণে অসমর্থিত চিহ্ন বা চলক আছে।"}
        left_text, right_text = (part.strip() for part in normalized.split("=", 1))
        try:
            left_tree = ast.parse(left_text, mode="eval")
            right_tree = ast.parse(right_text, mode="eval")
            if len(list(ast.walk(left_tree))) + len(list(ast.walk(right_tree))) > 128:
                raise ValueError("সমীকরণটি অতিরিক্ত জটিল।")
            left = _node(left_tree.body)
            right = _node(right_tree.body)
            polynomial = sp.Poly(sp.expand(left - right), _X)
            if polynomial.is_zero:
                return {"ok": False, "status": "identity", "error": "সমীকরণটি সব x-এর জন্য সত্য; নির্দিষ্ট root নেই।"}
            if polynomial.degree() < 1 or polynomial.degree() > _MAX_DEGREE:
                return {"ok": False, "status": "unsupported_degree", "error": "শুধু ১ থেকে ৪ ঘাতের polynomial সমর্থিত।"}
            roots = sp.solve(polynomial.as_expr(), _X)
            if len(roots) > _MAX_DEGREE:
                raise ValueError("সমাধানের সংখ্যা অনুমোদিত সীমার বাইরে।")
            verified = []
            for root in roots:
                if root.is_real is not True:
                    continue
                residual = sp.simplify((left - right).subs(_X, root))
                if residual != 0:
                    continue
                verified.append({
                    "exact": str(root),
                    "decimal": str(sp.N(root, 10)),
                })
            return {
                "ok": True,
                "status": "solved",
                "equation": source,
                "standard_form": str(polynomial.as_expr()) + " = 0",
                "degree": polynomial.degree(),
                "solutions": verified,
                "verification": "প্রতিটি বাস্তব সমাধান মূল সমীকরণে বসিয়ে শূন্য residual দিয়ে যাচাই করা হয়েছে।",
                "engine": "SymPy with restricted AST parser",
            }
        except (SyntaxError, TypeError, ValueError, ZeroDivisionError, OverflowError, RecursionError, sp.SympifyError, sp.PolynomialError) as exc:
            return {"ok": False, "status": "parse_or_solve_error", "error": str(exc)[:180]}
