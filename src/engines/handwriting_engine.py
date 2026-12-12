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
    <audio id="player" src="__AUDIO_SRC__" controls preload="metadata"></audio>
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
    let frameId = null;
    function render() {
        frameId = null;
        if (!canvas || !ctx || !player) return;
        ctx.fillStyle = "#1a1a1a";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        const duration = Number.isFinite(player.duration) ? player.duration : 0;
        const progress = duration > 0 ? Math.min(1, Math.max(0, player.currentTime / duration)) : 0;
        let remaining = Math.floor(progress * totalChars);
        ctx.font = "bold 34px 'Nirmala UI', sans-serif";
        ctx.fillStyle = "#ffffff";
        ctx.textBaseline = "middle";
        const startY = lines.length === 1 ? canvas.height / 2 : 110;
        const lineHeight = Math.min(55, (canvas.height - 60) / Math.max(1, lines.length));
        let penX = 80, penY = startY, penVisible = false;
        for (let i = 0; i < lines.length; i++) {
            const line = lines[i];
            const take = Math.min(line.length, Math.max(0, remaining));
            const visibleLine = line.substring(0, take);
            remaining -= take;
            const curY = startY + i * lineHeight;
            ctx.fillText(visibleLine, 80, curY);
            if (take < line.length && !penVisible) {
                penX = Math.min(canvas.width - 12, 80 + ctx.measureText(visibleLine).width + 6);
                penY = curY;
                penVisible = true;
            }
        }
        if (!player.paused && progress < 1 && duration > 0 && penVisible) {
            ctx.beginPath();
            ctx.arc(penX, penY, 8, 0, Math.PI * 2);
            ctx.fillStyle = "#ffc107";
            ctx.fill();
        }
        if (!player.paused && !player.ended) frameId = requestAnimationFrame(render);
    }
    function scheduleRender() {
        if (frameId === null) frameId = requestAnimationFrame(render);
    }
    ["play", "playing", "timeupdate", "seeking", "seeked", "loadedmetadata",
     "durationchange", "pause", "ended"].forEach(name => player.addEventListener(name, scheduleRender));
    document.addEventListener("visibilitychange", () => {
        if (document.hidden && frameId !== null) {
            cancelAnimationFrame(frameId);
            frameId = null;
        } else scheduleRender();
    });
    // Draw once; audio events schedule subsequent frames.
    scheduleRender();
</script>
</body>
</html>"""

    @classmethod
    def generate_html(cls, text: str, audio_b64: str = "") -> str:
        text_json = json.dumps(text or "", ensure_ascii=False)
        audio_src = f"data:audio/mp3;base64,{audio_b64}" if audio_b64 else ""
        return cls.HTML_TEMPLATE.replace("__AUDIO_SRC__", audio_src).replace("__TEXT_JSON__", text_json)
