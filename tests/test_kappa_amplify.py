"""Tests for scripts/run_kappa_amplify.py (R538): the Driscoll-Kraay OLS, the stacked design, and the decision rules.
Synthetic data only."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import run_kappa_amplify as R  # noqa: E402


def synth(seed, gamma, n=6000):
    rng = np.random.default_rng(seed)
    f, g, L = rng.normal(0, 0.1, n), np.abs(rng.normal(0.03, 0.03, n)), np.full(n, 0.02)
    rb = 300 * f + gamma * f * g + rng.normal(0, 30, n)
    return pd.DataFrame({"t": np.arange(n) * 3_600_000, "rb": rb, "r1b": np.r_[rb[1:], np.nan], "f": f, "g": g,
                         "L": L, "fD": rng.normal(0, 0.01, n)})


class Ols(unittest.TestCase):
    def test_recovers_common_slope(self):
        fr = {"BTC": synth(1, 900.0), "ETH": synth(2, 900.0)}
        r = R.fit(fr, "T1")
        self.assertAlmostEqual(r["coef"] / 900.0, 1.0, delta=0.15)
        self.assertGreater(r["t"], R.BAR)
        self.assertEqual(R.verdict(r), "AMPLIFIES")

    def test_null_and_sign_agreement(self):
        fr = {"BTC": synth(3, 0.0), "ETH": synth(4, 0.0)}
        self.assertEqual(R.verdict(R.fit(fr, "T1")), "NULL")
        fake = {"t": 3.0, "coef": 1.0, "BTC": [1.0, 2.0], "ETH": [-1.0, -0.5]}
        self.assertEqual(R.verdict(fake), "NULL")            # pooled t passes but the coins disagree
        fake = {"t": -3.0, "coef": -1.0, "BTC": [-1.0, -2.0], "ETH": [-1.0, -0.5]}
        self.assertEqual(R.verdict(fake), "DAMPS")


class ModelSize(unittest.TestCase):
    def test_rules(self):
        pred = {"BTC": 1000.0, "ETH": 1000.0}
        self.assertEqual(R.model_size({"BTC": [10.0, 1.0], "ETH": [-50.0, -2.0]}, pred)["verdict"], "REJECTED")
        self.assertEqual(R.model_size({"BTC": [500.0, 2.0], "ETH": [400.0, 2.0]}, pred)["verdict"], "CONSISTENT")
        self.assertEqual(R.model_size({"BTC": [500.0, 2.0], "ETH": [-50.0, -2.0]}, pred)["verdict"], "MIXED")


if __name__ == "__main__":
    unittest.main()
