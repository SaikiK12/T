import pathlib
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import run_oi_absorb as r  # noqa: E402


def trades(rows):
    return pd.DataFrame(rows, columns=["t", "p", "q", "sell"])


class Walls(unittest.TestCase):
    def test_outsized_strike_is_a_wall(self):
        w = r.walls_from_oi([100, 110, 120], [9, 2359, 10])
        self.assertEqual(len(w), 1)
        self.assertEqual(w[0]["strike"], 110)
        self.assertAlmostEqual(w[0]["lo"], 105)
        self.assertAlmostEqual(w[0]["hi"], 115)

    def test_neighbour_of_similar_size_is_not_a_wall(self):
        self.assertEqual(r.walls_from_oi([100, 110, 120], [100, 120, 110]), [])

    def test_planted_ratio_below_twenty_is_not_a_wall(self):
        self.assertEqual(r.walls_from_oi([100, 110, 120], [10, 190, 10]), [])


class Signal(unittest.TestCase):
    def setUp(self):
        self.walls = pd.DataFrame([{"known": 0, "strike": 110.0, "lo": 105.0, "hi": 115.0, "oi": 2000.0}])
        self.bar = {"t0": 0, "t1": r.BAR_MS, "o": 116.0, "h": 116.5, "l": 106.0, "c": 112.0}

    def test_failed_sellers_fire(self):
        tr = trades([
            (10, 114.0, 1.0, True),
            (20, 108.0, 10.0, True),
            (30, 108.0, 1.0, False),
            (40, 112.0, 1.0, False),
        ])
        sig = r.signal_on_bar(self.bar, tr, self.walls)
        self.assertIsNotNone(sig)
        self.assertEqual(sig["node"], 108.0)

    def test_close_below_the_node_does_not_fire(self):
        bar = dict(self.bar, c=107.0)
        tr = trades([(10, 108.0, 10.0, True), (20, 107.0, 1.0, False)])
        self.assertIsNone(r.signal_on_bar(bar, tr, self.walls))

    def test_low_through_the_zone_does_not_fire(self):
        bar = dict(self.bar, l=104.0)
        tr = trades([(10, 108.0, 10.0, True), (20, 112.0, 1.0, False)])
        self.assertIsNone(r.signal_on_bar(bar, tr, self.walls))

    def test_buy_volume_not_half_of_sell_does_not_fire(self):
        tr = trades([(10, 108.0, 3.0, True), (20, 109.0, 3.0, False), (30, 112.0, 1.0, False)])
        self.assertIsNone(r.signal_on_bar(self.bar, tr, self.walls))


class Fill(unittest.TestCase):
    def test_target_is_the_prior_buy_node_above_entry(self):
        tr = trades([
            (80_000, 120.0, 8.0, False),
            (120_000, 119.0, 1.0, False),
            (300_000, 112.0, 1.0, True),
        ])
        self.assertEqual(r.target_price(tr, 300_000, 112.0), 120.0)

    def test_stop_hits_on_the_trade_path(self):
        tr = trades([
            (0, 112.0, 1.0, False),
            (1_000, 111.0, 1.0, True),
            (2_000, 104.0, 1.0, True),
            (3_000, 120.0, 1.0, False),
        ])
        fill = r.simulate_trade(tr, 0, stop=105.0, target=120.0)
        self.assertEqual(fill["reason"], "stop")
        self.assertEqual(fill["exit_p"], 104.0)

    def test_target_hits_on_the_trade_path(self):
        tr = trades([
            (0, 112.0, 1.0, False),
            (1_000, 115.0, 1.0, False),
            (2_000, 120.0, 1.0, False),
        ])
        fill = r.simulate_trade(tr, 0, stop=105.0, target=120.0)
        self.assertEqual(fill["reason"], "target")


class CleanCopy(unittest.TestCase):
    def test_hour_walls_need_the_hour_to_end(self):
        eoh = pd.DataFrame({
            "t": [0, 0, 0],
            "strike": [100.0, 110.0, 120.0],
            "openinterest_contracts": [9.0, 2359.0, 10.0],
        })
        w = r.hour_walls(eoh)
        self.assertEqual(int(w.iloc[0]["known"]), 3_600_000)


if __name__ == "__main__":
    unittest.main()
