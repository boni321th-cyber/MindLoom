import asyncio, edge_tts, pathlib, base64
out = pathlib.Path("voice_test"); out.mkdir(exist_ok=True)
tests = {
 "a_plain": "প্রথমে সমীকরণটি লিখি। উভয় পাশ থেকে পাঁচ বিয়োগ করি।",
 "b_digits": "উভয় পাশে ৫ বিয়োগ করি। তখন ২x = ৬ হয়।",
 "c_spoken": "উভয় পাশ থেকে পাঁচ বিয়োগ করি। তখন দুই এক্স সমান ছয় হয়।",
}
voices = ["bn-BD-NabanitaNeural", "bn-BD-PradeepNeural", "bn-IN-TanishaaNeural"]
rows = []
async def main():
    for v in voices:
        for k, t in tests.items():
            f = out / f"{v}_{k}.mp3"
            try:
                await edge_tts.Communicate(t, v).save(str(f))
                print("ok", f.name, f.stat().st_size)
                b = base64.b64encode(f.read_bytes()).decode()
                rows.append(f"<p>{f.name}<br><audio controls src='data:audio/mp3;base64,{b}'></audio></p>")
            except Exception as e:
                print("FAIL", f.name, str(e)[:100])
asyncio.run(main())
(out / "play.html").write_text("<meta charset='utf-8'><body>" + "".join(rows) + "</body>", encoding="utf-8")
