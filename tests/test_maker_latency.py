import unittest

import numpy as np
import pandas as pd

from scripts import run_maker_latency as Q
from scripts import run_passive_kraken as R513

H, M5 = R513.H_MS, R513.M5_MS
T0 = 10 * H


def candles(lows, highs, t0=T0, opens=None):
    n = len(lows)
    return pd.DataFrame({"t": [t0 + i * M5 for i in range(n)], "open": opens or [100.0] * n, "low": lows,
                         "high": highs, "close": [100.0] * n, "volume": [1.0] * n})


MARK = pd.DataFrame({"t": [T0, T0 + H, T0 + 6 * H], "open": [100.0, 100.0, 100.0]})


def cell(df, side, lat=0, k=1.0, h=1):
    return df[(df.side == side) & (df.lat == lat) & (df.k == k) & (df.h == h)].iloc[0]


class TestMakerLatency(unittest.TestCase):
    def test_lat0_k1_matches_r513_both_sides(self):
        for lows, highs in (([99.85] * 12, [100.15] * 12), ([99.95] * 12, [100.05] * 12)):
            tr = candles(lows, highs)
            a = Q.simulate(tr, MARK, 10.0, 5.0, [T0], horizons=(1,))
            b = R513.simulate(tr, MARK, 10.0, 5.0, [T0], horizons=(1,))
            for side in ("buy", "sell"):
                self.assertEqual(bool(cell(a, side).fill), bool(b[b.side == side].fill_cons.iloc[0]))
                self.assertAlmostEqual(cell(a, side).saving_bp, b[b.side == side].saving_bp.iloc[0])

    def test_equality_does_not_fill(self):
        # limits 99.90 (buy) and 100.10 (sell): prints exactly at the limit are not through it
        a = Q.simulate(candles([99.90] * 12, [100.10] * 12), MARK, 10.0, 5.0, [T0], horizons=(1,))
        self.assertFalse(cell(a, "buy").fill)
        self.assertFalse(cell(a, "sell").fill)
        a = Q.simulate(candles([99.899] * 12, [100.101] * 12), MARK, 10.0, 5.0, [T0], horizons=(1,))
        self.assertTrue(cell(a, "buy").fill)
        self.assertTrue(cell(a, "sell").fill)

    def test_latency_drops_the_first_candles(self):
        lows = [99.80] + [99.99] * 11                       # only the t0 candle goes through the buy limit
        a = Q.simulate(candles(lows, [100.01] * 12), MARK, 10.0, 5.0, [T0], horizons=(1,))
        self.assertTrue(cell(a, "buy", lat=0).fill)
        self.assertTrue(cell(a, "buy", lat=0).first_candle_fill)
        self.assertFalse(cell(a, "buy", lat=5).fill)
        lows = [99.99, 99.80] + [99.99] * 10               # the second candle, starting at t0 + 5 min
        a = Q.simulate(candles(lows, [100.01] * 12), MARK, 10.0, 5.0, [T0], horizons=(1,))
        self.assertTrue(cell(a, "buy", lat=5).fill)
        self.assertFalse(cell(a, "buy", lat=15).fill)

    def test_candle_before_t0_is_excluded(self):
        tr = pd.concat([candles([99.0], [101.0], t0=T0 - M5), candles([99.99] * 12, [100.01] * 12)])
        a = Q.simulate(tr, MARK, 10.0, 5.0, [T0], horizons=(1,))
        self.assertFalse(cell(a, "buy").fill)
        self.assertFalse(cell(a, "sell").fill)

    def test_offset_moves_price_and_condition_together(self):
        tr = candles([99.85] * 12, [100.15] * 12)            # 15 bp through the mark on both sides
        a = Q.simulate(tr, MARK, 10.0, 5.0, [T0], horizons=(1,))
        self.assertTrue(cell(a, "buy", k=1.0).fill)
        self.assertFalse(cell(a, "buy", k=2.0).fill)          # limit 99.80
        self.assertTrue(cell(a, "sell", k=1.0).fill)               # limit 100.10
        self.assertFalse(cell(a, "sell", k=1.5).fill)              # limit 100.15, the high only touches it
        f = a[a.fill]
        self.assertTrue(np.allclose(f.passive_bp, -f.k * 10.0 + R513.MAKER_BP))

    def test_gap_is_the_first_candle_open_against_the_mark(self):
        a = Q.simulate(candles([99.99] * 12, [100.01] * 12, opens=[100.2] + [100.0] * 11), MARK, 10.0, 5.0, [T0],
                       horizons=(1,))
        self.assertAlmostEqual(cell(a, "buy").gap_bp, 20.0)

    def test_verdict(self):
        lvl = {"days": 90, "mean_bp": 3.0, "nw_t": 2.0}
        self.assertEqual(Q.verdict({"days": 10}, {"days": 10}), "UNREADABLE")
        self.assertEqual(Q.verdict(lvl, {"days": 90, "mean_bp": float("nan"), "se_bp": 1.0}), "UNDEFINED")
        self.assertEqual(Q.verdict(lvl, {"days": 90, "mean_bp": 1.0, "se_bp": 0.5}), "ROBUST")       # hi 1.98
        self.assertEqual(Q.verdict(lvl, {"days": 90, "mean_bp": 1.5, "se_bp": 0.5}), "UNSETTLED")    # hi 2.48
        self.assertEqual(Q.verdict(lvl, {"days": 90, "mean_bp": 3.5, "se_bp": 0.5}), "FRAGILE")      # lo 2.52
        self.assertEqual(Q.verdict(lvl, {"days": 90, "mean_bp": 3.4, "se_bp": 0.5}), "UNSETTLED")    # lo 2.42
        self.assertEqual(Q.verdict({**lvl, "mean_bp": -0.1}, {"days": 90, "mean_bp": 0.0, "se_bp": 0.0}), "FRAGILE")
        self.assertEqual(Q.verdict(lvl, {"days": 90, "mean_bp": 0.0, "se_bp": 0.0}), "ROBUST")

    def test_random_paths_match_r513(self):
        rng = np.random.default_rng(7)
        n = 12 * 24 * 3
        p = 100 * np.exp(np.cumsum(rng.normal(0, 0.002, n)))
        tr = pd.DataFrame({"t": [T0 + i * M5 for i in range(n)], "open": p, "high": p * (1 + rng.uniform(0, 0.002, n)),
                           "low": p * (1 - rng.uniform(0, 0.002, n)), "close": p, "volume": 1.0})
        mk = pd.DataFrame({"t": [T0 + i * H for i in range(n // 12)], "open": p[::12] * 1.0003})
        days = [T0 + d * H for d in range(0, 40, 3)]          # every third hour, marks on each
        a = Q.simulate(tr, mk, 12.0, 6.0, days, horizons=(1, 6))
        b = R513.simulate(tr, mk, 12.0, 6.0, days, horizons=(1, 6))
        a = a[(a.lat == 0) & (a.k == 1.0)].set_index(["t", "side", "h"]).sort_index()
        b = b.set_index(["t", "side", "h"]).sort_index()
        self.assertTrue(a.index.equals(b.index))
        self.assertTrue((a.fill.to_numpy() == b.fill_cons.to_numpy()).all())
        self.assertTrue(np.allclose(a.saving_bp.to_numpy(), b.saving_bp.to_numpy(), atol=1e-9))
        self.assertGreater(len(set(a.fill)), 1)                 # both outcomes occur, so the miss branch is exercised

    def test_describe_drops_missing_gaps(self):
        rows = pd.DataFrame({"key": ["A", "A", "B", "B"], "t": [0, 0, 0, 0], "side": ["buy", "sell"] * 2, "h": 6,
                             "lat": 0, "k": 1.0, "fill": [True, False, True, True],
                             "first_candle_fill": [True, False, False, False],
                             "gap_bp": [-20.0, -20.0, np.nan, np.nan], "saving_bp": 1.0})
        d = Q.describe(rows, pd.DataFrame({"key": ["A", "B"], "hs_bp": [10.0, 10.0]}))
        self.assertEqual(d["gap_bp"]["coin_days"], 1)
        self.assertAlmostEqual(d["gap_bp"]["share_abs_above_hs"], 1.0)
        self.assertAlmostEqual(d["signed_gap_on_first_candle_fills_bp"], 20.0)
        self.assertAlmostEqual(d["share_of_fills_in_first_candle"], 1 / 3)

    def test_reproduce_and_paired(self):
        rows, ref = [], []
        for d in range(12):
            for side in ("buy", "sell"):
                for lat in (0, 5):
                    rows.append({"key": "A", "t": d, "side": side, "h": 6, "lat": lat, "k": 1.0, "fill": True,
                                 "saving_bp": 5.0 - lat * 0.2 + d % 3})
                ref.append({"key": "A", "t": d, "side": side, "h": 6, "thin": True, "fill_cons": True,
                            "saving_bp": 5.0 + d % 3})
        rows, ref = pd.DataFrame(rows), pd.DataFrame(ref)
        self.assertTrue(Q.reproduce(rows, ref)["ok"])
        ref.loc[0, "saving_bp"] += 1e-6
        self.assertFalse(Q.reproduce(rows, ref)["ok"])
        p = Q.paired(rows, {"lat": 0, "k": 1.0, "h": 6}, {"lat": 5, "k": 1.0, "h": 6})
        self.assertAlmostEqual(p["mean_bp"], 1.0)
        self.assertEqual(p["se_bp"], 0.0)
        p = Q.paired(rows.iloc[1:], {"lat": 0, "k": 1.0, "h": 6}, {"lat": 5, "k": 1.0, "h": 6})   # one cell missing
        self.assertAlmostEqual(p["mean_bp"], 1.0)
        self.assertEqual(p["days"], 12)
        self.assertFalse(Q.reproduce(rows, ref.iloc[1:])["ok"])                                  # index mismatch


if __name__ == "__main__":
    unittest.main()
