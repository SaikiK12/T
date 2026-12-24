"""Known-answer tests for lab/revclimb_labels.py (R932 T1 labels and T2-T4 functions), hand-computed cases."""
import math
import unittest

import numpy as np

from lab import revclimb as rcl
from lab import revclimb_labels as L


class TestAttribution(unittest.TestCase):
    def test_exact_split_by_hand(self):
        # 2 markets x 3 hours; market 0 is BTC (beta 1), market 1 has beta 2
        E = np.array([[100.0, 100.0, -50.0], [0.0, 200.0, 200.0]])
        r = np.array([[0.01, -0.02, 0.03], [0.05, 0.01, -0.01]])
        btc = r[0]
        out = L.attribution(E, r, np.array([1.0, 2.0]), btc)
        # P = 100*0.01 + 100*(-0.02) + (-50)*0.03 + 0 + 200*0.01 + 200*(-0.01) = 1 - 2 - 1.5 + 2 - 2 = -2.5
        self.assertAlmostEqual(out["P"], -2.5)
        # Ebar = [50, 133.33], R = [0.02, 0.05], R_BTC = 0.02
        # BETA = 50*1*0.02 + 133.33*2*0.02 = 1 + 5.3333 = 6.3333
        self.assertAlmostEqual(out["BETA"], 1.0 + 400.0 / 3 * 2 * 0.02)
        # SELECTION = 50*(0.02-0.02) + 133.33*(0.05-0.04) = 1.3333
        self.assertAlmostEqual(out["SELECTION"], 400.0 / 3 * 0.01)
        # TIMING: Abar = [83.33, 133.33]; m0: (83.33-50)*0.01 + (83.33-50)*(-0.02) + (-83.33-50)*0.03 = -4.3333
        #         m1: (0-133.33)*0.05 + 0 + 0 = -6.6667 -> -11.0
        self.assertAlmostEqual(out["TIMING_SIGN"], -11.0)
        # SIZING: m0: (100-83.33)*0.01 + (100-83.33)*(-0.02) - (50-83.33)*0.03 = 0.83333; m1: 66.67*0.01 - 66.67*0.01 = 0
        self.assertAlmostEqual(out["SIZING"], 0.8333333333333)
        self.assertAlmostEqual(out["BETA"] + out["SELECTION"] + out["TIMING_SIGN"] + out["SIZING"], out["P"])

    def test_nan_returns_count_zero(self):
        out = L.attribution(np.array([[10.0, 10.0]]), np.array([[np.nan, 0.1]]), np.array([1.0]), np.array([np.nan, 0.1]))
        self.assertAlmostEqual(out["P"], 1.0)
        self.assertAlmostEqual(sum(out[k] for k in ("BETA", "SELECTION", "TIMING_SIGN", "SIZING")), 1.0)


class TestBehaviour(unittest.TestCase):
    def test_leverage_notional_weighted(self):
        # levers 2 and 3 weighted by 100 and 300 -> 2.75; a close (size 0) is ignored
        self.assertAlmostEqual(L.leverage([100, 300, 0], [50, 100, 10]), 2.75)
        self.assertTrue(math.isnan(L.leverage([0], [0])))

    def test_concentration(self):
        # hour 0: |E| = 100, 100 -> H 0.5; hour 1: 0, 50 -> H 1; hour 2 empty (skipped) -> 0.75
        self.assertAlmostEqual(L.concentration([[100, 0, 0], [-100, 50, 0]]), 0.75)

    def test_add_shares(self):
        # opening, add to a winning long, add to a losing long, unknown mark (excluded): n 3, 1/3 and 1/3
        p, m, n = L.add_shares([0, 100, 100, 100], [np.nan, 10, 10, 10], [11, 11, 9, np.nan], [1, 1, 1, 0])
        self.assertEqual(n, 3)
        self.assertAlmostEqual(p, 1 / 3)
        self.assertAlmostEqual(m, 1 / 3)
        # short side: mark below entry is a win
        p, m, n = L.add_shares([50], [10], [9], [0])
        self.assertEqual((p, m, n), (1.0, 0.0, 1))

    def test_disposition(self):
        # losers held 2 h and 4 h (median 3), winners 1 h and 3 h (median 2) -> 1.5
        self.assertAlmostEqual(L.disposition([0, 0, 0, 0], [7200, 14400, 3600, 10800], [-1, -1, 1, 1]), 1.5)
        self.assertTrue(math.isnan(L.disposition([0], [3600], [1])))

    def test_house_money(self):
        # log1p(volume) = 0, 1, 1, 2 -> changes 1, 0, 1; gains 1, 0, 1 -> slope 1
        vol = np.expm1([0.0, 1.0, 1.0, 2.0])
        self.assertAlmostEqual(L.house_money([5, -3, 2, -1], vol), 1.0)

    def test_drawdown(self):
        self.assertTrue(L.drawdown_hit([-30, -25, 10], 100))       # cum min -55 <= -50
        self.assertFalse(L.drawdown_hit([-30, -25, 10], 120))      # -55 > -60
        self.assertFalse(L.drawdown_hit([-30], 0))

    def test_wilcoxon_small(self):
        self.assertTrue(math.isnan(L.wilcoxon_p([1, 2, 0, np.nan])))
        self.assertLess(L.wilcoxon_p(np.arange(1, 21)), 0.001)


class TestInformation(unittest.TestCase):
    def test_hour_labels(self):
        # hour 0: +10 - 5 -> buy; hour 1: sell; hour 2: none
        lab = L.hour_labels([100, 200, 3700], [1, -1, -1], [10, 5, 1], 0, 3)
        self.assertEqual(lab.tolist(), [1, -1, 0])

    def test_prejump_window_and_signs(self):
        jumps = {"BTCUSDT": (np.array([7200, 36000]), np.array([0.05, -0.04]))}
        ts = [0, 3600, 30000, 30000, -14400, 7200]
        sym = ["BTCUSDT", "BTCUSDT", "BTCUSDT", "ETHUSDT", "BTCUSDT", "BTCUSDT"]
        d = [1, -1, -1, 1, 1, 1]
        size = [100, 50, 10, 7, 2, 3]
        num, good = L.prejump(ts, sym, d, size, jumps)
        # ts 0: jump 7200 in [3600, 21600] -> +5; ts 3600: 7200 at the lower edge -> -2.5 (wrong sign)
        # ts 30000: 36000 in [33600, 51600] -> -10 x -0.04 = +0.4; ETH: no jump; ts -14400: 7200 at the upper edge -> +0.1
        # ts 7200: [10800, 28800] holds no jump -> 0
        np.testing.assert_allclose(num, [5.0, -2.5, 0.4, 0.0, 0.1, 0.0])
        self.assertEqual(good.tolist(), [1, 0, 1, 0, 1, 0])

    def test_circular_shift(self):
        self.assertEqual(L.circular_shift(np.array([150, 190]), 100, 200, 20).tolist(), [170, 110])

    def test_logloss_skill_and_auc(self):
        sk = L.logloss_skill([0, 1], [[0.8, 0.2], [0.4, 0.6]], [0.5, 0.5])
        self.assertAlmostEqual(sk, 1 - (-(math.log(0.8) + math.log(0.6)) / 2) / math.log(2))
        self.assertAlmostEqual(L.auc([0.9, 0.1, 0.5, 0.5], [1, 0, 1, 0]), 0.875)

    def test_hour_features(self):
        s, c = L.hour_features(np.array([6 * 3600, 24 * 3600]))
        np.testing.assert_allclose(s, [1.0, 0.0], atol=1e-12)
        np.testing.assert_allclose(c, [0.0, 1.0], atol=1e-12)


class TestPolicy(unittest.TestCase):
    def test_signal_from_saved_model(self):
        # zero coefficients, intercepts 0, 0, ln 2 for classes -1, 0, 1 -> P = 1/4, 1/4, 1/2 -> signal 0.25
        model = {"classes": [-1, 0, 1], "mean": [0.0, 0.0], "scale": [1.0, 1.0], "coef": [[0, 0], [0, 0], [0, 0]],
                 "intercept": [0.0, 0.0, math.log(2)]}
        sig = L.policy_signal(model, np.array([[1.0, 2.0], [np.nan, 1.0]]))
        np.testing.assert_allclose(sig, [0.25, 0.0])
        self.assertEqual(L.exposure_class([5.0, 0.0, -1e-3]).tolist(), [1, 0, -1])


class TestT1Labels(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(7)
        self.mtm = rng.normal(0, 100, size=(12, 12))
        self.sd = np.full(12, 50.0)
        self.top = np.array([0, 1])
        self.ctrl = {0: np.array([4, 5]), 1: np.array([], dtype=int)}

    def test_cell_clip_matches_frozen_cell_at_10(self):
        a = L.cell_clip(self.mtm, self.top, self.ctrl, self.sd, 3, 4, 10.0)
        b = rcl.cell(self.mtm, self.top, self.ctrl, self.sd, 3, 4)
        for k in ("top", "ctrl", "diff"):
            self.assertAlmostEqual(a[k], b[k])

    def test_cell_clip_by_hand(self):
        mtm = np.zeros((3, 4))
        mtm[0, 1], mtm[1, 1], mtm[2, 1] = 500.0, -20.0, 10.0      # h = 1: y = 5, -0.2, 0.1 at sd 100
        sd = np.full(3, 100.0)
        out = L.cell_clip(mtm, np.array([0]), {0: np.array([1, 2])}, sd, 0, 1, 3.0)
        self.assertAlmostEqual(out["top"], 3.0)                    # clipped at 3
        self.assertAlmostEqual(out["diff"], 3.0 - (-0.05))

    def test_week_curve_usd(self):
        mtm = np.zeros((3, 4))
        mtm[0, 1:3] = [10.0, 20.0]
        mtm[1, 1:3] = [4.0, -2.0]
        mtm[2, 1:3] = [0.0, 6.0]
        ex, raw = L.week_curve_usd(mtm, np.array([0]), {0: np.array([1, 2])}, 0, k_max=2)
        np.testing.assert_allclose(raw, [10.0, 20.0])
        np.testing.assert_allclose(ex, [8.0, 18.0])


if __name__ == "__main__":
    unittest.main()
