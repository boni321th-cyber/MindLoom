import asyncio, edge_tts, pathlib, base64
out = pathlib.Path("voice_test2"); out.mkdir(exist_ok=True)
variants = {
 "1_biyog_precomposed": "উভয় পাশ থেকে পাঁচ বি\u09DF\u09CB\u0997 করি।",
 "2_biyog_nukta": "উভয় পাশ থেকে পাঁচ বি\u09AF\u09BC\u09CB\u0997 করি।",
 "3_biog": "উভয় পাশ থেকে পাঁচ বিওগ করি।",
 "4_bad": "উভয় পাশ থেকে পাঁচ বাদ দিই।",
 "5_minus": "উভয় পাশ থেকে পাঁচ মাইনাস করি।",
}
voices = ["bn-IN-TanishaaNeural", "bn-BD-NabanitaNeural"]
rows = []
async def main():
    for v in voices:
        for k, t in variants.items():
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
