"""
Math Renderers Package
======================

গণিতের ভিজ্যুয়ালাইজেশন রেন্ডারার।

Renderers:
    - graph: Plotly দিয়ে গ্রাফ
    - step: ধাপে ধাপে বোর্ড-স্টাইল দেখানো (ভবিষ্যতে)
"""

from .graph import GraphRenderer, GraphConfig

_all_ = ["GraphRenderer", "GraphConfig"]
