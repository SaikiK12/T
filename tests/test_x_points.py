"""Known-answer tests for x_points_v1 (R921, POINTS): cost drag, cost per dollar, reward per dollar, ratio, floor, bounds."""
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_points as p  # noqa: E402


class TestPoints(unittest.TestCase):
    def test_drag_hand_case(self):
        # 3x on both legs: margin 2/3 of notional at 1.13 bp/day = 0.7533; + 1 bp/day spread = 1.7533 bp/day,
        # over venue volume 2 x notional per day -> 0.87667 bp per dollar of volume.
        self.assertAlmostEqual(p.drag_bp(1.13, 3.0, 1.0, 1.0), (2 / 3 * 1.13 + 1.0) / 2, places=12)
        self.assertAlmostEqual(p.drag_bp(), 0.876667, places=5)
        # two turns a day halve the drag per dollar of volume
        self.assertAlmostEqual(p.drag_bp(1.13, 3.0, 1.0, 2.0), p.drag_bp() / 2, places=12)

    def test_cost_per_dollar_units(self):
        # 5 bp venue + 4.5 bp hedge + 0.88 bp drag = 10.38 bp = 0.001038 per dollar; 2x doubles it
        self.assertAlmostEqual(p.cost_per_dollar(5.0, 4.5, 0.88), 0.001038, places=12)
        self.assertAlmostEqual(p.cost_per_dollar(5.0, 4.5, 0.88, 2.0), 0.002076, places=12)

    def test_reward_and_ratio_hand_case(self):
        # 120M tokens at $0.50 over $20B of volume: $60M / $20B = 0.003 per dollar = 30 bp
        r = p.reward_per_dollar(120e6, 0.50, 20e9)
        self.assertAlmostEqual(r, 0.003, places=12)
        # against 10 bp of cost the ratio is 3 (the farm got back 3x what it paid)
        self.assertAlmostEqual(p.ratio(r, 0.001), 3.0, places=9)

    def test_log_floor(self):
        self.assertAlmostEqual(p.log_ratio(math.e), 1.0, places=12)
        self.assertAlmostEqual(p.log_ratio(0.0), math.log(0.01), places=12)  # reward 0 enters at ln(0.01)
        self.assertAlmostEqual(p.log_ratio(0.005), math.log(0.01), places=12)

    def test_t_lower95_and_mde(self):
        # x = [0, 2]: mean 1, sd sqrt(2), se 1, t(0.975, 1) = 12.706 -> lower bound 1 - 12.706
        self.assertAlmostEqual(p.t_lower95([0.0, 2.0]), 1 - 12.7062047, places=5)
        # MDE80 at n large tends to (1.96 + 0.8416) sd / sqrt(n)
        self.assertAlmostEqual(p.mde80(10000, 1.0), (1.96 + 0.8416) / 100, places=3)

    def test_boot_lower95_constant(self):
        self.assertAlmostEqual(p.boot_lower95([2.0] * 10, b=200), 2.0, places=12)


if __name__ == "__main__":
    unittest.main()
