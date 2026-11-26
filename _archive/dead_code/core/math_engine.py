"""
MindLoom Math Engine - True Step-by-Step Teaching Mode
প্রথমে সমাধান করে, যুক্তি দেখায়, তারপর গ্রাফ আঁকে।
"""

import numpy as np
import sympy as sp
import plotly.graph_objects as go

BANGLA_FONT = "Nirmala UI, Noto Sans Bengali, Arial"

class MathEngine:
    def create_teaching_plot(self, plot_data: dict):
        plot_type = plot_data.get("type", "quadratic")
        if plot_type == "quadratic":
            return self._quadratic_step_by_step(plot_data)
        return self._quadratic_step_by_step(plot_data) # Fallback

    def _quadratic_step_by_step(self, data):
        a = data.get("a", 1)
        b = data.get("b", 0)
        c = data.get("c", 0)
        x_range = data.get("x_range", [-5, 5])
        
        # ১. SymPy দিয়ে সত্যিকারের সমাধান বের করা
        x_sym = sp.Symbol('x')
        equation = a*x_sym**2 + b*x_sym + c
        
        teaching_steps = []
        
        # ধাপ ১: সমীকরণটি কী
        eq_text = f"y = {a}x²"
        if b > 0: eq_text += f" + {b}x"
        elif b < 0: eq_text += f" - {abs(b)}x"
        if c > 0: eq_text += f" + {c}"
        elif c < 0: eq_text += f" - {abs(c)}"
        
        teaching_steps.append({
            "x": float(x_range[0]),
            "explanation": f"আমাদের সমীকরণটি হলো: {eq_text}। এখন আমরা ধাপে ধাপে এর মান বের করে গ্রাফ আঁকবো।"
        })

        # ধাপ ২: Y-অক্ষের ছেদবিন্দু (x = 0)
        y_at_0 = c
        teaching_steps.append({
            "x": 0.0,
            "explanation": f"প্রথমে, আমরা x = ০ ধরি। তাহলে, y = {a}(০)² + {b}(০) + {c} = {y_at_0}। অর্থাৎ, গ্রাফটি Y-অক্ষকে {y_at_0} বিন্দুতে ছেদ করেছে।"
        })

        # ধাপ ৩: শীর্ষবিন্দু (Vertex)
        if a != 0:
            vertex_x = -b / (2*a)
            vertex_y = a*vertex_x**2 + b*vertex_x + c
            direction = "নিচের দিকে খোলা (সর্বনিম্ন বিন্দু)" if a > 0 else "উপরের দিকে খোলা (সর্বোচ্চ বিন্দু)"
            teaching_steps.append({
                "x": float(vertex_x),
                "explanation": f"এখন শীর্ষবিন্দু বের করি। সূত্র অনুযায়ী x = -b / 2a = {vertex_x:.2f}। এখানে y এর মান {vertex_y:.2f}। যেহেতু a { '>' if a>0 else '<' } ০, তাই এটি একটি {direction} প্যারাবোলা।"
            })

        # ধাপ ৪: মূল বা শিকড় (Roots)
        discriminant = b**2 - 4*a*c
        if discriminant >= 0 and a != 0:
            root1 = (-b + np.sqrt(discriminant)) / (2*a)
            root2 = (-b - np.sqrt(discriminant)) / (2*a)
            
            if float(x_range[0]) <= root1 <= float(x_range[1]):
                teaching_steps.append({
                    "x": float(root1),
                    "explanation": f"এবার X-অক্ষের ছেদবিন্দু বা মূল বের করি। সমাধান করে পাই, x = {root1:.2f}। এই বিন্দুতে y = ০, অর্থাৎ গ্রাফটি X-অক্ষ স্পর্শ করেছে।"
                })
            if abs(root1 - root2) > 0.01 and float(x_range[0]) <= root2 <= float(x_range[1]):
                teaching_steps.append({
                    "x": float(root2),
                    "explanation": f"দ্বিতীয় মূলটি হলো x = {root2:.2f}। এখানেও y = ০।"
                })

        # ধাপ ৫: গ্রাফ অঙ্কন
        teaching_steps.append({
            "x": float(x_range[1]),
            "explanation": f"এখন আমরা এই গুরুত্বপূর্ণ বিন্দুগুলোকে একটি মসৃণ বক্ররেখা (প্যারাবোলা) দিয়ে যুক্ত করবো। দেখুন, কলমটি কীভাবে বিন্দুগুলো অনুসরণ করে রেখাটি আঁকছে।"
        })

        # X এবং Y এর অ্যারে তৈরি করা (Plotting এর জন্য)
        x_vals = np.linspace(x_range[0], x_range[1], 400)
        y_vals = a * x_vals**2 + b * x_vals + c

        return self._build_animated_figure(x_vals, y_vals, teaching_steps, data.get("title", "দ্বিঘাত সমীকরণ"))

    def _build_animated_figure(self, x, y, teaching_steps, title):
        fig = go.Figure()

        # ১. খালি গ্রাফ (শুরুতে কিছুই থাকবে না)
        fig.add_trace(go.Scatter(x=[], y=[], mode="lines", name="গ্রাফ", line=dict(color="#006a4e", width=4)))
        
        # ২. কলম (শুরুতে লুকানো)
        fig.add_trace(go.Scatter(
            x=[], y=[], mode="markers+text", name="কলম",
            marker=dict(size=20, color="#f42a41", symbol="circle", line=dict(width=2, color="white")),
            text=["✍"], textposition="top center", textfont=dict(size=24, color="#f42a41", family=BANGLA_FONT),
            showlegend=False
        ))

        # ৩. ব্যাখ্যা টেক্সট (Annotation)
        fig.add_trace(go.Scatter(
            x=[], y=[], mode="text",
            text=[""], textfont=dict(size=16, color="#111111", family=BANGLA_FONT),
            showlegend=False
        ))

        # ৪. গুরুত্বপূর্ণ বিন্দুগুলো আগে থেকেই হালকা করে দেখানো (Reference এর জন্য)
        ref_x = [step["x"] for step in teaching_steps]
        ref_y = []
        for tx in ref_x:
            idx = np.argmin(np.abs(x - tx))
            ref_y.append(float(y[idx]))
            
        fig.add_trace(go.Scatter(
            x=ref_x, y=ref_y, mode="markers", name="গুরুত্বপূর্ণ বিন্দু",
            marker=dict(size=10, color="#ffc107", symbol="diamond", line=dict(width=2, color="#006a4e")),
            hoverinfo="skip"
        ))

        # ৫. অ্যানিমেশন ফ্রেম তৈরি (Step-by-Step)
        frames = []
        for i, step in enumerate(teaching_steps):
            target_x = step["x"]
            mask = x <= target_x
            frame_x = x[mask]
            frame_y = y[mask]
            
            if len(frame_x) == 0:
                continue
                
            current_y = float(frame_y[-1])
            
            frames.append(go.Frame(
                name=f"step_{i}",
                data=[
                    go.Scatter(x=frame_x, y=frame_y), # রেখা আঁকা
                    go.Scatter(x=[target_x], y=[current_y]), # কলমের অবস্থান
                    go.Scatter(x=[target_x], y=[current_y + 1.5], text=[step["explanation"]]) # ব্যাখ্যা দেখানো
                ],
                traces=[0, 1, 2]
            ))

        fig.frames = frames

        # লেআউট সেটআপ
        fig.update_layout(
            title=dict(text=title, x=0.5, font=dict(size=20, color="#111111", family=BANGLA_FONT)),
            font=dict(size=14, color="#111111", family=BANGLA_FONT),
            xaxis_title="X অক্ষ", yaxis_title="Y অক্ষ",
            plot_bgcolor="white", paper_bgcolor="white",
            height=650, margin=dict(l=60, r=40, t=220, b=60), # উপরে জায়গা বেশি রাখা হয়েছে ব্যাখ্যার জন্য
            xaxis=dict(showgrid=True, gridcolor="#dddddd", zeroline=True, zerolinecolor="#111111"),
            yaxis=dict(showgrid=True, gridcolor="#dddddd", zeroline=True, zerolinecolor="#111111"),
            updatemenus=[{
                "type": "buttons", "direction": "left", "x": 0.02, "y": 1.15,
                "xanchor": "left", "yanchor": "top", "showactive": True,
                "bgcolor": "#f8f9fa", "bordercolor": "#006a4e", "borderwidth": 2,
                "font": dict(size=14, color="#111111", family=BANGLA_FONT),
                "buttons": [
                    {
                        "label": "▶ শিক্ষক মোড চালু", "method": "animate",
                        "args": [None, {"frame": {"duration": 1500, "redraw": True}, "transition": {"duration": 500}, "fromcurrent": True, "mode": "immediate"}]
                    },
                    {
                        "label": "⏸ থামান", "method": "animate",
                        "args": [[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate"}]
                    },
                    {
                        "label": "🔄 শুরু থেকে", "method": "animate",
                        "args": [[frames[0].name] if frames else [None], {"frame": {"duration": 0, "redraw": True}, "mode": "immediate"}]
                    }
                ]
            }]
        )
        
        # App.py এর জন্য মেটাডেটা সংরক্ষণ
        fig._teaching_steps = teaching_steps
        return fig