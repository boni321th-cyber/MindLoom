"""Framework-independent lesson orchestration with lazy subject-engine imports."""

from src.core.contracts import validate_lesson


def generate_lesson(managers, subject: str, topic: str, level: str = "beginner"):
    """Generate a matching lesson; never return a fallback for a different subject."""
    subject = (subject or "").strip().lower()
    topic = (topic or "").strip()
    if not topic:
        raise ValueError("A lesson topic is required")

    engine_result = None
    if subject == "math":
        from src.engines.equation_lesson import equation_lesson
        from src.engines.quadratic_lesson import quadratic_lesson
        from src.engines.graph_topic import graph_topic_lesson
        engine_result = equation_lesson(topic, level) or quadratic_lesson(topic, level) or graph_topic_lesson(topic, level)
    elif subject == "physics":
        from src.engines.physics_lesson import physics_lesson
        engine_result = physics_lesson(topic, level)
    elif subject == "chemistry":
        from src.engines.chem_lesson import chem_lesson
        engine_result = chem_lesson(topic, level)
    elif subject in {"science", "biology"}:
        from src.engines.concepts import concept_lesson
        engine_result = concept_lesson(topic, level)
        if not engine_result and subject == "science":
            from src.engines.diagram_lesson import diagram_lesson
            engine_result = diagram_lesson(topic, level, managers.get("ai"))

    if engine_result:
        return validate_lesson(engine_result), "rule"

    ai = managers.get("ai")
    if ai is None:
        raise RuntimeError("AI service is not configured")
    lesson = ai.generate_lesson(subject, topic, "Bengali", level)
    if not lesson or lesson.get("_model") == "fallback":
        raise RuntimeError("No matching lesson could be generated")
    return validate_lesson(lesson), "ai"
