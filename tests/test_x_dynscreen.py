"""R630 x_dynscreen_v1: known answers for the four adaptive rules and a no-lookahead check per book
(scripts/run_x_dynscreen.py). Synthetic data only."""
import math
import unittest

import numpy as np

from lab import xfund
from lab import xfund_v2 as v2
from lab import xfund_v3 as v3
from scripts import atlas_checks as ac
from scripts import run_x_dynscreen as x


class Bocpd(unittest.TestCase):
    def test_matches_atlas_recursion(self):
        rng = np.random.default_rng(3)
        y = rng.normal(0, 1.5, 12)
        R, _ = ac.bocpd(y, 1 / 30, 0.0, 1.0, 1.5)
        b = x.Bocpd(1, hazard=1 / 30, rmax=50)
        b.start(0)
        for t, v in enumerate(y):
            b.update(np.array([v]), np.array([1.5]))
            np.testing.assert_allclose(b.P[0, : t + 2], R[t, : t + 2], rtol=1e-9, atol=1e-12)

    def test_run_length_resets_at_the_break(self):
        rng = np.random.default_rng(5)
        y = np.concatenate([rng.normal(0, 1, 80), rng.normal(6, 1, 40)])
        b = x.Bocpd(1, hazard=1 / 30)
        b.start(0)
        maps = []
        for v in y:
            b.update(np.array([v]), np.array([1.0]))
            maps.append(int(np.argmax(b.P[0])))
        self.assertGreaterEqual(maps[79], 60)                  # one long run before the break
        for k in range(5, 40):                                 # after it, the run counts from the break
            self.assertLessEqual(abs(maps[79 + k] - k), 2, (k, maps[79 + k]))
        p_new, mu_run, mu_new = b.signals()
        self.assertAlmostEqual(float(p_new[0]), float(b.P[0, :7].sum()))
        self.assertGreater(mu_run[0], 5.0)                     # the posterior mean follows the new level

    def test_truncation_keeps_probability(self):
        b = x.Bocpd(2, hazard=1 / 30, rmax=20)
        b.start(0)
        b.start(1)
        rng = np.random.default_rng(1)
        for _ in range(200):
            b.update(rng.normal(0, 1, 2), np.ones(2))
        np.testing.assert_allclose(b.P.sum(axis=1), 1.0, rtol=1e-12)
        self.assertGreater(b.P[0, -1], 0.3)                    # a stable series keeps its mass on the longest run

    def test_outlier_after_a_long_run_still_updates(self):
        b = x.Bocpd(1)
        b.start(0)
        for _ in range(30):
            b.update(np.array([0.0]), np.array([1.0]))
        before = b.P.copy()
        b.update(np.array([1e3]), np.array([1.0]))               # empty run lengths must not turn into NaN
        self.assertTrue(np.all(np.isfinite(b.P)))
        self.assertAlmostEqual(float(b.P.sum()), 1.0)
        self.assertFalse(np.array_equal(b.P, before))
        self.assertAlmostEqual(float(b.P[0, 0]), 1 / 30)         # r = 0 always carries H (x_t joins the old runs)
        b.update(np.array([1e3]), np.array([1.0]))               # a second point at the new level shows the break
        self.assertGreater(float(b.signals()[0][0]), 0.5)

    def test_missing_day_and_off_series_do_not_move(self):
        b = x.Bocpd(2)
        b.start(0)
        b.update(np.array([1.0, 1.0]), np.array([1.0, 1.0]))
        before = b.P.copy()
        b.update(np.array([np.nan, 2.0]), np.array([1.0, 1.0]))
        np.testing.assert_array_equal(b.P[0], before[0])
        self.assertTrue(np.all(b.P[1] == 0) and np.isnan(b.signals()[0][1]))

    def test_robust_sigma(self):
        self.assertAlmostEqual(x.robust_sigma([1, 2, 3, 4, 100]), 1.4826)   # median 3, MAD 1
        self.assertEqual(x.robust_sigma([2, 2, 2]), x.SIG_FLOOR)


class Conformal(unittest.TestCase):
    def iid(self, gamma, T=6000, seed=11):
        rng = np.random.default_rng(seed)
        m14 = np.ones((T, 1))                                  # forecast 7 bp; outcome 7 - eps: score = eps, iid
        Y = 7.0 - rng.normal(0, 1, (T, 1))
        elig = np.ones((T, 1), bool)
        return x.aci_path(m14, Y, elig, gamma, min_n=50)

    def test_long_run_miscoverage_near_alpha(self):
        for g in (0.005, 0.05):
            Q, A, N, E = self.iid(g)
            self.assertLess(abs(np.nanmean(E) - 0.10), 0.02, g)

    def test_score_and_bounds(self):
        Q, A, N, E = self.iid(0.005, T=400)
        d = 300
        self.assertTrue(np.isfinite(Q[d]))
        self.assertGreater(Q[d], 0.5)                          # near the 90% quantile of N(0, 1), 1.28
        self.assertLess(Q[d], 2.2)
        self.assertEqual(x.aci_quantile([1, 2, 3], 0.0), math.inf)
        self.assertEqual(x.aci_quantile([1, 2, 3], 1.0), -math.inf)
        self.assertEqual(N[d], 180)                            # one coin: the scores completed in the last 180 days

    def test_sign_of_the_score(self):
        m14 = np.array([[-2.0]] * 30)                          # short side pays: forecast 14 bp to the held side
        Y = np.array([[-14.0]] * 30)                           # realized exactly: shortfall 0
        Q, A, N, E = x.aci_path(m14, Y, np.ones((30, 1), bool), 0.005, min_n=1)
        self.assertEqual(Q[20], 0.0)


class Thompson(unittest.TestCase):
    def test_tracks_a_switch_of_the_best_arm(self):
        rng = np.random.default_rng(2)
        W = 300
        means = np.where(np.arange(W)[:, None] < 150, [1.0, 0.0], [0.0, 1.0])
        N, S = np.ones(2), np.zeros(2)
        pick = []
        for w in range(W):                                     # bandit feedback: only the played arm is seen
            th = S / N + 1.0 / np.sqrt(N) * rng.standard_normal(2)
            k = int(np.argmax(th))
            pick.append(k)
            obs = np.array([k == 0, k == 1])
            r = means[w] + rng.normal(0, 1, 2)
            N, S = x.ts_step(N, S, r, obs, disc=0.95)
        pick = np.array(pick)
        self.assertGreater((pick[100:150] == 0).mean(), 0.7)
        self.assertGreater((pick[200:300] == 1).mean(), 0.7)   # it moved to the new best arm

    def test_posterior_shrinks_to_the_prior(self):
        N, S = x.ts_step(np.array([21.0]), np.array([42.0]), np.array([0.0]), np.array([False]), disc=0.95)
        self.assertAlmostEqual(float(N[0]), 0.95 * 21 + 0.05)
        self.assertAlmostEqual(float(S[0]), 0.95 * 42)

    def test_weekly_reward_needs_four_days(self):
        y = np.full((8, 1), np.nan)
        y[4:8, 0] = [1, 2, 3, 6]
        Ns, Ss = x.ts_posteriors(y, np.array([7]))
        self.assertAlmostEqual(float(Ns[0, 0]), 0.95 + 0.05 + 1)
        self.assertAlmostEqual(float(Ss[0, 0]), 3.0)
        y[4, 0] = np.nan
        Ns, Ss = x.ts_posteriors(y, np.array([7]))
        self.assertAlmostEqual(float(Ns[0, 0]), 1.0)


class SlowWindow(unittest.TestCase):
    def test_window_arithmetic(self):
        nd = 200
        f_b = np.arange(nd) * 1e-6                             # venue b pays d x 1e-6 on day d, venue a nothing
        n = np.ones(nd, int)
        close, fresh = np.full(nd, 10.0), np.ones(nd, bool)
        a = v2.Daily.build(close, fresh, np.zeros(nd), n)
        b = v2.Daily.build(close, fresh, f_b, n)
        d = 150
        for L in (14, 60, 90):
            want = np.mean(np.arange(d - L + 1, d + 1)) * 1e-6 * 1e4
            self.assertAlmostEqual(x.window_mean_bp(a, b, d, L), want, places=10)
        self.assertIsNone(x.window_mean_bp(a, b, 59, 60))      # 60 days need 60 settled days before
        u = xfund.Universe(["K"], ["a", "b"], [[a, b]], x.T0, nd, 30, 0.9, 20)
        u.corr_ok = lambda *args: True
        c = u.candidate(0, [0, 1], d, 60)
        self.assertAlmostEqual(c.spread, x.window_mean_bp(a, b, d, 60) / 1e4 * 365, places=12)
        self.assertAlmostEqual(x.TH_BP, 1.36986, places=4)    # 5%/yr in bp a day
        self.assertAlmostEqual(x.HURDLE, 4.0)                  # 56 bp round trip at 2x over 14 days


def perturbed(u, cut, seed=99):
    """A copy of universe u whose funding and prices after day `cut` are replaced by noise; freshness is kept."""
    rng = np.random.default_rng(seed)
    series = []
    for row in u.series:
        new = []
        for s in row:
            close = s.close.copy()
            close[cut + 1:] = close[cut] * np.exp(np.cumsum(rng.normal(0, 0.2, len(close) - cut - 1)))
            f = np.diff(s.cumf, prepend=0.0)
            f[cut + 1:] = rng.normal(0, 3e-3, len(f) - cut - 1)
            n = np.diff(s.cumn, prepend=0)
            n[0] = 1
            new.append(v2.Daily.build(close, s.fresh.copy(), f, n))
        series.append(new)
    return xfund.Universe(u.keys, u.names, series, u.t0, u.nd, u.corr_days, u.corr_min, u.corr_obs)


class NoLookahead(unittest.TestCase):
    def test_each_book_ignores_the_future(self):
        u = x.synthetic(nd=300, n=8, seed=4)
        cut = 230
        w = perturbed(u, cut)
        a, d0a = x.books(u, [0, 1])
        b, d0b = x.books(w, [0, 1])
        self.assertEqual(d0a, d0b)
        self.assertLess(d0a, cut - 60)
        for name in a:
            self.assertEqual(len(a[name]), len(b[name]))
            traded = 0
            for ba, bb in zip(a[name], b[name]):
                ra, ta = v3.replay(u, ba, d0a)
                rb, tb = v3.replay(w, bb, d0b)
                key = lambda t: (t["coin"], t["long"], t["short"], t["entry_day"])
                ea = sorted(key(t) for t in ta if t["entry_day"] <= cut)
                eb = sorted(key(t) for t in tb if t["entry_day"] <= cut)
                self.assertEqual(ea, eb, name)
                xa = sorted(key(t) + (t["exit_day"], t["reason"]) for t in ta if t["exit_day"] <= cut)
                xb = sorted(key(t) + (t["exit_day"], t["reason"]) for t in tb if t["exit_day"] <= cut)
                self.assertEqual(xa, xb, name)
                pa, pb = ra[ra.day < cut], rb[rb.day < cut]
                np.testing.assert_allclose(pa.gross.to_numpy(), pb.gross.to_numpy(), rtol=0, atol=1e-15)
                traded += len(ea)
            self.assertGreater(traded, 0, name)


class Money(unittest.TestCase):
    def test_net_units_by_hand(self):
        # one pair held one day: short leg receives 10 bp of funding on 1 unit; entry day pays 2 legs at 7 bp
        rows = __import__("pandas").DataFrame({"gross": [0.0010], "legs": [2.0]})
        self.assertAlmostEqual(float(v3.net(rows, 20, 0.0007).iloc[0]), (0.0010 - 0.0014) / 40)


if __name__ == "__main__":
    unittest.main()
