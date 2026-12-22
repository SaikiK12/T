"""scripts/measure_arb_capital.py on series whose answer is known."""
import unittest

import numpy as np
import pandas as pd

from scripts import measure_arb_capital as m


class ArbCapital(unittest.TestCase):
    def test_windows_do_not_overlap(self):
        d = pd.Series(np.arange(100.0) / 1e4, index=pd.date_range("2024-01-01", periods=100))
        day = d.index[40]
        t = m.table(d, pd.Series([0.5], index=[day]))
        self.assertAlmostEqual(t.past.iloc[0], np.arange(12, 40).mean())
        self.assertAlmostEqual(t.y.iloc[0], np.arange(40, 68).mean())

    def test_nw_without_lags_is_white(self):
        rng = np.random.default_rng(0)
        X = np.column_stack([np.ones(500), rng.normal(size=500)])
        y = X @ [1.0, 2.0] + rng.normal(size=500)
        b, t = m.nw(X, y, lag=0)
        u = y - X @ b
        x = X[:, 1] - X[:, 1].mean()
        self.assertAlmostEqual(t[1], b[1] / np.sqrt((x ** 2 * u ** 2).sum() / (x ** 2).sum() ** 2), places=6)

    def test_oos_gain_sees_a_real_predictor(self):
        rng = np.random.default_rng(1)
        i = pd.date_range("2020-01-04", periods=300, freq="7D")
        s = rng.normal(size=300)
        t = pd.DataFrame({"y": -2 * s + rng.normal(size=300), "past": rng.normal(size=300), "share": s}, index=i)
        w, wo, n = m.oos_gain(t)
        self.assertGreater(w - wo, 0.6)
        self.assertLess(m.nw(np.column_stack([np.ones(300), t.past, t.share]), t.y.to_numpy())[1][2], -10)
        self.assertEqual(n, int((i >= m.OOS).sum()))


if __name__ == "__main__":
    unittest.main()
