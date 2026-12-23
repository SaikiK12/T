"""Known-answer tests for the helpers of scripts/run_x_revhl.py (R931 x_revhl_v1 read runner). Every expected value is
computed by hand in the comments."""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np

_SPEC = importlib.util.spec_from_file_location(
    "run_x_revhl", Path(__file__).resolve().parents[1] / "scripts" / "run_x_revhl.py")
rx = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(rx)


class TestHolm(unittest.TestCase):
    def test_step_down(self):
        # p = (0.01, 0.04, 0.03), m = 3: sorted 0.01 x 3 = 0.03, 0.03 x 2 = 0.06, 0.04 x 1 = 0.04 -> monotone 0.06
        np.testing.assert_allclose(rx.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])

    def test_cap_at_one(self):
        np.testing.assert_allclose(rx.holm([0.5, 0.9]), [1.0, 1.0])     # 0.5 x 2 = 1.0; 0.9 -> max(1.0, 0.9)


class TestP(unittest.TestCase):
    def test_one_sided_follows_the_sign(self):
        self.assertAlmostEqual(rx.p_one_sided(2.0), 0.0227501, places=6)          # 1 - Phi(2)
        self.assertAlmostEqual(rx.p_one_sided(-2.0), 0.0227501, places=6)         # the claim quoted is "< 0"
        self.assertAlmostEqual(rx.P_BAR, 0.0227501, places=6)
        self.assertTrue(math.isnan(rx.p_one_sided(float("nan"))))
        # Student t, 10 df: P(T > 2.228) = 0.025 (table value)
        self.assertAlmostEqual(rx.p_one_sided(2.228139, df=10), 0.025, places=5)


class TestNodeClose(unittest.TestCase):
    def test_last_closed_bar(self):
        # bars open at 0, 1 h, 2 h (close 10, 11, 12). A node at 2 h 30 m: the bar opened at 1 h closed at 2 h -> 11.
        # A node exactly at 2 h: the 1 h bar closes at 2 h, at or before the node -> 11. A node at 3 h -> 12.
        h = rx.HOUR_MS
        c, t = rx.close_at_nodes([0, h, 2 * h], [10.0, 11.0, 12.0], [2 * h + h // 2, 2 * h, 3 * h])
        np.testing.assert_allclose(c, [11.0, 11.0, 12.0])
        self.assertEqual(t.tolist(), [h, h, 2 * h])

    def test_node_before_first_close_refused(self):
        with self.assertRaises(ValueError):
            rx.close_at_nodes([0, rx.HOUR_MS], [1.0, 2.0], [rx.HOUR_MS - 1])


class TestRate(unittest.TestCase):
    def test_rate(self):
        r = rx.rate(0, 100)
        self.assertEqual((r["k"], r["n"], r["p"]), (0, 100, 0.0))
        self.assertAlmostEqual(r["wilson95"][1], 1.959964 ** 2 / (100 + 1.959964 ** 2), places=6)


if __name__ == "__main__":
    unittest.main()
