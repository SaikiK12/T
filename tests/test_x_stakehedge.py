"""Known-answer tests for scripts/run_x_stakehedge.py and scripts/stake_hedge_fetch.py (x_stakehedge_v1, R893).
Synthetic data only."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "scripts"))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, _ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sh = _load("run_x_stakehedge")
fe = _load("stake_hedge_fetch")


class Units(unittest.TestCase):
    def test_bp_day(self):
        # 3.65%/yr = 365 bp / 365 days = 1.0 bp/day; 20%/yr = 2000/365 = 5.479 bp/day
        self.assertAlmostEqual(float(sh.bp_day(3.65)), 1.0, places=12)
        self.assertAlmostEqual(float(sh.bp_day(20.0)), 2000 / 365, places=12)

    def test_cut_and_start(self):
        self.assertEqual(pd.Timestamp(sh.CUT_MS, unit="ms", tz="UTC"), pd.Timestamp("2026-10-01", tz="UTC"))
        self.assertEqual(pd.Timestamp(sh.START_MS, unit="ms", tz="UTC"), pd.Timestamp("2026-01-01", tz="UTC"))

    def test_gap_sign(self):
        # Kraken longs pay 1e-5/h for 24 h (+2.4 bp/day), HL longs pay 2e-5/h (+4.8): D = 2.4 - 4.8 = -2.4 bp/day,
        # a Kraken discount; the carry's long-Kraken / short-HL leg earns +2.4.
        rows = []
        for v, r in (("kraken", 1e-5), ("hyperliquid", 2e-5)):
            rows.append({"venue": v, "asset": "XUSDT", "symbol": "X", "day": 20454, "f_bp": 1e4 * 24 * r, "count": 24})
        d = sh.gap_daily(pd.DataFrame(rows))
        self.assertAlmostEqual(float(d["D"].iloc[0]), -2.4, places=9)


class StakingTable(unittest.TestCase):
    def _csv(self, rows):
        f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
        pd.DataFrame(rows).to_csv(f.name, index=False)
        return f.name

    def test_best_mid_and_fill(self):
        base = {"country": "US", "query": "staking_only", "name": "x", "staking_type": "staking", "available": True,
                "bonded_lockup_s": 0}
        rows = []
        # ATOM: flexible 9-10 (mid 9.5), bonded 18-20 (mid 19) in Jan and Mar, missing in Feb (geo gap) -> filled
        for d in ("2026-01-10", "2026-03-06"):
            rows.append({**base, "snapshot": d.replace("-", "") + "000000", "date": d, "shortcode": "ATOM",
                         "flex_low": 9.0, "flex_high": 10.0, "bonded_low": 18.0, "bonded_high": 20.0})
        # ADA flexible only (2.5) in Jan; absent afterwards -> no fill (not listed on both sides)
        rows.append({**base, "snapshot": "20260110000000", "date": "2026-01-10", "shortcode": "ADA",
                     "flex_low": 2.5, "flex_high": 2.5, "bonded_low": np.nan, "bonded_high": np.nan})
        # a 0.1% opt-in reward is not staking
        rows.append({**base, "snapshot": "20260110000000", "date": "2026-01-10", "shortcode": "XRP",
                     "staking_type": "", "flex_low": 0.1, "flex_high": 0.1, "bonded_low": np.nan,
                     "bonded_high": np.nan})
        t = sh.staking_table(self._csv(rows)).set_index(["asset", "month"])
        self.assertAlmostEqual(t.loc[("ATOMUSDT", "2026-01"), "best_pct"], 19.0)
        self.assertAlmostEqual(t.loc[("ATOMUSDT", "2026-01"), "s_best"], 19.0 * 100 / 365)
        self.assertAlmostEqual(t.loc[("ATOMUSDT", "2026-01"), "s_flex"], 9.5 * 100 / 365)
        self.assertTrue(bool(t.loc[("ATOMUSDT", "2026-02"), "filled"]))
        self.assertAlmostEqual(t.loc[("ADAUSDT", "2026-01"), "best_pct"], 2.5)
        self.assertNotIn(("ADAUSDT", "2026-02"), t.index)
        self.assertNotIn("XRPUSDT", t.index.get_level_values(0))

    def test_events(self):
        rows = [{"asset": "DOTUSDT", "month": m, "best_pct": b} for m, b in
                zip(sh.MONTHS, [11.4, 11.4, 11.4, 5.4, 5.4, 5.4, 5.4, 5.4, 5.0])]
        rows += [{"asset": "NEARUSDT", "month": m, "best_pct": 4.2} for m in sh.MONTHS[4:]]
        ev = sh.events(pd.DataFrame(rows))
        k = {(r.asset, r.month): (r.kind, r.pred_sign_dD) for r in ev.itertuples()}
        self.assertEqual(k[("DOTUSDT", "2026-04")], ("rate_down", 1))      # cut -> discount shrinks -> D rises
        self.assertEqual(k[("NEARUSDT", "2026-05")], ("launch", -1))       # launch -> D falls
        self.assertNotIn(("DOTUSDT", "2026-09"), k)                       # 0.4 points: below the 1-point bar


class Estimators(unittest.TestCase):
    def test_pooled_recovers_slope(self):
        rng = np.random.default_rng(0)
        rows = []
        for i in range(60):
            s = rng.uniform(0, 3) if i < 20 else 0.0
            c = rng.normal()
            for m in sh.MONTHS:
                rows.append({"asset": f"C{i}", "month": m, "s": s, "c": c,
                             "D": -1.0 * s + 0.5 * c + {"2026-01": 2.0}.get(m, 0.0) + rng.normal(0, 0.05)})
        df = pd.DataFrame(rows)
        r, n, g = sh.pooled(df, "D", ["s", "c"])
        self.assertAlmostEqual(r["s"][0], -1.0, delta=0.02)
        self.assertEqual((n, g), (540, 60))

    def test_within_recovers_change(self):
        rows = []
        for i in range(30):
            for j, m in enumerate(sh.MONTHS):
                s = 2.0 if (i < 10 and j >= 4) else 0.0
                rows.append({"asset": f"C{i}", "month": m, "s": s, "D": 5.0 * i - 1.0 * s + 0.3 * j})
        w = sh.within(pd.DataFrame(rows), "D", ["s"])
        self.assertAlmostEqual(w["s"][0], -1.0, places=6)


class Parse(unittest.TestCase):
    def test_v1_and_v2_records(self):
        v1 = ('{"dehydratedAt":1,"state":{"data":{"allEarnStrategies":[{"shortcode":"ATOM","name":"Cosmos",'
              '"field_apy":{"low":"9.16","high":"9.92"},"field_bonded_apy":{"low":"18.32","high":"19.84"},'
              '"field_bonded_lockup_period":1814400,"field_staking_type":"staking","isAvailableForCountryCode":true}],'
              '"primaryAsset":{}}},"queryKey":["EARN_STRATEGIES_SUBSCRIBER",{"countryCode":"LT",'
              '"yieldSourceTypes":["staking"],"preventGeoFilter":true}]}')
        v2 = ('{"dehydratedAt":2,"state":{"data":{"ETH":{"shortcode":"ETH","name":"Ethereum","stakingBondedRaw":2.45,'
              '"stakingBondedLockupDays":6},"USDC":{"shortcode":"USDC","name":"USDC","defiRaw":6.1}}},'
              '"queryKey":["EARN_STRATEGIES_V2_SUBSCRIBER",{"countryCode":"US","limit":null},"earnStrategies"]}')
        out = fe.strategies(v1 + "<x>" + v2)
        self.assertEqual([(c, q) for c, q, _ in out], [("LT", "staking_only"), ("US", "v2_all")])
        self.assertEqual(out[0][2][0]["field_apy"]["high"], "9.92")
        eth = [r for r in out[1][2] if r["shortcode"] == "ETH"][0]
        self.assertEqual(eth["field_staking_type"], "staking")
        self.assertEqual(eth["field_bonded_apy"], {"low": 2.45, "high": 2.45})
        self.assertEqual(eth["field_bonded_lockup_period"], 6 * 86400)
        usdc = [r for r in out[1][2] if r["shortcode"] == "USDC"][0]
        self.assertEqual(usdc["field_staking_type"], "")


if __name__ == "__main__":
    unittest.main()
