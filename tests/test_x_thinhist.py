"""Known-answer tests for lab/thinhist.py and the T2 money formulas of scripts/x_thinhist_read.py (R925)."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import thinhist as th  # noqa: E402


def _c(t, o, h, l, c, v=0.0):
    return pd.DataFrame({"t": [t], "o": [o], "h": [h], "l": [l], "c": [c], "v": [v]})


class TestThinhist(unittest.TestCase):
    def test_premiums_by_hand(self):
        mark = _c(0, 101, 102, 100, 101)          # OHLC4 101
        spot = _c(0, 100, 101, 99, 100)           # OHLC4 100, HLC3 100, HL2 100, close 100
        trade = _c(0, 102, 104, 100, 102, 5.0)    # close 102, HLC3 102, HL2 102
        p = th.premiums(mark, spot, trade).iloc[0]
        self.assertAlmostEqual(p.mark, math.log(1.01), places=12)
        self.assertAlmostEqual(p.tclose, math.log(1.02), places=12)
        self.assertAlmostEqual(p.ttyp, math.log(102 / 100), places=12)
        self.assertAlmostEqual(p.thl2, math.log(102 / 100), places=12)
        self.assertEqual(p.g, 1.0)
        self.assertAlmostEqual(p.gated, p.ttyp, places=12)

    def test_gated_falls_back_to_mark_without_trades(self):
        p = th.premiums(_c(0, 101, 101, 101, 101), _c(0, 100, 100, 100, 100), _c(0, 99, 99, 99, 99, 0.0)).iloc[0]
        self.assertEqual(p.g, 0.0)
        self.assertAlmostEqual(p.gated, math.log(1.01), places=12)

    def test_rate_units_sign_and_cap(self):
        f = pd.DataFrame({"mark": [0.024, -0.024, 0.1], "ttyp": [0, 0, 0], "g": [0, 0, 0]})
        r = th.rate(f, ("one", "mark"), (0.0, 1.0))
        self.assertAlmostEqual(r[0], 0.001)      # 0.024 / 24 = 0.1% an hour = 240 bp/day, longs pay
        self.assertAlmostEqual(r[1], -0.001)
        self.assertAlmostEqual(r[2], 0.0025)     # 0.1 / 24 = 0.417%/h capped at 0.25%/h
        self.assertAlmostEqual(float(r[0]) * 24 * 1e4, 240.0)

    def test_two_factor_design_and_ols(self):
        f = pd.DataFrame({"mark": [0.01, 0.02, 0.0, 0.03], "ttyp": [0.5, 0.1, 0.2, 0.3], "g": [1, 0, 1, 1]})
        X = th.design(f, ("two",))
        np.testing.assert_allclose(X[:, 1], [0.5, 0.0, 0.2, 0.3])
        y = 2.0 + 3.0 * X[:, 0] + 0.5 * X[:, 1] - 1.0 * X[:, 2]
        np.testing.assert_allclose(th.ols(X, y), (2.0, 3.0, 0.5, -1.0), atol=1e-9)

    def test_tercile_bounds(self):
        np.testing.assert_array_equal(th.tercile_of([0, 19_250, 101_326, 101_327, 249_999], 19_250, 101_327),
                                      [1, 2, 2, 3, 3])

    def test_capacity_money(self):
        import x_thinhist_read as xr
        self.assertAlmostEqual(xr.leg_usd(10_000, 2), 10_000 * 2 * 1.0699 / 40)   # 534.95 $ a leg
        self.assertAlmostEqual(xr.leg_usd(2_000, 1), 53.495)
        # a + Y sigma sqrt(Q/V): Q/V = 1% -> 9.6 + 0.076 * 0.044 * 0.1 * 1e4 = 12.944 bp
        self.assertAlmostEqual(xr.thin_cost_bp(1_000, 100_000), 12.944, places=9)


if __name__ == "__main__":
    unittest.main()
