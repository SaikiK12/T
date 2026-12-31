"""R1445: hand-worked orders."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "scripts")]
import run_announced_orders as ann  # noqa: E402

M, D0 = 60000, int(pd.Timestamp("2026-07-02").value // 10 ** 6)
DAILY = pd.DataFrame({"sym": ["AA", "AA", "BB"], "t": [D0 - ann.DAY, D0, D0 - ann.DAY], "close": [2., 50., 10.], "usd": [1440e4, 1., 1440e4]})      # ten thousand dollars a minute the day before


def order(i=0, start=D0 + 30000, sym="AA", size=9000., minutes=60, end=np.nan, buy=True, who=1):
    return dict(who=who, id=i, start=start, coin=sym, sym=sym, size=size, minutes=minutes, end=end, buy=buy, how="finished", reduce=False)


def pick(*o, **k): return ann.pick(pd.DataFrame(list(o)), DAILY, {"AA": 1, "BB": 2}, **k)


class Pick(unittest.TestCase):
    def test_the_size_is_the_day_before_and_the_bar_is_three_percent(self):
        self.assertAlmostEqual(ann.share(pd.DataFrame([order()]), DAILY)[0], .03); self.assertEqual(len(pick(order(), order(1, size=8999.), order(2, sym="BB", size=1800.), order(3, sym="CC"))), 2)

    def test_length_and_days(self):
        self.assertEqual(list(pick(*[order(i, minutes=m, size=1e6) for i, m in enumerate((14, 15, 240, 241))]).id), [1, 2]); late = int(pd.Timestamp("2026-09-30 23:30").value // 10 ** 6)
        self.assertEqual(len(ann.pick(pd.DataFrame([order(start=late, size=1e9)]), DAILY[:1].assign(t=late // ann.DAY * ann.DAY - ann.DAY), {"AA": 1})), 0); old = DAILY[:1].assign(t=D0 - 2 * ann.DAY)
        self.assertEqual([len(ann.pick(pd.DataFrame([order(start=D0 - 1, size=1e9)]), old, {"AA": 1}, first=f)) for f in ("2026-07-02", "2026-07-01")], [0, 1])

    def test_first_full_minute_after_the_news_and_after_the_end(self):
        o = pick(order(), order(1, end=D0 + 30000 + 10 * M), order(2, end=D0 + 40000), order(3, end=D0 + 999 * M)); self.assertEqual([((a - D0) // M, (b - D0) // M) for a, b in zip(o.n, o.e)], [(1, 61), (1, 11), (1, 61)])


class Play(unittest.TestCase):
    def play(self, o, px, cost=5.):
        """px: symbol -> function of the minute since D0 giving an average price or None."""
        def minutes(z): return {D0 + k * M: (px[z.sym](k) * 7, 7.) for k in range(400) if px[z.sym](k) is not None}
        return ann.play(o, minutes, {"AA": cost, "BB": 1.})

    def test_a_purchase_and_a_sale(self):
        r, _ = self.play(pick(order(), order(1, sym="BB", buy=False)), {"AA": lambda k: 100. + k / 60, "BB": lambda k: 100. + k / 60}); g = 1e4 * ((100 + 61 / 60) / (100 + 1 / 60) - 1)
        np.testing.assert_allclose(r.bp, [g - 5, -g - 2]); self.assertEqual(list(r.held), [60, 60])

    def test_one_a_coin_and_four_at_once(self):
        f = {"AA": lambda k: 100., "BB": lambda k: 100.}; r, _ = self.play(pick(order(), order(1, start=D0 + 31 * M), order(2, start=D0 + 62 * M)), f); self.assertEqual(len(r), 2)
        o = pd.concat([pick(order(i)).assign(sym=s) for i, s in enumerate("PQRST")]); r, _ = ann.play(o, lambda z: {z.n: (1., 1.), z.e: (1., 1.)}, dict.fromkeys("PQRST", 9.)); self.assertEqual(len(r), 4)

    def test_no_trade_to_enter_and_no_buyer_to_leave(self):
        r, m = self.play(pick(order()), {"AA": lambda k: 100. if k > 5 else None}); self.assertEqual((len(r), m), (0, 1)); r, m = self.play(pick(order()), {"AA": lambda k: 100. if k == 5 or k == 120 else None}); self.assertEqual((list(r.bp), m), ([-5.], 0))
        r, _ = self.play(pick(order()), {"AA": lambda k: 100. if k < 9 or k > 120 else None}); self.assertEqual(list(r.bp), [-10005.])


class Windows(unittest.TestCase):
    def test_every_needed_minute_is_in_a_window(self):
        p = pick(*[order(i, start=D0 + s * M, size=1e6, minutes=m) for i, (s, m) in enumerate(((0, 60), (100, 60), (700, 240), (1100, 15)))]); w = ann.windows(p); self.assertEqual([(a - D0) // M for _, a in w], [1, 701])
        inside = lambda m: any(a <= m < a + 500 * M for _, a in w)  # noqa: E731
        self.assertTrue(all(inside(m) for n, e in zip(p.n, p.e) for m in (n, n + 10 * M, e, e + 59 * M)))

        q = pick(order(minutes=15, size=1e6), order(1, start=D0 + 494 * M, minutes=15, size=1e6)); w = ann.windows(q); self.assertTrue(all(any(a <= m < a + 500 * M for _, a in w) for n in q.n for m in range(n, n + 11 * M, M)))

    def test_the_files_of_a_coin_are_read_together(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ann, "DATA", Path(d)), mock.patch.object(ann, "CACHE", {}):
            (Path(d) / "lighter").mkdir(); [(Path(d) / "lighter" / f).write_text(json.dumps(r)) for f, r in (("AA_1.json", [[5, "10", "2"]]), ("AA_2.json", [[6, 1, 1]]), ("AAA_1.json", [[7, 1, 1]]))]
            self.assertEqual(ann.candles(mock.Mock(sym="AA")), {5: (10., 2.), 6: (1., 1.)})


class Prices(unittest.TestCase):
    def test_an_error_is_not_an_empty_window(self):
        import io
        answers = [b'{"code":21602,"message":"no"}', b'{"code":200,"c":[{"t":1,"V":2,"v":3}]}']
        with mock.patch.object(ann.time, "sleep"), mock.patch.object(ann.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(answers.pop(0))): self.assertEqual(ann.get("x"), [{"t": 1, "V": 2, "v": 3}])

    def test_no_read_while_a_window_is_absent(self):
        import json, tempfile, hashlib
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); (d / "PREREG.md").write_text("x"); (d / "PREREG.sha256").write_text(hashlib.sha256(b"x").hexdigest() + "  PREREG.md\n"); (d / "inputs.json").write_text("{}"); (d / "results").mkdir(); (d / "lighter").mkdir()
            o = pd.DataFrame([order(size=1e6)])
            with mock.patch.object(ann, "LANE", d), mock.patch.object(ann, "DATA", d), mock.patch.object(ann, "load", lambda: (o, DAILY, {"AA": 1}, {"AA": 3.})), mock.patch.object(ann, "CACHE", {}):
                with self.assertRaisesRegex(SystemExit, "1 windows"): ann.read()
                (d / "lighter" / f"AA_{D0 + M}.json").write_text(json.dumps([[D0 + k * M, 100., 1.] for k in range(1, 130)])); self.assertIn("0 of 1 windows of prices without a trade", ann.read()); self.assertTrue((d / "results/read.txt").exists())
                with self.assertRaisesRegex(SystemExit, "already"): ann.read()


class Word(unittest.TestCase):
    def test_a_day_without_an_order_counts(self):
        g = ann.daily_gain(pd.DataFrame({"day": ["2026-07-01", "2026-07-01", "2026-09-30"], "bp": [10., 20., -30.]})); self.assertEqual((len(g), g.iloc[0], g.iloc[-1], g.iloc[5]), (92, 3., -3., 0.))

    def test_words(self):
        a = pd.Series(np.tile([3., -1.], 46)); self.assertGreater(ann.t(a), 2); self.assertEqual(ann.word(a), "PAYS"); b = a.copy(); b.iloc[-30:] -= 1.01; self.assertGreater(ann.t(b), 2 - 1e-9 if ann.t(b) > 2 else 0); self.assertEqual(ann.word(pd.concat([a + 2, a.iloc[:30] - 1.5])), "UNDECIDED")
        self.assertEqual([ann.word(x) for x in (a - .9, a - 1.1, a - 3, a - .5)], ["UNDECIDED", "GONE", "LOSES", "PAYS"]); self.assertTrue(2 < ann.t(a - .5) < 3)


class Read(unittest.TestCase):
    def test_the_whole_report(self):
        o = pd.DataFrame([order(i, start=D0 + i * 300 * M, who=int(i == 3)) for i in range(4)]); d = pd.concat([DAILY, DAILY.assign(t=DAILY.t + ann.DAY, usd=1440e4, close=2.)]).drop_duplicates(["sym", "t"], keep="last")
        px = lambda z: {k: (100. + (k - z.n) / M * .01, 1.) for k in range(z.n, z.e + 61 * M, M)}  # noqa: E731
        with mock.patch.object(ann, "load", lambda: (o, d, {"AA": 1}, {"AA": 0.})), mock.patch.object(ann, "candles", px): s, r = ann.report()
        self.assertEqual(len(r), 4); np.testing.assert_allclose(r.bp, 58.); self.assertIn("costs twice: 4 orders, +56.0 bp", s); self.assertIn("ten bp more a round trip: 4 orders, +48.0", s); self.assertIn("without the account that sent the most: 1 orders", s); self.assertIn("entry five minutes later: 4 orders, +53.0 bp", s); self.assertIn("mirror, not a rule): 4 orders, -62.0", s); self.assertTrue(s.startswith("WORD: "))


if __name__ == "__main__":
    unittest.main()
