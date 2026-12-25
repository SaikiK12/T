import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_twin_fwd as R  # noqa: E402

FRIDAY = pd.Timestamp("2026-11-13")
A, S, E, X = (pd.Timestamp(x) for x in ("2026-11-14 01:00", "2026-11-15 20:00", "2026-11-15 21:00", "2026-11-16 01:00"))   # winter: New York is five hours behind


def venue(mids, buy=1., sell=2., funding=0., gone=(), drop=()):
    """Books where each contract holds its last given middle; `drop`: (contract, hour) with no sale quote; `gone`: with no record."""
    def day(folder, d):
        if folder == "markets":
            return pd.DataFrame([{"coin": c, "growthMode": "enabled", "deployerFeeScale": "1.0"} for c in mids]) if d <= "2026-11-15" else None
        out = []
        for h in pd.date_range(d, periods=24, freq="h"):
            for c, path in mids.items():
                m = [v for k, v in path.items() if k <= h]
                if m:
                    out.append({"coin": c, "hour": h, "bid": m[-1] - .5, "ask": m[-1] + .5, "buy_5000_bp": buy, "sell_5000_bp": np.nan if (c, h) in drop else sell, "gone": (c, h) in gone, "funding": funding if h >= E else 9.})
        out = pd.DataFrame(out)
        return out[~out.gone] if len(out) else None
    return mock.patch.object(R, "day", day)


class Trade(unittest.TestCase):
    def test_the_leader_is_sold_and_the_laggard_bought(self):
        """S&P +1% on Saturday while the Nasdaq stays: gap 0.63 x 99.503 bp. It gives half back, the Nasdaq gains 0.2%."""
        with venue({"SP500": {A: 10_000., S: 10_100., X: 10_050.}, "XYZ100": {A: 20_000., X: 20_040.}}, funding=1e-5):
            t = R.trade("S&P / Nasdaq", FRIDAY)
        self.assertAlmostEqual(t["gap"], .63 * 1e4 * np.log(1.01), places=6)
        self.assertAlmostEqual(t["cost_seen"], 2 * .9 + 3)
        self.assertTrue(t["traded"])
        sold = 1e4 * (1 - 10_050 * 1.0001 / (10_100 * .9998))
        bought = 1e4 * (20_040 * .9998 / (20_000 * 1.0001) - 1)
        funding = 4 * .1 * (.63 - .37)
        self.assertAlmostEqual(t["net"], .63 * sold + .37 * bought - 1.8 + funding, places=6)
        self.assertAlmostEqual(t["funding"], funding)
        self.assertAlmostEqual(t["price"], .63 * 1e4 * (50 / 10_100) + .37 * 20, places=6)

    def test_the_yen_is_quoted_the_other_way_round(self):
        """Euro and dollar-yen both up: 0.61 x 40 - (-1) x 0.39 x 40; both are sold."""
        with venue({"EUR": {A: 10_000., S: 10_040., X: 10_000.}, "JPY": {A: 15_000., S: 15_060., X: 15_000.}}, buy=0, sell=0):
            t = R.trade("euro / yen", FRIDAY)
        self.assertAlmostEqual(t["gap"], 1e4 * np.log(1.004), places=6)
        self.assertAlmostEqual(t["price"], 1e4 * (.61 * 40 / 10_040 + .39 * 60 / 15_060), places=6)
        self.assertAlmostEqual(t["net"], t["price"] - 1.8, places=6)

    def test_a_falling_leader_is_bought(self):
        with venue({"CL": {A: 10_000.}, "BRENTOIL": {A: 10_000., S: 10_100., X: 10_000.}}):
            t = R.trade("WTI / Brent", FRIDAY)
        self.assertLess(t["gap"], 0)
        self.assertAlmostEqual(t["price"], .52 * 1e4 * 100 / 10_100, places=6)

    def test_the_bar_is_twice_the_cost_seen(self):
        for size, traded in ((9.7, True), (9.5, False)):
            with venue({"CL": {A: 10_000., S: 10_000 * np.exp(size / .48 / 1e4)}, "BRENTOIL": {A: 10_000.}}):
                t = R.trade("WTI / Brent", FRIDAY)
            self.assertEqual(bool(t["traded"]), traded)
            self.assertEqual("net" in t, traded)

    def test_missing_quotes(self):
        mids = {"SP500": {A: 10_000., S: 10_100., X: 10_050.}, "XYZ100": {A: 20_000.}}
        for hole in ({"gone": {("XYZ100", A)}}, {"gone": {("XYZ100", E)}}, {"drop": {("XYZ100", E)}}):
            with venue(mids, **hole):
                self.assertIsNone(R.trade("S&P / Nasdaq", FRIDAY))
        for harmless in (("XYZ100", A), ("SP500", X)):                        # Friday needs a middle only; the leg sold on Sunday is bought back, no sale quote is needed
            with venue(mids, drop={harmless}):
                self.assertEqual(R.trade("S&P / Nasdaq", FRIDAY)["late"], 0)
        with venue(mids, drop={("XYZ100", X)}, funding=1e-5):
            t = R.trade("S&P / Nasdaq", FRIDAY)
        self.assertEqual(t["late"], 1)
        self.assertAlmostEqual(t["funding"], 5 * .1 * .26)
        with venue(mids, drop={("XYZ100", X + pd.Timedelta(hours=h)) for h in range(6)}):
            self.assertTrue(np.isnan(R.trade("S&P / Nasdaq", FRIDAY)["net"]))

    def test_new_york_clock_and_variants(self):
        with venue({"SP500": {A: 10_000., S: 10_100., E: 10_000., X: 10_050., X + pd.Timedelta(hours=4): 10_100.}, "XYZ100": {A: 20_000.}}, drop={("XYZ100", S)}):
            self.assertFalse(R.trade("S&P / Nasdaq", FRIDAY)["traded"])
            early, late = R.trade("S&P / Nasdaq", FRIDAY, decide=1), R.trade("S&P / Nasdaq", FRIDAY, decide=1, out=4)
        self.assertAlmostEqual(early["price"], -.63 * 50, places=6)
        self.assertAlmostEqual(late["price"], -.63 * 100, places=6)
        self.assertEqual(R.utc("2027-04-04 16:00"), pd.Timestamp("2027-04-04 20:00"))
        self.assertEqual(R.utc("2026-11-15 16:00"), E)


class Words(unittest.TestCase):
    def test_words(self):
        good = pd.Series([4., 6, 5, 7, 3, 5, 6, 4, 5, 5])
        self.assertEqual(R.word(good, 1), "PAYS")
        self.assertEqual(R.word(good[:9], 1), "CONTINUE")
        self.assertEqual(R.word(-good, 1), "CONTINUE")
        self.assertEqual(R.word(-good, 2), "FADED")
        self.assertEqual(R.word(good * 0, 2), "FADED")
        flat = pd.Series([30., -28] * 5)
        self.assertEqual([R.word(flat, n) for n in (1, 2, 3)], ["CONTINUE", "CONTINUE", "UNDECIDED"])
        edge = pd.Series(np.tile([-1., 1], 8)) + 1.0328 * 2.4 / 4                 # t 2.4 with 16 week-ends: above the bars of 2% (2.25) and 3.5% (1.95), under that of 1% (2.60)
        self.assertEqual([R.word(edge, n) for n in (1, 2, 3)], ["CONTINUE", "PAYS", "PAYS"])

    def test_a_week_end_is_the_mean_of_its_trades(self):
        d = pd.DataFrame({"friday": [1, 1, 1, 2, 3], "traded": [True, True, False, True, True], "net": [2., 6, 50, 5, np.nan]})
        self.assertEqual(R.weeks(d).to_dict(), {1: 4., 2: 5.})

    def test_no_look_before_its_day(self):
        for n, (count, since, _) in R.LOOKS.items():
            last = pd.date_range(R.FIRST, periods=count, freq="W-FRI")[-1]
            self.assertGreater(pd.Timestamp(since), last + pd.Timedelta(days=3))
            with self.assertRaises(SystemExit) as e:
                R.look(n, today=f"{pd.Timestamp(since) - pd.Timedelta(days=1):%Y-%m-%d}")
            self.assertIn("opens on", str(e.exception))
        self.assertEqual([x[0] for x in R.LOOKS.values()], [13, 26, 39])

    def test_a_look_needs_its_weeks_and_the_look_before(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(R, "LANE", Path(d)), mock.patch.object(R, "frozen", lambda: None):
            (Path(d) / "results").mkdir()
            with mock.patch.object(R, "day", lambda *_: None):
                for n, said, answer in ((1, None, "fetch"), (2, None, "did not say"), (2, "look 1, 13 week-ends to 2027-02-05: PAYS\nCONTINUE", "did not say"), (2, "look 1, 13 week-ends to 2027-02-05: CONTINUE", "fetch")):
                    if said:
                        (Path(d) / "results/look1.txt").write_text(said)
                    with self.assertRaises(SystemExit) as e:
                        R.look(n, today="2028-01-01")
                    self.assertIn(answer, str(e.exception))
            with mock.patch.object(R, "day", lambda _, d: None if d > "2027-02-07" else pd.DataFrame()), self.assertRaises(SystemExit) as e:
                R.look(1, today="2028-01-01")                                 # Sunday is recorded, Monday is not
            self.assertIn("fetch", str(e.exception))
            with venue({"CL": {A: 10_000.}, "BRENTOIL": {A: 10_000.}}), self.assertRaises(SystemExit) as e:
                R.look(1, today="2028-01-01")
            self.assertIn("already read", str(e.exception))
            self.assertFalse((Path(d) / "results/look2.txt").exists())


if __name__ == "__main__":
    unittest.main()
