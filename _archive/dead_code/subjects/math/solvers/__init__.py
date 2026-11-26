"""
Math Solvers Package
====================

বিভিন্ন ধরনের গাণিতিক সমস্যা সমাধানকারী।

Solvers:
    - equation: সমীকরণ সমাধান (রৈখিক, দ্বিঘাত, ঘন)
    - algebra: বীজগাণিতিক সরলীকরণ
    - trigonometry: ত্রিকোণমিতি
    - geometry: জ্যামিতি
    - statistics: পরিসংখ্যান
    - calculus: ক্যালকুলাস
"""

from .equation import EquationSolver

__all__ = ["EquationSolver"]