"""R650 runner: burst detection, OKX contracts, passive fills, exits, costs, the decision and the holdout guard, on
synthetic data only (never the lane's data)."""
import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from scripts import run_b_liqflow as r

DAY = "2023-03-01"
D0 = r.day_ms(DAY)
HOUR = 3_600_000


def bars(rows, t0):
    """rows: (last, low, high, buy_qty, sell_qty, buy_px, sell_px) per 100 ms from t0."""
    a = np.array(rows, dtype=float)
    n = len(a)
    return {"t_ms": t0 + np.arange(n, dtype=np.int64) * r.BAR_MS, "last": a[:, 0], "low": a[:, 1], "high": a[:, 2],
            "buy_qty": a[:, 3], "sell_qty": a[:, 4], "buy_notional": a[:, 3] * a[:, 5],
            "sell_notional": a[:, 4] * a[:, 6]}


def flat(n, px=100.0, spread=0.02, t0=D0):
    """n bars trading both sides around px: buys at px + spread/2, sells at px - spread/2."""
    return bars([(px, px - spread / 2, px + spread / 2, 1, 1, px + spread / 2, px - spread / 2)] * n, t0)


class Detection(unittest.TestCase):
    def setUp(self):
        self.med = np.full(1440, np.nan)
        self.med[60:] = 1000.0

    def test_threshold_window_and_merge(self):
        t = D0 + 2 * HOUR
        ts = np.array([t, t + 5_000, t + 60_000, t + 125_000, t + 125_000 + 20_000], dtype=np.int64)
        usd = np.array([400.0, 700.0, 1500.0, 1200.0, 1100.0])
        local = ts + 50
        ev = r.detect(ts, local, usd, self.med, 1.0, D0)
        # the 10 s window first reaches 1000 at the second print; the third is within 120 s of it (merged); the
        # fourth is exactly 120 s later (a new event); the fifth is merged into the fourth
        self.assertEqual([e[1] for e in ev], [t + 5_000, t + 125_000])
        self.assertEqual(ev[0][2], t + 5_050)            # actionable at the window's latest local time
        self.assertAlmostEqual(ev[0][3], 1100.0)
        self.assertAlmostEqual(ev[0][4], 1000.0)

    def test_window_is_trailing_10_s(self):
        t = D0 + 2 * HOUR
        ts = np.array([t, t + 10_000], dtype=np.int64)    # the first print leaves the window (t-10 s, t]
        ev = r.detect(ts, ts, np.array([600.0, 600.0]), self.med, 1.0, D0)
        self.assertEqual(ev, [])

    def test_first_hour_has_no_threshold(self):
        ts = np.array([D0 + 30 * 60_000], dtype=np.int64)
        self.assertEqual(r.detect(ts, ts, np.array([1e9]), self.med, 0.1, D0), [])

    def test_actionable_time_is_latest_local_of_the_window(self):
        t = D0 + 2 * HOUR
        ts = np.array([t, t + 1_000], dtype=np.int64)
        local = np.array([t + 9_000, t + 1_100], dtype=np.int64)   # out of order on arrival
        ev = r.detect(ts, local, np.array([600.0, 600.0]), self.med, 1.0, D0)
        self.assertEqual(ev[0][2], t + 9_000)

    def test_median_uses_the_60_previous_minutes_only(self):
        n = 1440 * 600
        t = D0 + np.arange(n, dtype=np.int64) * 100
        minute = np.arange(n) // 600
        notional = np.where(minute < 61, 1.0, 1000.0)
        b = {"t_ms": t, "buy_notional": notional, "sell_notional": np.zeros(n)}
        med = r.median_minute_notional(b, D0)
        self.assertTrue(np.isnan(med[59]))
        self.assertEqual(med[60], 600.0)                 # minutes 0..59, 600 bars of 1.0 each
        self.assertEqual(med[61], 600.0)                 # minute 60 is still 600 x 1.0
        self.assertEqual(med[121], 600_000.0)            # minutes 61..120 at 1000 x 600


class Contracts(unittest.TestCase):
    def test_okx_amount_is_contracts_times_ctval(self):
        df = pd.DataFrame({"symbol": ["BTC-USDT-SWAP", "BTC-USDT-SWAP", "ETH-USDT-SWAP", "BTC-USDT"],
                           "timestamp": [2_000_000, 1_000_000, 1_000_000, 1_000_000],
                           "local_timestamp": [2_500_000, 1_500_000, 1_500_000, 1_500_000],
                           "side": ["sell", "sell", "buy", "sell"], "price": [20000.0, 20000.0, 1500.0, 1.0],
                           "amount": [3, 5, 7, 9]})
        out = r.liqs_from_frame(df, "okex-swap", {"BTC-USDT-SWAP": 0.01, "ETH-USDT-SWAP": 0.1})
        ts, local, usd = out[("BTC-USDT-SWAP", "sell")]
        self.assertEqual(ts.tolist(), [1000, 2000])      # microseconds to ms, sorted
        self.assertEqual(local.tolist(), [1500, 2500])
        self.assertEqual(usd.tolist(), [5 * 0.01 * 20000.0, 3 * 0.01 * 20000.0])
        self.assertAlmostEqual(out[("ETH-USDT-SWAP", "buy")][2][0], 7 * 0.1 * 1500.0)
        self.assertNotIn(("BTC-USDT", "sell"), out)

    def test_linear_amount_is_coins(self):
        df = pd.DataFrame({"symbol": ["BTCUSDT", "BTCUSD"], "timestamp": [1000, 1000], "local_timestamp": [1000, 1000],
                           "side": ["buy", "buy"], "price": [100.0, 100.0], "amount": [2.0, 50.0]})
        out = r.liqs_from_frame(df, "bybit", {})
        self.assertEqual(list(out), [("BTCUSDT", "buy")])  # inverse BTCUSD is not in the universe
        self.assertEqual(out[("BTCUSDT", "buy")][2].tolist(), [200.0])

    def test_okx_bar_prices_divide_by_ctval(self):
        b = bars([(20000.0, 20000.0, 20000.0, 2, 3, 20000.0 * 0.01, 19999.0 * 0.01)], D0)
        book = r.Book(b, ctv=0.01)
        self.assertAlmostEqual(book.bv[0], 20000.0)
        self.assertAlmostEqual(book.sv[0], 19999.0)


class Fills(unittest.TestCase):
    def book(self, after):
        """10 minutes of flat two-sided trading at 100, then `after` rows from T0."""
        pre = flat(6000)
        t0 = int(pre["t_ms"][-1]) + r.BAR_MS
        post = bars(after, t0)
        b = {k: np.concatenate([pre[k], post[k]]) for k in pre}
        return r.Book(b), t0

    def test_buy_limit_is_min_of_last_and_taker_sell_price(self):
        book, t0 = self.book([(99.0, 98.0, 99.0, 0, 1, 0, 99.0)] * 3000)
        sim = r.simulate(book, "sell", t0)
        self.assertAlmostEqual(sim["limit"], 99.99)      # last trade 100, last taker sell 99.99

    def test_touch_is_not_a_fill(self):
        book, t0 = self.book([(99.99, 99.99, 100.01, 1, 1, 100.01, 99.99)] * 3000)
        self.assertEqual(r.simulate(book, "sell", t0)["status"], "unfilled")

    def test_strict_trade_through_fills_at_the_limit(self):
        rows = [(99.99, 99.99, 100.01, 1, 1, 100.01, 99.99)] * 10 + [(99.98, 99.98, 99.99, 0, 1, 0, 99.98)] + \
               [(101.0, 100.99, 101.01, 1, 1, 101.01, 100.99)] * 4000
        book, t0 = self.book(rows)
        sim = r.simulate(book, "sell", t0, hs=(30,))
        self.assertEqual(sim["status"], "filled")
        self.assertAlmostEqual(sim["limit"], 99.99)
        self.assertEqual(sim["fill_ms"], t0 + 11 * r.BAR_MS)   # end of the bar that traded through
        gross, hsp = sim[30]
        self.assertAlmostEqual(gross, math.log(101.0 / 99.99) * 1e4, places=6)
        # the 300 s before the exit hold about 2,700 bars at 100 (2 bp wide) and 310 at 101 (1.98 bp): median 2 bp
        self.assertAlmostEqual(hsp, 0.5 * 0.02 / 100.0 * 1e4, places=6)

    def test_no_fill_after_30_s(self):
        rows = [(99.99, 99.99, 100.01, 1, 1, 100.01, 99.99)] * 300 + [(99.0, 98.0, 99.0, 0, 1, 0, 98.5)] * 100
        book, t0 = self.book(rows)
        self.assertEqual(r.simulate(book, "sell", t0)["status"], "unfilled")

    def test_bar_before_the_order_does_not_fill(self):
        pre = flat(6000)
        b = {k: v.copy() for k, v in pre.items()}
        b["low"][-1] = 50.0                              # a deep print in the bar that ends at T0
        book = r.Book(b)
        T0 = int(b["t_ms"][-1]) + r.BAR_MS
        self.assertEqual(r.simulate(book, "sell", T0)["status"], "unfilled")

    def test_sell_side_mirror(self):
        rows = [(100.02, 100.01, 100.03, 1, 0, 100.03, 0)] + [(99.0, 98.99, 99.01, 1, 1, 99.01, 98.99)] * 4000
        book, t0 = self.book(rows)
        sim = r.simulate(book, "buy", t0, hs=(30,))
        self.assertEqual(sim["status"], "filled")
        self.assertAlmostEqual(sim["limit"], 100.01)     # max(last 100, last taker buy 100.01)
        self.assertAlmostEqual(sim[30][0], -math.log(99.0 / 100.01) * 1e4, places=6)

    def test_exit_past_the_day_is_none(self):
        rows = [(99.0, 98.0, 99.0, 1, 1, 99.0, 98.0)] * 50
        book, t0 = self.book(rows)
        sim = r.simulate(book, "sell", t0, hs=(300,))
        self.assertEqual(sim["status"], "filled")
        self.assertIsNone(sim[300])

    def test_stale_book(self):
        pre = flat(10)
        book = r.Book(pre)
        self.assertEqual(r.simulate(book, "sell", int(pre["t_ms"][-1]) + 120_000)["status"], "stale")


class Costs(unittest.TestCase):
    def test_net_at_1x_2x_3x(self):
        df = pd.DataFrame({"gross_bp": [20.0, np.nan], "hs_bp": [1.5, np.nan], "fee_bp": [7.0, 7.0]})
        out = r.add_net(df)
        self.assertEqual(out.cost1x_bp[0], 8.5)
        self.assertEqual((out.net1x[0], out.net2x[0], out.net3x[0]), (11.5, 3.0, -5.5))
        self.assertTrue(np.isnan(out.net2x[1]))          # unfilled: no trade, no cost

    def test_fees_are_vip0(self):
        self.assertEqual(r.FEES["bybit"], (2.0, 5.5))
        self.assertEqual(r.FEES["binance-futures"], (2.0, 5.0))
        self.assertEqual(r.FEES["okex-swap"], (2.0, 5.0))


class Stats(unittest.TestCase):
    def test_cluster_t(self):
        x = np.array([1.0, 3.0, 2.0, 4.0])
        g = np.array(["a", "a", "b", "b"])
        m = x.mean()
        u = np.array([1 + 3 - 2 * m, 2 + 4 - 2 * m])
        v = 2 / 1 * (u ** 2).sum() / 16
        self.assertAlmostEqual(r.cluster_t(x, g), m / math.sqrt(v))

    def test_leave_two_out(self):
        x = np.array([10.0, -1.0, -1.0, 5.0])
        g = np.array(["a", "b", "c", "d"])
        self.assertAlmostEqual(r.leave_two_out_min(x, g), -1.0)   # drop a and d

    def test_gate_and_verdict(self):
        good = {"n": 250, "mean": 1.0, "t_day": 2.1, "trimmed5": 0.5, "l2o_min": 0.1}
        c, ok = r.gate0(good, 2)
        self.assertTrue(ok)
        self.assertEqual(r.verdict(c, ok), "DEV_PASS_HOLDOUT_PENDING")
        self.assertEqual(r.verdict(c, ok, {"mean_gt_0": True, "t_ge_1_65": True}), "PASS")
        self.assertEqual(r.verdict(c, ok, {"mean_gt_0": True, "t_ge_1_65": False}), "DEV_ONLY")
        c, ok = r.gate0(dict(good, t_day=1.9), 3)
        self.assertEqual(r.verdict(c, ok), "NULL")
        c, ok = r.gate0(dict(good, n=199), 3)
        self.assertEqual(r.verdict(c, ok), "INSUFFICIENT")
        c, ok = r.gate0(good, 1)
        self.assertFalse(ok)


class Guard(unittest.TestCase):
    def test_days(self):
        self.assertEqual(len(r.DEV_DAYS), 54)
        self.assertEqual(len(r.HOLDOUT_DAYS), 18)
        self.assertEqual((r.DEV_DAYS[-1], r.HOLDOUT_DAYS[0], r.HOLDOUT_DAYS[-1]), ("2025-06-01", "2025-07-01",
                                                                                   "2026-12-01"))
        self.assertFalse(any(d.startswith("2020") for d in r.DEV_DAYS + r.HOLDOUT_DAYS))

    def test_dev_loader_refuses_a_holdout_day_before_opening(self):
        with mock.patch("pandas.read_csv") as rc, mock.patch("pandas.read_parquet") as rp:
            with self.assertRaises(r.SealedError):
                r.load_liqs("dev", "bybit", "2025-07-01")
            with self.assertRaises(r.SealedError):
                r.load_bars("dev", "bybit", "BTCUSDT", "2026-12-01")
            with self.assertRaises(r.SealedError):
                r.load_liqs("holdout", "bybit", "2021-01-01")
            rc.assert_not_called()
            rp.assert_not_called()

    def test_holdout_stage_needs_the_dev_verdict_with_gate0(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = Path(tmp) / "results"
            with mock.patch("lab.prereg.verify"), mock.patch.object(r, "check_hashes"), \
                    mock.patch.object(r, "RES", res), mock.patch.object(r, "ROOT", Path(tmp)), \
                    mock.patch.object(r, "run_stage") as run, mock.patch("lab.registry.program_trials", return_value=0):
                with self.assertRaises(SystemExit):
                    r.main(["holdout"])
                (res / "dev_verdict.json").write_text('{"gate0_pass": false}')
                with self.assertRaises(SystemExit):
                    r.main(["holdout"])
                run.assert_not_called()

    def test_holdout_runs_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = Path(tmp) / "results"
            res.mkdir()
            (res / "dev_verdict.json").write_text('{"gate0_pass": true, "gate0_checks": {"n_ge_200": true}}')
            (res / ".holdout_read_started").write_text("")
            with mock.patch("lab.prereg.verify"), mock.patch.object(r, "check_hashes"), \
                    mock.patch.object(r, "RES", res), mock.patch.object(r, "ROOT", Path(tmp)), \
                    mock.patch.object(r, "run_stage") as run, mock.patch("lab.registry.program_trials", return_value=0):
                with self.assertRaises(SystemExit):
                    r.main(["holdout"])
                run.assert_not_called()

    def test_dev_refuses_after_its_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = Path(tmp) / "results"
            res.mkdir()
            (res / "dev_verdict.json").write_text("{}")
            with mock.patch("lab.prereg.verify"), mock.patch.object(r, "check_hashes"), \
                    mock.patch.object(r, "RES", res), mock.patch.object(r, "ROOT", Path(tmp)), \
                    mock.patch.object(r, "run_stage") as run, mock.patch("lab.registry.program_trials", return_value=0):
                with self.assertRaises(SystemExit):
                    r.main(["dev"])
                run.assert_not_called()

    def test_main_verifies_the_prereg_first(self):
        with mock.patch("lab.prereg.verify", side_effect=RuntimeError("unfrozen")), \
                mock.patch.object(r, "run_stage") as run:
            with self.assertRaises(RuntimeError):
                r.main(["dev"])
            run.assert_not_called()


class EndToEnd(unittest.TestCase):
    def test_process_day_on_synthetic_files(self):
        """Real loaders on a synthetic data folder: a forced-sell burst at 02:00 on Bybit BTC, a fill, an exit."""
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            (data / "okx_instruments.json").write_text('{"instruments": []}')
            n = 4 * 36_000                                   # 4 hours of 100 ms bars from 00:00
            t = D0 + np.arange(n, dtype=np.int64) * 100
            px = np.full(n, 100.0)
            burst = D0 + 2 * HOUR
            px[t >= burst + 7_000] = 99.0                    # trades through the bid after the order goes in
            px[t >= burst + 60_000] = 99.5
            b = pd.DataFrame({"t_ms": t, "first": px, "last": px, "low": px - 0.01, "high": px + 0.01,
                              "buy_qty": 1.0, "sell_qty": 1.0, "buy_notional": px + 0.01,
                              "sell_notional": px - 0.01, "n": 2})
            (data / "bars100ms" / "bybit" / "BTCUSDT").mkdir(parents=True)
            b.to_parquet(data / "bars100ms" / "bybit" / "BTCUSDT" / f"{DAY}.parquet")
            liq = pd.DataFrame({"exchange": "bybit", "symbol": ["BTCUSDT", "BTCUSDT", "ETHUSDT"],
                                "timestamp": [burst * 1000, (burst + 1000) * 1000, burst * 1000],
                                "local_timestamp": [(burst + 200) * 1000, (burst + 1200) * 1000, burst * 1000],
                                "id": "", "side": "sell", "price": 100.0, "amount": [10_000.0, 10_000.0, 1.0]})
            (data / "liquidations" / "bybit").mkdir(parents=True)
            liq.to_csv(data / "liquidations" / "bybit" / f"{DAY}.csv.gz", index=False)
            with mock.patch.object(r, "DATA", data):
                rows, audit = r.process_day(("dev", "bybit", DAY, False))
            self.assertEqual(sorted(audit["missing_bars"]), ["DOGEUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"])
            df = r.add_net(pd.DataFrame(rows))
            # median minute notional = 600 x 200 = 120,000; the burst is 2,000,000 USD: one event at each K
            self.assertEqual(audit["events"], {"BTCUSDT|sell|0.1": 1, "BTCUSDT|sell|1.0": 1})
            self.assertEqual(len(df), 2 * 2 * 3 * 2)         # K x clock x d x h
            p = df[(df.K == 1.0) & (df.clock == "local") & (df.d == 5) & (df.h == 300)].iloc[0]
            self.assertEqual(p.act_ms, burst + 200)          # the first print already clears both K
            self.assertEqual(p.status, "filled")
            self.assertAlmostEqual(p.limit, 99.99)
            self.assertAlmostEqual(p.gross_bp, math.log(99.5 / 99.99) * 1e4, places=4)
            self.assertAlmostEqual(p.fee_bp, 7.5)


class Score(unittest.TestCase):
    def test_score_runs_on_synthetic_rows(self):
        rng = np.random.default_rng(0)
        rows = []
        for i in range(400):
            day = r.DEV_DAYS[i % 54]
            for K in r.KS:
                for d in r.DS:
                    for h in r.HS:
                        for clock in ("local", "exch"):
                            rows.append({"exchange": r.EXCHANGES[i % 3], "coin": "BTC", "day": day,
                                         "side": "sell" if i % 2 else "buy", "K": K, "d": d, "h": h,
                                         "clock": clock, "lag_ms": 10, "status": "filled",
                                         "gross_bp": rng.normal(20, 5), "hs_bp": 1.0, "fee_bp": 7.0})
        sc = r.score(r.add_net(pd.DataFrame(rows)), "dev")
        self.assertEqual(len(sc["cells"]), 12)
        p = sc["primary"]["2x"]
        self.assertEqual(p["n"], 400)
        self.assertGreater(p["t_day"], 2)
        self.assertEqual(sc["primary"]["venues_positive_2x"], 3)
        self.assertTrue(all(0 <= c["rw_p2x"] <= 1 for c in sc["cells"]))


if __name__ == "__main__":
    unittest.main()
