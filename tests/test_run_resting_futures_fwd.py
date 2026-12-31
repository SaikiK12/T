"""Hand cases for R1453: the recorder's files, the clock of the closed days, the guards of the look."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_futures as rule  # noqa: E402
import run_resting_futures_fwd as r  # noqa: E402

SAT = pd.Timestamp("2027-01-09")                                      # winter in New York: Sunday 18:00 is 23:00 UTC, 20:00 is Monday 01:00


def tape(moves, start="2027-01-08 23:00", coin="SILVER"):
    d = pd.date_range(start, "2027-01-11 05:59", freq="min")
    x = pd.DataFrame(dict(coin=coin, d=d, open=100., high=100., low=100., close=100., volume=1e3))
    for at, (low, high, close) in moves.items():
        x.loc[x.d == pd.Timestamp(at), ["low", "high", "close"]] = low, high, close
        x.loc[x.d > pd.Timestamp(at), ["low", "high", "close"]] = close
    return x


class Clock(unittest.TestCase):
    def test_closed_days(self):
        self.assertEqual([str(v) for v in r.shut(SAT)], ["2027-01-09 00:00:00", "2027-01-10 23:00:00", "2027-01-11 01:00:00"])
        self.assertEqual([str(v) for v in r.shut(pd.Timestamp("2027-05-08"))], ["2027-05-08 00:00:00", "2027-05-09 22:00:00", "2027-05-10 00:00:00"])

    def test_first_order_from_the_last_trade_of_friday(self):
        q, _ = r.play(tape({"2027-01-08 23:59": (99., 100., 99.), "2027-01-09 03:00": (97.9, 99., 99.), "2027-01-11 00:59": (99.5, 99.5, 99.5), "2027-01-11 01:00": (50., 50., 50.)}))
        self.assertEqual(len(q), 1)
        self.assertAlmostEqual(q.gross[0], (99.5 / (99. * .99) - 1) * 1e4)

    def test_nothing_served_before_saturday_or_after_the_reopening(self):
        for at, n in (("2027-01-08 23:30", 0), ("2027-01-09 00:00", 0), ("2027-01-09 00:01", 1), ("2027-01-10 22:59", 1), ("2027-01-10 23:00", 0)):
            self.assertEqual(len(r.play(tape({at: (98.8, 100., 100.)}))[0]), n, at)

    def test_a_contract_silent_in_the_hour_before_is_left_out(self):
        drop = {"2027-01-09 06:10": (98.8, 100., 100.)}
        self.assertEqual(len(r.play(pd.concat([tape(drop, "2027-01-08 23:59"), tape({}, coin="EUR")]))[0]), 1)
        self.assertEqual(len(r.play(pd.concat([tape(drop, "2027-01-09 00:00"), tape({}, coin="EUR")]))[0]), 0)

    def test_the_parents_age_rule_is_put_back(self):
        r.play(tape({}))
        self.assertEqual(rule.SEASON, 7)


class Files(unittest.TestCase):
    def write(self, folder, sat, rows):
        p = Path(folder) / "minutes"
        p.mkdir(exist_ok=True)
        pd.DataFrame(rows, columns="coin minute o h l c v n".split()).to_csv(p / f"{sat}.csv.gz", index=False)

    def test_minutes_count_from_the_eve(self):
        with tempfile.TemporaryDirectory() as t:
            self.write(t, "2027-01-02", [["SILVER", 0, 1, 4, .5, 2, 7, 1], ["CL", 0, 1, 1, 1, 1, 1, 1]])      # Friday 1 January is a holiday
            self.write(t, "2027-01-09", [["SILVER", 61, 1, 1, 1, 1, 1, 1]])
            self.write(t, "2026-12-26", [["SILVER", 0, 1, 1, 1, 1, 1, 1]])                                      # before the page
            with mock.patch.object(r, "ALIVE", 1), mock.patch.object(r, "shut", lambda s: (s, s, s - pd.Timedelta(days=9))):
                x, left = r.read(t)
        self.assertEqual(left, [])
        self.assertEqual([str(v) for v in x.d], ["2026-12-31 23:00:00", "2027-01-09 00:01:00"])
        self.assertEqual(x.iloc[0][["open", "high", "low", "close", "volume"]].tolist(), [1, 4, .5, 2, 7])

    def test_a_week_end_recorded_in_part_is_left_out(self):
        out = 50 * 60                                                                                           # Monday 01:00 UTC is fifty hours after Friday 23:00
        with tempfile.TemporaryDirectory() as t:
            for sat, names, last in (("2027-01-09", r.NAMES[:9], out - 10), ("2027-01-16", r.NAMES[:8], out), ("2027-01-23", r.NAMES, out - 11), ("2027-01-30", r.NAMES, out)):
                self.write(t, sat, [[c, m, 1, 1, 1, 1, 1, 1] for c in names for m in (0, last)])
            x, left = r.read(t)
        self.assertEqual(left, ["2027-01-16", "2027-01-23"])
        self.assertEqual(sorted({str(v.date()) for v in x.d if v.dayofweek == 4}), ["2027-01-08", "2027-01-29"])

    def test_the_look_waits(self):
        with self.assertRaises(AssertionError):
            r.look("nowhere", pd.Timestamp("2027-06-07"))

    def test_the_look_is_single_and_follows_the_shares(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(r, "ROOT", Path(t)), mock.patch.object(r, "LANE", Path(t) / "lane"):
            with self.assertRaisesRegex(AssertionError, "R1425"):
                r.look(t, pd.Timestamp("2027-08-31"))
            with self.assertRaises(ValueError):                                                                  # from 1 September it goes on, here to an empty folder
                r.look(t, pd.Timestamp("2027-09-01"))
            for p in (Path(t) / "experiments/resting_fwd/results", Path(t) / "lane/results"):
                p.mkdir(parents=True)
                (p / "look.txt").write_text("x")
            with self.assertRaisesRegex(AssertionError, "not before"):
                r.look(t, pd.Timestamp("2027-06-07"))
            with self.assertRaisesRegex(AssertionError, "once"):
                r.look(t, pd.Timestamp("2027-06-09"))


class Words(unittest.TestCase):
    def test_no_word_under_eighteen_weekends(self):
        for n, said in ((17, "none, 17"), (18, "PAYS")):
            sats = list(pd.date_range(SAT, periods=n, freq="7D"))
            q = pd.DataFrame(dict(s=sats, coin="SILVER", side=1, gross=np.arange(n) + 50., t=sats))
            with mock.patch.object(r, "play", lambda x, **k: (q, sats)):
                self.assertIn(said, r.report(q, sats, None).splitlines()[0])

    def test_a_change_of_the_venue(self):
        sats = list(pd.date_range(SAT, periods=20, freq="7D"))
        for first, last, said in ((5., 5., "UNDECIDED"), (6., 5., "PAYS"), (5., 6., "PAYS")):                                                    # 5 bp of gain is 0 after costs
            q = pd.DataFrame(dict(s=sats, coin="SILVER", side=1, gross=[60. + k for k in range(18)] + [first, last], t=sats))
            with mock.patch.object(r, "play", lambda x, **k: (q, sats)):
                self.assertIn(f"word (decides): {said}", r.report(q, sats, None, str(sats[18].date())).splitlines()[0])

    def test_power(self):
        e = pd.Series([0., 1., 2., 3.] * 10)
        self.assertIn("100%: PAYS 100%", r.power(e, 23, 500))
        self.assertRegex(r.power(e, 23, 4000), r" 0%: PAYS [3-7]%, LOSES (4[5-9]|5[0-5])%")


if __name__ == "__main__":
    unittest.main()
