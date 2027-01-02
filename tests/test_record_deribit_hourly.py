import json
import tempfile
import time
import unittest
from pathlib import Path

import pyarrow.parquet as pq

from scripts import record_deribit_hourly as rd


BTC = [{"instrument_name": "BTC-27NOV26-100000-C", "open_interest": 10.0, "mark_iv": 50.0, "mark_price": 0.01,
        "bid_price": 0.009, "ask_price": 0.011, "underlying_price": 100000.0, "underlying_index": "BTC-27NOV26",
        "estimated_delivery_price": 99950.0, "volume_usd": 1000.0},
       {"instrument_name": "BTC-27NOV26-100000-P", "open_interest": 4.0, "mark_iv": 50.0, "mark_price": 0.01,
        "bid_price": None, "ask_price": 0.011, "underlying_price": 100000.0, "underlying_index": "BTC-27NOV26",
        "estimated_delivery_price": 99950.0, "volume_usd": 10.0},
       {"instrument_name": "BTC-PERPETUAL", "open_interest": 1.0}]
ETH = [{"instrument_name": "ETH-5DEC26-4000-C", "open_interest": 7.0, "mark_iv": 60.0, "mark_price": 0.02,
        "bid_price": 0.019, "ask_price": 0.021, "underlying_price": 4000.0, "underlying_index": "ETH-5DEC26",
        "estimated_delivery_price": 3990.0, "volume_usd": 20.0}]
NOW = time.strptime("2027-01-02 11:00:00", "%Y-%m-%d %H:%M:%S")
R1456_COLS = ("ts", "base", "strike", "oi", "expiry_ms", "cp", "mark_iv", "mark_price", "underlying_price")


def chain(currency):
    if currency == "BTC":
        return BTC, 1_700_000_000_000_000
    if currency == "ETH":
        return ETH, 1_700_000_000_000_100
    raise AssertionError(currency)


def eth_down(currency):
    if currency == "ETH":
        raise OSError("down")
    return chain(currency)


def both_down(currency):
    raise OSError(f"{currency} down")


def read_parquet(path):
    return pq.read_table(path).to_pylist()


class DeribitHourlyTest(unittest.TestCase):
    def test_parse_expiry_is_08_utc(self):
        base, exp, k, cp = rd.parse("BTC-27NOV26-73000-P")
        self.assertEqual((base, k, cp), ("BTC", 73000.0, "P"))
        self.assertEqual(exp, 1795766400000)  # 2026-11-27 08:00 UTC
        self.assertIsNone(rd.parse("BTC-PERPETUAL"))

    def test_complete_snapshot_matches_r1456_path_and_schema(self):
        with tempfile.TemporaryDirectory() as d:
            rc = rd.main(["--out", d], get=chain, now=NOW)
            self.assertEqual(rc, 0)
            folder = Path(d) / "2027-01-02"
            parquet_path = folder / "11.parquet"
            side = json.loads((folder / "11.json").read_text(encoding="utf-8"))
            rows = read_parquet(parquet_path)
            self.assertEqual(sorted(p.name for p in folder.glob("*.parquet")), ["11.parquet"])
            self.assertEqual(sorted(r["instrument"] for r in rows),
                             ["BTC-27NOV26-100000-C", "BTC-27NOV26-100000-P", "ETH-5DEC26-4000-C"])
            self.assertTrue(side["complete"])
            self.assertFalse(side["partial"])
            self.assertEqual(side["failed"], [])
            self.assertEqual(side["currencies"]["BTC"]["rows"], 2)
            self.assertEqual(side["currencies"]["ETH"]["rows"], 1)
            self.assertEqual(side["rows"], 3)
            self.assertEqual(side["file"], "2027-01-02/11.parquet")
            for col in R1456_COLS:
                self.assertIn(col, rows[0])
            self.assertEqual({r["base"] for r in rows}, {"BTC", "ETH"})
            self.assertEqual({r["cp"] for r in rows}, {"C", "P"})
            self.assertTrue(all(r["ts"] for r in rows))
            # R1456 sums call and put oi by strike
            btc_100k = sum(r["oi"] for r in rows if r["base"] == "BTC" and r["strike"] == 100000.0)
            self.assertEqual(btc_100k, 14.0)
            mtime = parquet_path.stat().st_mtime_ns
            self.assertEqual(rd.main(["--out", d], get=chain, now=NOW), 0)
            self.assertEqual(parquet_path.stat().st_mtime_ns, mtime)

    def test_partial_failure_keeps_the_other_currency_marks_partial_and_exits_red(self):
        with tempfile.TemporaryDirectory() as d:
            rc = rd.main(["--out", d], get=eth_down, now=NOW)
            self.assertEqual(rc, 1)
            folder = Path(d) / "2027-01-02"
            self.assertFalse((folder / "11.parquet").exists())
            self.assertEqual(list(folder.glob("*.parquet")), [])
            partial = folder / "11.parquet.partial"
            side = json.loads((folder / "11.json").read_text(encoding="utf-8"))
            rows = read_parquet(partial)
            self.assertEqual(sorted(r["instrument"] for r in rows),
                             ["BTC-27NOV26-100000-C", "BTC-27NOV26-100000-P"])
            self.assertFalse(side["complete"])
            self.assertTrue(side["partial"])
            self.assertEqual(side["failed"], ["ETH"])
            self.assertEqual(side["currencies"]["BTC"]["ok"], True)
            self.assertEqual(side["currencies"]["BTC"]["rows"], 2)
            self.assertEqual(side["currencies"]["ETH"]["ok"], False)
            self.assertEqual(side["currencies"]["ETH"]["rows"], 0)
            self.assertIn("OSError", side["currencies"]["ETH"]["error"])
            self.assertEqual(side["file"], "2027-01-02/11.parquet.partial")
            self.assertEqual({r["currency"] for r in rows}, {"BTC"})

    def test_partial_hour_is_retried_and_can_become_complete(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rd.main(["--out", d], get=eth_down, now=NOW), 1)
            self.assertEqual(rd.main(["--out", d], get=chain, now=NOW), 0)
            folder = Path(d) / "2027-01-02"
            side = json.loads((folder / "11.json").read_text(encoding="utf-8"))
            rows = read_parquet(folder / "11.parquet")
            self.assertTrue(side["complete"])
            self.assertEqual(side["currencies"]["ETH"]["rows"], 1)
            self.assertEqual(len(rows), 3)
            self.assertFalse((folder / "11.parquet.partial").exists())
            self.assertEqual(sorted(p.name for p in folder.glob("*.parquet")), ["11.parquet"])

    def test_total_failure_writes_no_parquet_that_looks_complete(self):
        with tempfile.TemporaryDirectory() as d:
            rc = rd.main(["--out", d], get=both_down, now=NOW)
            self.assertEqual(rc, 1)
            folder = Path(d) / "2027-01-02"
            self.assertFalse((folder / "11.parquet").exists())
            self.assertFalse((folder / "11.parquet.partial").exists())
            self.assertEqual(list(folder.glob("*.parquet")), [])
            side = json.loads((folder / "11.json").read_text(encoding="utf-8"))
            self.assertFalse(side["complete"])
            self.assertTrue(side["partial"])
            self.assertEqual(side["failed"], ["BTC", "ETH"])
            self.assertIsNone(side["file"])
            self.assertEqual(side["rows"], 0)

    def test_empty_chain_is_a_failed_currency(self):
        def empty_eth(currency):
            if currency == "ETH":
                return [], 1
            return chain(currency)

        with tempfile.TemporaryDirectory() as d:
            rc = rd.main(["--out", d], get=empty_eth, now=NOW)
            self.assertEqual(rc, 1)
            folder = Path(d) / "2027-01-02"
            side = json.loads((folder / "11.json").read_text(encoding="utf-8"))
            self.assertEqual(side["failed"], ["ETH"])
            self.assertIn("empty option chain", side["currencies"]["ETH"]["error"])
            self.assertEqual(list(folder.glob("*.parquet")), [])
            rows = read_parquet(folder / "11.parquet.partial")
            self.assertEqual({r["currency"] for r in rows}, {"BTC"})


if __name__ == "__main__":
    unittest.main()
