"""Unit & artifact-integrity tests for repo completeness audit and five-family extensions."""

import json
import unittest
from pathlib import Path

from scripts import five_family_extension_lab as ffel
from scripts import repo_completeness_audit as rca

REPO_ROOT = Path(__file__).resolve().parents[1]
AUDIT_JSON = REPO_ROOT / "paper_ledger" / "repo_completeness_audit.json"
EXT_JSON = REPO_ROOT / "paper_ledger" / "five_family_extension_report.json"
MASTER_MD = REPO_ROOT / "docs" / "archive" / "MASTER_REPO_CATALOG_20261208.md"
MONOGRAPH_MD = REPO_ROOT / "docs" / "archive" / "five_family_research_extensions_20261208.md"


class TestFiveFamilyPureMath(unittest.TestCase):
    def test_maker_expected_cost_bp_decreases_with_fill_prob(self) -> None:
        c_low_fill = ffel.maker_expected_cost_bp(1.5, 4.5, 0.5, 30.0, fill_prob=0.2)
        c_high_fill = ffel.maker_expected_cost_bp(1.5, 4.5, 0.5, 30.0, fill_prob=0.9)
        self.assertGreater(c_low_fill, c_high_fill)
        self.assertGreaterEqual(c_high_fill, 0.0)

    def test_brunnermeier_pedersen_leverage_cap_monotonic(self) -> None:
        cap_calm = ffel.brunnermeier_pedersen_leverage_cap(0.08, 0.005)
        cap_stress = ffel.brunnermeier_pedersen_leverage_cap(0.25, 0.03)
        self.assertGreater(cap_calm, cap_stress)
        self.assertGreaterEqual(cap_stress, 0.5)
        self.assertLessEqual(cap_calm, 3.0)

    def test_thorp_empirical_shrinkage_bounds(self) -> None:
        self.assertEqual(ffel.thorp_empirical_shrinkage(-1.5), 0.0)
        self.assertEqual(ffel.thorp_empirical_shrinkage(0.0), 0.0)
        self.assertAlmostEqual(ffel.thorp_empirical_shrinkage(1.0), 0.5, places=6)
        self.assertAlmostEqual(ffel.thorp_empirical_shrinkage(3.0), 0.9, places=6)

    def test_cdar_drawdown_throttle_ramp(self) -> None:
        self.assertEqual(ffel.cdar_drawdown_throttle(0.01, soft_dd=0.03, hard_dd=0.08), 1.0)
        self.assertEqual(ffel.cdar_drawdown_throttle(0.10, soft_dd=0.03, hard_dd=0.08), 0.20)
        mid = ffel.cdar_drawdown_throttle(0.055, soft_dd=0.03, hard_dd=0.08)
        self.assertAlmostEqual(mid, 0.60, places=6)

    def test_lst_fair_value_discount_detects_depeg(self) -> None:
        # Smooth upward accrual to ~1.10 then sudden 100bp drop to 1.089
        px = [1.08 + 0.0001 * i for i in range(180)]
        px[-1] = px[-2] * 0.99
        disc_bp = ffel.lst_fair_value_discount_bp(px, len(px) - 1, lookback=168)
        self.assertLess(disc_bp, -80.0)

    def test_garleanu_pedersen_step_caps_gross_and_partial_adjusts(self) -> None:
        nxt = ffel.garleanu_pedersen_multi_sleeve_step([0.5, 0.0], [1.0, 0.5], trading_rate=0.5, max_gross=1.0)
        self.assertAlmostEqual(sum(abs(x) for x in nxt), 1.0, places=6)
        self.assertGreater(nxt[0], nxt[1])


class TestRepoAuditAndArtifactsIntegrity(unittest.TestCase):
    def test_repo_completeness_audit_reconciles_all_169_methods(self) -> None:
        self.assertTrue(AUDIT_JSON.exists())
        self.assertTrue(MASTER_MD.exists())
        rep = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
        self.assertTrue(rep["non_destructive"])
        self.assertFalse(rep["real_orders_enabled"])
        self.assertEqual(rep["summary"]["methods_total"], 169)
        self.assertEqual(rep["methods_queue"]["by_status"]["TESTED"], 49)
        self.assertEqual(rep["methods_queue"]["by_status"]["PARTIAL"], 24)
        self.assertEqual(rep["methods_queue"]["by_status"]["UNTESTED"], 26)
        self.assertEqual(rep["methods_queue"]["by_status"]["BLOCKED"], 59)
        self.assertEqual(rep["methods_queue"]["by_status"]["N/A"], 11)
        self.assertEqual(rep["summary"]["materialized_experiment_lanes"], 2)
        self.assertGreaterEqual(rep["summary"]["gaps_identified"], 7)

    def test_five_family_report_enforces_safety_and_honest_verdicts(self) -> None:
        self.assertTrue(EXT_JSON.exists())
        self.assertTrue(MONOGRAPH_MD.exists())
        rep = json.loads(EXT_JSON.read_text(encoding="utf-8"))
        self.assertFalse(rep["real_orders_enabled"])
        self.assertEqual(rep["cumulative_trials_M"], 56)

        # Family 1 Upgraded EEA 3-Venue Safe-Cap clears 1.52 bp/d venue hurdle at 1x & 2x with d=1 lag!
        f1_cap = rep["family1_eea_carry"]["trials"]["F1_T4_EEA3_SafeLeverageCap_d1"]
        self.assertGreater(f1_cap["full"]["net_1x_bp_day"], 1.52)
        self.assertGreater(f1_cap["full"]["net_2x_bp_day"], 1.52)
        self.assertGreater(f1_cap["full"]["dsr_1x"], 0.90)
        self.assertGreater(f1_cap["oos"]["net_1x_bp_day"], 1.0)
        self.assertLess(f1_cap["full"]["max_dd_1x_pct"], 2.0)

        # Family 2 & Family 3 honest NULLs recorded (zero maturity-mismatch or calendar illusions)
        board = {r["trial"]: r["verdict"] for r in rep["verdict_board"]}
        self.assertEqual(board["F2_T1_30dMatched_Unconditional_VRP"], "KILLED_NULL")
        self.assertEqual(board["F3_T1_CME_WeekendGap_Fade"], "KILLED_NULL")
        self.assertEqual(board["F4_T4_Boros_FixedRate_FundingLock_Overlay"], "STYLIZED_MODEL_ONLY")

        # Family 5 Risk-Parity Multi-Sleeve clears venue hurdle with low drawdown & high DSR
        f5_ex = rep["family5_unified_allocator"]["trials"]["F5_T2_GP_InvVol_ThorpKelly_CDaR_Excess"]
        f5_dep = rep["family5_unified_allocator"]["trials"]["F5_T3_EEA_Deployable_WithIdleCash"]
        self.assertGreater(f5_ex["full"]["net_1x_bp_day"], 1.52)
        self.assertGreater(f5_dep["full"]["net_1x_bp_day"], 2.0)
        self.assertLess(f5_dep["full"]["max_dd_1x_pct"], 2.0)
        self.assertGreater(f5_dep["full"]["dsr_1x"], 0.85)


if __name__ == "__main__":
    unittest.main()
