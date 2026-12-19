"""Bounded SymPy calculus operations with a non-evaluating AST expression parser.

Supports differentiation, indefinite integration, limits and Taylor series in one
real variable. This is a computational capability, not a proof assistant.
"""
from __future__ import annotations

import ast
import math
import re
import sympy as sp


_MAX_EXPRESSION_CHARS = 240
_MAX_AST_NODES = 96
_MAX_OPERATIONS = 500
_MAX_ORDER = 12
_X = sp.Symbol("x", real=True)
_FUNCTIONS = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "log": sp.log, "sqrt": sp.sqrt,
}
_CONSTANTS = {"pi": sp.pi, "E": sp.E}
_BINOPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
}


def _expression(source: str) -> sp.Expr:
    if not isinstance(source, str):
        raise ValueError("expression_must_be_text")
    value = source.strip().replace("^", "**").replace("×", "*").replace("÷", "/")
    if not value or len(value) > _MAX_EXPRESSION_CHARS:
        raise ValueError("invalid_expression_length")
    if re.fullmatch(r"[0-9a-zA-Z_+*/().,-\s*]+", value) is None:
        raise ValueError("unsupported_expression_characters")
    tree = ast.parse(value, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > _MAX_AST_NODES:
        raise ValueError("expression_too_complex")

    def build(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if not math.isfinite(float(node.value)) or abs(node.value) > 10**9:
                raise ValueError("numeric_literal_out_of_range")
            return sp.Rational(str(node.value))
        if isinstance(node, ast.Name):
            if node.id == "x":
                return _X
            if node.id in _CONSTANTS:
                return _CONSTANTS[node.id]
            raise ValueError("only_variable_x_and_named_constants_are_supported")
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            result = build(node.operand)
            return result if isinstance(node.op, ast.UAdd) else -result
        if isinstance(node, ast.BinOp):
            if type(node.op) in _BINOPS:
                left, right = build(node.left), build(node.right)
                if isinstance(node.op, ast.Div) and right == 0:
                    raise ValueError("division_by_zero")
                result = _BINOPS[type(node.op)](left, right)
            elif isinstance(node.op, ast.Pow):
                left, right = build(node.left), build(node.right)
                if right.is_number is not True or abs(float(right)) > 12:
                    raise ValueError("power_must_be_a_bounded_constant")
                result = left ** right
            else:
                raise ValueError("unsupported_binary_operator")
            if sp.count_ops(result) > _MAX_OPERATIONS:
                raise ValueError("symbolic_expression_too_complex")
            return result
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            function = _FUNCTIONS.get(node.func.id)
            if function is None or len(node.args) != 1 or node.keywords:
                raise ValueError("unsupported_function_call")
            result = function(build(node.args[0]))
            if sp.count_ops(result) > _MAX_OPERATIONS:
                raise ValueError("symbolic_expression_too_complex")
            return result
        raise ValueError("unsupported_expression_syntax")

    return build(tree.body)


class SymbolicCalculusExecutor:
    """Execute bounded single-variable calculus operations with SymPy."""

    def execute(self, payload: dict) -> dict:
        if not isinstance(payload, dict):
            return {"ok": False, "error": "payload_must_be_object"}
        operation = payload.get("operation")
        source = payload.get("expression")
        variable = payload.get("variable", "x")
        if not isinstance(operation, str) or operation not in {"differentiate", "integrate", "definite_integral", "limit", "series"}:
            return {"ok": False, "error": "unsupported_calculus_operation"}
        if not isinstance(source, str) or not isinstance(variable, str) or variable != "x":
            return {"ok": False, "error": "expression_and_supported_variable_x_required"}
        raw_order = payload.get("order", 1)
        if type(raw_order) is not int or not 1 <= raw_order <= _MAX_ORDER:
            return {"ok": False, "error": "order_must_be_an_integer_from_1_to_12"}
        point = payload.get("point", 0)
        if isinstance(point, bool) or not isinstance(point, (int, float)) or not math.isfinite(float(point)) or abs(float(point)) > 10**6:
            return {"ok": False, "error": "point_must_be_a_finite_bounded_number"}
        direction = payload.get("direction", "+-")
        lower = payload.get("lower_bound")
        upper = payload.get("upper_bound")
        if not isinstance(direction, str) or direction not in {"+-", "+", "-"}:
            return {"ok": False, "error": "invalid_limit_direction"}
        try:
            expression = _expression(source)
            if not expression.has(_X):
                return {"ok": False, "error": "expression_must_depend_on_x"}
            if operation == "differentiate":
                result = sp.diff(expression, _X, raw_order)
            elif operation == "integrate":
                result = sp.integrate(expression, _X)
                if result.has(sp.Integral):
                    return {"ok": False, "error": "integral_not_evaluated_in_supported_scope"}
            elif operation == "definite_integral":
                if (isinstance(lower, bool) or not isinstance(lower, (int, float))
                        or isinstance(upper, bool) or not isinstance(upper, (int, float))
                        or not math.isfinite(float(lower)) or not math.isfinite(float(upper))
                        or abs(float(lower)) > 10**6 or abs(float(upper)) > 10**6):
                    return {"ok": False, "error": "finite_bounded_integration_bounds_required"}
                from scipy import __version__ as scipy_version
                from scipy.integrate import quad
                numerical_function = sp.lambdify(_X, expression, modules=["math"])
                integral, estimated_error, details, *extra = quad(
                    numerical_function, float(lower), float(upper),
                    epsabs=1e-10, epsrel=1e-10, limit=200, full_output=1
                )
                if extra or not all(math.isfinite(float(v)) for v in (integral, estimated_error)):
                    return {"ok": False, "error": "numerical_integration_did_not_converge"}
                result = sp.Float(integral, 17)
            elif operation == "limit":
                result = sp.limit(expression, _X, sp.Rational(str(point)), dir=direction)
            else:
                result = sp.series(expression, _X, sp.Rational(str(point)), raw_order).removeO()
            if result.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or sp.count_ops(result) > _MAX_OPERATIONS:
                return {"ok": False, "error": "result_outside_supported_finite_scope"}
            return {
                "ok": True,
                "operation": operation,
                "expression": sp.sstr(expression),
                "variable": "x",
                "result": float(integral) if operation == "definite_integral" else sp.sstr(result),
                "order": raw_order,
                "point": float(point),
                "direction": direction if operation == "limit" else None,
                "method": "SymPy symbolic calculus",
                "scope": "Bounded single-variable symbolic differentiation, indefinite and definite integration, one-sided/two-sided limits and Taylor series.",
                **({
                    "lower_bound": float(lower),
                    "upper_bound": float(upper),
                    "estimated_error": float(estimated_error),
                    "function_evaluations": int(details.get("neval", 0)),
                    "method": "SciPy adaptive QUADPACK quadrature",
                    "tool": "SciPy",
                    "tool_version": scipy_version,
                } if operation == "definite_integral" else {}),
            }
        except (SyntaxError, TypeError, ValueError, ArithmeticError, RecursionError, OverflowError, sp.SympifyError, sp.PolynomialError) as exc:
            return {"ok": False, "error": "calculus_execution_failed", "detail": str(exc)[:160]}
