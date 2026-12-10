from src.core.contracts import validate_lesson
from src.engines.chem_lesson import chem_lesson
from src.engines.physics_lesson import physics_lesson
from src.engines.equation_lesson import equation_lesson
from src.engines.quadratic_lesson import quadratic_lesson
from src.engines.graph_topic import graph_topic_lesson
from src.engines.graph_spec import build_graph


def _valid(lesson):
    assert lesson is not None
    validate_lesson(lesson)
    assert len(lesson["steps"]) >= 2


def test_chemistry_equation_balancing():
    lesson = chem_lesson("H2 + O2 -> H2O")
    _valid(lesson)
    assert "রাসায়নিক সমীকরণ" in lesson["title"]
    assert any("2H₂ + O₂" in step.get("text", "") or "2H2 + O2" in step.get("text", "") for step in lesson["steps"])


def test_physics_projectile_lesson_uses_pure_python_fallback(monkeypatch):
    import src.engines.physics_lesson as engine
    monkeypatch.setattr(engine, "pymunk", None)
    lesson = physics_lesson("প্রক্ষেপক গতি 20 m/s বেগে 30 ডিগ্রি কোণে")
    _valid(lesson)
    assert "প্রক্ষেপক গতি" in lesson["title"]
    assert any("পাল্লা" in (step.get("say", "") + step.get("text", "")) for step in lesson["steps"])


def test_linear_equation_engine():
    lesson = equation_lesson("2x + 3 = 11")
    _valid(lesson)
    joined = " ".join(step.get("text", "") for step in lesson["steps"])
    assert "x = 4" in joined


def test_quadratic_engine():
    lesson = quadratic_lesson("x^2 - 5x + 6 = 0")
    _valid(lesson)
    joined = " ".join(step.get("text", "") for step in lesson["steps"])
    assert "x = 2" in joined
    assert "x = 3" in joined


def test_graph_engine_and_safe_expression_validation():
    lesson = graph_topic_lesson("y = x^2 - 3x + 2")
    _valid(lesson)
    assert build_graph("x**2") is not None
    assert build_graph("__import__('os').system('echo unsafe')") is None
