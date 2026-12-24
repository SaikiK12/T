"""R589: the book of many minute signals. Nothing later than two days before may enter a slope, nothing later than now a signal."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_zero_fee_book as R  # noqa: E402


def made_up(days, seed=1, back=.0):
    """Five random coins; `back` is the share of each minute's move that is given back over the next minutes."""
    g = np.random.default_rng(seed)
    e = g.normal(0, 1e-3, (5, days * 1440))
    r = e.copy()
    for k in range(3, 8):
        r[:, k:] -= np.broadcast_to(back, e.shape)[:, k:] / 5 * e[:, :-k]
    c = 100 * np.exp(np.cumsum(r, 1))
    o = np.concatenate([np.full((5, 1), 100.), c[:, :-1]], 1)
    v = g.gamma(2, 1e5, c.shape)
    return dict(open=o, close=c, quote_volume=v, taker_buy_quote_volume=v * (.5 + .1 * np.sign(e)))


def books(a, days, split, burn, cost=np.full(5, 1e-6)):
    with tempfile.TemporaryDirectory() as d:
        for k, x in a.items():
            np.save(Path(d) / f"min_{k}.npy", x)
        with mock.patch.multiple(R, SPLIT=split, BURN=burn, cost=lambda: cost):
            return R.books(Path(d), days)


class Book(unittest.TestCase):
    def test_nothing_of_the_future_enters(self):
        a = made_up(44, back=.6)
        w, *_ = books(a, 44, 38, 33)
        z = {k: x.copy() for k, x in made_up(44, 2, .6).items()}
        cut = 41 * 1440 + 700
        for k in z:
            z[k][:, :cut] = a[k][:, :cut]
        y, *_ = books(z, 44, 38, 33)
        for k in w:
            self.assertGreater(np.abs(w[k][:, :cut]).sum(), 0, k)
            np.testing.assert_array_equal(w[k][:, :cut], y[k][:, :cut])
            self.assertTrue((w[k][:, cut:] != y[k][:, cut:]).any())

    def test_a_planted_return_is_found(self):
        w, one, slopes, _ = books(made_up(60, 3, back=.6), 60, 50, 33)
        for k in ("relearned", "fixed"):
            self.assertGreater((w[k] * one)[:, 50 * 1440:].mean() / one.std(), .02, k)
        n, m, *_ = books(made_up(60, 3), 60, 50, 33)
        self.assertLess(abs((n["relearned"] * m)[:, 50 * 1440:].mean() / m.std()), .02)

    def test_gain_of_the_next_minute_from_the_fill_price(self):
        a = made_up(44)
        _, one, *_ = books(a, 44, 38, 33)
        self.assertAlmostEqual(one[2, 5000], a["open"][2, 5003] / a["open"][2, 5002] - 1, 12)

    def test_enter_and_leave(self):
        c = np.array([1e-4])                                # one side costs 1 bp: enter beyond 4 bp with m = 2
        f = np.array([[3.9, 4.1, .1, 3., -.1, -4.1, -1., 5., 0.]]) * 1e-4
        self.assertEqual(R.hold(f, c, 2.)[0].tolist(), [0, 1, 1, 1, 0, -1, -1, 1, 1])

    def test_five_minutes(self):
        h = np.array([[0, 1, 0, -1, 0, 0, 0, -1, 0, 0, 0, 0, 0]], float)
        self.assertEqual(R.hold5(h)[0].tolist(), [0, 1, 1, 1, 1, 1, 0, -1, -1, -1, -1, -1, 0])

    def test_days_known(self):
        x = np.array([1., 2., 4., 8., 16.])
        self.assertEqual(R.known(x, 1).tolist(), [0, 0, 1, 2.5, 5.25])

    def test_last(self):
        self.assertEqual(R.last(np.array([[1., np.nan, 3., 4.]]), 2)[0].tolist(), [0, 1, 3, 7])

    def test_amounts_and_words(self):
        w = np.zeros((5, 2 * 1440), np.float32)
        w[0, 1440:1445] = 1
        w[1, 1445:] = -1
        one = np.full(w.shape, 1e-3)
        g, q, share = R.daily(w, one, 2, 1)
        self.assertAlmostEqual(g[0, 0], 1e-3)
        self.assertAlmostEqual(q[0, 0], .4)
        self.assertAlmostEqual(q[1, 0], .2)
        self.assertAlmostEqual(share, 1440 / 7200)
        e = np.tile([1e-3, -1e-3], 502)
        good, bad = e + 3e-4, e - 3e-4
        late = e + np.where(np.arange(1004) < 1004 - 457, 8e-4, 0)
        self.assertEqual([R.word(good, good), R.word(good, bad), R.word(bad, bad), R.word(late, late), R.word(e + R.CASH, e)],
                         ["PAYS", "UNDECIDED", "LOSES", "FADED", "UNDECIDED"])

    def test_signals_by_hand(self):
        g = np.random.default_rng(5)
        r, v = g.normal(0, 1e-3, (5, 1500)), g.gamma(2, 1e5, (5, 1500))
        r[:, -1] = .01                                      # a jump in the last minute
        b = v * g.uniform(.3, .7, v.shape)
        name, x, sd, flow5 = R.signals(100 * np.exp(np.cumsum(r, 1)), v, b)
        x, s = dict(zip(name, x[:, :, -1].astype(float))), np.sqrt((r[:, -1440:] ** 2).mean(1)) + 1e-5
        f, u = 2 * b - v, v[:, -1440:].mean(1) + 1
        a, five = np.clip(r[:, -1] / s, -6, 6), r[:, -5:].sum(1) / s / 5 ** .5
        want = {"past 1": a, "past 5": five, "past 1 beyond 2": a - 2, "bitcoin 1": np.r_[0, np.repeat(a[0], 4)], "all five 5": np.repeat(five.mean(), 5),
                "flow 5": f[:, -5:].sum(1) / u / 5 ** .5, "flow 1": f[:, -1] / u, "past 5 x volume": five * v[:, -5:].mean(1) / u / 5}
        self.assertEqual(len(name), 21)
        np.testing.assert_allclose(sd[:, -1], s, 1e-9)
        for k, y in want.items():
            np.testing.assert_allclose(x[k], y, 1e-5, err_msg=k)
        self.assertGreater(a.min(), 6 - 1e-9)

    def test_slopes_and_positions_by_hand(self):
        a = made_up(44, 6, np.where(np.arange(44 * 1440) < 34 * 1440, .2, .8))     # forecasts learned small: more than all of them comes true
        cost = np.full(5, 3e-4)
        w, one, _, slope = books(a, 44, 38, 33, cost)
        _, x, sd, _ = R.signals(a["close"], a["quote_volume"], a["taker_buy_quote_volume"])
        x, o = x.astype(float), np.log(a["open"])
        o = np.concatenate([o, np.repeat(o[:, -1:], 9, 1)], 1)
        T, unit = 44 * 1440, sd * 5 ** .5
        y = np.clip((o[:, 7:T + 7] - o[:, 2:T + 2]) / unit, -5, 5)
        def b(d):
            m = 0
            for life in (30, 90, 365):
                u = np.repeat(.5 ** ((d - 2 - np.arange(1, d - 1)) / life), 1440)
                z, q = x[:, :, 1440:(d - 1) * 1440], y[:, 1440:(d - 1) * 1440]
                s = np.einsum("kit,lit,t->kl", z, z, u, optimize=True)
                m = m + np.linalg.solve(s + .01 * np.trace(s) / 21 * np.eye(21), np.einsum("kit,it,t->k", z, q, u, optimize=True)) / 3
            return m
        np.testing.assert_allclose(slope[43], b(43), 1e-4)
        f = np.concatenate([np.einsum("kit,k->it", x[:, :, d * 1440:(d + 1) * 1440], slope[d]) for d in range(44)], 1)
        dy = lambda z: z.reshape(5, 44, 1440).sum((0, 2))
        F = np.zeros_like(f)
        for d in range(33, 44):
            u = .5 ** ((d - 2 - np.arange(d - 1)) / 90)
            k = np.clip((dy(f * y)[:d - 1] @ u) / (dy(f * f)[:d - 1] @ u), 0, 1)
            F[:, d * 1440:(d + 1) * 1440] = f[:, d * 1440:(d + 1) * 1440] * k * unit[:, d * 1440:(d + 1) * 1440]
        W = R.hold(F, cost, 2.)
        self.assertTrue(.02 < np.abs(W[:, 33 * 1440:]).mean() < .9, np.abs(W[:, 33 * 1440:]).mean())
        self.assertLess((W != w["relearned"]).mean(), 1e-4)
        self.assertEqual(np.abs(w["fixed"][:, :33 * 1440]).sum(), 0)

    def test_against_the_extreme_flow(self):
        g = np.random.default_rng(8)
        f = g.uniform(-1, 1, (1, 9 * 1440))
        f[0, 7 * 1440 + 100], f[0, 8 * 1440 + 100] = .99, -2.
        w = R.fade(f, 9)
        self.assertEqual(np.abs(w[0, :7 * 1440]).sum(), 0)
        self.assertEqual(w[0, 8 * 1440 + 100], 1)
        self.assertEqual(w[0, 7 * 1440 + 100], 0)           # .99 is under the limit of about .995
        self.assertLess(np.abs(w[0, 7 * 1440:]).mean(), .06)

    def test_limits_of_the_words(self):
        g = np.random.default_rng(1).normal(0, 1e-2, 1004)
        at = lambda t: g - g.mean() + R.CASH + t * g.std() / 1004 ** .5
        scale = R.nw(at(1) - R.CASH)
        self.assertEqual([R.word(at(t / scale), at(t / scale)) for t in (2.7, 2.9, -1.9, -2.1)], ["UNDECIDED", "PAYS", "UNDECIDED", "LOSES"])

    def test_first_trade_counts(self):
        w = np.ones((5, 1440), np.float32)
        self.assertAlmostEqual(R.daily(w, w * 0, 1, 0)[1].sum(), 1.)

    def test_costs(self):
        self.assertEqual(np.round(R.cost() * 1e4, 3).tolist()[:3], [.283, .312, .324])


if __name__ == "__main__":
    unittest.main()
