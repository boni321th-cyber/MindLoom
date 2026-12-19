"""Bounded exact linear-algebra operations using SymPy matrices.

Inputs are finite numeric matrices; no string expression parsing or eval is used.
"""
from __future__ import annotations

import math
from typing import Any

import sympy as sp


_MAX_DIMENSION = 6
_MAX_ABS_ENTRY = 10**9


def _matrix(raw: Any) -> sp.Matrix:
    if not isinstance(raw, list) or not 1 <= len(raw) <= _MAX_DIMENSION:
        raise ValueError("matrix_rows_must_be_between_1_and_6")
    if not all(isinstance(row, list) for row in raw):
        raise ValueError("matrix_must_be_a_list_of_rows")
    columns = len(raw[0])
    if not 1 <= columns <= _MAX_DIMENSION or any(len(row) != columns for row in raw):
        raise ValueError("matrix_must_be_nonempty_rectangular_and_at_most_6_by_6")
    values = []
    for row in raw:
        converted = []
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("matrix_entries_must_be_numeric")
            number = float(value)
            if not math.isfinite(number) or abs(number) > _MAX_ABS_ENTRY:
                raise ValueError("matrix_entries_must_be_finite_and_bounded")
            converted.append(sp.Rational(str(value)))
        values.append(converted)
    return sp.Matrix(values)


class LinearAlgebraExecutor:
    """Compute bounded determinant, rank, inverse, eigenvalues and linear systems."""

    def execute(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            return {"ok": False, "error": "payload_must_be_object"}
        operation = payload.get("operation")
        if operation not in {"determinant", "rank", "inverse", "eigenvalues", "solve"}:
            return {"ok": False, "error": "unsupported_linear_algebra_operation"}
        try:
            matrix = _matrix(payload.get("matrix"))
            if operation in {"determinant", "inverse", "eigenvalues", "solve"} and matrix.rows != matrix.cols:
                raise ValueError("operation_requires_square_matrix")
            if operation == "determinant":
                result: Any = str(matrix.det())
            elif operation == "rank":
                result = int(matrix.rank())
            elif operation == "inverse":
                if matrix.det() == 0:
                    raise ValueError("singular_matrix_has_no_inverse")
                result = [[str(value) for value in row] for row in matrix.inv().tolist()]
            elif operation == "eigenvalues":
                values = matrix.eigenvals()
                result = [
                    {"value": str(value), "multiplicity": int(multiplicity)}
                    for value, multiplicity in sorted(values.items(), key=lambda item: sp.default_sort_key(item[0]))
                ]
            else:
                raw_rhs = payload.get("rhs")
                if not isinstance(raw_rhs, list) or len(raw_rhs) != matrix.rows:
                    raise ValueError("rhs_must_match_matrix_row_count")
                rhs_values = []
                for value in raw_rhs:
                    if isinstance(value, bool) or not isinstance(value, (int, float)):
                        raise ValueError("rhs_entries_must_be_numeric")
                    number = float(value)
                    if not math.isfinite(number) or abs(number) > _MAX_ABS_ENTRY:
                        raise ValueError("rhs_entries_must_be_finite_and_bounded")
                    rhs_values.append(sp.Rational(str(value)))
                vector = sp.Matrix(rhs_values)
                if matrix.det() == 0:
                    raise ValueError("linear_system_requires_unique_solution")
                result = [str(value) for value in matrix.inv() * vector]
            return {
                "ok": True,
                "operation": operation,
                "matrix": [[str(value) for value in row] for row in matrix.tolist()],
                "result": result,
                "method": "SymPy exact matrix arithmetic",
                "scope": "Exact operations on numeric matrices up to 6 by 6; solve returns a unique solution only.",
            }
        except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError,
                RecursionError, sp.SympifyError, sp.PolynomialError) as exc:
            return {"ok": False, "error": str(exc)[:180]}
