"""lab/allvenue.py identity and fee table; scripts/fetch_allvenue_funding.py normalisation and panel helpers;
scripts/fetch_dated_futures.py and scripts/snapshot_allvenue_books.py pure parts. Synthetic frames, no network."""
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from lab import allvenue as av
from scripts import fetch_allvenue_funding as fa
from scripts import fetch_dated_futures as fd
from scripts import snapshot_allvenue_books as sb

PERPS = {"BTCUSDT", "ETHUSDT", "1000PEPEUSDT", "1000000MOGUSDT", "DOGEUSDT", "TSLAUSDT", "SATSUSDT"}
H, D = fa.HOUR, fa.DAY
T0 = fa.START_MS + 10 * D


class Identity(unittest.TestCase):
    def test_split_per_venue(self):
        cases = {("hyperliquid", "kPEPE"): ("1000PEPE", "USDC"), ("hyperliquid", "xyz:TSLA"): ("TSLA", "USDC"),
                 ("okx", "BTC-USDT-SWAP"): ("BTC", "USDT"), ("okx_spot", "ETH-USDT"): ("ETH", "USDT"),
                 ("okx_xperp", "BTC-USD_UM_XPERP-310404"): ("BTC", "USD"), ("gate", "BTC_USDT"): ("BTC", "USDT"),
                 ("mexc", "PEPE_USDT"): ("PEPE", "USDT"), ("kraken", "PF_XBTUSD"): ("XBT", "USD"),
                 ("deribit", "BTC_USDC-PERPETUAL"): ("BTC", "USDC"), ("dydx", "BTC-USD"): ("BTC", "USD"),
                 ("kucoin", "XBTUSDTM"): ("XBT", "USDT"), ("lighter", "BTC"): ("BTC", "USDC"),
                 ("bitfinex", "BTC"): ("BTC", "USD"), ("binance", "1000PEPEUSDT"): ("1000PEPE", "USDT"),
                 ("bitget", "ETHUSDC"): ("ETH", "USDC")}
        for (venue, sym), want in cases.items():
            self.assertEqual(av.split(venue, sym), want, (venue, sym))

    def test_multiplier_contracts(self):
        self.assertEqual(av.identity("okx", "PEPE-USDT-SWAP", PERPS)["asset"], "1000PEPEUSDT")
        self.assertEqual(av.identity("okx", "PEPE-USDT-SWAP", PERPS)["multiplier"], 1000.0)
        hl = av.identity("hyperliquid", "kPEPE", PERPS)               # kPEPE is 1000 PEPE: same unit as Binance
        self.assertEqual((hl["asset"], hl["multiplier"]), ("1000PEPEUSDT", 1.0))
        b = av.identity("binance", "1000PEPEUSDT", PERPS)
        self.assertEqual((b["asset"], b["multiplier"]), ("1000PEPEUSDT", 1.0))
        s = av.identity("gate", "1000SATS_USDT", PERPS)               # venue prefixed, Binance unprefixed
        self.assertEqual((s["asset"], s["multiplier"]), ("SATSUSDT", 1 / 1000))

    def test_extended_rule_only_off_the_reserved_venues(self):
        d = av.identity("deribit", "1000MOG_USDC-PERPETUAL", PERPS, base="1000MOG")
        self.assertEqual((d["asset"], d["multiplier"]), ("1000000MOGUSDT", 1000.0))
        g = av.identity("gate", "1000MOG_USDT", PERPS)                # R274's rule fixes the reserved scope
        self.assertIsNone(g["asset"])

    def test_renamed_ticker_alias_and_reserved_tail(self):
        k = av.identity("kraken", "PF_XBTUSD", PERPS)
        self.assertEqual((k["base"], k["asset"]), ("BTC", "BTCUSDT"))
        self.assertEqual(av.identity("kraken_spot", "XDGUSD", PERPS, base="XDG")["asset"], "DOGEUSDT")
        for venue in av.RESERVED_TAIL:
            r = av.identity(venue, "NEWCOIN_USDT", PERPS, base="NEWCOIN")
            self.assertIsNone(r["asset"])
            self.assertTrue(math.isnan(r["multiplier"]))
        self.assertEqual(av.identity("hyperliquid", "NEWCOIN", PERPS)["asset"], "X:NEWCOIN")

    def test_base_of_and_safe(self):
        self.assertEqual(av.base_of("1000PEPEUSDT"), "PEPE")
        self.assertEqual(av.base_of("1000000MOGUSDT"), "MOG")
        self.assertEqual(av.base_of("BTCUSDT"), "BTC")
        self.assertEqual(av.safe("xyz:TSLA"), "xyz_TSLA")

    def test_price_guard(self):
        ref = np.linspace(100, 120, 30)
        self.assertTrue(av.price_guard(ref * 1.01, ref))
        self.assertFalse(av.price_guard(ref / 7, ref))                 # same ticker, another token
        self.assertFalse(av.price_guard(ref[:5], ref[:5]))             # too short an overlap
        gaps = ref.copy()
        gaps[::2] = np.nan
        self.assertTrue(av.price_guard(gaps, ref))

    def test_fee_table(self):
        f = av.fees()
        self.assertEqual(list(f.columns[:len(av.FEE_COLS)]), list(av.FEE_COLS))
        self.assertFalse(f.duplicated(["venue", "product"]).any())
        self.assertTrue(set(f.eea_access) <= {"yes", "no", "unverified"})
        self.assertTrue(set(f.source_kind) <= {"api", "page", "published"})
        self.assertTrue(f.source.str.startswith("https://").all())
        eea = set(f.venue[f.eea_access == "yes"])
        self.assertTrue({"kraken", "okx_xperp", "hyperliquid", "lighter", "dydx", "deribit"} <= eea)
        self.assertFalse(eea & {"binance", "bybit", "mexc", "gate", "kucoin", "bitget"})


class Normalise(unittest.TestCase):
    def test_funding_frame_window_dedup_and_rate_per_hour(self):
        t = [fa.START_MS - 8 * H, T0, T0, T0 + 8 * H, fa.END_MS + 8 * H]
        f = fa.funding_frame(t, [0.1, 0.001, 0.002, 0.004, 0.5], [8, 8, 8, 8, 8])
        self.assertEqual(f.t.tolist(), [T0, T0 + 8 * H])               # window and duplicate (last kept)
        self.assertEqual(f.rate.tolist(), [0.002, 0.004])
        self.assertEqual(f.rate_per_hour.tolist(), [0.002 / 8, 0.004 / 8])
        self.assertEqual(list(f.columns), fa.FUND_COLS)

    def test_interval_inference_survives_a_missing_settlement_and_a_schedule_change(self):
        t = [T0, T0 + 8 * H, T0 + 24 * H, T0 + 32 * H, T0 + 36 * H, T0 + 40 * H]   # one 8 h missing, then 4 h
        f = fa.funding_frame(t, np.full(len(t), 0.001))
        self.assertEqual(f.interval_h.tolist(), [8, 8, 8, 4, 4, 4])
        isolated = fa.funding_frame([T0, T0 + 300 * H], [0.001, 0.001])   # a suspended contract
        self.assertEqual(isolated.interval_h.tolist(), [8.0, 8.0])
        one = fa.funding_frame([T0], [0.001])
        self.assertEqual(one.interval_h.tolist(), [8.0])
        self.assertTrue(fa.funding_frame([], []).empty)

    def test_bar_frame_filters_unaligned_early_and_unfinished_bars(self):
        rows = [{"t": t, "open": 1, "high": 2, "low": 0.5, "close": 1.5, "volume": 10}
                for t in (fa.START_MS - D, T0, T0 + H, T0 + D, fa.END_MS - D, fa.END_MS)]
        b = fa.bar_frame(rows)
        self.assertEqual(b.t.tolist(), [T0, T0 + D, fa.END_MS - D])
        self.assertTrue(fa.bar_frame([]).empty)

    def test_daily_from_hourly(self):
        h = pd.DataFrame({"t": [T0 + k * H for k in range(48)], "open": np.arange(48.0) + 1,
                          "high": np.arange(48.0) + 2, "low": np.arange(48.0), "close": np.arange(48.0) + 1.5,
                          "volume": np.ones(48)})
        d = fa.daily_from_hourly(h)
        self.assertEqual(d.t.tolist(), [T0, T0 + D])
        self.assertEqual(d.open.tolist(), [1.0, 25.0])
        self.assertEqual(d.close.tolist(), [24.5, 48.5])
        self.assertEqual(d.volume.tolist(), [24.0, 24.0])

    def test_hourly_expands_each_settlement_over_its_interval(self):
        f = fa.funding_frame([T0 + 8 * H + 3, T0 + 9 * H], [0.008, 0.001], [8, 1])
        h = fa.hourly(f)
        self.assertEqual(len(h), 9)
        self.assertEqual(h.hour.tolist(), [T0 + k * H for k in range(9)])   # ms jitter rounds to the hour
        self.assertEqual(h.settled.tolist(), [False] * 7 + [True, True])
        self.assertAlmostEqual(h.rate_per_hour.iloc[0], 0.001)
        self.assertEqual(h.settle_ms.iloc[0], T0 + 8 * H)
        self.assertTrue(fa.hourly(fa.funding_frame([], [])).empty)

    def test_renormalise_fixed_and_stated_intervals(self):
        f = fa.funding_frame([T0, T0 + 2 * H], [0.001, 0.001])          # inferred 2 h
        self.assertEqual(fa.renormalise("hyperliquid", f).interval_h.tolist(), [1.0, 1.0])
        self.assertEqual(fa.renormalise("binance", f.assign(interval_h=4.0)).interval_h.tolist(), [4.0, 4.0])
        self.assertEqual(fa.renormalise("okx", f).interval_h.tolist(), [2.0, 2.0])

    def test_guard_rows_verdicts(self):
        days = [T0 + k * D for k in range(20)]
        ref = {"BTCUSDT": pd.DataFrame({"t": days, "close": np.linspace(100, 110, 20)})}
        same = pd.DataFrame({"t": days, "close": np.linspace(100, 110, 20) * 1.001})
        noisy = pd.DataFrame({"t": days, "close": np.linspace(100, 110, 20) * 1.1})
        other = pd.DataFrame({"t": days, "close": np.linspace(1, 2, 20)})
        short = same.iloc[:5]
        items = [(("okx", "A", "BTCUSDT", 1.0), same), (("dydx", "B", "BTCUSDT", 1.0), noisy),
                 (("gate", "C", "BTCUSDT", 1.0), other), (("kucoin", "D", "BTCUSDT", 1.0), short),
                 (("binance", "BTCUSDT", "BTCUSDT", 1.0), ref["BTCUSDT"]),
                 (("lighter", "E", "X:E", 1.0), same), (("okx", "F", "BTCUSDT", 1000.0), same.assign(close=same.close / 1000))]
        g = fa.guard_rows(items, ref)
        self.assertEqual(g.verdict.tolist(), ["pass", "noisy", "fail", "unchecked", "ref", "x", "pass"])


class Panel(unittest.TestCase):
    def test_panel_drops_guard_failures_and_writes_both_files(self):
        days = [T0 + k * D for k in range(15)]
        px = np.linspace(100, 110, 15)
        with tempfile.TemporaryDirectory() as tmp, patch.object(fa, "OUT", Path(tmp)), \
                patch.object(fa, "PERP_VENUES", ("binance", "okx")), patch.object(fa, "SPOT", ("okx_spot",)), \
                patch.object(fa, "PANEL_FUNDING", Path(tmp) / "pf.parquet"), \
                patch.object(fa, "PANEL_BARS", Path(tmp) / "pb.parquet"), \
                patch.object(fa, "GUARD", Path(tmp) / "g.csv"), \
                patch.object(fa, "binance_perps", lambda: {"BTCUSDT", "ETHUSDT"}):
            def put(venue, rows, bars, funding=None):
                fa.save_contracts(venue, rows)
                for sym, b in bars.items():
                    fa.write(venue, "bars", sym, fa.bar_frame(pd.DataFrame(
                        {"t": days, "open": b, "high": b, "low": b, "close": b, "volume": 1.0})))
                for sym, f in (funding or {}).items():
                    fa.write(venue, "funding", sym, f)
            fund = fa.funding_frame([T0 + 8 * H, T0 + 16 * H], [0.001, 0.002], [8, 8])
            put("binance", [{"symbol": "BTCUSDT", "base": "BTC"}, {"symbol": "ETHUSDT", "base": "ETH"}],
                {"BTCUSDT": px, "ETHUSDT": px * 10}, {"BTCUSDT": fund, "ETHUSDT": fund})
            put("okx", [{"symbol": "BTC-USDT-SWAP", "base": "BTC"}, {"symbol": "ETH-USDT-SWAP", "base": "ETH"}],
                {"BTC-USDT-SWAP": px, "ETH-USDT-SWAP": px}, {"BTC-USDT-SWAP": fund, "ETH-USDT-SWAP": fund})
            put("okx_spot", [{"symbol": "BTC-USDT", "base": "BTC"}], {"BTC-USDT": px})
            fa.panel()
            g = pd.read_csv(Path(tmp) / "g.csv")
            self.assertEqual(dict(zip(g.symbol, g.verdict)), {"BTCUSDT": "ref", "ETHUSDT": "ref",
                                                              "BTC-USDT-SWAP": "pass", "ETH-USDT-SWAP": "fail",
                                                              "BTC-USDT": "pass"})
            pf = pd.read_parquet(Path(tmp) / "pf.parquet")
            self.assertNotIn("ETH-USDT-SWAP", set(pf.symbol))
            self.assertEqual(len(pf), 3 * 16)
            self.assertEqual(pf.settled.sum(), 3 * 2)
            pb = pd.read_parquet(Path(tmp) / "pb.parquet")
            self.assertEqual(set(pb.symbol), {"BTCUSDT", "ETHUSDT", "BTC-USDT-SWAP", "BTC-USDT"})
            self.assertEqual(set(pb.kind), {"perp", "spot"})
            self.assertTrue((pb.close_adj == pb.close * pb.multiplier).all())


class Dated(unittest.TestCase):
    def test_names_and_expiry(self):
        self.assertEqual(fd.name_expiry("250328"), 1_743_148_800_000)     # 2025-03-28 08:00 UTC
        fr = fd.fridays("2025-03-01", "2025-03-31")
        self.assertEqual([d.day for d in fr], [7, 14, 21, 28])
        self.assertEqual(fd.deribit_name("BTC", fr[-1]), "BTC-28MAR25")
        self.assertEqual(fd.deribit_name("ETH", fd.fridays("2025-01-01", "2025-01-03")[0]), "ETH-3JAN25")

    def test_binance_names_keep_dated_contracts_from_2021(self):
        listing = (["BTCUSDT_201225/", "BTCUSDT_210326/", "BTCUSDT/", "ETHUSD_PERP/", "ETHUSD_250328/"], )
        with patch.object(fd.data, "_list", lambda prefix: ([], [prefix + p for p in listing[0]])):
            self.assertEqual(fd.binance_names("cm"), ["BTCUSDT_210326", "ETHUSD_250328"])


class Books(unittest.TestCase):
    def test_row_walks_and_sorts_the_book(self):
        bids = [(99.0, 100.0), (100.0, 5.0)]                            # unsorted on purpose
        asks = [(101.0, 5.0), (102.0, 10_000.0)]
        r = sb.row(1, "okx", "perp", "X", "XUSDT", "X", bids, asks, "123")
        self.assertEqual((r["bid"], r["ask"], r["mid"]), (100.0, 101.0, 100.5))
        self.assertAlmostEqual(r["half_spread_bp"], 0.5 / 100.5 * 1e4)
        qty = 505 / 101 + 495 / 102
        self.assertAlmostEqual(r["buy_1k_bp"], (1_000 / qty / 100.5 - 1) * 1e4)
        self.assertTrue(np.isnan(r["sell_250k_bp"]))                     # 10,400 USD of bids shown
        self.assertEqual(r["vol24_usd"], 123.0)
        self.assertEqual(set(r), set(sb.COLS))

    def test_row_rejects_empty_or_crossed(self):
        self.assertIsNone(sb.row(1, "v", "perp", "X", "A", "X", [], [(1.0, 1.0)], 0))
        self.assertIsNone(sb.row(1, "v", "perp", "X", "A", "X", [(2.0, 1.0)], [(1.0, 1.0)], 0))

    def test_venue_rows_reads_only_panel_contracts(self):
        books = {"IN": ([(99.0, 10.0)], [(101.0, 10.0)])}
        venue = ("perp", lambda scope, get: [(s, {"vol": 1.0}) for s in ("IN", "OUT") if s in scope],
                 lambda s, e, get: books[s])
        with patch.dict(sb.VENUES, {"fake": venue}), patch.dict(sb.PACE, {"fake": 0.0}), \
                patch.object(sb, "panel_contracts", lambda v: {"IN": {"asset": "INUSDT", "base": "IN"}}):
            rows, failed, info = sb.venue_rows("fake", 1)
        self.assertEqual([r["symbol"] for r in rows], ["IN"])
        self.assertEqual((failed, info["listed"], info["rows"]), ([], 1, 1))


if __name__ == "__main__":
    unittest.main()
