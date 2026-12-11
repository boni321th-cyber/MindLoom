"""Bounded Mendelian monohybrid and dihybrid cross calculator.

Requires explicit parental genotypes. Assumes complete dominance; dihybrid
crosses additionally assume independent assortment and equal gamete probability.
This is a classroom model, not a predictor of real-world traits.
"""
from __future__ import annotations
import itertools
import re
from collections import Counter


def _canonical_pair(pair: str) -> str:
    return "".join(sorted(pair, key=str.islower))


def _gametes(genotype: str) -> list[str]:
    loci = [genotype[i:i+2] for i in range(0, len(genotype), 2)]
    return ["".join(alleles) for alleles in itertools.product(*[list(pair) for pair in loci])]


class BiologyEngine:
    def execute(self, question: str) -> dict:
        text = str(question or "").strip()
        match = re.search(r"\b([A-Za-z]{2}(?:[A-Za-z]{2})?)\s*[x×]\s*([A-Za-z]{2}(?:[A-Za-z]{2})?)\b", text)
        if not match:
            return {"ok": False, "operation": "genetic_cross",
                    "error": "একটি monohybrid (Aa x Aa) অথবা dihybrid (AaBb x AaBb) cross লিখো।"}
        first, second = match.group(1), match.group(2)
        if len(first) != len(second):
            return {"ok": False, "operation": "genetic_cross",
                    "error": "দুই parent-এর genotype-এ locus-এর সংখ্যা সমান হতে হবে।"}
        locus_count = len(first) // 2
        if locus_count not in (1, 2):
            return {"ok": False, "operation": "genetic_cross",
                    "error": "এই engine সর্বোচ্চ দুইটি gene locus বিশ্লেষণ করে।"}
        for genotype in (first, second):
            for i in range(0, len(genotype), 2):
                pair = genotype[i:i+2]
                if pair[0].casefold() != pair[1].casefold():
                    return {"ok": False, "operation": "genetic_cross",
                            "error": "প্রতিটি locus-এর দুই allele একই gene letter-এর হতে হবে।"}
        for i in range(0, len(first), 2):
            if first[i].casefold() != second[i].casefold():
                return {"ok": False, "operation": "genetic_cross",
                        "error": "দুই parent-এর locus order ও gene letters মিলতে হবে।"}

        gametes_a, gametes_b = _gametes(first), _gametes(second)
        offspring = []
        for ga in gametes_a:
            for gb in gametes_b:
                genotype = "".join(_canonical_pair(ga[i] + gb[i]) for i in range(locus_count))
                offspring.append(genotype)
        counts = dict(sorted(Counter(offspring).items()))
        total = len(offspring)
        phenotype_counts = Counter()
        for genotype, count in Counter(offspring).items():
            phenotype = "".join("dominant" if any(ch.isupper() for ch in genotype[i:i+2]) else "recessive"
                                for i in range(0, len(genotype), 2))
            phenotype_counts[phenotype] += count
        assumption = "Complete dominance at every locus; equal gamete probability."
        if locus_count == 2:
            assumption += " Independent assortment between the two loci."
        return {
            "ok": True, "operation": "genetic_cross",
            "result": {
                "cross_type": "monohybrid" if locus_count == 1 else "dihybrid",
                "parental_genotypes": [first, second],
                "gametes": [gametes_a, gametes_b],
                "offspring": offspring,
                "genotype_counts": counts,
                "genotype_probabilities": {key: value / total for key, value in counts.items()},
                "phenotype_counts_under_complete_dominance": dict(sorted(phenotype_counts.items())),
                "assumption": assumption,
                "outcome_count": total,
            },
            "steps": [
                f"Parent 1 ({first}) gametes: {', '.join(gametes_a)}.",
                f"Parent 2 ({second}) gametes: {', '.join(gametes_b)}.",
                f"Combine all {total} equally likely gamete pairs.",
                "Group offspring by genotype and, under complete dominance, by phenotype.",
                "For a dihybrid cross, independent assortment is an explicit simplifying assumption."
            ]
        }
