"""
Graph Renderer
==============

Plotly ব্যবহার করে ইন্টারঅ্যাক্টিভ গ্রাফ তৈরি করে।
"""

import logging
import sys
from typing import Optional, List, Tuple
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

# প্রজেক্ট রুট পাথ যোগ করি (৪টি parent সঠিক)
project_root = Path(__file__).parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.subjects.math.solvers.equation import EquationSolution, CalculationStep

logger = logging.getLogger(__name__)
BANGLA_FONT = "Nirmala UI, Noto Sans Bengali, SolaimanLipi, Arial"


@dataclass
class GraphConfig:
    """গ্রাফের কনফিগারেশন"""
    height: int = 520
    line_color: str = "#006a4e"
    line_width: int = 4
    point_color: str = "#ffc107"
    point_size: int = 11
    pen_color: str = "#f42a41"
    pen_size: int = 17
    grid_color: str = "#e6e6e6"
    background_color: str = "white"
    text_color: str = "#111111"
    font_size: int = 14


class RenderError(Exception):
    """গ্রাফ রেন্ডারিং এরর"""
    pass


class GraphRenderer:
    """গ্রাফ রেন্ডারার"""
    
    def __init__(self, config: Optional[GraphConfig] = None):
        self.config = config or GraphConfig()
        logger.info("GraphRenderer initialized")
    
    def render(
        self,
        solution: EquationSolution,
        current_step: Optional[int] = None,
        show_pen: bool = True
    ) -> go.Figure:
        """সমাধান থেকে গ্রাফ তৈরি করে"""
        try:
            logger.info(f"Rendering graph for {solution.equation_type.value}")
            
            x_vals, y_vals = self._generate_curve_data(solution)
            fig = go.Figure()
            
            self._add_curve(fig, x_vals, y_vals)
            
            if current_step is not None:
                points = self._get_points_up_to_step(solution, current_step)
            else:
                points = self._get_all_points(solution)
            
            self._add_points(fig, points)
            
            if show_pen and current_step is not None:
                pen_pos = self._get_pen_position(solution, current_step)
                if pen_pos:
                    self._add_pen(fig, pen_pos)
            
            self._setup_layout(fig, solution)
            
            logger.info("Graph rendered successfully")
            return fig
            
        except Exception as e:
            logger.error(f"Render error: {e}")
            raise RenderError(f"গ্রাফ তৈরি করতে ব্যর্থ: {e}")
    
    def _generate_curve_data(self, solution: EquationSolution) -> Tuple[np.ndarray, np.ndarray]:
        """রেখার জন্য x ও y ডেটা তৈরি করে"""
        x0, x1 = solution.x_range
        x_vals = np.linspace(x0, x1, 400)
        y_vals = []
        
        x_symbol = list(solution.expression.free_symbols)[0]
        
        for x in x_vals:
            try:
                y = float(solution.expression.subs(x_symbol, x))
                y_vals.append(y if np.isfinite(y) else np.nan)
            except Exception:
                y_vals.append(np.nan)
        
        return x_vals, np.array(y_vals, dtype=float)
    
    def _add_curve(self, fig: go.Figure, x_vals: np.ndarray, y_vals: np.ndarray):
        """রেখা যোগ করে"""
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=y_vals,
            mode="lines",
            line=dict(color=self.config.line_color, width=self.config.line_width),
            name="লেখচিত্র",
            hovertemplate="x=%{x:.2f}<br>y=%{y:.2f}<extra></extra>"
        ))
    
    def _get_all_points(self, solution: EquationSolution) -> List[Tuple[float, float]]:
        """সব গুরুত্বপূর্ণ বিন্দু ফেরত দেয়"""
        points = []
        
        if solution.vertex:
            points.append(solution.vertex)
        
        for root in solution.roots:
            points.append((root, 0.0))
        
        for step in solution.steps:
            if step.x_value is not None and step.y_value is not None:
                points.append((step.x_value, step.y_value))
        
        unique_points = []
        seen = set()
        for p in points:
            key = (round(p[0], 2), round(p[1], 2))
            if key not in seen:
                seen.add(key)
                unique_points.append(p)
        
        return unique_points
    
    def _get_points_up_to_step(self, solution: EquationSolution, current_step: int) -> List[Tuple[float, float]]:
        """নির্দিষ্ট ধাপ পর্যন্ত বিন্দু ফেরত দেয়"""
        points = []
        
        for i, step in enumerate(solution.steps):
            if i > current_step:
                break
            if step.x_value is not None and step.y_value is not None:
                points.append((step.x_value, step.y_value))
        
        return points
    
    def _get_pen_position(self, solution: EquationSolution, current_step: int) -> Optional[Tuple[float, float]]:
        """কলমের অবস্থান ফেরত দেয়"""
        if 0 <= current_step < len(solution.steps):
            step = solution.steps[current_step]
            if step.x_value is not None and step.y_value is not None:
                return (step.x_value, step.y_value)
        return None
    
    def _add_points(self, fig: go.Figure, points: List[Tuple[float, float]]):
        """গুরুত্বপূর্ণ বিন্দু যোগ করে"""
        if not points:
            return
        
        x_coords = [p[0] for p in points]
        y_coords = [p[1] for p in points]
        labels = [f"({p[0]:.2f}, {p[1]:.2f})" for p in points]
        
        fig.add_trace(go.Scatter(
            x=x_coords,
            y=y_coords,
            mode="markers+text",
            text=labels,
            textposition="bottom center",
            textfont=dict(size=12, family=BANGLA_FONT, color=self.config.text_color),
            marker=dict(
                size=self.config.point_size,
                color=self.config.point_color,
                symbol="diamond",
                line=dict(width=2, color=self.config.line_color)
            ),
            name="বিন্দু",
            hoverinfo="skip"
        ))
    
    def _add_pen(self, fig: go.Figure, position: Tuple[float, float]):
        """কলম যোগ করে"""
        fig.add_trace(go.Scatter(
            x=[position[0]],
            y=[position[1]],
            mode="markers+text",
            text=["✍"],
            textposition="top center",
            textfont=dict(size=26, color=self.config.pen_color, family=BANGLA_FONT),
            marker=dict(
                size=self.config.pen_size,
                color=self.config.pen_color,
                line=dict(width=2, color="white")
            ),
            name="কলম",
            showlegend=False,
            hoverinfo="skip"
        ))
    
    def _setup_layout(self, fig: go.Figure, solution: EquationSolution):
        """লেআউট সেটআপ করে"""
        x0, x1 = solution.x_range
        x_vals = np.linspace(x0, x1, 400)
        y_vals = []
        
        x_symbol = list(solution.expression.free_symbols)[0]
        
        for x in x_vals:
            try:
                y = float(solution.expression.subs(x_symbol, x))
                if np.isfinite(y):
                    y_vals.append(y)
            except Exception:
                pass
        
        if y_vals:
            y_min, y_max = min(y_vals), max(y_vals)
            y_pad = max(1.0, (y_max - y_min) * 0.15)
            y_range = [y_min - y_pad, y_max + y_pad]
        else:
            y_range = [-10, 10]
        
        fig.update_layout(
            font=dict(family=BANGLA_FONT, size=self.config.font_size, color=self.config.text_color),
            plot_bgcolor=self.config.background_color,
            paper_bgcolor=self.config.background_color,
            height=self.config.height,
            margin=dict(l=55, r=30, t=30, b=50),
            xaxis=dict(
                range=[x0, x1],
                title="X অক্ষ",
                showgrid=True,
                gridcolor=self.config.grid_color,
                zeroline=True,
                zerolinecolor=self.config.text_color,
                zerolinewidth=2
            ),
            yaxis=dict(
                range=y_range,
                title="Y অক্ষ",
                showgrid=True,
                gridcolor=self.config.grid_color,
                zeroline=True,
                zerolinecolor=self.config.text_color,
                zerolinewidth=2
            ),
            showlegend=False,
            hovermode="closest"
        )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    from src.subjects.math.solvers.equation import EquationSolver
    
    print("\n" + "="*60)
    print("গ্রাফ রেন্ডারার টেস্ট")
    print("="*60)
    
    solver = EquationSolver()
    solution = solver.solve("y = x^2 - 3x + 2")
    
    renderer = GraphRenderer()
    fig = renderer.render(solution)
    
    output_file = "test_graph.html"
    fig.write_html(output_file)
    print(f"\n✅ গ্রাফ তৈরি হয়েছে: {output_file}")
