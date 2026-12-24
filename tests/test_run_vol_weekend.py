"""scripts/run_vol_weekend.py on tables worked out by hand."""
import hashlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_vol_weekend as R  # noqa: E402

SATS = pd.date_range("2026-10-03", periods=3, freq="7D")


def table(points, paid=None):
    """A row every five minutes; the middle steps at the times given; `paid` is the rate shown from each payment on."""
    i = pd.date_range("2026-10-02", "2026-10-21", freq="5min")
    d = pd.DataFrame({"mid": 100., "paid": 0.}, index=i)
    for when, value in points:
        d.loc[when:, "mid"] = value
    for when, value in paid or []:
        d.loc[when:pd.Timestamp(when) + pd.Timedelta(hours=8, minutes=-5), "paid"] = value
    return d


class Leg(unittest.TestCase):
    def test_bought_saturday_nine_sold_monday_nine(self):
        d = table([("2026-10-03 09:00", 50), ("2026-10-05 08:55", 55), ("2026-10-05 09:00", 60), ("2026-10-05 09:05", 99)])
        self.assertAlmostEqual(R.leg(d, SATS)[SATS[0]], .2)
        d = table([("2026-10-03 09:00", 50), ("2026-10-03 09:05", 40), ("2026-10-05 09:00", 60)])
        self.assertAlmostEqual(R.leg(d, SATS)[SATS[0]], .2)

    def test_a_halted_or_absent_contract_is_missing(self):
        self.assertTrue(R.leg(table([]), SATS).isna().all())
        self.assertTrue(R.leg(table([])[:0], SATS).isna().all())

    def test_the_buyer_pays_the_six_payments_held(self):
        inside = ["2026-10-03 16:00", "2026-10-04 00:00", "2026-10-04 08:00", "2026-10-04 16:00", "2026-10-05 00:00", "2026-10-05 08:00"]
        d = table([("2026-10-04 12:00", 110)], [(x, .001) for x in inside] + [("2026-10-03 08:00", .05), ("2026-10-05 16:00", .05)])
        self.assertAlmostEqual(R.leg(d, SATS)[SATS[0]], .094)
        self.assertAlmostEqual(R.leg(d, SATS, pay=False)[SATS[0]], .1)


class Costs(unittest.TestCase):
    books = pd.DataFrame([("2026-10-03 08:59", "BVIV", 1., 1.), ("2026-10-03 09:04", "BVIV", 40., 7.), ("2026-10-05 09:04", "BVIV", 7., 50.),
                          ("2026-10-10 09:04", "BVIV", np.nan, 7.), ("2026-10-12 10:00", "BVIV", 7., 30.), ("2026-10-17 10:01", "BVIV", 1., 1.), ("2026-10-19 09:04", "BVIV", 1., 1.), ("2026-10-03 09:01", "EVIV", 3., 3.)],
                         columns=["utc", "contract", "buy_1000_bp", "sell_1000_bp"]).assign(utc=lambda x: pd.to_datetime(x.utc))

    def test_first_book_of_the_hour_and_the_mean_for_a_missing_week(self):
        c, n = R.costs(self.books, "BVIV", SATS)
        np.testing.assert_allclose(c, [.0090, .0230, .0160])                           # 40 + 50; 200 for a book too thin, + 30; the mean
        self.assertEqual(n, 2)


class Words(unittest.TestCase):
    def setUp(self):
        z = np.tile([1., -1.], 20) / 100
        self.z, self.t = z, mock.patch.object(R, "t", lambda x: np.mean(x) / (np.std(x) / len(x) ** .5))
        self.t.start()
        self.addCleanup(self.t.stop)

    def test_long_estimate(self):
        index, short, cost = pd.Series(np.r_[np.full(50, 9.), np.tile([.05, .01], 78)]), pd.Series(self.z - .004), pd.Series(np.full(40, .009))
        m, t = R.long_estimate(index, short, cost)
        self.assertAlmostEqual(m, .03 - .004 - .009)
        self.assertAlmostEqual(t, .017 / (.02 ** 2 / 156 + .01 ** 2 / 40) ** .5)

    def test_words(self):
        x = lambda m: pd.Series(self.z + m)                                           # error .00158
        self.assertEqual(R.word(x(.01), x(.005), (.01, 2.4), 2.4), "PAYS")
        self.assertEqual(R.word(x(.01), x(.005), (.01, 2.39), 2.4), "UNDECIDED")
        self.assertEqual(R.word(x(.003), x(.001), (.01, 5), 2.4), "UNDECIDED")       # not seen on the new weeks
        self.assertEqual(R.word(x(.01), x(-.001), (.01, 5), 2.4), "UNDECIDED")
        self.assertEqual(R.word(x(.01), x(-.001), (-.01, -1), 2.4), "ABSENT")
        self.assertEqual(R.word(x(.01), x(.001), (-.01, -1), 2.4), "UNDECIDED")

    def test_dates(self):
        for last, day, _ in R.LOOKS.values():
            self.assertEqual(pd.Timestamp(last).dayofweek, 5)
            self.assertGreaterEqual(pd.Timestamp(day) - pd.Timestamp(last), pd.Timedelta(days=9))
        self.assertEqual([len(pd.date_range(R.FIRST, v[0], freq="7D")) for v in R.LOOKS.values()], [39, 78])



class Look(unittest.TestCase):
    """The whole look on made-up weeks, in a folder of its own; the real one is never called here."""

    def play(self, day, books=39, quotes=39, k=1):
        lane = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (lane / "results").mkdir()
        (lane / "inputs.json").write_text("{}")
        (lane / "PREREG.md").write_text("x")
        (lane / "PREREG.sha256").write_text(hashlib.sha256(b"x").hexdigest() + "  PREREG.md")
        sats, rng = pd.date_range(R.FIRST, periods=39, freq="7D"), np.random.default_rng(1)
        past = pd.date_range("2023-01-07", periods=195, freq="7D")
        pd.Series(rng.normal(.0263, .05, 195), past, name="gain").to_csv(lane / "results/index_weeks.csv", index_label="saturday")
        moves = rng.normal(.03, .02, 39)

        def rows(n):
            at = [s + h * R.H for s in sats[:n] for h in (-39, 9, 57)]
            return pd.DataFrame({"mid": [100 * x for m in moves[:n] for x in (1, 1.01, 1.01 * (1 + m))], "paid": 0.}, index=pd.DatetimeIndex(at))
        table = [(f"{s + h * R.H + pd.Timedelta(minutes=4):%Y-%m-%dT%H:%M:%SZ}", c, 40., 50., 99.5, 100.5) for s in sats[:books] for h in (9, 57) for c in ("BVIV", "EVIV", "mkts:BVIV")]
        text = pd.DataFrame(table, columns=["utc", "contract", "buy_1000_bp", "sell_1000_bp", "bid", "ask"]).to_csv(index=False)
        clock = mock.Mock(now=lambda tz: pd.Timestamp(day))
        contracts = {"BVIV": rows(quotes), "EVIV": rows(39)}
        index = {c: rows(39)[["mid"]] for c in ("BTC", "ETH")}
        with mock.patch.multiple(R, LANE=lane, datetime=clock, fetch=lambda last: (contracts, index)), mock.patch.object(R.subprocess, "run", lambda *a, **k: mock.Mock(stdout=text)), redirect_stdout(StringIO()):
            R.look(k)
            once = (lane / f"results/look{k}.txt").read_text()
            with self.assertRaises(AssertionError):
                R.look(k)
        return once, moves

    def test_a_full_look_is_written_once(self):
        text, moves = self.play("2027-07-05")
        self.assertTrue(text.startswith("ANSWER: PAYS; the week-end in the contract's price: LEFT"))
        self.assertIn("cost of the two crossings 90 bp, recorded on 39 of 39 weeks (BVIV), 39 of 39 weeks (EVIV)", text)
        self.assertIn("weeks left out: none", text)
        line = next(x for x in text.splitlines() if x.startswith("  after costs"))
        self.assertIn(f"{1e4 * (moves.mean() - .009):+5.0f} bp a week", line)
        line = next(x for x in text.splitlines() if x.startswith("  costs twice"))
        self.assertIn(f"{1e4 * (moves.mean() - .018):+5.0f} bp a week", line)
        index = np.r_[np.random.default_rng(1).normal(.0263, .05, 195), moves][-156:]      # what the contracts give up is nothing here
        self.assertIn(f"long estimate: {1e4 * (index.mean() - .009):+.0f} bp a week", text)
        line = next(x for x in text.splitlines() if x.startswith("  Hyperliquid"))
        self.assertIn(f"{1e4 * (.995 / 1.004 - 1 - .0018):+5.0f} bp a week", line)

    def test_a_contract_that_stops(self):
        text, _ = self.play("2027-07-05", quotes=30)
        self.assertIn("weeks left out: 2027-05-01, 2027-05-08", text)

    def test_nothing_is_shown_too_early_or_with_too_few_weeks(self):
        for why in (dict(day="2027-07-04"), dict(day="2027-07-05", books=18), dict(day="2027-07-05", quotes=18)):
            with self.assertRaises(AssertionError):
                self.play(**why)


if __name__ == "__main__":
    unittest.main()
