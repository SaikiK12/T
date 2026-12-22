"""Known-answer tests for the Kraken who-pays study: the cut-drop rule of the analytics fetch, the net-share and
Hyperliquid premium arithmetic, the funding gap on a hand-made fixture (units and signs), and the Fama-MacBeth step."""
import csv
import importlib.util
import json
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fka = _load("fetch_kraken_analytics")
kwp = _load("kraken_who_pays")
CUT = fka.CUT_S
D = 86400


class CutRule(unittest.TestCase):
    def test_cut_is_2026_10_01(self):
        self.assertEqual(CUT, 1790812800)
        self.assertEqual(kwp.CUT_MS, CUT * 1000)

    def test_daily_bucket_ending_at_cut_is_kept_later_ones_dropped(self):
        ts = [CUT - 2 * D, CUT - D, CUT, CUT + D]
        data = {"top20Percent": {"longCount": [1, 2, 3, 4], "openInterest": ["10", "20", "30", "40"]}}
        kts, kd, dropped = fka.cut_series(ts, data, D)
        self.assertEqual(kts, [CUT - 2 * D, CUT - D])          # the 09-30 bucket ends exactly at the cut
        self.assertEqual(kd, {"top20Percent": {"longCount": [1, 2], "openInterest": ["10", "20"]}})
        self.assertEqual(dropped, 2)

    def test_hourly_and_ohlc(self):
        ts = [CUT - 7200, CUT - 3600, CUT - 1800]                # a bucket straddling the cut is dropped too
        kts, kd, dropped = fka.cut_series(ts, [[1, 2, 0, 1], [1, 3, 1, 2], [9, 9, 9, 9]], 3600)
        self.assertEqual(kts, [CUT - 7200, CUT - 3600])
        self.assertEqual(kd, [[1, 2, 0, 1], [1, 3, 1, 2]])
        self.assertEqual(dropped, 1)

    def test_misaligned_raises(self):
        with self.assertRaises(ValueError):
            fka.cut_series([CUT - D, CUT - 2 * D], {"a": [1]}, D)

    def test_fetch_series_writes_nothing_past_the_cut(self):
        pages = [
            {"result": {"timestamp": [CUT - 3 * D, CUT - 2 * D], "more": True,
                        "data": {"longCount": [5, 6], "shortCount": [1, 2]}}, "errors": []},
            {"result": {"timestamp": [CUT - D, CUT, CUT + D], "more": False,
                        "data": {"longCount": [7, 8, 9], "shortCount": [3, 4, 5]}}, "errors": []},
        ]
        calls = []

        def fake(url, tries=6):
            calls.append(url)
            return json.dumps(pages[len(calls) - 1]).encode()

        orig = fka.fetch
        fka.fetch = fake
        try:
            ts, data, log = fka.fetch_series("PF_TESTUSD", "long-short-info", D, CUT - 3 * D)
        finally:
            fka.fetch = orig
        self.assertEqual(ts, [CUT - 3 * D, CUT - 2 * D, CUT - D])
        self.assertEqual(data, {"longCount": [5, 6, 7], "shortCount": [1, 2, 3]})
        self.assertEqual((log["kept"], log["dropped"]), (3, 2))
        self.assertIn(f"to={CUT - 1}", calls[0])
        self.assertIn(f"since={CUT - D}", calls[1])               # next page starts after the last bucket


class Arithmetic(unittest.TestCase):
    def test_net_short_share(self):
        got = kwp.net_short_share([91, 10, 0, 5], [20, 30, 0, 5])
        self.assertAlmostEqual(got[0], (20 - 91) / 111)           # -0.63964: more long accounts
        self.assertAlmostEqual(got[1], 0.5)
        self.assertTrue(math.isnan(got[2]))
        self.assertEqual(got[3], 0.0)

    def test_hl_premium_inversion(self):
        # r = (P + clamp(1e-4 - P, +-5e-4)) / 8 per hour
        p, floor = kwp.hl_premium_8h([1.25e-5, -2e-4 / 8, 3e-4 / 8])
        self.assertAlmostEqual(p[0], 1e-4)                        # at the floor: imputed band centre
        self.assertAlmostEqual(p[1], -7e-4)                       # 8r = P + c below the band
        self.assertAlmostEqual(p[2], 8e-4)                        # 8r = P - c above the band
        self.assertEqual(list(floor), [True, False, False])
        for prem in [-9e-4, 2e-4, 7e-4]:                           # round trip outside / inside the band
            r = (prem + np.clip(1e-4 - prem, -5e-4, 5e-4)) / 8
            back, f = kwp.hl_premium_8h([r])
            self.assertAlmostEqual(back[0], prem if not f[0] else 1e-4)


class FundingFixture(unittest.TestCase):
    """One coin, two days. Kraken pays -1e-5 per hour (shorts pay longs), HL pays the floor 1.25e-5 per hour, so a
    long Kraken / short HL book collects 24 * 1e-5 = 2.4 bp + 24 * 1.25e-5 = 3.0 bp = 5.4 bp per day of notional.
    A Kraken settlement at the cut with a huge rate must not be read."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        fund, ana = root / "fund", root / "ana"
        for sub in ["kraken/funding", "kraken/bars", "hyperliquid/funding"]:
            (fund / sub).mkdir(parents=True)
        d0 = CUT - 2 * D
        hours = [(d0 + h * 3600) * 1000 for h in range(48)]
        pd.DataFrame({"t": hours + [CUT * 1000], "rate": [-1e-5] * 48 + [0.5]}).to_parquet(
            fund / "kraken/funding/PF_TESTUSD.parquet")
        pd.DataFrame({"t": [h + 63 for h in hours], "rate": [1.25e-5] * 48}).to_parquet(
            fund / "hyperliquid/funding/TEST.parquet")
        pd.DataFrame({"t": [d0 * 1000, (d0 + D) * 1000], "close": [2.0, 4.0], "volume": [10.0, 10.0]}).to_parquet(
            fund / "kraken/bars/PF_TESTUSD.parquet")
        with open(fund / "hyperliquid/contracts.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["symbol", "base", "quote", "asset", "multiplier", "dex", "status", "growth_mode"])
            w.writerow(["TEST", "TEST", "USDC", "TESTUSDT", "1.0", "", "live", ""])
        ts = [d0, d0 + D]
        series = {
            "open-interest": [["100", "120", "90", "110"], ["110", "130", "100", "120"]],
            "long-short-info": {"longCount": [30, 20], "shortCount": [10, 20]},
            "top-traders": {"top20Percent": {"openInterest": ["55", "60"], "longCount": [3, 2],
                                             "shortCount": [5, 2]}},
            "cvd": {"buy_volume": ["6", "4"], "sell_volume": ["4", "6"], "cvd": ["2", "0"]},
            "liquidation-volume": ["11", "0"],
        }
        for typ, data in series.items():
            (ana / "daily" / typ).mkdir(parents=True)
            (ana / "daily" / typ / "PF_TESTUSD.json").write_text(json.dumps(
                {"symbol": "PF_TESTUSD", "type": typ, "interval": D, "timestamp": ts, "data": data}))
        with open(ana / "universe.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["symbol", "asset", "multiplier", "listed_ms"])
            w.writerow(["PF_TESTUSD", "TESTUSDT", "1.0", (d0 - 9 * D) * 1000])
        self.orig = (kwp.FUND, kwp.START_MS)
        kwp.FUND, kwp.START_MS = fund, d0 * 1000
        self.ana = ana

    def tearDown(self):
        kwp.FUND, kwp.START_MS = self.orig
        self.tmp.cleanup()

    def test_panel_units_and_signs(self):
        pan, _ = kwp.build_panel(self.ana)
        self.assertEqual(len(pan), 2)
        np.testing.assert_allclose(pan["k_long_bp"], [2.4, 2.4])
        np.testing.assert_allclose(pan["hl_short_bp"], [3.0, 3.0])
        np.testing.assert_allclose(pan["gap_bp"], [5.4, 5.4])
        np.testing.assert_allclose(pan["hl_floor"], [1.0, 1.0])
        np.testing.assert_allclose(pan["net_short"], [-0.5, 0.0])
        np.testing.assert_allclose(pan["top_net"], [0.25, 0.0])
        np.testing.assert_allclose(pan["oi_usd"], [220.0, 480.0])          # OI close x Kraken close
        np.testing.assert_allclose(pan["ofi"], [0.2, -0.2])
        np.testing.assert_allclose(pan["liq_rate"], [0.1, 0.0])
        np.testing.assert_allclose(pan["age"], [9, 10])


class FamaMacBeth(unittest.TestCase):
    def test_slopes_mean_and_t(self):
        x = np.arange(6.0)
        rows = []
        for per, (a, b) in enumerate([(1, 2), (-1, 4), (0, 3)]):
            rows += [{"m": per, "x": xi, "y": a + b * xi} for xi in x]
        df = pd.DataFrame(rows)
        tab, betas = kwp.fama_macbeth(df, "y", ["x"], "m", min_n=3, standardize=False)
        np.testing.assert_allclose(betas["x"], [2, 4, 3])
        r = tab.iloc[0]
        self.assertAlmostEqual(r["coef"], 3.0)
        self.assertAlmostEqual(r["sd"], 1.0)
        self.assertAlmostEqual(r["t"], 3.0 / (1.0 / math.sqrt(3)))       # 5.196
        self.assertEqual(r["positive"], 3)
        tab_z, betas_z = kwp.fama_macbeth(df, "y", ["x"], "m", min_n=3, standardize=True)
        np.testing.assert_allclose(betas_z["x"], np.array([2, 4, 3]) * x.std(ddof=1))   # per 1 sd of x
        self.assertAlmostEqual(tab_z.iloc[0]["t"], tab.iloc[0]["t"])

    def test_two_way_demean_balanced(self):
        rng = np.random.default_rng(0)
        df = pd.DataFrame([(i, t) for i in range(4) for t in range(5)], columns=["coin", "day"])
        df["v"] = rng.normal(size=len(df))
        got = kwp.demean(df, ["v"], ["coin", "day"])["v"]
        want = (df["v"] - df.groupby("coin")["v"].transform("mean") - df.groupby("day")["v"].transform("mean")
                + df["v"].mean())
        np.testing.assert_allclose(got, want, atol=1e-9)

    def test_cluster_covariance_one_regressor(self):
        # y = b x + u with two clusters; CR1 by hand: (sum_g (x_g'u_g)^2) / (x'x)^2 * G/(G-1) * (N-1)/(N-K)
        x = np.array([1.0, 2.0, 3.0, 4.0])
        y = np.array([1.0, 2.5, 2.5, 4.5])
        g = np.array([0, 0, 1, 1])
        b, V, u = kwp.ols_cluster(y, x[:, None], g)
        bh = (x @ y) / (x @ x)
        uh = y - bh * x
        meat = (x[:2] @ uh[:2]) ** 2 + (x[2:] @ uh[2:]) ** 2
        self.assertAlmostEqual(b[0], bh)
        self.assertAlmostEqual(V[0, 0], meat / (x @ x) ** 2 * 2 / 1 * 3 / 3)


if __name__ == "__main__":
    unittest.main()
