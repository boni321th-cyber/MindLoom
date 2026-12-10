from src.core.contracts import validate_lesson
from src.engines.physics_lesson import _parse, physics_lesson


def test_physics_parser_reads_bangla_projectile_values():
    parsed = _parse("20 m/s বেগে 30° কোণে ছোড়া বল")
    assert parsed == (20.0, False, 30.0, 9.8)


def test_physics_engine_builds_valid_projectile_lesson():
    lesson = physics_lesson("20 m/s বেগে 30° কোণে ছোড়া বল")
    assert lesson is not None
    assert "প্রক্ষেপক গতি" in lesson["title"]
    assert len(lesson["steps"]) >= 5
    assert validate_lesson(lesson) is lesson


def test_physics_engine_converts_kilometres_per_hour():
    lesson = physics_lesson("72 km/h বেগে 45° কোণে নিক্ষেপ")
    assert lesson is not None
    assert any("20" in step.get("text", "") and "m/s" in step.get("text", "") for step in lesson["steps"])


def test_physics_engine_rejects_out_of_range_angle():
    assert physics_lesson("20 m/s বেগে 90° কোণে ছোড়া বল") is None
