"""scripts/run_resting_asia.py on nights worked out by hand."""
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stdout
from datetime import date
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_resting_asia as r  # noqa: E402

D = date(2026, 6, 16)                                                            # a Tuesday; all four exchanges trade on it and on Wednesday
S = int(pd.Timestamp(D).value // 10 ** 6)


def quiet(coin, start=-8 * 24, end=27, price=100.):
    return pd.DataFrame({"coin": coin, "t": [S + k * r.H for k in range(start, end)], "o": price, "h": price, "l": price, "c": price, "v": 1000., "n": 5}).set_index("t")


def market(**change):
    """Every contract flat at 100; change: {contract: {hour: (high, low, close, close kept after)}}"""
    px = {c: quiet(c) for c in r.HOME}
    for c, moves in change.items():
        for k, (h, lo, cl, after) in moves.items():
            t = S + k * r.H
            px[c].loc[t, ["h", "l", "c"]] = h, lo, cl
            px[c].loc[t + r.H:, ["o", "h", "l", "c"]] = after
    return px


class Nights(unittest.TestCase):
    def test_a_purchase_two_percent_under(self):
        q = r.fills(market(SKHX={14: (100, 97, 97.5, 99)}), [D])
        self.assertEqual(q[["coin", "side", "hour"]].values.tolist(), [["SKHX", 1, 14]])
        self.assertAlmostEqual(q.bare[0], 1e4 * np.log(.99) + 200, 6)
        self.assertAlmostEqual(q.gain[0], q.bare[0], 6)                              # the middle contract has not moved
        a = r.account(q, [D, date(2026, 6, 17)])
        self.assertAlmostEqual(a.iloc[0], .15 * (q.bare[0] - 2.8), 6)
        self.assertEqual(a.iloc[1], 0)
        self.assertAlmostEqual(r.account(q, [D], times=2, more=4).iloc[0], .15 * (q.bare[0] - 9.6), 6)

    def test_a_sale_and_the_trade_must_go_beyond(self):
        up = 100 * np.exp(.02)
        self.assertEqual(len(r.fills(market(ZHIPU={9: (up * 1.0004, 100, 100, 100)}), [D])), 0)
        q = r.fills(market(ZHIPU={9: (up * 1.0006, 100, 100, 101)}), [D])
        self.assertEqual(q[["side", "hour"]].values.tolist(), [[-1, 9]])
        self.assertAlmostEqual(q.bare[0], 200 - 1e4 * np.log(1.01), 6)

    def test_hours_are_the_home_exchange_s(self):
        for coin, first, last in (("SMSN", 11, 23), ("KIOXIA", 15, 22), ("MINIMAX", 8, 24), ("GIGADEV", 7, 24)):
            for k, n in ((first - 1, 0), (first, 1), (last, 1), (last + 1, 0)):
                px = market()
                px[coin].loc[S + k * r.H, "l"] = 90
                self.assertEqual(len(r.fills(px, [D])), n, (coin, k))

    def test_exit_is_the_last_trade_before_the_clock(self):
        for coin, x in (("SMSN", 25), ("KIOXIA", 25), ("MINIMAX", 27), ("GIGADEV", 27)):
            px = market()
            px[coin].loc[S + 16 * r.H, "l"] = 90
            px[coin].loc[S + (x - 1) * r.H, "c"] = 104
            px[coin].loc[S + x * r.H, "c"] = 50
            self.assertAlmostEqual(r.fills(px, [D]).bare[0], 1e4 * np.log(1.04) + 200, 6)

    def test_the_fair_price_follows_the_middle_contract(self):
        px = market()
        for c in px:
            if c != "HYUNDAI":
                px[c].loc[S + 13 * r.H:, ["o", "h", "l", "c"]] = 97                  # everyone falls 3% but Hyundai: at two hours Hyundai is dear, the others are not cheap
        px["HYUNDAI"].loc[S + 14 * r.H, "h"] = 100.06
        q = r.fills(px, [D])
        self.assertEqual(sorted(q[q.hour > 13].coin.unique()), ["HYUNDAI"])
        s = q[(q.coin == "HYUNDAI")].iloc[0]
        self.assertEqual((s.side, s.hour), (-1, 14))                                 # price already past the order: sold at the last trade, when a trade goes 5 bp beyond it
        self.assertAlmostEqual(s.bare, 0, 6)

    def test_each_contract_counts_from_its_own_close(self):
        px = market()
        for c in px:
            if r.HOME[c] != "KRX":
                px[c].loc[S + 9 * r.H:, ["o", "h", "l", "c"]] = 95                   # Tokyo, Hong Kong and Shanghai fall 5% before Seoul closes
        w = r.night(px, D)
        self.assertAlmostEqual(r.middle(w, 11, 15), 0, 6)                            # nothing since Seoul's close
        self.assertAlmostEqual(r.middle(w, 8, 15), 1e4 * np.log(.95), 6)
        px = market(SKHX={11: (100, 100, 98.5, 98.5)})                               # its first hour alone
        self.assertAlmostEqual(r.night(px, D)["SKHX"][3][11], 1e4 * np.log(.985), 6)

    def test_the_order_knows_only_the_hour_before(self):
        px = market()
        for c in px:
            if c != "SMSN":
                px[c].loc[S + 14 * r.H:, "c"] = 97                                   # the others fall in the very hour when Samsung is touched at 98
        px["SMSN"].loc[S + 14 * r.H, "l"] = 97.9
        px["SMSN"].loc[S + 15 * r.H:, "c"] = 97
        q = r.fills({c: g.assign(h=100.) for c, g in px.items()}, [D])
        x = q[(q.coin == "SMSN") & (q.side > 0)].iloc[0]
        self.assertEqual(x.hour, 14)
        self.assertAlmostEqual(x.bare, 1e4 * np.log(.97) + 200, 6)
        self.assertAlmostEqual(x.gain, x.bare, 6)                                    # hedged from the end of the hour of the fill: the others' fall came before it

    def test_one_fill_a_side_and_the_word(self):
        q = r.fills(market(SKHX={14: (100, 97, 97.5, 100), 18: (100, 96, 97.5, 100)}), [D])
        self.assertEqual(len(q), 1)
        flat = pd.concat([g.reset_index() for g in market(SKHX={14: (100, 97, 97.5, 100)}).values()])
        text, a = r.report(flat, [D, date(2026, 6, 17), date(2026, 6, 18)])
        self.assertGreater(a.mean(), 0)
        self.assertEqual(text[0], "word (decides): UNDECIDED")

    def test_nothing_after_the_span_is_kept(self):
        import json as j
        got = [{"t": 1000 * 3600 * k, "o": "1", "h": "1", "l": "1", "c": "1", "v": "1", "n": 1} for k in range(6)]
        with unittest.mock.patch.object(r.urllib.request, "urlopen", lambda *a, **k: StringIO(j.dumps(got))), unittest.mock.patch.object(r.time, "sleep", lambda x: None):
            p = r.fetch("1970-01-01T01:00", "1970-01-01T04:00")
        self.assertEqual(sorted(p.t.unique()), [3_600_000, 7_200_000, 10_800_000])

    def test_small_hours_do_not_fill(self):
        px = market(SKHX={14: (100, 97, 97.5, 99)})
        px["SKHX"].loc[S + 14 * r.H, "v"] = 30                                       # 2,925 dollars
        self.assertEqual(len(r.fills(px, [D])), 0)

    def test_who_is_in(self):
        px = market()
        px["SKHX"] = quiet("SKHX", -6 * 24)                                          # six days old
        px["SMSN"].loc[S + 10 * r.H, "n"] = 0                                        # no trade in the hour before the close
        w = r.night(px, D)
        self.assertEqual(set(w), set(r.HOME) - {"SKHX", "SMSN"})
        with unittest.mock.patch.object(r.clock, "trading_day", lambda e, d: not (e in ("HKEX", "SSE") and d.day == 17)):   # shut the next day: not a night
            self.assertEqual({r.HOME[c] for c in r.night(market(), D)}, {"KRX", "TSE"})

    def test_the_read_happens_once_on_the_frozen_page(self):
        import hashlib
        with tempfile.TemporaryDirectory() as t:
            lane, days = Path(t) / "lane", pd.date_range("2026-08-24", "2026-11-10T03:00", freq="h")
            lane.mkdir()
            (lane / "PREREG.md").write_text("page")
            (lane / "PREREG.sha256").write_text("other  PREREG.md\n")
            rng, asked = np.random.default_rng(1), []

            def get(a, b):
                asked.append((a, b))
                out = []
                for c in r.HOME:
                    x = 100 * np.exp(np.cumsum(rng.normal(0, .008, len(days))))
                    out.append(pd.DataFrame({"coin": c, "t": days.as_unit("ms").asi8, "o": x, "h": x * 1.01, "l": x * .99, "c": x, "v": 1000., "n": 5}))
                return pd.concat(out)
            with self.assertRaises(SystemExit):
                r.main("read", lane, Path(t) / "data", get)
            self.assertEqual(asked, [])
            (lane / "PREREG.sha256").write_text(hashlib.sha256(b"page").hexdigest() + "  PREREG.md\n")
            for short in (lambda *x: get(*x).query("coin != 'KIOXIA'"), lambda *x: get(*x)[lambda p: (p.coin != "KIOXIA") | (p.t != days[0].value // 10 ** 6)]):
                with self.assertRaises(SystemExit) as e:
                    r.main("read", lane, Path(t) / "data", short)
                self.assertIn("KIOXIA", str(e.exception))
                self.assertFalse((Path(t) / "data/read.parquet").exists() or (lane / "results").exists())
            asked.clear()
            with redirect_stdout(StringIO()) as s:
                r.main("read", lane, Path(t) / "data", get)
            self.assertIn("41 nights", s.getvalue())
            self.assertIn("no middle contract", s.getvalue())
            self.assertEqual(asked, [("2026-08-24", "2026-11-10T04:00")])
            with self.assertRaises(SystemExit):
                r.main("read", lane, Path(t) / "data", get)


if __name__ == "__main__":
    unittest.main()
