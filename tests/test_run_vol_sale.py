"""R592: every formula line of scripts/run_vol_sale.py against an answer known in advance."""
import csv
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_vol_sale as M  # noqa: E402

H = M.HOUR
D = pd.Timestamp("2025-03-07")
d = int(D.value // 10 ** 6)


def trade(hours, K, cp="C", index=100., vol=80., end=7, k=0):
    ts, E = int(d + hours * H), d + (end * 24 + 8) * H
    c, p, _ = M.V.bs(index, K, (E - ts) / H / 8760, vol / 100)
    return {"coin": "SOL", "cp": cp, "K": K, "E": E, "timestamp": ts, "trade_id": f"{k}", "index_price": index, "mark_price": c if cp == "C" else p}


class Entry(unittest.TestCase):
    def test_implied_volatility_comes_back(self):
        for K in (95., 104.):
            c, p, _ = M.V.bs(100., K, .02, .63)
            self.assertAlmostEqual(M.implied(c, 100., K, .02, "C"), 63, 6)
            self.assertAlmostEqual(M.implied(p, 100., K, .02, "P"), 63, 6)
        self.assertTrue(np.isnan(M.implied(0., 100., 104., .02, "C")) and np.isnan(M.implied(99., 100., 104., .02, "C")))

    def test_first_hour_nearest_strike_last_trade(self):
        t = pd.DataFrame([trade(7.9, 100, vol=10), trade(9.2, 104, vol=70), trade(9.3, 101, vol=60), trade(9.6, 101, "P", vol=75, k=1), trade(9.7, 103, vol=20), trade(9.8, 107, vol=30), trade(9.1, 100, end=14, vol=40), trade(10.1, 100, vol=50)])
        te, E, K, iv = M.entry(t, D)
        self.assertEqual((te, E, K), (d + 10 * H, d + 176 * H, 101.))
        self.assertAlmostEqual(iv, 75, 5)

    def test_the_index_moves_inside_the_hour(self):
        t = pd.DataFrame([trade(9.1, 104, index=104., vol=70), trade(9.4, 101, index=103., vol=60), trade(9.8, 97, index=100.8, vol=50)])
        te, E, K, iv = M.entry(t, D)                          # judged on the last index, 100.8: strike 101, its own last trade
        self.assertEqual(K, 101.)
        self.assertAlmostEqual(iv, 60, 5)
        self.assertEqual(M.entry(pd.DataFrame([trade(9.1, 104, index=104.), trade(9.5, 80, index=100.), trade(11.5, 98, index=99.)]), D)[2], 104.)
        self.assertEqual(M.entry(pd.DataFrame([trade(9.1, 106, index=104.), trade(9.5, 80, index=100.), trade(11.5, 98, index=99.)]), D)[2], 98.)

    def test_window_and_distance(self):
        self.assertIsNone(M.entry(pd.DataFrame([trade(20.1, 100), trade(7.5, 100), trade(12, 106), trade(12, 94)]), D))
        self.assertEqual(M.entry(pd.DataFrame([trade(19.9, 104.9)]), D)[0], d + 20 * H)
        self.assertEqual(M.entry(pd.DataFrame([trade(8., 95.1)]), D)[0], d + 9 * H)


class Forecast(unittest.TestCase):
    def path(self, n=20000, s=.01, start=0):
        e = np.random.default_rng(1).choice([-1., 1.], n) * s
        S = 100 * np.exp(np.cumsum(e))
        S[:start] = np.nan
        return S

    def test_level_and_past_only(self):
        S = self.path(start=300)
        S[5000:5004] = np.nan
        te = M.T0 + 15000 * H
        f = M.expected(S, te)
        self.assertAlmostEqual(f, 100 * .01 * 8760 ** .5, delta=.6)
        S2 = S.copy()
        S2[15001:] *= np.exp(np.cumsum(np.random.default_rng(2).normal(0, .1, len(S) - 15001)))
        self.assertEqual(f, M.expected(S2, te))

    def test_follows_last_week(self):
        g = np.random.default_rng(3)
        v = np.exp(np.repeat(np.cumsum(g.normal(0, .25, 200)) * .5, 168)) * .01     # volatility that stays: next week looks like the last
        S = 100 * np.exp(np.cumsum(g.choice([-1., 1.], len(v)) * v))
        now = 199 * 168
        self.assertLess(abs(np.log(M.expected(S, M.T0 + now * H) / (100 * v[now - 24:now].mean() * 8760 ** .5))), .35)


    def test_formula_by_a_second_road(self):
        g = np.random.default_rng(5)
        S = 100 * np.exp(np.cumsum(g.normal(0, .01, 4000) * np.repeat(np.exp(g.normal(0, .6, 167)), 24)[:4000]))
        r2, now, X, Y = np.diff(np.log(S)) ** 2, 3000, [], []
        vol = lambda a, b: np.log(100 * (r2[a:b].mean() * 8760) ** .5)
        for h in range(721, now - 167):
            if h % 24 == 9:
                X.append([1, vol(h - 24, h), vol(h - 168, h), vol(h - 720, h)])
                Y.append(vol(h, h + 168))
        b = np.linalg.solve(np.array(X).T @ X, np.array(X).T @ Y)
        want = np.exp(b @ [1, vol(now - 24, now), vol(now - 168, now), vol(now - 720, now)] + np.var(Y - np.array(X) @ b) / 2)
        self.assertAlmostEqual(M.expected(S, M.T0 + now * H), want, 6)


class Money(unittest.TestCase):
    W = {"opt_fee": .06, "delivery": .015, "hedge_fee": .4, "S0": 100.}

    def test_costs_by_hand(self):
        self.assertAlmostEqual(M.costs(self.W, .5), 12 + 6 + 1.5 + 4)

    def test_same_numbers_as_r409(self):
        if not (ROOT / "data/klines_1h/BTCUSDT.parquet").exists():
            self.skipTest("prices are not here")
        rows = list(csv.DictReader((ROOT / "experiments/vrpsell_v2/results/weeks.csv").read_text().splitlines()))
        for coin in ("BTC", "ETH"):
            S, a, b = M.prices(coin)
            for r in [x for x in rows if x["coin"] == coin][5::60]:
                te = pd.Timestamp(r["entry_utc"]).value // 10 ** 6
                E = pd.Timestamp(r["entry_utc"][:10]).value // 10 ** 6 + 176 * H
                w = M.V.straddle(S, float(r["K"]), float(r["iv_mid"]), 0., 1, a, b, te, E, M.T0)
                gross = (w["net"] + w["opt_fee"] + w["hedge_fee"] + w["delivery"]) / w["S0"]
                self.assertAlmostEqual(1e4 * gross, 1e4 * float(r["r_0x"]), delta=3)
                self.assertAlmostEqual(w["rv"], float(r["rv"]), delta=.6)

    def test_week_row(self):
        S = np.full(50_377, 100.)
        keep = M.prices, M.FRIDAYS, M.expected
        try:
            M.prices, M.FRIDAYS, M.expected = lambda c: (S, np.array([], np.int64), np.array([])), [D], lambda S, te: 50.
            (r,), t = M.weeks("SOL", pd.DataFrame([trade(9.5, 100, vol=53)])), 166 / 8760
            c, p, d1 = M.V.bs(100., 100., t, .53)
            self.assertAlmostEqual(r["gross"], 1e4 * (c + p) / 100, 2)                # nothing moved: the whole price is kept
            q = np.array([2 * M.V.ncdf(.53 / 2 * (h / 8760) ** .5) - 1 for h in range(166, 0, -1)])
            self.assertAlmostEqual(r["cost"], 12 + 6 + .324 * (abs(q[0]) + np.abs(np.diff(q)).sum() + abs(q[-1])), 3)
            self.assertEqual((r["friday"], r["hour"], bool(r["dear"])), ("2025-03-07", 10, True))      # 3 points = 33 bp, above 22
            M.expected = lambda S, te: 51.5
            self.assertFalse(M.weeks("SOL", pd.DataFrame([trade(9.5, 100, vol=53)]))[0]["dear"])     # 1.5 points = 17 bp
        finally:
            M.prices, M.FRIDAYS, M.expected = keep


    def test_week_that_ends_away_from_the_strike(self):
        S = np.full(50_377, 100.)
        S[(d + 176 * H - M.T0) // H:] = 103.
        keep = M.prices, M.FRIDAYS, M.expected
        try:
            M.prices, M.FRIDAYS, M.expected = lambda c: (S, np.array([], np.int64), np.array([])), [D], lambda S, te: 50.
            (r,) = M.weeks("SOL", pd.DataFrame([trade(9.5, 100, vol=53)]))
            c, p, _ = M.V.bs(100., 100., 166 / 8760, .53)
            last = 2 * M.V.ncdf(.53 / 2 * (1 / 8760) ** .5) - 1
            self.assertAlmostEqual(r["gross"], 100 * (c + p - 3 + last * 3), 3)
            self.assertAlmostEqual(r["move"], .03)
        finally:
            M.prices, M.FRIDAYS, M.expected = keep


class Words(unittest.TestCase):
    def test_nw_odds_word(self):
        x = np.array([1., 2., 4., -1., 3., 0., 5., -2.])
        e, n = x - x.mean(), 8
        s = sum(e * e) + 2 * (2 / 3 * sum(e[1:] * e[:-1]) + 1 / 3 * sum(e[2:] * e[:-2]))
        self.assertAlmostEqual(M.nw(x), x.mean() / (s / n / n) ** .5)
        g = np.random.default_rng(4).normal(0, 100, 94)
        g += -.5 - g.mean()
        self.assertAlmostEqual(M.odds(g, 24.), 1, 6)                                 # half-way between -24 and +23
        self.assertEqual((M.word(g, 24.), M.word(g + 25, 24.), M.word(g - 40, 24.)), ("UNDECIDED", "PAYS", "FAIR"))
        self.assertGreater(M.odds(g + 25, 24.), 5)

    def test_book_and_old(self):
        r = [{"coin": "SOL", "friday": "b", "v": 1.}, {"coin": "XRP", "friday": "b", "v": 4.}, {"coin": "SOL", "friday": "a", "v": 9.}, {"coin": "BNB", "friday": "a", "v": 99.}]
        a, b = M.book(r, lambda z: z["v"])
        self.assertEqual((list(a), list(b)), (["a", "b"], [9., 2.5]))
        o = M.old()
        self.assertEqual((o[0]["friday"], len(o)), ("2024-12-06", 188))
        for c, want in (("BTC", 9.828 + 7.502 + 38.8 * .283 / 5), ("ETH", 11.901 + 7.495 + 39.4 * .312 / 5)):       # R409's own means over all its weeks
            self.assertAlmostEqual(np.mean([z["cost"] for z in M.old("2021") if z["coin"] == c]), want, 1)


if __name__ == "__main__":
    unittest.main()
