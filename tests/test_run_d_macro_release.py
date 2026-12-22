"""R750 runner: signal window, delay, exit minute, side, cost, calendar merge, placebo days and the verdict rule,
on synthetic data only (never the lane's data)."""
import math
import tempfile
import unittest
from datetime import date
from pathlib import Path

import numpy as np

from scripts import run_d_macro_release as r

M = r.M
T0 = r._ms("2024-03-13T12:30:00Z")


def klines(n=1600, start=T0 - 10 * M, price=100.0):
    """Flat synthetic minutes from `start`: open = high = low = close = price."""
    t = np.arange(n, dtype=np.int64) * M + start
    p = np.full(n, price)
    return {"t": t, "open": p.copy(), "high": p.copy(), "low": p.copy(), "close": p.copy(), "start": start}


def at(k, t):
    return int((t - k["t"][0]) // M)


class Signal(unittest.TestCase):
    def test_r0_is_open_t0_to_close_t0_plus_14(self):
        k = klines()
        k["close"][at(k, T0 + 14 * M)] = 101.0
        self.assertAlmostEqual(r.signal(k, T0), math.log(101 / 100))
        k["open"][at(k, T0)] = 99.0
        self.assertAlmostEqual(r.signal(k, T0), math.log(101 / 99))

    def test_minutes_outside_the_window_do_not_count(self):
        k = klines()
        k["close"][at(k, T0 + 15 * M)] = 150.0
        k["close"][at(k, T0 - M)] = 50.0
        k["open"][at(k, T0 + 14 * M)] = 120.0        # only the close of t0+14 counts
        self.assertEqual(r.signal(k, T0), 0.0)

    def test_missing_minute_or_before_start(self):
        k = klines()
        k["start"] = T0 + M
        self.assertIsNone(r.signal(k, T0))


class Timing(unittest.TestCase):
    def test_entry_is_the_open_of_t0_plus_16(self):
        k = klines()
        k["open"][at(k, T0 + 15 * M)] = 90.0          # the skipped minute
        self.assertEqual(r.hold_return(k, T0, 240), 0.0)
        k["open"][at(k, T0 + 16 * M)] = 95.0
        self.assertAlmostEqual(r.hold_return(k, T0, 240), math.log(100 / 95))

    def test_exit_is_the_open_of_t0_plus_256(self):
        k = klines()
        k["open"][at(k, T0 + 255 * M)] = 80.0
        k["open"][at(k, T0 + 257 * M)] = 80.0
        k["close"][at(k, T0 + 256 * M)] = 80.0
        self.assertEqual(r.hold_return(k, T0, 240), 0.0)
        k["open"][at(k, T0 + 256 * M)] = 110.0
        self.assertAlmostEqual(r.hold_return(k, T0, 240), math.log(110 / 100))

    def test_secondary_horizons(self):
        k = klines()
        k["open"][at(k, T0 + 76 * M)] = 102.0
        self.assertAlmostEqual(r.hold_return(k, T0, 60), math.log(1.02))
        self.assertIsNone(r.hold_return(k, T0, 1440 * 2))   # beyond the synthetic data


class SideAndCost(unittest.TestCase):
    def coin(self, r0, ret):
        return {"r0": r0, "ret_240": ret, "ret_60": ret, "ret_1440": None}

    def test_side_sign(self):
        self.assertEqual(r.side_of(0.01, "T1"), 1)
        self.assertEqual(r.side_of(-0.01, "T1"), -1)
        self.assertEqual(r.side_of(0.01, "T2"), -1)
        self.assertEqual(r.side_of(-0.01, "T2"), 1)
        self.assertEqual(r.side_of(0.0, "T1"), 0)

    def test_continuation_earns_when_the_move_goes_on(self):
        c = {"BTCUSDT": self.coin(0.004, 0.010), "ETHUSDT": self.coin(-0.003, -0.020)}
        self.assertAlmostEqual(r.event_return(c, "T1", cost=0), 0.015)
        self.assertAlmostEqual(r.event_return(c, "T2", cost=0), -0.015)

    def test_cost_is_12_bp_a_round_trip_per_multiple(self):
        self.assertAlmostEqual(r.COST_RT, 0.0012)
        c = {"BTCUSDT": self.coin(0.004, 0.010)}
        for k in (1, 2, 3):
            self.assertAlmostEqual(r.event_return(c, "T1", cost=k), 0.010 - k * 0.0012)
            self.assertAlmostEqual(r.event_return(c, "T2", cost=k), -0.010 - k * 0.0012)

    def test_zero_signal_coin_does_not_trade(self):
        c = {"BTCUSDT": self.coin(0.0, 0.05), "ETHUSDT": self.coin(0.001, 0.002)}
        self.assertAlmostEqual(r.event_return(c, "T1", cost=1), 0.002 - 0.0012)
        self.assertIsNone(r.event_return({"BTCUSDT": self.coin(0.0, 0.05)}, "T1"))

    def test_drop_one_coin(self):
        c = {"BTCUSDT": self.coin(0.004, 0.010), "ETHUSDT": self.coin(0.003, 0.020)}
        self.assertAlmostEqual(r.event_return(c, "T1", cost=0, drop="ETHUSDT"), 0.010)


class FirstPassage(unittest.TestCase):
    def test_stop_first_when_one_minute_touches_both(self):
        k = klines()
        i = at(k, T0 + 20 * M)
        k["high"][i], k["low"][i] = 103.0, 98.0
        self.assertEqual(r.first_passage(k, T0, 1, 0.01)[0], "stop")

    def test_target_and_time_exit(self):
        k = klines()
        k["high"][at(k, T0 + 30 * M)] = 102.5
        out = r.first_passage(k, T0, 1, 0.01)
        self.assertEqual(out[0], "target")
        self.assertAlmostEqual(out[1], 0.02)
        k = klines()
        k["open"][at(k, T0 + 256 * M)] = 100.5
        out = r.first_passage(k, T0, -1, 0.01)
        self.assertEqual(out[0], "time")
        self.assertAlmostEqual(out[1], -math.log(1.005))

    def test_short_side_target_on_lows(self):
        k = klines()
        k["low"][at(k, T0 + 40 * M)] = 97.9
        self.assertEqual(r.first_passage(k, T0, -1, 0.01)[0], "target")


CAL = """event_type,reference_period,release_ts_utc,release_local,source_url,source_detail
NFP,2025-10,2025-12-16T13:30:00Z,2025-12-16T08:30-0500,u,d
NFP,2025-11,2025-12-16T13:30:00Z,2025-12-16T08:30-0500,u,d
CPI,2025-11,2025-12-18T13:30:00Z,2025-12-18T08:30-0500,u,d
FOMC,2025-12,2025-12-10T19:00:00Z,2025-12-10T14:00-0500,u,d
FOMC_UNSCHEDULED,2020-03,,2020-03-02,u,d
CPI,2026-12,2027-01-13T13:30:00Z,2027-01-13T08:30-0500,u,d
"""


class Calendar(unittest.TestCase):
    def load(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "releases.csv"
            p.write_text(CAL)
            return r.load_calendar(p)

    def test_shared_timestamp_is_one_event_and_window_cut(self):
        events, _ = self.load()
        self.assertEqual([e["types"] for e in events], ["FOMC", "NFP", "CPI"])
        self.assertEqual(events[1]["t0"], r._ms("2025-12-16T13:30:00Z"))

    def test_release_days_hold_unscheduled_and_out_of_window_rows(self):
        _, days = self.load()
        for d in ("2025-12-16", "2025-12-18", "2025-12-10", "2020-03-02", "2020-03-03", "2027-01-13"):
            self.assertIn(date.fromisoformat(d), days)

    def test_placebo_skips_release_days(self):
        _, days = self.load()
        t0 = r._ms("2025-12-17T13:30:00Z")            # a Wednesday; 2025-12-10 holds the FOMC
        got = r.placebo_times(t0, days)
        self.assertEqual(got, [(2, r._ms("2025-12-03T13:30:00Z"))])

    def test_placebo_never_reaches_into_2020(self):
        self.assertEqual(r.placebo_times(r._ms("2021-01-13T13:30:00Z"), set()),
                         [(1, r._ms("2021-01-06T13:30:00Z"))])
        self.assertEqual(r.placebo_times(r._ms("2021-01-06T13:30:00Z"), set()), [])

    def test_no_coin_minute_before_2021(self):
        self.assertEqual(set(r.COIN_START.values()), {"2021-01-01"})
        self.assertEqual(r.WINDOW[0], "2021-01-01")

    def test_placebo_keeps_new_york_clock_across_dst(self):
        got = r.placebo_times(T0, set())             # 2024-03-13 08:30 EDT
        self.assertEqual(got, [(1, r._ms("2024-03-06T13:30:00Z")), (2, r._ms("2024-02-28T13:30:00Z"))])


class Verdict(unittest.TestCase):
    base = {"net2_mean": 5.0, "net2_t": 2.1, "net2_boot_t": 2.05, "placebo_t": 1.6, "net1_without_largest": 3.0,
            "gross_t": 3.0}

    def test_pass(self):
        self.assertEqual(r.decide(self.base), "PASS")

    def test_each_pass_condition_binds(self):
        for key, bad in (("net2_mean", -0.1), ("net2_t", 1.99), ("net2_boot_t", 1.9), ("placebo_t", 1.49),
                         ("net1_without_largest", 0.0)):
            m = {**self.base, key: bad}
            self.assertEqual(r.decide(m), "PARTIAL", key)

    def test_null_and_partial(self):
        self.assertEqual(r.decide({**self.base, "net2_t": 0.5, "gross_t": 0.99}), "NULL")
        self.assertEqual(r.decide({**self.base, "net2_t": 0.5, "gross_t": -0.99}), "NULL")
        self.assertEqual(r.decide({**self.base, "net2_t": 0.5, "gross_t": -1.2}), "PARTIAL")
        self.assertEqual(r.decide({**self.base, "net2_t": float("nan"), "gross_t": float("nan")}), "NULL")


class EndToEnd(unittest.TestCase):
    def test_trial_stats_on_a_synthetic_walk(self):
        rng = np.random.default_rng(1)
        start = r._ms("2024-01-01T00:00:00Z")
        n = 40 * 1440
        p = 100 * np.exp(np.cumsum(rng.normal(0, 5e-4, n)))
        k = {"t": np.arange(n, dtype=np.int64) * M + start, "open": p, "high": p * 1.0002, "low": p * 0.9998,
             "close": p, "start": start}
        events = [{"t0": start + d * r.D + 810 * M, "types": "CPI"} for d in range(15, 36, 3)]
        evs = r.build({"BTCUSDT": k}, events, set())
        s1, s2 = r.trial_stats(evs, "T1", 40), r.trial_stats(evs, "T2", 40)
        self.assertEqual(s1["events"], len(events))
        self.assertAlmostEqual(s1["net0_mean_bp"], -s2["net0_mean_bp"], places=6)
        self.assertAlmostEqual(s1["net0_mean_bp"] - s1["net3_mean_bp"], 36.0, places=6)
        self.assertIn(s1["verdict"], ("PASS", "PARTIAL", "NULL"))
        self.assertEqual(s1["placebo_n_events"], len(events))

    def test_summary_files_and_report_across_the_split(self):
        rng = np.random.default_rng(2)
        start = r._ms("2023-11-01T00:00:00Z")
        n = 120 * 1440
        p = 100 * np.exp(np.cumsum(rng.normal(0, 5e-4, n)))
        k = {"t": np.arange(n, dtype=np.int64) * M + start, "open": p, "high": p * 1.0003, "low": p * 0.9997,
             "close": p, "start": start}
        events = [{"t0": start + d * r.D + 810 * M, "types": t} for d, t in
                  ((20, "CPI"), (27, "FOMC"), (41, "NFP"), (75, "CPI"), (82, "FOMC"), (96, "NFP"))]
        evs = r.build({"BTCUSDT": k, "ETHUSDT": k}, events, set())
        summ = r.summarize(evs)
        self.assertEqual(summ["discovery"]["T1"]["events"], 3)
        self.assertEqual(summ["verdict"]["T1"]["events"], 3)
        self.assertEqual(summ["verdict"]["T1"]["by_type"]["FOMC"]["events"], 1)
        lines = r.report(summ)
        self.assertTrue(lines[-1].startswith("VERDICT T1 "))
        with tempfile.TemporaryDirectory() as d:
            r.write_rows(Path(d), evs)
            rows = (Path(d) / "events.csv").read_text().splitlines()
            self.assertEqual(len(rows), 1 + 2 * len(events))
            self.assertTrue((Path(d) / "placebo.csv").exists())


if __name__ == "__main__":
    unittest.main()
