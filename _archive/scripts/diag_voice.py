import asyncio, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import edge_tts
from src.engines.voice_engine import VoiceEngine

v = VoiceEngine(cache_dir=tempfile.mkdtemp())
names = "ক খ গ ঘ ঙ চ ছ জ".split()
texts = [f"আজ আমরা এই সমীকরণটি ধাপে ধাপে সমাধান করব, বাক্য {n}। প্রথমে দুই পাশ থেকে পাঁচ বিওগ করি, তাহলে দুই এক্স সমান ছয় হবে।" for n in names]

def engine_size(t):
    t0 = time.time()
    p = v.generate_voice(t, "bengali")
    return (p.stat().st_size if p else 0), round(time.time() - t0, 1)

async def direct_size(t, path):
    await edge_tts.Communicate(v.prepare_text(t), v.voices["bengali"], rate=v.rate, pitch=v.pitch).save(path)
    return Path(path).stat().st_size

with ThreadPoolExecutor(max_workers=4) as ex:
    res = list(ex.map(engine_size, texts))
tmp = Path(tempfile.mkdtemp())
for n, t, (es, secs) in zip(names, texts, res):
    ds = asyncio.run(direct_size(t, str(tmp / "d.mp3")))
    print(n, "| engine:", es, "| direct:", ds, "| secs:", secs, "| TRUNCATED" if es < ds * 0.97 else "")
