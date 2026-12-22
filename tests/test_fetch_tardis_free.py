import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from scripts import fetch_tardis_free as f

CSV = ("exchange,symbol,timestamp,local_timestamp,id,side,price,amount\n"
       "binance-futures,BTCUSDT,1000050000,1000060000,1,buy,100.0,2\n"
       "binance-futures,BTCUSDT,1000000000,1000061000,2,sell,99.0,1\n"      # earlier exchange clock, later in file
       "binance-futures,BTCUSDT,1000090000,1000090000,3,sell,101.0,3\n"
       "binance-futures,BTCUSDT,1000250000,1000250000,4,unknown,102.0,5\n")


class FakeResponse:
    def __init__(self, status, body=b""):
        self.status_code, self.body = status, body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def iter_content(self, n):
        yield self.body


class FakeSession:
    def __init__(self, responses):
        self.responses, self.urls = dict(responses), []

    def get(self, u, **kw):
        self.urls.append(u)
        return self.responses[u]


class UrlAndDays(unittest.TestCase):
    def test_url_pattern(self):
        self.assertEqual(f.url("okex-swap", "trades", "2024-03-01", "BTC-USDT-SWAP"),
                         "https://datasets.tardis.dev/v1/okex-swap/trades/2024/03/01/BTC-USDT-SWAP.csv.gz")
        self.assertEqual(f.url("binance-futures", "liquidations", "2021-01-01", "PERPETUALS"),
                         "https://datasets.tardis.dev/v1/binance-futures/liquidations/2021/01/01/PERPETUALS.csv.gz")

    def test_2020_is_refused(self):
        with self.assertRaises(ValueError):
            f.url("binance-futures", "liquidations", "2020-12-01", "PERPETUALS")
        with self.assertRaises(ValueError):
            f.month_days("2020-11", "2021-02")

    def test_only_first_days(self):
        with self.assertRaises(ValueError):
            f.check_day("2024-03-02")
        self.assertEqual(f.month_days("2021-11", "2022-02"), ["2021-11-01", "2021-12-01", "2022-01-01", "2022-02-01"])

    def test_plan_puts_liquidations_first_with_grouped_symbol(self):
        p = f.plan(["bybit"], ["liquidations", "trades"], ["2021-06-01"])
        self.assertEqual(p[0], ("liquidations", "bybit", "PERPETUALS", "2021-06-01"))
        self.assertEqual(len(p), 1 + 5)


class Bars(unittest.TestCase):
    def test_100ms_bars_split_sides_and_sort_by_exchange_clock(self):
        b = f.bars_100ms([1000050000, 1000000000, 1000090000, 1000250000], ["buy", "sell", "sell", "unknown"],
                         [100.0, 99.0, 101.0, 102.0], [2, 1, 3, 5], ct_val=10)
        self.assertEqual(list(b.columns), f.BAR_COLS)
        self.assertEqual(b.t_ms.tolist(), [1000000, 1000200])
        r = b.iloc[0]
        self.assertEqual((r["first"], r["last"], r.low, r.high), (99.0, 101.0, 99.0, 101.0))
        self.assertEqual((r.buy_qty, r.sell_qty, r.n), (2.0, 4.0, 3))
        self.assertEqual((r.buy_notional, r.sell_notional), (2000.0, 99.0 * 10 + 303.0 * 10))
        r = b.iloc[1]                                # unknown side: counted in n and prices, in neither side
        self.assertEqual((r.buy_qty, r.sell_qty, r.n, r["first"]), (0.0, 0.0, 1, 102.0))

    def test_csv_round_trip_matches_array_path(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.csv.gz"
            p.write_bytes(gzip.compress(CSV.encode()))
            t = f.read_trades(p)
            codes = f.side_codes(t.column("side"))
            self.assertEqual(codes.tolist(), [1, -1, -1, 0])
            b = f.bars_100ms(t.column("timestamp").to_numpy(), codes, t.column("price").to_numpy(),
                             t.column("amount").to_numpy())
            self.assertEqual(b.n.sum(), 4)
            self.assertEqual(b.buy_notional.tolist(), [200.0, 0.0])

    def test_empty_input(self):
        b = f.bars_100ms([], [], [], [])
        self.assertEqual(len(b), 0)
        self.assertEqual(list(b.columns), f.BAR_COLS)


class ResumeAndJobs(unittest.TestCase):
    def test_is_done(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.parquet"
            self.assertFalse(f.is_done(None, p))
            self.assertTrue(f.is_done({"status": "missing"}, p))
            self.assertFalse(f.is_done({"status": "missing"}, p, retry_missing=True))
            self.assertFalse(f.is_done({"status": "error"}, p))
            self.assertFalse(f.is_done({"status": "ok", "out_bytes": 3}, p))   # output absent
            p.write_bytes(b"abc")
            self.assertTrue(f.is_done({"status": "ok", "out_bytes": 3}, p))
            self.assertFalse(f.is_done({"status": "ok", "out_bytes": 4}, p))   # size mismatch

    def test_trade_job_writes_bars_manifest_and_drops_raw(self):
        body = gzip.compress(CSV.encode())
        u = f.url("binance-futures", "trades", "2024-03-01", "BTCUSDT")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "data" / "tardis_free"
            old_root, f.ROOT = f.ROOT, Path(d)
            try:
                man = f.Manifest(root / "manifest.json")
                k, st = f.job("trades", "binance-futures", "BTCUSDT", "2024-03-01", man, root, False, 1.0,
                              FakeSession({u: FakeResponse(200, body)}))
            finally:
                f.ROOT = old_root
            self.assertEqual(st, "ok")
            e = json.loads((root / "manifest.json").read_text())["entries"][k]
            self.assertEqual((e["rows"], e["bars"], e["sha256"]), (4, 2, hashlib.sha256(body).hexdigest()))
            self.assertEqual(e["first_ts_us"], 1000000000)
            out = root / "bars100ms" / "binance-futures" / "BTCUSDT" / "2024-03-01.parquet"
            self.assertEqual(len(pd.read_parquet(out)), 2)
            self.assertTrue(f.is_done(e, out))
            self.assertEqual(list((root / "_tmp").iterdir()), [])

    def test_401_and_empty_file_are_missing_not_fatal(self):
        u1 = f.url("bybit", "trades", "2021-01-01", "DOGEUSDT")
        u2 = f.url("bybit", "liquidations", "2021-02-01", "PERPETUALS")
        empty = gzip.compress(b"exchange,symbol,timestamp,local_timestamp,id,side,price,amount\n")
        s = FakeSession({u1: FakeResponse(401), u2: FakeResponse(200, empty)})
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "tf"
            man = f.Manifest(root / "manifest.json")
            self.assertEqual(f.job("trades", "bybit", "DOGEUSDT", "2021-01-01", man, root, False, 1.0, s)[1], "missing")
            self.assertEqual(f.job("liquidations", "bybit", "PERPETUALS", "2021-02-01", man, root, False, 1.0, s)[1],
                             "missing")
            ents = json.loads((root / "manifest.json").read_text())["entries"]
            self.assertEqual(ents["trades/bybit/DOGEUSDT/2021-01-01"]["http"], 401)
            self.assertEqual(ents["liquidations/bybit/PERPETUALS/2021-02-01"]["reason"], "empty file")
            self.assertFalse((root / "liquidations" / "bybit" / "2021-02-01.csv.gz").exists())


class OkxContractValues(unittest.TestCase):
    def write(self, d, rows):
        (Path(d) / "okx_instruments.json").write_text(json.dumps({"instruments": rows}))

    def test_fetcher_and_frozen_runner_agree(self):
        from scripts import run_b_liqflow as r
        with tempfile.TemporaryDirectory() as d:
            self.write(d, [{"instId": "BTC-USDT-SWAP", "ctVal": "0.01", "ctMult": "1"},
                           {"instId": "DOGE-USDT-SWAP", "ctVal": "1000", "ctMult": None}])
            self.assertEqual(f.okx_ct_vals(root=Path(d)), r.ctvals(Path(d) / "okx_instruments.json"))
            self.assertEqual(f.okx_ct_vals(root=Path(d)), {"BTC-USDT-SWAP": 0.01, "DOGE-USDT-SWAP": 1000.0})

    def test_ctmult_other_than_one_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            self.write(d, [{"instId": "BTC-USDT-SWAP", "ctVal": "0.01", "ctMult": "1"},
                           {"instId": "XYZ-USDT-SWAP", "ctVal": "1", "ctMult": "10"}])
            with self.assertRaisesRegex(ValueError, "XYZ-USDT-SWAP"):
                f.okx_ct_vals(root=Path(d))


if __name__ == "__main__":
    unittest.main()
