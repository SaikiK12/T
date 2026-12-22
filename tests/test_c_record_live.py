"""Track C live recorder: per-venue symbol names, subscriptions and the chunk log, without network."""
import csv
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import c_record_live as r


class RecordLiveTest(unittest.TestCase):
    def test_venue_names(self):
        n = r.venue_names(["SOLUSDT", "1000PEPEUSDT"])
        self.assertEqual(n["binance"], ["SOL", "1000PEPE"])
        self.assertEqual(n["mexc"], ["SOL", "PEPE"])
        self.assertEqual(n["lighter"], ["SOL", "1000PEPE"])
        self.assertEqual(n["hyperliquid"], ["SOL", "kPEPE"])

    def test_streams_filter_unlisted(self):
        n = r.venue_names(["SOLUSDT", "1000PEPEUSDT", "POWERUSDT"])
        with mock.patch.object(r, "lighter_markets", return_value={"SOL": 2, "1000PEPE": 9}), \
                mock.patch.object(r, "hyperliquid_coins", return_value={"SOL", "kPEPE"}):
            s = {(v, name): subs for v, name, url, subs, *_ in
                 r.streams(n, {"binance", "mexc", "lighter", "hyperliquid"})}
        url = [u for v, name, u, *_ in r.streams(n, {"binance"}) if name == "bookTicker"][0]
        self.assertIn("1000pepeusdt@bookTicker", url)
        self.assertEqual(len(s[("mexc", "depth_deal")]), 6)
        self.assertEqual({x["channel"] for x in s[("lighter", "book_ticker_trade")]},
                         {f"{c}/{m}" for c in ("order_book", "ticker", "trade") for m in (2, 9)})
        self.assertEqual({x["subscription"]["coin"] for x in s[("hyperliquid", "l2Book_bbo_trades")]},
                         {"SOL", "kPEPE"})

    def test_chunk_log_appends(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            r.chunk(out, "start", ["--x"])
            r.chunk(out, "end", ["--x"], {"a": 2, "b": 3})
            rows = list(csv.DictReader(open(out / "chunks.csv")))
            self.assertEqual([x["event"] for x in rows], ["start", "end"])
            self.assertEqual(rows[1]["messages"], "5")

    def test_hourly_files_are_per_pid(self):
        with tempfile.TemporaryDirectory() as d:
            w = r.Hourly(d)
            w.write("x\n", 1797882891027029139)
            w.close()
            files = list(Path(d).rglob("*.jsonl.gz"))
            self.assertEqual(len(files), 1)
            self.assertTrue(files[0].name.endswith(f"-{r.os.getpid()}.jsonl.gz"))


if __name__ == "__main__":
    unittest.main()
