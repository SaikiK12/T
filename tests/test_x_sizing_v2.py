"""Known-answer tests for x_sizing_v2 (R928): the Hyperliquid fill between 4h anchors, the account path (units and
signs), the no-backfill error and the cut guard of the Kraken loader."""
import importlib.util
import json
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("run_x_sizing_v2", ROOT / "scripts" / "run_x_sizing_v2.py")
rx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rx)


class FillTest(unittest.TestCase):
    def test_anchored_follows_kraken_times_interpolated_basis(self):
        # anchors at 0 and 4: H/K = 1.10 then 1.00 (log basis log 1.1 -> 0, linear in time)
        K = np.array([100.0, 102.0, 101.0, 99.0, 100.0, 103.0])
        anc = np.array([110.0, np.nan, np.nan, np.nan, 100.0, np.nan])
        h = rx.fill_between(anc, K, "anchored")
        lb = math.log(1.1)
        self.assertAlmostEqual(h[0], 110.0)
        self.assertAlmostEqual(h[1], 102.0 * math.exp(0.75 * lb))
        self.assertAlmostEqual(h[2], 101.0 * math.exp(0.50 * lb))
        self.assertAlmostEqual(h[4], 100.0)
        self.assertAlmostEqual(h[5], 103.0)          # after the last anchor: K x last basis (1.0)

    def test_step_holds_the_last_close_and_stands_in_after_the_end(self):
        K = np.array([100.0, 102.0, 101.0, 99.0, 100.0, 103.0])
        anc = np.array([110.0, np.nan, np.nan, np.nan, 100.0, np.nan])
        h = rx.fill_between(anc, K, "step")
        np.testing.assert_allclose(h[:5], [110.0, 110.0, 110.0, 110.0, 100.0])
        self.assertAlmostEqual(h[5], 103.0)

    def test_before_the_first_anchor_is_left_missing(self):
        K = np.array([100.0, 101.0, 102.0])
        anc = np.array([np.nan, 50.0, np.nan])
        h = rx.fill_between(anc, K, "anchored")
        self.assertTrue(np.isnan(h[0]))
        self.assertAlmostEqual(h[2], 102.0 * 0.5 / 1.01 * 1.0, places=9)


class AccountPathTest(unittest.TestCase):
    def setUp(self):
        self.daily = [{"day": 1, "date": "2026-01-01"}]
        # one coin, Kraken long: Kraken rises 2% then ends +1%; HL mirrors with a 1% dip at hour 1
        k = np.full(25, 100.0)
        k[1], k[2:] = 102.0, 101.0
        h = np.full(25, 200.0)
        h[1], h[2:] = 198.0, 202.0
        self.K, self.H = {"A": k}, {"A": h}

    def test_units_and_signs(self):
        tr = [{"coin": "A", "long": "kraken", "entry_day": 1, "exit_day": None}]
        a = rx.account_paths(self.daily, tr, self.K, self.H)
        self.assertAlmostEqual(a["R_k"][0], 0.01 / 20)      # long Kraken +1% on 1/20 of the notional
        self.assertAlmostEqual(a["X_k"][0], 0.0)            # never below the base
        self.assertAlmostEqual(a["R_h"][0], -0.01 / 20)     # short HL, HL +1% at 24:00
        self.assertAlmostEqual(a["X_h"][0], 0.01 / 20)      # worst hour: HL +1% against the short
        self.assertEqual(int(a["n_long_k"][0]), 1)

    def test_kraken_short_flips_both_accounts(self):
        tr = [{"coin": "A", "long": "hyperliquid", "entry_day": 1, "exit_day": None}]
        a = rx.account_paths(self.daily, tr, self.K, self.H)
        self.assertAlmostEqual(a["R_k"][0], -0.01 / 20)
        self.assertAlmostEqual(a["X_k"][0], 0.02 / 20)      # Kraken short, worst hour +2%
        self.assertAlmostEqual(a["R_h"][0], 0.01 / 20)
        self.assertAlmostEqual(a["X_h"][0], 0.01 / 20)      # HL long, worst hour -1%

    def test_missing_close_of_a_held_coin_is_an_error_not_a_zero(self):
        self.K["A"][5] = np.nan
        tr = [{"coin": "A", "long": "kraken", "entry_day": 1, "exit_day": None}]
        with self.assertRaises(rx.PriceGap):
            rx.account_paths(self.daily, tr, self.K, self.H)

    def test_unheld_coin_may_lack_prices(self):
        self.K["A"][:] = np.nan
        tr = [{"coin": "A", "long": "kraken", "entry_day": 2, "exit_day": None}]
        a = rx.account_paths(self.daily, tr, self.K, self.H)
        self.assertEqual(a["R_k"][0], 0.0)
        self.assertEqual(int(a["n_open"][0]), 0)


class LoaderTest(unittest.TestCase):
    def test_kraken_file_with_a_candle_at_the_cut_raises(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "PF_X.json"
            p.write_text(json.dumps({"candles": [{"time": rx.CUT_MS - rx.HOUR_MS, "close": "1"},
                                                 {"time": rx.CUT_MS, "close": "2"}]}))
            with self.assertRaises(RuntimeError):
                rx.kraken_json(p)

    def test_t1_band(self):
        self.assertEqual(rx.t1_verdict(1.5), "HOLD")
        self.assertEqual(rx.t1_verdict(1.45), "HOLD")
        self.assertEqual(rx.t1_verdict(1.44), "LOWER")


if __name__ == "__main__":
    unittest.main()
