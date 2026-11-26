from src.engines.quadratic_lesson import quadratic_lesson as q
for t in ["2x² - 7x + 3 = 0", "x^2 - 6x + 9 = 0", "x² - 4x + 1 = 0", "x² + 2x + 5 = 0", "(x + 2)(x - 3) = 6", "x/2 + 3/x = 1"]:
    l = q(t, "beginner")
    print("=" * 50, t)
    if not l:
        print("None")
        continue
    for i, s in enumerate(l["steps"], 1):
        print(i, "|", s["text"].replace(chr(10), "  /  "))
