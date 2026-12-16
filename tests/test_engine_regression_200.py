"""200 independent regression cases across eight deterministic subject tools.

Every case is discovered as a separate unittest method. Fixtures are generated
in memory and are not curriculum, source knowledge, or learner records.
"""
import math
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


if __name__ == "__main__":
    unittest.main()
