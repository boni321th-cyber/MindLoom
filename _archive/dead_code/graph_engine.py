import json

class GraphEngine:
    """
    HTML5 Canvas Graph Drawing Animation Generator.
    Produces self-contained, 60fps mathematical coordinate plane visualizations
    with step-by-step curve tracing and critical point detection.
    """
    @classmethod
    def generate_html(cls, graph_type: str = "quadratic", params: dict = None, x_range: list = None, y_range: list = None) -> str:
        if params is None:
            params = {"a": 1, "b": -3, "c": 2}
        if x_range is None:
            x_range = [-5, 5]
        if y_range is None:
            y_range = [-5, 8]

        params_json = json.dumps(params)
        x_min, x_max = x_range[0], x_range[1]
        y_min, y_max = y_range[0], y_range[1]

        return f"""<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="UTF-8">
<style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
        background: #141418;
        font-family: 'Nirmala UI', 'Segoe UI', -apple-system, sans-serif;
        color: #fff;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        min-height: 100vh;
        overflow: hidden;
        padding: 10px;
    }}
    .graph-card {{
        position: relative;
        background: #141416;
        border: 2px solid #00d4aa;
        border-radius: 12px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.6), 0 0 20px rgba(0,212,170,0.25);
        width: 100%;
        max-width: 820px;
        padding: 8px;
        display: flex;
        flex-direction: column;
        align-items: center;
    }}
    canvas {{
        display: block;
        background: #1a1a1a;
        border-radius: 8px;
        width: 100%;
        height: auto;
        aspect-ratio: 800 / 480;
        cursor: crosshair;
        box-shadow: inset 0 0 35px rgba(0,0,0,0.85);
    }}
    .toolbar {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        width: 100%;
        margin-top: 8px;
        padding: 0 4px;
        font-size: 0.85rem;
        color: #94a3b8;
    }}
    .btn {{
        background: #00d4aa;
        color: #111422;
        border: none;
        padding: 6px 14px;
        border-radius: 6px;
        font-weight: 700;
        cursor: pointer;
        transition: transform 0.15s;
    }}
    .btn:hover {{ transform: scale(1.05); }}
</style>
</head>
<body>
<div class="graph-card">
    <canvas id="graphCanvas" width="800" height="480"></canvas>
    <div class="toolbar">
        <span id="coordDisplay">X: 0.00, Y: 0.00</span>
        <button class="btn" onclick="startTrace()">🔄 Replay Graph</button>
    </div>
</div>

<script>
    const canvas = document.getElementById('graphCanvas');
    const ctx = canvas.getContext('2d');
    const graphType = "{graph_type}";
    const params = {params_json};

    let xMin = {x_min}, xMax = {x_max};
    let yMin = {y_min}, yMax = {y_max};

    let drawnPoints = [];
    let progress = 0;
    let isTracing = true;
    let pen = {{ x: 0, y: 0, visible: true }};

    function evalFunc(x) {{
        if (graphType === 'quadratic') {{
            const a = params.a ?? 1;
            const b = params.b ?? 0;
            const c = params.c ?? 0;
            return a * x * x + b * x + c;
        }} else if (graphType === 'linear') {{
            const m = params.m ?? 1;
            const c = params.c ?? 0;
            return m * x + c;
        }} else if (graphType === 'sine') {{
            const A = params.A ?? 2;
            const B = params.B ?? 1;
            return A * Math.sin(B * x);
        }}
        return x;
    }}

    function toCanvasX(x) {{ return ((x - xMin) / (xMax - xMin)) * canvas.width; }}
    function toCanvasY(y) {{ return canvas.height - ((y - yMin) / (yMax - yMin)) * canvas.height; }}
    function toWorldX(cx) {{ return (cx / canvas.width) * (xMax - xMin) + xMin; }}
    function toWorldY(cy) {{ return ((canvas.height - cy) / canvas.height) * (yMax - yMin) + yMin; }}

    function drawAxes() {{
        ctx.fillStyle = '#1a1a1a';
        ctx.fillRect(0, 0, canvas.width, canvas.height);

        // Grid
        ctx.strokeStyle = '#282828';
        ctx.lineWidth = 1;
        for (let x = Math.floor(xMin); x <= xMax; x += 1) {{
            const cx = toCanvasX(x);
            ctx.beginPath(); ctx.moveTo(cx, 0); ctx.lineTo(cx, canvas.height); ctx.stroke();
        }}
        for (let y = Math.floor(yMin); y <= yMax; y += 1) {{
            const cy = toCanvasY(y);
            ctx.beginPath(); ctx.moveTo(0, cy); ctx.lineTo(canvas.width, cy); ctx.stroke();
        }}

        // Major Axes
        const ox = toCanvasX(0);
        const oy = toCanvasY(0);
        ctx.strokeStyle = '#00d4aa';
        ctx.lineWidth = 2.5;

        // X-axis
        if (oy >= 0 && oy <= canvas.height) {{
            ctx.beginPath(); ctx.moveTo(0, oy); ctx.lineTo(canvas.width, oy); ctx.stroke();
        }}
        // Y-axis
        if (ox >= 0 && ox <= canvas.width) {{
            ctx.beginPath(); ctx.moveTo(ox, 0); ctx.lineTo(ox, canvas.height); ctx.stroke();
        }}

        // Tick Labels
        ctx.fillStyle = '#ffffff';
        ctx.font = '11px sans-serif';
        for (let x = Math.floor(xMin); x <= xMax; x += 2) {{
            if (x === 0) continue;
            ctx.fillText(x.toString(), toCanvasX(x) - 4, Math.max(14, Math.min(canvas.height - 6, oy + 14)));
        }}
        for (let y = Math.floor(yMin); y <= yMax; y += 2) {{
            if (y === 0) continue;
            ctx.fillText(y.toString(), Math.max(4, Math.min(canvas.width - 24, ox - 18)), toCanvasY(y) + 4);
        }}
    }}

    function drawCurve() {{
        if (drawnPoints.length < 2) return;
        ctx.save();
        ctx.strokeStyle = '#00d4aa';
        ctx.lineWidth = 3.5;
        ctx.shadowColor = 'rgba(0,212,170,0.5)';
        ctx.shadowBlur = 8;
        ctx.beginPath();
        ctx.moveTo(drawnPoints[0].cx, drawnPoints[0].cy);
        for (let i = 1; i < drawnPoints.length; i++) {{
            ctx.lineTo(drawnPoints[i].cx, drawnPoints[i].cy);
        }}
        ctx.stroke();
        ctx.restore();
    }}

    function drawCriticalPoints() {{
        if (graphType === 'quadratic' && progress >= 0.8) {{
            const a = params.a ?? 1;
            const b = params.b ?? 0;
            const c = params.c ?? 0;
            if (a !== 0) {{
                const vx = -b / (2 * a);
                const vy = a * vx * vx + b * vx + c;
                const vcx = toCanvasX(vx);
                const vcy = toCanvasY(vy);

                ctx.fillStyle = '#ff6b6b';
                ctx.beginPath(); ctx.arc(vcx, vcy, 6, 0, Math.PI * 2); ctx.fill();
                ctx.font = 'bold 12px sans-serif';
                ctx.fillText(`শীর্ষ (${{vx.toFixed(1)}}, ${{vy.toFixed(1)}})`, vcx + 8, vcy - 6);

                // Real Roots
                const disc = b * b - 4 * a * c;
                if (disc >= 0) {{
                    const r1 = (-b + Math.sqrt(disc)) / (2 * a);
                    const r2 = (-b - Math.sqrt(disc)) / (2 * a);
                    ctx.fillStyle = '#ffc107';
                    ctx.beginPath(); ctx.arc(toCanvasX(r1), toCanvasY(0), 5, 0, Math.PI * 2); ctx.fill();
                    ctx.beginPath(); ctx.arc(toCanvasX(r2), toCanvasY(0), 5, 0, Math.PI * 2); ctx.fill();
                }}
            }}
        }}
    }}

    function drawPen() {{
        if (!pen.visible) return;
        ctx.save();
        ctx.shadowColor = '#ffc107';
        ctx.shadowBlur = 12;
        ctx.beginPath();
        ctx.arc(pen.x, pen.y, 10, 0, Math.PI * 2);
        ctx.fillStyle = '#ffc107';
        ctx.fill();
        ctx.strokeStyle = '#ff9800';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.restore();
    }}

    function loop() {{
        if (isTracing) {{
            progress += 0.007;
            if (progress >= 1.0) {{
                progress = 1.0;
                isTracing = false;
                pen.visible = false;
            }}

            const curX = xMin + progress * (xMax - xMin);
            const curY = evalFunc(curX);
            const cx = toCanvasX(curX);
            const cy = toCanvasY(curY);

            drawnPoints.push({{ cx, cy }});
            pen.x = cx;
            pen.y = cy;
        }}

        drawAxes();
        drawCurve();
        drawCriticalPoints();
        drawPen();

        requestAnimationFrame(loop);
    }}

    function startTrace() {{
        progress = 0;
        drawnPoints = [];
        isTracing = true;
        pen.visible = true;
    }}

    canvas.addEventListener('mousemove', (e) => {{
        const rect = canvas.getBoundingClientRect();
        const scaleX = canvas.width / rect.width;
        const scaleY = canvas.height / rect.height;
        const cx = (e.clientX - rect.left) * scaleX;
        const cy = (e.clientY - rect.top) * scaleY;
        const wx = toWorldX(cx);
        const wy = toWorldY(cy);
        document.getElementById('coordDisplay').textContent = `X: ${{wx.toFixed(2)}}, Y: ${{wy.toFixed(2)}}`;
    }});

    window.onload = () => {{
        startTrace();
        requestAnimationFrame(loop);
    }};
</script>
</body>
</html>"""

