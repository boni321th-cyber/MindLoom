import pathlib
def patch(path, pairs):
    p = pathlib.Path(path); s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = s.count(old); print(path, "| matches:", c)
        if c == 1: s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")

patch("src/engines/voice_engine.py", [
    # সম্পূর্ণ না হলে ফাইল চূড়ান্ত নামে রাখা হবে না
    ("loop.run_until_complete(communicate.save(str(audio_path)))",
     'tmp = str(audio_path) + ".part"\n                loop.run_until_complete(communicate.save(tmp))\n                Path(tmp).replace(audio_path)'),
    ("thread.join(timeout=4.5)", "thread.join(timeout=30)"),
    # গাণিতিক চিহ্ন কথায় বদলানো
    ("    PRONUNCIATION = {",
     "    SYMBOLS = {'=': ' সমান ', '+': ' যোগ ', '×': ' গুণ ', '÷': ' ভাগ ', '−': ' বিওগ ', '²': ' বর্গ '}\n\n    PRONUNCIATION = {"),
    ("        text = text.strip()\n",
     "        text = text.strip()\n        for sym, word in self.SYMBOLS.items():\n            text = text.replace(sym, word)\n"),
])

MEASURE = '''function measure(s) {
  try {
    const bin = atob(s.audio);
    const buf = new Uint8Array(bin.length);
    for (let k = 0; k < bin.length; k++) buf[k] = bin.charCodeAt(k);
    const AC = window.AudioContext || window.webkitAudioContext;
    const ac = new AC();
    ac.decodeAudioData(buf.buffer).then(d => { s.dur = d.duration; ac.close(); }).catch(() => {});
  } catch (e) {}
}
function go(i) { started = true; finished = false; load(i, true); }'''

patch("src/engines/lesson_player.py", [
    ("player.src = 'data:audio/mp3;base64,' + s.audio;",
     "player.src = 'data:audio/mp3;base64,' + s.audio; if (!s.dur) { measure(s); }"),
    ("else if (player.duration > 0) { progress = Math.min(1, Math.max(0, player.currentTime / player.duration)); }",
     "else { const d = s.dur || player.duration; if (d > 0) { progress = Math.min(1, Math.max(0, player.currentTime / (d * 0.9))); } }"),
    ("function go(i) { started = true; finished = false; load(i, true); }", MEASURE),
])
