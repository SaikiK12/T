"""Known-answer tests for lab/revclimb.py (R932 T1): selection weeks, trailing t, eligibility, ranking, matching,
forward outcome, Newey-West, Holm, verdict, decay fit and half-life. Every expected value is computed by hand."""
import math
import unittest

import numpy as np

from lab import revclimb as rcl


class WeeksTest(unittest.TestCase):
    def test_selection_weeks_keep_outcomes_inside_the_segment(self):
        self.assertEqual(rcl.selection_weeks("pre", 1), list(range(7, 60)))         # outcome week <= 60
        self.assertEqual(len(rcl.selection_weeks("pre", 4)), 50)                    # w = 7..56
        self.assertEqual(len(rcl.selection_weeks("pre", 13)), 41)
        self.assertEqual(len(rcl.selection_weeks("pre", 26)), 28)
        self.assertEqual(rcl.selection_weeks("formation", 1), list(range(60, 112)))  # outcomes 61..112
        self.assertEqual(rcl.selection_weeks("evaluation", 26)[-1], 138)            # 138 + 26 = 164
        self.assertEqual(rcl.curve_weeks("pre"), list(range(7, 35)))

    def test_nw_lag(self):
        self.assertEqual(rcl.nw_lag(1, 53), 3)      # floor(4 x 0.53^(2/9)) = floor(3.47)
        self.assertEqual(rcl.nw_lag(4, 50), 6)      # 3 + floor(4 x 0.5^(2/9)) = 3 + 3


class SelectionTest(unittest.TestCase):
    def setUp(self):
        n_w = 10
        self.mtm = np.zeros((4, n_w))
        self.mtm[0, :8] = np.arange(1, 9)            # mean 4.5, sd sqrt(6): t = 4.5 / sqrt(6) x sqrt(8) = 3 sqrt(3)
        self.mtm[1, :8] = [5, 5, 5, 5, 5, 5, 6, 4]   # mean 5, sd sqrt(2/7)
        self.mtm[3, :8] = [1, 0, 1, 0, 1, 0, 1, 0]
        self.act = np.ones((4, n_w), dtype=bool)
        self.act[2] = False
        self.act[3, :8] = [1, 1, 1, 1, 1, 0, 0, 0]   # 5 active weeks: not eligible
        self.vol = np.full((4, n_w), 2000.0)         # 8 weeks x 2,000 = 16,000 >= 10,000
        self.cap = np.full((4, n_w), 500.0)

    def test_trailing_t_and_eligibility(self):
        n_act, v8, c8, mean, sd, t = rcl.trailing_stats(self.mtm, self.act, self.vol, self.cap, 7)
        self.assertAlmostEqual(t[0], 3 * math.sqrt(3), places=12)
        self.assertAlmostEqual(sd[1], math.sqrt(2 / 7), places=12)
        self.assertAlmostEqual(t[1], 5 / math.sqrt(2 / 7) * math.sqrt(8), places=10)
        self.assertTrue(math.isnan(t[2]))                                         # sd 0
        self.assertEqual(list(n_act), [8, 8, 0, 5])
        self.assertEqual(v8[0], 16000.0)
        self.assertEqual(list(rcl.eligible(n_act, v8, sd)), [True, True, False, False])
        low = rcl.eligible(n_act, np.array([9999.0] * 4), sd)
        self.assertFalse(low.any())                                               # the 10,000 USD floor

    def test_rank_ties_by_account_id(self):
        t = np.array([2.0, 5.0, 5.0, 1.0])
        el = np.array([True, True, True, False])
        self.assertEqual(list(rcl.rank_by_t(t, el, ["d", "c", "a", "b"])), [2, 1, 0])

    def test_match_inside_the_active_week_stratum(self):
        n_act = np.array([8, 8, 8, 7, 8])
        v8 = np.array([1e5, 1e5, 1e9, 1e5, 2e5])
        c8 = np.full(5, 1e4)
        sd = np.full(5, 1e3)
        m = rcl.match([0], [1, 2, 3, 4], n_act, v8, c8, sd, k=2)
        self.assertEqual(list(m[0]), [1, 4])                 # 3 has 7 active weeks; 2 is far in volume
        self.assertEqual(list(rcl.match([3], [1, 2, 4], n_act, v8, c8, sd)[3]), [])


class OutcomeTest(unittest.TestCase):
    def test_outcome_units_and_clip(self):
        mtm = np.array([[0.0, 10.0, -30.0], [0.0, 10.0, -30.0]])
        y, s = rcl.outcome(mtm, [0, 1], 0, 2, np.array([10.0, 0.1]))
        self.assertAlmostEqual(y[0], -20 / (10 * math.sqrt(2)), places=12)
        self.assertEqual(y[1], -10.0)                         # -141 clipped at -10
        self.assertEqual(list(s), [-20.0, -20.0])

    def test_cell_top_minus_controls(self):
        mtm = np.zeros((4, 2))
        mtm[:, 1] = [3.0, 1.0, -1.0, 2.0]
        sd = np.ones(4)
        c = rcl.cell(mtm, np.array([0, 1]), {0: np.array([2, 3]), 1: np.array([2])}, sd, 0, 1)
        self.assertAlmostEqual(c["top"], 2.0)                 # (3 + 1) / 2
        self.assertAlmostEqual(c["ctrl"], (0.5 + -1.0) / 2)   # controls' means 0.5 and -1
        self.assertAlmostEqual(c["diff"], 2.25)
        self.assertEqual(c["n_matched"], 2)
        c = rcl.cell(mtm, np.array([0]), {0: np.array([], dtype=int)}, sd, 0, 1)
        self.assertTrue(math.isnan(c["diff"]))


class InferenceTest(unittest.TestCase):
    def test_newey_west_by_hand(self):
        x = [1.0, 2.0, 3.0, 4.0]
        self.assertAlmostEqual(rcl.nw_se(x, 0), math.sqrt(1.25 / 4), places=12)
        self.assertAlmostEqual(rcl.nw_se(x, 1), 0.625, places=12)    # (1.25 + 2 x 0.5 x 0.3125) / 4 = 0.390625

    def test_holm(self):
        np.testing.assert_allclose(rcl.holm([0.01, 0.04]), [0.02, 0.04])
        np.testing.assert_allclose(rcl.holm([0.03, 0.04]), [0.06, 0.06])
        np.testing.assert_allclose(rcl.holm([0.04, 0.01]), [0.04, 0.02])

    def test_verdict(self):
        rng = np.random.default_rng(1)
        up = {1: 1.0 + 0.1 * rng.standard_normal(53), 4: 1.0 + 0.1 * rng.standard_normal(50)}
        lags = {1: 3, 4: 6}
        self.assertEqual(rcl.t1_verdict(up, lags)[0], "PASS")
        mixed = {1: up[1], 4: -up[4]}
        self.assertEqual(rcl.t1_verdict(mixed, lags)[0], "NULL")
        down = {1: -up[1], 4: -up[4]}
        v, cells = rcl.t1_verdict(down, lags)
        self.assertEqual(v, "REVERSAL")
        self.assertEqual(cells[4]["n_weeks"], 50)
        weak = {1: 0.01 + rng.standard_normal(53), 4: 0.01 + rng.standard_normal(50)}
        self.assertEqual(rcl.t1_verdict(weak, lags)[0], "NULL")


class DecayTest(unittest.TestCase):
    def test_geometric_curve(self):
        k = np.arange(26)
        a, rho, hl = rcl.fit_decay(2.0 * 0.5 ** k)
        self.assertAlmostEqual(a, 2.0, places=9)
        self.assertEqual(rho, 0.5)
        self.assertAlmostEqual(hl, 1.0, places=12)          # ln 0.5 / ln 0.5
        a, rho, hl = rcl.fit_decay(1.0 * 0.9 ** k)
        self.assertAlmostEqual(hl, math.log(0.5) / math.log(0.9), places=9)   # 6.58 weeks
        self.assertEqual(rcl.fit_decay(-0.3 * 0.8 ** k)[2], 0.0)            # no excess: half-life 0

    def test_week_curve_and_bootstrap(self):
        mtm = np.zeros((3, 4))
        mtm[0, 1:] = [4.0, 2.0, 1.0]
        mtm[1, 1:] = [2.0, 1.0, 0.0]
        ex, raw = rcl.week_curve(mtm, np.array([0]), {0: np.array([1])}, np.full(3, 2.0), 0, k_max=3)
        np.testing.assert_allclose(raw, [2.0, 1.0, 0.5])
        np.testing.assert_allclose(ex, [1.0, 0.5, 0.5])
        idx = rcl.block_indices(10, 4, np.random.default_rng(0))
        self.assertEqual(len(idx), 10)
        curves = np.tile(2.0 * 0.5 ** np.arange(26), (12, 1))
        b = rcl.boot_half_life(curves, n_boot=20)
        self.assertEqual(b["half_life_ci95"], [1.0, 1.0])


if __name__ == "__main__":
    unittest.main()
