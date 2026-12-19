"""Bounded first-order ODE initial-value solver using SciPy solve_ivp.

The right-hand side is parsed from a restricted AST and may use only t, y,
bounded arithmetic, selected elementary functions and constants.
"""
from __future__ import annotations

import ast
import math
import re

import sympy as sp


_MAX_CHARS = 240
_MAX_NODES = 96
_MAX_OPS = 300
_MAX_FUNCTION_EVALUATIONS = 20_000


class _EvaluationBudgetExceeded(RuntimeError):
    """Stop adaptive integration before pathological RHS evaluation growth."""

_T = sp.Symbol("t", real=True)
_Y = sp.Symbol("y", real=True)
_FUNCTIONS = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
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


def _rhs_expression(source: str) -> sp.Expr:
    if not isinstance(source, str):
        raise ValueError("rhs_must_be_text")
    value = source.strip().replace("^", "**").replace("×", "*").replace("÷", "/")
    if not value or len(value) > _MAX_CHARS:
        raise ValueError("rhs_length_invalid")
    if re.fullmatch(r"[0-9a-zA-Z_+*/().,\-\s*]+", value) is None:
        raise ValueError("rhs_contains_unsupported_characters")
    tree = ast.parse(value, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > _MAX_NODES:
        raise ValueError("rhs_too_complex")

    def build(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            number = float(node.value)
            if not math.isfinite(number) or abs(number) > 10**9:
                raise ValueError("rhs_numeric_literal_out_of_range")
            return sp.Rational(str(node.value))
        if isinstance(node, ast.Name):
            if node.id == "t":
                return _T
            if node.id == "y":
                return _Y
            if node.id in _CONSTANTS:
                return _CONSTANTS[node.id]
            raise ValueError("rhs_only_t_y_and_named_constants_supported")
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            result = build(node.operand)
            return result if isinstance(node.op, ast.UAdd) else -result
        if isinstance(node, ast.BinOp):
            left, right = build(node.left), build(node.right)
            if type(node.op) in _BINOPS:
                if isinstance(node.op, ast.Div) and right == 0:
                    raise ValueError("rhs_division_by_zero")
                result = _BINOPS[type(node.op)](left, right)
            elif isinstance(node.op, ast.Pow):
                if right.is_number is not True or abs(float(right)) > 8:
                    raise ValueError("rhs_power_must_be_bounded_constant")
                result = left ** right
            else:
                raise ValueError("rhs_operator_not_supported")
            if sp.count_ops(result) > _MAX_OPS:
                raise ValueError("rhs_symbolic_complexity_exceeded")
            return result
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            function = _FUNCTIONS.get(node.func.id)
            if function is None or len(node.args) != 1 or node.keywords:
                raise ValueError("rhs_function_not_supported")
            result = function(build(node.args[0]))
            if sp.count_ops(result) > _MAX_OPS:
                raise ValueError("rhs_symbolic_complexity_exceeded")
            return result
        raise ValueError("rhs_syntax_not_supported")

    expression = build(tree.body)
    return expression


class NumericalODEExecutor:
    """Solve a scalar first-order ODE dy/dt=f(t,y) with bounded resources."""

    def execute(self, payload: dict) -> dict:
        if not isinstance(payload, dict):
            return {"ok": False, "error": "payload_must_be_object"}
        expression_text = payload.get("rhs")
        method = payload.get("method", "RK45")
        if not isinstance(method, str) or method not in {"RK45", "DOP853", "Radau", "BDF", "LSODA"}:
            return {"ok": False, "error": "unsupported_solver_method"}
        values = [payload.get("t_start"), payload.get("t_end"), payload.get("initial_value")]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in values):
            return {"ok": False, "error": "finite_initial_value_and_time_span_required"}
        t_start, t_end, initial = (float(v) for v in values)
        if (not all(math.isfinite(v) for v in (t_start, t_end, initial))
                or abs(t_start) > 10**6 or abs(t_end) > 10**6
                or abs(initial) > 10**9 or t_start == t_end):
            return {"ok": False, "error": "initial_value_or_time_span_out_of_bounds"}
        samples = payload.get("sample_points", 50)
        if type(samples) is not int or not 2 <= samples <= 200:
            return {"ok": False, "error": "sample_points_must_be_integer_2_to_200"}
        try:
            import numpy as np
            from scipy import __version__ as scipy_version
            from scipy.integrate import solve_ivp
            expression = _rhs_expression(expression_text)
            function = sp.lambdify((_T, _Y), expression, modules=["math"])

            evaluations = 0

            def derivative(time, state):
                nonlocal evaluations
                evaluations += 1
                if evaluations > _MAX_FUNCTION_EVALUATIONS:
                    raise _EvaluationBudgetExceeded("ode_evaluation_budget_exceeded")
                value = float(function(float(time), float(state[0])))
                if not math.isfinite(value):
                    raise ValueError("ode_derivative_not_finite")
                return [value]

            times = np.linspace(t_start, t_end, samples, dtype=float)
            solution = solve_ivp(
                derivative, (t_start, t_end), [initial], method=method,
                t_eval=times, rtol=1e-8, atol=1e-10,
            )
            if (not solution.success or solution.y.shape != (1, samples)
                    or not np.isfinite(solution.t).all()
                    or not np.isfinite(solution.y).all()):
                return {"ok": False, "error": "ode_solver_failed_or_non_finite"}
            return {
                "ok": True,
                "equation": "dy/dt = " + sp.sstr(expression),
                "method": method,
                "time": [float(v) for v in solution.t],
                "value": [float(v) for v in solution.y[0]],
                "initial_value": initial,
                "t_start": t_start,
                "t_end": t_end,
                "sample_points": samples,
                "function_evaluations": int(solution.nfev),
                "evaluation_budget": _MAX_FUNCTION_EVALUATIONS,
                "solver_status": int(solution.status),
                "tool": "SciPy solve_ivp",
                "tool_version": scipy_version,
                "tolerances": {"relative": 1e-8, "absolute": 1e-10},
                "scope": "Numerical solution of a scalar first-order initial-value problem dy/dt=f(t,y); not a symbolic general solution.",
            }
        except ImportError:
            return {"ok": False, "error": "scipy_unavailable"}
        except _EvaluationBudgetExceeded:
            return {"ok": False, "error": "ode_evaluation_budget_exceeded"}
        except (SyntaxError, TypeError, ValueError, ArithmeticError, OverflowError, RecursionError, sp.SympifyError) as exc:
            return {"ok": False, "error": "ode_execution_failed", "detail": str(exc)[:160]}
