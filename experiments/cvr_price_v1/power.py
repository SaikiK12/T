"""How often the frozen word says PAYS, for made-up rights (no real price)."""
import random, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts"))
from run_cvr_price import word, COST, FULL
random.seed(1413)
def one(n, price, full, part, late, still=0.2):
    g, f = [], []
    for _ in range(n):
        size = min(3.0, random.lognormvariate(-1.55, 0.95))       # most the right can pay / cash: median 0.21, a few above 1
        u, p = random.random(), price * random.lognormvariate(-0.18, 0.6)  # price in cents per dollar, mean `price`
        x = 1.0 if u < full else random.uniform(0.1, 0.8) if u < full + part else 0.0
        x *= late
        now = 0.0 if random.random() < still else x                # one right in five is still open and has paid nothing
        w = min(1.0, FULL / size)
        g.append(w * (size * (now - p) / (1 + size * p) - COST))
        f.append(w * (size * ((p if now != x else x) - p) / (1 + size * p) - COST))
    return word(g, f)
print("paid cents (in the end)  price  PAYS  NOTHING  (44 deals, one right in five still open and unpaid, 4,000 draws)")
for full, part in ((0.13, 0.20), (0.20, 0.25), (0.28, 0.27)):
    paid = (full + 0.45 * part) * 0.92
    for price in (paid, 0.15):
        w = [one(44, price, full, part, 0.92) for _ in range(4000)]
        print("%23.0f %6.0f %5.2f %8.2f" % (100 * paid, 100 * price, w.count("PAYS") / 4000, w.count("NOTHING") / 4000))
