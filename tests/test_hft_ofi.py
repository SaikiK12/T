import unittest

import numpy as np
import pandas as pd

from lab import tape
from scripts import run_hft_ofi as h


class Ofi(unittest.TestCase):
    def test_vectorized_matches_lab_tape(self):
        rng = np.random.default_rng(0)
        n = 200
        bid = 100 + np.cumsum(rng.choice([-0.1, 0, 0.1], n))
        df = pd.DataFrame({"bid": bid, "ask": bid + 0.1, "bq": rng.integers(1, 50, n), "aq": rng.integers(1, 50, n)})
        v = h.ofi_series(df)
        rows = df[["bid", "bq", "ask", "aq"]].to_numpy(float)
        ref = [0.0] + [tape.ofi(tuple(rows[i - 1]), tuple(rows[i])) for i in range(1, n)]
        self.assertTrue(np.allclose(v, ref))

    def test_ols_recovers_slope(self):
        rng = np.random.default_rng(1)
        x = rng.normal(size=5000)
        y = 0.3 * x + rng.normal(size=5000)
        b, t, r2 = h.ols(y, x)
        self.assertAlmostEqual(b, 0.3, delta=0.05)
        self.assertGreater(t, 10)


if __name__ == "__main__":
    unittest.main()
