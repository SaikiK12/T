"""Unit & artifact-integrity tests for ALL 26 UNTESTED methods empirical proof lab."""

from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import untested_26_empirical_lab as lab  # noqa: E402


EXPECTED_26_IDS = [
    "M001", "M002", "M003", "M004", "M005", "M006", "M007", "M008", "M009", "M010",
    "M011", "M012", "M013", "M014", "M025", "M029", "M030", "M031", "M039", "M040",
    "M041", "M042", "M043", "M044", "M045", "M046",
]


class TestUntested26PureMath(unittest.TestCase):
    def test_donier_bonart_impact_scales_with_sqrt_notional(self) -> None:
        imp1 = lab.donier_bonart_impact_bp(100_000.0, 100_000_000.0, 0.04, y_coeff=0.7)
        imp4 = lab.donier_bonart_impact_bp(400_000.0, 100_000_000.0, 0.04, y_coeff=0.7)
        self.assertGreater(imp1, 0.0)
        self.assertAlmostEqual(imp4 / imp1, 2.0, places=6)

    def test_ou_halflife_and_adf_detects_mean_reversion(self) -> None:
        import random
        rng = random.Random(42)
        # Synthetic AR(1) with phi = 0.7 -> beta = -0.3 -> half-life = ln(2)/0.3 = 2.31 bars
        x = [0.0]
        for _ in range(1, 300):
            x.append(0.7 * x[-1] + rng.gauss(0.0, 0.05))
        hl, beta, adf_t = lab.ornstein_uhlenbeck_halflife_and_adf(x)
        self.assertLess(beta, -0.15)
        self.assertLess(adf_t, -3.0)
        self.assertGreater(hl, 1.2)
        self.assertLess(hl, 5.0)

    def test_brownian_first_passage_monotone_in_barrier_and_horizon(self) -> None:
        p_tight = lab.brownian_first_passage_breach_prob(0.05, 7.0, 0.05)
        p_wide = lab.brownian_first_passage_breach_prob(0.05, 7.0, 0.25)
        p_long = lab.brownian_first_passage_breach_prob(0.05, 30.0, 0.25)
        self.assertGreater(p_tight, p_wide)
        self.assertGreater(p_long, p_wide)
        self.assertGreaterEqual(p_wide, 0.0)
        self.assertLessEqual(p_tight, 1.0)

    def test_supertrend_and_rsi_track_clean_uptrend(self) -> None:
        closes = [100.0 + i * 2.0 for i in range(40)]
        highs = [c + 1.0 for c in closes]
        lows = [c - 1.0 for c in closes]
        st = lab.supertrend_series(highs, lows, closes, atr_period=10, mult=3.0)
        rsi = lab.rsi_series(closes, period=14)
        self.assertEqual(st[-1], 1)
        self.assertGreater(rsi[-1], 90.0)

    def test_adwin_detects_sharp_regime_drop(self) -> None:
        # 50 days of +10 bp/d followed by 50 days of -40 bp/d with low noise
        series = [10.0 + (i % 3) * 0.5 for i in range(50)] + [-40.0 + (i % 3) * 0.5 for i in range(50)]
        alarms = lab.adwin_drift_alarm(series, delta=0.05, min_window=15, max_window=100)
        self.assertTrue(any(alarms[55:]))

    def test_ridge_and_gbdt_fit_linear_signal(self) -> None:
        X = [[float(i) / 20.0, math.sin(i)] for i in range(-30, 30)]
        y = [2.0 * row[0] - 0.5 * row[1] for row in X]
        pr_r = lab.ridge_fit_predict(X, y, [[1.5, 0.0], [-1.5, 0.0]], lam=0.1)
        pr_g = lab.gbdt_stump_fit_predict(X, y, [[1.5, 0.0], [-1.5, 0.0]], n_estimators=20, lr=0.15)
        self.assertGreater(pr_r[0], pr_r[1])
        self.assertGreater(pr_g[0], pr_g[1])

    def test_triple_barrier_labels_hits_profit_and_stop(self) -> None:
        closes = [100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0]
        highs = [100.0, 106.0, 100.0, 100.0, 100.0, 100.0, 100.0]
        lows = [100.0, 99.5, 94.0, 100.0, 100.0, 100.0, 100.0]
        vols = [0.02] * 7
        lbls = lab.triple_barrier_labels(closes, highs, lows, vols, pt_mult=2.0, sl_mult=2.0, max_hold=3)
        self.assertEqual(lbls[0], 1)   # bar 1 hits +4% upper barrier
        self.assertEqual(lbls[1], -1)  # bar 2 hits -4% lower barrier

    def test_engle_granger_and_spearman(self) -> None:
        x = [math.log(100.0 + i * 0.5) for i in range(80)]
        y = [0.2 + 1.5 * xv + 0.01 * math.sin(i * 1.9) for i, xv in enumerate(x)]
        _, beta, adf_t, _ = lab.engle_granger_coint(y, x)
        self.assertAlmostEqual(beta, 1.5, delta=0.05)
        self.assertLess(adf_t, -3.0)
        self.assertAlmostEqual(lab.spearman_rank_corr([1, 2, 3, 4], [10, 20, 30, 40]), 1.0, places=6)
        self.assertAlmostEqual(lab.spearman_rank_corr([1, 2, 3, 4], [40, 30, 20, 10]), -1.0, places=6)

    def test_m029_vectorized_vs_event_driven_exact_match(self) -> None:
        prices = {"A": [100.0, 102.0, 101.0, 105.0, 104.0], "B": [50.0, 49.0, 51.0, 50.5, 52.0]}
        funding = {"A": [0.0, 0.0002, -0.0001, 0.0003, 0.0001], "B": [0.0, -0.0001, 0.0001, 0.0, 0.0002]}
        weights = [
            {"A": 0.5, "B": -0.5},
            {"A": 0.5, "B": -0.5},
            {"A": -0.5, "B": 0.5},
            {"A": 0.25, "B": -0.25},
            {"A": 0.0, "B": 0.0},
        ]
        chk = lab.vectorized_vs_event_driven_crosscheck(prices, weights, funding, one_way_cost_bp=4.0)
        self.assertTrue(chk["exact_match_within_1e_6"])
        self.assertLess(chk["max_abs_daily_diff_bp"], 1e-9)


class TestUntested26ArtifactIntegrity(unittest.TestCase):
    def test_empirical_report_covers_all_26_untested_with_safety_invariants(self) -> None:
        report_path = REPO_ROOT / "paper_ledger" / "untested_26_empirical_report.json"
        self.assertTrue(report_path.exists(), "untested_26_empirical_report.json must exist")
        rep = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertFalse(rep["real_orders_enabled"])
        self.assertEqual(rep["methods_tested_count"], 26)
        self.assertEqual(rep["all_26_untested_ids"], EXPECTED_26_IDS)
        self.assertGreaterEqual(rep["cumulative_trials_M"], 80)
        # Verify M029 accounting cross-check reconciled within 1e-6
        m029 = rep["methods"]["M029"]
        self.assertEqual(m029["verdict"], "ENGINE_RECONCILED")
        self.assertTrue(m029["reconciliation"]["exact_match_within_1e_6"])
        # Verify M025 live Binance copy-trade audit populated
        m025 = rep["methods"]["M025"]
        self.assertEqual(m025["verdict"], "MEASUREMENT_CONFIRMED")
        self.assertGreaterEqual(m025["unique_leaders_audited"], 200)
        # Verify M006 & M031 confirmed
        self.assertEqual(rep["methods"]["M006"]["verdict"], "MEASUREMENT_CONFIRMED")
        self.assertEqual(rep["methods"]["M031"]["verdict"], "RISK_MODEL_CONFIRMED")
        # Verify M042 conditional edge & M012/M044 honest nulls
        self.assertEqual(rep["methods"]["M042"]["verdict"], "CONDITIONAL_EDGE")
        self.assertEqual(rep["methods"]["M012"]["verdict"], "KILLED_NULL")
        self.assertEqual(rep["methods"]["M044"]["verdict"], "KILLED_NULL")


if __name__ == "__main__":
    unittest.main()
