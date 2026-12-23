"""Known-answer tests for scripts/design_causal.py (DESIGNCAUSAL, 2026-12-22).

- a synthetic staggered panel with a known, growing treatment effect: Callaway-Sant'Anna recovers theta(e) and the
  naive static TWFE coefficient is biased (Goodman-Bacon 2021);
- a placebo panel with no effect: no event-time estimate is significant and the pre-trend test does not reject;
- CUSUM break detection and binary segmentation on toy series;
- hand-computed mechanical predictions (units and signs), synthetic-control weights, half-life and radar formulas.
"""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("design_causal", ROOT / "scripts" / "design_causal.py")
dc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dc)


def staggered_panel(effect, n_per=60, periods=20, cohorts=(5, 10, 15), n_never=30, sd=0.1, seed=7):
    """y_it = a_i + l_t + effect(t - g_i) 1(t >= g_i) + noise; cohorts of n_per units each plus n_never controls."""
    rng = np.random.default_rng(seed)
    rows = []
    groups = [(g, n_per) for g in cohorts] + [(np.inf, n_never)]
    uid = 0
    lam = rng.normal(0, 1, periods)
    for g, n in groups:
        for _ in range(n):
            a = rng.normal(0, 1)
            for t in range(periods):
                e = t - g
                y = a + lam[t] + (effect(e) if e >= 0 else 0.0) + rng.normal(0, sd)
                rows.append((f"u{uid}", t, g, f"c{uid}", y))
            uid += 1
    return pd.DataFrame(rows, columns=["unit", "period", "cohort", "cluster", "y"])


class StaggeredRecovery(unittest.TestCase):
    def test_cs_recovers_dynamic_effect_and_twfe_is_biased(self):
        effect = lambda e: 1.0 + 0.5 * e      # noqa: E731  growing effect, the Goodman-Bacon problem case
        df = staggered_panel(effect)
        table, psi, clusters = dc.att_gt(df, "y", leads=4, lags=4, control="never")
        agg, psi_e = dc.event_aggregate(table, psi)
        for e in range(0, 5):
            th = float(agg.loc[agg["e"] == e, "theta"].iloc[0])
            self.assertAlmostEqual(th, effect(e), delta=0.06, msg=f"e={e}")
        for e in range(-4, -1):
            th = float(agg.loc[agg["e"] == e, "theta"].iloc[0])
            self.assertLess(abs(th), 0.06)
        # true average effect over treated cells (equal weight per treated unit-period)
        cells = df[np.isfinite(df["cohort"]) & (df["period"] >= df["cohort"])]
        true_att = float(np.mean([effect(t - g) for t, g in zip(cells["period"], cells["cohort"])]))
        df = df.assign(D=(df["period"] >= df["cohort"]).astype(float))
        beta = dc.twfe_static(df, "y", "D")
        self.assertGreater(abs(beta - true_att) / true_att, 0.25, msg=f"TWFE {beta:.3f} vs true {true_att:.3f}")
        self.assertLess(beta, true_att)       # already-treated units act as controls: downward bias

    def test_notyet_controls_match_never_controls_without_effect_dynamics_bias(self):
        df = staggered_panel(lambda e: 2.0)
        t1, p1, _ = dc.att_gt(df, "y", 2, 2, "notyet")
        a1, _ = dc.event_aggregate(t1, p1)
        self.assertAlmostEqual(float(a1.loc[a1["e"] == 0, "theta"].iloc[0]), 2.0, delta=0.06)


class Placebo(unittest.TestCase):
    def test_no_effect_is_not_detected(self):
        df = staggered_panel(lambda e: 0.0, sd=1.0, seed=11)
        table, psi, _ = dc.att_gt(df, "y", 4, 4, "never")
        agg, psi_e = dc.event_aggregate(table, psi)
        draws = dc.wild_bootstrap(psi_e, b=999, seed=3)
        bs = dc.boot_summary(agg["theta"].to_numpy(), draws)
        tstats = np.abs(agg["theta"].to_numpy()) / bs["se"]
        self.assertLess(float(tstats.max()), bs["crit_sup"])      # inside the simultaneous band
        pre = (agg["e"] <= -2).to_numpy()
        w = dc.wald_zero(agg.loc[pre, "theta"].to_numpy(), draws[:, pre])
        self.assertGreater(w["p"], 0.05)

    def test_bootstrap_se_matches_analytic_for_one_cell(self):
        df = staggered_panel(lambda e: 0.0, sd=1.0, seed=5, cohorts=(5,), n_per=200, n_never=200)
        table, psi, _ = dc.att_gt(df, "y", 0, 0, "never")
        draws = dc.wild_bootstrap(psi, b=4000, seed=1)
        se_boot = float(draws.std(ddof=1))
        g = df[df["period"].isin([4, 5])].pivot_table(index="unit", columns="period", values="y")
        coh = df.groupby("unit")["cohort"].first().loc[g.index]
        dy = (g[5] - g[4]).to_numpy()
        tr, cc = (coh == 5).to_numpy(), ~np.isfinite(coh.to_numpy())
        se_an = math.sqrt(dy[tr].var() / tr.sum() + dy[cc].var() / cc.sum())
        self.assertAlmostEqual(se_boot, se_an, delta=0.08 * se_an)


class Cusum(unittest.TestCase):
    def test_mean_shift_found(self):
        rng = np.random.default_rng(0)
        x = np.concatenate([rng.normal(0, 1, 100), rng.normal(1.0, 1, 100)])
        r = dc.cusum_break(x)
        self.assertLess(abs(r["k"] - 100), 8)
        self.assertLess(r["p"], 0.01)

    def test_no_break_not_rejected(self):
        rng = np.random.default_rng(2)
        r = dc.cusum_break(rng.normal(0, 1, 200))
        self.assertGreater(r["p"], 0.05)

    def test_kolmogorov_critical_value(self):
        self.assertAlmostEqual(dc.kolmogorov_p(1.358), 0.05, delta=0.001)

    def test_binary_segmentation_two_breaks(self):
        rng = np.random.default_rng(4)
        x = np.concatenate([rng.normal(0, 0.3, 30), rng.normal(2, 0.3, 30), rng.normal(0.5, 0.3, 30)])
        ks = dc.binary_segmentation(x)
        self.assertEqual(len(ks), 2)
        self.assertLess(abs(ks[0] - 30), 3)
        self.assertLess(abs(ks[1] - 60), 3)


class Mechanical(unittest.TestCase):
    def test_hl_clamp_hand_cases(self):
        # premium +0.05%/8h: old rate8 = 0.05 - 0.03 = 0.02%; new = 0.01% (in the wider band): -0.01%/8h = -3 bp/day
        self.assertAlmostEqual(dc.mech_hl_clamp(0.0002 / 8) * 24 * 1e4, -3.0, places=9)
        # premium +0.10%: old 0.07%, new 0.05%: -0.02%/8h = -6 bp/day
        self.assertAlmostEqual(dc.mech_hl_clamp(0.0007 / 8) * 24 * 1e4, -6.0, places=9)
        # premium -0.03%: old rate8 = -0.03 + 0.03 = 0.00%; new = 0.01%: +3 bp/day (longs pay more)
        self.assertAlmostEqual(dc.mech_hl_clamp(0.0) * 24 * 1e4, 3.0, places=9)
        self.assertEqual(dc.mech_hl_clamp(0.0001 / 8), 0.0)       # in band under both

    def test_kucoin_algo_hand_case(self):
        # old linear 8 h rate -0.01% means P = -0.02%; new dead band pins 0.01%: +0.02%/8h = +6 bp/day
        self.assertAlmostEqual(dc.mech_kucoin_algo(-0.0001) * 3 * 1e4, 6.0, places=9)
        # P = +0.10% (rate 0.11%): new = 0.10 - 0.05 = 0.05%: -0.06%/8h = -18 bp/day
        self.assertAlmostEqual(dc.mech_kucoin_algo(0.0011) * 3 * 1e4, -18.0, places=9)

    def test_kucoin_8n_hand_case(self):
        # 4 h rate 0.03% out of band: P = 0.08%; new = (0.08 - 0.05)/2 = 0.015%: -0.015%/4h = -9 bp/day
        self.assertAlmostEqual(dc.mech_kucoin_8n(0.0003, 4.0) * 6 * 1e4, -9.0, places=9)
        self.assertEqual(dc.mech_kucoin_8n(0.00005, 4.0), 0.0)    # in-band print 0.005% unchanged

    def test_kraken_cap_hand_case(self):
        # an hour at -0.40%/h under the new cap: the old cap would have cut it to -0.25%: new - old = -0.15%/h
        self.assertAlmostEqual(dc.mech_kraken_cap(-0.004), -0.0015, places=12)
        self.assertEqual(dc.mech_kraken_cap(0.001), 0.0)


class SynthHalfLifeRadar(unittest.TestCase):
    def test_synth_weights_recovered(self):
        rng = np.random.default_rng(9)
        y0 = rng.normal(0, 1, (30, 4)).cumsum(axis=0)
        y1 = 0.3 * y0[:, 1] + 0.7 * y0[:, 3]
        w = dc.synth_weights(y1, y0)
        np.testing.assert_allclose(w, [0, 0.3, 0, 0.7], atol=1e-3)

    def test_half_life(self):
        e = np.arange(0, 16)
        fit = dc.half_life_fit(e, 1.0 + 5.0 * 2.0 ** (-e / 3.0))
        self.assertAlmostEqual(fit["h"], 3.0, delta=0.1)
        self.assertAlmostEqual(fit["theta_inf"], 1.0, delta=0.05)
        self.assertAlmostEqual(fit["theta_0"], 6.0, delta=0.05)
        many = dc.half_life_many(e, np.vstack([1.0 + 5.0 * 2.0 ** (-e / 3.0), 2.0 ** (-e / 8.0)]))
        np.testing.assert_allclose(many, [3.0, 8.0], rtol=0.03)

    def test_radar_formula(self):
        # theta0 6 bp/day, half-life 14 days: total value 6 x 14 / ln 2 = 121.18 bp; covers 20 bp until
        # Z = 14 log2(121.18 / 20) = 36.38 days
        self.assertAlmostEqual(dc.radar_value(6.0, 14.0, 0.0), 6.0 * 14.0 / math.log(2), places=9)
        self.assertAlmostEqual(dc.radar_zmax(6.0, 14.0, 20.0), 14.0 * math.log2(6.0 * 14.0 / math.log(2) / 20.0),
                               places=9)
        self.assertAlmostEqual(dc.radar_value(6.0, 14.0, dc.radar_zmax(6.0, 14.0, 20.0)), 20.0, places=9)


if __name__ == "__main__":
    unittest.main()
