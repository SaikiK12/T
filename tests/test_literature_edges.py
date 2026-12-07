"""Unit and live-data integration tests for scripts/verify_literature_edges.py."""

from __future__ import annotations

import math
import unittest

from scripts import verify_literature_edges as vle


class TestMathematicalVerifiers(unittest.TestCase):
    def test_ahj_discrete_converges_to_continuous(self) -> None:
        res = vle.verify_ahj_equations()
        self.assertTrue(res["converges_monotonically"])
        self.assertLess(res["max_fine_grid_error"], 1e-6)
        # Existence violation must raise
        with self.assertRaises(ValueError):
            vle.ahj_continuous_ratio(0.10, 0.0, 0.05)
        with self.assertRaises(ValueError):
            vle.ahj_discrete_ratio(0.10, 0.0, 0.05)

    def test_mmr_lvr_scaling_and_breakeven(self) -> None:
        self.assertAlmostEqual(vle.frictionless_lvr_annual(0.80), 0.08, places=10)
        # Quadratic volatility scaling: 2x vol -> 4x LVR
        self.assertAlmostEqual(
            vle.frictionless_lvr_annual(1.20) / vle.frictionless_lvr_annual(0.60),
            4.0,
            places=10,
        )
        # Round-trip break-even volatility
        for apy in (0.05, 0.15, 0.30):
            sig = vle.lvr_breakeven_sigma(apy)
            self.assertAlmostEqual(vle.frictionless_lvr_annual(sig), apy, places=10)

        res = vle.verify_mmr_lvr_equations()
        self.assertTrue(res["zero_fee_matches_lvr_within_10pct"])
        self.assertTrue(res["faster_blocks_reduce_arb_leakage"])
        self.assertTrue(res["stress_3x_vol_scales_lvr_9x"])

    def test_carver_speed_limit_equivalence(self) -> None:
        c = vle.carver_speed_limit(gross_sr=1.2, cost_per_rt_bp=10.0, annual_vol=0.60)
        # max_cost_sr = 0.4; cost_per_rt_sr = 0.001 / 0.60 = 1/600 -> max_rt = 240
        self.assertAlmostEqual(c["max_cost_sr"], 0.4, places=4)
        self.assertAlmostEqual(c["max_round_trips_per_year"], 240.0, places=2)
        self.assertEqual(c["equivalent_min_breakeven_multiple"], 3.0)

    def test_booth_fama_identity_matches_simulation(self) -> None:
        res = vle.verify_booth_fama_identity(n_assets=4, sigma_annual=0.60, corr=0.0, n_paths=120, seed=7)
        # Expected Delta_g = 0.5 * (0.36 - 0.09) = 0.135
        self.assertAlmostEqual(res["delta_g_theory_annual"], 0.135, places=4)
        self.assertLess(res["relative_error_pct"], 5.0)

    def test_sinclair_vrp_breakeven(self) -> None:
        res = vle.verify_sinclair_vrp(
            iv_annual=0.70,
            expected_rv_annual=0.50,
            gamma_exposure=0.25,
            expected_jump_loss=0.05,
            liq_cost_annual=0.01,
        )
        # vrp = 0.49 - 0.25 = 0.24; gross = 0.06; net_before_jumps = 0.05; lambda* = 1.0
        self.assertAlmostEqual(res["vrp_variance_pts"], 0.24, places=4)
        self.assertAlmostEqual(res["breakeven_jumps_per_year"], 1.0, places=3)


class TestLiveRepoEmpiricalChecks(unittest.TestCase):
    def test_carver_speed_limit_on_cells_csv(self) -> None:
        res = vle.empirical_carver_speed_limit_audit()
        self.assertGreater(res["total_cells_rows"], 2000)
        self.assertGreater(res["full_oos_rows_with_gross_and_cost"], 250)
        self.assertGreater(res["full_oos_carver_pass"]["n_rows"], 200)
        self.assertGreater(res["full_oos_carver_fail"]["n_rows"], 30)
        # Key empirical verification: 0% robust among OOS Carver violators vs >15% among passers
        self.assertTrue(res["carver_separates_oos_robustness"])
        self.assertEqual(res["full_oos_carver_fail"]["robust_group_pct"], 0.0)

    def test_moreira_muir_vs_cederburg_live_data(self) -> None:
        res = vle.empirical_moreira_muir_vs_cederburg(min_months=5)
        self.assertGreaterEqual(len(res["symbols"]), 6)
        self.assertGreater(res["n_oos_days"], 100)
        for strat in ("unmanaged_ew", "moreira_muir_inv_var", "inv_vol_target"):
            self.assertIn(strat, res["strategies"])
            for tier in ("cost_1x_5.0bp", "cost_2x_10.0bp", "cost_3x_15.0bp"):
                self.assertTrue(math.isfinite(res["strategies"][strat][tier]["sharpe"]))
        # Cederburg et al. (2020) real-time critique confirmed on 2025 Binance alts
        self.assertTrue(res["cederburg_critique_confirmed_at_1x"])

    def test_booth_fama_rebalancing_live_data(self) -> None:
        res = vle.empirical_booth_fama_rebalancing(min_months=5)
        self.assertGreaterEqual(len(res["symbols"]), 6)
        self.assertGreater(res["booth_fama_theory_bonus_ann_pct"], 0.0)
        self.assertTrue(res["daily_rebal_beats_avg_indiv_log_growth"])
        self.assertGreater(res["realized_booth_fama_log_bonus_ann_pct"], 25.0)
        for cadence in ("buy_and_hold", "rebal_daily", "rebal_weekly_7d", "rebal_monthly_30d"):
            self.assertIn(cadence, res["cadences"])

    def test_lvr_vs_hl_bn_dislocation_live_data(self) -> None:
        res = vle.empirical_lvr_vs_dislocation_oct2025()
        self.assertGreaterEqual(res["n_overlap_coins"], 20)
        self.assertGreaterEqual(res["n_aligned_coin_hours"], 90)
        self.assertGreater(
            res["stress_oct10"]["median_implied_lvr_bp_day"],
            res["calm_oct09"]["median_implied_lvr_bp_day"],
        )
        self.assertGreater(res["corr_log_lvr_vs_log_disloc"], 0.50)
        self.assertGreater(res["top_decile_to_bottom_half_disloc_ratio"], 5.0)


if __name__ == "__main__":
    unittest.main()
