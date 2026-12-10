from src.core.contracts import validate_lesson
from src.engines.chem_lesson import _solve, chem_lesson


def test_iron_oxide_equation_balances():
    result = _solve("Fe + O2 -> Fe2O3")
    assert result is not None
    assert result["co"] == [4, 3, 2]


def test_chemistry_engine_builds_valid_balancing_lesson():
    lesson = chem_lesson("Fe + O2 -> Fe2O3")
    assert lesson is not None
    assert "রাসায়নিক সমীকরণ সমতা" in lesson["title"]
    assert len(lesson["steps"]) >= 4
    assert validate_lesson(lesson) is lesson


def test_chemistry_engine_rejects_unsupported_formula():
    assert chem_lesson("Xx + O2 -> XxO2") is None
