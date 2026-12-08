"""Unit and live-data tests for scripts/verify_100_enhancements.py and the 100-enhancement catalog."""

from __future__ import annotations

import math
import unittest

from scripts import verify_100_enhancements as v100


class TestMathAndDSR(unittest.TestCase):
    def test_norm_cdf_and_ppf_inverse(self) -> None:
        for p in (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99):
            z = v100.norm_ppf(p)
            self.assertAlmostEqual(v100.norm_cdf(z), p, places=6)

    def test_dsr_monotonically_decreases_with_trials(self) -> None:
        d1 = v100.deflated_sharpe_ratio(1.5, n_days=365, n_trials=1, sr_trial_std_daily=0.04)["dsr"]
        d10 = v100.deflated_sharpe_ratio(1.5, n_days=365, n_trials=10, sr_trial_std_daily=0.04)["dsr"]
        d100 = v100.deflated_sharpe_ratio(1.5, n_days=365, n_trials=100, sr_trial_std_daily=0.04)["dsr"]
        self.assertGreater(d1, d10)
        self.assertGreater(d10, d100)
        self.assertGreater(d1, 0.90)


class TestLiveP0Benchmarks(unittest.TestCase):
    def test_p0_1_downside_only_throttle_beats_naive_mm_and_unmanaged(self) -> None:
        res = v100.test_downside_only_vol_throttle(min_months=5)
        self.assertTrue(res["downside_throttle_beats_naive_mm_sharpe_3x"])
        self.assertTrue(res["downside_throttle_cuts_dd_vs_both"])
        u_sh = res["strategies"]["unmanaged_ew"]["cost_3x_15.0bp"]["sharpe"]
        d_sh = res["strategies"]["downside_only_throttle_1x"]["cost_3x_15.0bp"]["sharpe"]
        self.assertGreater(d_sh, u_sh)

    def test_p0_2_drift_band_vs_monthly_rebalancing(self) -> None:
        res = v100.test_drift_band_rebalancing(min_months=5)
        mo_3x = res["policies"]["calendar_monthly_30d"]["cost_3x_15.0bp"]["geom_ann_pct"]
        bh_3x = res["policies"]["buy_and_hold"]["cost_3x_15.0bp"]["geom_ann_pct"]
        self.assertGreater(mo_3x, bh_3x)
        self.assertGreater(res["policies"]["calendar_monthly_30d"]["rebalance_events"], 0)

    def test_p0_3_five_venue_stress_scanner_r526_guarded(self) -> None:
        res = v100.test_five_venue_stress_dislocations()
        self.assertEqual(res["reference_venue"], "binance")
        for venue in ("hyperliquid", "gate", "kucoin", "mexc"):
            v = res["venues"][venue]
            self.assertGreater(v["coins_matched"], 0)
            self.assertGreater(v["stress_p95_bp"], v["calm_p95_bp"])
            # R526 guard must eliminate 69,000 bp (1000x) fake calm spreads
            self.assertLess(v["calm_p95_bp"], 500.0)
        # Confirm unit mismatches were actually caught and filtered on Gate & MEXC
        self.assertGreaterEqual(res["venues"]["gate"]["unit_mismatches_filtered"], 1)
        self.assertGreaterEqual(res["venues"]["mexc"]["unit_mismatches_filtered"], 1)

    def test_p0_4_dsr_and_carver_audit(self) -> None:
        res = v100.test_dsr_and_carver_gate_cells()
        self.assertGreater(res["oos_total_rows"], 500)
        self.assertGreater(res["pass_carver_and_152bp_2x_hurdle"], 200)
        self.assertGreater(res["survive_psr_ge_95_m1"], 50)
        # Multiple testing penalty strictly reduces survivors
        self.assertLessEqual(res["survive_dsr_ge_95_m10"], res["survive_psr_ge_95_m1"])
        self.assertTrue(math.isfinite(res["empirical_sr_trial_std_annual"]))

    def test_p0_5_repo_hygiene_and_exact_100_enhancements_catalog(self) -> None:
        res = v100.audit_repo_hygiene_and_catalog()
        self.assertEqual(res["prereg_sha256_valid"], res["prereg_sha256_checked"])
        self.assertGreaterEqual(res["prereg_sha256_checked"], 2)
        self.assertEqual(res["provenance_json_valid"], res["provenance_json_total"])
        self.assertGreaterEqual(res["provenance_json_total"], 60)
        cat = res["catalog_check"]
        self.assertTrue(cat["present"])
        self.assertEqual(cat["total_items"], 100)
        self.assertEqual(cat["unique_ids"], 100)
        self.assertEqual(cat["axes_count"], 10)
        self.assertTrue(cat["exact_100_contiguous"])
        self.assertEqual(cat["first_id"], "E001")
        self.assertEqual(cat["last_id"], "E100")


if __name__ == "__main__":
    unittest.main()
