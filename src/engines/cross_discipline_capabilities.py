"""Deterministic, bounded tools for eleven previously source-only disciplines.

These calculators validate supplied inputs. They do not supply curriculum facts,
professional advice, causal conclusions, or source verification.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from datetime import date
from typing import Any


def _number(value: Any, field: str, *, minimum: float | None = None,
            maximum: float | None = None, strict_minimum: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field}_must_be_numeric")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{field}_must_be_finite")
    if minimum is not None and (number <= minimum if strict_minimum else number < minimum):
        raise ValueError(f"{field}_out_of_range")
    if maximum is not None and number > maximum:
        raise ValueError(f"{field}_out_of_range")
    return number


def _text(value: Any, field: str, *, maximum: int = 240) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{field}_must_be_nonempty_text")
    return value.strip()


def _failure(exc: Exception) -> dict[str, Any]:
    return {"ok": False, "error": str(exc)[:120]}


def financial_ratios(p: dict[str, Any]) -> dict[str, Any]:
    try:
        names = ("current_assets", "current_liabilities", "total_liabilities",
                 "total_equity", "revenue", "cost_of_goods_sold",
                 "operating_income", "net_income")
        v = {name: _number(p[name], name, minimum=0) for name in names[:6]}
        v["operating_income"] = _number(p["operating_income"], "operating_income")
        v["net_income"] = _number(p["net_income"], "net_income")
        for name in ("current_liabilities", "total_equity", "revenue"):
            if v[name] <= 0:
                raise ValueError(f"{name}_must_be_positive")
        if v["cost_of_goods_sold"] > v["revenue"]:
            raise ValueError("cost_of_goods_sold_exceeds_revenue")
        return {"ok": True, "ratios": {
            "current_ratio": v["current_assets"] / v["current_liabilities"],
            "debt_to_equity": v["total_liabilities"] / v["total_equity"],
            "gross_margin": (v["revenue"] - v["cost_of_goods_sold"]) / v["revenue"],
            "operating_margin": v["operating_income"] / v["revenue"],
            "net_margin": v["net_income"] / v["revenue"],
        }, "definitions": {
            "current_ratio": "current assets / current liabilities",
            "debt_to_equity": "total liabilities / total equity",
            "gross_margin": "(revenue - cost of goods sold) / revenue",
            "operating_margin": "operating income / revenue",
            "net_margin": "net income / revenue",
        }, "limitations": "Accounting definitions, sector comparability, period alignment and valuation policies matter; ratios are not a credit or investment recommendation."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)


def color_contrast(p: dict[str, Any]) -> dict[str, Any]:
    def parse(value: Any, field: str) -> tuple[int, int, int]:
        value = _text(value, field, maximum=7)
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError(f"{field}_must_be_hex_rgb")
        return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))
    def luminance(rgb: tuple[int, int, int]) -> float:
        channels = [c / 255 for c in rgb]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                  for c in channels]
        return sum(a * b for a, b in zip(linear, (0.2126, 0.7152, 0.0722)))
    try:
        fg = luminance(parse(p["foreground"], "foreground"))
        bg = luminance(parse(p["background"], "background"))
        ratio = (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)
        return {"ok": True, "contrast_ratio": round(ratio, 4),
                "wcag_aa_normal_text": ratio >= 4.5,
                "wcag_aa_large_text": ratio >= 3.0,
                "wcag_aaa_normal_text": ratio >= 7.0,
                "standard": "WCAG relative luminance contrast ratio",
                "limitations": "Contrast alone does not establish overall accessibility; do not encode meaning by colour alone."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)


def break_even_analysis(p: dict[str, Any]) -> dict[str, Any]:
    try:
        fixed = _number(p["fixed_cost"], "fixed_cost", minimum=0)
        price = _number(p["price_per_unit"], "price_per_unit", minimum=0, strict_minimum=True)
        variable = _number(p["variable_cost_per_unit"], "variable_cost_per_unit", minimum=0)
        if price <= variable:
            raise ValueError("contribution_per_unit_must_be_positive")
        contribution = price - variable
        units_exact = fixed / contribution
        units = math.ceil(units_exact)
        revenue = units * price
        return {"ok": True, "contribution_per_unit": contribution,
                "contribution_margin_ratio": contribution / price,
                "break_even_units_exact": units_exact, "break_even_units_whole": units,
                "break_even_revenue_at_whole_units": revenue,
                "assumption": "Constant price and unit variable cost; one product; no capacity, tax, financing or demand constraint.",
                "limitations": "This is a simplified operating break-even model, not a forecast."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def unit_economics(p: dict[str, Any]) -> dict[str, Any]:
    try:
        spend = _number(p["acquisition_spend"], "acquisition_spend", minimum=0)
        customers = _number(p["new_customers"], "new_customers", minimum=0, strict_minimum=True)
        monthly_revenue = _number(p["monthly_revenue_per_customer"], "monthly_revenue_per_customer", minimum=0)
        monthly_variable = _number(p["monthly_variable_cost_per_customer"], "monthly_variable_cost_per_customer", minimum=0)
        churn = _number(p["monthly_customer_churn_rate"], "monthly_customer_churn_rate", minimum=0, maximum=1, strict_minimum=True)
        contribution = monthly_revenue - monthly_variable
        if contribution <= 0:
            raise ValueError("monthly_contribution_must_be_positive")
        cac = spend / customers
        simple_ltv = contribution / churn
        return {"ok": True, "customer_acquisition_cost": cac,
                "monthly_contribution_per_customer": contribution,
                "simple_steady_state_ltv": simple_ltv,
                "ltv_to_cac_ratio": simple_ltv / cac if cac > 0 else None,
                "payback_months": cac / contribution,
                "limitations": "Simplified constant-margin/geometric-churn model; excludes discounting, cohort variation, expansion, refunds, overhead and uncertainty. Not a valuation."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def axial_member_analysis(p: dict[str, Any]) -> dict[str, Any]:
    try:
        force = _number(p["axial_force_n"], "axial_force_n")
        area = _number(p["cross_section_area_mm2"], "cross_section_area_mm2", minimum=0, strict_minimum=True)
        length = _number(p["length_mm"], "length_mm", minimum=0)
        modulus = _number(p["youngs_modulus_gpa"], "youngs_modulus_gpa", minimum=0, strict_minimum=True)
        yield_strength = _number(p["yield_strength_mpa"], "yield_strength_mpa", minimum=0, strict_minimum=True)
        stress = force / area
        strain = stress / (modulus * 1000)
        extension = strain * length
        safety_factor = yield_strength / abs(stress) if stress else None
        if not all(math.isfinite(x) for x in (stress, strain, extension)):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "axial_stress_mpa": stress, "engineering_strain": strain,
                "axial_extension_mm": extension, "yield_safety_factor": safety_factor,
                "loading": "tension" if force > 0 else "compression" if force < 0 else "zero",
                "assumptions": ["Uniform prismatic member", "Linear elastic material",
                                "Small deformation", "Centric axial loading"],
                "limitations": "Does not assess buckling, fatigue, stress concentrations, joints, plasticity, fracture or code compliance; not a design approval."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def session_training_load(p: dict[str, Any]) -> dict[str, Any]:
    try:
        sessions = p["sessions"]
        if not isinstance(sessions, list) or not 1 <= len(sessions) <= 500:
            raise ValueError("sessions_must_be_list_of_1_to_500")
        total = 0.0
        rows = []
        for index, session in enumerate(sessions):
            if not isinstance(session, dict):
                raise ValueError("session_must_be_object")
            duration = _number(session.get("duration_minutes"), f"session_{index}_duration", minimum=0, strict_minimum=True, maximum=1440)
            rpe = _number(session.get("session_rpe"), f"session_{index}_rpe", minimum=0, maximum=10)
            load = duration * rpe
            total += load
            rows.append({"session": index + 1, "duration_minutes": duration,
                         "session_rpe": rpe, "load_arbitrary_units": load})
        if not math.isfinite(total):
            raise ValueError("total_load_not_finite")
        return {"ok": True, "session_count": len(rows),
                "total_session_load_arbitrary_units": total,
                "sessions": rows,
                "method": "session-RPE load = session duration in minutes × perceived exertion (0–10)",
                "limitations": "A monitoring summary only. It does not diagnose fitness, prescribe training, predict injury or account for individual medical conditions."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)


def chronology_audit(p: dict[str, Any]) -> dict[str, Any]:
    try:
        events = p["events"]
        if not isinstance(events, list) or not 1 <= len(events) <= 500:
            raise ValueError("events_must_be_list_of_1_to_500")
        rows = []
        for index, event in enumerate(events):
            if not isinstance(event, dict):
                raise ValueError("event_must_be_object")
            label = _text(event.get("label"), f"event_{index}_label", maximum=240)
            raw_date = _text(event.get("date"), f"event_{index}_date", maximum=10)
            if not re.fullmatch(r"\\d{4}-\\d{2}-\\d{2}", raw_date):
                raise ValueError("event_date_must_be_iso_yyyy_mm_dd")
            try:
                parsed = date.fromisoformat(raw_date)
            except ValueError as exc:
                raise ValueError("event_date_must_be_iso_yyyy_mm_dd") from exc
            source = _text(event.get("source"), f"event_{index}_source", maximum=500)
            rows.append({"label": label, "date": parsed.isoformat(), "source": source,
                         "_ordinal": index})
        ordered = sorted(rows, key=lambda row: (row["date"], row["_ordinal"]))
        duplicates = sorted({row["date"] for row in ordered
                             if sum(other["date"] == row["date"] for other in ordered) > 1})
        for row in ordered:
            row.pop("_ordinal")
        return {"ok": True, "events": ordered, "event_count": len(ordered),
                "duplicate_dates": duplicates,
                "limitations": "Sorts user-supplied dates and checks source fields only; it does not verify that events occurred or that cited sources are reliable."}
    except (KeyError, TypeError, ValueError) as exc:
        return _failure(exc)


def legal_citation_completeness(p: dict[str, Any]) -> dict[str, Any]:
    fields = ("jurisdiction", "court", "year", "case_name")
    optional = ("reporter", "volume", "page", "neutral_citation", "docket_number")
    try:
        result = {name: _text(p.get(name), name, maximum=240) for name in fields}
        year = result["year"]
        if not re.fullmatch(r"(?:1[5-9]\d{2}|20\d{2}|21\d{2})", year):
            raise ValueError("year_must_be_four_digit_plausible_year")
        for name in optional:
            value = p.get(name)
            if value is not None:
                result[name] = _text(value, name, maximum=240)
        identifiers = [name for name in ("reporter", "neutral_citation", "docket_number")
                       if result.get(name)]
        if not identifiers:
            raise ValueError("at_least_one_citation_identifier_required")
        return {"ok": True, "citation_record": result,
                "completeness": "minimum_fields_present",
                "limitations": "Checks supplied citation-field completeness only; it does not identify applicable law, verify the citation, assess precedent or provide legal advice. Requirements vary by jurisdiction and court."}
    except (KeyError, TypeError, ValueError) as exc:
        return _failure(exc)


def argument_structure(p: dict[str, Any]) -> dict[str, Any]:
    try:
        premises = p["premises"]
        if not isinstance(premises, list) or not 1 <= len(premises) <= 50:
            raise ValueError("premises_must_be_list_of_1_to_50")
        clean = [_text(value, f"premise_{i}", maximum=2000)
                 for i, value in enumerate(premises)]
        conclusion = _text(p["conclusion"], "conclusion", maximum=2000)
        link = _text(p["inferential_link"], "inferential_link", maximum=2000)
        return {"ok": True, "premises": clean, "conclusion": conclusion,
                "inferential_link": link, "premise_count": len(clean),
                "structure_complete": True,
                "limitations": "Checks only that an argument has stated premises, a conclusion and an explicit inferential link. It does not establish premise truth, validity, soundness or moral correctness."}
    except (KeyError, TypeError, ValueError) as exc:
        return _failure(exc)


def dhondt_seat_allocation(p: dict[str, Any]) -> dict[str, Any]:
    try:
        parties = p["parties"]
        seats = p["seats"]
        if not isinstance(parties, list) or not 1 <= len(parties) <= 100:
            raise ValueError("parties_must_be_list_of_1_to_100")
        if isinstance(seats, bool) or not isinstance(seats, int) or not 1 <= seats <= 10000:
            raise ValueError("seats_must_be_integer_1_to_10000")
        seen = set()
        rows = []
        for item in parties:
            if not isinstance(item, dict):
                raise ValueError("party_must_be_object")
            name = _text(item.get("name"), "party_name", maximum=120)
            if name in seen:
                raise ValueError("party_names_must_be_unique")
            seen.add(name)
            votes = _number(item.get("votes"), "votes", minimum=0)
            rows.append({"name": name, "votes": votes, "seats": 0})
        if not any(row["votes"] > 0 for row in rows):
            raise ValueError("at_least_one_party_must_have_votes")
        allocations = []
        for seat_no in range(1, seats + 1):
            winner = max(range(len(rows)),
                         key=lambda i: (rows[i]["votes"] / (rows[i]["seats"] + 1), -i))
            rows[winner]["seats"] += 1
            allocations.append({"seat": seat_no, "party": rows[winner]["name"],
                                "quotient": rows[winner]["votes"] / rows[winner]["seats"]})
        return {"ok": True, "method": "D'Hondt highest averages",
                "results": rows, "allocation_order": allocations,
                "tie_break": "Input order wins exact quotient ties.",
                "limitations": "Illustrative mathematical allocation only. Actual election laws may apply thresholds, district rules, alliances, rounding, reserved seats or other provisions."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def likert_scale_score(p: dict[str, Any]) -> dict[str, Any]:
    try:
        items = p["items"]
        minimum = p.get("minimum", 1)
        maximum = p.get("maximum", 5)
        if (isinstance(minimum, bool) or isinstance(maximum, bool)
            or not isinstance(minimum, int) or not isinstance(maximum, int)
            or minimum >= maximum or maximum - minimum > 20):
            raise ValueError("invalid_scale_bounds")
        if not isinstance(items, list) or not 1 <= len(items) <= 200:
            raise ValueError("items_must_be_list_of_1_to_200")
        scored = []
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                raise ValueError("item_must_be_object")
            label = _text(item.get("label"), f"item_{index}_label", maximum=160)
            response = item.get("response")
            if response is None:
                continue
            if isinstance(response, bool) or not isinstance(response, int) or not minimum <= response <= maximum:
                raise ValueError("response_outside_scale_bounds")
            reverse = item.get("reverse", False)
            if not isinstance(reverse, bool):
                raise ValueError("reverse_must_be_boolean")
            score = minimum + maximum - response if reverse else response
            scored.append({"label": label, "raw_response": response,
                           "reverse_scored": reverse, "score": score})
        if not scored:
            raise ValueError("at_least_one_nonmissing_response_required")
        total = sum(row["score"] for row in scored)
        return {"ok": True, "scored_items": scored, "answered_items": len(scored),
                "missing_items": len(items) - len(scored), "total_score": total,
                "mean_score": total / len(scored), "scale_minimum": minimum,
                "scale_maximum": maximum,
                "limitations": "Mechanical scoring only. This is not a validated psychological instrument, diagnosis, norm-referenced result or clinical interpretation."}
    except (KeyError, TypeError, ValueError) as exc:
        return _failure(exc)


def categorical_crosstab(p: dict[str, Any]) -> dict[str, Any]:
    try:
        records = p["records"]
        row_field = _text(p["row_field"], "row_field", maximum=80)
        column_field = _text(p["column_field"], "column_field", maximum=80)
        if row_field == column_field:
            raise ValueError("row_and_column_fields_must_differ")
        if not isinstance(records, list) or not 1 <= len(records) <= 10000:
            raise ValueError("records_must_be_list_of_1_to_10000")
        counts: dict[str, Counter] = defaultdict(Counter)
        row_totals: Counter = Counter()
        column_categories = set()
        for record in records:
            if not isinstance(record, dict):
                raise ValueError("record_must_be_object")
            row = _text(record.get(row_field), "row_category", maximum=120)
            col = _text(record.get(column_field), "column_category", maximum=120)
            counts[row][col] += 1
            row_totals[row] += 1
            column_categories.add(col)
        rows = []
        for row in sorted(counts):
            cells = {col: counts[row][col] for col in sorted(column_categories)}
            rows.append({"category": row, "count": row_totals[row], "cells": cells,
                         "row_percentages": {col: round(cells[col] / row_totals[row] * 100, 4)
                                             for col in sorted(column_categories)}})
        return {"ok": True, "row_field": row_field, "column_field": column_field,
                "total_records": len(records), "column_categories": sorted(column_categories),
                "rows": rows,
                "limitations": "Descriptive cross-tabulation only. Associations do not establish causation; sampling, missingness, weighting and confounders are not addressed."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)



def register_discipline_capabilities(engine: Any) -> None:
    """Register reviewed, deterministic input-driven tools for the eleven engines."""
    from src.engines.demand_driven_subject_engine import CapabilitySpec

    capabilities = {
        "accounting_finance": [
            ("financial_ratios", "Calculate liquidity, leverage and profitability ratios from supplied financial statements",
             financial_ratios, ("current_assets", "current_liabilities", "total_liabilities",
                                "total_equity", "revenue", "cost_of_goods_sold",
                                "operating_income", "net_income")),
        ],
        "arts_design": [
            ("color_contrast", "Calculate WCAG relative-luminance contrast for two supplied RGB colours",
             color_contrast, ("foreground", "background")),
        ],
        "business_management": [
            ("break_even_analysis", "Calculate unit contribution and single-product operating break-even",
             break_even_analysis, ("fixed_cost", "price_per_unit", "variable_cost_per_unit")),
            ("unit_economics", "Calculate simplified CAC, contribution, LTV and payback from supplied assumptions",
             unit_economics, ("acquisition_spend", "new_customers",
                              "monthly_revenue_per_customer",
                              "monthly_variable_cost_per_customer",
                              "monthly_customer_churn_rate")),
        ],
        "engineering": [
            ("axial_member_analysis", "Calculate linear-elastic axial stress, strain, extension and yield safety factor",
             axial_member_analysis, ("axial_force_n", "cross_section_area_mm2", "length_mm",
                                     "youngs_modulus_gpa", "yield_strength_mpa")),
        ],
        "health_sports_science": [
            ("session_training_load", "Summarize session-RPE training load from supplied duration and exertion",
             session_training_load, ("sessions",)),
        ],
        "history": [
            ("chronology_audit", "Sort supplied dated events and check source-field completeness",
             chronology_audit, ("events",)),
        ],
        "law": [
            ("legal_citation_completeness", "Check minimum fields in a user-supplied legal citation record",
             legal_citation_completeness, ("jurisdiction", "court", "year", "case_name")),
        ],
        "philosophy_ethics": [
            ("argument_structure", "Structure supplied premises, conclusion and inferential link without judging truth",
             argument_structure, ("premises", "conclusion", "inferential_link")),
        ],
        "political_science": [
            ("dhondt_seat_allocation", "Allocate seats using the D'Hondt highest-averages method",
             dhondt_seat_allocation, ("parties", "seats")),
        ],
        "psychology": [
            ("likert_scale_score", "Score supplied Likert responses with optional reverse-keyed items and missing values",
             likert_scale_score, ("items",)),
        ],
        "sociology_anthropology": [
            ("categorical_crosstab", "Build descriptive counts and row percentages for supplied categorical records",
             categorical_crosstab, ("records", "row_field", "column_field")),
        ],
    }
    for capability_id, description, handler, required_fields in capabilities.get(engine.subject_id, []):
        engine.declare_capability(CapabilitySpec(
            capability_id, description, lambda handler=handler: handler,
            required_fields=required_fields, version="1.0.0",
        ))
