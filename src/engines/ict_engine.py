"""Safe ICT utility engine: positional number-base conversion and Boolean truth tables."""
from __future__ import annotations
import itertools
import re
from typing import Any

_BASES = {"binary": 2, "bin": 2, "বাইনারি": 2, "decimal": 10, "dec": 10, "দশমিক": 10,
          "octal": 8, "oct": 8, "অক্টাল": 8, "hexadecimal": 16, "hex": 16, "হেক্সাডেসিমাল": 16}


class ICTEngine:
    VERSION = "1.0"

    def execute(self, question: str) -> dict[str, Any]:
        q = str(question or "").strip().lower()
        if not q or len(q) > 6000:
            return {"ok": False, "error": "Question must contain 1–6000 characters."}
        m = re.search(r"\b(?:convert|রূপান্তর)\s+([0-9a-f]+)\s+(?:from\s+)?(binary|bin|decimal|dec|octal|oct|hexadecimal|hex)\s+to\s+(binary|bin|decimal|dec|octal|oct|hexadecimal|hex)\b", q, re.I)
        if not m:
            return {"ok": False, "error": "Use a clear conversion request, e.g. 'Convert 1011 from binary to decimal'."}
        numeral, source_name, target_name = m.groups()
        source_base, target_base = _BASES[source_name.lower()], _BASES[target_name.lower()]
        try:
            value = int(numeral, source_base)
        except ValueError:
            return {"ok": False, "error": f"{numeral} is not a valid base-{source_base} numeral."}
        converted = {2: format(value, "b"), 8: format(value, "o"),
                     10: str(value), 16: format(value, "X")}[target_base]
        return {"ok": True, "engine": "ict", "version": self.VERSION,
                "operation": "number_base_conversion",
                "result": {"input": numeral.upper(), "source_base": source_base,
                           "decimal_value": value, "target_base": target_base,
                           "converted": converted},
                "steps": [f"Interpret {numeral.upper()} as a base-{source_base} numeral.",
                          f"Convert to decimal: {value}.",
                          f"Express {value} in base {target_base}: {converted}."]}
