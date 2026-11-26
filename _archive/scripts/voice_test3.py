import base64, pathlib
from src.engines.voice_engine import VoiceEngine
v = VoiceEngine()
texts = [
 "উভয় পাশ থেকে পাঁচ বিয়োগ করি।",
 "এখন দুই এক্স সমান ছয়। উভয় পাশকে দুই দিয়ে ভাগ করি।",
]
rows = []
for t in texts:
    f = v.generate_voice(t, "bengali")
    print(t, "->", f)
    if f:
        b = base64.b64encode(pathlib.Path(f).read_bytes()).decode()
        rows.append(f"<p>{t}<br><audio controls src='data:audio/mp3;base64,{b}'></audio></p>")
pathlib.Path("voice_test3.html").write_text("<meta charset='utf-8'><body>" + "".join(rows) + "</body>", encoding="utf-8")
