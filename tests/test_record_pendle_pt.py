import csv
import gzip
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("record_pendle_pt", ROOT / "scripts" / "record_pendle_pt.py")
rp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rp)

NOW = datetime(2026, 12, 9, 0, 41, tzinfo=timezone.utc)
MKT = {"chainId": 42161, "name": "sUSDai", "address": "0xF861", "expiry": "2027-02-25T00:00:00.000Z",
       "pt": "42161-0xPT", "underlyingAsset": "42161-0xUND", "accountingAsset": "42161-0xACC",
       "categoryIds": ["stables", "rwa"],
       "details": {"liquidity": 2.87e6, "totalTvl": 2.5e7, "tradingVolume": 7931.0, "impliedApy": 0.119,
                   "underlyingApy": 0.072, "feeRate": 0.0034, "totalPt": 1.0e6}}
GONE = {"chainId": 1, "name": "xUSD", "address": "0xDEAD", "expiry": "2025-12-18T00:00:00.000Z"}


def fake_fetch(path, pause=0):
    if path.startswith("/v1/markets/all?isActive=true"):
        return {"markets": [MKT]}
    if path.startswith("/v1/markets/all?isActive=false"):
        return {"markets": [GONE]}
    if "/assets/prices" in path:
        return {"prices": {"0xpt": 0.9757, "0xund": 1.1306, "0xacc": 1.0}}
    if path.endswith("/data"):
        return {"timestamp": "2026-12-09T00:00:00.000Z", "liquidity": {"usd": 2871308.6}, "ptDiscount": 0.0238}
    raise AssertionError(path)


class RecordPendleTest(unittest.TestCase):
    def test_bare_and_days_left(self):
        self.assertEqual(rp.bare("42161-0xAbC"), "0xabc")
        self.assertEqual(rp.bare(""), "")
        self.assertEqual(rp.days_left("2026-12-10T00:41:00.000Z", NOW), 1.0)

    def test_row_joins_prices_and_data(self):
        r = rp.snap_row(MKT, fake_fetch("/x/data"), {"0xpt": 0.9757, "0xacc": 1.0}, NOW)
        self.assertEqual(r["market"], "0xf861")
        self.assertEqual(r["pt_usd"], 0.9757)
        self.assertEqual(r["accounting_usd"], 1.0)
        self.assertEqual(r["underlying_usd"], "")      # missing price stays empty, never a guess
        self.assertEqual(r["pt_discount"], 0.0238)
        self.assertEqual(r["categories"], "stables;rwa")
        self.assertEqual(set(r), set(rp.SNAP_COLS))

    def test_row_without_data(self):
        r = rp.snap_row(MKT, None, {}, NOW)
        self.assertEqual(r["pt_discount"], "")
        self.assertEqual(r["implied_apy"], 0.119)

    def test_record_writes_day_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rp.record(d, pause=0, now=NOW, fetch=fake_fetch), 0)
            snap = Path(d) / "snapshots" / "2026-12-09.csv"
            raw = snap.read_bytes()
            self.assertNotIn(b"\r\n", raw)
            rows = list(csv.DictReader(open(snap)))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["implied_apy"], "0.119")
            listing = list(csv.DictReader(open(Path(d) / "listing" / "2026-12-09.csv")))
            self.assertEqual({(x["market"], x["is_active"]) for x in listing}, {("0xf861", "1"), ("0xdead", "0")})
            with gzip.open(Path(d) / "raw" / "2026-12-09" / "market_data.json.gz", "rt") as f:
                self.assertIn("42161-0xf861", json.load(f))
            calls = []
            self.assertEqual(rp.record(d, pause=0, now=NOW, fetch=lambda p, pause=0: calls.append(p)), 0)
            self.assertEqual(calls, [])                 # the day exists: no call, nothing rewritten
            self.assertEqual(snap.read_bytes(), raw)

    def test_prices_are_batched(self):
        many = [dict(MKT, address=f"0xM{i}", pt=f"42161-0xP{i:02d}", underlyingAsset=f"42161-0xU{i:02d}",
                     accountingAsset="42161-0xACC") for i in range(15)]
        seen = []

        def f(path, pause=0):
            if path.startswith("/v1/markets/all?isActive=true"):
                return {"markets": many}
            if "/assets/prices" in path:
                addrs = path.split("addresses=")[1].split(",")
                seen.append(len(addrs))
                return {"prices": {a: 1.0 for a in addrs}}
            return fake_fetch(path)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rp.record(d, pause=0, now=NOW, fetch=f), 0)
            rows = list(csv.DictReader(open(Path(d) / "snapshots" / "2026-12-09.csv")))
        self.assertEqual(sorted(seen), [11, 20])          # 31 addresses in two calls of at most 20
        self.assertTrue(all(r["pt_usd"] == "1.0" for r in rows))

    def test_no_active_list_fails(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rp.record(d, pause=0, now=NOW, fetch=lambda p, pause=0: None), 1)
            self.assertFalse((Path(d) / "snapshots").exists())


if __name__ == "__main__":
    unittest.main()
