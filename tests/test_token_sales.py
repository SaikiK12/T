"""R588: answers computed by hand for the runner of the token sales."""
import importlib.util
import math
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("ts", Path(__file__).resolve().parent.parent / "scripts" / "run_token_sales.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
D, M = T.DAY, T.MONTH


def row(**k):
    r = dict(part="FLOOR", platform="Seedify", price="1", schedule="100% tge", sale_end="2025-05-01", key="x", listed="", asked="", raised="")
    r.update(k)
    return r


class Schedule(unittest.TestCase):
    def check(self, text, u, later):
        a, b = T.schedule(text)
        self.assertAlmostEqual(a, u, 6)
        self.assertEqual([x for x, _ in b], [x for x, _ in later], text)
        for (_, w), (_, v) in zip(b, later):
            self.assertAlmostEqual(w, v, 5)
        self.assertAlmostEqual(a + sum(w for _, w in b), 1.0, 5)

    def test_texts(self):
        self.check("100% unlocked", 1, [])
        self.check("100% tge", 1, [])
        self.check("20% tge, 4 months vesting", .2, [(1, .2), (2, .2), (3, .2), (4, .2)])
        self.check("17.5% tge, 2 months cliff, 3 months vesting", .175, [(3, .275), (4, .275), (5, .275)])
        self.check("50% tge, 2 months daily vesting", .5, [(1, .25), (2, .25)])
        self.check("10% tge, 1 month cliff, 2 months linear vesting", .1, [(2, .45), (3, .45)])
        self.check("40% tge, 20% monthly", .4, [(1, .2), (2, .2), (3, .2)])
        self.check("25% tge, 4 months cliff, 25% monthly", .25, [(5, .25), (6, .25), (7, .25)])
        self.check("25% tge, 15% in 5 months", .25, [(k, .15) for k in range(1, 6)])
        self.check("40% tge, then 30% monthly", .4, [(1, .3), (2, .3)])
        self.check("20% tge, 3 months cliff, rest 80%", .2, [(3, .8)])
        self.check("50% tge, rest in 1 month", .5, [(1, .5)])
        self.check("1/3 tge, 1/3 monthly", 1 / 3, [(1, 1 / 3), (2, 1 / 3)])
        self.check("4 months vesting starting TGE", .25, [(1, .25), (2, .25), (3, .25)])
        self.check("3 months vesting", 0, [(1, 1 / 3), (2, 1 / 3), (3, 1 / 3)])
        self.check("6 months cliff", 0, [(6, 1)])
        self.check("12 months cliff before full release", 0, [(12, 1)])
        self.check("100% after 1 year", 0, [(12, 1)])
        self.check("Unlocked after 12 months cliff", 0, [(12, 1)])
        self.check("75% tge, 25% after 12 months", .75, [(12, .25)])
        self.check("50% tge, 50% after 1 year", .5, [(12, .5)])
        self.check("50% tge, 50% in 3 months", .5, [(1, .5 / 3), (2, .5 / 3), (3, .5 / 3)])


class Money(unittest.TestCase):
    t0 = T.at("2025-05-03")

    def series(self, *p):
        return [(self.t0 + d * D, x) for d, x in p]

    def test_last(self):
        s = self.series((0, 1.0), (1, 2.0))
        self.assertEqual(T.last(s, self.t0 + 1.5 * D), 2.0)
        self.assertEqual(T.last(s, self.t0 + 0.5 * D), 1.0)
        self.assertIsNone(T.last(s, self.t0 - 1))
        self.assertIsNone(T.last(s, self.t0 + 9 * D))

    def test_claimed_all_free(self):
        r = row(); d = T.parts(r, self.series((0, 3.0), (0.4, 2.0), (0.6, 5.0)), "FLOOR")
        self.assertAlmostEqual(d["p"], 2.0)                      # twelve hours after the first price
        x, c = T.floor_gain(r, d, 0.0)
        self.assertEqual(c, 1)
        self.assertAlmostEqual(x, .97 * 2 - 1 - .005 - 1.21e-4 * 3.5, 9)   # two days, half a day, one day to be served

    def test_refund_when_below(self):
        r = row(); d = T.parts(r, self.series((0, 1.02), (0.4, 1.02)), "FLOOR")
        x, c = T.floor_gain(r, d, 0.9)
        self.assertEqual(c, 0)
        self.assertAlmostEqual(x, -.005 - 1.21e-4 * 3.5, 9)

    def test_cut_of_the_platform(self):
        r = row(platform="Coin Terminal"); d = T.parts(r, self.series((0, 1.3), (0.4, 1.3)), "FLOOR")
        self.assertEqual(T.floor_gain(r, d, 0.0)[1], 0)          # .75 * .97 * 1.3 = .946
        d["p"] = 1.4
        x, c = T.floor_gain(r, d, 0.0)
        self.assertEqual(c, 1)
        self.assertAlmostEqual(x, .75 * .97 * 1.4 - 1 - .005 - 1.21e-4 * 3.5, 9)

    def test_claim_fee(self):
        r = row(platform="ChainGPT Pad"); d = T.parts(r, self.series((0, 1.05), (0.4, 1.05)), "FLOOR")
        self.assertEqual(T.floor_gain(r, d, 0.0)[1], 0)          # 1.0185 less .03
        d["p"] = 2.0
        self.assertAlmostEqual(T.floor_gain(r, d, 0.0)[0], 1.94 - .03 - 1 - .005 - 1.21e-4 * 3.5, 9)

    def test_later_parts(self):
        r = row(schedule="20% tge, 2 months vesting")
        s = self.series((0, 4.0), (0.4, 4.0)) + [(self.t0 + M - D, 2.0), (self.t0 + 2 * M - D, 1.0)]
        d = T.parts(r, s, "FLOOR")
        self.assertEqual(d["later"], [(.4, 2.0), (.4, 1.0)])
        self.assertAlmostEqual(T.delta([(r, d)]), (.4 * 2 + .4 * 1) / (.8 * 4), 9)
        self.assertEqual(T.floor_gain(r, d, 0.0)[1], 0)          # .97 * 4 * .2 = .776
        x, c = T.floor_gain(r, d, 0.1)                           # .97 * 4 * .28 = 1.086
        self.assertEqual(c, 1)
        self.assertAlmostEqual(x, .97 * (.8 + .8 + .4) - 1 - .005 - 1.21e-4 * 3.5, 9)

    def test_price_and_month(self):
        r = row(price="0.5", schedule="50% tge, 1 months vesting")
        d = T.parts(r, self.series((0, 1.0), (0.4, 1.0), (27, 1.0), (30.43, 2.0), (30.45, 9.0)), "FLOOR")
        self.assertAlmostEqual(d["p"], 2.0)
        self.assertEqual(d["later"], [(.5, 4.0)])                # due 30.4375 days after the opening

    def test_dead_and_end(self):
        r = row(schedule="50% tge, 1 months vesting")
        d = T.parts(r, self.series((0, 4.0), (0.4, 4.0)), "FLOOR")
        self.assertEqual(d["later"], [(.5, 0.0)])                # no price for a month: worth nothing
        r = row(schedule="50% tge, 1 months vesting", sale_end="2026-09-15")
        t = T.at("2026-09-16")
        d = T.parts(r, [(t, 2.0), (T.END - 3600, 1.0)], "FLOOR")
        self.assertEqual((d["later"], d["marked"]), ([(.5, 1.0)], .5))

    def test_never_opened(self):
        self.assertAlmostEqual(T.floor_gain(row(), None, .5)[0], -.005 - 60 * 1.21e-4, 12)
        self.assertIsNone(T.plain_gain(row(part="PLAIN"), None))

    def test_plain(self):
        r = row(part="PLAIN", platform="CoinList"); s = self.series((0, .8), (4 / 24, .5), (0.4, 9.0))
        d = T.parts(r, s, "PLAIN")
        self.assertAlmostEqual(d["p"], .5)                       # four hours after the first price
        self.assertAlmostEqual(T.plain_gain(r, d), .485 - 1 - .005 - 1.21e-4 * (2 + 4 / 24), 9)

    def test_delta_only_in_the_money(self):
        r = row(schedule="50% tge, 1 months vesting")
        low = dict(p=.9, u=.5, later=[(.5, .9)]); high = dict(p=2.0, u=.5, later=[(.5, .5)])
        self.assertAlmostEqual(T.delta([(r, low), (r, high)]), .25, 9)
        self.assertEqual(T.delta([(r, low)]), 0.0)

    def test_reasons(self):
        d = lambda t, p=1.0: dict(t0=T.at("2025-05-01") + t * D, p=p)
        r = row(listed="2025-05-04")
        self.assertEqual([T.reason(r, x) for x in (None, d(5.9), d(6.1), d(3, 51.0), d(3, 1 / 51), d(3, 49.0), d(-15.1), d(-14.9))],
                         ["no price", "", "history starts late", "unit", "unit", "", "traded before the sale", ""])
        self.assertEqual([T.reason(row(), d(59.9)), T.reason(row(), d(60.1)), T.reason(row(part="PLAIN"), d(300))], ["", "history starts late", ""])

    def test_without_the_refund(self):
        r = row(); d = T.parts(r, self.series((0, .5), (0.4, .5)), "FLOOR")
        self.assertEqual(T.floor_gain(r, d, 0.0)[1], 0)
        x, c = T.floor_gain(r, d, 0.0, False)
        self.assertEqual(c, 1)
        self.assertAlmostEqual(x, .485 - 1 - .005 - 1.21e-4 * 3.5, 9)

    def test_words(self):
        self.assertEqual([T.word_floor(*x) for x in ((.2, .1), (.2, .101), (-.02, .0149), (-.02, .0151), (0, 0))], ["PAYS", "UNDECIDED", "NO", "UNDECIDED", "NO"])
        self.assertEqual([T.word_plain(*x) for x in ((.2, .1), (.19, .1), (-.2, .1), (-.19, .1))], ["PAYS", "UNDECIDED", "LOSES", "UNDECIDED"])

    def test_money(self):
        y1, y2 = (T.END - T.at("2025-04-01")) / (365.25 * D), 306 / 365.25          # 548 days, then April to January
        e, ee, h, he, w = T.money((.1, .05), (.2, .1), 10)
        for a, b in ((e, 5000 * .1 / y1), (ee, 5000 * .05 / y1), (h, 5000 * .2 / y2), (he, 5000 * .1 / y2)):
            self.assertAlmostEqual(a, b, 6)
        self.assertEqual(w, "CEILING ABOVE")
        self.assertEqual(T.money((.1, .051), (.2, .1), 10)[4], "UNDECIDED")
        self.assertEqual(T.money((-.01, .001), (.004, .002), 10)[4], "CEILING BELOW")   # 5000 / .8378 * .008 = 47.7
        self.assertEqual(T.money((-.01, .001), (.005, .002), 10)[4], "UNDECIDED")       # 53.7

    def test_decide(self):
        t = T.at("2025-05-03"); old = T.at("2025-02-03"); CT = "Coin Terminal"
        R = [row(open="2025-02", sale_end="2025-02-01", platform=CT), row(open="2025-05", platform=CT), row(open="2025-05", platform=CT), row(open="2025-06", part="PLAIN", platform="CoinList"), row(open="2025-05")]
        d = lambda t0, p, u, later: dict(p=p, u=u, later=later, t0=t0, when=t0 + D / 2, marked=0.0)
        z = T.decide(R, {0: d(old, 2.0, .5, [(.5, 1.0)]), 1: d(t, 3.0, .5, [(.5, 4.0)]), 2: None, 3: d(t, 2.0, 1.0, []), 4: d(t, 1.3, .5, [(.5, 1.0)])})
        self.assertAlmostEqual(z["dl"][True], .5, 9)                                     # each half learns on the other
        self.assertAlmostEqual(z["dl"][False], 2.5 / 2.15, 9)
        self.assertEqual([z["C"][k] for k in (0, 1, 2, 4)], [1, 1, 0, 0])                # .97 * 1.3 * .75 = .946: refund
        x = .75 * .97 * (1.5 + 2.0) - 1 - .005 - 1.21e-4 * 3.5
        self.assertAlmostEqual(z["G"][1], x, 9)
        self.assertAlmostEqual(z["low"][0], (x - .005 - 60 * 1.21e-4) / 2, 9)
        self.assertAlmostEqual(z["high"][0], x, 9)
        self.assertEqual((z["M"], z["P"], len(z["words"])), ([1, 2], [3], 3))

    def test_error_by_month(self):
        m, se = T.mean_se([1.0, 3.0, 2.0, 6.0], ["a", "a", "b", "b"])
        self.assertEqual(m, 3.0)
        self.assertAlmostEqual(se, math.sqrt((4 + 4) * 2 / 1) / 4, 12)  # sums of gaps: -2, +2


if __name__ == "__main__":
    unittest.main()
