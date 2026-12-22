import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import run_eu_carry as r  # noqa: E402

DAYS = pd.date_range("2026-09-01", periods=30)


class Rule(unittest.TestCase):
    def test_signal_uses_the_days_before_only(self):
        g = pd.DataFrame({"A": [0.0] * 10 + [100.0] + [0.0] * 19}, DAYS)
        pos = r.positions(g)
        self.assertEqual(pos.A.iloc[10], 0)                       # the jump's own day is not traded
        self.assertEqual(pos.A.iloc[11], 1)

    def test_band_keeps_then_flips(self):
        g = pd.DataFrame({"A": [5.0] * 14 + [-1.0] * 2 + [-40.0] * 14}, DAYS)
        pos = r.positions(g)
        self.assertEqual(pos.A.iloc[6:8].tolist(), [0, 1])       # seven gaps are needed
        self.assertEqual(pos.A.iloc[16], 1)
        self.assertEqual(pos.A.iloc[-1], -1)
        self.assertEqual(set(pos.A.iloc[7:]), {1.0, -1.0})

    def test_book_by_hand(self):
        i = DAYS[:4]
        pos = pd.DataFrame({"A": [1.0, 1.0, -1.0, -1.0]}, i)
        g = pd.DataFrame({"A": [10.0, np.nan, 10.0, -10.0]}, i)
        p = pd.DataFrame({"A": [1.0, 2.0, 3.0, np.nan]}, i)
        n = r.book(pos, g, p, i[0], i[3], mult=2.0, side=7.0)
        self.assertEqual(n.A.tolist(), [11 - 14, 2, -13 - 28, 10 - 14])

    def test_a_change_over_unpriced_days_counts_only_for_an_unchanged_position(self):
        i = DAYS[:4]
        p = pd.DataFrame({"A": [1.0, np.nan, 5.0, 2.0]}, i)
        for pos, want in (([1.0, 1.0, 1.0, 1.0], [1, 0, 5, 2]), ([1.0, 1.0, -1.0, -1.0], [1, 0, 0, -2]),
                          ([1.0, -1.0, -1.0, -1.0], [1, 0, 0, -2])):
            n = r.book(pd.DataFrame({"A": pos}, i), p * 0, p, i[0], i[3], side=0.0)
            self.assertEqual(n.A.tolist(), want)

    def test_a_long_on_one_trading_gains_when_its_mark_rises_against_bitstamp(self):
        d0 = 20_000 * r.DAY
        h = 3_600_000
        ot = pd.DataFrame({"t": d0 + 4 * h * np.arange(1, 13), "rate": -1e-4, "mark": 100.0})
        ot.loc[ot.t == d0 + 2 * r.DAY, "mark"] = 100.1
        bs = pd.DataFrame({"t": d0 + 8 * h * np.arange(1, 7), "rate": 2e-4})
        k = pd.DataFrame({"t": [d0, d0 + r.DAY], "close": [100.0, 100.0], "volume": [10.0, 10.0]})
        x = r.daily(ot, bs, k)
        np.testing.assert_allclose(x.gap, 6 + 6)                  # short gets 3 x 2 bp, long is paid 6 x 1 bp
        self.assertAlmostEqual(x.price.iloc[1], 1e4 * np.log(1.001))


class Data(unittest.TestCase):
    def frames(self):
        d0, h = 20_000 * r.DAY, 3_600_000
        ot = pd.DataFrame({"t": d0 + 4 * h * np.arange(1, 13), "rate": -1e-4, "mark": 100.0})
        bs = pd.DataFrame({"t": d0 + 8 * h * np.arange(1, 7), "rate": 2e-4})
        return ot, bs, pd.DataFrame({"t": [d0, d0 + r.DAY], "close": [100.0, 100.0], "volume": [10.0, 10.0]})

    def test_a_close_with_under_a_thousand_dollars_behind_it_is_no_price(self):
        ot, bs, k = self.frames()
        k.loc[1, ["close", "volume"]] = [50.0, 19.9]
        self.assertTrue(np.isnan(r.daily(ot, bs, k).price.iloc[1]))

    def test_a_day_short_of_settlements_on_either_venue_is_left_out(self):
        ot, bs, k = self.frames()
        self.assertEqual(len(r.daily(ot.drop(index=3), bs, k)), 1)
        self.assertEqual(len(r.daily(ot, bs.drop(index=1), k)), 1)


class Decision(unittest.TestCase):
    def day(self, mean, wiggle=0.5):
        i = pd.date_range(r.T0, r.T1)
        return pd.Series(mean + wiggle * np.sin(np.arange(len(i))), i)

    def test_four_verdicts(self):
        self.assertEqual(r.decide(self.day(5))["verdict"], "PASS")
        self.assertEqual(r.decide(self.day(-5))["verdict"], "HARM")
        self.assertEqual(r.decide(self.day(0))["verdict"], "NULL")
        low = r.decide(self.day(1.0, 0.1))
        self.assertGreater(low["t"], low["crit"])
        self.assertEqual(low["verdict"], "NULL")                 # significant, but below the bill
        self.assertEqual(low["weeks"], 12)

    def test_harm_needs_the_critical_value_only(self):
        i = pd.date_range(r.T0, r.T1)
        d = pd.Series(-2 + np.repeat(np.where(np.arange(12) % 2, 3.0, -3.0), 7)[: len(i)], i)
        x = r.decide(d)
        self.assertTrue(-4 < x["t"] < -x["crit"], x)
        self.assertEqual(x["verdict"], "HARM")

    def test_mean_is_the_plain_mean(self):
        d = self.day(3)
        self.assertAlmostEqual(r.decide(d)["mean"], d.mean())

    def test_a_coin_left_out_keeps_its_ninth_and_a_second_run_is_refused(self):
        i = pd.date_range("2026-08-20", r.T1)
        g = pd.DataFrame(10.0, i, r.COINS)
        g.loc["2026-10-01":"2026-10-20", "TAO"] = np.nan
        with tempfile.TemporaryDirectory() as t, mock.patch.object(r, "OUT", Path(t) / "x"), \
                mock.patch.object(r, "tables", lambda *a: (g, g * 0)), contextlib.redirect_stdout(io.StringIO()):
            r.run()
            d = json.loads((r.OUT / "decision.json").read_text())
            self.assertAlmostEqual(d["mean"], 8 / 9 * (10 - 2 * 14 / 82))
            with self.assertRaises(SystemExit):
                r.run()

    def test_an_incomplete_run_is_spent(self):
        g = pd.DataFrame(10.0, pd.date_range("2026-08-20", "2026-11-30"), r.COINS)
        with tempfile.TemporaryDirectory() as t, mock.patch.object(r, "OUT", Path(t) / "x"), \
                mock.patch.object(r, "tables", lambda *a: (g, g * 0)), contextlib.redirect_stdout(io.StringIO()):
            with mock.patch.object(r, "coverage", lambda x: x.notna().sum() * 0.0):
                r.run()
            self.assertEqual(json.loads((r.OUT / "decision.json").read_text())["verdict"], "INCOMPLETE")
            with self.assertRaises(SystemExit):
                r.run()

    def test_halving_keeps_the_interest_and_stops_at_the_switch(self):
        t = [pd.Timestamp(x, tz="UTC").timestamp() * 1000 for x in ("2026-09-24T08:00", "2026-09-24T12:00")]
        x = r.halved(pd.DataFrame({"t": t, "rate": [-2e-4, -2e-4]}))
        np.testing.assert_allclose(x.rate, [0.179e-4 - (2.179e-4) / 2, -2e-4])

    def test_overlap_sees_a_shifted_loader(self):
        g = pd.DataFrame({"A": np.arange(30.0)}, DAYS)
        self.assertEqual(r.overlap(g, g), (0.0, 28))
        self.assertEqual(r.overlap(g.shift(1), g)[0], 1.0)


if __name__ == "__main__":
    unittest.main()
