import unittest

import numpy as np

from lab import carryrank as cr


class RankTests(unittest.TestCase):
    def test_midranks_average_ties_and_scale(self):
        np.testing.assert_allclose(cr.midranks(np.array([3.0, 1.0, 3.0, np.nan, 2.0])),
                                   [2 / 3, -1.0, 2 / 3, np.nan, -1 / 3])

    def test_quartile_gives_the_cut_name_its_part(self):
        # 5 names, a quarter is 1.25 names: the best takes 1, the second takes 0.25
        w = cr.quartile_weights(np.array([5.0, 4.0, 3.0, 2.0, 1.0]))
        np.testing.assert_allclose(w, [0.4, 0.1, 0.0, -0.1, -0.4])

    def test_quartile_splits_a_tie_equally(self):
        # 4 names, a quarter is 1 name: two tied best names take half of it each
        w = cr.quartile_weights(np.array([2.0, 2.0, 1.0, 0.0]))
        np.testing.assert_allclose(w, [0.25, 0.25, 0.0, -0.5])

    def test_linear_weights_are_half_long_half_short(self):
        w = cr.linear_weights(np.array([1.0, 0.0, -1.0, np.nan]))
        np.testing.assert_allclose(w, [0.5, 0.0, -0.5, 0.0])


class BookTests(unittest.TestCase):
    def test_long_pays_positive_funding_and_costs_are_on_turnover(self):
        close = np.array([[100.0, 100.0], [101.0, 100.0]])
        funding = np.array([[0.0, 0.0], [0.002, -0.001]])
        out = cr.backtest(close, funding, {0: np.array([0.5, -0.5])}, cost=0.001)
        self.assertAlmostEqual(out["price"][0], 0.005)          # long rose 1%
        self.assertAlmostEqual(out["funding"][0], -0.0015)      # long pays 0.2%, short (rate -0.1%) pays 0.1%
        self.assertAlmostEqual(out["turnover"][0], 1.0)         # from cash to gross 1
        self.assertAlmostEqual(out["cost"][0], 0.001)

    def test_tranches_average_the_last_seven_targets(self):
        close = np.ones((10, 2))
        funding = np.zeros((10, 2))
        targets = {0: np.array([0.5, -0.5]), 1: np.array([-0.5, 0.5])}
        out = cr.backtest(close, funding, targets, cost=0.0)
        self.assertAlmostEqual(out["turnover"][1], 1.0)         # the average of the two is zero: all closed

    def test_eligibility_uses_only_the_past(self):
        volume = np.ones((40, 3))
        volume[:, 1] = 0.0
        close = np.ones((40, 3))
        dollar = np.tile([1.0, 0.0, 5.0], (40, 1))
        np.testing.assert_array_equal(cr.eligible(volume, close, dollar, 30, 1), [False, False, True])

    def test_nw_t_on_a_constant_gain(self):
        self.assertEqual(cr.nw_t(np.zeros(10)), 0.0)


if __name__ == "__main__":
    unittest.main()
