"""Bounded Mendelian monohybrid-cross calculator.

This engine computes inheritance outcomes from explicitly supplied parental
genotypes. It assumes one gene locus and complete dominance (uppercase allele
is dominant); it does not infer real-world traits or biological validity.
"""
from __future__ import annotations
import re
from collections import Counter


class BiologyEngine:
    def execute(self, question: str) -> dict:
        text = str(question or "").strip()
        match = re.search(r"\b([A-Za-z]{2})\s*[x×]\s*([A-Za-z]{2})\b", text)
        if not match:
            return {"ok": False, "operation": "monohybrid_cross",
                    "error": "একটি monohybrid cross লিখো, যেমন Aa x Aa।"}
        first, second = match.group(1), match.group(2)
        locus = first[0].casefold()
        if any(char.casefold() != locus for char in first + second):
            return {"ok": False, "operation": "monohybrid_cross",
                    "error": "এই bounded engine-এ দুই parent-এর allele একই gene locus-এর হতে হবে।"}
        gametes_a, gametes_b = list(first), list(second)
        offspring = []
        for a in gametes_a:
            for b in gametes_b:
                pair = a + b
                canonical = pair.upper() if pair.isupper() else (pair.lower() if pair.islower() else pair.upper() if pair[0].isupper() else pair[::-1].upper()[:1] + pair[::-1].lower()[1:])
                offspring.append(canonical)
        counts = Counter(offspring)
        genotype_counts = dict(sorted(counts.items()))
        dominant = sum(count for genotype, count in counts.items() if any(c.isupper() for c in genotype))
        recessive = len(offspring) - dominant
        return {
            "ok": True, "operation": "monohybrid_cross",
            "result": {
                "parental_genotypes": [first, second],
                "gametes": [gametes_a, gametes_b],
                "offspring": offspring,
                "genotype_counts": genotype_counts,
                "genotype_probabilities": {key: value / 4 for key, value in genotype_counts.items()},
                "phenotype_counts_under_complete_dominance": {
                    "dominant_phenotype": dominant, "recessive_phenotype": recessive
                },
                "assumption": "One gene locus; uppercase allele is dominant; complete dominance; equal gamete probability.",
                "outcome_count": 4,
            },
            "steps": [
                f"Parent 1 ({first}) can contribute: {', '.join(gametes_a)}.",
                f"Parent 2 ({second}) can contribute: {', '.join(gametes_b)}.",
                "Combine each possible gamete pair to form four equally likely offspring outcomes.",
                "Count the genotypes; phenotype grouping uses the stated complete-dominance assumption only."
            ]
        }
