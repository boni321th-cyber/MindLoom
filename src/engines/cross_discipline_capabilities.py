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
        # COGS may legitimately exceed revenue; that is a negative gross margin,
        # not malformed accounting data. Preserve the loss signal in the ratio.
        ratios = {
            "current_ratio": v["current_assets"] / v["current_liabilities"],
            "debt_to_equity": v["total_liabilities"] / v["total_equity"],
            "gross_margin": (v["revenue"] - v["cost_of_goods_sold"]) / v["revenue"],
            "operating_margin": v["operating_income"] / v["revenue"],
            "net_margin": v["net_income"] / v["revenue"],
        }
        if not all(math.isfinite(value) for value in ratios.values()):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "ratios": ratios, "definitions": {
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
                "wcag_aaa_large_text": ratio >= 4.5,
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
        margin_ratio = contribution / price
        if not all(math.isfinite(value) for value in (
                contribution, units_exact, revenue, margin_ratio)):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "contribution_per_unit": contribution,
                "contribution_margin_ratio": margin_ratio,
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
        if not customers.is_integer():
            raise ValueError("new_customers_must_be_integer")
        monthly_revenue = _number(p["monthly_revenue_per_customer"], "monthly_revenue_per_customer", minimum=0)
        monthly_variable = _number(p["monthly_variable_cost_per_customer"], "monthly_variable_cost_per_customer", minimum=0)
        churn = _number(p["monthly_customer_churn_rate"], "monthly_customer_churn_rate", minimum=0, maximum=1)
        contribution = monthly_revenue - monthly_variable
        if contribution <= 0:
            raise ValueError("monthly_contribution_must_be_positive")
        cac = spend / customers
        simple_ltv = contribution / churn if churn > 0 else None
        derived = [cac, contribution, cac / contribution]
        if simple_ltv is not None:
            derived.append(simple_ltv)
            if cac > 0:
                derived.append(simple_ltv / cac)
        if not all(math.isfinite(value) for value in derived):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "customer_acquisition_cost": cac,
                "monthly_contribution_per_customer": contribution,
                "simple_steady_state_ltv": simple_ltv,
                "ltv_to_cac_ratio": simple_ltv / cac if simple_ltv is not None and cac > 0 else None,
                "ltv_status": "finite_under_constant_churn_assumption" if churn > 0 else "unbounded_when_churn_is_zero",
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
        if (not all(math.isfinite(x) for x in (stress, strain, extension))
                or (safety_factor is not None and not math.isfinite(safety_factor))):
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
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw_date):
                raise ValueError("event_date_must_be_iso_yyyy_mm_dd")
            try:
                parsed = date.fromisoformat(raw_date)
            except ValueError as exc:
                raise ValueError("event_date_must_be_iso_yyyy_mm_dd") from exc
            source = _text(event.get("source"), f"event_{index}_source", maximum=500)
            rows.append({"label": label, "date": parsed.isoformat(), "source": source,
                         "_ordinal": index})
        ordered = sorted(rows, key=lambda row: (row["date"], row["_ordinal"]))
        date_counts = Counter(row["date"] for row in ordered)
        duplicates = sorted(day for day, count in date_counts.items() if count > 1)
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
            votes = item.get("votes")
            if isinstance(votes, bool) or not isinstance(votes, int) or votes < 0:
                raise ValueError("votes_must_be_nonnegative_integer")
            rows.append({"name": name, "votes": votes, "seats": 0})
        if not any(row["votes"] > 0 for row in rows):
            raise ValueError("at_least_one_party_must_have_votes")
        allocations = []
        for seat_no in range(1, seats + 1):
            winner = 0
            for candidate in range(1, len(rows)):
                # Compare exact rational quotients by cross multiplication.
                left = rows[candidate]["votes"] * (rows[winner]["seats"] + 1)
                right = rows[winner]["votes"] * (rows[candidate]["seats"] + 1)
                if left > right:
                    winner = candidate
            rows[winner]["seats"] += 1
            allocations.append({"seat": seat_no, "party": rows[winner]["name"],
                                "quotient": {"numerator": rows[winner]["votes"],
                                             "denominator": rows[winner]["seats"]}})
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
            ("straight_line_depreciation", "Calculate straight-line depreciation from supplied asset assumptions",
             straight_line_depreciation, ("asset_cost", "salvage_value", "useful_life_years")),
            ("cash_conversion_cycle", "Estimate cash conversion cycle from supplied average working-capital balances", cash_conversion_cycle, ("net_credit_sales", "cost_of_goods_sold", "average_receivables", "average_inventory", "average_payables")),
        ],
        "arts_design": [
            ("color_contrast", "Calculate WCAG relative-luminance contrast for two supplied RGB colours",
             color_contrast, ("foreground", "background")),
            ("hsl_color_harmony", "Generate complementary, analogous and triadic colours by HSL hue rotation",
             hsl_color_harmony, ("color",)),
            ("palette_contrast_audit", "Audit text colour palettes against one supplied background using WCAG contrast", palette_contrast_audit, ("foregrounds", "background")),
        ],
        "business_management": [
            ("break_even_analysis", "Calculate unit contribution and single-product operating break-even",
             break_even_analysis, ("fixed_cost", "price_per_unit", "variable_cost_per_unit")),
            ("unit_economics", "Calculate simplified CAC, contribution, LTV and payback from supplied assumptions",
             unit_economics, ("acquisition_spend", "new_customers",
                              "monthly_revenue_per_customer",
                              "monthly_variable_cost_per_customer",
                              "monthly_customer_churn_rate")),
            ("discounted_cash_flow", "Calculate NPV for supplied end-of-period cash flows and discount rate",
             discounted_cash_flow, ("initial_investment", "cash_flows", "discount_rate")),
            ("inventory_turnover", "Calculate inventory turnover and days inventory outstanding from supplied balances", inventory_turnover, ("cost_of_goods_sold", "opening_inventory", "closing_inventory")),
        ],
        "engineering": [
            ("axial_member_analysis", "Calculate linear-elastic axial stress, strain, extension and yield safety factor",
             axial_member_analysis, ("axial_force_n", "cross_section_area_mm2", "length_mm",
                                     "youngs_modulus_gpa", "yield_strength_mpa")),
            ("simply_supported_beam_center_load", "Calculate reactions, maximum moment and midspan deflection for a central point load",
             simply_supported_beam_center_load, ("point_load_n", "span_m", "youngs_modulus_gpa", "second_moment_mm4")),
            ("thermal_expansion", "Calculate one-dimensional linear thermal expansion from supplied material assumptions", thermal_expansion, ("original_length_m", "linear_expansion_per_c", "temperature_change_c")),
        ],
        "health_sports_science": [
            ("session_training_load", "Summarize session-RPE training load from supplied duration and exertion",
             session_training_load, ("sessions",)),
            ("weekly_training_load_summary", "Calculate seven-day training load, monotony and strain from supplied daily values",
             weekly_training_load_summary, ("daily_loads",)),
        ],
        "history": [
            ("chronology_audit", "Sort supplied dated events and check source-field completeness",
             chronology_audit, ("events",)),
            ("timeline_interval_analysis", "Calculate elapsed and inclusive calendar days between supplied timeline dates",
             timeline_interval_analysis, ("start_date", "end_date")),
        ],
        "law": [
            ("legal_citation_completeness", "Check minimum fields in a user-supplied legal citation record",
             legal_citation_completeness, ("jurisdiction", "court", "year", "case_name")),
            ("irac_structure_check", "Check the presence and word counts of user-supplied IRAC sections",
             irac_structure_check, ("issue", "rule", "application", "conclusion")),
        ],
        "philosophy_ethics": [
            ("argument_structure", "Structure supplied premises, conclusion and inferential link without judging truth",
             argument_structure, ("premises", "conclusion", "inferential_link")),
            ("propositional_truth_table", "Evaluate a bounded propositional logic expression without executing code",
             propositional_truth_table, ("expression",)),
            ("propositional_argument_validity", "Test formal propositional argument validity and return counterexamples", propositional_argument_validity, ("premises", "conclusion")),
        ],
        "political_science": [
            ("dhondt_seat_allocation", "Allocate seats using the D'Hondt highest-averages method",
             dhondt_seat_allocation, ("parties", "seats")),
            ("largest_remainder_allocation", "Allocate seats using Hamilton largest-remainder quotas",
             largest_remainder_allocation, ("parties", "seats")),
            ("voter_turnout", "Calculate turnout and valid-ballot percentages from supplied election counts", voter_turnout, ("eligible_voters", "ballots_cast")),
        ],
        "psychology": [
            ("likert_scale_score", "Score supplied Likert responses with optional reverse-keyed items and missing values",
             likert_scale_score, ("items",)),
            ("cronbach_alpha", "Calculate sample internal-consistency alpha from a complete respondent-by-item matrix",
             cronbach_alpha, ("responses",)),
            ("z_score_standardization", "Standardize supplied observations using their population mean and deviation", z_score_standardization, ("values",)),
        ],
        "sociology_anthropology": [
            ("categorical_crosstab", "Build descriptive counts and row percentages for supplied categorical records",
             categorical_crosstab, ("records", "row_field", "column_field")),
            ("shannon_diversity", "Calculate Shannon category entropy and effective category count from supplied counts",
             shannon_diversity, ("counts",)),
            ("gini_coefficient", "Calculate descriptive Gini coefficient for supplied nonnegative observations", gini_coefficient, ("values",)),
        ],
    }
    for capability_id, description, handler, required_fields in capabilities.get(engine.subject_id, []):
        engine.declare_capability(CapabilitySpec(
            capability_id, description, lambda handler=handler: handler,
            required_fields=required_fields, version="1.0.0",
        ))


def straight_line_depreciation(p: dict[str, Any]) -> dict[str, Any]:
    try:
        cost = _number(p["asset_cost"], "asset_cost", minimum=0)
        salvage = _number(p["salvage_value"], "salvage_value", minimum=0)
        life = _number(p["useful_life_years"], "useful_life_years", minimum=0, strict_minimum=True)
        if salvage > cost:
            raise ValueError("salvage_value_exceeds_asset_cost")
        annual = (cost - salvage) / life
        if not math.isfinite(annual):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "depreciable_amount": cost - salvage,
                "annual_depreciation": annual, "monthly_depreciation": annual / 12,
                "method": "straight-line",
                "limitations": "Assumes a constant useful life and residual value; excludes partial-year conventions, impairment, revaluation, tax rules and component accounting. Not accounting or tax advice."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def discounted_cash_flow(p: dict[str, Any]) -> dict[str, Any]:
    try:
        initial = _number(p["initial_investment"], "initial_investment", minimum=0)
        rate = _number(p["discount_rate"], "discount_rate", minimum=0, maximum=5)
        flows = p["cash_flows"]
        if not isinstance(flows, list) or not 1 <= len(flows) <= 200:
            raise ValueError("cash_flows_must_be_list_of_1_to_200")
        values = [_number(value, f"cash_flow_{i}") for i, value in enumerate(flows)]
        discounted = [value / ((1 + rate) ** (i + 1)) for i, value in enumerate(values)]
        # fsum reduces cancellation error when positive and negative future
        # cash flows have very different magnitudes.
        npv = math.fsum([-initial, *discounted])
        if not math.isfinite(npv) or not all(math.isfinite(value) for value in discounted):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "net_present_value": npv,
                "present_value_by_period": discounted,
                "decision_rule": "Positive NPV is positive under the supplied cash-flow and discount-rate assumptions; it is not a standalone investment recommendation.",
                "limitations": "Assumes end-of-period cash flows and a constant discount rate; excludes risk modelling, taxes, inflation consistency, financing structure and forecast uncertainty."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def hsl_color_harmony(p: dict[str, Any]) -> dict[str, Any]:
    try:
        raw = _text(p["color"], "color", maximum=7)
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", raw):
            raise ValueError("color_must_be_hex_rgb")
        r, g, b = (int(raw[i:i + 2], 16) / 255 for i in (1, 3, 5))
        high, low = max(r, g, b), min(r, g, b)
        light = (high + low) / 2
        if high == low:
            hue, saturation = 0.0, 0.0
        else:
            delta = high - low
            saturation = delta / (1 - abs(2 * light - 1))
            if high == r:
                hue = ((g - b) / delta) % 6
            elif high == g:
                hue = (b - r) / delta + 2
            else:
                hue = (r - g) / delta + 4
            hue *= 60
        def to_hex(h: float) -> str:
            c = (1 - abs(2 * light - 1)) * saturation
            x = c * (1 - abs((h / 60) % 2 - 1))
            m = light - c / 2
            sector = int(h // 60) % 6
            parts = [(c, x, 0), (x, c, 0), (0, c, x),
                     (0, x, c), (x, 0, c), (c, 0, x)][sector]
            return "#" + "".join(f"{round((v + m) * 255):02X}" for v in parts)
        return {"ok": True, "input": raw.upper(),
                "hsl": {"hue_degrees": round(hue, 4),
                        "saturation_percent": round(saturation * 100, 4),
                        "lightness_percent": round(light * 100, 4)},
                "harmonies": {
                    "complementary": [to_hex((hue + 180) % 360)],
                    "analogous": [to_hex((hue - 30) % 360), to_hex((hue + 30) % 360)],
                    "triadic": [to_hex((hue + 120) % 360), to_hex((hue + 240) % 360)],
                },
                "limitations": "Mathematical HSL hue rotations only; palette suitability, contrast, cultural meaning and accessibility require separate evaluation."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)


def simply_supported_beam_center_load(p: dict[str, Any]) -> dict[str, Any]:
    try:
        force = _number(p["point_load_n"], "point_load_n", minimum=0)
        span = _number(p["span_m"], "span_m", minimum=0, strict_minimum=True)
        modulus = _number(p["youngs_modulus_gpa"], "youngs_modulus_gpa", minimum=0, strict_minimum=True)
        inertia = _number(p["second_moment_mm4"], "second_moment_mm4", minimum=0, strict_minimum=True)
        # Convert E from GPa to N/mm²; span to mm; I already mm^4.
        span_mm = span * 1000
        modulus_n_mm2 = modulus * 1000
        reaction = force / 2
        moment_n_mm = force * span_mm / 4
        deflection_mm = force * span_mm ** 3 / (48 * modulus_n_mm2 * inertia)
        stress_proxy = None
        values = (span_mm, modulus_n_mm2, reaction, moment_n_mm, deflection_mm)
        if not all(math.isfinite(value) for value in values):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "support_reaction_each_n": reaction,
                "maximum_bending_moment_n_m": moment_n_mm / 1000,
                "maximum_midspan_deflection_mm": deflection_mm,
                "model": "simply supported prismatic Euler-Bernoulli beam with a central point load",
                "limitations": "Requires linear-elastic small-deflection assumptions and supplied second moment of area. Does not calculate bending stress without section modulus; excludes shear deformation, stability, fatigue, connections, load combinations and design codes. Not design approval."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def propositional_truth_table(p: dict[str, Any]) -> dict[str, Any]:
    try:
        expression = _text(p["expression"], "expression", maximum=500)
        tokens = re.findall(r"\s*(<->|->|\bAND\b|\bOR\b|\bNOT\b|\bXOR\b|[A-Z]|\(|\))", expression.upper())
        if "".join(tokens).replace(" ", "") != re.sub(r"\s+", "", expression.upper()):
            raise ValueError("unsupported_token_in_expression")
        variables = sorted({token for token in tokens if re.fullmatch(r"[A-Z]", token)})
        if not variables or len(variables) > 8:
            raise ValueError("expression_requires_1_to_8_variables")
        # Recursive-descent parser builds a tiny AST; never evaluates Python.
        position = 0
        def parse_atom():
            nonlocal position
            if position >= len(tokens):
                raise ValueError("unexpected_end_of_expression")
            token = tokens[position]
            if token == "NOT":
                position += 1
                return ("not", parse_atom())
            if token == "(":
                position += 1
                node = parse_iff()
                if position >= len(tokens) or tokens[position] != ")":
                    raise ValueError("unclosed_parenthesis")
                position += 1
                return node
            if re.fullmatch(r"[A-Z]", token):
                position += 1
                return ("var", token)
            raise ValueError("expected_variable_or_parenthesis")
        def parse_and():
            nonlocal position
            node = parse_atom()
            while position < len(tokens) and tokens[position] == "AND":
                position += 1
                node = ("and", node, parse_atom())
            return node
        def parse_xor():
            nonlocal position
            node = parse_and()
            while position < len(tokens) and tokens[position] == "XOR":
                position += 1
                node = ("xor", node, parse_and())
            return node
        def parse_or():
            nonlocal position
            node = parse_xor()
            while position < len(tokens) and tokens[position] == "OR":
                position += 1
                node = ("or", node, parse_xor())
            return node
        def parse_imp():
            nonlocal position
            node = parse_or()
            if position < len(tokens) and tokens[position] == "->":
                position += 1
                node = ("imp", node, parse_imp())
            return node
        def parse_iff():
            nonlocal position
            node = parse_imp()
            while position < len(tokens) and tokens[position] == "<->":
                position += 1
                node = ("iff", node, parse_imp())
            return node
        ast = parse_iff()
        if position != len(tokens):
            raise ValueError("unexpected_operator_or_token")
        def evaluate(node, env):
            op = node[0]
            if op == "var": return env[node[1]]
            if op == "not": return not evaluate(node[1], env)
            left, right = evaluate(node[1], env), evaluate(node[2], env)
            if op == "and": return left and right
            if op == "or": return left or right
            if op == "xor": return left != right
            if op == "imp": return (not left) or right
            return left == right
        rows = []
        for mask in range(1 << len(variables)):
            env = {name: bool((mask >> (len(variables) - index - 1)) & 1)
                   for index, name in enumerate(variables)}
            rows.append({**env, "result": evaluate(ast, env)})
        outcomes = [row["result"] for row in rows]
        return {"ok": True, "variables": variables, "rows": rows,
                "classification": "tautology" if all(outcomes) else
                                  "contradiction" if not any(outcomes) else "contingency",
                "limitations": "Truth-functional propositional logic only; no predicate logic, modal logic, natural-language interpretation or proof of real-world premise truth."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)


def largest_remainder_allocation(p: dict[str, Any]) -> dict[str, Any]:
    try:
        parties = p["parties"]
        seats = p["seats"]
        if not isinstance(parties, list) or not 1 <= len(parties) <= 100:
            raise ValueError("parties_must_be_list_of_1_to_100")
        if isinstance(seats, bool) or not isinstance(seats, int) or not 1 <= seats <= 10000:
            raise ValueError("seats_must_be_integer_1_to_10000")
        names, votes = set(), []
        for item in parties:
            if not isinstance(item, dict):
                raise ValueError("party_must_be_object")
            name = _text(item.get("name"), "party_name", maximum=120)
            if name in names:
                raise ValueError("party_names_must_be_unique")
            names.add(name)
            raw_votes = item.get("votes")
            if isinstance(raw_votes, bool) or not isinstance(raw_votes, int) or raw_votes < 0:
                raise ValueError("votes_must_be_nonnegative_integer")
            votes.append((name, raw_votes))
        total = sum(value for _, value in votes)
        if total <= 0:
            raise ValueError("total_votes_must_be_positive")
        quotas = [(name, value, divmod(value * seats, total)) for name, value in votes]
        allocations = [{"name": name, "votes": value, "seats": quotient,
                        "remainder_numerator": remainder,
                        "remainder_denominator": total}
                       for name, value, (quotient, remainder) in quotas]
        remaining = seats - sum(row["seats"] for row in allocations)
        order = sorted(range(len(allocations)),
                       key=lambda i: (-allocations[i]["remainder_numerator"], i))
        for index in order[:remaining]:
            allocations[index]["seats"] += 1
        return {"ok": True, "method": "Hamilton largest remainder",
                "total_votes": total, "results": allocations,
                "limitations": "Illustrative quota allocation only. Legal thresholds, district magnitude, alliances, rounding and jurisdiction-specific election rules are not applied."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)


def cronbach_alpha(p: dict[str, Any]) -> dict[str, Any]:
    try:
        matrix = p["responses"]
        if not isinstance(matrix, list) or not 2 <= len(matrix) <= 10000:
            raise ValueError("responses_must_have_2_to_10000_rows")
        width = None
        clean_rows = []
        for row in matrix:
            if not isinstance(row, list) or not 2 <= len(row) <= 200:
                raise ValueError("each_response_row_must_have_2_to_200_items")
            if width is None:
                width = len(row)
            if len(row) != width:
                raise ValueError("response_matrix_must_be_rectangular")
            clean_rows.append([_number(value, "response") for value in row])

        # Normalize before summation/variance: raw squares of finite values can
        # overflow, and raw sums can overflow even when their mean is finite.
        scale = max(abs(value) for row in clean_rows for value in row)
        if scale == 0:
            raise ValueError("total_score_variance_must_be_positive")
        normalized = [[value / scale for value in row] for row in clean_rows]

        def sample_variance(values):
            mean = math.fsum(values) / len(values)
            return math.fsum((value - mean) ** 2 for value in values) / (len(values) - 1)

        total_scores = [math.fsum(row) for row in normalized]
        total_variance_scaled = sample_variance(total_scores)
        if total_variance_scaled <= 0 or not math.isfinite(total_variance_scaled):
            raise ValueError("total_score_variance_must_be_positive")
        item_variances_scaled = [
            sample_variance([row[index] for row in normalized])
            for index in range(width)
        ]
        alpha = width / (width - 1) * (
            1 - math.fsum(item_variances_scaled) / total_variance_scaled
        )
        # The output contract exposes variances in original units. Reject a
        # result that cannot be represented rather than leaking Infinity/NaN.
        scale_squared_root = scale * math.sqrt(total_variance_scaled)
        total_variance = scale_squared_root * scale_squared_root
        item_variances = []
        for variance in item_variances_scaled:
            standard_deviation = scale * math.sqrt(variance)
            item_variance = standard_deviation * standard_deviation
            item_variances.append(item_variance)
        if (not math.isfinite(alpha) or not math.isfinite(total_variance)
                or not all(math.isfinite(value) for value in item_variances)):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "cronbach_alpha": alpha, "respondent_count": len(clean_rows),
                "item_count": width, "item_variances": item_variances,
                "total_score_variance": total_variance,
                "limitations": "Internal-consistency statistic only. Alpha does not prove unidimensionality, validity, test-retest reliability or clinical suitability; interpretation depends on sample and measurement assumptions."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)

def shannon_diversity(p: dict[str, Any]) -> dict[str, Any]:
    try:
        counts = p["counts"]
        if not isinstance(counts, dict) or not 1 <= len(counts) <= 1000:
            raise ValueError("counts_must_be_object_with_1_to_1000_categories")
        clean = {}
        for category, raw_count in counts.items():
            label = _text(category, "category", maximum=120)
            if isinstance(raw_count, bool) or not isinstance(raw_count, int) or raw_count < 0:
                raise ValueError("category_counts_must_be_nonnegative_integers")
            clean[label] = raw_count
        total = sum(clean.values())
        if total <= 0:
            raise ValueError("total_count_must_be_positive")
        proportions = {key: value / total for key, value in clean.items() if value > 0}
        entropy = -sum(value * math.log(value) for value in proportions.values())
        return {"ok": True, "total_observations": total,
                "category_count": len(proportions), "shannon_entropy_nats": entropy,
                "effective_number_of_categories": math.exp(entropy),
                "proportions": proportions,
                "limitations": "Descriptive diversity measure only; results depend on sampling, category definitions and coverage. It does not describe social quality, fairness or causal mechanisms."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)


def weekly_training_load_summary(p: dict[str, Any]) -> dict[str, Any]:
    try:
        loads = p["daily_loads"]
        if not isinstance(loads, list) or len(loads) != 7:
            raise ValueError("daily_loads_must_contain_exactly_seven_days")
        values = [_number(value, f"day_{i}_load", minimum=0)
                  for i, value in enumerate(loads)]
        # Sum with overflow detection, then normalize before squaring. Raw
        # deviations around 1e154 overflow even when SD is representable.
        total = math.fsum(values)
        mean = total / 7
        scale = max(values)
        if scale == 0:
            deviation = 0.0
        else:
            scaled = [value / scale for value in values]
            scaled_mean = math.fsum(scaled) / 7
            scaled_variance = math.fsum(
                (value - scaled_mean) ** 2 for value in scaled
            ) / 7
            deviation = scale * math.sqrt(scaled_variance)
        monotony = mean / deviation if deviation > 0 else None
        strain = total * monotony if monotony is not None else None
        if not math.isfinite(total) or not math.isfinite(mean) or not math.isfinite(deviation):
            raise ValueError("derived_result_not_finite")
        if monotony is not None and (not math.isfinite(monotony) or not math.isfinite(strain)):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "daily_loads": values, "weekly_load": total,
                "mean_daily_load": mean, "population_standard_deviation": deviation,
                "training_monotony": monotony, "training_strain": strain,
                "method": "Seven-day session-load summary; monotony = mean daily load / population SD; strain = weekly load × monotony.",
                "limitations": "Descriptive monitoring metrics only. Constant daily load yields undefined monotony. These measures do not diagnose overtraining or predict injury and should not be used as standalone training prescriptions."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def timeline_interval_analysis(p: dict[str, Any]) -> dict[str, Any]:
    try:
        start_raw = _text(p["start_date"], "start_date", maximum=10)
        end_raw = _text(p["end_date"], "end_date", maximum=10)
        pattern = r"\d{4}-\d{2}-\d{2}"
        if not re.fullmatch(pattern, start_raw) or not re.fullmatch(pattern, end_raw):
            raise ValueError("dates_must_use_iso_yyyy_mm_dd")
        start_date = date.fromisoformat(start_raw)
        end_date = date.fromisoformat(end_raw)
        if end_date < start_date:
            raise ValueError("end_date_must_not_precede_start_date")
        days = (end_date - start_date).days
        return {"ok": True, "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(), "elapsed_days": days,
                "elapsed_weeks": days / 7,
                "inclusive_calendar_days": days + 1,
                "limitations": "Calendar arithmetic on user-supplied dates only; it does not establish the historical accuracy or significance of any event."}
    except (KeyError, TypeError, ValueError) as exc:
        return _failure(exc)


def irac_structure_check(p: dict[str, Any]) -> dict[str, Any]:
    fields = ("issue", "rule", "application", "conclusion")
    try:
        sections = {name: _text(p.get(name), name, maximum=5000) for name in fields}
        word_counts = {name: len(value.split()) for name, value in sections.items()}
        return {"ok": True, "structure": sections, "word_counts": word_counts,
                "total_words": sum(word_counts.values()),
                "structure_complete": True,
                "limitations": "Checks only whether the four IRAC sections contain text. It does not identify governing law, verify legal authorities, determine jurisdiction, assess legal correctness or provide legal advice."}
    except (KeyError, TypeError, ValueError) as exc:
        return _failure(exc)

def cash_conversion_cycle(p: dict[str, Any]) -> dict[str, Any]:
    """Estimate operating cash-conversion days from supplied average balances."""
    try:
        days = _number(p.get("period_days", 365), "period_days", minimum=1, maximum=366)
        sales = _number(p["net_credit_sales"], "net_credit_sales", minimum=0, strict_minimum=True)
        cogs = _number(p["cost_of_goods_sold"], "cost_of_goods_sold", minimum=0, strict_minimum=True)
        receivables = _number(p["average_receivables"], "average_receivables", minimum=0)
        inventory = _number(p["average_inventory"], "average_inventory", minimum=0)
        payables = _number(p["average_payables"], "average_payables", minimum=0)
        dso = receivables / sales * days
        dio = inventory / cogs * days
        dpo = payables / cogs * days
        cycle = dso + dio - dpo
        if not all(math.isfinite(x) for x in (dso, dio, dpo, cycle)):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "days_sales_outstanding": dso,
                "days_inventory_outstanding": dio, "days_payables_outstanding": dpo,
                "cash_conversion_cycle_days": cycle,
                "limitations": "Uses supplied average balances and period totals; seasonality, credit-sales definitions, inventory costing and industry context affect interpretation. A negative cycle is possible and is not automatically evidence of distress or strength."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def palette_contrast_audit(p: dict[str, Any]) -> dict[str, Any]:
    try:
        foregrounds = p["foregrounds"]
        background = _text(p["background"], "background", maximum=7)
        if not isinstance(foregrounds, list) or not 1 <= len(foregrounds) <= 50:
            raise ValueError("foregrounds_must_be_list_of_1_to_50")
        rows = []
        for index, foreground in enumerate(foregrounds):
            result = color_contrast({"foreground": foreground, "background": background})
            if not result.get("ok"):
                raise ValueError(f"foreground_{index}_{result.get('error', 'invalid')}")
            rows.append({"foreground": foreground, "contrast_ratio": result["contrast_ratio"],
                         "wcag_aa_normal_text": result["wcag_aa_normal_text"],
                         "wcag_aa_large_text": result["wcag_aa_large_text"],
                         "wcag_aaa_normal_text": result["wcag_aaa_normal_text"]})
        return {"ok": True, "background": background, "results": rows,
                "passing_aa_normal_text": sum(row["wcag_aa_normal_text"] for row in rows),
                "limitations": "Audits text-to-background contrast only. It does not assess non-text contrast, focus visibility, colour-only meaning, typography or overall accessibility."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)


def inventory_turnover(p: dict[str, Any]) -> dict[str, Any]:
    try:
        cogs = _number(p["cost_of_goods_sold"], "cost_of_goods_sold", minimum=0)
        opening = _number(p["opening_inventory"], "opening_inventory", minimum=0)
        closing = _number(p["closing_inventory"], "closing_inventory", minimum=0)
        days = _number(p.get("period_days", 365), "period_days", minimum=1, maximum=366)
        # Divide before adding to avoid overflow when both balances are
        # large but their arithmetic mean is still representable.
        average = opening / 2 + closing / 2
        if average <= 0:
            raise ValueError("average_inventory_must_be_positive")
        turnover = cogs / average
        days_inventory = days / turnover if turnover > 0 else None
        if not math.isfinite(turnover) or (days_inventory is not None and not math.isfinite(days_inventory)):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "average_inventory": average, "inventory_turnover": turnover,
                "days_inventory_outstanding": days_inventory,
                "limitations": "A simplified period ratio; inventory valuation, seasonality, stock-outs, product mix and industry norms matter. It is not a standalone operational-performance judgment."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def thermal_expansion(p: dict[str, Any]) -> dict[str, Any]:
    try:
        length = _number(p["original_length_m"], "original_length_m", minimum=0)
        coefficient = _number(p["linear_expansion_per_c"], "linear_expansion_per_c", minimum=0)
        delta_t = _number(p["temperature_change_c"], "temperature_change_c")
        change = length * coefficient * delta_t
        final = length + change
        change_mm = change * 1000
        if not all(math.isfinite(value) for value in (change, final, change_mm)):
            raise ValueError("derived_result_not_finite")
        if final < 0:
            raise ValueError("linear_model_predicts_negative_final_length")
        return {"ok": True, "length_change_m": change, "final_length_m": final,
                "length_change_mm": change_mm,
                "model": "one-dimensional linear thermal expansion: ΔL = α L₀ ΔT",
                "limitations": "Assumes constant coefficient, uniform temperature change and unconstrained linear expansion. Phase changes, anisotropy, restraints and nonlinear material behaviour are excluded."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)


def propositional_argument_validity(p: dict[str, Any]) -> dict[str, Any]:
    try:
        premises = p["premises"]
        if not isinstance(premises, list) or not 1 <= len(premises) <= 10:
            raise ValueError("premises_must_be_list_of_1_to_10")
        clean = [_text(value, f"premise_{i}", maximum=500) for i, value in enumerate(premises)]
        conclusion = _text(p["conclusion"], "conclusion", maximum=500)
        expressions = clean + [conclusion]
        tables = [propositional_truth_table({"expression": expr}) for expr in expressions]
        for table in tables:
            if not table.get("ok"):
                raise ValueError("invalid_propositional_expression")
        variables = sorted({v for table in tables for v in table["variables"]})
        if not 1 <= len(variables) <= 8:
            raise ValueError("combined_argument_requires_1_to_8_variables")
        counterexamples = []
        table_maps = [
            {tuple(row[name] for name in table["variables"]): row["result"]
             for row in table["rows"]}
            for table in tables
        ]
        for mask in range(1 << len(variables)):
            env = tuple(bool((mask >> (len(variables) - i - 1)) & 1)
                        for i in range(len(variables)))
            values = []
            for table_map, source_variables in zip(table_maps, [t["variables"] for t in tables]):
                key = tuple(env[variables.index(v)] for v in source_variables)
                values.append(table_map[key])
            if all(values[:-1]) and not values[-1]:
                counterexamples.append({**dict(zip(variables, env)), "premises": values[:-1],
                                        "conclusion": values[-1]})
        return {"ok": True, "valid": not counterexamples,
                "classification": "valid" if not counterexamples else "invalid",
                "variables": variables, "counterexamples": counterexamples,
                "limitations": "Tests truth-functional validity of the supplied formal expressions only; it does not translate natural language, establish premise truth, or assess soundness."}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return _failure(exc)


def voter_turnout(p: dict[str, Any]) -> dict[str, Any]:
    try:
        eligible = p["eligible_voters"]
        cast = p["ballots_cast"]
        invalid = p.get("invalid_ballots", 0)
        for name, value in (("eligible_voters", eligible), ("ballots_cast", cast),
                            ("invalid_ballots", invalid)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name}_must_be_nonnegative_integer")
        if eligible <= 0 or cast > eligible or invalid > cast:
            raise ValueError("inconsistent_voter_counts")
        valid = cast - invalid
        return {"ok": True, "turnout_percent": cast / eligible * 100,
                "valid_ballots": valid, "invalid_ballots": invalid,
                "valid_ballot_percent_of_cast": valid / cast * 100 if cast else None,
                "limitations": "Descriptive arithmetic from supplied counts only; it does not verify election data, eligibility rules, turnout meaning or electoral legitimacy."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)


def z_score_standardization(p: dict[str, Any]) -> dict[str, Any]:
    try:
        values = p["values"]
        if not isinstance(values, list) or not 2 <= len(values) <= 10000:
            raise ValueError("values_must_be_list_of_2_to_10000")
        numbers = [_number(value, f"value_{i}") for i, value in enumerate(values)]
        # Scale first so finite extreme inputs do not overflow while squaring
        # deviations. Standardized scores are invariant under positive scaling.
        scale = max(abs(value) for value in numbers)
        if scale == 0:
            raise ValueError("standard_deviation_must_be_positive")
        scaled = [value / scale for value in numbers]
        mean_scaled = math.fsum(scaled) / len(scaled)
        variance_scaled = math.fsum((value - mean_scaled) ** 2 for value in scaled) / len(scaled)
        deviation_scaled = math.sqrt(variance_scaled)
        if deviation_scaled == 0 or not math.isfinite(deviation_scaled):
            raise ValueError("standard_deviation_must_be_positive_and_finite")
        mean = mean_scaled * scale
        deviation = deviation_scaled * scale
        scores = [(value - mean_scaled) / deviation_scaled for value in scaled]
        if (not math.isfinite(mean) or not math.isfinite(deviation)
                or deviation <= 0 or not all(math.isfinite(x) for x in scores)):
            raise ValueError("derived_result_not_finite")
        return {"ok": True, "mean": mean, "population_standard_deviation": deviation,
                "z_scores": scores, "method": "population-standard-deviation standardization",
                "limitations": "Standardization describes relative position within this supplied set; it does not imply normality, percentile rank, clinical meaning or comparability across different populations."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)

def gini_coefficient(p: dict[str, Any]) -> dict[str, Any]:
    try:
        values = p["values"]
        if not isinstance(values, list) or not 2 <= len(values) <= 100000:
            raise ValueError("values_must_be_list_of_2_to_100000")
        numbers = sorted(_number(value, f"value_{i}", minimum=0) for i, value in enumerate(values))
        scale = numbers[-1]
        if scale <= 0:
            raise ValueError("positive_finite_total_required")
        # Gini is scale invariant. Normalize first so a finite population whose
        # raw sum exceeds float64 does not incorrectly fail or overflow.
        normalized = [value / scale for value in numbers]
        total_scaled = math.fsum(normalized)
        n = len(normalized)
        weighted_scaled = math.fsum(
            (index + 1) * value for index, value in enumerate(normalized)
        )
        coefficient = (2 * weighted_scaled) / (n * total_scaled) - (n + 1) / n
        if not math.isfinite(coefficient):
            raise ValueError("derived_result_not_finite")
        coefficient = min(1.0, max(0.0, coefficient))
        return {"ok": True, "gini_coefficient": coefficient,
                "population_count": n, "method": "standard sorted-value finite-population Gini formula",
                "limitations": "Descriptive inequality statistic for the supplied nonnegative values only; results depend on population coverage, units, household equivalence and measurement choices. It does not explain causes or welfare."}
    except (KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        return _failure(exc)

