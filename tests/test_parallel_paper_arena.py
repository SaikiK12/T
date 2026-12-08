#!/usr/bin/env python3
"""
Unit & Artifact Integrity Tests for the 12-Lane Parallel Live Paper Trading Arena.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import parallel_paper_arena as arena  # noqa: E402


class TestParallelArenaPureLogic(unittest.TestCase):
    def test_hard_safety_invariants(self) -> None:
        self.assertFalse(arena.REAL_ORDERS_ENABLED)
        self.assertTrue(arena.OWNER_APPROVAL_REQUIRED)
        self.assertEqual(len(arena.LANE_SPECS), 12)

    def test_rank_arena_lanes_prefers_higher_net_2x_and_penalizes_kill_alert(self) -> None:
        lanes = [
            {
                "id": "LANE_LOW",
                "live_run_rate": {"net_2x_bp_day": 1.2},
                "realized_net_2x_bp_day": 0.0,
                "elapsed_paper_days": 0.0,
                "max_drawdown_2x_pct": 0.1,
                "cumulative_net_2x_pct": 0.0,
                "kill_switch_status": "OK",
            },
            {
                "id": "LANE_HIGH_OK",
                "live_run_rate": {"net_2x_bp_day": 4.2},
                "realized_net_2x_bp_day": 0.0,
                "elapsed_paper_days": 0.0,
                "max_drawdown_2x_pct": 0.2,
                "cumulative_net_2x_pct": 0.05,
                "kill_switch_status": "OK",
            },
            {
                "id": "LANE_HIGH_KILLED",
                "live_run_rate": {"net_2x_bp_day": 9.5},
                "realized_net_2x_bp_day": -5.0,
                "elapsed_paper_days": 1.0,
                "max_drawdown_2x_pct": 4.5,
                "cumulative_net_2x_pct": -3.5,
                "kill_switch_status": "ALERT",
            },
        ]
        ranked = arena.rank_arena_lanes(lanes)
        self.assertEqual([r["id"] for r in ranked], ["LANE_HIGH_OK", "LANE_LOW", "LANE_HIGH_KILLED"])
        self.assertEqual([r["rank"] for r in ranked], [1, 2, 3])
        self.assertAlmostEqual(ranked[0]["excess_over_venue_bar_2x_bp_day"], 4.2 - 1.52, places=2)

    def test_select_deep_carry_slots_enforces_r526_and_carver_hysteresis(self) -> None:
        spreads = [
            {"symbol": "BAD_R526", "short_venue": "HL", "long_venue": "KF", "short_mark": 100.0, "long_mark": 105.0, "spread_bp_day": 20.0, "spread_apr_pct": 73.0, "rt_fee_bp": 10.6, "r526_ok": False},
            {"symbol": "UNI", "short_venue": "HL", "long_venue": "KF", "short_mark": 10.0, "long_mark": 10.001, "spread_bp_day": 6.0, "spread_apr_pct": 21.9, "rt_fee_bp": 10.6, "r526_ok": True},
            {"symbol": "AAVE", "short_venue": "LT", "long_venue": "KF", "short_mark": 200.0, "long_mark": 200.1, "spread_bp_day": 3.2, "spread_apr_pct": 11.68, "rt_fee_bp": 5.8, "r526_ok": True},
            {"symbol": "BTC", "short_venue": "HL", "long_venue": "LT", "short_mark": 90000.0, "long_mark": 90010.0, "spread_bp_day": 2.0, "spread_apr_pct": 7.3, "rt_fee_bp": 4.8, "r526_ok": True},
        ]
        # Initial entry must skip BAD_R526 and enter UNI + AAVE
        slots1, ev1 = arena.select_deep_carry_slots(spreads, [], n_slots=2)
        self.assertEqual([s["symbol"] for s in slots1], ["UNI", "AAVE"])
        self.assertEqual(len(ev1), 2)

        # Small challenger improvement below 4.5x RT fee must NOT trigger churn
        spreads_small_bump = [
            *spreads,
            {"symbol": "SOL", "short_venue": "LT", "long_venue": "HL", "short_mark": 150.0, "long_mark": 150.05, "spread_bp_day": 4.2, "spread_apr_pct": 15.33, "rt_fee_bp": 4.8, "r526_ok": True},
        ]
        slots2, ev2 = arena.select_deep_carry_slots(spreads_small_bump, slots1, n_slots=2, hysteresis_mult=4.5)
        self.assertEqual(sorted(s["symbol"] for s in slots2), ["AAVE", "UNI"])
        self.assertEqual(len(ev2), 0)

    def test_compute_basis_mtm_eur_delta_neutral_sign(self) -> None:
        # Short drops 1% (+1%), long drops 1% (-1%) -> pure delta neutral = 0.0
        self.assertAlmostEqual(arena.compute_basis_mtm_eur(1000.0, 100.0, 99.0, 100.0, 99.0), 0.0, places=6)
        # Short drops 2% while long drops 1% -> +1% convergence gain = +10.0 EUR
        self.assertAlmostEqual(arena.compute_basis_mtm_eur(1000.0, 100.0, 98.0, 100.0, 99.0), 10.0, places=6)


class TestParallelArenaArtifactIntegrity(unittest.TestCase):
    def test_arena_state_and_hash_chained_journal_valid(self) -> None:
        self.assertTrue(arena.ARENA_STATE_PATH.exists(), "parallel_arena_state.json missing")
        state = json.loads(arena.ARENA_STATE_PATH.read_text(encoding="utf-8"))
        self.assertFalse(state["real_orders_enabled"])
        self.assertEqual(state["summary"]["lanes_total"], 12)
        self.assertEqual(len(state["leaderboard"]), 12)
        self.assertGreaterEqual(state["tick_count"], 1)
        self.assertEqual(state["summary"]["r526_admitted_venues"], ["HL", "KF", "LT"])
        self.assertEqual(state["summary"]["r526_rejected_venues"], ["DX"])

        # Every lane must report 1x, 2x, 3x run-rates & NAVs
        for lane in state["leaderboard"]:
            rr = lane["live_run_rate"]
            for field in ("net_1x_bp_day", "net_2x_bp_day", "net_3x_bp_day"):
                self.assertIsNotNone(rr[field])
            self.assertGreaterEqual(lane["nav_1x_eur"], lane["nav_2x_eur"])
            self.assertGreaterEqual(lane["nav_2x_eur"], lane["nav_3x_eur"])

        chain = arena.verify_arena_journal_chain()
        self.assertTrue(chain["exists"])
        self.assertTrue(chain["valid"])
        self.assertGreaterEqual(chain["entries"], 1)


if __name__ == "__main__":
    unittest.main()
