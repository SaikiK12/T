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
            self.assertEqual(dropped, 1)

    def test_binance_needs_24_hours_of_intervals(self):
        with tempfile.TemporaryDirectory() as tmp:
            t0 = pd.Timestamp("2026-09-01", tz="UTC")
            ts = [t0 + pd.Timedelta(hours=8 * k) for k in range(3)] + [t0 + pd.Timedelta(days=1)]
            p = Path(tmp) / "b.parquet"
            pd.DataFrame({"t": [x.value // 10**6 for x in ts], "interval_h": 8, "rate": 1e-4}).to_parquet(p)
            f, dropped = rbc.funding_days(str(p), "binance")
            self.assertEqual(len(f), 1)
            self.assertEqual(dropped, 1)


class Pins(unittest.TestCase):
    def test_prereg_pins_nine_inputs(self):
        self.assertEqual(len(rbc.pinned()), 9)


if __name__ == "__main__":
    unittest.main()
