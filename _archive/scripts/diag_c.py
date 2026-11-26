from src.engines.chem_lesson import chem_lesson as c
for t in ["H2 + O2 -> H2O", "C3H8 + O2 -> CO2 + H2O", "Ca(OH)2 + HCl -> CaCl2 + H2O", "Fe + O2 -> Fe2O3", "Al + HCl -> AlCl3 + H2", "H2 + Xx -> H2O", "H2 -> O2"]:
    l = c(t, "beginner")
    print("=" * 50, t)
    if not l:
        print("None")
        continue
    for i, s in enumerate(l["steps"], 1):
        print(i, "W" if s["widget"] else " ", "|", s["text"].replace(chr(10), "  /  "))
