"""What a buyer who had cash is paid by a rare share bought cheap (`scripts/measure_twin_gap.py cash`), worked out by hand on made-up quotes."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_twin_gap as G  # noqa: E402
import run_twin_twice as T  # noqa: E402
from test_twin_brazil import FALL, N, days, ln  # noqa: E402

VALUE = {"AAAA3": 200_000, "AAAA4": 900_000, "BBBB3": 200_000, "BBBB4": 900_000}
UP = [10.0] * 210 + [11.0] * (N - 210)                                                        # the other company gains 10% on day 210, both its shares
PATHS = {"AAAA3": FALL, "AAAA4": [20.0] * N, "BBBB3": UP, "BBBB4": UP}


def market(paths, issue=(), value=lambda c, t: VALUE[c]):
    """Rows of made-up quotes, half a percent around the last price; issue: (code, first day of a new unit of price or of a right gone off)."""
    D, new = days(N), dict(issue)
    rows = [dict(date=D[t], code=c, last=x, bid=x * 0.995, ask=x * 1.005, value=float(value(c, t)), issue=int(t >= new.get(c, N))) for c, p in paths.items() for t, x in enumerate(p)]
    return T.Shares(iter(rows), 100_000.0), rows, D


class Cash(unittest.TestCase):
    COST = 2 * 65 + ln(1.005, 1) + ln(1, 0.995)

    def one(self, *a, wild=np.inf, **kw):
        M, rows, D = market(*a, **kw)
        q, book = G.owned(M, G.alone(M, rows, wild), T.hold(M, D[0], D[-1], places=10 ** 6, fee=65.0)["trades"])
        return q, book, D

    def test_a_call_by_hand(self):
        """The rare share falls from 10 to 8 on day 200, is bought on day 203, is back at 10 on day 230 and sold on day 233; the market, the average of the two ordinary shares, gains half of ln(1.1) in between."""
        (q,), book, D = self.one(PATHS)
        self.assertEqual((q["since"], q["to"], q["days"]), (D[203], D[233], 30))
        self.assertAlmostEqual(q["paid"], ln(10, 8) - ln(1.1, 1) / 2 - self.COST, places=6)
        self.assertAlmostEqual(q["net"], ln(10, 8) - self.COST, places=6)
        self.assertAlmostEqual(book.sum(), q["part"] * q["paid"], places=6)
        self.assertAlmostEqual(book[210], -q["part"] * ln(1.1, 1) / 2, places=6)
        self.assertAlmostEqual(book[230], q["part"] * ln(10, 8), places=6)
        self.assertAlmostEqual(book[233], -q["part"] * self.COST, places=6)

    def test_the_share_bought_is_followed_even_when_it_is_no_longer_the_rare_one(self):
        """From day 205 the bought share trades five times as much as the other one, which is the rare one by day 230: the gain is still the bought share's, now one of the two shares that make the market."""
        (q,), _, D = self.one(PATHS, value=lambda c, t: 4_500_000 if c == "AAAA3" and t >= 205 else VALUE[c])
        M, *_ = market(PATHS, value=lambda c, t: 4_500_000 if c == "AAAA3" and t >= 205 else VALUE[c])
        j = M.lines.index(("AAAA3", "AAAA4"))
        self.assertNotEqual(M.side[D.index(q["since"]), j], M.side[229, j])
        self.assertAlmostEqual(q["paid"], ln(10, 8) - ln(10, 8) / 2 - ln(1.1, 1) / 2 - self.COST, places=6)

    def test_a_new_unit_of_price_is_no_gain(self):
        """Both shares of the first company are split in two on day 220: nobody lost half. When the file does not flag it, `wild` does."""
        split = {**PATHS, "AAAA3": [x / (2 if t >= 220 else 1) for t, x in enumerate(FALL)], "AAAA4": [20.0 if t < 220 else 10.0 for t in range(N)]}
        for kw in (dict(issue={"AAAA3": 220, "AAAA4": 220}), dict(wild=4000.0)):
            (q,), *_ = self.one(split, **kw)
            self.assertAlmostEqual(q["paid"], ln(10, 8) - ln(1.1, 1) / 2 - self.COST, places=6)

    def test_a_new_unit_elsewhere_does_not_move_the_market(self):
        """The other company's ordinary share is split in two on day 220 and the file says so: the market does not fall by a third of anything."""
        split = {**PATHS, "BBBB3": [x / (2 if t >= 220 else 1) for t, x in enumerate(UP)], "BBBB4": [x / (2 if t >= 220 else 1) for t, x in enumerate(UP)]}
        q, *_ = self.one(split, issue={"BBBB3": 220, "BBBB4": 220})
        self.assertAlmostEqual(next(x["paid"] for x in q if x["line"][0] == "AAAA3"), ln(10, 8) - ln(1.1, 1) / 2 - self.COST, places=6)

    def test_a_half_place_counts_for_half(self):
        M, rows, D = market(PATHS)
        t = dict(line=("AAAA3", "AAAA4"), side=int(M.side[203, M.lines.index(("AAAA3", "AAAA4"))]), since=D[203], to=D[233], gross=100.0, net=60.0, part=0.5)
        (q,), book = G.owned(M, G.alone(M, rows), [t])
        self.assertAlmostEqual(q["paid"], ln(10, 8) - ln(1.1, 1) / 2 - 40, places=6)
        self.assertAlmostEqual(book.sum(), q["paid"] / 2, places=6)
        self.assertAlmostEqual(book[233], -20, places=6)

    def test_the_market_is_made_of_the_shares_that_were_ordinary_the_day_before(self):
        """The third company's classes trade places on the very day one of them jumps: the market of that day takes the class that was the ordinary one the evening before."""
        paths = {**PATHS, "CCCC3": [5.0] * N, "CCCC4": [5.0] * N}
        vol = lambda c, t: VALUE[c] if c in VALUE else (400_000 if c == "CCCC4" else 300_000 if t < 212 else 60_000_000)
        M, rows, D = market(paths, value=vol)
        j = M.lines.index(("CCCC3", "CCCC4"))
        self.assertEqual((M.side[211, j], M.side[212, j]), (1, -1))
        jump = [dict(r, last=r["last"] * (1.2 if r["code"] == "CCCC3" and r["date"] >= D[212] else 1)) for r in rows]
        self.assertAlmostEqual(G.alone(M, jump)[2][212], 0, places=6)

    def test_what_each_share_does_by_itself(self):
        """On day 230 the rare share gains ln(10/8) while no ordinary share moves; on day 210 the market gains half of ln(1.1): the first company's shares lose that, the second one's gain it."""
        M, rows, _ = market(PATHS)
        rare, plain = G.by_itself(M, rows)
        a, b = M.lines.index(("AAAA3", "AAAA4")), M.lines.index(("BBBB3", "BBBB4"))
        self.assertAlmostEqual(rare[230, a], ln(10, 8), places=6)
        self.assertAlmostEqual(plain[230, a], 0, places=6)
        for x in (rare, plain):
            self.assertAlmostEqual(x[210, a], -ln(1.1, 1) / 2, places=6)
            self.assertAlmostEqual(x[210, b], ln(1.1, 1) / 2, places=6)


class Speed(unittest.TestCase):
    def test_one_day_by_hand(self):
        """Distances 1500, 800, 0, -400, 100 and moves 300, 50, -20, 10, -300: 456,000 - 5 x 400 x 8 = 440,000 over 3,060,000 - 5 x 400 x 400 = 2,260,000; a second day of the same makes the error zero; a day of four lines is left out."""
        x, y = np.array([[1500, 800, 0, -400, 100, 9]] * 3, float), np.array([[300, 50, -20, 10, -300, 9]] * 3, float)
        k = np.array([[1, 1, 1, 1, 1, 0], [1, 1, 1, 1, 1, 0], [1, 1, 1, 1, 0, 0]], bool)
        b, e = G.speed(x, y, k)
        self.assertAlmostEqual(b, 440_000 / 2_260_000)
        self.assertAlmostEqual(e, 0)

    def test_error_by_hand(self):
        """Two days of slopes 2 and 0 and equal weight 10: slope 1, error of the root of (100 + 100) x 2, over 20."""
        x = np.array([[-2, -1, 0, 1, 2]] * 2, float)
        b, e = G.speed(x, np.vstack([2 * x[0], 0 * x[0]]), np.ones((2, 5), bool))
        self.assertAlmostEqual(b, 1)
        self.assertAlmostEqual(e, 20 / 20)


class Law(unittest.TestCase):
    def test_cycle_by_hand(self):
        """A small entry: the way down and back takes about sqrt(2 pi) A, half of it held; at one standard deviation the integral of exp(u^2 / 2) from 0 to 1 is 1.19496."""
        T1, H1 = G.cycle(0.01)
        self.assertAlmostEqual(T1, math.sqrt(2 * math.pi) * 0.01, places=5)
        self.assertAlmostEqual(H1 / T1, 0.5, places=2)
        T1, H1 = G.cycle(1.0)                                                                 # from far out the way back is the short part: about three tenths of the whole
        self.assertTrue(0.25 < H1 / T1 < 0.35)
        self.assertAlmostEqual(G.cycle(1.0)[0], math.sqrt(2 * math.pi) * 1.19496, places=4)


if __name__ == "__main__":
    unittest.main()
