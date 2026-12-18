"""200 independent regression cases across eight deterministic subject tools.

Every case is discovered as a separate unittest method. Fixtures are generated
in memory and are not curriculum, source knowledge, or learner records.
"""
import math
from collections import Counter
import unittest

from src.engines.global_core import GlobalCore


def _close(field, expected, *, rel=1e-10, abs_tol=1e-10):
    def verify(test, result):
        test.assertTrue(
            math.isclose(result[field], expected, rel_tol=rel, abs_tol=abs_tol),
            (field, result[field], expected),
        )
    return verify


def _successful_case(subject, capability, payload, verify):
    def test(self):
        response = self.core.route(subject, capability, payload)
        self.assertTrue(response.get("ok"), (subject, capability, response))
        self.assertEqual(response.get("status"), "executed")
        result = response.get("result")
        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("ok"), (subject, capability, result))
        verify(self, result)
    return test


class EngineRegression200Tests(unittest.TestCase):
    def setUp(self):
        self.core = GlobalCore()


def _register(name, subject, capability, payload, verify):
    method_name = "test_" + name
    if hasattr(EngineRegression200Tests, method_name):
        raise RuntimeError("duplicate generated regression test: " + method_name)
    setattr(
        EngineRegression200Tests,
        method_name,
        _successful_case(subject, capability, payload, verify),
    )


# 25 accounting cash-conversion cases: independently verify each component.
for i in range(25):
    sales = 1000 + 100 * i
    cogs = 800 + 80 * i
    receivables = 10 * (i + 1)
    inventory = 20 * (i + 1)
    payables = 5 * (i + 1)
    period = 300 + i
    dso = receivables / sales * period
    dio = inventory / cogs * period
    dpo = payables / cogs * period
    payload = {
        "net_credit_sales": sales, "cost_of_goods_sold": cogs,
        "average_receivables": receivables, "average_inventory": inventory,
        "average_payables": payables, "period_days": period,
    }
    def verify_cash(test, result, dso=dso, dio=dio, dpo=dpo):
        test.assertTrue(math.isclose(result["days_sales_outstanding"], dso, rel_tol=1e-12))
        test.assertTrue(math.isclose(result["days_inventory_outstanding"], dio, rel_tol=1e-12))
        test.assertTrue(math.isclose(result["days_payables_outstanding"], dpo, rel_tol=1e-12))
        test.assertTrue(math.isclose(
            result["cash_conversion_cycle_days"], dso + dio - dpo, rel_tol=1e-12
        ))
    _register(f"cash_conversion_{i + 1:02d}", "accounting_finance",
              "cash_conversion_cycle", payload, verify_cash)


# 25 palette cases: compare the aggregate audit against the single-colour oracle.
for i in range(25):
    channel = i * 10
    foreground = f"#{channel:02X}{channel:02X}{channel:02X}"
    payload = {"foregrounds": [foreground], "background": "#FFFFFF"}
    def verify_palette(test, result, foreground=foreground):
        test.assertEqual(len(result["results"]), 1)
        row = result["results"][0]
        oracle = test.core.route("arts_design", "color_contrast", {
            "foreground": foreground, "background": "#FFFFFF",
        })
        test.assertTrue(oracle.get("ok"), oracle)
        expected = oracle["result"]
        test.assertTrue(math.isclose(
            row["contrast_ratio"], expected["contrast_ratio"], rel_tol=1e-12
        ))
        test.assertEqual(row["wcag_aa_normal_text"], expected["wcag_aa_normal_text"])
        test.assertEqual(result["passing_aa_normal_text"],
                         int(expected["wcag_aa_normal_text"]))
    _register(f"palette_contrast_{i + 1:02d}", "arts_design",
              "palette_contrast_audit", payload, verify_palette)


# 25 inventory turnover cases: average inventory, turnover and days-on-hand.
for i in range(25):
    cogs = 1000 + 50 * i
    opening = 100 + 10 * i
    closing = 120 + 10 * i
    period = 300 + i
    average = (opening + closing) / 2
    turnover = cogs / average
    payload = {
        "cost_of_goods_sold": cogs, "opening_inventory": opening,
        "closing_inventory": closing, "period_days": period,
    }
    def verify_inventory(test, result, average=average, turnover=turnover, period=period):
        test.assertTrue(math.isclose(result["average_inventory"], average, rel_tol=1e-12))
        test.assertTrue(math.isclose(result["inventory_turnover"], turnover, rel_tol=1e-12))
        test.assertTrue(math.isclose(
            result["days_inventory_outstanding"], period / turnover, rel_tol=1e-12
        ))
    _register(f"inventory_turnover_{i + 1:02d}", "business_management",
              "inventory_turnover", payload, verify_inventory)


# 25 thermal expansion cases: positive temperature change and dimensional scaling.
for i in range(25):
    length = 1.0 + i * 0.5
    alpha = (i + 1) * 1e-5
    delta_t = 10 + i
    change = length * alpha * delta_t
    payload = {
        "original_length_m": length,
        "linear_expansion_per_c": alpha,
        "temperature_change_c": delta_t,
    }
    def verify_thermal(test, result, change=change, length=length):
        test.assertTrue(math.isclose(result["length_change_m"], change, rel_tol=1e-12))
        test.assertTrue(math.isclose(result["length_change_mm"], change * 1000, rel_tol=1e-12))
        test.assertTrue(math.isclose(result["final_length_m"], length + change, rel_tol=1e-12))
    _register(f"thermal_expansion_{i + 1:02d}", "engineering",
              "thermal_expansion", payload, verify_thermal)


# 25 formal-logic cases: alternating modus ponens and invalid converse arguments.
for i in range(25):
    a = chr(ord("A") + i)
    b = chr(ord("A") + ((i + 1) % 26))
    if i % 2 == 0:
        premises = [f"{a} -> {b}", a]
        conclusion = b
        expected_valid = True
    else:
        premises = [f"{a} -> {b}"]
        conclusion = a
        expected_valid = False
    payload = {"premises": premises, "conclusion": conclusion}
    def verify_logic(test, result, expected_valid=expected_valid):
        test.assertEqual(result["valid"], expected_valid)
        test.assertEqual(result["classification"],
                         "valid" if expected_valid else "invalid")
        if expected_valid:
            test.assertEqual(result["counterexamples"], [])
        else:
            test.assertGreater(len(result["counterexamples"]), 0)
            for counterexample in result["counterexamples"]:
                test.assertTrue(all(counterexample["premises"]))
                test.assertFalse(counterexample["conclusion"])
    _register(f"argument_validity_{i + 1:02d}", "philosophy_ethics",
              "propositional_argument_validity", payload, verify_logic)


# 25 turnout cases: zero-vote edge plus different turnout and invalid-ballot rates.
for i in range(25):
    eligible = 1000 + i * 100
    cast = 0 if i == 0 else eligible - i * 3
    invalid = 0 if cast == 0 else i % 11
    payload = {
        "eligible_voters": eligible, "ballots_cast": cast,
        "invalid_ballots": invalid,
    }
    expected_turnout = cast / eligible * 100
    expected_valid = cast - invalid
    expected_valid_pct = (expected_valid / cast * 100) if cast else None
    def verify_turnout(test, result, expected_turnout=expected_turnout,
                       expected_valid=expected_valid, expected_valid_pct=expected_valid_pct):
        test.assertTrue(math.isclose(result["turnout_percent"], expected_turnout, abs_tol=1e-12))
        test.assertEqual(result["valid_ballots"], expected_valid)
        if expected_valid_pct is None:
            test.assertIsNone(result["valid_ballot_percent_of_cast"])
        else:
            test.assertTrue(math.isclose(
                result["valid_ballot_percent_of_cast"], expected_valid_pct, abs_tol=1e-12
            ))
    _register(f"voter_turnout_{i + 1:02d}", "political_science",
              "voter_turnout", payload, verify_turnout)


# 25 z-score cases: verify population mean, unit population variance and centering.
for i in range(25):
    offset = i * 3
    values = [offset + 1, offset + 2, offset + 4, offset + 8]
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    payload = {"values": values}
    def verify_zscores(test, result, mean=mean, variance=variance, values=values):
        scores = result["z_scores"]
        test.assertEqual(len(scores), len(values))
        test.assertTrue(math.isclose(result["mean"], mean, rel_tol=1e-12))
        test.assertTrue(math.isclose(
            result["population_standard_deviation"], math.sqrt(variance), rel_tol=1e-12
        ))
        test.assertTrue(math.isclose(sum(scores), 0.0, abs_tol=1e-12))
        test.assertTrue(math.isclose(
            sum(score * score for score in scores) / len(scores), 1.0, rel_tol=1e-12
        ))
    _register(f"z_score_{i + 1:02d}", "psychology",
              "z_score_standardization", payload, verify_zscores)


# 25 Gini cases: independent sorted-value formula and positive scale invariance.
for i in range(25):
    scale = i + 1
    values = [0, scale, 2 * scale, 3 * scale]
    ordered = sorted(values)
    total = sum(ordered)
    n = len(ordered)
    expected = (2 * sum((index + 1) * value
                        for index, value in enumerate(ordered)) / (n * total)
                - (n + 1) / n)
    payload = {"values": values}
    def verify_gini(test, result, expected=expected, n=n):
        test.assertEqual(result["population_count"], n)
        test.assertTrue(math.isclose(
            result["gini_coefficient"], expected, rel_tol=1e-12, abs_tol=1e-12
        ))
        test.assertGreaterEqual(result["gini_coefficient"], 0)
        test.assertLessEqual(result["gini_coefficient"], 1)
    _register(f"gini_coefficient_{i + 1:02d}", "sociology_anthropology",
              "gini_coefficient", payload, verify_gini)


# ---------------------------------------------------------------------------
# Expanded suite: 1,000 independent cases across 20 real engine capabilities.
# Each generated case is a separately discoverable unittest method.
# ---------------------------------------------------------------------------
from collections import Counter

CASES_PER_CAPABILITY_1000 = 50
EXPECTED_CASES_1000 = 20 * CASES_PER_CAPABILITY_1000


class EngineRegression1000Tests(unittest.TestCase):
    def setUp(self):
        self.core = GlobalCore()


def _register_1000(name, subject, capability, payload, verify):
    method_name = "test_" + name
    if hasattr(EngineRegression1000Tests, method_name):
        raise RuntimeError("duplicate generated 1000-case test: " + method_name)

    def test(self):
        response = self.core.route(subject, capability, payload)
        self.assertTrue(response.get("ok"), (subject, capability, response))
        self.assertEqual(response.get("status"), "executed")
        result = response.get("result")
        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("ok"), (subject, capability, payload, result))
        verify(self, result)

    test.__name__ = method_name
    setattr(EngineRegression1000Tests, method_name, test)


# 01: descriptive statistics, independently recomputed mean/variance/range.
for i in range(50):
    values = [i + 1, i + 2, i + 4, i + 8, i + 16]
    avg = sum(values) / len(values)
    var = sum((x - avg) ** 2 for x in values) / len(values)
    def verify(t, r, values=values, avg=avg, var=var):
        t.assertEqual(r["n"], len(values))
        t.assertAlmostEqual(r["mean"], avg, places=12)
        t.assertAlmostEqual(r["population_variance"], var, places=12)
        t.assertAlmostEqual(r["range"], max(values) - min(values), places=12)
    _register_1000(f"stats_descriptive_{i+1:03}", "statistics",
                   "descriptive_statistics", {"values": values}, verify)


# 02: frequency distribution, Counter oracle and relative-frequency conservation.
for i in range(50):
    values = [((j * (i + 1)) + i) % (3 + i % 7) for j in range(1, 31)]
    expected = Counter(values)
    def verify(t, r, expected=expected, total=len(values)):
        t.assertEqual(r["total"], total)
        t.assertEqual({x["value"]: x["frequency"] for x in r["table"]},
                      dict(sorted(expected.items())))
        t.assertAlmostEqual(sum(x["relative_frequency"] for x in r["table"]), 1, places=12)
    _register_1000(f"stats_frequency_{i+1:03}", "statistics",
                   "frequency_table", {"values": values}, verify)


# 03: Pearson correlation for exact positive and negative affine transforms.
for i in range(50):
    x = [i + 1, i + 3, i + 7, i + 12, i + 20]
    sign = 1 if i % 2 == 0 else -1
    y = [sign * (3 * value + 2 * i + 1) for value in x]
    def verify(t, r, sign=sign, x=x):
        t.assertEqual(r["n"], len(x))
        t.assertAlmostEqual(r["pearson_r"], float(sign), places=12)
    _register_1000(f"stats_pearson_{i+1:03}", "statistics",
                   "pearson_correlation", {"x": x, "y": y}, verify)


# 04: constant-acceleration kinematics.
for i in range(50):
    u, a, sec = i - 15, 0.125 + i * 0.01, 0.5 + i * 0.1
    v, displacement = u + a * sec, u * sec + 0.5 * a * sec ** 2
    payload = {"initial_velocity_m_s": u, "acceleration_m_s2": a, "time_s": sec}
    def verify(t, r, v=v, displacement=displacement, sec=sec):
        t.assertAlmostEqual(r["final_velocity_m_s"], v, places=10)
        t.assertAlmostEqual(r["displacement_m"], displacement, places=10)
        t.assertAlmostEqual(r["average_velocity_m_s"], displacement / sec, places=10)
    _register_1000(f"physics_kinematics_{i+1:03}", "physics",
                   "linear_kinematics", payload, verify)


# 05: work and translational kinetic energy.
for i in range(50):
    force, distance = 5 + 2 * i, 0.25 + 0.1 * i
    angle, mass, speed = (i * 7) % 181, 0.5 + i, 1 + i * 0.2
    work = force * distance * math.cos(math.radians(angle))
    energy = 0.5 * mass * speed ** 2
    payload = {"force_n": force, "displacement_m": distance, "angle_deg": angle,
               "mass_kg": mass, "speed_m_s": speed}
    def verify(t, r, work=work, energy=energy):
        t.assertAlmostEqual(r["work_j"], work, places=9)
        t.assertAlmostEqual(r["kinetic_energy_j"], energy, places=9)
    _register_1000(f"physics_energy_{i+1:03}", "physics",
                   "work_and_energy", payload, verify)


# 06: projectile motion, no air resistance, same gravity and landing height.
for i in range(50):
    speed, angle, gravity = 8 + i * 1.7, 5 + (i % 17) * 5, 9.7 + (i % 5) * 0.1
    theta = math.radians(angle)
    flight = 2 * speed * math.sin(theta) / gravity
    distance = speed * math.cos(theta) * flight
    height = (speed * math.sin(theta)) ** 2 / (2 * gravity)
    payload = {"speed_m_s": speed, "angle_deg": angle, "gravity_m_s2": gravity}
    def verify(t, r, flight=flight, distance=distance, height=height):
        t.assertAlmostEqual(r["flight_time_s"], flight, places=9)
        t.assertAlmostEqual(r["horizontal_range_m"], distance, places=8)
        t.assertAlmostEqual(r["maximum_height_m"], height, places=8)
    _register_1000(f"physics_projectile_{i+1:03}", "physics",
                   "projectile_motion", payload, verify)


# 07: Ohm's law, solve resistance from voltage and current.
for i in range(50):
    voltage, current = 1.5 + i * 2.25, 0.1 + i * 0.037
    resistance = voltage / current
    payload = {"voltage_v": voltage, "current_a": current, "resistance_ohm": None}
    def verify(t, r, voltage=voltage, current=current, resistance=resistance):
        t.assertAlmostEqual(r["resistance_ohm"], resistance, places=10)
        t.assertAlmostEqual(r["voltage_v"], voltage, places=10)
        t.assertAlmostEqual(r["current_a"], current, places=10)
    _register_1000(f"electronics_ohms_{i+1:03}", "electronics",
                   "ohms_law", payload, verify)


# 08: Kepler third-law scaling: doubling semi-major axis multiplies period by 2^(3/2).
for i in range(50):
    axis, mass = 0.2 + i * 0.075, 0.5 + i * 0.125
    payload = {"semi_major_axis_au": axis, "central_mass_solar": mass}
    def verify(t, r, axis=axis, mass=mass):
        doubled = t.core.route("astronomy", "kepler_orbital_period", {
            "semi_major_axis_au": axis * 2, "central_mass_solar": mass})
        t.assertTrue(doubled.get("ok") and doubled["result"].get("ok"), doubled)
        t.assertGreater(r["orbital_period_seconds"], 0)
        t.assertAlmostEqual(doubled["result"]["orbital_period_seconds"] /
                            r["orbital_period_seconds"], 2 ** 1.5, places=10)
        t.assertAlmostEqual(r["orbital_period_days"] * 86400,
                            r["orbital_period_seconds"], places=7)
    _register_1000(f"astronomy_kepler_{i+1:03}", "astronomy",
                   "kepler_orbital_period", payload, verify)


# 09: equatorial great-circle distances have an exact spherical-arc oracle.
for i in range(50):
    delta = 0.01 + i * 0.19
    expected_m = 6_371_008.8 * math.radians(delta)
    payload = {"lat1": 0, "lon1": 0, "lat2": 0, "lon2": delta}
    def verify(t, r, expected_m=expected_m):
        t.assertAlmostEqual(r["great_circle_distance_m"], expected_m, places=7)
        t.assertAlmostEqual(r["great_circle_distance_km"], expected_m / 1000, places=9)
        t.assertAlmostEqual(r["initial_bearing_deg"], 90, places=8)
    _register_1000(f"geography_equator_{i+1:03}", "geography",
                   "great_circle_distance", payload, verify)


# 10: accounting ratios are recomputed independently from the supplied statements.
for i in range(50):
    assets, current_liabilities = 500 + 17*i, 100 + 3*i
    total_liabilities, equity = 200 + 7*i, 400 + 11*i
    revenue, cogs = 1000 + 31*i, 400 + 9*i
    operating, net = 150 + 2*i, 90 + 1.5*i
    payload = {"current_assets": assets, "current_liabilities": current_liabilities,
               "total_liabilities": total_liabilities, "total_equity": equity,
               "revenue": revenue, "cost_of_goods_sold": cogs,
               "operating_income": operating, "net_income": net}
    expected = {"current_ratio": assets/current_liabilities,
                "debt_to_equity": total_liabilities/equity,
                "gross_margin": (revenue-cogs)/revenue,
                "operating_margin": operating/revenue, "net_margin": net/revenue}
    def verify(t, r, expected=expected):
        for key, value in expected.items():
            t.assertAlmostEqual(r["ratios"][key], value, places=12)
    _register_1000(f"accounting_ratios_{i+1:03}", "accounting_finance",
                   "financial_ratios", payload, verify)


# 11: straight-line depreciation allocation.
for i in range(50):
    cost, salvage, life = 1000 + 125*i, 100 + 7*i, 2 + i*0.5
    annual = (cost - salvage) / life
    payload = {"asset_cost": cost, "salvage_value": salvage, "useful_life_years": life}
    def verify(t, r, cost=cost, salvage=salvage, annual=annual):
        t.assertAlmostEqual(r["depreciable_amount"], cost-salvage, places=10)
        t.assertAlmostEqual(r["annual_depreciation"], annual, places=10)
        t.assertAlmostEqual(r["monthly_depreciation"], annual/12, places=10)
    _register_1000(f"accounting_depreciation_{i+1:03}", "accounting_finance",
                   "straight_line_depreciation", payload, verify)


# 12: break-even contribution, exact units, ceiling and whole-unit revenue.
for i in range(50):
    fixed, price, variable = 500 + 53*i, 20 + 1.7*i, 4 + 0.3*i
    contribution = price - variable
    exact, whole = fixed/contribution, math.ceil(fixed/contribution)
    payload = {"fixed_cost": fixed, "price_per_unit": price,
               "variable_cost_per_unit": variable}
    def verify(t, r, contribution=contribution, exact=exact, whole=whole, price=price):
        t.assertAlmostEqual(r["contribution_per_unit"], contribution, places=10)
        t.assertAlmostEqual(r["break_even_units_exact"], exact, places=10)
        t.assertEqual(r["break_even_units_whole"], whole)
        t.assertAlmostEqual(r["break_even_revenue_at_whole_units"], whole*price, places=8)
    _register_1000(f"business_break_even_{i+1:03}", "business_management",
                   "break_even_analysis", payload, verify)


# 13: discounted cash flow with independently discounted end-of-period flows.
for i in range(50):
    initial, rate = 500 + 19*i, 0.01 + (i % 20)*0.007
    flows = [100 + 3*i, 140 + 2*i, 180 + i]
    pv = [amount / (1+rate)**period for period, amount in enumerate(flows, 1)]
    npv = -initial + sum(pv)
    payload = {"initial_investment": initial, "cash_flows": flows, "discount_rate": rate}
    def verify(t, r, pv=pv, npv=npv):
        t.assertEqual(len(r["present_value_by_period"]), len(pv))
        for actual, expected in zip(r["present_value_by_period"], pv):
            t.assertAlmostEqual(actual, expected, places=10)
        t.assertAlmostEqual(r["net_present_value"], npv, places=9)
    _register_1000(f"business_dcf_{i+1:03}", "business_management",
                   "discounted_cash_flow", payload, verify)


# 14: axial-member stress, strain, extension and yield safety factor.
for i in range(50):
    force, area, length = 1000 + 125*i, 50 + 2.5*i, 100 + 3*i
    modulus, yield_strength = 70 + 0.5*i, 200 + 4*i
    stress = force/area
    strain = stress/(modulus*1000)
    extension, safety = strain*length, yield_strength/abs(stress)
    payload = {"axial_force_n": force, "cross_section_area_mm2": area,
               "length_mm": length, "youngs_modulus_gpa": modulus,
               "yield_strength_mpa": yield_strength}
    def verify(t, r, stress=stress, strain=strain, extension=extension, safety=safety):
        t.assertAlmostEqual(r["axial_stress_mpa"], stress, places=10)
        t.assertAlmostEqual(r["engineering_strain"], strain, places=12)
        t.assertAlmostEqual(r["axial_extension_mm"], extension, places=10)
        t.assertAlmostEqual(r["yield_safety_factor"], safety, places=10)
    _register_1000(f"engineering_axial_{i+1:03}", "engineering",
                   "axial_member_analysis", payload, verify)


# 15: simply-supported beam, central point load, Euler-Bernoulli reference.
for i in range(50):
    force, span = 100 + 15*i, 1 + 0.1*i
    modulus, inertia = 50 + i, 1_000_000 + 25_000*i
    span_mm = span*1000
    reaction, moment = force/2, force*span/4
    deflection = force*span_mm**3/(48*(modulus*1000)*inertia)
    payload = {"point_load_n": force, "span_m": span,
               "youngs_modulus_gpa": modulus, "second_moment_mm4": inertia}
    def verify(t, r, reaction=reaction, moment=moment, deflection=deflection):
        t.assertAlmostEqual(r["support_reaction_each_n"], reaction, places=10)
        t.assertAlmostEqual(r["maximum_bending_moment_n_m"], moment, places=10)
        t.assertAlmostEqual(r["maximum_midspan_deflection_mm"], deflection, places=12)
    _register_1000(f"engineering_beam_{i+1:03}", "engineering",
                   "simply_supported_beam_center_load", payload, verify)


# 16: linear thermal expansion and contraction.
for i in range(50):
    length, alpha, delta_t = 0.5 + i*0.2, (i+1)*1e-5, (i-20)*2.5
    change, final = length*alpha*delta_t, length + length*alpha*delta_t
    payload = {"original_length_m": length, "linear_expansion_per_c": alpha,
               "temperature_change_c": delta_t}
    def verify(t, r, change=change, final=final):
        t.assertAlmostEqual(r["length_change_m"], change, places=12)
        t.assertAlmostEqual(r["length_change_mm"], change*1000, places=9)
        t.assertAlmostEqual(r["final_length_m"], final, places=12)
    _register_1000(f"engineering_thermal_{i+1:03}", "engineering",
                   "thermal_expansion", payload, verify)


# 17: election turnout and valid-ballot accounting identities.
for i in range(50):
    eligible, invalid = 1000 + 137*i, i % 13
    cast = eligible - i*7
    turnout, valid = cast/eligible*100, cast-invalid
    valid_pct = valid/cast*100
    payload = {"eligible_voters": eligible, "ballots_cast": cast,
               "invalid_ballots": invalid}
    def verify(t, r, cast=cast, eligible=eligible, turnout=turnout, valid=valid, valid_pct=valid_pct):
        t.assertAlmostEqual(r["turnout_percent"], turnout, places=12)
        t.assertEqual(r["valid_ballots"], valid)
        t.assertAlmostEqual(r["valid_ballot_percent_of_cast"], valid_pct, places=12)
        t.assertLessEqual(cast, eligible)
    _register_1000(f"politics_turnout_{i+1:03}", "political_science",
                   "voter_turnout", payload, verify)


# 18: z-score centering and unit population variance.
for i in range(50):
    values = [i*5 + x for x in (1, 2, 4, 8, 13)]
    avg = sum(values)/len(values)
    payload = {"values": values}
    def verify(t, r, values=values, avg=avg):
        scores = r["z_scores"]
        t.assertEqual(len(scores), len(values))
        t.assertAlmostEqual(r["mean"], avg, places=10)
        t.assertAlmostEqual(sum(scores), 0, places=10)
        t.assertAlmostEqual(sum(x*x for x in scores)/len(scores), 1, places=10)
    _register_1000(f"psychology_zscore_{i+1:03}", "psychology",
                   "z_score_standardization", payload, verify)


# 19: Gini coefficient, independent sorted-value formula and boundedness.
for i in range(50):
    scale = i+1
    values = [0, scale, 2*scale, 3*scale, 5*scale]
    ordered, n, total = sorted(values), len(values), sum(values)
    expected = 2*sum((j+1)*v for j, v in enumerate(ordered))/(n*total) - (n+1)/n
    payload = {"values": values}
    def verify(t, r, expected=expected, n=n):
        t.assertEqual(r["population_count"], n)
        t.assertAlmostEqual(r["gini_coefficient"], expected, places=12)
        t.assertGreaterEqual(r["gini_coefficient"], 0)
        t.assertLessEqual(r["gini_coefficient"], 1)
    _register_1000(f"sociology_gini_{i+1:03}", "sociology_anthropology",
                   "gini_coefficient", payload, verify)


# 20: Shannon entropy and effective-category count from an independent oracle.
for i in range(50):
    counts = {"A": i+1, "B": 2*i+3, "C": 3*i+5, "D": 4*i+7}
    total = sum(counts.values())
    proportions = [value/total for value in counts.values()]
    entropy = -sum(p*math.log(p) for p in proportions)
    effective = math.exp(entropy)
    payload = {"counts": counts}
    def verify(t, r, total=total, entropy=entropy, effective=effective):
        t.assertEqual(r["total_observations"], total)
        t.assertEqual(r["category_count"], 4)
        t.assertAlmostEqual(r["shannon_entropy_nats"], entropy, places=12)
        t.assertAlmostEqual(r["effective_number_of_categories"], effective, places=10)
        t.assertAlmostEqual(sum(r["proportions"].values()), 1, places=12)
    _register_1000(f"sociology_shannon_{i+1:03}", "sociology_anthropology",
                   "shannon_diversity", payload, verify)


if len([name for name in vars(EngineRegression1000Tests) if name.startswith("test_")]) != EXPECTED_CASES_1000:
    raise RuntimeError("expected exactly 1,000 separately discoverable regression methods")


if __name__ == "__main__":
    unittest.main()
