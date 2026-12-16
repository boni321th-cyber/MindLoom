"""Bounded, non-executing Python source inspection for Computer Science learning.

This module parses source into an AST. It never imports or executes submitted code.
Its security indicators are review hints, not a proof that code is safe or unsafe.
"""
from __future__ import annotations

import ast
from typing import Any

MAX_SOURCE_CHARS = 100_000
MAX_AST_NODES = 20_000
MAX_REPORTED_FUNCTIONS = 200

_DANGEROUS_CALLS = {
    "eval": ("critical", "Dynamic expression evaluation can execute attacker-controlled input."),
    "exec": ("critical", "Dynamic statement execution can execute attacker-controlled input."),
    "compile": ("high", "Runtime compilation creates dynamically executable code."),
    "__import__": ("high", "Dynamic imports can bypass simple dependency review."),
    "os.system": ("critical", "Shell command execution is present."),
    "os.popen": ("critical", "Shell command execution is present."),
    "subprocess.run": ("high", "External process execution is present."),
    "subprocess.Popen": ("high", "External process execution is present."),
    "subprocess.call": ("high", "External process execution is present."),
    "subprocess.check_output": ("high", "External process execution is present."),
    "pickle.load": ("critical", "Deserializing untrusted pickle data can execute code."),
    "pickle.loads": ("critical", "Deserializing untrusted pickle data can execute code."),
    "marshal.loads": ("high", "Deserializing marshal data from untrusted sources is unsafe."),
    "yaml.load": ("high", "yaml.load may construct arbitrary Python objects without a safe loader."),
    "ctypes.CDLL": ("high", "Loading native libraries crosses the Python memory-safety boundary."),
    "ctypes.WinDLL": ("high", "Loading native libraries crosses the Python memory-safety boundary."),
    "socket.create_connection": ("medium", "Outbound network connections are present."),
    "socket.socket": ("medium", "Raw socket access is present."),
}

_DECISION_NODES = (
    ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp,
    ast.comprehension, ast.ExceptHandler,
)


def _dotted_name(node: ast.AST) -> str | None:
    parts: list[str] = []
    current = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if isinstance(current, ast.Name):
        parts.append(current.id)
        return ".".join(reversed(parts))
    return None


def _walk_with_depth(root: ast.AST) -> tuple[list[tuple[ast.AST, int]], int]:
    rows: list[tuple[ast.AST, int]] = []
    stack = [(root, 1)]
    maximum_depth = 0
    while stack:
        node, depth = stack.pop()
        rows.append((node, depth))
        if len(rows) > MAX_AST_NODES:
            raise OverflowError("source_ast_too_large")
        maximum_depth = max(maximum_depth, depth)
        for child in ast.iter_child_nodes(node):
            stack.append((child, depth + 1))
    return rows, maximum_depth


def _function_complexity(function: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    complexity = 1
    stack = list(function.body)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(node, _DECISION_NODES):
            complexity += 1
        elif isinstance(node, ast.BoolOp):
            complexity += max(0, len(node.values) - 1)
        stack.extend(ast.iter_child_nodes(node))
    return complexity


def analyze_python_source(payload: dict[str, Any]) -> dict[str, Any]:
    """Return deterministic syntax, structure, complexity and risk indicators."""
    source = payload.get("code")
    if not isinstance(source, str) or not source.strip():
        return {"ok": False, "error": "code_must_be_non_empty_text"}
    if len(source) > MAX_SOURCE_CHARS:
        return {"ok": False, "error": "source_too_large", "max_characters": MAX_SOURCE_CHARS}

    try:
        tree = ast.parse(source, filename="<submitted-source>", mode="exec", type_comments=True)
    except SyntaxError as exc:
        return {
            "ok": True,
            "valid_syntax": False,
            "syntax_error": {
                "message": (exc.msg or "invalid syntax")[:240],
                "line": exc.lineno,
                "column": exc.offset,
            },
            "analysis_scope": "Static AST parsing only; source was not executed.",
        }
    except (ValueError, MemoryError, RecursionError):
        return {"ok": False, "error": "source_could_not_be_parsed"}

    try:
        rows, maximum_depth = _walk_with_depth(tree)
    except OverflowError:
        return {"ok": False, "error": "source_ast_too_large", "max_ast_nodes": MAX_AST_NODES}
    except RecursionError:
        return {"ok": False, "error": "source_structure_too_deep"}

    imports: set[str] = set()
    functions: list[dict[str, Any]] = []
    classes: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    decision_points = 0
    for node, _depth in rows:
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if len(functions) < MAX_REPORTED_FUNCTIONS:
                args = node.args
                argument_count = (
                    len(args.posonlyargs) + len(args.args) + len(args.kwonlyargs)
                    + int(args.vararg is not None) + int(args.kwarg is not None)
                )
                functions.append({
                    "name": node.name,
                    "line": node.lineno,
                    "cyclomatic_complexity": _function_complexity(node),
                    "argument_count": argument_count,
                    "async": isinstance(node, ast.AsyncFunctionDef),
                })
        elif isinstance(node, ast.ClassDef):
            if len(classes) < MAX_REPORTED_FUNCTIONS:
                classes.append({"name": node.name, "line": node.lineno})
        if isinstance(node, _DECISION_NODES):
            decision_points += 1
        if isinstance(node, ast.Call):
            name = _dotted_name(node.func)
            if name in _DANGEROUS_CALLS:
                severity, message = _DANGEROUS_CALLS[name]
                findings.append({
                    "rule": "sensitive_api_call",
                    "severity": severity,
                    "api": name,
                    "line": getattr(node, "lineno", None),
                    "message": message,
                })

    source_lines = source.splitlines()
    return {
        "ok": True,
        "valid_syntax": True,
        "metrics": {
            "source_lines": len(source_lines),
            "non_empty_lines": sum(bool(line.strip()) for line in source_lines),
            "ast_node_count": len(rows),
            "maximum_ast_depth": maximum_depth,
            "import_count": len(imports),
            "function_count": sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n, _ in rows),
            "class_count": sum(isinstance(n, ast.ClassDef) for n, _ in rows),
            "decision_point_count": decision_points,
        },
        "imports": sorted(imports),
        "functions": functions,
        "functions_truncated": sum(
            isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n, _ in rows
        ) > MAX_REPORTED_FUNCTIONS,
        "classes": classes,
        "findings": findings,
        "risk_summary": {
            "finding_count": len(findings),
            "highest_severity": next(
                (level for level in ("critical", "high", "medium", "low")
                 if any(item["severity"] == level for item in findings)),
                "none",
            ),
        },
        "analysis_scope": (
            "Static AST inspection only. No imports, execution, network access or filesystem access "
            "were performed. Findings are review indicators, not a safety certification."
        ),
    }
