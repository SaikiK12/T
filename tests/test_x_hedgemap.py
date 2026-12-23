"""Known-answer tests for scripts/run_x_hedgemap.py (R868 x_hedgemap_v1)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_hedgemap as h  # noqa: E402
from lab import xfund  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from lab import xfund_v3 as v3  # noqa: E402

D0 = h.ms("2024-03-01") // h.DAY          # a UTC day number in 2024-03


def universe(nd=60, f_short=3e-4, f_hl=1e-4, seed=3):
    """One coin on two venues (0 = the short venue, 1 = hyperliquid) with identical random-walk prices, so the
    pair's price PnL is exactly zero; funding settles once a day: f_short on venue 0, f_hl on venue 1."""
    rng = np.random.default_rng(seed)
    p = 10 * np.exp(np.cumsum(rng.normal(0, 0.02, nd)))
    row = []
    for f in (f_short, f_hl):
        fresh = np.ones(nd, bool)
        fresh[0] = False
        row.append(v2.Daily.build(p.copy(), fresh, np.full(nd, f), np.ones(nd, int)))
    return xfund.Universe(["AAAUSDT"], ["binance", "hyperliquid"], [row], 0, nd, 30, 0.9, 20)


class TestOffsets(unittest.TestCase):
    def test_staked_mean_minus_unstaked_median(self):
        # staked A 1, B 3, C 2 -> mean 2; unstaked U0..U9 = 0..9 bp -> median 4.5; offset -2.5 bp/day
        m = h.month_of([D0])[0]
        rows = [("A", 1.0), ("B", 3.0), ("C", 2.0)] + [(f"U{i}", float(i)) for i in range(10)]
        fd = pd.DataFrame({"asset": [a for a, _ in rows], "day": D0, "f_bp": [f for _, f in rows]})
        o = h.offsets(fd, {m: {"A", "B", "C"}})
        self.assertEqual(len(o), 1)
        self.assertAlmostEqual(o.offset.iloc[0], -2.5)
        self.assertEqual((o.n_staked.iloc[0], o.n_unstaked.iloc[0]), (3, 10))

    def test_day_dropped_below_minimum_counts(self):
        m = h.month_of([D0])[0]
        fd = pd.DataFrame({"asset": ["A", "B"] + [f"U{i}" for i in range(10)], "day": D0, "f_bp": 1.0})
        self.assertTrue(h.offsets(fd, {m: {"A", "B"}}).empty)          # 2 staked < 3

    def test_relative_removes_the_coin_cross_venue_median(self):
        # coin X on three venues at 1, 2, 6 bp: median 2 -> relative -1, 0, +4
        fds = [pd.DataFrame({"asset": ["X"], "day": [D0], "f_bp": [f], "venue": [v]})
               for v, f in (("a", 1.0), ("b", 2.0), ("c", 6.0))]
        r = h.relative(fds).set_index("venue").f_bp
        self.assertEqual(r.to_dict(), {"a": -1.0, "b": 0.0, "c": 4.0})


class TestTreatment(unittest.TestCase):
    def test_aliases(self):
        self.assertEqual(h.assets_of("ETH2"), ["ETHUSDT"])
        self.assertEqual(h.assets_of("MATIC"), ["MATICUSDT", "POLUSDT"])
        self.assertEqual(h.mid(1.0, 4.0), 2.5)

    def test_pos_set_start_months(self):
        self.assertNotIn("HYPEUSDT", h.pos_set("2024-12"))
        self.assertIn("HYPEUSDT", h.pos_set("2025-01"))
        self.assertIn("ETHUSDT", h.pos_set("2023-06"))

    @unittest.skipUnless(h.OLD.exists() and h.NEW.exists() and h.TAB26.exists(), "staking data not linked")
    def test_month_uses_the_last_capture_before_its_first_day(self):
        t = h.treatment()
        june, july = set(t[t.month == "2023-06"].asset), set(t[t.month == "2023-07"].asset)
        self.assertIn("ETHUSDT", june)                    # ETH2 in the 2023-01-01 capture
        self.assertNotIn("FLRUSDT", june)                 # FLR first appears in the 2023-06-21 capture
        self.assertIn("FLRUSDT", july)
        self.assertTrue((t[t.month == "2023-06"].source == "capture 2023-01-01").all())


class TestBooks(unittest.TestCase):
    def test_fixed_book_is_long_hl_short_other_and_earns_the_funding_gap(self):
        u = universe()
        allowed = np.ones((u.nd, 1), bool)
        tab, trades = h.run_books(u, allowed, 31)
        self.assertEqual(trades[trades.book == "FIX"].iloc[0]["long"], "hyperliquid")
        self.assertEqual(trades[trades.book == "FIX"].iloc[0]["short"], "binance")
        # held from entry day e: funding (3 - 1) bp on the current notional p_d / p_e of each leg, price PnL 0
        e = int(trades[trades.book == "FIX"].iloc[0]["entry_day"])
        px = u.series[0][1].val
        z = tab[tab.FIX_held == 1]
        exp = 2e-4 * px[z.day.to_numpy()] / px[e]
        self.assertTrue(np.allclose(z.FIX_funding, exp))
        self.assertTrue(np.allclose(z.FIX_gross, exp))
        # per capital of K pairs (2K legs) on a day without trades; deployed capital = the 2 legs held
        quiet = z.FIX_legs.to_numpy() == 0
        self.assertTrue(np.allclose(z["FIX_net_2x"].to_numpy()[quiet], exp[quiet] / (2 * h.K)))
        self.assertTrue(np.allclose(z["FIX_dep_2x"].to_numpy()[quiet], exp[quiet] / 2))
        i = int(np.flatnonzero(z.FIX_legs.to_numpy() == 2)[0])
        self.assertAlmostEqual(z["FIX_net_2x"].iloc[i], (exp[i] - 2 * h.COSTS["2x"]) / (2 * h.K))

    def test_r275_side_follows_the_trailing_mean_and_unstaked_exit(self):
        u = universe(f_short=1e-4, f_hl=6e-4)            # HL pays more: R275 goes long the other venue, short HL
        allowed = np.ones((u.nd, 1), bool)
        allowed[45:] = False                             # the coin leaves the staked set on day 45
        tab, trades = h.run_books(u, allowed, 31)
        r = trades[trades.book == "R275"].iloc[0]
        self.assertEqual((r["long"], r["short"]), ("binance", "hyperliquid"))
        self.assertEqual((r["exit_day"], r["reason"]), (45, "unstaked"))
        f = trades[trades.book == "FIX"].iloc[0]
        self.assertEqual((f["long"], f["short"], f["reason"]), ("hyperliquid", "binance", "unstaked"))
        e = int(f["entry_day"])
        px = u.series[0][1].val
        z = tab[(tab.FIX_held == 1) & (tab.FIX_legs == 0)]
        self.assertTrue(np.allclose(z.FIX_funding, (1e-4 - 6e-4) * px[z.day.to_numpy()] / px[e]))  # pays 5 bp/day

    def test_v3_engine_unchanged_dependency(self):
        self.assertIs(h.v3.Book, v3.Book)


if __name__ == "__main__":
    unittest.main()
