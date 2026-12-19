import hashlib
import json
import re
from pathlib import Path

from src.engines.concepts import _step

_ICONS = {"sun", "drop", "bubble", "leaf", "hex", "cloud", "rain", "sea", "vapor", "river",
          "heart", "gear", "bolt", "flask", "person", "fire", "sprout", "book"}
_PALETTE = ["#1e88e5", "#43a047", "#fb8c00", "#8e24aa", "#e53935", "#00897b", "#6d4c41"]
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_ID = re.compile(r"^[a-z0-9_]{1,12}$")
_BN = re.compile(r"[\u0980-\u09FF]")
_CACHE = Path("cache/lessons")

# ইংরেজি ধ্বনি বাংলা হরফে লেখা হলে পাঠ্যবইয়ের শব্দে বদলানো
_TERMS = {"ফটোসিন্থেসিস": "সালোকসংশ্লেষণ", "ফটোসিনথেসিস": "সালোকসংশ্লেষণ", "ডিকম্পোজিশন": "পচন",
          "ডিকম্পোজার": "বিয়োজক", "রেসপিরেশন": "শ্বসন", "ইভাপোরেশন": "বাষ্পীভবন", "কনডেনসেশন": "ঘনীভবন",
          "প্রেসিপিটেশন": "বৃষ্টিপাত", "ইকোসিস্টেম": "বাস্তুতন্ত্র", "প্রোডিউসার": "উৎপাদক",
          "কনজিউমার": "খাদক", "ফিক্সেশন": "স্থিরীকরণ", "নাইট্রিফিকেশন": "নাইট্রিফিকেশন"}

_PROMPT = """You are designing a short animated explainer diagram for school students (Bangladesh, Bengali medium).
Topic: __TOPIC__
Student level: __LEVEL__

Return ONLY one JSON object (no markdown). Shape (the content below is only an example of the shape):
{"title":"জলচক্র","intro":"আজ আমরা জানব পানি কীভাবে ঘুরে ঘুরে ফিরে আসে।","overview":"ছবিতে দেখো, পানি সমুদ্র থেকে মেঘে যায় আর বৃষ্টি হয়ে ফেরে।",
"nodes":[{"id":"sea","label":"সমুদ্র","icon":"sea"},{"id":"vap","label":"জলীয় বাষ্প","icon":"vapor"},{"id":"cld","label":"মেঘ","icon":"cloud"}],
"edges":[{"from":"sea","to":"vap","label":"বাষ্পীভবন","step":1},{"from":"vap","to":"cld","label":"ঘনীভবন","step":2},{"from":"cld","to":"sea","label":"বৃষ্টি","step":3}],
"steps":[{"step":1,"say":"..."},{"step":2,"say":"..."},{"step":3,"say":"..."}],
"summary":{"say":"...","lines":["...","..."]}}

Rules:
- Everything the student reads must be in simple Bengali, using the standard Bangladeshi school textbook terms (for example সালোকসংশ্লেষণ, শ্বসন, হৃৎপিণ্ড, বাষ্পীভবন, পচন, বিয়োজক). NEVER write an English word in Bengali letters when a textbook term exists. Name substances properly (কার্বন ডাই-অক্সাইড, not just কার্বন, when you mean CO2).
- Nodes are things, places, materials or stages. Edges are real processes that move or change one into another. Use 3 to 7 nodes and 2 to 12 edges. Every node must appear in at least one edge.
- Include ALL the main pathways of the topic. If the real process has several routes or returns (like the carbon cycle, where plants and animals also return CO2 by respiration), include those edges. Do NOT invent an edge just to close a loop: a food chain, for example, is a one-way flow that starts from the sun/producer.
- If the process is a one-way flow with no loops, arrange it so it fits in at most 3 columns (inputs -> central process -> outputs) with at most 4 nodes per column when possible.
- icon must be one of: sun, drop, bubble, leaf, hex, cloud, rain, sea, vapor, river, heart, gear, bolt, flask, person, fire, sprout, book. Pick an icon only if it really matches the thing (do not use a water drop for soil, a river for an artery). If none fits, use "bubble" and add "text" (max 4 characters, for example CO₂).
- Node label max 28 characters. Edge label max 18 characters and is the name of the process.
- Every edge has an integer "step". Steps start at 1 and are consecutive. Edges that happen together may share a step.
- "steps": one entry for every step number, with "say": one or two short spoken Bengali sentences explaining that step like a friendly teacher. Make every sentence clear about WHO does WHAT.
- "summary": "say" (one or two sentences) and "lines" (2 to 4 short board lines, each at most 44 characters).
- Use only widely accepted textbook facts. Do not include specific numbers, dates or names unless you are certain. If unsure about a detail, leave it out.
"""

_REVIEW = """You are a strict school science teacher. Review the explainer below (a JSON spec for Bengali-medium students) against standard school textbooks.
List only REAL factual errors or misleading oversimplifications, for example a missing main pathway, a wrong direction, a wrong substance, a wrong organ or term. Do not list style issues.
Return ONLY JSON: {"problems":["short description in Bengali", ...]} with at most 4 items, or {"problems":[]} if there are none.

Topic: __TOPIC__
Spec:
__SPEC__
"""


def _fx(t):
    for k, v in _TERMS.items():
        t = t.replace(k, v)
    return t


def _bn_ok(t):
    return len(_BN.findall(t)) >= 6


def _s(v, lo, hi, what):
    if not isinstance(v, str):
        raise ValueError(f"{what}: value must be text")
    t = _fx(re.sub(r"\s+", " ", v).strip())
    if not (lo <= len(t) <= hi):
        raise ValueError(f"{what}: length must be {lo}-{hi} characters (got {len(t)})")
    return t


def _layout(nodes, edges):
    ids = [n["id"] for n in nodes]
    out = {i: [] for i in ids}
    inn = {i: [] for i in ids}
    for e in edges:
        out[e["from"]].append(e["to"])
        inn[e["to"]].append(e["from"])
    indeg = {i: len(inn[i]) for i in ids}
    layer = {i: 0 for i in ids}
    q = [i for i in ids if indeg[i] == 0]
    topo = []
    while q:
        u = q.pop(0)
        topo.append(u)
        for v in out[u]:
            layer[v] = max(layer[v], layer[u] + 1)
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    if len(topo) == len(ids):
        L = max(layer.values()) + 1
        cols = [[] for _ in range(L)]
        for i in ids:
            cols[layer[i]].append(i)
        if 2 <= L <= 3 and all(len(c) <= 4 for c in cols):
            return "free", cols
        return "cycle", topo
    order, seen, cur = [], set(), ids[0]
    while cur not in seen:
        seen.add(cur)
        order.append(cur)
        nxt = [v for v in out[cur] if v not in seen]
        if not nxt:
            break
        cur = nxt[0]
    order += [i for i in ids if i not in seen]
    return "cycle", order


def validate(spec):
    if not isinstance(spec, dict):
        raise ValueError("top level must be a JSON object")
    title = _s(spec.get("title"), 1, 40, "title")
    intro = _s(spec.get("intro"), 15, 260, "intro")
    overview = _s(spec.get("overview"), 15, 300, "overview")
    if not (_bn_ok(intro) and _bn_ok(overview)):
        raise ValueError("intro and overview must be written in Bengali script")
    raw_nodes, raw_edges = spec.get("nodes"), spec.get("edges")
    if not isinstance(raw_nodes, list) or not (3 <= len(raw_nodes) <= 7):
        raise ValueError("nodes: need 3 to 7 items")
    if not isinstance(raw_edges, list) or not (2 <= len(raw_edges) <= 12):
        raise ValueError("edges: need 2 to 12 items")
    nodes, ids = [], set()
    for i, n in enumerate(raw_nodes):
        if not isinstance(n, dict):
            raise ValueError("each node must be an object")
        raw_id = n.get("id")
        if not isinstance(raw_id, str):
            raise ValueError("node id must be text")
        nid = raw_id.strip()
        if not _ID.fullmatch(nid) or nid != raw_id or nid in ids:
            raise ValueError(f"node id '{nid}' is invalid or duplicated (lowercase letters, digits, underscore, max 12)")
        ids.add(nid)
        label = _s(n.get("label"), 1, 28, "node label")
        icon = n.get("icon", "")
        raw_text = n.get("text", "")
        if not isinstance(icon, str) or not isinstance(raw_text, str):
            raise ValueError("node icon and text must be text")
        icon = icon.strip()
        text = _fx(raw_text.strip())[:4]
        if icon not in _ICONS:
            icon = "bubble"
        if icon == "bubble" and not text:
            text = label[:2]
        color = n.get("color")
        if not (isinstance(color, str) and _HEX.match(color)):
            color = _PALETTE[i % len(_PALETTE)]
        nodes.append({"id": nid, "label": label, "icon": icon, "text": text, "bc": color, "color": color})
    edges = []
    for e in raw_edges:
        if not isinstance(e, dict):
            raise ValueError("each edge must be an object")
        a, b = e.get("from"), e.get("to")
        if (not isinstance(a, str) or not isinstance(b, str)
                or a not in ids or b not in ids or a == b):
            raise ValueError(f"edge {a}->{b} refers to unknown or identical nodes")
        step = e.get("step")
        if type(step) is not int:
            raise ValueError("edge step must be an integer")
        edges.append({"from": a, "to": b, "label": _s(e.get("label"), 1, 18, "edge label"), "step": step})
    if {e["from"] for e in edges} | {e["to"] for e in edges} != ids:
        raise ValueError("every node must appear in at least one edge")
    needed = sorted({e["step"] for e in edges})
    if needed != list(range(1, len(needed) + 1)):
        raise ValueError("edge steps must be consecutive integers starting at 1")
    raw_steps = spec.get("steps")
    if not isinstance(raw_steps, list):
        raise ValueError("steps must be a list")
    say = {}
    for st in raw_steps:
        if not isinstance(st, dict):
            raise ValueError("each narration step must be an object")
        k = st.get("step")
        if type(k) is not int or k in say:
            raise ValueError("narration step ids must be unique integers")
        say[k] = _s(st.get("say"), 15, 300, f"step {k} say")
        if not _bn_ok(say[k]):
            raise ValueError(f"step {k} say must be written in Bengali script")
    if set(say) != set(needed):
        raise ValueError("narration steps must exactly match the edge step ids")
    for k in needed:
        if k not in say:
            raise ValueError(f"missing narration for step {k}")
    summ = spec.get("summary")
    if not isinstance(summ, dict):
        raise ValueError("summary must be an object")
    ssay = _s(summ.get("say"), 15, 300, "summary say")
    if not _bn_ok(ssay):
        raise ValueError("summary say must be written in Bengali script")
    raw_lines = summ.get("lines")
    if not isinstance(raw_lines, list) or not 2 <= len(raw_lines) <= 4:
        raise ValueError("summary must contain 2 to 4 board lines")
    lines = [_s(x, 1, 44, "summary line") for x in raw_lines]
    if any(not _bn_ok(line) for line in lines):
        raise ValueError("summary lines must be written in Bengali script")
    mode, arr = _layout(nodes, edges)
    by_id = {n["id"]: n for n in nodes}
    if mode == "cycle":
        nodes = [by_id[i] for i in arr]
    else:
        xs = {2: [120, 680], 3: [95, 400, 705]}[len(arr)]
        deg = {i: 0 for i in ids}
        for e in edges:
            deg[e["from"]] += 1
            deg[e["to"]] += 1
        for c, col in enumerate(arr):
            k = len(col)
            for j, nid in enumerate(col):
                nd = by_id[nid]
                nd["x"] = xs[c]
                nd["y"] = 250 if k == 1 else round(95 + j * 310 / (k - 1))
                if k == 1 and len(arr) == 3 and c == 1 and deg[nid] >= 3:
                    nd["big"] = True
    return {"title": title, "layout": mode, "nodes": nodes, "edges": edges, "intro": intro, "overview": overview,
            "steps": [{"step": k, "say": say[k]} for k in needed], "summary": {"say": ssay, "lines": lines},
            "warnings": []}


def _call(ai, model, messages, temperature=0.3):
    r = ai.client.chat.completions.create(model=model, messages=messages, temperature=temperature,
                                          max_completion_tokens=4000, response_format={"type": "json_object"})
    return r.choices[0].message.content


def _review(ai, model, topic, spec):
    brief = {k: spec[k] for k in ("title", "nodes", "edges", "steps", "summary")}
    brief["nodes"] = [{"id": n["id"], "label": n["label"]} for n in spec["nodes"]]
    prompt = _REVIEW.replace("__TOPIC__", str(topic)).replace("__SPEC__", json.dumps(brief, ensure_ascii=False))
    text = _call(ai, model, [{"role": "system", "content": "You output strictly valid JSON only."},
                             {"role": "user", "content": prompt}], temperature=0)
    probs = json.loads(text).get("problems") or []
    return [re.sub(r"\s+", " ", str(p)).strip()[:160] for p in probs if str(p).strip()][:4]


def generate_spec(topic, level, ai, use_cache=True):
    if not isinstance(topic, str) or not 2 <= len(topic.strip()) <= 60:
        raise ValueError("topic_must_be_2_to_60_characters")
    if level not in ("beginner", "intermediate", "advanced"):
        raise ValueError("unsupported_diagram_level")
    if type(use_cache) is not bool:
        raise ValueError("use_cache_must_be_boolean")
    topic = topic.strip()
    key = hashlib.sha256((topic.casefold() + "|" + level).encode("utf-8")).hexdigest()
    path = _CACHE / f"diag_{key}.json"
    cache_safe = use_cache and not _CACHE.is_symlink()
    if cache_safe and path.is_symlink():
        try:
            path.unlink()
        except OSError:
            cache_safe = False
    if cache_safe and path.is_file():
        try:
            with path.open("rb") as cache_file:
                cached_bytes = cache_file.read(128 * 1024 + 1)
            if cached_bytes and len(cached_bytes) <= 128 * 1024:
                cached = validate(json.loads(cached_bytes.decode("utf-8")))
                cached["warnings"] = []
                return cached
        except (OSError, UnicodeError, ValueError, TypeError, json.JSONDecodeError):
            pass
    if ai is None or getattr(ai, "client", None) is None:
        raise RuntimeError("Groq client not available (check GROQ_API_KEY)")
    models = [m for m in ai.models if "qwen" not in m] or list(ai.models)
    hint = {"beginner": "complete beginner: simplest words, 3 to 5 nodes",
            "intermediate": "intermediate: 4 to 6 nodes, some technical terms explained",
            "advanced": "advanced: up to 7 nodes, precise technical terms"}.get(level, "beginner")
    base = [{"role": "system", "content": "You output strictly valid JSON only."},
            {"role": "user", "content": _PROMPT.replace("__TOPIC__", str(topic)).replace("__LEVEL__", hint)}]
    messages, text, last, best = list(base), "", "unknown", None
    for attempt in range(3):
        model = models[min(attempt // 2, len(models) - 1)]
        try:
            text = _call(ai, model, messages)
            spec = validate(json.loads(text))
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
            messages = base + [{"role": "assistant", "content": text or "{}"},
                               {"role": "user", "content": "That JSON was rejected: " + str(e) + ". Return the corrected full JSON object only."}]
            continue
        try:
            problems = _review(ai, models[0], topic, spec)
        except Exception:
            problems = []
        spec["warnings"] = problems
        best = spec
        if not problems:
            break
        last = "review found problems"
        messages = base + [{"role": "assistant", "content": text},
                           {"role": "user", "content": "A reviewer found these problems: " + "; ".join(problems) +
                            ". Fix them (add missing main pathways, correct directions, substances and terms) and return the corrected full JSON object only."}]
    if best is None:
        raise RuntimeError("could not produce a valid diagram spec: " + last)
    if cache_safe:
        try:
            _CACHE.mkdir(parents=True, exist_ok=True)
            if not _CACHE.is_symlink():
                temporary = path.with_suffix(".tmp")
                if temporary.is_symlink():
                    temporary.unlink()
                temporary.write_text(json.dumps(best, ensure_ascii=False), encoding="utf-8")
                temporary.replace(path)
        except OSError:
            pass
    return best


def diagram_lesson(topic, level="beginner", ai=None):
    if not isinstance(topic, str):
        return None
    t = topic.strip()
    if not (2 <= len(t) <= 60):
        return None
    if not isinstance(level, str) or level not in ("beginner", "intermediate", "advanced"):
        return None
    lv = level
    try:
        spec = generate_spec(t, lv, ai)
    except Exception as e:
        print("[diagram_lesson]", e)
        return None
    did = "gen_" + hashlib.md5((t.lower() + "|" + lv).encode("utf-8")).hexdigest()[:8]
    warn = spec.get("warnings") or []
    S = [_step(spec["intro"], [spec["title"]], "🟡 AI-র লেখা; মানব-যাচাই হয়নি—স্বয়ংক্রিয় পর্যালোচনা তথ্যের সত্যতা নিশ্চিত করে না"),
         _step(spec["overview"], diagram=did, focus=0)]
    for st in spec["steps"]:
        S.append(_step(st["say"], diagram=did, focus=st["step"]))
    S.append(_step(spec["summary"]["say"], spec["summary"]["lines"], "মূল কথা"))
    if warn:
        S.append(_step("এই পাঠের কিছু জায়গা স্বয়ংক্রিয় পর্যালোচনায় সন্দেহজনক পাওয়া গেছে। নিজে নিশ্চিত হতে শিক্ষকের সঙ্গে মিলিয়ে নিয়ো।",
                       ["⚠️ সন্দেহজনক জায়গা:"] + ["• " + w for w in warn[:3]], "স্বয়ংক্রিয় পর্যালোচনা"))
    diag = {"title": spec["title"], "layout": spec["layout"], "nodes": spec["nodes"], "edges": spec["edges"]}
    return {"title": spec["title"], "steps": S,
            "_model": "AI-র ছাঁচ 🟡 অযাচাইকৃত" + (" (⚠️ সতর্কতা আছে)" if warn else ""),
            "_level": lv, "_diagrams": {did: diag}}
