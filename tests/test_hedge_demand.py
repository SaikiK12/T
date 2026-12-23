"""Known-answer tests for scripts/hedge_demand.py (R862): unlock windowing on a hand-built emission schedule, R179
event spacing, the Fama-MacBeth step and Newey-West error, event-time alignment and placebo dates, the two-way
fixed-effects event regression, the share-of-gap arithmetic and the coin-week cells."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import hedge_demand as hd  # noqa: E402

D = 86400
DAY_MS = D * 1000


def schedule():
    """Team (insiders): 0 before day 10, a cliff of 100 at day 10, then 10 a day to day 20 (200 at day 20, flat
    after). Seed (privateSale): 50 at day 0, 50 more at day 40. Sale (publicSale): 400 at day 0. Treasury
    (noncirculating): 0 until day 30, 100 from day 30. Misc (no category): 50 at day 0."""
    def pts(pairs):
        return [{"timestamp": t * D, "unlocked": u} for t, u in pairs]
    team = [(t, 0) for t in range(0, 10)] + [(10, 100)] + [(t, 100 + 10 * (t - 10)) for t in range(11, 21)]
    return {"categories": {"insiders": ["Team"], "privateSale": ["Seed"], "publicSale": ["Sale"],
                           "noncirculating": ["Treasury"]},
            "documentedData": {"data": [
                {"label": "Team", "data": pts(team)},
                {"label": "Seed", "data": pts([(0, 50), (40, 100)])},
                {"label": "Sale", "data": pts([(0, 400)])},
                {"label": "Treasury", "data": pts([(0, 0), (30, 100)])},
                {"label": "Misc", "data": pts([(0, 50)])}]}}


class TestWindowing(unittest.TestCase):
    def setUp(self):
        self.secs = hd.sections(schedule())

    def test_classes(self):
        self.assertEqual(sorted(c for c, _, _ in self.secs),
                         ["community", "insider", "insider", "other", "treasury"])

    def test_cumulative(self):
        c = hd.cum_unlocked(self.secs, [-1, 0, 9, 10, 15, 20, 25, 40])
        self.assertEqual(c["insider"].tolist(), [0, 50, 50, 150, 200, 250, 250, 300])
        self.assertEqual(c["circ"].tolist(), [0, 500, 500, 600, 650, 700, 700, 850])

    def test_forward_windows(self):
        w = hd.unlock_windows(self.secs, [5, 10, 35], horizons=(10, 30), recent=10)
        # day 5: insiders unlock (5, 15]: cliff 100 at 10 + 5 x 10 = 150 tokens; circ(5) = 500
        self.assertAlmostEqual(w.loc[5, "tok_insider_10"], 150.0)
        self.assertAlmostEqual(w.loc[5, "fwd_insider_10"], 30.0)
        # day 5, 30 days: insiders 200 (Team to 20) ; treasury 100 at 30 -> 20% of circ
        self.assertAlmostEqual(w.loc[5, "tok_insider_30"], 200.0)
        self.assertAlmostEqual(w.loc[5, "fwd_treasury_30"], 20.0)
        self.assertAlmostEqual(w.loc[5, "fwd_community_30"], 0.0)
        # day 10 (cliff already in at the start of the day): (10, 20] -> 100 tokens, circ 600
        self.assertAlmostEqual(w.loc[10, "tok_insider_10"], 100.0)
        self.assertAlmostEqual(w.loc[10, "fwd_insider_10"], 100 / 6)
        # day 35: Seed's 50 at day 40 within (35, 45]; circ(35) = 50+200+400+100+50 = 800
        self.assertAlmostEqual(w.loc[35, "fwd_insider_10"], 100 * 50 / 800)
        # recent 10 days at day 35: treasury 100 at day 30 over circ(25) = 700
        self.assertAlmostEqual(w.loc[35, "rec_treasury_10"], 100 * 100 / 700)
        self.assertAlmostEqual(w.loc[35, "rec_insider_10"], 0.0)

    def test_empty_circ_is_nan(self):
        w = hd.unlock_windows(self.secs, [-5], horizons=(10,), recent=10)
        self.assertTrue(np.isnan(w.loc[-5, "fwd_insider_10"]))

    def test_spaced_events(self):
        cl = {0: (10, 0.02), 5 * DAY_MS: (10, 0.03), 14 * DAY_MS: (1, 0.005), 15 * DAY_MS: (10, 0.01),
              20 * DAY_MS: (10, 0.05)}
        self.assertEqual(hd.spaced_events(cl), [0, 15])


class TestFamaMacBeth(unittest.TestCase):
    def test_exact_slopes(self):
        rng = np.random.default_rng(1)
        x1 = rng.normal(size=20)
        x2 = rng.normal(size=20)
        rows = []
        for wk in range(3):
            p = rng.permutation(20)
            for a, b in zip(x1[p], x2[p]):
                rows.append({"week": wk, "x1": a, "x2": b, "y": 2 + 3 * a - 1 * b + 0.1 * wk})
        df = pd.DataFrame(rows)
        tab, betas = hd.fama_macbeth(df, "y", ["x1", "x2"], "week", standardize=False, lag=1)
        self.assertEqual(len(betas), 3)
        np.testing.assert_allclose(tab["coef"], [3, -1], atol=1e-10)
        tab, _ = hd.fama_macbeth(df, "y", ["x1", "x2"], "week", standardize=True, lag=1)
        np.testing.assert_allclose(tab["coef"], [3 * x1.std(ddof=1), -x2.std(ddof=1)], atol=1e-10)
        np.testing.assert_allclose(tab["per_unit"], [3, -1], atol=1e-10)

    def test_thin_period_skipped(self):
        df = pd.DataFrame({"week": [0] * 10, "x": np.arange(10.0), "y": np.arange(10.0)})
        self.assertIsNone(hd.fm_step(df, "y", ["x"]))

    def test_newey_west(self):
        self.assertAlmostEqual(hd.newey_west_se([1, 2, 3, 4], 1), 0.625)
        self.assertAlmostEqual(hd.newey_west_se([1, 2, 3, 4], 0), np.sqrt(1.25 / 4))


class TestEventTime(unittest.TestCase):
    def test_alignment(self):
        days = np.array([-31, 0, 29, 30, 40, 80, 81])
        tau = hd.event_time(days, [30, 50], lo=-60, hi=30)
        self.assertTrue(np.isnan(tau[0]))         # -31 - 30 = -61 < -60, -31 - 50 = -81
        self.assertEqual(tau[1], -30)             # nearest event 30
        self.assertEqual(tau[2], -1)
        self.assertEqual(tau[3], 0)               # the unlock day itself
        self.assertEqual(tau[4], -10)             # tie between +10 (event 30) and -10 (event 50): upcoming wins
        self.assertEqual(tau[5], 30)              # 80 - 50 = 30, the window's last day
        self.assertTrue(np.isnan(tau[6]))

    def test_no_events(self):
        self.assertTrue(np.all(np.isnan(hd.event_time([1, 2], []))))

    def test_placebo_same_coin(self):
        rng = np.random.default_rng(0)
        pl = hd.placebo_same_coin(rng, np.arange(0, 366), [100, 120], gap=90)
        self.assertEqual(len(pl), 2)
        self.assertTrue(np.all((pl < 10) | (pl > 210)))
        self.assertEqual(len(hd.placebo_same_coin(rng, np.arange(50, 150), [100], gap=90)), 0)

    def test_placebo_same_date(self):
        rng = np.random.default_rng(0)
        span = {"A": (0, 300), "B": (0, 300), "C": (200, 300), "D": (0, 300)}
        out = hd.placebo_same_date(rng, [("A", 100), ("B", 150)], span, gap=90)
        # A's date 100: B has a real event at 150 (50 days away), C's span misses [40, 130] -> only D
        # B's date 150: A has 100 (50 days), C's span meets [90, 180]? no (C starts 200) -> only D
        self.assertEqual(out, {"D": [100, 150]})


class TestEventRegression(unittest.TestCase):
    def test_two_way_fe_recovers_effects(self):
        rng = np.random.default_rng(3)
        coins = [f"c{i}" for i in range(6)]
        rows = [{"coin": c, "day": t} for c in coins for t in range(200) if not (c == "c5" and t < 40)]
        df = pd.DataFrame(rows)
        ev = {"c0": [100], "c1": [150], "c2": [60]}
        X, tau = hd.event_design(df, ev, (hd.PRE, hd.POST))
        a = dict(zip(coins, rng.normal(size=6) * 10))
        g = rng.normal(size=200) * 5
        y = df["coin"].map(a).to_numpy() + g[df["day"].to_numpy()] + 5 * X[:, 0] + 2 * X[:, 1]
        gc, gd = hd.codes(df["coin"]), hd.codes(df["day"])
        gw = hd.codes(df["day"] // 7)
        b, V = hd.event_fit(hd.demean2(y, gc, gd), X, gc, gd, gw)
        np.testing.assert_allclose(b, [5, 2], atol=1e-6)
        self.assertEqual(V.shape, (2, 2))
        self.assertEqual(int(X[:, 0].sum()), 3 * 60)

    def test_demean_balanced(self):
        y = np.arange(12.0) ** 1.5
        g1 = np.repeat(np.arange(3), 4)
        g2 = np.tile(np.arange(4), 3)
        m = y.reshape(3, 4)
        want = (m - m.mean(1, keepdims=True) - m.mean(0, keepdims=True) + m.mean()).ravel()
        np.testing.assert_allclose(hd.demean2(y, g1, g2), want, atol=1e-9)


class TestGapShare(unittest.TestCase):
    def test_split(self):
        gap, k, h, share = hd.gap_split([3.0, 1.0], [1.0, 3.0])
        np.testing.assert_allclose(gap, [4, 4])
        self.assertAlmostEqual(share, 0.5)

    def test_negative_parts(self):
        _, _, _, share = hd.gap_split([-2.0], [5.0])
        self.assertAlmostEqual(share, -2 / 3)          # Kraken charges longs: the HL part carries the gap
        _, _, _, share = hd.gap_split([-2.0], [1.0])
        self.assertTrue(np.isnan(share))               # no positive gap, no share

    def test_cell_share_vector(self):
        s = hd.kraken_share([3.0, -2.0, 1.0, 2.0], [4.0, 3.0, 0.0, -1.0])
        np.testing.assert_allclose(s[:2], [0.75, -2 / 3])
        self.assertTrue(np.all(np.isnan(s[2:])))


class TestWeekly(unittest.TestCase):
    def test_cells(self):
        """One coin-week of 4 days (Mon 2026-01-05 = day 20458) is kept, a 3-day one is dropped; the share is the
        ratio of the week's sums (4 / 8), not a mean of daily ratios; unlock variables come from the first day."""
        rows = []
        for coin, n in (("A", 4), ("B", 3)):
            for i in range(n):
                rows.append({"coin": coin, "day": 20458 + i, "week": 20458, "kept": True,
                             "k_long_bp": [3.0, -1.0, 2.0, 0.0][i], "hl_short_bp": 1.0,
                             "gap_bp": [3.0, -1.0, 2.0, 0.0][i] + 1.0, "hl_prem_bp8": 1.0, "top_net": 0.1,
                             "net_short": -0.3, "oi_usd": 2e6, "short_acc": 100.0, "vol_usd": 5e6, "log_age": 6.0,
                             "n_venues": 9, "close": [2.0, 3.0, 3.0, 3.0][i], "circ": 1e6 - i, "vol30": 0.05,
                             "fwd_insider_30": 1.0, "fwd_insider_60": 2.0, "fwd_insider_90": 5.0 - i,
                             "fwd_treasury_90": 0.0, "fwd_community_90": 0.5, "tok_insider_90": 5e4 - i,
                             "rec_insider_30": 0.0})
        w = hd.weekly(pd.DataFrame(rows))
        self.assertEqual(w["coin"].tolist(), ["A"])
        r = w.iloc[0]
        self.assertEqual(r["days"], 4)
        self.assertAlmostEqual(r["k_long_bp"], 1.0)
        self.assertAlmostEqual(r["kraken_share"], 0.5)
        self.assertAlmostEqual(r["x_fwd90"], np.log1p(5.0))
        self.assertAlmostEqual(r["x_usd90"], np.log1p(5e4 * 2.0))
        self.assertAlmostEqual(r["log_mcap"], np.log(1e6 * 2.0))
        self.assertAlmostEqual(r["log_short_size"], np.log(2e6 / 100.0))


if __name__ == "__main__":
    unittest.main()
