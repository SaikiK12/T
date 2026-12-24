"""Known-answer tests for lab/dyn2.py (DYN2 execution engine) and lab/dyn2pol.py (policies), synthetic data only."""
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import dyn2  # noqa: E402
from lab import dyn2pol as pol  # noqa: E402
from lab import revdyn as rd  # noqa: E402
from lab import revtop_clone as rc  # noqa: E402

E = rd.EXPERTS
NE = len(dyn2.NONCASH)


def synthetic(n_weeks=6, seed=1):
    """Signals, held positions (clone_leg's lag), returns, funding, week index and R933-style weekly G."""
    rng = np.random.default_rng(seed)
    nh = n_weeks * 168
    sig = rng.choice([-1.0, 0.0, 1.0], size=(nh, 2, NE))
    sig = np.where(rng.random((nh, 2, NE)) < 0.9, np.nan, sig)                 # flips at random hours
    sig[0] = 1.0
    for a in range(2):
        for e in range(NE):
            sig[:, a, e] = pd.Series(sig[:, a, e]).ffill().values
    P = np.zeros_like(sig)
    P[2:] = sig[:-2]
    ret = rng.normal(0, 0.004, size=(nh, 2))
    fund = rng.normal(1e-5, 1e-5, size=(nh, 2))
    wk = np.repeat(np.arange(n_weeks), 168)
    G = {c: np.zeros((n_weeks, len(E))) for c in (1, 2, 3)}
    Gc = {c: np.zeros((n_weeks, len(E))) for c in (1, 2, 3)}
    for c in (1, 2, 3):
        for e in range(NE):
            for a in range(2):
                net, _, cost, _ = rc.clone_leg(sig[:, a, e], ret[:, a], fund[:, a], rc.COST_BP * c, delay=1)
                G[c][:, e] += np.bincount(wk, weights=net, minlength=n_weeks) / 2
                Gc[c][:, e] += np.bincount(wk, weights=cost, minlength=n_weeks) / 2
        G[c][:, rd.CASH] = rd.CASH_BP_DAY * 1e-4 * 7
    return sig, P, ret, fund, wk, G, Gc


class TestDyn2(unittest.TestCase):
    def test_positions_match_clone_leg(self):
        sig, P, ret, fund, wk, G, Gc = synthetic()
        X = P[:, :, 3]
        net, gross, cost, f = rc.clone_leg(sig[:, 0, 3], ret[:, 0], fund[:, 0], 4.5, delay=1)
        self.assertTrue(np.allclose(gross, X[:, 0] * ret[:, 0], rtol=0, atol=1e-18))

    def test_net_costs_le_raw_costs(self):
        sig, P, ret, fund, wk, G, Gc = synthetic(n_weeks=8)
        rng = np.random.default_rng(7)
        W = rng.dirichlet(np.ones(len(E)) * 0.5, size=8)
        W[0] = np.nan                                                              # burn-in week holds CASH
        for c in (1, 2, 3):
            r_raw, own, sw = dyn2.raw_book(W, G[c], Gc[c], c)
            comp, X = dyn2.net_book(W, P, ret, fund, wk, cost_mult=c)
            net_cost = dyn2.weekly(comp["cost"], wk, 8)
            self.assertTrue((net_cost <= own + sw + 1e-15).all())
            self.assertGreater(float((own + sw - net_cost).sum()), 0.0)          # offsetting experts net out
            # gross price pnl and funding are linear in W: identical in NET and RAW
            Wc = dyn2.clean_weights(W)
            g_raw = (Wc * (G[c] + Gc[c])).sum(axis=1) - Wc[:, rd.CASH] * G[c][:, rd.CASH]
            g_net = dyn2.weekly(comp["gross"] + comp["funding"], wk, 8)
            self.assertTrue(np.allclose(g_net, g_raw, rtol=0, atol=1e-14))
        # one expert at weight 1 throughout: nothing to net, both accountings charge the same cost
        W1 = np.zeros((8, len(E)))
        W1[:, E.index("TSMOM_7d")] = 1.0
        r_raw, own, sw = dyn2.raw_book(W1, G[1], Gc[1], 1)
        comp, _ = dyn2.net_book(W1, P, ret, fund, wk, cost_mult=1)
        net_cost = dyn2.weekly(comp["cost"], wk, 8)
        self.assertTrue(np.allclose(net_cost[1:], own[1:], rtol=0, atol=1e-15))
        # week 0: RAW charges the switch from CASH (4.5 bp x 1) and the expert's first fill; NET only the fill
        self.assertAlmostEqual(sw[0], 4.5e-4, places=15)

    def test_raw_reproduces_r933_hand_case(self):
        G = np.zeros((3, len(E)))
        G[:, E.index("TSMOM_1d")] = 0.01
        G[:, E.index("BETA_LONG")] = -0.02
        G[:, rd.CASH] = 0.0001
        Gc = np.zeros((3, len(E)))
        Gc[:, E.index("TSMOM_1d")] = 0.002
        Gc[:, E.index("BETA_LONG")] = 0.001
        W = np.zeros((3, len(E)))
        W[0] = np.nan
        W[1, E.index("TSMOM_1d")] = 0.5
        W[1, rd.CASH] = 0.5
        W[2, E.index("BETA_LONG")] = 1.0
        r, own, sw = dyn2.raw_book(W, G, Gc, 2)
        # hand: r0 = cash 0.0001; r1 = 0.5 x 0.01 + 0.5 x 0.0001 - 2 x 4.5e-4 x 0.5; r2 = -0.02 - 9e-4 x (0.5 + 1)
        self.assertTrue(np.allclose(r, [0.0001, 0.00505 - 0.00045, -0.02 - 0.00135], rtol=0, atol=1e-16))
        self.assertTrue(np.allclose(sw, [0.0, 0.00045, 0.00135], rtol=0, atol=1e-16))
        self.assertTrue(np.allclose(own, [0.0, 0.001, 0.001], rtol=0, atol=1e-16))

    def test_cash_accrual(self):
        sig, P, ret, fund, wk, G, Gc = synthetic(n_weeks=2)
        Wcash = pol.policy_weights("CASH", G[1], G[1])
        comp, X = dyn2.net_book(Wcash, P, ret, fund, wk)
        self.assertTrue((X == 0).all())
        wkly = dyn2.weekly(comp["net"], wk, 2)
        self.assertTrue(np.allclose(wkly, 1.13e-4 * 7, rtol=1e-12, atol=0))     # = R933's CASH week
        r, _, _ = dyn2.raw_book(Wcash, G[1], Gc[1], 1)
        self.assertTrue(np.allclose(wkly, r, rtol=1e-12, atol=0))
        # half in BETA_LONG (|X| = 0.5 per leg): idle 0.5 earns half the cash rate every hour
        Wh = np.zeros((2, len(E)))
        Wh[:, E.index("BETA_LONG")] = 0.5
        Wh[:, rd.CASH] = 0.5
        P1 = P.copy()
        P1[:, :, E.index("BETA_LONG")] = 1.0
        comp, X = dyn2.net_book(Wh, P1, ret, fund, wk)
        self.assertTrue(np.allclose(comp["cash"], 0.5 * 1.13e-4 / 24, rtol=0, atol=1e-20))
        # lag_h = 1: the first hour of week 1 keeps week 0's row
        W2 = np.zeros((2, len(E)))
        W2[0, rd.CASH] = 1.0
        W2[1, E.index("BETA_LONG")] = 1.0
        hiw = np.tile(np.arange(168), 2)
        Wx = dyn2.expand_weights(W2, wk, hiw, lag_h=1)
        self.assertEqual(Wx[168, rd.CASH], 1.0)
        self.assertEqual(Wx[169, E.index("BETA_LONG")], 1.0)

    def _beta_book(self, a, n_days=40):
        nh = n_days * 24
        opens = 1612224000 + np.arange(nh) * 3600                              # 2021-02-02 00:00Z, a day start
        P = np.zeros((nh, 2, NE))
        P[:, :, E.index("BETA_LONG")] = 1.0
        ret = np.zeros((nh, 2))
        ret[::24] = a * (-1.0) ** np.arange(n_days)[:, None]                  # day d returns (-1)^d a, both legs
        W = np.zeros((n_days // 7 + 1, len(E)))
        W[:, E.index("BETA_LONG")] = 1.0
        wk = (np.arange(nh) // 168).astype(int)
        return W, P, ret, np.zeros((nh, 2)), wk, opens

    def test_vol_target_scaling(self):
        a = 0.02
        W, P, ret, fund, wk, opens = self._beta_book(a)
        comp, y, xstar, s = dyn2.exec_book(W, P, ret, fund, wk, opens, band=False)
        want = 0.20 / math.sqrt(365 * a * a)                                   # 0.5233: EWMA of a^2 is a^2 exactly
        self.assertTrue(np.allclose(s[24:], want, rtol=1e-12, atol=0))
        self.assertTrue((s[:24] == 1.0).all())                                 # no complete day yet
        self.assertTrue(np.allclose(y[24:], want, rtol=1e-12, atol=0))
        # a quiet book is levered up to the 1x-per-leg cap, never beyond
        W, P, ret, fund, wk, opens = self._beta_book(0.001)
        comp, y, xstar, s = dyn2.exec_book(W, P, ret, fund, wk, opens, band=False)
        self.assertGreater(s[24:].min(), 10.0)
        self.assertTrue((np.abs(y) <= 1.0).all() and np.allclose(y[24:], 1.0))

    def test_band(self):
        lam, g = 4.5e-4, 2.5
        self.assertAlmostEqual(float(dyn2.js_half_width(0.5, lam, g)), (3 * lam * 0.25 * 0.25 / (2 * g)) ** (1 / 3),
                               places=15)
        self.assertAlmostEqual(float(dyn2.js_half_width(0.5, lam, g)), 0.025650, places=6)   # 0.0256496^3 = 1.6875e-5
        self.assertEqual(float(dyn2.js_half_width(0.0, lam, g)), 0.0)
        self.assertEqual(float(dyn2.js_half_width(1.0, lam, g)), 0.0)
        self.assertGreater(float(dyn2.js_half_width(-0.5, lam, g)), float(dyn2.js_half_width(0.5, lam, g)))
        xs = np.array([[0.5], [0.52], [0.49], [0.6], [0.5], [-0.5]])
        y = dyn2.band_path(xs, 0.05)
        self.assertTrue(np.allclose(y[:, 0], [0.45, 0.47, 0.47, 0.55, 0.55, -0.45], rtol=0, atol=1e-15))
        turn_band = np.abs(np.diff(np.concatenate([[0.0], y[:, 0]]))).sum()
        turn_none = np.abs(np.diff(np.concatenate([[0.0], xs[:, 0]]))).sum()
        self.assertAlmostEqual(turn_band, 1.55, places=12)
        self.assertAlmostEqual(turn_none, 1.76, places=12)
        self.assertTrue((dyn2.band_path(xs, 0.0) == xs).all())                 # zero width: trade to the target
        # EXEC with the band never trades more than without it on a book whose target only moves with the scale
        W, P, ret, fund, wk, opens = self._beta_book(0.02)
        ret[5::24] += 0.003
        c0, *_ = dyn2.exec_book(W, P, ret, fund, wk, opens, band=False)
        c1, *_ = dyn2.exec_book(W, P, ret, fund, wk, opens, band=True)
        self.assertLessEqual(c1["turnover"].sum(), c0["turnover"].sum() + 1e-12)

    def test_maker_label(self):
        self.assertAlmostEqual(dyn2.MAKER_EFF_BP, 0.68 * 1.5 + 0.32 * (4.5 + 2.0), places=12)
        self.assertAlmostEqual(dyn2.maker_cost_bp(2), 6.2, places=12)

    def test_dma_recovers_planted_switch(self):
        rng = np.random.default_rng(20261224)
        T = 400
        Z = rng.choice([-1.0, 1.0], size=(T, NE))
        Z[:, E.index("BETA_LONG")] = 1.0
        Z[:, E.index("BETA_SHORT")] = -1.0
        A, B = E.index("TSMOM_7d"), E.index("CARRY")
        y = np.zeros(T)
        for t in range(1, T):
            k = A if t < 200 else B
            y[t] = 0.05 * Z[t - 1, k] + rng.normal(0, 0.02)
        W, yhat, prob = pol.dma(y, Z)
        self.assertGreater(np.nanmean(prob[100:200, A]), 0.5)
        self.assertGreater(np.nanmean(prob[300:400, B]), 0.5)
        self.assertLess(np.nanmean(prob[300:400, A]), 0.2)
        long_ = W[:, E.index("BETA_LONG")] == 1.0
        self.assertGreater((long_[100:200] == (Z[99:199, A] > 0)).mean(), 0.9)
        self.assertGreater((long_[300:400] == (Z[299:399, B] > 0)).mean(), 0.9)
        self.assertTrue(np.isnan(W[:pol.DMA_BURN]).all())

    def test_trend_policies(self):
        F = np.zeros((20, len(E)))
        F[:, E.index("BETA_LONG")] = 0.01
        F[15:, E.index("BETA_LONG")] = -0.05
        W = pol.trend13(F)
        self.assertTrue(np.isnan(W[:13]).all())
        self.assertEqual(W[14, E.index("BETA_LONG")], 1.0)                     # 13 x +0.01
        self.assertEqual(W[19, E.index("BETA_SHORT")], 1.0)                    # 9 x 0.01 - 4 x 0.05 < 0
        rng = np.random.default_rng(3)
        F2 = np.zeros((20, len(E)))
        for m, sd in zip(pol.TREND_ENS_MEMBERS, (0.01, 0.02, 0.04)):
            F2[:, E.index(m)] = rng.normal(0, sd, 20)
        W2 = pol.trend_ens(F2)
        w = W2[15, [E.index(m) for m in pol.TREND_ENS_MEMBERS]]
        sds = F2[2:15, [E.index(m) for m in pol.TREND_ENS_MEMBERS]].std(axis=0, ddof=1)
        self.assertTrue(np.allclose(w, (1 / sds) / (1 / sds).sum()))
        self.assertAlmostEqual(W2[15].sum(), 1.0)

    def test_tid13_cohort_adapter(self):
        rng = np.random.default_rng(5)
        n_src, shift = 30, 4
        pan = pd.DataFrame([(f"a{i}", w, rng.normal(0, 0.1)) for i in range(6) for w in range(n_src)],
                           columns=["account", "week", "ret_on_max_capital"])
        mem = pd.DataFrame([(f"a{i}", w) for w in range(n_src) for i in rng.choice(6, 2, replace=False)],
                           columns=["account", "week"])
        n_dst = n_src + shift
        src_from = 1612224000 + np.arange(n_src) * 604800
        dst_from = 1612224000 + np.arange(-shift, n_src) * 604800
        coh = pol.cohort_from_panel(pan, mem, n_dst, pol.week_map_by_from(src_from, dst_from))
        acc = np.sort(pan.account.unique())
        ret = np.full((6, n_dst), np.nan)
        ret[pd.Index(acc).get_indexer(pan.account), pan.week.values + shift] = pan.ret_on_max_capital.values
        members = {int(w) + shift: pd.Index(acc).get_indexer(g.account.values) for w, g in mem.groupby("week")}
        want = rd.cohort_returns(members, ret, range(1, n_dst))
        self.assertEqual(set(coh), set(want))
        for t in want:
            self.assertTrue(np.array_equal(coh[t], want[t], equal_nan=True))
        G = rng.normal(0, 0.02, (n_dst, len(E)))
        W = pol.policy_weights("TID13", G, G, cohort=coh)
        self.assertTrue(np.allclose(np.nansum(W[20:], axis=1), 1.0))

    def test_no_row_after_window(self):
        # 1. the loader filters at read time and refuses an end after the cut
        df = pd.DataFrame({"symbol": "BTCUSDT", "bar_open": 1690848000 + np.arange(-5, 5) * 3600, "week": 0,
                           "ret": 0.0, "funding_rate_per_hour": 0.0})
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.parquet")
            df.to_parquet(p, index=False)
            got = dyn2.load_hourly(p, 0, 1690848000)
            self.assertEqual(len(got), 5)
            self.assertLess(int(got.bar_open.max()), 1690848000)
            with self.assertRaises(AssertionError):
                dyn2.load_hourly(p, 0, 1790812800 + 3600)
        # 2. every policy's W[t] depends on rows < t only
        rng = np.random.default_rng(11)
        T, t0 = 40, 25
        G = rng.normal(0, 0.02, (T, len(E)))
        Z = rng.choice([-1.0, 0.0, 1.0], (T, NE))
        coh = {t: rng.normal(0, 0.05, 26) for t in range(1, T)}
        G2, Z2 = G.copy(), Z.copy()
        G2[t0:] += 1.0
        Z2[t0:] *= -1
        coh2 = {t: (v if t <= t0 else v + 1.0) for t, v in coh.items()}
        for name in pol.POLICIES:
            a = pol.policy_weights(name, G, G, cohort=coh, Z=Z)
            b = pol.policy_weights(name, G2, G2, cohort=coh2, Z=Z2)
            self.assertTrue(np.array_equal(a[:t0 + 1], b[:t0 + 1], equal_nan=True), name)
        # 3. EXEC: hours of day d use days < d only
        W, P, ret, fund, wk, opens = self._beta_book(0.02)
        h0 = 10 * 24
        ret2 = ret.copy()
        ret2[h0:] *= 3.0
        y1 = dyn2.exec_book(W, P, ret, fund, wk, opens)[1]
        y2 = dyn2.exec_book(W, P, ret2, fund, wk, opens)[1]
        self.assertTrue(np.array_equal(y1[:h0 + 24], y2[:h0 + 24]))
        self.assertFalse(np.array_equal(y1[h0 + 24:], y2[h0 + 24:]))

    def test_backward_grid(self):
        g = dyn2.backward_grid(1609459200)                                     # data from 2021-01-01
        self.assertEqual(int(g["from"].iloc[0]), 1612224000)                   # 2021-02-02, first warm Tuesday
        self.assertEqual(int(g["to"].iloc[-1]), 1690848000)                    # R933's first week starts here
        self.assertEqual(len(g), 130)
        self.assertTrue(((1690848000 - g["from"].values) % 604800 == 0).all())
        wk = dyn2.hour_week(np.array([1612224000 - 3600, 1612224000, 1690848000 - 3600, 1690848000]),
                            g["from"].values, g["to"].values)
        self.assertEqual(wk.tolist(), [-1, 0, 129, -1])


if __name__ == "__main__":
    unittest.main()
