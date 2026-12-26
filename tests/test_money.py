"""Offline tests for lab/money.py: the adopted money rule, checked against a hand case and the code that tested it."""
import unittest

import numpy as np

from lab import money
from scripts.rule_check import clear


class MoneyRuleTests(unittest.TestCase):
    def test_a_hand_case(self):
        # 24 results of +2% and one imagined loss of 10%: mean (24*0.02 - 0.10)/25 = 0.0152,
        # sd 0.024 (one point 0.12 below 24 equal ones: 0.12/sqrt(25)), t = 0.0152 * 5 / 0.024
        out = money.decide([0.02] * 24, 0.10)
        self.assertAlmostEqual(out["t"], 0.0152 * 5 / 0.024)
        self.assertTrue(out["pass"])
        self.assertEqual(out["stake"], 1.0)
        self.assertAlmostEqual(money.decide([0.02] * 24, 0.40)["stake"], 0.0)  # one loss of 40% outweighs the record

    def test_the_word_is_the_one_the_tested_code_gives(self):
        rng = np.random.default_rng(5)
        for _ in range(200):
            x = rng.normal(0.004, 0.01, 30)
            want = bool(clear(x, worst=-max(0.03, -x.min())))
            self.assertEqual(money.decide(x, 0.03)["pass"], want)

    def test_under_twenty_results_no_stake(self):
        self.assertFalse(money.decide([0.02] * 19, 0.05)["pass"])
        self.assertEqual(money.decide([], 0.05)["stake"], 0.0)

    def test_weeks_are_summed_and_the_loss_counted_twice(self):
        weeks = [i // 5 for i in range(150)]
        out = money.decide([0.004] * 150, 0.05, week=weeks)
        self.assertEqual(out["n"], 30)
        x = np.full(30, 0.02)
        self.assertEqual(out["pass"], bool(clear(x, worst=-0.10)))
        self.assertFalse(money.decide([0.004] * 90, 0.05, week=weeks[:90])["pass"])  # 18 weeks only

    def test_a_seen_loss_raises_the_imagined_one(self):
        out = money.decide([0.02] * 30 + [-0.30], 0.05)
        self.assertEqual(out["worst"], 0.30)

    def test_bad_inputs_are_refused(self):
        for bad in (([0.1, np.nan], 0.1, None), ([0.1], 0.0, None), ([0.1], 1.5, None), ([0.1, 0.2], 0.1, [1])):
            with self.assertRaises(ValueError):
                money.decide(bad[0], bad[1], week=bad[2])


if __name__ == "__main__":
    unittest.main()
