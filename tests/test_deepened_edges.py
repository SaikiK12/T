#!/usr/bin/env python3
"""
Unit & Artifact Integrity Tests for the Deepened Edges Empirical Lab (M = 92).
Tests decoupled pure math primitives + verifies paper_ledger/deepened_edges_report.json invariants.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import deepened_edges_lab as deep  # noqa: E402


class TestDeepenedPureMath(unittest.TestCase):
    def test_ar1_persistence_forecast_shrinks_noisy_spike_and_tracks_persistent_series(self) -> None:
        # Persistent upward-drifting spread should have high rho and forecast near tail
        persistent = [0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.7, 1.9, 2.1, 2.3]
        f_pers, rho_pers = deep.ar1_persistence_forecast(persistent, shrinkage=0.85)
        self.assertGreater(rho_pers, 0.85)
        self.assertGreater(f_pers, 1.9)

        # Alternating mean-reverting series has negative sample autocorrelation -> clamped to rho=0.0
        oscillating = [1.0, -1.0, 1.0, -1.0, 1.0, -1.0, 1.0, -1.0, 1.0, 4.0]
        f_osc, rho_osc = deep.ar1_persistence_forecast(oscillating, shrinkage=0.85)
        self.assertEqual(rho_osc, 0.0)
        self.assertLess(f_osc, 1.0)

    def test_m031_fat_tail_safe_leverage_cap_bounds(self) -> None:
        # Normal 1% basis gap & 20% 1d shock with 2x fat-tail buffer -> bounded <= 2.5x
        j_clean = deep.m031_fat_tail_safe_leverage_cap(
            max_observed_1d_basis_gap_frac=0.010,
            max_observed_1d_coin_move_frac=0.20,
            fat_tail_buffer_mult=2.0,
            mmr_frac=0.015,
            hard_cap=2.40,
        )
        self.assertGreaterEqual(j_clean, 2.0)
        self.assertLessEqual(j_clean, 2.40)

        # Severe 5% basis blowout must slash leverage toward 1.0x
        j_blowout = deep.m031_fat_tail_safe_leverage_cap(
            max_observed_1d_basis_gap_frac=0.050,
            max_observed_1d_coin_move_frac=0.20,
            fat_tail_buffer_mult=2.0,
            mmr_frac=0.015,
            hard_cap=2.40,
        )
        self.assertEqual(j_blowout, 1.0)

    def test_m006_book_impact_drag_scales_with_sqrt_notional(self) -> None:
        drag_100k = deep.m006_book_impact_drag_bp(100_000.0, 0.25, 250_000_000.0, 0.04, n_slots=3)
        drag_400k = deep.m006_book_impact_drag_bp(400_000.0, 0.25, 250_000_000.0, 0.04, n_slots=3)
        self.assertGreater(drag_100k, 0.0)
        self.assertAlmostEqual(drag_400k / drag_100k, 2.0, places=3)
        self.assertEqual(deep.m006_book_impact_drag_bp(0.0, 0.25, 250_000_000.0, 0.04), 0.0)

    def test_cdar_throttle_multiplier_piecewise_linear(self) -> None:
        self.assertEqual(deep.cdar_throttle_multiplier(0.0), 1.0)
        self.assertEqual(deep.cdar_throttle_multiplier(3.0), 1.0)
        self.assertAlmostEqual(deep.cdar_throttle_multiplier(5.5), 0.5, places=6)
        self.assertEqual(deep.cdar_throttle_multiplier(8.0), 0.0)
        self.assertEqual(deep.cdar_throttle_multiplier(15.0), 0.0)


class TestDeepenedReportArtifact(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report_path = REPO_ROOT / "paper_ledger" / "deepened_edges_report.json"
        cls.report = json.loads(cls.report_path.read_text(encoding="utf-8"))
        cls.board = {row["id"]: row for row in cls.report["verdict_board"]}

    def test_safety_and_trial_accounting(self) -> None:
        self.assertFalse(self.report["real_orders_enabled"])
        self.assertEqual(self.report["prior_trials_M"], 80)
        self.assertEqual(self.report["new_deepening_trials"], 12)
        self.assertEqual(self.report["cumulative_trials_M"], 92)

    def test_r526_gate_admits_clean_3_venues_and_rejects_illiquid_dx(self) -> None:
        self.assertEqual(self.report["r526_admitted_venues"], ["HL", "KF", "LT"])
        self.assertEqual(self.report["r526_rejected_venues"], ["DX"])
        venues = self.report["r526_four_venue_audit"]["venues"]
        self.assertTrue(venues["HL"]["sign_and_unit_verified"])
        self.assertTrue(venues["KF"]["sign_and_unit_verified"])
        self.assertTrue(venues["LT"]["sign_and_unit_verified"])
        self.assertFalse(venues["DX"]["sign_and_unit_verified"])
        self.assertGreater(venues["DX"]["median_abs_price_gap_vs_HL_bp"], 50.0)

    def test_all_rows_report_1x_2x_3x_cost_sensitivity(self) -> None:
        for tid, row in self.board.items():
            for field in ("oos_1x_bp_day", "oos_2x_bp_day", "oos_3x_bp_day", "full_1x_bp_day", "full_2x_bp_day", "full_3x_bp_day"):
                self.assertIsNotNone(row[field], f"{tid} missing {field}")

    def test_proven_crown_jewels_and_honest_m042_null(self) -> None:
        for proven_id in (
            "D3_DEEP_3V_12C_PERSIST_HYST",
            "D4_DEEP_3V_12C_4SLOTS_HYST",
            "D5_DEEP_3V_SAFECAP_100K",
            "D7_MASTER_DEEP_PORTFOLIO_EXCESS",
            "D8_MASTER_DEEP_PORTFOLIO_TOTAL",
        ):
            row = self.board[proven_id]
            self.assertEqual(row["verdict"], "PROVEN_OOS", f"{proven_id} expected PROVEN_OOS")
            self.assertGreaterEqual(row["full_dsr_M92"], 0.80)
            self.assertGreater(row["oos_1x_bp_day"], 0.0)
            self.assertGreater(row["oos_2x_bp_day"], 0.0)
            self.assertGreater(row["oos_3x_bp_day"], 0.0)
            self.assertLess(row["full_1x_mdd_pct"], 2.0)

        # Honest negative result for Liquid-20 M042 must remain KILLED_NULL and excluded
        self.assertEqual(self.board["D6_M042_DEEP_LIQUID20_GP"]["verdict"], "KILLED_NULL")
        self.assertFalse(self.report["deepening_lift_summary"]["sleeve_C_included"])

    def test_gitignore_excludes_large_regenerable_caches(self) -> None:
        gi = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("paper_ledger/*_cache.json", gi)
        self.assertIn("node_modules/", gi)
        self.assertIn("dist/", gi)


if __name__ == "__main__":
    unittest.main()
