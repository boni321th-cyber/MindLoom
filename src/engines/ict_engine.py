"""Unified ICT engine: exact number-system conversion and Boolean truth tables."""
from __future__ import annotations
from typing import Any
import ast
import itertools
import re
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _convert(p: dict[str, Any]) -> dict[str, Any]:
    raw, source, target = str(p.get("value", "")).strip(), str(p.get("source_base", "")).strip(), str(p.get("target_base", "")).strip()
    try:
        if not raw or len(raw) > 4096:
            raise ValueError
        a, b = int(source), int(target)
        if a not in (2, 8, 10, 16) or b not in (2, 8, 10, 16): raise ValueError
        digit_pattern = {2: r"[01]+", 8: r"[0-7]+", 10: r"[0-9]+", 16: r"[0-9a-fA-F]+"}[a]
        if re.fullmatch(digit_pattern, raw) is None: raise ValueError
        value = int(raw, a)
        if value < 0: raise ValueError
        digits = "0123456789ABCDEF"; n=value; out="0"
        if n:
            chars=[]
            while n: n, rem=divmod(n,b); chars.append(digits[rem])
            out="".join(reversed(chars))
        return {"ok": True, "decimal": value, "result": out, "source_base": a, "target_base": b}
    except (ValueError, TypeError):
        return {"ok": False, "error": "invalid_number_or_base", "supported_bases": [2,8,10,16]}

def _truth(p: dict[str, Any]) -> dict[str, Any]:
    op=str(p.get("operator","")).upper()
    if op not in ("AND","OR","NOT","XOR","NAND","NOR","XNOR"):
        return {"ok":False,"error":"unsupported_operator"}
    rows=[]
    for a in (0,1):
        for b in ((0,1) if op!="NOT" else (None,)):
            if op=="NOT": out=1-a
            elif op=="AND": out=a & b
            elif op=="OR": out=a | b
            elif op=="XOR": out=a ^ b
            elif op=="NAND": out=1-(a & b)
            elif op=="NOR": out=1-(a | b)
            else: out=1-(a ^ b)
            rows.append({"A":a, **({"B":b} if b is not None else {}), "Y":out})
    return {"ok":True,"operator":op,"rows":rows}
def _expression_truth(p: dict[str, Any]) -> dict[str, Any]:
    source = str(p.get("expression", "")).strip()
    if not source or len(source) > 160:
        return {"ok": False, "error": "invalid_boolean_expression"}
    translated = re.sub(r"\bAND\b", "&", source, flags=re.I)
    translated = re.sub(r"\bOR\b", "|", translated, flags=re.I)
    translated = re.sub(r"\bXOR\b", "^", translated, flags=re.I)
    translated = re.sub(r"\bNOT\b", "~", translated, flags=re.I)
    if re.fullmatch(r"[A-Za-z_&|~^()\s]+", translated) is None:
        return {"ok": False, "error": "unsupported_boolean_expression"}
    try:
        tree = ast.parse(translated, mode="eval")
    except SyntaxError:
        return {"ok": False, "error": "invalid_boolean_expression"}
    nodes = list(ast.walk(tree))
    if len(nodes) > 128:
        return {"ok": False, "error": "boolean_expression_too_complex"}
    variables = sorted({node.id.upper() for node in nodes if isinstance(node, ast.Name)})
    if not variables or len(variables) > 8 or any(not re.fullmatch(r"[A-Z]", name) for name in variables):
        return {"ok": False, "error": "expression_requires_one_to_eight_single_letter_variables"}
    def evaluate(node, values):
        if isinstance(node, ast.Expression):
            return evaluate(node.body, values)
        if isinstance(node, ast.Name):
            return values[node.id.upper()]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
            return not evaluate(node.operand, values)
        if isinstance(node, ast.BinOp) and type(node.op) in (ast.BitAnd, ast.BitOr, ast.BitXor):
            left, right = evaluate(node.left, values), evaluate(node.right, values)
            if isinstance(node.op, ast.BitAnd): return left and right
            if isinstance(node.op, ast.BitOr): return left or right
            return left != right
        raise ValueError("unsupported_boolean_expression")
    allowed_nodes = (ast.Expression, ast.Name, ast.UnaryOp, ast.Invert, ast.BinOp,
                     ast.BitAnd, ast.BitOr, ast.BitXor, ast.Load)
    if any(not isinstance(node, allowed_nodes) for node in nodes):
        return {"ok": False, "error": "unsupported_boolean_expression"}
    rows = []
    for bits in itertools.product((0, 1), repeat=len(variables)):
        assignment = dict(zip(variables, bits))
        try:
            output = int(bool(evaluate(tree, assignment)))
        except ValueError:
            return {"ok": False, "error": "unsupported_boolean_expression"}
        rows.append({**assignment, "Y": output})
    return {"ok": True, "variables": variables, "rows": rows,
            "row_count": len(rows), "expression": source}



def _base_arithmetic(p: dict[str, Any]) -> dict[str, Any]:
    """Perform exact integer arithmetic on values written in any supported base."""
    try:
        left_text, right_text = str(p["left"]).strip(), str(p["right"]).strip()
        source = int(p["source_base"])
        target = int(p.get("target_base", source))
        operator = str(p["operator"]).strip().upper()
        if source not in (2, 8, 10, 16) or target not in (2, 8, 10, 16):
            raise ValueError
        if not left_text or not right_text or max(len(left_text), len(right_text)) > 4096:
            raise ValueError
        pattern = {2: r"[+-]?[01]+", 8: r"[+-]?[0-7]+", 10: r"[+-]?[0-9]+", 16: r"[+-]?[0-9a-fA-F]+"}[source]
        if re.fullmatch(pattern, left_text) is None or re.fullmatch(pattern, right_text) is None:
            raise ValueError
        left, right = int(left_text, source), int(right_text, source)
        if operator == "ADD": result = left + right
        elif operator == "SUBTRACT": result = left - right
        elif operator == "MULTIPLY": result = left * right
        elif operator in ("DIVIDE", "MODULO"):
            if right == 0: return {"ok": False, "error": "division_by_zero"}
            quotient = abs(left) // abs(right) * (-1 if (left < 0) != (right < 0) else 1)
            remainder = left - quotient * right
            result = quotient if operator == "DIVIDE" else remainder
        elif operator == "AND": result = left & right
        elif operator == "OR": result = left | right
        elif operator == "XOR": result = left ^ right
        else: return {"ok": False, "error": "unsupported_arithmetic_operator"}
        digits = "0123456789ABCDEF"
        def encode(number: int) -> str:
            if number == 0: return "0"
            sign = "-" if number < 0 else ""
            number = abs(number)
            output = []
            while number:
                number, remainder = divmod(number, target)
                output.append(digits[remainder])
            return sign + "".join(reversed(output))
        return {"ok": True, "left_decimal": left, "right_decimal": right,
                "operator": operator, "result_decimal": result,
                "result": encode(result), "source_base": source, "target_base": target,
                "exact_integer_arithmetic": True}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "invalid_integer_or_base_arithmetic_input"}


class ICTEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("ict","ICT",version="0.2.0")
        self.declare_capability(CapabilitySpec("base_conversion","Convert binary/octal/decimal/hex",lambda:_convert,("value","source_base","target_base")))
        self.declare_capability(CapabilitySpec("truth_table","Generate Boolean logic truth table",lambda:_truth,("operator",)))
        self.declare_capability(CapabilitySpec("base_arithmetic", "Exact signed integer arithmetic across binary, octal, decimal and hexadecimal", lambda: _base_arithmetic, ("left", "right", "source_base", "operator"), version="1.0.0"))
        self.declare_capability(CapabilitySpec("boolean_expression_truth_table","Evaluate a Boolean expression for all variable combinations",lambda:_expression_truth,("expression",)))
def create_engine()->ICTEngine: return ICTEngine()
