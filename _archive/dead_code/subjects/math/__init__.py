"""
MindLoom Math Module
====================

গণিত বিষয়ের সম্পূর্ণ মডিউল।

Architecture:
    engine.py      → মূল ইঞ্জিন (সমন্বয়কারী)
    solvers/       → সমস্যা সমাধানকারী
    renderers/     → ভিজ্যুয়ালাইজেশন

Usage:
    >>> from src.subjects.math import MathEngine
    >>> engine = MathEngine()
    >>> result = engine.process("y = x^2 - 3x + 2")
"""

from .engine import MathEngine, MathResult

__all__ = ["MathEngine", "MathResult"]
__version__ = "1.0.0"
