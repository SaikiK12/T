"""The program that writes the week-end's orders gives, bar after bar, the very orders of R1425's frozen program, and shows nothing before its word."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import check_resting_served as served  # noqa: E402
import run_resting_fwd as fwd  # noqa: E402
import weekend_orders as w  # noqa: E402

START, BARS = pd.Timestamp("2026-07-04"), 12


def walk(p, start, bars):
    """Bar after bar: ask for the orders, then look whether the frozen rule says they were filled."""
    names, c, h, lo, m = fwd.hol.panel(p, start, bars)
    usd, last, taken, out = fwd.dollars(p, start, names, bars + 1), p[p.t < int(pd.Timestamp(start).value // 10 ** 6)].sort_values("t").groupby("coin").c.last(), [], []
    for k in range(1, bars + 1):
        new = []
        for n, side, at in w.waiting(p, start, bars, k, taken):
            i = names.index(n)
            if side * ((lo if side > 0 else h)[i, k] - 1e4 * np.log(at / last[n])) < -fwd.THROUGH and usd[i, k] >= fwd.SMALL:
                new.append((n, side, k, at))
        new = sorted(new)[:fwd.MOST - len(taken)]
        taken += [x[:2] for x in new]
        out += new
    return out


def market(seed, wild=150.):
    r, t = np.random.default_rng(seed), int(START.value // 10 ** 6) + np.arange(-200, BARS + 2) * fwd.BAR
    rows = []
    for i in range(14):
        x = np.exp(np.cumsum(np.r_[0., r.normal(0, wild / 1e4, len(t) - 1)])) * (3. + 40 * i)
        for a, b in zip(t, x):
            up, down = 1 + abs(r.normal(0, .02)), 1 - abs(r.normal(0, .02))
            rows.append((f"C{i:02d}", a, b, b * up, b * down, b, 1e5 if r.random() > .1 else 1., 9))
    return pd.DataFrame(rows, columns="coin t o h l c v n".split())


class Orders(unittest.TestCase):
    def same(self, p, start, bars):
        a, b = walk(p, start, bars), served.orders(p, start, bars)
        self.assertEqual([x[:3] for x in a], [tuple(x[:3]) for x in b])
        np.testing.assert_allclose([x[3] for x in a], [x[4] for x in b], rtol=1e-9)
        return len(a)

    def test_the_frozen_rule_bar_after_bar(self):
        n = [self.same(market(s), START, BARS) for s in range(6)]
        self.assertGreater(min(n), 3)

    def test_nothing_later_is_used(self):
        p = market(1)
        cut = int(START.value // 10 ** 6) + 4 * fwd.BAR
        self.assertEqual(w.waiting(p, START, BARS, 5, [("C01", 1)]), w.waiting(p[p.t < cut], START, BARS, 5, [("C01", 1)]))

    def test_never_more_than_one_line_one_way(self):
        p = market(2)
        for taken, want in (([], [1, -1]), ([("C01", 1)], [-1, -1]), ([("C01", -1)], [1, 1]), ([("C01", 1), ("C02", -1)], [1, -1])):
            got = w.waiting(p, START, BARS, 3, taken)
            self.assertEqual([x[1] for x in got], want)
            self.assertFalse({x[:2] for x in got} & set(taken))

    def test_stops_at_fourteen_and_outside_the_closure(self):
        p = market(2)
        self.assertEqual(w.waiting(p, START, BARS, 3, [(f"X{i}", (-1) ** i) for i in range(14)]), [])
        self.assertEqual(w.waiting(p, START, BARS, 13, []), [])

    def test_ticket(self):
        self.assertEqual(w.ticket(123.4567, 1, 600., 2), (123.45, 4.86))         # a purchase is written lower, a sale higher
        self.assertEqual(w.ticket(123.4567, -1, 600., 2), (123.46, 4.85))
        self.assertEqual(w.ticket(1234.56, -1, 600., 3), (1234.6, .485))
        self.assertEqual(w.ticket(1.234567, 1, 600., 4), (1.23, 487.8048))       # 6 less 4 decimals
        self.assertEqual(w.ticket(123.45, 1, 600., 2)[0], 123.45)                # already a price of the venue
        self.assertEqual(w.ticket(1.15, 1, 600., 4)[0], 1.15)                    # 1.15 x 100 is 114.99999999999999 for a machine
        self.assertEqual(w.ticket(123456.7, 1, 600., 5), (123456., .00486))

    def test_when(self):
        self.assertEqual(w.when("2026-07-01 12:00"), (pd.Timestamp("2026-07-03"), 18, 0))      # 3 July kept as the holiday
        self.assertEqual(w.when("2026-07-11 00:00"), (pd.Timestamp("2026-07-11"), 12, 1))
        self.assertEqual(w.when("2026-07-12 23:59"), (pd.Timestamp("2026-07-11"), 12, 12))
        self.assertEqual(w.when("2026-07-13 00:00"), (pd.Timestamp("2026-07-18"), 12, 0))
        self.assertEqual(w.when("2026-09-07 05:00"), (pd.Timestamp("2026-09-05"), 18, 14))     # Labour Day

    def test_shows_nothing_before_the_word(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "look.txt"
            self.assertFalse(w.allowed(f))
            f.write_text("word (decides): UNDECIDED\nPAYS")
            self.assertFalse(w.allowed(f))
            f.write_text("word (decides): PAYS\n")
            self.assertTrue(w.allowed(f))
        old, w.ask, w.fwd.winter.candles = (w.ask, w.fwd.winter.candles), None, None
        try:
            if not w.allowed():
                with self.assertRaisesRegex(SystemExit, "has not said PAYS"):
                    w.main(["now", "2000"])
        finally:
            w.ask, w.fwd.winter.candles = old


@unittest.skipUnless((ROOT / "data/xyz_4h/seen.parquet").exists(), "private candles absent")
class Past(unittest.TestCase):
    def test_the_49_closures_already_read(self):
        u = set(pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin)
        p = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / "data/xyz_4h").glob("*.parquet"))]).drop_duplicates(["coin", "t"])
        p = p[p.coin.isin(u) & (p.n > 0)]
        self.assertEqual(sum(Orders.same(self, p, *d) for d in fwd.closures("2025-12-05", "2026-11-06")), 265)


if __name__ == "__main__":
    unittest.main()
