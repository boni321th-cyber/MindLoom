from src.core.contracts import validate_lesson
from src.engines.equation_lesson import equation_lesson
from src.engines.graph_topic import graph_topic_lesson
from src.engines.quadratic_lesson import quadratic_lesson


def test_linear_equation_engine_returns_valid_lesson():
    lesson = equation_lesson("2x + 3 = 7")
    assert lesson is not None
    assert validate_lesson(lesson) is lesson
    assert len(lesson["steps"]) >= 3


def test_quadratic_engine_returns_valid_lesson():
    lesson = quadratic_lesson("x² - 5x + 6 = 0")
    assert lesson is not None
    assert validate_lesson(lesson) is lesson
    assert len(lesson["steps"]) >= 3


def test_graph_topic_engine_returns_staged_graph_lesson():
    lesson = graph_topic_lesson("y = x² - 3x + 2")
    assert lesson is not None
    assert validate_lesson(lesson) is lesson
    assert any(step.get("graph") for step in lesson["steps"])


def test_math_engines_do_not_claim_unmatched_topics():
    assert equation_lesson("জ্যামিতির ইতিহাস") is None
    assert quadratic_lesson("জ্যামিতির ইতিহাস") is None
    assert graph_topic_lesson("জ্যামিতির ইতিহাস") is None


def test_runner_solves_bare_quadratic_expression_with_natural_language():
    from src.engines.runner import run_subject_engine

    lesson = run_subject_engine("math", "x^2-6x+30 solve it")
    assert lesson is not None
    assert "দ্বিঘাত" in lesson["title"]
    assert any("D = 36 − 120 = −84" in step["text"] for step in lesson["steps"])
    assert any("বাস্তব সমাধান নেই" in step["text"] for step in lesson["steps"])
