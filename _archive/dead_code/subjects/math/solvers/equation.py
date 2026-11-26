"""
Equation Solver
===============

বিভিন্ন ধরনের সমীকরণ সমাধান করে।

Supported Types:
    - Linear: y = mx + c
    - Quadratic: y = ax² + bx + c
    - Cubic: y = ax³ + bx² + cx + d
    - System of Equations (ভবিষ্যতে)

Design:
    - SymPy ব্যবহার করে সঠিক গাণিতিক সমাধান
    - ধাপে ধাপে ব্যাখ্যা তৈরি করে
    - বাংলায় ভয়েস-ফ্রেন্ডলি টেক্সট জেনারেট করে

Example:
    >>> solver = EquationSolver()
    >>> result = solver.solve("y = x^2 - 3x + 2")
    >>> print(result.steps)
"""

import logging
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum

import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    implicit_multiplication_application,
    convert_xor,
)

# লগিং সেটআপ
logger = logging.getLogger(__name__)


# ============================================================================
# ডেটা স্ট্রাকচার
# ============================================================================

class EquationType(Enum):
    """সমীকরণের ধরন"""
    LINEAR = "linear"
    QUADRATIC = "quadratic"
    CUBIC = "cubic"
    UNKNOWN = "unknown"


@dataclass
class CalculationStep:
    """একটি গাণিতিক ধাপ"""
    step_number: int
    title: str
    board_text: str  # বোর্ডে কী দেখাবে
    voice_text: str  # ভয়েসে কী বলবে
    tone: str = "explain"  # explain, slow, emphasis, result
    x_value: Optional[float] = None
    y_value: Optional[float] = None
    explanation: Optional[str] = None


@dataclass
class EquationSolution:
    """সমীকরণের সম্পূর্ণ সমাধান"""
    original_input: str
    equation_type: EquationType
    expression: sp.Expr
    coefficients: Dict[str, float]
    steps: List[CalculationStep] = field(default_factory=list)
    roots: List[float] = field(default_factory=list)
    vertex: Optional[Tuple[float, float]] = None
    x_range: Tuple[float, float] = (-5.0, 5.0)
    metadata: Dict[str, Any] = field(default_factory=dict)


# ============================================================================
# কাস্টম এক্সেপশন
# ============================================================================

class EquationError(Exception):
    """সমীকরণ সম্পর্কিত এরর"""
    pass


class ParseError(EquationError):
    """সমীকরণ পার্স করতে ব্যর্থ"""
    pass


class SolveError(EquationError):
    """সমীকরণ সমাধান করতে ব্যর্থ"""
    pass


# ============================================================================
# মূল Solver ক্লাস
# ============================================================================

class EquationSolver:
    """
    সমীকরণ সমাধানকারী।
    
    Attributes:
        x: SymPy symbol (x)
        transformations: SymPy parser transformations
    
    Example:
        >>> solver = EquationSolver()
        >>> solution = solver.solve("y = x^2 - 3x + 2")
        >>> print(f"Type: {solution.equation_type}")
        >>> print(f"Roots: {solution.roots}")
    """
    
    def __init__(self):
        """সলভার ইনিশিয়ালাইজ"""
        self.x = sp.Symbol("x")
        self.transformations = (
            standard_transformations
            + (implicit_multiplication_application, convert_xor)
        )
        logger.info("EquationSolver initialized")
    
    def solve(self, equation_text: str) -> EquationSolution:
        """
        সমীকরণ সমাধান করে।
        
        Args:
            equation_text: সমীকরণের টেক্সট (যেমন: "y = x^2 - 3x + 2")
        
        Returns:
            EquationSolution: সম্পূর্ণ সমাধান
        
        Raises:
            ParseError: সমীকরণ পার্স করতে ব্যর্থ হলে
            SolveError: সমাধান করতে ব্যর্থ হলে
        """
        try:
            logger.info(f"Solving equation: {equation_text}")
            
            # ১. সমীকরণ পার্স করি
            expression = self._parse_equation(equation_text)
            
            # ২. সমীকরণের ধরন চিনি
            eq_type = self._identify_type(expression)
            logger.info(f"Equation type: {eq_type.value}")
            
            # ৩. সহগ বের করি
            coefficients = self._extract_coefficients(expression, eq_type)
            
            # ৪. ধরন অনুযায়ী সমাধান করি
            if eq_type == EquationType.QUADRATIC:
                solution = self._solve_quadratic(expression, coefficients)
            elif eq_type == EquationType.LINEAR:
                solution = self._solve_linear(expression, coefficients)
            else:
                solution = self._solve_generic(expression, coefficients)
            
            solution.original_input = equation_text
            solution.equation_type = eq_type
            solution.expression = expression
            solution.coefficients = coefficients
            
            logger.info(f"Solution completed with {len(solution.steps)} steps")
            return solution
            
        except ParseError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error solving equation: {e}")
            raise SolveError(f"সমীকরণ সমাধান করতে ব্যর্থ: {e}")
    
    def _parse_equation(self, text: str) -> sp.Expr:
        """সমীকরণ পার্স করে SymPy expression তৈরি করে"""
        try:
            text = text.strip()
            
            # "y = ..." বা "f(x) = ..." ফরম্যাট হ্যান্ডল করি
            if "=" in text:
                left, right = text.split("=", 1)
                left = left.strip().lower()
                right = right.strip()
                
                if left in ("y", "f(x)"):
                    source = right
                else:
                    source = f"({left}) - ({right})"
            else:
                source = text
            
            # SymPy দিয়ে পার্স করি
            expression = parse_expr(
                source,
                transformations=self.transformations,
                local_dict={"x": self.x}
            )
            
            # এক্সপ্যান্ড করি
            expression = sp.expand(expression)
            
            logger.debug(f"Parsed expression: {expression}")
            return expression
            
        except Exception as e:
            logger.error(f"Parse error: {e}")
            raise ParseError(f"সমীকরণটি বুঝতে পারছি না: {text}")
    
    def _identify_type(self, expr: sp.Expr) -> EquationType:
        """সমীকরণের ধরন চিনে"""
        try:
            degree = int(sp.degree(expr, self.x))
            
            if degree == 1:
                return EquationType.LINEAR
            elif degree == 2:
                return EquationType.QUADRATIC
            elif degree == 3:
                return EquationType.CUBIC
            else:
                return EquationType.UNKNOWN
        except Exception:
            return EquationType.UNKNOWN
    
    def _extract_coefficients(
        self, 
        expr: sp.Expr, 
        eq_type: EquationType
    ) -> Dict[str, float]:
        """সমীকরণের সহগ বের করে"""
        coeffs = {}
        
        try:
            poly = sp.Poly(expr, self.x)
            
            if eq_type == EquationType.QUADRATIC:
                coeffs["a"] = float(poly.coeff_monomial(self.x**2))
                coeffs["b"] = float(poly.coeff_monomial(self.x))
                coeffs["c"] = float(poly.coeff_monomial(1))
            
            elif eq_type == EquationType.LINEAR:
                coeffs["m"] = float(poly.coeff_monomial(self.x))
                coeffs["c"] = float(poly.coeff_monomial(1))
            
            logger.debug(f"Coefficients: {coeffs}")
            
        except Exception as e:
            logger.warning(f"Could not extract coefficients: {e}")
        
        return coeffs
    
    def _solve_quadratic(
        self, 
        expr: sp.Expr, 
        coeffs: Dict[str, float]
    ) -> EquationSolution:
        """দ্বিঘাত সমীকরণ সমাধান করে"""
        a, b, c = coeffs["a"], coeffs["b"], coeffs["c"]
        
        # শীর্ষবিন্দু
        vx = -b / (2 * a)
        vy = self._evaluate(expr, vx)
        vertex = (vx, vy)
        
        # নিশ্চায়ক
        discriminant = b**2 - 4*a*c
        
        # মূল
        roots = []
        if discriminant > 0:
            r1 = (-b + np.sqrt(discriminant)) / (2*a)
            r2 = (-b - np.sqrt(discriminant)) / (2*a)
            roots = sorted([float(r1), float(r2)])
        elif abs(discriminant) < 1e-9:
            roots = [float(vx)]
        
        # x-রেঞ্জ
        span = max(3, min(6, 3 / max(abs(a), 0.25)))
        x_range = (vx - span, vx + span)
        
        # ধাপ তৈরি করি
        steps = self._generate_quadratic_steps(a, b, c, vx, vy, discriminant, roots)
        
        return EquationSolution(
            original_input="",
            equation_type=EquationType.QUADRATIC,
            expression=expr,
            coefficients=coeffs,
            steps=steps,
            roots=roots,
            vertex=vertex,
            x_range=x_range
        )
    
    def _solve_linear(
        self,
        expr: sp.Expr,
        coeffs: Dict[str, float]
    ) -> EquationSolution:
        """সরলরেখার সমীকরণ সমাধান করে"""
        m, c = coeffs["m"], coeffs["c"]
        
        steps = self._generate_linear_steps(m, c)
        
        return EquationSolution(
            original_input="",
            equation_type=EquationType.LINEAR,
            expression=expr,
            coefficients=coeffs,
            steps=steps,
            roots=[-c/m] if m != 0 else [],
            x_range=(-5.0, 5.0)
        )
    
    def _solve_generic(
        self,
        expr: sp.Expr,
        coeffs: Dict[str, float]
    ) -> EquationSolution:
        """অন্যান্য ফাংশন সমাধান করে"""
        steps = self._generate_generic_steps(expr)
        
        return EquationSolution(
            original_input="",
            equation_type=EquationType.UNKNOWN,
            expression=expr,
            coefficients=coeffs,
            steps=steps,
            x_range=(-5.0, 5.0)
        )
    
    def _evaluate(self, expr: sp.Expr, x_val: float) -> float:
        """x এর মান বসিয়ে y এর মান বের করে"""
        try:
            return float(sp.N(expr.subs(self.x, x_val)))
        except Exception:
            return float('nan')
    
    def _generate_quadratic_steps(
        self,
        a: float,
        b: float,
        c: float,
        vx: float,
        vy: float,
        discriminant: float,
        roots: List[float]
    ) -> List[CalculationStep]:
        """দ্বিঘাত সমীকরণের ধাপ তৈরি করে"""
        steps = []
        step_num = 1
        
        # ধাপ ১: পরিচিতি
        steps.append(CalculationStep(
            step_number=step_num,
            title="সমীকরণ চেনা",
            board_text=f"সমীকরণ: y = {a}x² + {b}x + {c}\n\na = {a}, b = {b}, c = {c}",
            voice_text=f"আমাদের সমীকরণটি হলো, y সমান {a} x এর বর্গ, প্লাস {b} x, প্লাস {c}। এটি একটি দ্বিঘাত সমীকরণ।",
            tone="emphasis"
        ))
        step_num += 1
        
        # ধাপ ২: y-অক্ষের ছেদবিন্দু
        steps.append(CalculationStep(
            step_number=step_num,
            title="y-অক্ষের ছেদবিন্দু",
            board_text=f"x = 0 বসাই:\ny = {a}(0)² + {b}(0) + {c}\ny = {c}\n\nবিন্দু: (0, {c})",
            voice_text=f"প্রথমে x সমান শূন্য বসাই। তাহলে y এর মান হয় {c}। এটি y-অক্ষের ছেদবিন্দু।",
            tone="slow",
            x_value=0.0,
            y_value=c
        ))
        step_num += 1
        
        # ধাপ ৩: শীর্ষবিন্দু
        steps.append(CalculationStep(
            step_number=step_num,
            title="শীর্ষবিন্দু",
            board_text=f"শীর্ষবিন্দু: x = -b/(2a) = {vx:.2f}\ny = {vy:.2f}\n\nবিন্দু: ({vx:.2f}, {vy:.2f})",
            voice_text=f"শীর্ষবিন্দু বের করি। x সমান {vx:.2f}, y সমান {vy:.2f}। এটি প্যারাবোলার {'সর্বনিম্ন' if a > 0 else 'সর্বোচ্চ'} বিন্দু।",
            tone="result",
            x_value=vx,
            y_value=vy
        ))
        step_num += 1
        
        # ধাপ ৪: মূল
        if roots:
            for i, root in enumerate(roots, 1):
                steps.append(CalculationStep(
                    step_number=step_num,
                    title=f"মূল {i}",
                    board_text=f"মূল {i}: x = {root:.2f}, y = 0\n\nবিন্দু: ({root:.2f}, 0)",
                    voice_text=f"মূল {i} হলো x সমান {root:.2f}। এই বিন্দুতে গ্রাফটি x-অক্ষকে ছেদ করেছে।",
                    tone="result",
                    x_value=root,
                    y_value=0.0
                ))
                step_num += 1
        
        return steps
    
    def _generate_linear_steps(
        self,
        m: float,
        c: float
    ) -> List[CalculationStep]:
        """সরলরেখার ধাপ তৈরি করে"""
        steps = []
        
        steps.append(CalculationStep(
            step_number=1,
            title="সরলরেখা চেনা",
            board_text=f"সমীকরণ: y = {m}x + {c}\n\nঢাল (m) = {m}\nছেদক (c) = {c}",
            voice_text=f"এটি একটি সরলরেখা। ঢাল {m}, আর y-অক্ষের ছেদক {c}।",
            tone="emphasis"
        ))
        
        steps.append(CalculationStep(
            step_number=2,
            title="y-অক্ষের ছেদবিন্দু",
            board_text=f"x = 0 বসাই:\ny = {m}(0) + {c}\ny = {c}\n\nবিন্দু: (0, {c})",
            voice_text=f"x সমান শূন্য বসালে y হয় {c}। এটি y-অক্ষের ছেদবিন্দু।",
            tone="slow",
            x_value=0.0,
            y_value=c
        ))
        
        steps.append(CalculationStep(
            step_number=3,
            title="আরেকটি বিন্দু",
            board_text=f"x = 1 বসাই:\ny = {m}(1) + {c}\ny = {m + c}\n\nবিন্দু: (1, {m + c})",
            voice_text=f"x সমান 1 বসালে y হয় {m + c}। এই দুটি বিন্দু দিয়ে সরলরেখা আঁকব।",
            tone="slow",
            x_value=1.0,
            y_value=m + c
        ))
        
        return steps
    
    def _generate_generic_steps(
        self,
        expr: sp.Expr
    ) -> List[CalculationStep]:
        """সাধারণ ফাংশনের ধাপ তৈরি করে"""
        steps = []
        
        steps.append(CalculationStep(
            step_number=1,
            title="ফাংশন",
            board_text=f"ফাংশন: y = {sp.pretty(expr, use_unicode=True)}",
            voice_text="এই ফাংশনটির জন্য আমরা কয়েকটি বিন্দু বের করব।",
            tone="emphasis"
        ))
        
        for i, x_val in enumerate([-2, 0, 2], 2):
            y_val = self._evaluate(expr, x_val)
            steps.append(CalculationStep(
                step_number=i,
                title=f"বিন্দু {i-1}",
                board_text=f"x = {x_val}\ny = {y_val:.2f}\n\nবিন্দু: ({x_val}, {y_val:.2f})",
                voice_text=f"x সমান {x_val} বসালে y হয় {y_val:.2f}।",
                tone="slow",
                x_value=float(x_val),
                y_value=y_val
            ))
        
        return steps


# ============================================================================
# টেস্ট
# ============================================================================

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    solver = EquationSolver()
    
    # টেস্ট ১: দ্বিঘাত
    print("\n" + "="*60)
    print("টেস্ট ১: দ্বিঘাত সমীকরণ")
    print("="*60)
    solution = solver.solve("y = x^2 - 3x + 2")
    print(f"ধরন: {solution.equation_type.value}")
    print(f"মূল: {solution.roots}")
    print(f"শীর্ষবিন্দু: {solution.vertex}")
    print(f"ধাপ সংখ্যা: {len(solution.steps)}")
    
    # টেস্ট ২: সরলরেখা
    print("\n" + "="*60)
    print("টেস্ট ২: সরলরেখা")
    print("="*60)
    solution = solver.solve("y = 2x + 1")
    print(f"ধরন: {solution.equation_type.value}")
    print(f"মূল: {solution.roots}")
    print(f"ধাপ সংখ্যা: {len(solution.steps)}")