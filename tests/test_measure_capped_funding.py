"""scripts/measure_capped_funding.py: the option identity, the closed form and the panel's dates."""
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from scripts import measure_capped_funding as m


class Capped(unittest.TestCase):
    def test_identity_and_known_points(self):
        p = np.array([-9e-4, -4e-4, 0.0, 6e-4, 10e-4])
        self.assertTrue(np.allclose(8 * m.rate(p), [-4e-4, 1e-4, 1e-4, 1e-4, 5e-4]))
        opt = m.R + np.maximum(p - m.R - m.C, 0) - np.maximum(m.R - m.C - p, 0)
        self.assertTrue(np.allclose(8 * m.rate(p), opt))

    def test_closed_form_against_quadrature(self):
        x = np.linspace(-9, 9, 200_001)
        w = np.exp(-x ** 2 / 2)
        for mean, s in ((0, 3e-4), (5e-4, 2e-4), (-9e-4, 4e-4)):
            q = (8 * m.rate(mean + s * x) * w).sum() / w.sum()
            self.assertAlmostEqual(m.option_value(mean, s) * 1e4, q * 1e4, places=6)

    def test_panel_target_is_the_next_fourteen_days(self):
        day0 = m.SWITCH // 86_400_000 + 1
        h = np.arange(24 * 80)
        t = day0 * 86_400_000 + h * 3_600_000
        level = (h // 24).astype(float)                       # day k pays k bp in all
        d = pd.DataFrame({"t": t, "rate": level / 24 / 1e4, "premium": 0.001})
        with mock.patch.object(m, "coins", lambda: [("X", d)]):
            z = m.panel().set_index("day")
        self.assertAlmostEqual(z.m14[day0 + 20], np.mean(np.arange(7, 21)))
        self.assertAlmostEqual(z.y[day0 + 20], np.mean(np.arange(21, 35)))
        self.assertEqual(z.index.max(), day0 + 79 - 14)       # no target without fourteen days after it


if __name__ == "__main__":
    unittest.main()
