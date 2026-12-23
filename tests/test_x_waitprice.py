"""Known-answer tests for lab/waitprice.py (WAITPRICE, R885-R889)."""
import math
import unittest

import numpy as np

from lab import waitprice as wp


class TestSelectors(unittest.TestCase):
    def test_known_selectors(self):
        self.assertEqual(wp.selector("transfer(address,uint256)"), "0xa9059cbb")
        self.assertEqual(wp.selector("getRate()"), "0x679aefce")
        self.assertEqual(wp.selector("convertToAssets(uint256)"), "0x07a2d13a")
        self.assertEqual(wp.selector("stEthPerToken()"), "0x035faf82")
        self.assertEqual(wp.selector("get_dy(int128,int128,uint256)"), "0x5e0d443f")

    def test_empty_hash(self):
        self.assertEqual(wp.keccak256(b"").hex(),
                         "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")


class TestMoney(unittest.TestCase):
    def test_discount_sign(self):
        # stETH at 0.995 ETH: 50 bp below redemption value
        self.assertAlmostEqual(wp.discount_bp(0.995, 1.0, 1.0), 50.0, places=9)
        # wstETH 1.2 stETH per token, ETH 2000, wstETH 2394 -> 1 - 2394/2400 = 25 bp
        self.assertAlmostEqual(wp.discount_bp(2394.0, 1.2, 2000.0), 25.0, places=9)
        self.assertLess(wp.discount_bp(1.001, 1.0, 1.0), 0.0)  # premium is negative

    def test_capture(self):
        # pay 1 ETH, receive 1.004 stETH that redeem 1:1 -> +40 bp of notional
        self.assertAlmostEqual(wp.capture_bp(1.004), 40.0, places=9)

    def test_wait_model(self):
        self.assertEqual(wp.predicted_wait_days(0.0, 1.0, 2.0), 3.0)
        self.assertEqual(wp.predicted_wait_days(20.5, 1.0, 2.0), 21.5)

    def test_trade_net_hand_case(self):
        # capture 60 bp, 10 days, short receives 1 bp/day, perp 5.5/side, DEX 1, gas 4, hazard 0.5/day
        # 60 + 10 - (11 + 1 + 4) - 5 = 49 at 1x; at 2x costs 32 -> 60 + 10 - 32 - 5 = 33
        self.assertAlmostEqual(wp.trade_net_bp(60, 10, 1.0, 5.5, 1.0, 4.0, 0.5, 1.0), 49.0)
        self.assertAlmostEqual(wp.trade_net_bp(60, 10, 1.0, 5.5, 1.0, 4.0, 0.5, 2.0), 33.0)
        # per capital-day with 1.5 capital per notional: 49 / (1.5 * 10)
        self.assertAlmostEqual(wp.per_capital_day(49.0, 10.0, 1.5), 49.0 / 15.0)

    def test_entry_signal_matches_net(self):
        # enter iff expected net beats W * hurdle * k
        for c, W, f, cost in ((60, 10, 1.0, 16), (5, 3, 0.2, 16), (30, 20, -0.5, 30)):
            h, hurdle, k = 0.5, 0.679, 1.5
            net = c + W * (f - h) - cost
            self.assertEqual(wp.entry_signal(c, W, hurdle, cost, f, h, k), net > W * hurdle * k)
        self.assertFalse(wp.entry_signal(float("nan"), 5, 0.679, 10, 0, 0, 1.5))
        self.assertFalse(wp.entry_signal(10, 0, 0.679, 10, 0, 0, 1.5))


class TestStats(unittest.TestCase):
    def test_nw_ols_recovers_slope(self):
        rng = np.random.default_rng(0)
        x = rng.normal(size=500)
        y = 2.0 + 1.5 * x + rng.normal(scale=0.1, size=500)
        r = wp.newey_west_ols(y, x, lags=5)
        self.assertAlmostEqual(r["b"], 1.5, places=1)
        self.assertGreater(r["t_b"], 50)

    def test_nw_lag0_equals_white(self):
        x = np.array([0.0, 1.0, 2.0, 3.0, 4.0])
        y = np.array([1.0, 1.9, 3.2, 3.8, 5.1])
        r = wp.newey_west_ols(y, x, lags=0)
        X = np.column_stack([np.ones(5), x])
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        u = y - X @ b
        xi = np.linalg.inv(X.T @ X)
        v = xi @ (X.T * u**2) @ X @ xi
        self.assertAlmostEqual(r["se_b"], math.sqrt(v[1, 1]), places=12)

    def test_mde_and_deff(self):
        self.assertAlmostEqual(wp.ar1_deff(0.0, 0.9), 1.0)
        self.assertAlmostEqual(wp.ar1_deff(1.0, 0.9), 19.0)
        # (1.96 + 0.8416) * 10 * 1 / (10 * 1) = 2.8016
        self.assertAlmostEqual(wp.mde80_slope(10.0, 1.0, 100, 1.0), 2.8016, places=4)

    def test_did(self):
        self.assertAlmostEqual(wp.did([10, 12], [4, 6], [1, 1], [2, 2]), -7.0)


if __name__ == "__main__":
    unittest.main()
