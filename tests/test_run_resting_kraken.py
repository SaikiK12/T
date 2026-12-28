"""scripts/run_resting_kraken.py on books and trades worked out by hand."""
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
import run_resting_kraken as r  # noqa: E402

F = pd.Timestamp("2026-08-21")                                                   # ten contracts and SPCX are older than a week
S = int(F.timestamp()) + 24 * r.H


def book(mid=100., wide=.1, a=S - r.H, b=S + 53 * r.H):
    t = np.arange(a, b + 1, 300)
    m = np.broadcast_to(mid(t) if callable(mid) else mid, t.shape).astype(float)
    return pd.DataFrame({"bid": m - wide / 2, "ask": m + wide / 2, "bid1k": m - wide, "ask1k": m + wide}, index=t)


def tape(*rows):
    """hour, price, dollars, and who crossed: by default a seller under 100, a buyer above"""
    return pd.DataFrame([(S + x[0] * r.H, x[1], x[2], 3., x[3] if len(x) > 3 else (-1 if x[1] < 100 else 1)) for x in rows], columns=["t", "price", "usd", "age", "taker"])


def run(trades=None, books=None, all=False):
    x = r.weekend(F, lambda c, a, b: (books or {}).get(c, book()), lambda c, a, b: (trades or {}).get(c, tape()))
    return x if all else ([z[:7] for z in x[0] if z[7] == "mine"], x[1])


class Kraken(unittest.TestCase):
    def test_a_purchase_and_its_exit_at_the_book_of_monday(self):
        b = book(lambda t: np.where(t >= S + 52 * r.H, 101., 100.))
        q, n = run({"TSLA": tape((5, 97.9, 400), (6, 97.5, 700))}, {"TSLA": b})
        self.assertEqual(n, 11)
        (f, c, side, bar, bare, usd, age), = q
        self.assertEqual((f, c, side, bar, usd, age), (F, "TSLA", 1, 2, 1100, 3))
        self.assertAlmostEqual(bare, 1e4 * np.log(100.9 / 100) + 200, 6)             # sold at the price of 1,000 dollars

    def test_a_thousand_dollars_must_go_past_within_one_window(self):
        self.assertEqual(run({"TSLA": tape((5, 97.9, 400), (6, 97.9, 599))})[0], [])
        self.assertEqual(run({"TSLA": tape((3, 97.9, 600), (4, 97.9, 600))})[0], [])
        self.assertEqual(run({"TSLA": tape((5, 100 * np.exp(-.0204), 5000))})[0], [])   # four bp past are not five
        self.assertEqual(len(run({"TSLA": tape((5, 100 * np.exp(-.0206), 5000))})[0]), 1)
        self.assertEqual(run({"TSLA": tape((48, 90, 5000), (-1, 90, 5000))})[0], [])

    def test_what_a_candle_would_call_filled(self):
        q, n, first = run({"TSLA": tape((1, 97.9, 200), (2, 97.9, 100), (5, 97.5, 700), (9, 97, 2000)), "NVDA": tape((1, 97, 9000, 1), (13, 97, 1500), (13, 97, 800, 1)), "AAPL": tape((5, 99, 9000))}, all=True)
        self.assertEqual([(x[1], x[3], x[5], x[7]) for x in q if x[1] == "TSLA"], [("TSLA", 3, 2000, "mine"), ("TSLA", 3, 2000, "both")])
        self.assertEqual([(x[3], x[5], x[7]) for x in q if x[1] == "NVDA"], [(1, 9000, "both"), (4, 1500, "mine")])      # somebody who buys at 97 does not meet our purchase
        self.assertEqual(sorted(first), [0, 300])

    def test_a_sale_and_one_fill_a_side(self):
        q, _ = run({"NVDA": tape((1, 103, 5000), (9, 104, 5000), (20, 96, 5000))})
        self.assertEqual([(x[2], x[3]) for x in q], [(1, 6), (-1, 1)])
        self.assertAlmostEqual(q[1][4], 200 - 1e4 * np.log(1.001), 6)

    def test_the_fair_price_follows_the_middle_contract(self):
        fall = {c: book(lambda t: np.where(t >= S + 4 * r.H - 300, 97., 100.)) for c in r.OPENED if c not in ("TSLA", "AAPL")}
        q, _ = run({"TSLA": tape((3, 98.1, 5000), (6, 99.99, 5000), (7, 100.2, 5000)), "META": tape((6, 95.5, 5000))}, fall)
        self.assertEqual([(x[1], x[2], x[3]) for x in q], [("TSLA", -1, 2)])         # at 97 for the others, Tesla at 100 is past its order: it joins the ask, 100.05; Meta's own order went down to 95.1
        self.assertAlmostEqual(q[0][4], 1e4 * np.log(100.05 / 100.1), 6)

    def test_the_order_does_not_know_the_window_it_waits_in(self):
        fall = {c: book(lambda t: np.where(t >= S + 6 * r.H, 97., 100.)) for c in r.OPENED if c != "TSLA"}
        q, _ = run({"TSLA": tape((5, 97.5, 5000), (47, 94.5, 5000))}, fall)
        self.assertEqual([(x[1], x[3]) for x in q], [("TSLA", 2)])                    # the others fall two hours after the order was placed at 98.02
        q, _ = run({"TSLA": tape((47, 94.5, 5000))}, fall)
        self.assertEqual([x[3] for x in q], [12])                                    # and nothing after Monday 00:00
        self.assertEqual(r.weekend(F, lambda *x: book(), lambda c, a, b: tape()[:0] if (a, b) == (S, S + 48 * r.H) else self.fail((a, b)))[0], [])

    def test_no_book_on_monday(self):
        b, late = book(b=S + 76 * r.H), book(103.)
        b.loc[S + 52 * r.H:S + 60 * r.H, "bid1k"] = np.nan                            # the first purse of 1,000 dollars comes back at 12:05
        b.loc[S + 60 * r.H + 300:, ["bid1k", "ask1k"]] = 103, 104
        look = lambda c, x, y: (b if c == "TSLA" else book()).loc[x:y]
        q, n, _ = r.weekend(F, look, lambda c, x, y: tape((5, 97, 5000)) if c == "TSLA" else tape())
        self.assertAlmostEqual(q[0][4], 1e4 * np.log(1.03) + 200, 6)
        (x, _), n = run({"TSLA": tape((5, 97, 5000))}, {"TSLA": b[b.index < S + 50 * r.H]}, all=True)[:2]
        self.assertEqual((n, np.isnan(x[4])), (11, True))                             # never: the fill is counted as left out

    def test_the_lines_printed(self):
        q = pd.DataFrame([(F, "TSLA", 1, 2, 107., 2000., 1., "mine"), (F, "NVDA", -1, 2, 207., 9000., 1., "mine"), (F, "NVDA", -1, 2, np.nan, 9000., 1., "mine"), (F, "AAPL", 1, 2, 1007., 9000., 1., "both")], columns="friday coin side bar bare usd age by".split())
        hours = pd.Series(1e-4, index=range(S, S + 60 * r.H, r.H))                      # 1 bp an hour, 44 hours from 08:00 on Saturday
        text, _ = r.report(q, [F, F + pd.Timedelta(days=7)], [8, 9], [2000., 150., 50., 1000.], lambda c: hours * (2 if c == "TSLA" else 1))
        self.assertIn("filled: 4; dollars that could reach them in that window: 1,000 or more for 50%, 100 or more for 75%; fills left out because no book came back on Monday: 1", text[2])
        self.assertIn("2 fills", text[1])
        self.assertIn("+19.2 bp", text[5])                                           # .15 x (300 - 88 + 44) / 2
        self.assertIn("+75.0 bp", text[6])
        self.assertIn("+22.5 bp", text[3])                                           # .15 x 300 over two week-ends
        self.assertIn("+21.4 bp", text[4])
        self.assertIn("+15.0 bp", text[7])

    def test_a_purchase_past_its_order_joins_the_bid(self):
        low = book(lambda t: np.where(t >= S + 4 * r.H - 300, 96., 100.))
        q, _ = run({"TSLA": tape((5, 95.8, 5000))}, {"TSLA": low})
        self.assertAlmostEqual(q[0][4], 1e4 * np.log(95.9 / 95.95), 6)

    def test_the_order_uses_the_picture_before_and_the_exit_the_one_after(self):
        b = book()
        b.loc[S + 4 * r.H, ["bid", "ask"]] = 50, 51                                  # taken five minutes after the order was placed
        b.loc[S + 52 * r.H - 300, ["bid1k", "ask1k"]] = 50, 51
        q, _ = run({"TSLA": tape((5, 97, 5000))}, {"TSLA": b})
        self.assertAlmostEqual(q[0][4], 1e4 * np.log(99.9 / 100) + 200, 6)
        self.assertIsNone(r.before(b, S + 100 * r.H))
        b.loc[S + 52 * r.H, "ask1k"] = np.nan
        b.loc[S + 52 * r.H + 300, "bid1k"] = 98
        self.assertEqual(r.after(b, S + 52 * r.H).bid1k, 98)

    def test_who_is_in(self):
        empty = book().iloc[:0]
        self.assertEqual(run({"TSLA": tape((5, 97, 5000))}, {"TSLA": empty}), ([], 10))
        self.assertEqual(r.weekend(pd.Timestamp("2026-02-12"), lambda *a: book(), lambda *a: tape()), ([], 0, []))
        with mock.patch.object(r, "OPENED", {"TSLA": "2026-08-14", "NVDA": "2026-08-15"}), mock.patch.object(r, "LEAST", 1):
            self.assertEqual(run()[1], 1)

    def test_the_two_readers(self):
        side = {"bestPrice": ["99", None, "98"], "slippage1k": ["98.5", "1", None]}
        with mock.patch.object(r, "get", lambda u: {"result": {"timestamp": [600, 300, 0], "data": {"bid": side, "ask": side}}}):
            d = r.books("TSLA", 0, 600)
        self.assertEqual(d.index.tolist(), [0, 600])
        self.assertEqual(d.bid1k[600], 98.5)
        self.assertTrue(np.isnan(d.bid1k[0]))
        el = lambda t: {"event": {"Execution": {"execution": {"timestamp": t, "price": "10", "quantity": "2", "makerOrder": {"timestamp": t - 4000}, "takerOrder": {"direction": "Buy" if t > 6000 else "Sell"}}}}}
        pages = [{"elements": [el(5000)], "continuationToken": "x"}, {"elements": [el(9000)]}]
        asked = []
        with mock.patch.object(r, "get", lambda u: asked.append(u) or pages[len(asked) - 1]):
            t = r.trades("TSLA", 1, 10)
        self.assertEqual(t.values.tolist(), [[5, 10, 20, 4, -1], [9, 10, 20, 4, 1]])
        self.assertIn("continuationToken=x", asked[1])
        self.assertIn("PF_TSLAXUSD", asked[0])
        self.assertEqual(r.symbol("SNDK"), "PF_SNDKUSD")

    def test_the_payments(self):
        with mock.patch.object(r, "get", lambda u: {"rates": [{"timestamp": "1970-01-01T02:00:00Z", "relativeFundingRate": 2e-5}, {"timestamp": "1970-01-01T01:00:00Z", "relativeFundingRate": 1e-5}]}):
            self.assertEqual(list(r.funding("TSLA").items()), [(3600, 1e-5), (7200, 2e-5)])

    def test_the_read_happens_once_on_the_frozen_page(self):
        days = list(pd.date_range("2026-07-24", periods=4, freq="7D"))
        gains = dict(zip(days, (100., 120., 90., 110.)))

        def source(f):
            return ([(f, "TSLA", 1, 2, gains[f], 2000., 1., "mine")], 8, [2000., 50.]) if f != days[3] else ([], 4, [])
        with tempfile.TemporaryDirectory() as t:
            lane = Path(t) / "lane"
            lane.mkdir()
            (lane / "PREREG.md").write_text("page")
            (lane / "PREREG.sha256").write_text("other  PREREG.md\n")
            with self.assertRaises(SystemExit):
                r.main("read", lane, Path(t) / "d", days, source, lambda c: pd.Series(0., index=[0]))
            (lane / "PREREG.sha256").write_text(hashlib.sha256(b"page").hexdigest() + "  PREREG.md\n")
            with redirect_stdout(StringIO()) as s:
                r.main("read", lane, Path(t) / "d", days, source, lambda c: pd.Series(0., index=[0]))
            self.assertIn("word (decides): PAYS\n3 week-ends", s.getvalue())
            self.assertIn("+14.4 bp", s.getvalue())                                  # .15 x (103.3 - 7)
            with self.assertRaises(SystemExit):
                r.main("read", lane, Path(t) / "d", days, source, lambda c: pd.Series(0., index=[0]))


if __name__ == "__main__":
    unittest.main()
