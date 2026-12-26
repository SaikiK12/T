"""Offline tests for scripts/run_x_ruleseq.py (R946): the fast statistics equal the lab's own, one by one."""
import unittest

import numpy as np

from lab import anytime
from lab.stats import newey_west_t
from scripts import run_x_ruleseq as rs


class RuleseqTests(unittest.TestCase):
    def setUp(self):
        self.x = np.random.default_rng(3).standard_normal((4, rs.DAYS)) * 18 + 2
        self.s = rs.Sums(self.x)

    def test_t_equals_the_labs_newey_west(self):
        for n, lag in ((30, 5), (90, 10), (180, 10)):
            mean, t = self.s.t(n, lag)
            for i in range(4):
                _, mu, want = newey_west_t(self.x[i, :n], lag)
                self.assertAlmostEqual(mean[i], mu)
                self.assertAlmostEqual(t[i], want, places=8)

    def test_long_run_sd_equals_the_monitors(self):
        for n in (30, 64, 180):
            _, total = self.s.total_square(n, int(np.floor(n ** (1 / 3))))
            for i in range(4):
                self.assertAlmostEqual(np.sqrt(total[i] / n), anytime.long_run_sd(self.x[i, :n]), places=8)

    def test_books_have_mean_zero_and_the_stated_spread(self):
        rng = np.random.default_rng(1)
        for shape in ("S", "C", "H"):
            x = rs.book(shape, 4000, rng, rs.parent_noise())
            self.assertLess(abs(x.mean()), 0.3, shape)
            self.assertAlmostEqual(x.std(), 18.0, delta=0.6, msg=shape)

    def test_a_fallen_path_cannot_pass(self):
        x = np.full((1, rs.DAYS), 5.0)
        x[0, 10] = -400.0
        days, stat = rs.statistics(rs.Sums(x), "R1")
        self.assertEqual(rs.passes(days, stat, 0.0)[0], 0.0)

    def test_first_pass_day(self):
        days, stat = [90, 180], np.array([[3.0, 1.0], [1.0, 3.0], [1.0, 1.0]])
        self.assertEqual(rs.passes(days, stat, 2.5), (2 / 3, 135.0))


if __name__ == "__main__":
    unittest.main()
