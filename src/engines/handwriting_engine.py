import base64
import binascii
import json

class HandwritingEngine:
    """
    HTML5 Canvas Text Handwriting Engine.
    Strict Rules Compliance:
    1. audio.currentTime is the SOLE clock. Absolutely ZERO setTimeout / setInterval.
    2. Proportional character revelation matching exact audio playback progress.
    3. Minimal blackboard styling: dark slate #1a1a1a, white chalk text, simple yellow pen circle.
    4. No extraneous particles, unrequested libraries, or decorative bloat.
    """

    HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="UTF-8">
<style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
        background: #141416;
        font-family: 'Nirmala UI', 'Segoe UI', -apple-system, sans-serif;
        color: #ffffff;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 10px;
        overflow: hidden;
    }
    .container {
        width: 100%;
        max-width: 820px;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 12px;
    }
    canvas {
        display: block;
        background: #1a1a1a;
        border: 2px solid #00d4aa;
        border-radius: 10px;
        width: 100%;
        height: auto;
        aspect-ratio: 800 / 340;
    }
    audio {
        width: 100%;
        max-width: 800px;
        border-radius: 8px;
        outline: none;
    }
</style>
</head>
<body>
<div class="container">
    <canvas id="board" width="800" height="340"></canvas>
    <audio id="player" src="__AUDIO_SRC__" controls autoplay></audio>
</div>

<script>
    const canvas = document.getElementById('board');
    const ctx = canvas.getContext('2d');
    const player = document.getElementById('player');
    const fullText = __TEXT_JSON__;

    // Calculate lines and total character count
    const lines = fullText.split('\\n');
    let totalChars = 0;
    for (let l of lines) {
        totalChars += l.length;
    }

    /**
     * Master render loop.
     * RULE 1: player.currentTime is the SOLE clock.
     * Absolutely NO setTimeout or setInterval.
     */
    function render() {
        // 1. Clear blackboard
        ctx.fillStyle = "#1a1a1a";
        ctx.fillRect(0, 0, canvas.width, canvas.height);

        // 2. Derive progress SOLELY from audio.currentTime / audio.duration
        let progress = 0;
        if (player && player.duration && player.duration > 0) {
            progress = Math.min(1.0, Math.max(0.0, player.currentTime / player.duration));
        }

        // 3. Characters to reveal proportional to audio progress
        let charsToDraw = Math.floor(progress * totalChars);

        // 4. Render text
        ctx.font = "bold 34px 'Nirmala UI', sans-serif";
        ctx.fillStyle = "#ffffff";
        ctx.textBaseline = "middle";

        const startY = lines.length === 1 ? canvas.height / 2 : 110;
        const lineHeight = 55;
        let penX = 80;
        let penY = startY;

        for (let i = 0; i < lines.length; i++) {
            const line = lines[i];
            const take = Math.min(line.length, Math.max(0, charsToDraw));
            const visibleLine = line.substring(0, take);
            charsToDraw -= line.length;

            const curY = startY + (i * lineHeight);
            ctx.fillText(visibleLine, 80, curY);

            if (take > 0 && take <= line.length && charsToDraw <= 0) {
                penX = 80 + ctx.measureText(visibleLine).width + 6;
                penY = curY;
            }
        }

        // 5. Draw simple pen cursor at exact writing point while audio is playing
        if (progress > 0 && progress < 1.0) {
            ctx.beginPath();
            ctx.arc(penX, penY, 8, 0, Math.PI * 2);
            ctx.fillStyle = "#ffc107";
            ctx.fill();
        }

        requestAnimationFrame(render);
    }

    // Launch render loop
    requestAnimationFrame(render);
</script>
</body>
</html>"""

    @classmethod
    def prepare_step(cls, text: str, audio_b64: str = "") -> dict:
        """Validate handwriting content for embedding in the shared lesson timeline."""
        if not isinstance(text, str):
            text = str(text or "")
        if len(text) > 20000:
            raise ValueError("handwriting text exceeds 20000 characters")
        if audio_b64:
            if not isinstance(audio_b64, str) or len(audio_b64) > 20_000_000:
                raise ValueError("audio_b64 must be a bounded base64 string")
            try:
                base64.b64decode(audio_b64, validate=True)
            except (binascii.Error, ValueError):
                raise ValueError("audio_b64 is not valid base64")
        return {"text": text, "audio": audio_b64}

    @classmethod
    def generate_html(cls, text: str, audio_b64: str = "") -> str:
        payload = cls.prepare_step(text, audio_b64)
        # Escape HTML script delimiters while retaining valid JavaScript JSON.
        text_json = json.dumps(payload["text"], ensure_ascii=False).replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
        audio_src = f"data:audio/mp3;base64,{payload['audio']}" if payload["audio"] else ""
        return cls.HTML_TEMPLATE.replace("__AUDIO_SRC__", audio_src).replace("__TEXT_JSON__", text_json)
