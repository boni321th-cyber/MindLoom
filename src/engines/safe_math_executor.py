"""Safe numeric arithmetic executor.

Evaluates a deliberately small arithmetic AST. It never uses eval/exec and rejects
names, calls, attributes, indexing, and oversized exponentiation.
"""
from __future__ import annotations

import ast
import math
import operator


_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_MAX_EXPR_LENGTH = 160
_MAX_ABS_VALUE = 10**15


class SafeMathExecutor:
    def evaluate(self, expression: str) -> dict:
        expression = str(expression or "").strip()
        if not expression or len(expression) > _MAX_EXPR_LENGTH:
            return {"ok": False, "error": "Expression is empty or too long."}
        try:
            tree = ast.parse(expression, mode="eval")
            value = self._visit(tree.body)
            if not math.isfinite(float(value)) or abs(value) > _MAX_ABS_VALUE:
                raise ValueError("Result is outside the supported numeric range.")
            if isinstance(value, float) and value.is_integer():
                value = int(value)
            return {"ok": True, "expression": expression, "value": value}
        except (SyntaxError, ValueError, TypeError, ZeroDivisionError, OverflowError) as exc:
            return {"ok": False, "error": str(exc)[:180]}

    def _visit(self, node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if abs(node.value) > _MAX_ABS_VALUE:
                raise ValueError("Number is outside the supported range.")
            return node.value

        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
            return _UNARY[type(node.op)](self._visit(node.operand))

        if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
            left, right = self._visit(node.left), self._visit(node.right)
            if isinstance(node.op, ast.Pow) and (abs(right) > 12 or abs(left) > 10**6):
                raise ValueError("Exponentiation is outside the supported range.")
            result = _BINOPS[type(node.op)](left, right)
            if abs(result) > _MAX_ABS_VALUE:
                raise ValueError("Intermediate result is outside the supported range.")
            return result

        raise ValueError("Only numeric constants and basic arithmetic operators are allowed.")
