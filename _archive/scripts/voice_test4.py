import asyncio, edge_tts, pathlib, base64
out = pathlib.Path("voice_test4"); out.mkdir(exist_ok=True)
V = "bn-IN-TanishaaNeural"
formal = "প্রথমে সমীকরণটি লিখি। উভয় পাশ থেকে পাঁচ বিওগ করি। তাহলে দুই এক্স সমান ছয় হবে।"
spoken = "আচ্ছা, প্রথমে সমীকরণটা লিখে ফেলি। এবার, দুই পাশ থেকেই পাঁচ বিওগ করি। দেখো, তাহলে দুই এক্স সমান ছয় হয়।"
variants = [
 ("1_current",        formal, "-20%", "+0Hz"),
 ("2_rate_-10",       formal, "-10%", "+0Hz"),
 ("3_rate_-5",        formal, "-5%",  "+0Hz"),
 ("4_spoken_-10",     spoken, "-10%", "+0Hz"),
 ("5_spoken_-5",      spoken, "-5%",  "+0Hz"),
 ("6_spoken_-8_pitch", spoken, "-8%", "+3Hz"),
]
rows = []
async def main():
    for name, text, rate, pitch in variants:
        f = out / f"{name}.mp3"
        try:
            await edge_tts.Communicate(text, V, rate=rate, pitch=pitch).save(str(f))
            print("ok", name, f.stat().st_size)
            b = base64.b64encode(f.read_bytes()).decode()
            rows.append(f"<p>{name} (rate {rate}, pitch {pitch})<br><audio controls src='data:audio/mp3;base64,{b}'></audio></p>")
        except Exception as e:
            print("FAIL", name, str(e)[:100])
asyncio.run(main())
(out / "play.html").write_text("<meta charset='utf-8'><body style='font-family:sans-serif'>" + "".join(rows) + "</body>", encoding="utf-8")
