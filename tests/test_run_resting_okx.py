"""scripts/run_resting_okx.py on hand-made candles."""
import hashlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_resting_okx as r  # noqa: E402

BAR = r.rest.BAR
MS = lambda s: int(pd.Timestamp(s).value // 10 ** 6)                              # noqa: E731


def bars(starts, fall=()):
    """Twelve contracts at 100 with a small step each bar; on the closures of `fall` the first one trades 3% down in the third bar and comes back."""
    t = np.arange(MS("2026-06-01"), MS(starts[-1]) + 5 * 24 * r.rest.HOUR, BAR)
    rows = []
    for i in range(12):
        c = 100 + .1 * ((np.arange(len(t)) + i) % 2)
        lo = c.copy()
        if i == 0:
            for s in fall:
                lo[t == MS(s) + 2 * BAR] = 97
        rows.append(pd.DataFrame(dict(coin=f"C{i}", t=t, o=c, h=c, l=lo, c=c, v=1000., n=1)))
    return pd.concat(rows, ignore_index=True)


class Okx(unittest.TestCase):
    def test_closures_and_list(self):
        d = r.fwd.closures(r.FIRST, r.LAST)
        self.assertEqual((len(d), str(d[0][0].date()), str(d[-1][0].date())), (49, "2026-07-03", "2027-06-05"))
        u = r.universe()
        self.assertEqual((len(u), u.coin.is_unique, u.instId.str.contains("_XPERP-").all()), (51, True, True))
        self.assertTrue((u.half_bp > 0).all())
        c = r.costs(u)
        self.assertAlmostEqual(c["AAPL"], 7 + u.set_index("coin").half_bp["AAPL"])

    def test_each_contract_pays_its_own_cost(self):
        days = [(pd.Timestamp("2026-07-11"), 12), (pd.Timestamp("2026-07-18"), 12)]
        p = bars(["2026-07-11", "2026-07-18"], ["2026-07-11"])
        free, q = r.fwd.account(p, days, cost=0.)
        self.assertEqual(q.coin.tolist(), ["C0"])
        a, _ = r.account(p, days, {f"C{i}": 10. * (i + 1) for i in range(12)})
        self.assertAlmostEqual(a.iloc[0], free.iloc[0] - .3 * 10)
        self.assertEqual(a.iloc[1], 0)
        self.assertAlmostEqual(r.account(p, days, {"C0": 10.}, 2.)[0].iloc[0], free.iloc[0] - .3 * 20)

    def test_the_word(self):
        old, new = pd.date_range("2026-07-04", periods=20, freq="7D"), pd.date_range("2027-01-02", periods=20, freq="7D")
        up, down, weak = np.tile([50., 150.], 10), np.tile([-50., 30.], 10), np.tile([-90., 100.], 10)
        s = lambda a, b: pd.Series(np.r_[a, b], old.append(new))                  # noqa: E731
        self.assertEqual(r.word(s(up, up), [10]), "PAYS")
        self.assertEqual(r.word(s(up, down), [10]), "UNDECIDED, the new closures do not stand alone")
        self.assertEqual(r.word(s(up, weak), [10]), "UNDECIDED, the new closures do not stand alone")   # above zero, t 0.2
        some = np.tile([-60., 120.], 10)                                          # mean 30, deviation 92: a t of 1.5 on twenty
        self.assertAlmostEqual(r.rest.late.tstat(pd.Series(some)), 1.453, places=3)
        self.assertEqual(r.word(s(up, some), [10]), "PAYS")
        self.assertEqual(r.word(s(-up, -up), [10]), "LOSES")
        self.assertEqual(r.word(s(up, up), [12, 9]), "none, 9 contracts alive on one closure")
        self.assertEqual(r.word(s(0 * up, 0 * up), [10], 0), "none, no fill")

    def test_the_chances(self):
        a, rng = pd.Series(np.tile([60., 140.], 10)), np.random.default_rng(1)       # mean 100, deviation 41: 49 closures of it cannot fail
        self.assertEqual(r.odds(a, DAYS, 1, 1, rng, 500), (1., 0.))
        pays, loses = r.odds(a, DAYS, 1, 0, rng, 4000)
        self.assertAlmostEqual(pays, .202, delta=.02)                               # by hand: 23 coins, 14 heads or more, is a t of 1 or more
        self.assertEqual(loses, 0)
        self.assertAlmostEqual(r.odds(a, DAYS, 0, 0, rng, 4000)[1], .5, delta=.03)

    def test_pages(self):
        t0, calls = MS("2026-07-10"), []
        candle = lambda k, done="1": [str(t0 - k * BAR), "1", "3", "1", "2", "9", "8", "500", done]  # noqa: E731

        def ask(path):
            calls.append(path)
            if "GONE" in path:
                raise RuntimeError("x: code 51001 no such instrument")
            if "BUSY" in path:
                raise RuntimeError("x: code 50011 too many requests")
            k = (t0 - int(path.split("after=")[1])) // BAR + 1 if "after=" in path else 0
            return [candle(i, "0" if i == 0 else "1") for i in range(k, min(k + 300, 700))]
        b = r.okx.bars("AAPL-X", 0, ask, "&adjust=forward")
        self.assertEqual((len(b), len(calls), b[0], b[-1][1]), (699, 4, ["AAPL-X", str(t0 - BAR), "1", "3", "1", "2", "500"], str(t0 - 699 * BAR)))
        self.assertIn("&adjust=forward&after=", calls[1])
        self.assertEqual(len(r.okx.bars("AAPL-X", t0 - 10 * BAR, ask)), 10)
        self.assertIsNone(r.okx.bars("GONE-X", 0, ask))
        with self.assertRaises(RuntimeError):
            r.okx.bars("BUSY-X", 0, ask)

    def test_the_candles_and_the_copy(self):
        u = pd.DataFrame(dict(coin=["TSLA", "OLD"], instId=["TSLA-X", "OLD-X"], first=["2026-07-01"] * 2))
        days = [MS("2026-07-01") + 8 * r.rest.HOUR + k * BAR for k in range(5)]
        row = lambda i, t, usd: [i, str(t), "1", "3", "1", "2", usd]                  # noqa: E731
        api = {"TSLA-X": [row("TSLA-X", t, "500" if t != days[2] else "0") for t in days[1:][::-1]], "OLD-X": None}
        with tempfile.TemporaryDirectory() as t, mock.patch.object(r, "universe", lambda: u), mock.patch.object(r.okx, "bars", lambda i, start, ask, more: api[i]):
            with self.assertRaises(SystemExit) as e:
                r.fetch(t)
            self.assertIn("copy", str(e.exception))
            pd.DataFrame([row("TSLA-X", days[0], 7), row("TSLA-X", days[1], 7), row("OLD-X", days[0], 7)], columns=r.okx.COLS).to_csv(Path(t) / "2026-07.csv", index=False)
            p, gone = r.fetch(t)
            self.assertEqual((gone, p.coin.tolist(), p.t.tolist()), (["OLD"], ["OLD"] + ["TSLA"] * 4, [days[0], days[0], days[1], days[3], days[4]]))  # a bar without a trade is not a bar
            self.assertEqual([round(x) for x in p.v * p.c], [7, 7, 500, 500, 500])     # OKX's own candle wins over the copy
            self.assertEqual(p.iloc[0][["o", "h", "l", "c", "n"]].tolist(), [1, 3, 1, 2, 1])
            api["OLD-X"], u["first"] = [], ["2026-07-01", "2026-06-20"]
            with self.assertRaises(SystemExit) as e:
                r.fetch(t)
            self.assertIn("OLD: its first days", str(e.exception))

    def test_the_robot(self):
        seen = []

        def ask(path):
            seen.append(path)
            if "BAD" in path:
                raise RuntimeError("busy")
            return [] if "after=" in path else [[str(MS("2026-07-02")), "1", "3", "1", "2", "9", "8", "300", "1"], [str(MS("2026-07-01")), "1", "3", "1", "2", "9", "8", "500", "1"], [str(MS("2026-06-30")), "1", "3", "1", "2", "9", "8", "400", "1"]]
        with tempfile.TemporaryDirectory() as t, redirect_stdout(StringIO()) as s:
            (Path(t) / "u.csv").write_text("coin,instId,first\nA,A-X,2026-06-09\nB,BAD-X,2026-06-09\n")
            self.assertTrue(r.okx.main(Path(t) / "out", ask, Path(t) / "u.csv"))
            self.assertEqual(sorted(x.name for x in (Path(t) / "out").iterdir()), ["2026-06.csv", "2026-07.csv"])
            self.assertIn("3 candles added; no longer served: none; failed: B", s.getvalue())
            with mock.patch.object(r.okx.time, "time", lambda: MS("2026-07-10") / 1000):
                r.okx.main(Path(t) / "out", ask, Path(t) / "u.csv")
            self.assertIn("0 candles added; no longer served: none", s.getvalue())                          # nothing twice

    def test_the_look(self):
        with tempfile.TemporaryDirectory() as t:
            lane, parent = Path(t), Path(t) / "parent.txt"
            (lane / "PREREG.md").write_text("page")
            (lane / "PREREG.sha256").write_text("x  PREREG.md\n")
            day = datetime(2027, 6, 8, tzinfo=timezone.utc)
            source = lambda: (bars([str(s.date()) for s, _ in DAYS], ["2026-07-11", "2027-01-09"]), ["GONE"])  # noqa: E731
            go = lambda now: r.look(lane, now, parent, source)  # noqa: E731
            with self.assertRaises(SystemExit) as e:
                go(day)
            self.assertIn("changed", str(e.exception))
            (lane / "PREREG.sha256").write_text(hashlib.sha256(b"page").hexdigest() + "  PREREG.md\n")
            for now, why in ((datetime(2027, 6, 7, tzinfo=timezone.utc), "8 June"), (day, "R1425")):
                with self.assertRaises(SystemExit) as e:
                    go(now)
                self.assertIn(why, str(e.exception))
            parent.write_text("word")
            with mock.patch.object(r, "costs", lambda u: {f"C{i}": 10. for i in range(12)}), redirect_stdout(StringIO()) as s:
                go(day)
            self.assertIn("49 closures of 12 to 12 contracts, 2 fills", s.getvalue())
            self.assertIn("from the robot's copy: GONE", s.getvalue())
            with self.assertRaises(SystemExit) as e:
                go(day)
            self.assertIn("already", str(e.exception))
            (lane / "results/look.txt").unlink()
            parent.unlink()
            with mock.patch.object(r, "costs", lambda u: {f"C{i}": 10. for i in range(12)}), redirect_stdout(StringIO()):
                go(datetime(2027, 9, 1, tzinfo=timezone.utc))


DAYS = r.fwd.closures(r.FIRST, r.LAST)

if __name__ == "__main__":
    unittest.main()
