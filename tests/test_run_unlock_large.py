"""R1412: the list taken eight days before, the volume ratio, one gain worked out by hand, the payments, the words and the counts."""
import datetime as dt
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import record_unlock_calendar as rec  # noqa: E402
import run_unlock_large as R  # noqa: E402

T = pd.Timestamp


def row(day, perp, **k):
    return {"day": T(day), "perp": perp, "ticker": perp[:-4], "mult": 1, "tokens": 100.0, "frac": .02, "price": float("nan"), "france": True, **k}


def bars(first, closes, qv=1000.0):
    return pd.DataFrame({"close": closes, "qv": qv}, index=pd.date_range(first, periods=len(closes)), dtype=float)


class Calendar(unittest.TestCase):
    def test_each_event_comes_from_the_copy_of_eight_days_before(self):
        cal = {T("2026-11-01"): pd.DataFrame([row("2026-11-20", "AUSDT", tokens=1), row("2026-12-09", "BUSDT", tokens=1)]),
               T("2026-12-01"): pd.DataFrame([row("2026-12-08", "CUSDT", tokens=2), row("2026-12-09", "BUSDT", tokens=2)]),
               T("2026-12-02"): pd.DataFrame([row("2026-12-09", "BUSDT", tokens=3), row("2026-12-10", "DUSDT", tokens=3)])}
        e = R.listed(T("2026-12-31"), cal)
        self.assertEqual([(p, t) for p, t in zip(e.perp, e.tokens)], [("AUSDT", 1), ("BUSDT", 2), ("DUSDT", 3)])

    def test_a_stopped_recorder_stops_the_read(self):
        one = {T("2026-12-25"): pd.DataFrame([row("2027-01-05", "AUSDT")])}
        self.assertEqual(R.holes(list(one), T("2027-01-09")), [])
        self.assertEqual(R.holes(list(one), T("2027-01-11")), [T("2027-01-10"), T("2027-01-11")])
        self.assertEqual(R.holes([T("2027-01-01")], T("2027-01-08")), [T(f"2027-01-0{k}") for k in range(3, 9)])
        self.assertEqual(R.holes([], T("2027-01-02")), [])                # before: the two copies of the frozen file
        with self.assertRaises(SystemExit):
            R.listed(T("2027-01-10"), one)

    def test_fourteen_days_apart_on_one_contract_and_the_two_ends(self):
        cal = {T("2026-10-01"): pd.DataFrame([row(d, "AUSDT") for d in ("2026-11-02", "2026-11-03", "2026-11-16", "2026-11-17", "2026-12-04", "2026-12-20")])}
        self.assertEqual(list(R.listed(T("2026-12-04"), cal).day), [T("2026-11-03"), T("2026-11-17"), T("2026-12-04")])

    def test_the_recorder_adds_insiders_only_from_one_percent(self):
        def ev(day, *c):
            return {"timestamp": int(dt.datetime(2027, 1, day, 15, tzinfo=dt.timezone.utc).timestamp()), "cliffAllocations": [{"category": k, "amount": a} for k, a in c]}
        base = {"gecko_id": "x", "maxSupply": "1000", "tokenPrice": "[{'symbol': 'abc', 'price': 2.0}]"}
        x = rec.coming([{**base, "unlockEvents": str([ev(5, ("insiders", 6), ("privateSale", 4), ("airdrop", 900)), ev(6, ("insiders", 9)), ev(1, ("insiders", 50))])}], dt.date(2027, 1, 2))
        self.assertEqual(x, [{"ticker": "ABC", "day": "2027-01-05", "tokens": 10, "frac": .01, "price": 2.0}])


class Gain(unittest.TestCase):
    def setUp(self):
        d = T("2027-03-31")
        self.ev = type("E", (), row(d, "AUSDT"))()
        c = [10.0] * 30 + [8.0] + [5.0] * 6 + [4.0]                       # 22 Feb .. 31 March: D-37 to D
        self.b = {"AUSDT": bars("2027-02-22", c), "BTCUSDT": bars("2027-03-20", [100.0] * 11 + [110.0])}

    def test_ratio_by_hand(self):
        # price at D-8 (23 March) 10, 100 tokens, mean volume 1000 a day from D-37 to D-8
        self.assertAlmostEqual(R.ratio(self.ev, self.b), 1.0)
        self.b["AUSDT"].loc["2027-03-24":, "qv"] = 9e9                    # what comes after D-8 changes nothing
        self.assertAlmostEqual(R.ratio(self.ev, self.b), 1.0)
        self.b["AUSDT"].loc["2027-02-22", "qv"] = 31000.0                 # D-37 counts
        self.assertAlmostEqual(R.ratio(self.ev, self.b), 0.5)
        self.b["AUSDT"].loc["2027-03-23", "close"] = 20.0                 # the price is D-8's
        self.assertAlmostEqual(R.ratio(self.ev, self.b), 1.0)

    def test_ratio_refuses_another_coin_or_a_short_history(self):
        self.ev.price = 31.0
        self.assertTrue(np.isnan(R.ratio(self.ev, self.b)))
        self.ev.price = 29.0
        self.assertAlmostEqual(R.ratio(self.ev, self.b), 1.0)
        self.b["AUSDT"].iloc[:11, 1] = 0.0
        self.assertTrue(np.isnan(R.ratio(self.ev, self.b)))
        self.assertEqual(R.why(self.ev, self.b, float("nan")), "19 days of trades")

    def test_the_words_for_an_event_left_out(self):
        self.assertEqual([R.why(self.ev, self.b, v) for v in (.82, .81, float("nan"))], ["large", "small", "another coin under this ticker"])
        self.b["AUSDT"].loc["2027-03-23", "qv"] = 0.0
        self.assertEqual(R.why(self.ev, self.b, float("nan")), "no trade at D-8")

    def test_gain_and_payments_by_hand(self):
        # sold at 8 on 24 March, bought back at 4 on 31 March: +50%; bitcoin 100 to 110: +10%; two legs cost 0.40%
        t = pd.to_datetime(["2027-03-25 00:00", "2027-03-25 08:00", "2027-03-31 16:00", "2027-04-01 00:00"])   # the first and the last are not ours
        pay = {"AUSDT": (pd.DataFrame({"t": t, "rate": [.7, .003, .002, .9]}), {"2027-03"}), "BTCUSDT": (pd.DataFrame({"t": t, "rate": [.5, .001, .001, .5]}), {"2027-03"})}
        o = R.outcome(self.ev, self.b, pay)
        self.assertAlmostEqual(o["net"], .596)
        self.assertAlmostEqual(o["pay"], .003)                            # the seller of the coin receives 0.5%, the buyer of bitcoin pays 0.2%
        self.assertFalse(o["stopped"])
        self.assertIsNone(R.outcome(self.ev, self.b, {**pay, "AUSDT": (pay["AUSDT"][0], set())})["pay"])

    def test_a_contract_that_stops_is_closed_at_its_last_trade(self):
        self.b["AUSDT"].iloc[-1, 1] = 0.0
        o = R.outcome(self.ev, self.b, {"AUSDT": (pd.DataFrame({"t": pd.to_datetime([]), "rate": []}), set()), "BTCUSDT": (pd.DataFrame({"t": pd.to_datetime([]), "rate": []}), set())})
        self.assertAlmostEqual(o["net"], 1 - 5 / 8 + .1 - .004)
        self.assertTrue(o["stopped"])


class Words(unittest.TestCase):
    def setUp(self):
        self.x = np.array([.10, .02, .08, .04] * 5)
        self.w, self.c, self.f = np.arange(20), np.array(["A", "B", "C", "D"] * 5), np.array([True, False] * 10)

    def test_weeks_are_blocks(self):
        t, k = R.tstat([1.0, 3.0, 2.0, 2.0], [1, 1, 2, 3])
        self.assertEqual(k, 3)
        self.assertTrue(t > 1e6 or np.isinf(t))                           # the two moves of week 1 cancel
        self.assertAlmostEqual(R.tstat([1.0, 3.0], [1, 2])[0], 2.0)

    def test_words(self):
        w = lambda x, n=1, **k: R.word(x, self.w, k.get("c", self.c), k.get("f", self.f), R.LOOKS[n][1])
        self.assertEqual(w(self.x), "PAYS")
        self.assertEqual(w(-self.x), "FADED")
        self.assertEqual(w(self.x - .055), "CONTINUE")
        self.assertEqual(w(self.x - .055, 2), "UNDECIDED")
        self.assertEqual(R.word(self.x - .045, self.w, self.c, self.f, .05), "PAYS")   # t 2.1, bar 1.73
        self.assertEqual(w(self.x - .045), "CONTINUE")                    # the same against the 0.8% of look 1, bar 2.65
        self.assertEqual(w(self.x, f=np.zeros(20, bool)), "CONTINUE")     # nothing open from France
        one = np.where(self.c == "A", .3, -.01)
        self.assertEqual(R.word(one, self.w, self.c, self.f, .4), "UNDECIDED")   # one coin carries it all
        few = np.array([.05] * 9 + [.06] * 8 + [-.4, -.01, -.01]); cf = np.array(["A"] * 9 + ["B"] * 8 + ["C", "D", "E"])
        self.assertEqual(R.word(few, self.w, cf, np.ones(20, bool), .4), "UNDECIDED")   # one vote per coin is below zero

    def test_a_look_waits_for_its_count(self):
        g = pd.DataFrame({"day": pd.date_range("2026-11-03", periods=44, freq="7D")})
        self.assertIsNone(R.due(1, g.head(19), T("2027-07-01")))
        self.assertEqual(R.due(1, g, T("2027-07-01")), g.day[19])
        self.assertIsNone(R.due(2, g, T("2028-12-31")))
        self.assertEqual(R.due(2, g, T("2029-01-06")), g.day[43])
        self.assertIsNone(R.due(2, g.head(29), T("2029-01-06")))


if __name__ == "__main__":
    unittest.main()
