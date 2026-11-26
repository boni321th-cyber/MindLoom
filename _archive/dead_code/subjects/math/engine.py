"""
Math Engine
===========

গণিত মডিউলের প্রধান সমন্বয়কারী (Orchestrator)।
"""

import logging
import sys
from typing import Optional
from dataclasses import dataclass
from pathlib import Path

import plotly.graph_objects as go

# প্রজেক্ট রুট পাথ যোগ করি (৪টি parent সঠিক)
project_root = Path(__file__).parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.subjects.math.solvers.equation import EquationSolver, EquationSolution
from src.subjects.math.renderers.graph import GraphRenderer, GraphConfig

logger = logging.getLogger(__name__)


@dataclass
class MathResult:
    """গণিত প্রসেসিংয়ের ফলাফল"""
    original_input: str
    solution: Optional[EquationSolution]
    figure: Optional[go.Figure]
    success: bool = True
    error_message: Optional[str] = None


class MathEngineError(Exception):
    """Math Engine এরর"""
    pass


class MathEngine:
    """গণিত ইঞ্জিন - সমন্বয়কারী"""
    
    def __init__(self):
        self.solver = EquationSolver()
        self.renderer = GraphRenderer()
        logger.info("MathEngine initialized")
    
    def process(
        self,
        equation_text: str,
        current_step: Optional[int] = None,
        show_pen: bool = True
    ) -> MathResult:
        """সমীকরণ প্রসেস করে সম্পূর্ণ ফলাফল দেয়"""
        try:
            logger.info(f"Processing equation: {equation_text}")
            
            solution = self.solver.solve(equation_text)
            figure = self.renderer.render(
                solution,
                current_step=current_step,
                show_pen=show_pen
            )
            
            result = MathResult(
                original_input=equation_text,
                solution=solution,
                figure=figure,
                success=True
            )
            
            logger.info("Processing completed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Processing error: {e}")
            return MathResult(
                original_input=equation_text,
                solution=None,
                figure=None,
                success=False,
                error_message=str(e)
            )
    
    def solve_only(self, equation_text: str) -> EquationSolution:
        """শুধু সমাধান করে (গ্রাফ ছাড়া)"""
        return self.solver.solve(equation_text)
    
    def render_only(
        self,
        solution: EquationSolution,
        current_step: Optional[int] = None,
        show_pen: bool = True
    ) -> go.Figure:
        """শুধু গ্রাফ তৈরি করে (সমাধান ছাড়া)"""
        return self.renderer.render(solution, current_step, show_pen)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("Math Engine টেস্ট")
    print("="*60)
    
    engine = MathEngine()
    
    print("\n🔢 টেস্ট ১: দ্বিঘাত সমীকরণ")
    print("-" * 60)
    result = engine.process("y = x^2 - 3x + 2")
    
    if result.success:
        print(f"✅ সফল!")
        print(f"   ধরন: {result.solution.equation_type.value}")
        print(f"   মূল: {result.solution.roots}")
        print(f"   শীর্ষবিন্দু: {result.solution.vertex}")
        print(f"   ধাপ সংখ্যা: {len(result.solution.steps)}")
        
        output_file = "test_engine_graph.html"
        result.figure.write_html(output_file)
        print(f"   গ্রাফ সেভ হয়েছে: {output_file}")
    else:
        print(f"❌ ব্যর্থ: {result.error_message}")
    
    print("\n📏 টেস্ট ২: সরলরেখা")
    print("-" * 60)
    result = engine.process("y = 2x + 1")
    
    if result.success:
        print(f"✅ সফল!")
        print(f"   ধরন: {result.solution.equation_type.value}")
        print(f"   মূল: {result.solution.roots}")
    else:
        print(f"❌ ব্যর্থ: {result.error_message}")
    
    print("\n" + "="*60)
    print("✅ সব টেস্ট সম্পূর্ণ!")
    print("="*60)
