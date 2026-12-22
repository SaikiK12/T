"""scripts/measure_slots.py: the net divides by the slots offered, and the stake rule reads the venue hazards."""
import unittest

import numpy as np
import pandas as pd

from lab import xfund_v2 as v2
from scripts import measure_slots as m
from scripts import stake_kelly as sk
from tests.test_run_carry_band import ND, universe


class Slots(unittest.TestCase):
    def test_net_by_hand(self):
        gap = np.full((ND, 4), 20.0)                       # every coin pays 20 bp a day, for ever
        u = universe(gap, coins=4)
        t = m.daily(u, [0, 1], slots=(2, 4, 8))
        # the same four coins in 4 or in 8 slots: empty slots earn nothing, so the yield on capital is exactly half
        self.assertTrue(np.allclose(t.K8_1x * 2, t.K4_1x, atol=1e-12))
        self.assertGreater(t.K4_1x.iloc[ND // 2], 5e-4)     # near 20 bp on two units of capital, quantities drift
        self.assertAlmostEqual(t["K2_1x"].sum() - t["K2_3x"].sum(), 2 * t["K2_1x"].sum() - 2 * t["K2_2x"].sum())

    def test_stake_is_zero_below_the_failure_cost_and_positive_above(self):
        i = pd.date_range("2024-01-01", periods=730)
        z = np.tile([1.0, -1.0], 365) * 5e-4
        cost = sum(0.5 * sk.LAM_ADJUSTED[v] for v in ("kraken", "hyperliquid")) * (1 - sk.RECOVERY)
        low, high = [pd.Series(z + (sk.R_CASH + k * cost) / 365, index=i) for k in (0.9, 1.5)]
        self.assertEqual(m.stake(low, ["kraken", "hyperliquid"])[0], 0.0)
        self.assertGreater(m.stake(high, ["kraken", "hyperliquid"])[0], 0.1)


class Engine(unittest.TestCase):
    def test_same_engine_as_the_band_lane(self):
        self.assertIs(m.v2, v2)


if __name__ == "__main__":
    unittest.main()
