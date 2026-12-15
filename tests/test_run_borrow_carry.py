import importlib.util
import tempfile
import unittest
from pathlib import Path

import pandas as pd

spec = importlib.util.spec_from_file_location("rbc", Path(__file__).resolve().parent.parent / "scripts" / "run_borrow_carry.py")
rbc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rbc)


def days(*vals, start="2026-01-01", skip=()):
    idx = [d for d in pd.date_range(start, periods=len(vals) + len(skip), freq="D", tz="UTC") if d.strftime("%m-%d") not in skip]
    return pd.Series(vals, index=idx[:len(vals)])


class Events(unittest.TestCase):
    def test_run_must_beat_the_round_trip(self):
        self.assertEqual(rbc.events(days(0.15, 0.10, -0.01, 0.1, 0.05)),
                         [(pd.Timestamp("2026-01-01", tz="UTC"), 0.25, False)])

    def test_a_missing_day_ends_a_run(self):
        n = days(0.15, 0.15, skip=("01-02",))     # 01-01 and 01-03: not consecutive
        self.assertEqual(rbc.events(n), [])

    def test_open_run_at_the_end_counts_and_is_censored(self):
        self.assertEqual(rbc.events(days(-1.0, 0.3))[0][2], True)

    def test_event_days_need_negative_funding(self):
        n = days(0.15, 0.15)
        self.assertEqual(rbc.events(n, pd.Series([True, False], index=n.index)), [])


class Funding(unittest.TestCase):
    def test_incomplete_days_are_dropped_and_cut_holds(self):
        with tempfile.TemporaryDirectory() as tmp:
            t0 = pd.Timestamp("2026-11-16", tz="UTC")
            ts = [t0 + pd.Timedelta(hours=h) for h in range(24)] + [t0 + pd.Timedelta(days=1, hours=h) for h in range(23)]
            ts += [pd.Timestamp("2026-11-18 01:00", tz="UTC"), t0]          # one after the cut, one duplicate
            p = Path(tmp) / "f.parquet"
            pd.DataFrame({"t": [x.value // 10**6 for x in ts], "rate": 1e-5, "premium": 0.0}).to_parquet(p)
            f, dropped = rbc.funding_days(str(p), "hl")
            self.assertEqual(list(f.index.strftime("%Y-%m-%d")), ["2026-11-16"])
            self.assertAlmostEqual(f.iloc[0], 24e-5 * 365 * 100)
            self.assertEqual(dropped, {2026: 1})

    def test_a_row_at_the_cut_itself_is_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            t0 = pd.Timestamp("2026-11-17", tz="UTC")
            ts = [t0 + pd.Timedelta(hours=h) for h in range(24)] + [pd.Timestamp("2026-11-18 00:00", tz="UTC")]
            p = Path(tmp) / "f.parquet"
            pd.DataFrame({"t": [x.value // 10**6 for x in ts], "rate": 1e-5, "premium": 0.0}).to_parquet(p)
            f, dropped = rbc.funding_days(str(p), "hl")
            self.assertEqual(len(f), 1)
            self.assertEqual(dropped, {})          # with <= the cut, 11-18 would be a one-hour day, dropped

    def test_seconds_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "f.parquet"
            pd.DataFrame({"t": [1_790_000_000], "rate": 1e-5, "premium": 0.0}).to_parquet(p)
            with self.assertRaises(SystemExit):
                rbc.funding_days(str(p), "hl")

    def test_binance_duplicate_timestamp_is_deduplicated(self):
        with tempfile.TemporaryDirectory() as tmp:
            t0 = pd.Timestamp("2026-09-01", tz="UTC")
            ts = [t0 + pd.Timedelta(hours=8 * k) for k in range(3)] + [t0]
            p = Path(tmp) / "b.parquet"
            pd.DataFrame({"t": [x.value // 10**6 for x in ts], "interval_h": 8, "rate": 1e-4}).to_parquet(p)
            f, dropped = rbc.funding_days(str(p), "binance")
            self.assertEqual(len(f), 1)
            self.assertAlmostEqual(f.iloc[0], 3e-4 * 365 * 100)

    def test_binance_needs_24_hours_of_intervals(self):
        with tempfile.TemporaryDirectory() as tmp:
            t0 = pd.Timestamp("2026-09-01", tz="UTC")
            ts = [t0 + pd.Timedelta(hours=8 * k) for k in range(3)] + [t0 + pd.Timedelta(days=1)]
            p = Path(tmp) / "b.parquet"
            pd.DataFrame({"t": [x.value // 10**6 for x in ts], "interval_h": 8, "rate": 1e-4}).to_parquet(p)
            f, dropped = rbc.funding_days(str(p), "binance")
            self.assertEqual(len(f), 1)
            self.assertEqual(dropped, {2026: 1})


def raw(**cols):
    idx = pd.date_range("2026-01-01", periods=len(next(iter(cols.values()))), freq="D", tz="UTC")
    return pd.DataFrame(cols, index=idx)


class Formulas(unittest.TestCase):
    """Hand-computed: f 6, s 2, r 4, m 1/3, c 0.15 -> A 2.0, A - c 1.85, R(0) 5.85, R(0.82) 7.367."""

    def setUp(self):
        self.raw = raw(f=[6.0, -10.0, 1.0], r=[4.0, 4.0, 4.0], s_usdc=[3.0, 3.0, 4.0], r_usdt=[5.0, 5.0, 5.0],
                       s=[2.0, 2.0, 2.0], r_coin=[2.0, 2.0, 2.0], r_bfx=[7.0, 7.0, float("nan")])

    def test_loop_per_borrowed_dollar_and_on_own_capital(self):
        x = rbc.derive_a(self.raw).iloc[0]
        self.assertAlmostEqual(x.A, 2.0)
        self.assertAlmostEqual(x.A_net, 1.85)
        self.assertAlmostEqual(x.A_net_2x, 1.70)
        self.assertAlmostEqual(x.A_net_3x, 1.55)
        self.assertAlmostEqual(x.A_usdt_net, 0.85)
        self.assertAlmostEqual(x.A_bfx_net, -1.15)
        self.assertAlmostEqual(x.A_s0_net, 0.35)
        self.assertAlmostEqual(x.R0, 5.85)
        self.assertAlmostEqual(x.Rb - x.R0, rbc.B * x.A_net)          # R(b) - R(0) = b(A - c)
        self.assertAlmostEqual(x.Rb, 1.82 * 5.85 - 0.82 * 4.0)

    def test_one_day_set_for_a_but_not_for_b(self):
        self.assertEqual(len(rbc.derive_a(self.raw)), 2)               # the bfx gap drops day 3 for (a)
        self.assertEqual(len(rbc.derive_b(self.raw)), 3)               # (b) does not use bfx

    def test_reverse_sign_and_event_day(self):
        b = rbc.derive_b(self.raw)
        self.assertAlmostEqual(b.n_b.iloc[1], (10.0 - 2.0 + 3.0) / 365)
        self.assertEqual(list(b.event_day), [False, True, False])     # day 3: n > 0 but f > 0
        self.assertGreater(b.n_b.iloc[2], 0)

    def test_euro_and_bp_units(self):
        self.assertAlmostEqual(rbc.bp(4.13), 1.1315, places=3)
        self.assertAlmostEqual(rbc.bp(5.55) * 0.2, 0.3041, places=3)   # 2,000 EUR x bp / 10,000


class Pins(unittest.TestCase):
    def test_prereg_pins_nine_inputs(self):
        self.assertEqual(len(rbc.pinned()), 9)


if __name__ == "__main__":
    unittest.main()
