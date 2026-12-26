"""R946: lab.anytime's floor at 1e-300 turned strong evidence against into strong evidence for. lab.anytime_v2 is
fixed; lab/anytime.py and tests/test_anytime.py are frozen inputs of R512 and stay as they are."""
import unittest

import numpy as np

from lab import allocator, anytime, anytime_v2


class Tail(unittest.TestCase):
    def test_log_phi_is_continuous_and_has_no_floor(self):
        self.assertAlmostEqual(*anytime_v2.log_phi(np.array([-29.999999, -30.000001])), delta=1e-3)
        self.assertLess(float(anytime_v2.log_phi(-100.0)), -5000.0)
        self.assertAlmostEqual(float(anytime_v2.log_phi(-5.0)), float(anytime.log_phi(-5.0)))

    def test_a_steady_loser_never_crosses(self):
        x = -4e-4 + 1e-6 * np.random.default_rng(1).standard_normal(60)
        self.assertIsNone(anytime_v2.monitor(x)["first_cross"])
        self.assertEqual(anytime_v2.monitor(-x)["first_cross"], 30)

    def test_the_stop_rule_keeps_a_steady_winner(self):
        r = np.random.default_rng(0)
        self.assertEqual(allocator.stop_rule(list(8 + 0.1 * r.standard_normal(40)), 2000)["decision"], "CONTINUE")
        self.assertEqual(allocator.stop_rule(list(-8 + 0.1 * r.standard_normal(40)), 2000)["decision"], "STOP")


if __name__ == "__main__":
    unittest.main()
