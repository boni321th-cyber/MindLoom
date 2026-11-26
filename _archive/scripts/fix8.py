import pathlib
def patch(path, pairs):
    p = pathlib.Path(path); s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = s.count(old); print(path, "| matches:", c)
        if c == 1: s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")

patch("src/ai_engine.py", [
    ('3. "draw" MUST be an object with "type": "text" and "content": "text to write on blackboard".',
     '3. "draw" MUST be an object. Normally "type": "text" with "content": "text to write on blackboard". '
     'ONLY for a step that shows the graph of a function of x, use "type": "graph" with "expression" (Python syntax, variable x, for example x**2 - 3*x + 2), numbers "xmin" and "xmax", and a short "content" caption. '
     'Use at most 2 graph steps in a lesson, and only when the topic is about a function or its graph.'),
])

patch("app.py", [
    ("from src.engines.lesson_player import LessonPlayer",
     "from src.engines.lesson_player import LessonPlayer\nfrom src.engines.graph_spec import build_graph"),
    ('    text = draw.get("content", "") if isinstance(draw, dict) else str(draw or "")',
     '''    text = draw.get("content", "") if isinstance(draw, dict) else str(draw or "")
    graph = None
    if isinstance(draw, dict) and draw.get("type") == "graph":
        graph = build_graph(draw.get("expression", ""), draw.get("xmin", -5), draw.get("xmax", 5))
        if not text:
            text = str(draw.get("expression", ""))'''),
    ('    return {"say": say, "text": text, "audio": audio_b64}',
     '    return {"say": say, "text": text, "audio": audio_b64, "graph": graph}'),
])
