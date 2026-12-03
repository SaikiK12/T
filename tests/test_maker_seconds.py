import math
import unittest

import numpy as np
import pandas as pd

from scripts import run_maker_seconds as S

T0 = 1_000_000_000


def px(*pts):
    return [(T0 + int(s * 1000), p, 100.0) for s, p in pts]


class TestMakerSeconds(unittest.TestCase):
    def test_classify_buy(self):
        c = S.classify("buy", 99.9, T0, px((-10, 100.0), (3, 99.95), (12, 99.8), (40, 99.85), (301, 99.0)))
        self.assertFalse(c["stale"])
        self.assertEqual(c["through_prints"], 2)                 # 99.8 and 99.85; 99.0 is after the candle
        self.assertEqual((c["first_through_s"], c["last_through_s"]), (12.0, 40.0))
        self.assertTrue(S.kept(c, 30))
        self.assertFalse(S.kept(c, 41))

    def test_classify_sell_and_equality(self):
        c = S.classify("sell", 100.1, T0, px((1, 100.1), (2, 100.2)))
        self.assertEqual(c["through_prints"], 1)                 # a print at the limit is not through it
        self.assertEqual(c["last_through_s"], 2.0)

    def test_stale_means_not_kept(self):
        c = S.classify("buy", 99.9, T0, px((-200, 100.0), (-5, 99.7), (60, 99.8)))
        self.assertTrue(c["stale"])
        self.assertFalse(S.kept(c, 0))
        c = S.classify("buy", 99.9, T0, px((-400, 99.7), (60, 99.8)))   # older than five minutes: not counted
        self.assertFalse(c["stale"])
        self.assertTrue(S.kept(c, 5))

    def test_targets_and_curve(self):
        rows = []
        for d in range(40):
            for key in ("A", "B"):
                for side in ("buy", "sell"):
                    nm = key == "A" and side == "buy"            # A buy: filled at lat 0 only
                    for lat in (0, 5):
                        fill = (lat == 0) if nm else True
                        sav = 10.0 if fill else -100.0
                        rows.append({"key": key, "t": d, "side": side, "lat": lat, "k": 1.0, "fill": fill,
                                     "saving_bp": sav + (d % 3)})
        rows = pd.DataFrame(rows)
        tg = S.targets(rows)
        self.assertEqual(len(tg), 40)
        self.assertTrue((tg.key == "A").all() and (tg.side == "buy").all())
        cls = [S.classify("buy", 99.9, T0, px((20 if d % 2 else 2, 99.8))) for d in range(40)]
        out = S.curve(rows, tg, cls)
        self.assertEqual(out[0]["kept"], 40)
        self.assertEqual(out[5]["kept"], 20)                     # half the targets print only at 2 s
        self.assertAlmostEqual(out[0]["recovery"]["mean_bp"], 110 / 4)
        self.assertEqual(out[299]["kept"], 0)

    def test_verdict(self):
        self.assertEqual(S.verdict(0.2, 90), "INCOMPLETE")
        self.assertEqual(S.verdict(0.0, 10), "UNREADABLE")
        self.assertEqual(S.verdict(0.05, 90), "MEASURED")

    def test_split_adds_up(self):
        rows = []
        for d in range(40):
            for key, side in (("A", "buy"), ("B", "buy"), ("C", "sell"), ("E", "sell"), ("D", "sell")):
                nm = key in ("A", "B", "C", "E")
                for lat in (0, 5):
                    fill = (lat == 0) if nm else True
                    rows.append({"key": key, "t": d, "side": side, "lat": lat, "k": 1.0, "fill": fill,
                                 "saving_bp": (10.0 if fill else -100.0) + d % 2})
        rows = pd.DataFrame(rows)
        tg = S.targets(rows).sort_values(["key", "t"]).reset_index(drop=True)
        cls = []
        for key in tg.key:
            if key == "A":
                cls.append(S.classify("buy", 99.9, T0, px((-5, 99.7), (60, 99.8))))                 # stale
            elif key == "B":
                cls.append(S.classify("buy", 99.9, T0, px((60, 99.8))))                             # kept at 5 s
            elif key == "C":
                cls.append(S.classify("sell", 100.1, T0, px((2, 100.2))))                           # immediate at 5 s
            else:
                cls.append(S.classify("sell", 100.1, T0, px((2, 100.2), (3, 100.0))))              # lost at 5 s
        sp = S.split(rows, tg, cls, 5, n_boot=50)
        self.assertEqual(sp["counts"], {"kept": 40, "immediate": 40, "lost": 40, "stale": 40, "no_through_print": 0,
                                        "no_data": 0})
        for p_ in ("kept", "immediate", "lost", "stale"):
            self.assertAlmostEqual(sp[p_]["bp"], 110 / 5)
            self.assertAlmostEqual(sp[p_]["share"], 1 / 4)
        self.assertAlmostEqual(sp["stale_level_bp"]["bp"], 10.5 / 5)
        self.assertIsNone(sp["main_part"])

    def test_parts(self):
        c = S.classify("buy", 99.9, T0, px((1, 99.95)))
        self.assertEqual(S.part(c, 0), "no_through_print")
        self.assertEqual(S.part({**c, "no_data": True}, 0), "no_data")
        c = S.classify("buy", 99.9, T0, px((0.5, 99.8), (2, 99.95)))
        self.assertEqual(S.part(c, 0), "kept")
        self.assertEqual(S.part(c, 5), "lost")          # the last print before arrival is back above the limit

    def test_pager(self):
        def el(i):
            return {"uid": f"u{i}"}
        pages = [({"elements": [el(1), el(2)]}, "tok1"),       # a short page with a token does not end the window
                 ({"elements": [el(3)]}, "tok2"),
                 ({"elements": []}, "")]
        calls = []

        def fake(sym, kind, params, h):
            body, tok = pages[len(calls)]
            calls.append(params.get("continuation_token"))
            h["token"] = tok
            return body
        els, n, capped = S.page_all("X", 0, 10, get_fn=fake, pause=0)
        self.assertEqual([e["uid"] for e in els], ["u1", "u2", "u3"])
        self.assertEqual((n, capped), (3, False))
        self.assertEqual(calls, [None, "tok1", "tok2"])

        def repeat(sym, kind, params, h):
            h["token"] = "again"
            return {"elements": [el(len(params) + (1 if params.get("continuation_token") else 0))]}
        els, n, capped = S.page_all("X", 0, 10, get_fn=repeat, pause=0, max_pages=2)
        self.assertTrue(capped)

        def broken(sym, kind, params, h):
            return {"error": "rate limited"}
        with self.assertRaises(S.NoData):
            S.page_all("X", 0, 10, get_fn=broken, pause=0)


if __name__ == "__main__":
    unittest.main()
