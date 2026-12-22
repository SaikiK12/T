import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from scripts import fetch_defi_yields as fy

USDC_ETH = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
USDCE_ARB = "0xFF970A61A04b1cA14834A43f5dE4533eBDDB5CC8"


def pool(pid, project="aave-v3", chain="Ethereum", symbol="USDC", tvl=1e8, under=(USDC_ETH,), **kw):
    return dict(pool=pid, project=project, chain=chain, symbol=symbol, tvlUsd=tvl, stablecoin=True,
                exposure="single", underlyingTokens=list(under), **kw)


class DefiYieldsTest(unittest.TestCase):
    def test_selection_rule(self):
        self.assertTrue(fy.selected(pool("a")))
        self.assertFalse(fy.selected(pool("b", tvl=49e6)))                                 # TVL floor
        self.assertFalse(fy.selected(pool("c", chain="Arbitrum", symbol="USDC.E", under=(USDCE_ARB,))))
        self.assertFalse(fy.selected(pool("d", project="maple")))
        self.assertFalse(fy.selected(pool("e", chain="Polygon")))
        self.assertFalse(fy.selected(pool("f", symbol="STEAKUSDC")))                       # vault names: Morpho only
        self.assertTrue(fy.selected(pool("g", project="morpho-blue", symbol="STEAKUSDC")))
        self.assertFalse(fy.selected(pool("h", project="morpho-blue", symbol="SXUSD", under=(USDCE_ARB,))))
        self.assertFalse(fy.selected(pool("i") | {"exposure": "multi"}))

    def test_reference_rows_are_kept_and_marked(self):
        rows = fy.select([pool("aave1", tvl=3e8), pool("aave2", tvl=1e8),
                          pool(fy.SUSDE_POOL, project="ethena-usde", symbol="SUSDE", under=("0x9d39",))])
        roles = {r["pool"]: r["role"] for r in rows}
        self.assertEqual(roles, {"aave1": "selected+reference", "aave2": "selected", fy.SUSDE_POOL: "reference"})

    def test_chart_is_cached_and_panel_has_one_row_per_day(self):
        body = json.dumps({"status": "success", "data": [
            {"timestamp": "2024-01-01T23:01:00.000Z", "tvlUsd": 1e8, "apy": 5.0, "apyBase": 4.0, "apyReward": None},
            {"timestamp": "2024-01-02T23:02:00.000Z", "tvlUsd": 1e8, "apy": 5.5, "apyBase": 5.5},
            {"timestamp": "2024-01-02T23:30:00.000Z", "tvlUsd": 2e8, "apy": 6.0, "apyBase": 6.0}]}).encode()
        calls = []
        with tempfile.TemporaryDirectory() as d:
            get = lambda u: calls.append(u) or body
            _, data = fy.chart("p1", Path(d), get)
            fy.chart("p1", Path(d), get)
            self.assertEqual(len(calls), 1)
            p = fy.panel("p1", data)
            self.assertEqual(list(p.columns), fy.PANEL_COLS)
            self.assertEqual(p.date.dt.strftime("%Y-%m-%d").tolist(), ["2024-01-01", "2024-01-02"])
            self.assertEqual(p.apy.tolist(), [5.0, 6.0])
            with self.assertRaises(ValueError):
                fy.chart("p2", Path(d), lambda u: b"<html>error</html>")

    def test_prices_round_to_the_nearest_day_and_tbill_refuses_html(self):
        def get(url):
            return json.dumps({"coins": {"ethereum:0x": {"prices": [
                {"timestamp": int(pd.Timestamp("2024-01-01 23:58").timestamp()), "price": 1.0},
                {"timestamp": int(pd.Timestamp("2024-01-03 00:02").timestamp()), "price": 0.99}]}}}).encode()
        with tempfile.TemporaryDirectory() as d:
            df, n = fy.prices("USDC", "ethereum:0x", "2024-01-01", pd.Timestamp("2024-01-05"), Path(d), get)
            self.assertEqual(n, 1)
            self.assertEqual(df.date.dt.strftime("%Y-%m-%d").tolist(), ["2024-01-02", "2024-01-03"])
            with self.assertRaises(ValueError):
                fy.tbill("2026-12-21", Path(d), lambda u: b"<!DOCTYPE html>Access Denied")
            body, tb = fy.tbill("2026-12-21", Path(d), lambda u: b"observation_date,DGS3MO_20261221\n2026-12-17,3.6\n")
            self.assertEqual(tb.columns.tolist(), ["date", "dgs3mo"])
            self.assertTrue((Path(d) / "dgs3mo.csv").exists())


if __name__ == "__main__":
    unittest.main()
