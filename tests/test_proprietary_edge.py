"""Unit and artifact-integrity tests for scripts/proprietary_edge_lab.py."""

import json
import math
import unittest
from pathlib import Path

from scripts import proprietary_edge_lab as pel

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = REPO_ROOT / "paper_ledger" / "proprietary_edge_report.json"


class TestProprietaryEdgeMath(unittest.TestCase):
    def test_binance_clamp_funding_pred(self) -> None:
        # Within +/- 5bp of interest rate (1bp) -> clamped exactly to i0 = 1bp
        self.assertAlmostEqual(pel.binance_clamp_funding_pred(0.0001), 0.0001, places=10)
        self.assertAlmostEqual(pel.binance_clamp_funding_pred(0.0005), 0.0001, places=10)
        self.assertAlmostEqual(pel.binance_clamp_funding_pred(-0.0003), 0.0001, places=10)
        # Above +6bp -> prem - 5bp
        self.assertAlmostEqual(pel.binance_clamp_funding_pred(0.0010), 0.0005, places=10)
        # Below -4bp -> prem + 5bp
        self.assertAlmostEqual(pel.binance_clamp_funding_pred(-0.0010), -0.0005, places=10)

    def test_newey_west_tstat_direction(self) -> None:
        pos = [0.001 + (0.0002 if i % 2 == 0 else -0.0001) for i in range(60)]
        neg = [-x for x in pos]
        self.assertGreater(pel.newey_west_tstat(pos, max_lag=5), 5.0)
        self.assertLess(pel.newey_west_tstat(neg, max_lag=5), -5.0)
        self.assertEqual(pel.newey_west_tstat([0.0] * 30), 0.0)

    def test_dsr_monotonically_penalizes_more_trials(self) -> None:
        # Moderate positive Sharpe daily stream where DSR is strictly between 0 and 1
        rets = [0.0012 if i % 3 != 0 else -0.0015 for i in range(200)]
        psr1, dsr1 = pel.psr_and_dsr(rets, num_trials=1)
        psr10, dsr10 = pel.psr_and_dsr(rets, num_trials=10)
        psr50, dsr50 = pel.psr_and_dsr(rets, num_trials=50)
        self.assertAlmostEqual(psr1, psr10, places=8)
        self.assertAlmostEqual(psr10, psr50, places=8)
        self.assertGreaterEqual(dsr1, dsr10)
        self.assertGreater(dsr10, dsr50)

    def test_max_drawdown_exact(self) -> None:
        # +10%, -20%, +5% -> peak 1.10, trough 0.88 -> drawdown = 0.20
        dd = pel.max_drawdown([0.10, -0.20, 0.05])
        self.assertAlmostEqual(dd, 0.20, places=8)


EIGHT_H_MS = 8 * 3600 * 1000


class TestProprietaryFormulasSynthetic(unittest.TestCase):
    def _build_synthetic_xvenue_bundle(
        self,
        n_bars: int = 180,
        adverse_basis: bool = False,
        hl_fund: float = 0.0003,
        kf_fund: float = 0.0,
    ) -> dict:
        start_ms = pel.XVENUE_SPLIT_MS - (n_bars // 2) * EIGHT_H_MS
        ts = [start_ms + i * EIGHT_H_MS for i in range(n_bars)]
        p_kf = [100.0] * n_bars
        # Non-adverse for Short HL / Long KF means P_hl >= P_kf; adverse means P_hl < P_kf
        p_hl = [99.5 if adverse_basis else 100.2] * n_bars
        p_bn = [100.0] * n_bars
        zero_f = [0.0] * n_bars
        return {
            "n_bars": n_bars,
            "timestamps": ts,
            "coins": ["BTC"],
            "data": {
                "BTC": {
                    "hl_o": p_hl,
                    "hl_c": p_hl,
                    "hl_f": [hl_fund] * n_bars,
                    "kf_o": p_kf,
                    "kf_c": p_kf,
                    "kf_f": [kf_fund] * n_bars,
                    "bn_o": p_bn,
                    "bn_c": p_bn,
                    "bn_f": zero_f,
                }
            },
        }

    def test_persist_fbc_basis_gate_blocks_adverse_entry_and_collects_exact_funding(self) -> None:
        # Adverse entry basis (P_hl < P_kf while f_hl > f_kf) must stay completely flat
        xv_blocked = self._build_synthetic_xvenue_bundle(adverse_basis=True, hl_fund=0.0003, kf_fund=0.0)
        res_blocked = pel.run_r3_persist_fbc(
            xv_blocked, venue_pairs=[("hl", "kf")], exec_delay_bars=1, num_trials_dsr=28
        )
        self.assertAlmostEqual(res_blocked["full"]["funding_bp_day"], 0.0, places=6)
        self.assertAlmostEqual(res_blocked["full"]["daily_turnover"], 0.0, places=6)

        # Non-adverse basis (P_hl >= P_kf) opens Short HL / Long KF at w=0.25 and collects
        # exact funding per bar = -qa * ca * fa = +0.25 * 0.0003 = +0.75 bp/bar = +2.25 bp/day
        xv_open = self._build_synthetic_xvenue_bundle(adverse_basis=False, hl_fund=0.0003, kf_fund=0.0)
        res_open = pel.run_r3_persist_fbc(
            xv_open, venue_pairs=[("hl", "kf")], exec_delay_bars=1, num_trials_dsr=28
        )
        self.assertAlmostEqual(res_open["full"]["price_basis_bp_day"], 0.0, places=5)
        self.assertAlmostEqual(res_open["full"]["funding_bp_day"], 2.25, places=1)
        self.assertGreater(res_open["full"]["net_2x_bp_day"], 2.0)

    def test_dsv_controller_drops_to_zero_in_crash_regime(self) -> None:
        n_bars = 200
        start_ms = pel.SPLIT_MS - 120 * EIGHT_H_MS
        ts = [start_ms + i * EIGHT_H_MS for i in range(n_bars)]
        # Persistent crash regime: alternating -3% / +0.2% returns + deeply negative perp basis (-12bp)
        so, sc, po, pc = [], [], [], []
        px = 100.0
        for i in range(n_bars):
            so.append(px)
            nxt = px * (0.97 if i % 2 == 0 else 1.002)
            sc.append(nxt)
            po.append(px * 0.9988)
            pc.append(nxt * 0.9988)
            px = nxt
        bundle = {
            "n_bars": n_bars,
            "timestamps": ts,
            "universe": ["BTCUSDT"],
            "coins": {
                "BTCUSDT": {
                    "so": so,
                    "sc": sc,
                    "po": po,
                    "pc": pc,
                    "sqv": [1e6] * n_bars,
                    "stb": [5e5] * n_bars,
                    "pqv": [1e6] * n_bars,
                    "ptb": [5e5] * n_bars,
                    "prc": [-0.0012] * n_bars,
                    "fr": [-0.0002] * n_bars,
                }
            },
        }
        feats = pel.precompute_features(bundle)
        res = pel.run_r3_dsv_cross_basket(bundle, feats, ["BTCUSDT"], exec_delay_bars=1, num_trials_dsr=28)
        # Crash floor (R_SV > 1.35 and median basis < -6bp) must flatten exposure to 0.0
        self.assertEqual(res["full"]["avg_exposure"], 0.0)


class TestProprietaryEdgeReportIntegrity(unittest.TestCase):
    def test_report_artifact_exists_and_passes_adversarial_bars(self) -> None:
        self.assertTrue(REPORT_PATH.exists(), f"Missing {REPORT_PATH}")
        report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
        self.assertEqual(report["total_trials_M"], 28)

        # Crown Jewel ALL3 with 8h execution lag (d=1) must pass Discovery, OOS, and Full 2026 across 1x/2x/3x
        all3_d1 = report["round3_results"]["R3_PersistFBC_ALL3_d1_8hLag"]
        for split in ("discovery", "oos", "full"):
            self.assertGreater(all3_d1[split]["net_1x_bp_day"], 0.5)
            self.assertGreater(all3_d1[split]["net_2x_bp_day"], 0.4)
            self.assertGreater(all3_d1[split]["net_3x_bp_day"], 0.3)
        self.assertGreater(all3_d1["full"]["dsr_1x"], 0.95)
        self.assertGreater(all3_d1["full"]["dsr_2x"], 0.90)
        self.assertLess(abs(all3_d1["full"]["btc_beta"]), 0.02)

        # 100% France/EEA HL x KF variant with 8h lag (d=1) must stay positive across 1x/2x/3x in OOS & Full
        eea_d1 = report["round3_results"]["R3_PersistFBC_HL_KF_EEA_d1_8hLag"]
        for split in ("discovery", "oos", "full"):
            self.assertGreater(eea_d1[split]["net_1x_bp_day"], 0.25)
            self.assertGreater(eea_d1[split]["net_2x_bp_day"], 0.15)
            self.assertGreater(eea_d1[split]["net_3x_bp_day"], 0.05)
        self.assertGreater(eea_d1["full"]["dsr_1x"], 0.90)

        # Continuity audit must flag Kraken's 0% open-vs-prev-close gap that killed R2_F3b
        cont = report["adversarial_critic"]["open_vs_prev_close_continuity"]
        self.assertEqual(cont["xvenue_BTC_kf"]["pct_nonzero_gap"], 0.0)
        self.assertLess(
            report["adversarial_critic"]["delay1_R2_F3b_XVenue_HL_KF_StaleCheck"]["full"]["net_1x_bp_day"],
            0.0,
        )

        # DSV Controller must generate positive vol-matched timing alpha across all 3 baskets
        for k in ("R3_DSV_BTC_ONLY_d1_8hLag", "R3_DSV_TOP3_d0", "R3_DSV_ALL16_d1_8hLag"):
            ta_full = report["round3_results"][k]["full"]["vol_matched_passive"]["timing_alpha_bp_day"]
            ta_oos = report["round3_results"][k]["oos"]["vol_matched_passive"]["timing_alpha_bp_day"]
            self.assertGreater(ta_full, 1.5, f"Expected positive full timing alpha for {k}")
            self.assertGreater(ta_oos, 2.0, f"Expected positive OOS timing alpha for {k}")


if __name__ == "__main__":
    unittest.main()
