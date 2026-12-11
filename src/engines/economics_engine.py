"""Deterministic introductory-economics calculation engine."""
from __future__ import annotations
import math
import re
from typing import Any

_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _number(pattern: str, text: str):
    m = re.search(pattern, text, re.I)
    return float(m.group(1)) if m else None


class EconomicsEngine:
    VERSION = "1.0"

    def execute(self, question: str) -> dict[str, Any]:
        q = str(question or "").translate(_DIGITS).replace("−", "-")
        if not q.strip() or len(q) > 6000:
            return {"ok": False, "error": "Question must contain 1–6000 characters."}

        if any(word in q.lower() for word in ("break-even", "break even", "সমচ্ছেদ")):
            fixed = _number(r"(?:fixed\s+cost|স্থির\s+ব্যয়)\s*(?:is|=|:|of)?\s*([0-9]+(?:\.[0-9]+)?)", q)
            price = _number(r"(?:selling\s+price|price\s+per\s+unit|বিক্রয়\s+মূল্য)\s*(?:is|=|:|of)?\s*([0-9]+(?:\.[0-9]+)?)", q)
            variable = _number(r"(?:variable\s+cost\s+per\s+unit|variable\s+cost|পরিবর্তনশীল\s+ব্যয়)\s*(?:is|=|:|of)?\s*([0-9]+(?:\.[0-9]+)?)", q)
            if None in (fixed, price, variable):
                return {"ok": False, "error": "Break-even needs labelled fixed cost, selling price per unit and variable cost per unit."}
            contribution = price - variable
            if fixed < 0 or contribution <= 0:
                return {"ok": False, "error": "Fixed cost must be non-negative and price must exceed variable cost per unit."}
            units = fixed / contribution
            return {"ok": True, "engine": "economics", "version": self.VERSION,
                    "operation": "break_even_analysis",
                    "result": {"fixed_cost": fixed, "selling_price_per_unit": price,
                               "variable_cost_per_unit": variable, "contribution_per_unit": contribution,
                               "break_even_units_exact": units, "break_even_units_to_cover_cost": math.ceil(units)},
                    "steps": ["Contribution per unit = selling price − variable cost.",
                              f"Contribution = {price:g} − {variable:g} = {contribution:g}.",
                              f"Break-even output = fixed cost / contribution = {fixed:g} / {contribution:g} = {units:.10g} units.",
                              f"Whole units needed to cover all costs = {math.ceil(units)}."]}

        if "elasticity" in q.lower() or "স্থিতিস্থাপকতা" in q:
            p = re.search(r"price\s+(?:changes?\s+)?from\s+([0-9.]+)\s+to\s+([0-9.]+)", q, re.I)
            qty = re.search(r"(?:quantity\\s+demanded|quantity|demand)\\s+(?:changes?\\s+)?from\\s+([0-9.]+)\\s+to\\s+([0-9.]+)", q, re.I)
            if not p or not qty:
                return {"ok": False, "error": "Price elasticity requires labelled 'price from P1 to P2' and 'quantity demanded from Q1 to Q2'."}
            p1, p2 = map(float, p.groups())
            q1, q2 = map(float, qty.groups())
            if min(p1, p2, q1, q2) <= 0 or p1 == p2 or q1 == q2:
                return {"ok": False, "error": "All price and quantity values must be positive and each pair must change."}
            pct_q = (q2 - q1) / ((q1 + q2) / 2)
            pct_p = (p2 - p1) / ((p1 + p2) / 2)
            elasticity = pct_q / pct_p
            magnitude = abs(elasticity)
            label = "elastic" if magnitude > 1 else "inelastic" if magnitude < 1 else "unit elastic"
            return {"ok": True, "engine": "economics", "version": self.VERSION,
                    "operation": "price_elasticity_midpoint",
                    "result": {"price_initial": p1, "price_final": p2, "quantity_initial": q1,
                               "quantity_final": q2, "elasticity": elasticity,
                               "absolute_elasticity": magnitude, "classification": label},
                    "steps": ["Use the midpoint (arc elasticity) formula.",
                              f"%ΔQ = ({q2:g} − {q1:g}) / average({q1:g}, {q2:g}) = {pct_q:.8f}.",
                              f"%ΔP = ({p2:g} − {p1:g}) / average({p1:g}, {p2:g}) = {pct_p:.8f}.",
                              f"Ed = %ΔQ / %ΔP = {elasticity:.8f}; |Ed| indicates {label} demand."]}
        return {"ok": False, "error": "Supported tasks: labelled break-even analysis or midpoint price elasticity."}
