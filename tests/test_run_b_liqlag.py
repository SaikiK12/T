"""R652 runner: the imported R650 event set, direction on B, delay alignment on the wall clock, taker cost, the
decision and the holdout guard, on synthetic two-venue data only (never the lane's data)."""
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from scripts import run_b_liqflow as lf
from scripts import run_b_liqlag as r

DAY = "2023-03-01"
D0 = lf.day_ms(DAY)
HOUR = 3_600_000
BURST = D0 + 2 * HOUR


def book_from(px, spread=0.02, t0=D0):
    """A lf.Book over 100 ms bars with mid px[i], taker buys at px + spread/2 and sells at px - spread/2."""
    px = np.asarray(px, float)
    n = len(px)
    b = {"t_ms": t0 + np.arange(n, dtype=np.int64) * lf.BAR_MS, "last": px, "low": px - spread / 2,
         "high": px + spread / 2, "buy_qty": np.ones(n), "sell_qty": np.ones(n),
         "buy_notional": px + spread / 2, "sell_notional": px - spread / 2}
    return lf.Book(b)


def path(n, steps):
    """Prices of n bars from D0: 100 until the first step time, then each (time_ms, price) from that time on."""
    t = D0 + np.arange(n, dtype=np.int64) * lf.BAR_MS
    px = np.full(n, 100.0)
    for when, p in steps:
        px[t + lf.BAR_MS > when] = p
    return px


N = int(3 * HOUR / lf.BAR_MS)


class EventSet(unittest.TestCase):
    def test_detector_and_constants_are_r650s(self):
        self.assertIs(r.lf.detect, lf.detect)
        self.assertEqual(r.KS, (0.1, 1.0))
        self.assertEqual(r.lf.MAX_LAG_MS, 60_000)
        self.assertEqual(r.DEV_DAYS, lf.DEV_DAYS)
        self.assertEqual(r.HOLDOUT_DAYS, lf.HOLDOUT_DAYS)
        self.assertEqual(r.PRIMARY, (1.0, 1, 60))
        self.assertEqual(len(list(__import__("itertools").product(r.KS, r.DS, r.HS))), 8)

    def test_fees_are_vip0_taker_on_b(self):
        self.assertEqual(r.TAKER, {"binance-futures": 5.0, "bybit": 5.5, "okex-swap": 5.0})


class Direction(unittest.TestCase):
    def test_forced_sells_on_a_sell_b(self):
        self.assertEqual(r.direction("sell"), -1)
        self.assertEqual(r.direction("buy"), 1)

    def test_follow_gain_when_b_continues_down(self):
        B = book_from(path(N, [(BURST + 5_000, 99.0)]))
        T = BURST + 2_000
        sim = r.simulate_b(B, -1, T, BURST)
        self.assertEqual(sim["status"], "filled")
        g, h0, h1 = sim[60]
        self.assertAlmostEqual(g, -math.log(99.0 / 100.0) * 1e4, places=6)
        self.assertGreater(g, 0)
        self.assertAlmostEqual(h0, 0.5 * 0.02 / 100 * 1e4, places=6)

    def test_buy_side_mirror(self):
        B = book_from(path(N, [(BURST + 5_000, 101.0)]))
        g = r.simulate_b(B, 1, BURST + 2_000, BURST)[60][0]
        self.assertAlmostEqual(g, math.log(101.0) * 1e4 - math.log(100.0) * 1e4, places=6)


class Alignment(unittest.TestCase):
    def test_entry_is_at_received_time_plus_d_not_exchange_time(self):
        # B drops to 99 at BURST + 3 s; A's prints reach the feed at BURST + 2.5 s, so with d = 1 the local order is
        # at BURST + 3.5 s (after the drop) and the exchange-clock diagnostic at BURST + 1 s (before it)
        B = book_from(path(N, [(BURST + 3_000, 99.0), (BURST + 30_000, 98.0)]))
        A = book_from(path(N, []))
        ev = (0, BURST, BURST + 2_500, 2e6, 1e6)
        rows = r.event_rows("dev", DAY, "bybit", "binance-futures", "BTC", "sell", 1.0, ev, A, B)
        self.assertEqual(len(rows), 2 * 2 * 2)        # clock x d x h
        loc = [x for x in rows if x["clock"] == "local" and x["d"] == 1 and x["h"] == 60][0]
        exc = [x for x in rows if x["clock"] == "exch" and x["d"] == 1 and x["h"] == 60][0]
        self.assertEqual(loc["entry_ms"], BURST + 3_500)
        self.assertEqual(exc["entry_ms"], BURST + 1_000)
        self.assertAlmostEqual(loc["gross_bp"], -math.log(98.0 / 99.0) * 1e4, places=6)
        self.assertAlmostEqual(exc["gross_bp"], -math.log(98.0 / 100.0) * 1e4, places=6)
        self.assertAlmostEqual(loc["b_move_to_entry_bp"], -math.log(99.0 / 100.0) * 1e4, places=6)
        self.assertEqual(loc["pair"], "bybit>binance-futures")
        self.assertEqual(loc["fee_bp"], 10.0)

    def test_entry_uses_bars_ending_at_or_before_entry(self):
        # a bar starting at T (ending after T) must not set the entry price
        T = BURST + 2_000
        B = book_from(path(N, [(T + 1, 90.0)]))
        sim = r.simulate_b(B, -1, T, BURST)
        self.assertAlmostEqual(sim["entry_mid"], 100.0)

    def test_late_event_not_traded(self):
        B = book_from(path(N, []))
        ev = (0, BURST, BURST + 60_001, 2e6, 1e6)
        rows = r.event_rows("dev", DAY, "okex-swap", "bybit", "BTC", "buy", 1.0, ev, B, B)
        self.assertTrue(all(x["status"] == "late" for x in rows))
        ev = (0, BURST, BURST + 60_000, 2e6, 1e6)
        rows = r.event_rows("dev", DAY, "okex-swap", "bybit", "BTC", "buy", 1.0, ev, B, B)
        self.assertTrue(all(x["status"] == "filled" for x in rows))

    def test_stale_b_book(self):
        px = path(N, [])
        B = book_from(px[: int(HOUR / lf.BAR_MS)])        # B's last bar ends at 01:00
        self.assertEqual(r.simulate_b(B, -1, D0 + HOUR + 60_001, D0 + HOUR)["status"], "stale")
        self.assertEqual(r.simulate_b(B, -1, D0 + HOUR + 59_000, D0 + HOUR)["status"], "filled")

    def test_exit_past_the_day_is_none(self):
        B = book_from(path(N, []))
        sim = r.simulate_b(B, -1, D0 + N * lf.BAR_MS - 30_000, BURST)
        self.assertIsNotNone(sim[10])
        self.assertIsNone(sim[60])

    def test_not_yet_moved_flag(self):
        A = book_from(path(N, [(BURST - 5_000, 99.0)]))   # A fell 100 bp over [t - 10 s, t]
        B1 = book_from(path(N, [(BURST - 5_000, 99.8)]))  # B fell 20 bp: not yet moved
        B2 = book_from(path(N, [(BURST - 5_000, 99.4)]))  # B fell 60 bp: moved
        ev = (0, BURST, BURST + 500, 2e6, 1e6)
        f1 = r.event_rows("dev", DAY, "bybit", "okex-swap", "BTC", "sell", 1.0, ev, A, B1)[0]["not_moved"]
        f2 = r.event_rows("dev", DAY, "bybit", "okex-swap", "BTC", "sell", 1.0, ev, A, B2)[0]["not_moved"]
        self.assertTrue(f1)
        self.assertFalse(f2)


class Costs(unittest.TestCase):
    def test_cost_is_two_takers_and_two_half_spreads(self):
        df = pd.DataFrame([{"gross_bp": 30.0, "fee_bp": 11.0, "hs_in_bp": 1.0, "hs_out_bp": 2.0}])
        df = r.add_net(df)
        self.assertAlmostEqual(df.cost1x_bp[0], 14.0)
        self.assertAlmostEqual(df.net1x[0], 16.0)
        self.assertAlmostEqual(df.net2x[0], 2.0)
        self.assertAlmostEqual(df.net3x[0], -12.0)

    def test_half_spread_fallback_to_the_hour_before_the_event(self):
        # B trades only one side after the event, so the 300 s window has no two-sided bar
        px = path(N, [])
        n_pre = int(2 * HOUR / lf.BAR_MS)
        b = {"t_ms": D0 + np.arange(N, dtype=np.int64) * lf.BAR_MS, "last": px, "low": px - 0.01,
             "high": px + 0.01, "buy_qty": np.ones(N), "sell_qty": np.r_[np.ones(n_pre), np.zeros(N - n_pre)],
             "buy_notional": px + 0.01, "sell_notional": px - 0.01}
        B = lf.Book(b)
        sim = r.simulate_b(B, -1, BURST + 1_000, BURST)
        self.assertEqual(sim["status"], "filled")
        self.assertAlmostEqual(sim[60][1], 1.0, places=6)


class Guard(unittest.TestCase):
    def test_days(self):
        self.assertEqual(len(r.DEV_DAYS), 54)
        self.assertEqual(len(r.HOLDOUT_DAYS), 18)
        self.assertFalse(set(r.DEV_DAYS) & set(r.HOLDOUT_DAYS))
        self.assertTrue(all(d >= "2021-01-01" for d in r.DEV_DAYS))

    def test_dev_stage_refuses_a_holdout_day_before_opening(self):
        with mock.patch("pandas.read_csv") as rc, mock.patch("pandas.read_parquet") as rp:
            with self.assertRaises(r.SealedError):
                r.process_day(("dev", "2025-07-01", False))
            with self.assertRaises(r.SealedError):
                r.process_day(("holdout", "2025-06-01", False))
            rc.assert_not_called()
            rp.assert_not_called()

    def _main(self, tmp, argv, verdict=None):
        res = Path(tmp) / "results"
        res.mkdir()
        if verdict is not None:
            (res / "dev_verdict.json").write_text(json.dumps(verdict))
        with mock.patch("lab.prereg.verify"), mock.patch.object(r, "check_hashes"), \
                mock.patch.object(r, "RES", res), mock.patch.object(r, "ROOT", Path(tmp)), \
                mock.patch.object(r, "run_stage") as run, mock.patch("lab.registry.program_trials", return_value=0):
            run.side_effect = RuntimeError("would read data")
            with self.assertRaises((SystemExit, RuntimeError)) as cm:
                r.main(argv)
            return cm.exception, run, res

    def test_holdout_needs_the_dev_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            e, run, _ = self._main(tmp, ["holdout"])
            self.assertIsInstance(e, SystemExit)
            run.assert_not_called()

    def test_holdout_needs_gate0_passed(self):
        with tempfile.TemporaryDirectory() as tmp:
            e, run, _ = self._main(tmp, ["holdout"], {"gate0_pass": False})
            self.assertIsInstance(e, SystemExit)
            run.assert_not_called()

    def test_holdout_runs_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            e, run, res = self._main(tmp, ["holdout"], {"gate0_pass": True, "gate0_checks": {"n_ge_200": True}})
            self.assertIsInstance(e, RuntimeError)        # reached run_stage once
            self.assertTrue((res / ".holdout_read_started").exists())
            with mock.patch("lab.prereg.verify"), mock.patch.object(r, "check_hashes"), \
                    mock.patch.object(r, "RES", res), mock.patch.object(r, "run_stage") as run2, \
                    mock.patch("lab.registry.program_trials", return_value=0):
                with self.assertRaises(SystemExit):
                    r.main(["holdout"])
                run2.assert_not_called()

    def test_dev_refuses_after_its_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            e, run, _ = self._main(tmp, ["dev"], {"gate0_pass": False})
            self.assertIsInstance(e, SystemExit)
            run.assert_not_called()

    def test_main_verifies_the_prereg_first(self):
        with mock.patch("lab.prereg.verify", side_effect=RuntimeError("unfrozen")), \
                mock.patch.object(r, "run_stage") as run:
            with self.assertRaises(RuntimeError):
                r.main(["dev"])
            run.assert_not_called()


class EndToEnd(unittest.TestCase):
    def test_process_day_on_synthetic_two_venue_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            (data / "okx_instruments.json").write_text(json.dumps(
                {"instruments": [{"instId": f"{c}-USDT-SWAP", "ctVal": "1"} for c in lf.COINS]}))
            n = int(24 * HOUR / lf.BAR_MS)
            t = D0 + np.arange(n, dtype=np.int64) * lf.BAR_MS
            for ex, sym, drop in (("bybit", "BTCUSDT", 99.0), ("binance-futures", "BTCUSDT", 99.5)):
                px = np.full(n, 100.0)
                px[t >= BURST + 30_000] = drop
                b = pd.DataFrame({"t_ms": t, "first": px, "last": px, "low": px - 0.01, "high": px + 0.01,
                                  "buy_qty": 1.0, "sell_qty": 1.0, "buy_notional": px + 0.01,
                                  "sell_notional": px - 0.01, "n": 2})
                (data / "bars100ms" / ex / sym).mkdir(parents=True)
                b.to_parquet(data / "bars100ms" / ex / sym / f"{DAY}.parquet")
            for ex in lf.EXCHANGES:
                (data / "liquidations" / ex).mkdir(parents=True)
                rows = [] if ex != "bybit" else [
                    {"exchange": "bybit", "symbol": "BTCUSDT", "timestamp": BURST * 1000,
                     "local_timestamp": (BURST + 2_000) * 1000, "id": "", "side": "sell", "price": 100.0,
                     "amount": 20_000.0}]
                pd.DataFrame(rows, columns=["exchange", "symbol", "timestamp", "local_timestamp", "id", "side",
                                            "price", "amount"]).to_csv(
                    data / "liquidations" / ex / f"{DAY}.csv.gz", index=False)
            with mock.patch.object(lf, "DATA", data):
                rows, audit = r.process_day(("dev", DAY, False))
            df = r.add_net(pd.DataFrame(rows))
            self.assertEqual(audit["events"], {"bybit|BTCUSDT|sell|0.1": 1, "bybit|BTCUSDT|sell|1.0": 1})
            # B = Binance only (OKX has no bars): 2 K x 2 clock x 2 d x 2 h
            self.assertEqual(len(df), 16)
            self.assertEqual(set(df.B), {"binance-futures"})
            p = df[(df.K == 1.0) & (df.clock == "local") & (df.d == 1) & (df.h == 60)].iloc[0]
            self.assertEqual(p.entry_ms, BURST + 3_000)
            self.assertAlmostEqual(p.gross_bp, -math.log(99.5 / 100.0) * 1e4, places=4)
            self.assertAlmostEqual(p.cost1x_bp, 10.0 + 2 * 0.5 * 0.02 / 100 * 1e4, places=4)


class Score(unittest.TestCase):
    def test_score_and_gate_on_synthetic_rows(self):
        rng = np.random.default_rng(0)
        pairs = [("bybit", "okex-swap"), ("okex-swap", "bybit"), ("bybit", "binance-futures"),
                 ("okex-swap", "binance-futures")]
        rows = []
        for i in range(400):
            A, B = pairs[i % 4]
            for K in r.KS:
                for d in r.DS:
                    for h in r.HS:
                        for clock in ("local", "exch"):
                            rows.append({"A": A, "B": B, "pair": f"{A}>{B}", "coin": "BTC",
                                         "day": r.DEV_DAYS[i % 54], "side": "sell" if i % 2 else "buy", "K": K,
                                         "d": d, "h": h, "clock": clock, "status": "filled",
                                         "gross_bp": rng.normal(40, 5), "hs_in_bp": 0.5, "hs_out_bp": 0.5,
                                         "fee_bp": 10.0, "not_moved": bool(i % 3), "b_move_to_entry_bp": 1.0})
        sc = r.score(r.add_net(pd.DataFrame(rows)), "dev")
        self.assertEqual(len(sc["cells"]), 8)
        self.assertEqual(sc["primary"]["2x"]["n"], 400)
        self.assertEqual(sc["primary"]["pairs_positive_2x"], 4)
        checks, ok = r.gate0(sc["primary"])
        self.assertTrue(ok, checks)
        self.assertEqual(r.verdict(checks, ok), "DEV_PASS_HOLDOUT_PENDING")
        self.assertTrue(all(0 <= c["rw_p2x"] <= 1 and 0 <= c["maxt_p2x"] <= 1 for c in sc["cells"]))

    def test_small_pair_does_not_count(self):
        prim = {"2x": {"n": 500, "mean": 1, "t_day": 3, "trimmed5": 1, "l2o_min": 1}, "pairs_positive_2x": 3}
        self.assertFalse(r.gate0(prim)[1])
        prim["2x"]["n"] = 100
        prim["pairs_positive_2x"] = 4
        checks, ok = r.gate0(prim)
        self.assertEqual(r.verdict(checks, ok), "INSUFFICIENT")


if __name__ == "__main__":
    unittest.main()
