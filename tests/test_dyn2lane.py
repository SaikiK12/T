"""Known-answer tests of R941 x_dyn2_v1 (lab/dyn2lane.py, scripts/run_x_dyn2.py): statistics, labels, the NET - RAW
split, the pick rule, T-FWD, the forward guards and the forward read's pure part on a synthetic window."""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import dyn2  # noqa: E402
from lab import dyn2lane as dl  # noqa: E402
from lab import revdyn as rd  # noqa: E402


class TestStatistics(unittest.TestCase):
    def test_labels_by_hand(self):
        x = [0.01, -0.02, 0.03, -0.01, 0.02]
        lab = dl.labels(x, btc=[0.02, -0.04, 0.06, -0.02, 0.04])
        self.assertAlmostEqual(lab["max_drawdown_pct"], 2.0, 12)      # peak 0.01, trough -0.01
        self.assertAlmostEqual(lab["worst_4wk_pct"], 1.0, 12)         # min(0.01, 0.02)
        self.assertAlmostEqual(lab["pct_yr"], 31.2, 12)               # 52 x 0.006
        self.assertAlmostEqual(lab["after_tax_pct_yr"], 31.2 * 0.686, 12)
        self.assertAlmostEqual(lab["after_tax_minus_livret_a_pct_yr"], 31.2 * 0.686 - 1.7, 12)
        self.assertAlmostEqual(lab["btc_beta"], 0.5, 12)              # x = btc / 2
        neg = dl.labels([-0.01, -0.01, 0.0])
        self.assertAlmostEqual(neg["after_tax_pct_yr"], -52 * 0.02 / 3 * 100, 12)   # no refund of tax on a loss

    def test_holm(self):
        self.assertEqual(dl.holm({"a": 0.01, "b": 0.04, "c": 0.03}), {"a": True, "c": False, "b": False})
        self.assertEqual(dl.holm({"a": 0.001, "b": 0.02}), {"a": True, "b": True})
        self.assertEqual(dl.holm({"a": 0.03, "b": 0.02}), {"b": True, "a": True})
        self.assertEqual(dl.holm({"a": 0.026, "b": 0.03}), {"a": False, "b": False})

    def test_sharpe_difference_against_a_numerical_delta_method(self):
        rng = np.random.default_rng(3)
        a = rng.normal(0.004, 0.03, 120)
        b = 0.6 * a + rng.normal(0.0, 0.02, 120)
        lag = 4
        got = dl.sharpe_diff_test(a, b, lag)
        f = lambda v: v[0] / math.sqrt(v[2] - v[0] ** 2) - v[1] / math.sqrt(v[3] - v[1] ** 2)
        v = np.array([a.mean(), b.mean(), (a * a).mean(), (b * b).mean()])
        grad = np.array([(f(v + e) - f(v - e)) / 2e-9 for e in np.eye(4) * 1e-9])
        Y = np.column_stack([a, b, a * a, b * b]) - v
        n = len(a)
        Psi = Y.T @ Y / n
        for l in range(1, lag + 1):
            G = Y[l:].T @ Y[:-l] / n
            Psi += (1 - l / (lag + 1)) * (G + G.T)
        se = math.sqrt(grad @ Psi @ grad / n)
        self.assertAlmostEqual(got["diff_week"], f(v), 12)
        self.assertAlmostEqual(got["se_week"], se, 6)
        self.assertAlmostEqual(got["z"], f(v) / se, 4)
        self.assertAlmostEqual(got["diff_annual"], f(v) * math.sqrt(52), 12)
        self.assertAlmostEqual(got["p_one_sided"], 1 - 0.5 * (1 + math.erf(got["z"] / math.sqrt(2))), 12)
        same = dl.sharpe_diff_test(a, a, lag)
        self.assertEqual((same["diff_week"], same["z"]), (0.0, 0.0))

    def test_power_matches_r933(self):
        pw = json.loads((ROOT / "experiments" / "x_revdyn_v1" / "power.json").read_text())
        self.assertAlmostEqual(dl.mde80_sharpe(39), pw["mde80_annualized_sharpe_of_difference"], 12)
        self.assertAlmostEqual(dl.mde80_pct_yr(pw["sd_week_pairwise_expert_diff"]["median"], 39),
                               100 * pw["mde80_per_year_simple"]["pairwise_median"], 9)

    def test_coverage_and_scale(self):
        nan = np.nan
        coh = {13: np.r_[np.full(7, nan), np.ones(6)], 14: np.r_[np.full(6, nan), np.ones(7)], 15: np.ones(13)}
        cov = dl.tid_coverage(coh, 16)
        self.assertEqual(cov, {13: 6, 14: 7, 15: 13})
        self.assertEqual(dl.first_valid_week(cov), 14)
        r, m2, m1 = dl.scale_ratio({1: [nan, 0.1], 2: [0.1, -0.2]}, {1: [0.3], 2: [0.6], 3: [nan]})
        np.testing.assert_allclose([r, m2, m1], [1 / 3, 0.15, 0.45], rtol=0, atol=1e-15)
        self.assertAlmostEqual(dl.scaled_cohort({1: [0.3, nan]}, 0.5)[1][0], 0.15)


class TestBooks(unittest.TestCase):
    def test_net_minus_raw_split_is_exact(self):
        rng = np.random.default_rng(7)
        T, A, E = 3 * 168, 2, len(dyn2.NONCASH)
        opens = np.arange(T) * 3600
        wk = opens // (7 * 86400)
        P = rng.integers(-1, 2, (T, A, E)).astype(float)
        ret = rng.normal(0, 0.003, (T, A))
        fund = rng.normal(0, 1e-5, (T, A))
        c = 2.0
        G = np.zeros((3, len(rd.EXPERTS)))
        Gc = np.zeros((3, len(rd.EXPERTS)))
        for j in range(E):
            comp = dyn2.book_hourly(P[:, :, j], ret, fund, c * dyn2.COST_BP, cash_bp_day=0.0)
            G[:, j] = dyn2.weekly(comp["net"], wk, 3)
            Gc[:, j] = dyn2.weekly(comp["cost"], wk, 3)
        G[:, rd.CASH] = dyn2.CASH_BP_DAY * 1e-4 * 7
        W = rng.dirichlet(np.ones(len(rd.EXPERTS)), 3)
        ctx = {"n": 3, "P": P, "ret": ret, "fund": fund, "opens": opens, "wk": wk, "G": G, "Gc": Gc}
        raw, net = dl.run_cell(W, "RAW", c, ctx), dl.run_cell(W, "NET", c, ctx)
        dec = dl.net_minus_raw(raw, net, W, np.full(3, 7.0))
        self.assertLess(np.abs(dec["residual"]).max(), 1e-12)
        self.assertTrue((dec["netting_saving"] >= -1e-15).all() and (dec["cash_unused"] >= -1e-15).all())
        self.assertAlmostEqual(float(raw["turnover"][0] * c * dyn2.COST_BP * 1e-4),
                               float(raw["own_cost"][0] + raw["switch_cost"][0]), 15)


class TestPickAndForward(unittest.TestCase):
    def test_pick_ties_go_to_the_simplest(self):
        self.assertEqual(dl.pick({"TREND_ENS": 1.0, "TSMOM_30d": 1.0, "TID13": 0.5}), "TSMOM_30d")
        self.assertEqual(dl.pick({"TREND_ENS": 1.0, "TSMOM_30d": 1.0 - 1e-12, "DMA": 1.2}), "DMA")

    def test_tfwd_verdict(self):
        base = np.array([0.01, 0.02, 0.015, 0.012, 0.018, 0.011] * 5)
        v, cells = dl.tfwd_verdict(base, np.zeros(30), base - 0.01 + 0.001 * np.sin(np.arange(30)))
        self.assertEqual(v, "PASS")
        self.assertAlmostEqual(cells["vs_cash"]["mean_week"], base.mean(), 15)
        v, _ = dl.tfwd_verdict(base, np.zeros(30), base)                 # no edge over TSMOM_30d
        self.assertEqual(v, "NULL")
        v, _ = dl.tfwd_verdict(-base, np.zeros(30), np.zeros(30))
        self.assertEqual(v, "REVERSAL")
        v, cells = dl.tfwd_verdict(base, np.zeros(30), base, pick_is_tsmom=True)     # the pick is TSMOM_30d itself
        self.assertEqual((v, list(cells["holm"])), ("PASS_VS_CASH_ONLY", ["vs_cash"]))

    def test_guards(self):
        with self.assertRaises(dl.TooEarly):
            dl.refuse_before(dl.READ_FROM_S - 1)
        dl.refuse_before(dl.READ_FROM_S)
        self.assertEqual(dl.READ_FROM_S, 1814317200)                     # 2027-06-30T01:00:00Z
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / "results" / ".fwd_read_started"
            dl.claim_once(m)
            with self.assertRaises(dl.AlreadyRead):
                dl.claim_once(m)

    def test_forward_command_refuses_early_and_twice(self):
        import run_x_dyn2 as rx
        with self.assertRaises(dl.TooEarly):
            rx.cmd_forward(now_s=dl.READ_FROM_S - 1)
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / ".fwd_read_started"
            m.write_text("")
            with self.assertRaises(dl.AlreadyRead):
                rx.cmd_forward(now_s=dl.READ_FROM_S, marker=m)
        self.assertFalse((rx.LANE / "results" / "forward.json").exists())

    def test_forward_compute_on_a_synthetic_window(self):
        """A smooth up-drift: BETA_LONG EXEC holds 1x (the vol scale is far above the cap), so its forward weekly net
        is the mean over assets of the summed hourly returns; TSMOM_30d is long too, so the pick ties it (NULL)."""
        import rev3_fwd as rf
        import run_x_dyn2 as rx
        H, W = 3600, 7 * 86400
        start = 1_600_000_000 - 1_600_000_000 % 86400
        warm = 800
        n_held, n_fwd = 16, 4
        g0 = start + warm * H + (-(start + warm * H)) % 86400
        held = [(g0 + k * W, g0 + (k + 1) * W) for k in range(n_held)]
        fwd = [(held[-1][1] + k * W, held[-1][1] + (k + 1) * W) for k in range(n_fwd)]
        opens = np.arange(start, fwd[-1][1], H)
        h = np.arange(len(opens))
        rows = []
        for i, bs in enumerate(("BTCUSDT", "ETHUSDT")):
            lr = 1e-5 + 5e-6 * np.sin(h / 7.0 + i)
            close = 100.0 * (i + 1) * np.exp(np.cumsum(lr))
            rows.append(pd.DataFrame({"symbol": bs, "bar_open": opens, "bar_close": opens + H, "close": close,
                                      "high": close * 1.0001, "low": close * 0.9999, "spot_close": close,
                                      "funding_rate_per_hour": 0.0, "funding_settle_s": opens + H}))
        st = pd.concat(rows, ignore_index=True)
        hn, hg = rf.expert_weeks(st, held)
        fn, fg = rf.expert_weeks(st, fwd)
        grid = pd.DataFrame({"from": [a for a, _ in held], "to": [b for _, b in held]})
        res = rx.forward_compute(st, {float(c): v for c, v in hn.items()}, hg, grid, fwd,
                                 {float(c): v for c, v in fn.items()}, fg, {}, "BETA_LONG")
        ret = np.stack([r.close.values / np.r_[np.nan, r.close.values[:-1]] - 1 for r in rows], axis=1)
        exp = [float(np.nanmean(ret[(opens >= a) & (opens < b)], axis=1).sum()) for a, b in fwd]
        np.testing.assert_allclose(res["pick_exec_2x"], exp, rtol=0, atol=1e-13)
        np.testing.assert_allclose(res["cash_exec_2x"], [dyn2.CASH_BP_DAY * 1e-4 * 7] * n_fwd, rtol=0, atol=1e-15)
        np.testing.assert_allclose(res["tsmom30d_exec_2x"], exp, rtol=0, atol=1e-13)
        self.assertEqual(res["verdict"], "NULL")
        self.assertAlmostEqual(res["vs_cash"]["mean_week"], float(np.mean(exp)) - dyn2.CASH_BP_DAY * 1e-4 * 7, 13)
        self.assertEqual(res["vs_tsmom30d_exec"]["nw_t"], 0.0)


if __name__ == "__main__":
    unittest.main()
