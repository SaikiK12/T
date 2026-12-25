"""RULE1's calculations against answers known in advance."""
import csv
import unittest
from math import comb

import numpy as np

from lab.gate import go_real
from scripts import rule_check as rc


class RuleCheck(unittest.TestCase):
    def test_normal_prior_shrinks_by_the_closed_form(self):
        r = np.random.default_rng(0)                            # true t ~ N(0, 3): the exact answer is 3/4 of the t read
        z = r.normal(0, np.sqrt(3), 3000) + r.normal(size=3000)
        at = np.array([1.0, 2.0])
        np.testing.assert_allclose(rc.posterior(at, rc.fit(z, 600))[0], 0.75 * at, atol=0.2)
        np.testing.assert_allclose(rc.tweedie(z, at), 0.75 * at, atol=0.2)

    def test_gate_on_a_quarter_of_winners(self):
        w, l = rc.law(0.25)
        self.assertAlmostEqual(0.25 * w + 0.75 * l, 0.0, places=12)
        self.assertAlmostEqual(0.25 * w ** 2 + 0.75 * l ** 2, 1.0, places=12)
        # 11 winners of 20 are needed: P = .0039 at 25% winners, whatever the size of the gains
        self.assertAlmostEqual(sum(comb(20, k) * .25 ** k * .75 ** (20 - k) for k in range(11, 21)), 0.0039, places=4)
        self.assertFalse(go_real([10.0] * 10 + [-0.01] * 10)["pass"])

    def test_clear_with_a_worst_loss(self):
        z = np.array([0.03, -0.01] * 50)                        # mean .01, sd .0201, t 4.97
        self.assertTrue(rc.clear(z))
        self.assertFalse(rc.clear(z, bar=5.0))
        y = np.append(z, -0.8)
        self.assertEqual(rc.clear(z, worst=-0.8), bool(y.mean() / y.std(ddof=1) * np.sqrt(101) >= 2))
        self.assertFalse(rc.clear(z, worst=-0.8))

    def test_proposed_rule_on_a_known_book(self):
        z = np.array([0.03, -0.01] * 40)                        # mean .01, worst -.05: opens at once, at its cap of one
        self.assertTrue((rc.proposed(z, 60, -.05) == 1.0).all())
        self.assertTrue((rc.proposed(z, 60, -.4) == 0.0).all())  # a worst loss of 40 times the mean: closed
        self.assertTrue((rc.proposed(z[:30], 10, -.05)[:10] == 0.0).all())      # ten results are not twenty
        self.assertAlmostEqual(rc.proposed(np.tile([.09, .07], 60), 60, -.4)[-1], .5)

    def test_fall(self):
        self.assertAlmostEqual(rc.fall(np.array([0.1, -0.3, 0.1, -0.2])), 0.4)

    def test_alarm_and_trailing_mean(self):
        """Floor 0, cap 1, half stakes: a loss of 1 a day multiplies by 1.5, a gain of 1 or more by 0.5."""
        x = np.array([[-1., -1, -1, -1], [5, -1, -1, -1]])                      # 1.5, 3.75, 7.125 | 0.5, 2.25, 4.875, 8.8125
        self.assertEqual(list(rc.alarm(x, 0, 1, 7, frac=.5)), [3, 4])
        self.assertEqual(rc.alarm(x[1:], 0, 1, 9, frac=.5)[0], 10**6)
        self.assertEqual(list(rc.trailing(np.array([[3., -1, -1, -1]]), 2, 0)), [3])   # closed from the day after the third

    def test_table_is_whole(self):
        t = list(csv.DictReader(open(rc.ROOT / "registry/headline_t.csv")))
        self.assertEqual(len(t), len({r["id"] for r in t}))
        self.assertGreaterEqual(sum(bool(r["t"]) for r in t), 149)   # on 2026-12-22; each new round adds a row
        self.assertTrue(all(r["pair_clean"] in ("yes", "no") for r in t if r["t_first"]))


if __name__ == "__main__":
    unittest.main()
