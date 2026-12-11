"""Bounded Mendelian monohybrid and dihybrid cross calculator.

Requires explicit parental genotypes. Assumes complete dominance; dihybrid
crosses additionally assume independent assortment and equal gamete probability.
This is a classroom model, not a predictor of real-world traits.
"""
from __future__ import annotations
import itertools
import math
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
        if re.search(r"photosynthesis", text, re.I):
            matches = [re.search(r"\\bCO2\\s*=\\s*(\\d+(?:\\.\\d+)?(?:e[+-]?\\d+)?)\\s*mol", text, re.I),
                       re.search(r"\\bH2O\\s*=\\s*(\\d+(?:\\.\\d+)?(?:e[+-]?\\d+)?)\\s*mol", text, re.I)]
            if not all(matches):
                return {"ok": False, "operation": "photosynthesis_stoichiometry", "error": "CO2=... mol এবং H2O=... mol দাও।"}
            co2, water = (float(m.group(1)) for m in matches)
            if not all(math.isfinite(v) and v >= 0 for v in (co2, water)):
                return {"ok": False, "operation": "photosynthesis_stoichiometry", "error": "Reactant amounts finite ও non-negative হতে হবে।"}
            glucose = min(co2, water) / 6
            return {"ok": True, "operation": "photosynthesis_stoichiometry", "result": {"co2_mol": co2, "water_mol": water, "limiting_reactant": "CO2" if co2 < water else ("H2O" if water < co2 else "both stoichiometrically equal"), "glucose_max_mol": glucose, "oxygen_max_mol": 6*glucose, "co2_consumed_mol": 6*glucose, "water_consumed_mol": 6*glucose, "balanced_equation": "6 CO2 + 6 H2O + light energy -> C6H12O6 + 6 O2", "assumption": "Ideal overall net reaction; complete conversion; sufficient light energy."}, "steps": ["Use the balanced overall net photosynthesis equation.", "The limiting reactant sets theoretical glucose yield: min(nCO2,nH2O)/6.", "Oxygen yield is six moles per mole of glucose."]}
        if re.search(r"cellular respiration|aerobic respiration", text, re.I):
            mg = re.search(r"\\bglucose\\s*=\\s*(\\d+(?:\\.\\d+)?(?:e[+-]?\\d+)?)\\s*mol", text, re.I)
            mo = re.search(r"\\bO2\\s*=\\s*(\\d+(?:\\.\\d+)?(?:e[+-]?\\d+)?)\\s*mol", text, re.I)
            if not mg or not mo:
                return {"ok": False, "operation": "cellular_respiration", "error": "glucose=... mol এবং O2=... mol দাও।"}
            glucose, oxygen = float(mg.group(1)), float(mo.group(1))
            if not all(math.isfinite(v) and v >= 0 for v in (glucose, oxygen)):
                return {"ok": False, "operation": "cellular_respiration", "error": "Reactant amounts finite ও non-negative হতে হবে।"}
            reacted = min(glucose, oxygen/6)
            return {"ok": True, "operation": "cellular_respiration", "result": {"glucose_mol": glucose, "oxygen_mol": oxygen, "limiting_reactant": "glucose" if glucose < oxygen/6 else ("O2" if oxygen/6 < glucose else "both stoichiometrically equal"), "glucose_fully_oxidized_mol": reacted, "co2_produced_mol": 6*reacted, "water_produced_mol": 6*reacted, "atp_estimate_mol_range": [30*reacted, 32*reacted], "balanced_equation": "C6H12O6 + 6 O2 -> 6 CO2 + 6 H2O + energy", "assumption": "Aerobic eukaryotic textbook estimate of 30-32 ATP per glucose; actual yield varies."}, "steps": ["One glucose requires six O2 in the balanced equation.", "Identify the limiting reactant.", "Calculate CO2 and H2O at six moles per mole glucose.", "Estimate ATP as a 30-32 range, not a universal fixed yield."]}
        if re.search(r"osmosis|osmotic pressure|solute potential", text, re.I):
            mi = re.search(r"\\bi\\s*=\\s*(\\d+(?:\\.\\d+)?)", text, re.I)
            mc = re.search(r"\\bC\\s*=\\s*(\\d+(?:\\.\\d+)?)\\s*mol/L", text, re.I)
            mt = re.search(r"\\bT\\s*=\\s*(\\d+(?:\\.\\d+)?)\\s*K", text, re.I)
            if not all((mi, mc, mt)):
                return {"ok": False, "operation": "osmosis_vant_hoff", "error": "i=..., C=... mol/L এবং T=... K দাও।"}
            factor, concentration, temperature = float(mi.group(1)), float(mc.group(1)), float(mt.group(1))
            if not all(math.isfinite(v) for v in (factor, concentration, temperature)) or factor <= 0 or concentration < 0 or temperature <= 0:
                return {"ok": False, "operation": "osmosis_vant_hoff", "error": "i ও T positive, C non-negative finite হতে হবে।"}
            pressure = factor * concentration * 1000 * 8.314462618 * temperature
            return {"ok": True, "operation": "osmosis_vant_hoff", "result": {"van_t_hoff_factor": factor, "concentration_mol_L": concentration, "temperature_K": temperature, "osmotic_pressure_Pa": pressure, "osmotic_pressure_kPa": pressure/1000, "solute_potential_MPa": -pressure/1e6, "model": "Pi = i C R T; Psi_s = -Pi", "assumption": "Ideal dilute solution; pressure potential assumed zero for solute-potential interpretation."}, "steps": ["Read i, molar concentration and absolute temperature.", "Convert mol/L to mol/m3.", "Calculate osmotic pressure Pi = iCRT.", "Solute potential is negative osmotic pressure; total water potential also includes pressure potential."]}
        if re.search(r"\bcell\b.*\b(surface[\s-]*area|surface[\s-]*to[\s-]*volume|SA\s*:\s*V)\b", text, re.I):
            match_cell = re.search(r"\bradius\s*=\s*(\d+(?:\.\d+)?(?:e[+-]?\d+)?)\s*(um|µm|micromet(?:er|re)s?|m)\b", text, re.I)
            if not match_cell:
                return {"ok": False, "operation": "cell_geometry", "error": "একটি spherical cell model-এর জন্য radius=... um অথবা radius=... m দাও।"}
            radius = float(match_cell.group(1))
            unit = match_cell.group(2).lower()
            radius_m = radius * (1e-6 if unit in {"um", "µm", "micrometer", "micrometers"} else 1.0)
            if not math.isfinite(radius_m) or radius_m <= 0:
                return {"ok": False, "operation": "cell_geometry", "error": "Cell radius অবশ্যই positive ও finite হতে হবে।"}
            area = 4 * math.pi * radius_m**2
            volume = (4/3) * math.pi * radius_m**3
            return {"ok": True, "operation": "cell_geometry",
                    "result": {"geometry": "sphere", "radius_m": radius_m,
                               "surface_area_m2": area, "volume_m3": volume,
                               "surface_area_to_volume_per_m": area/volume,
                               "assumption": "Ideal spherical cell; membrane folds and organelles are ignored."},
                    "steps": ["Model the cell as an ideal sphere with the supplied radius.",
                              "Calculate surface area A = 4πr² and volume V = 4πr³/3.",
                              "Calculate surface-area-to-volume ratio A/V = 3/r.",
                              "Interpret the ratio as exchange area available per unit cell volume."]}

        if re.search(r"\b(?:fick|membrane diffusion|diffusion across (?:a )?membrane)\b", text, re.I):
            fields = {key: re.search(pattern, text, re.I) for key, pattern in {
                "diffusion_coefficient_m2_s": r"\bD\s*=\s*(\d+(?:\.\d+)?(?:e[+-]?\d+)?)",
                "area_m2": r"\barea\s*=\s*(\d+(?:\.\d+)?(?:e[+-]?\d+)?)",
                "concentration_difference_mol_m3": r"\b(?:delta\s*C|concentration\s*difference)\s*=\s*(\d+(?:\.\d+)?(?:e[+-]?\d+)?)",
                "thickness_m": r"\b(?:thickness|membrane\s*thickness)\s*=\s*(\d+(?:\.\d+)?(?:e[+-]?\d+)?)"
            }.items()}
            if not all(fields.values()):
                return {"ok": False, "operation": "membrane_diffusion", "error": "Fick model-এর জন্য SI unit-এ D (m²/s), area (m²), delta C (mol/m³), thickness (m) দাও।"}
            values = {key: float(match.group(1)) for key, match in fields.items()}
            D, area, delta_c, thickness = (values[k] for k in ("diffusion_coefficient_m2_s", "area_m2", "concentration_difference_mol_m3", "thickness_m"))
            if not all(math.isfinite(v) for v in values.values()) or min(D, area, thickness) <= 0 or delta_c < 0:
                return {"ok": False, "operation": "membrane_diffusion", "error": "D, area ও thickness positive হতে হবে; concentration difference non-negative হতে হবে।"}
            rate = D * area * delta_c / thickness
            return {"ok": True, "operation": "membrane_diffusion",
                    "result": {**values, "diffusion_rate_mol_s": rate,
                               "model": "rate = D × A × ΔC / thickness",
                               "assumption": "Steady-state one-dimensional diffusion; constant D and planar membrane; SI units."},
                    "steps": ["Read all four explicitly labelled SI inputs.",
                              "Apply Fick's first-law magnitude: rate = D × A × ΔC / thickness.",
                              "Calculate molar transfer rate in mol/s.",
                              "This idealized model omits active transport and membrane-specific permeability effects."]}
        hw_q = re.search(r"\b(?:allele\s+)?q\s*=\s*(0(?:\.\d+)?|1(?:\.0+)?)\b", text, re.I)
        hw_q2 = re.search(r"\brecessive\s+(?:phenotype|trait)\s+frequency\s*=\s*(0(?:\.\d+)?|1(?:\.0+)?)\b", text, re.I)
        if re.search(r"hardy[\s-]*weinberg", text, re.I) and (hw_q or hw_q2):
            supplied = float((hw_q or hw_q2).group(1))
            q = math.sqrt(supplied) if hw_q2 else supplied
            p = 1.0 - q
            frequencies = {"p2_homozygous_dominant": p*p,
                           "2pq_heterozygous_carrier": 2*p*q,
                           "q2_homozygous_recessive": q*q}
            return {"ok": True, "operation": "hardy_weinberg",
                    "result": {"p": p, "q": q, "genotype_frequencies": frequencies,
                               "carrier_frequency": frequencies["2pq_heterozygous_carrier"],
                               "recessive_phenotype_frequency": q*q,
                               "input_kind": "recessive_phenotype_frequency" if hw_q2 else "recessive_allele_frequency",
                               "assumptions": ["Hardy-Weinberg equilibrium", "random mating", "very large population", "no selection, mutation or migration"]},
                    "steps": ["Identify the supplied allele frequency q or recessive phenotype frequency q².",
                              "If q² was supplied, calculate q = square root(q²).",
                              "Calculate p = 1 − q.",
                              "Calculate p², 2pq and q²; verify their sum is 1."]}
        if re.search(r"hardy[\s-]*weinberg", text, re.I):
            return {"ok": False, "operation": "hardy_weinberg", "error": "q=... অথবা recessive phenotype frequency=... (0 থেকে 1) দাও।"}

        mm = {key: re.search(pattern, text, re.I) for key, pattern in {
            "vmax": r"\bV\s*max\s*=\s*(\d+(?:\.\d+)?)",
            "km": r"\bK\s*m\s*=\s*(\d+(?:\.\d+)?)",
            "substrate": r"(?:\[S\]|substrate(?:\s+concentration)?)\s*=\s*(\d+(?:\.\d+)?)"
        }.items()}
        if re.search(r"michaelis[\s-]*menten", text, re.I):
            if not all(mm.values()):
                return {"ok": False, "operation": "michaelis_menten", "error": "Vmax=..., Km=... এবং [S]=... স্পষ্টভাবে দাও।"}
            vmax, km, substrate = (float(mm[k].group(1)) for k in ("vmax", "km", "substrate"))
            if vmax <= 0 or km <= 0 or substrate < 0:
                return {"ok": False, "operation": "michaelis_menten", "error": "Vmax ও Km positive হতে হবে; substrate concentration negative হতে পারবে না।"}
            rate = vmax * substrate / (km + substrate)
            return {"ok": True, "operation": "michaelis_menten",
                    "result": {"vmax": vmax, "km": km, "substrate_concentration": substrate,
                               "initial_rate": rate, "fraction_of_vmax": rate / vmax,
                               "model": "v = Vmax[S] / (Km + [S])"},
                    "steps": ["Read the explicitly labelled Vmax, Km and substrate concentration.",
                              "Substitute into v = Vmax[S] / (Km + [S]).",
                              "Calculate the initial reaction rate and its fraction of Vmax."]}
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
