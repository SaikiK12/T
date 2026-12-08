import json
import unittest
from pathlib import Path

from scripts import live_paper_trader as lpt
from scripts import prove_best_edge as pbe

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestBestEdgeProofMath(unittest.TestCase):
    def test_newey_west_tstat_positive_and_zero(self) -> None:
        pos = [2.0, 2.5, 1.8, 2.2, 2.4, 1.9, 2.3, 2.1] * 5
        t_pos = pbe.newey_west_tstat(pos, max_lag=5)
        self.assertGreater(t_pos, 10.0)
        flat_zero = [0.0] * 20
        self.assertEqual(pbe.newey_west_tstat(flat_zero, max_lag=5), 0.0)

    def test_dsr_strictly_below_psr_for_multiple_trials(self) -> None:
        psr = pbe.deflated_sharpe_ratio(0.20, 106, 0.0, 3.0, n_trials=1, sr_trial_std_daily=0.0)
        dsr = pbe.deflated_sharpe_ratio(0.20, 106, 0.0, 3.0, n_trials=7, sr_trial_std_daily=0.08)
        self.assertGreater(psr, dsr)
        self.assertGreater(psr, 0.90)

    def test_summarize_daily_bp_applies_mtm_stress_and_carver(self) -> None:
        gross = [2.5] * 100
        cost = [0.2] * 100
        res = pbe.summarize_daily_bp(gross, cost, n_trials=7, sr_trial_std_daily=0.08, realistic_mtm_sd_bp=10.0)
        self.assertAlmostEqual(res["net_1x"]["bp_day"], 2.3, places=2)
        self.assertAlmostEqual(res["net_2x"]["bp_day"], 2.1, places=2)
        self.assertAlmostEqual(res["net_3x"]["bp_day"], 1.9, places=2)
        self.assertTrue(res["net_2x"]["carver_pass"])
        self.assertTrue(res["net_3x"]["beats_venue_bar_1_52"])
        # Stressed MtM SD prevents fake infinite Sharpe on constant APY stream
        self.assertLess(res["net_2x"]["sharpe_ann"], 5.0)
        self.assertGreater(res["net_2x"]["sharpe_ann"], 3.0)


class TestLivePaperEnginePureLogic(unittest.TestCase):
    def test_hard_safety_invariants(self) -> None:
        self.assertFalse(lpt.REAL_ORDERS_ENABLED)
        self.assertTrue(lpt.OWNER_APPROVAL_REQUIRED)

    def test_l2_book_walker_handles_unsorted_kraken_bids(self) -> None:
        # Kraken Futures can return bids ascending (lowest price first)
        unsorted_bids = [(1.0, 5000.0), (99.5, 5.0), (100.0, 10.0)]
        asks = [(100.2, 10.0), (100.5, 20.0)]
        sell_res = lpt.compute_leg_execution_cost_bp(unsorted_bids, asks, notional_usd=500.0, side="sell", taker_fee_bp=5.0)
        self.assertAlmostEqual(sell_res["best_bid"], 100.0, places=4)
        self.assertAlmostEqual(sell_res["best_ask"], 100.2, places=4)
        self.assertAlmostEqual(sell_res["fill_px"], 100.0, places=4)
        self.assertLess(sell_res["book_cost_bp"], 15.0)
        self.assertGreater(sell_res["total_side_cost_bp"], 10.0)

    def test_r526_unit_mismatch_and_carver_gate(self) -> None:
        # 1000x unit mismatch must be rejected
        bad_unit = lpt.check_r526_and_carver_gate(1000.0, 1.0, spread_apr_pct=80.0, round_trip_cost_1x_bp=20.0)
        self.assertFalse(bad_unit["passed"])
        self.assertIn("unit_mismatch", bad_unit["reason"])

        # > 200 bp price disagreement must fail R526 agree
        bad_agree = lpt.check_r526_and_carver_gate(103.0, 100.0, spread_apr_pct=80.0, round_trip_cost_1x_bp=20.0)
        self.assertFalse(bad_agree["passed"])
        self.assertIn("r526_agree_fail", bad_agree["reason"])

        # Excessive RT cost fails Carver 1/3
        bad_cost = lpt.check_r526_and_carver_gate(100.0, 100.05, spread_apr_pct=25.0, round_trip_cost_1x_bp=60.0)
        self.assertFalse(bad_cost["passed"])
        self.assertEqual(bad_cost["reason"], "carver_1_3_fail")

        # Clean high-spread low-cost trade passes
        good = lpt.check_r526_and_carver_gate(100.0, 100.05, spread_apr_pct=45.0, round_trip_cost_1x_bp=30.0)
        self.assertTrue(good["passed"])
        self.assertEqual(good["reason"], "PASS")

    def test_kill_switches_trigger_on_drawdown(self) -> None:
        ok = lpt.evaluate_kill_switches({"initial_capital_eur": 2000.0, "nav_2x_eur": 1995.0, "positions": []})
        self.assertEqual(ok["status"], "OK")
        r509_hit = lpt.evaluate_kill_switches({"initial_capital_eur": 2000.0, "nav_2x_eur": 1930.0, "positions": []})
        self.assertEqual(r509_hit["status"], "ALERT")
        self.assertTrue(any("R509_KILL_SWITCH" in a for a in r509_hit["alerts"]))


class TestLiveArtifactsAndEmpiricalProof(unittest.TestCase):
    def test_empirical_proof_report_clears_3x_venue_bar(self) -> None:
        self.assertTrue(pbe.PROOF_REPORT_JSON.exists(), "Run scripts/prove_best_edge.py first")
        rep = json.loads(pbe.PROOF_REPORT_JSON.read_text(encoding="utf-8"))
        self.assertGreaterEqual(rep["eval_days"], 90)
        core = rep["strategies"]["composite_best_edge_core"]
        aw = rep["strategies"]["composite_all_weather_3payer"]
        self.assertTrue(core["net_2x"]["carver_pass"])
        self.assertTrue(core["net_3x"]["beats_venue_bar_1_52"])
        self.assertTrue(aw["net_2x"]["carver_pass"])
        self.assertTrue(aw["net_3x"]["beats_venue_bar_1_52"])
        self.assertTrue(rep["strategies"]["sleeve_c_house_vaults_hedged"]["meta"]["excludes_sealed_hlp_llp"])

    def test_live_paper_state_and_hash_chained_journal(self) -> None:
        self.assertTrue(lpt.STATE_PATH.exists(), "Run scripts/live_paper_trader.py --tick first")
        state = json.loads(lpt.STATE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(state["mode"], "PAPER_ONLY")
        self.assertFalse(state["real_orders_enabled"])
        self.assertGreaterEqual(state["tick_count"], 2)
        self.assertGreaterEqual(len(state["positions"]), 5)
        rr = state["live_run_rate"]
        self.assertIsInstance(rr["beats_venue_bar_1_52_at_2x"], bool)
        self.assertGreaterEqual(rr["net_1x_bp_day"], rr["net_2x_bp_day"])
        self.assertGreaterEqual(rr["net_2x_bp_day"], rr["net_3x_bp_day"])
        self.assertEqual(state["kill_switches"]["status"], "OK")

        chain = lpt.verify_journal_chain()
        self.assertTrue(chain["exists"])
        self.assertTrue(chain["valid"])
        self.assertGreaterEqual(chain["entries"], 3)


if __name__ == "__main__":
    unittest.main()
