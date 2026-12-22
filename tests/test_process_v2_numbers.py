"""Known-answer tests for scripts/process_v2_numbers.py (the 2026-12-22 research-process review).

Every case is worked by hand in its docstring or comment; the code must reproduce it.
"""
import math
import tempfile
import unittest
from pathlib import Path

from scripts import process_v2_numbers as p


class VerdictParsing(unittest.TestCase):
    def test_bold_verdict_wins_over_an_earlier_lowercase_mention(self):
        text = "# FINDINGS\nThe registry verdict PENDING stays as appended.\n**Verdict: PASS (R391's rule)** more"
        self.assertEqual(p.findings_verdict(text), "PASS")
        self.assertEqual(p.findings_verdict("**Verdict: NULL** by the frozen rule"), "NULL")
        self.assertEqual(p.findings_verdict("no verdict line here"), "")

    def test_buckets(self):
        self.assertEqual(p.bucket("NULL"), "negative")
        self.assertEqual(p.bucket("BELOW_COST"), "negative")
        self.assertEqual(p.bucket("PASS"), "positive")
        self.assertEqual(p.bucket("WEAK"), "partial")
        self.assertEqual(p.bucket(""), "pending")
        self.assertEqual(p.bucket("DATA_PASS"), "data_pass")

    def test_gate_the_venue_is_not_gate_the_funnel(self):
        self.assertEqual(p.venues_of("Gate 0 decides on binance perps"), ["binance"])
        self.assertEqual(p.venues_of("gate 1 another venue"), ["unnamed"])
        v = p.venues_of("survivors gate+hyperliquid L14d th5% K20")
        self.assertIn("gate", v)
        self.assertIn("hyperliquid", v)
        self.assertIn("gate", p.venues_of("Cross-venue funding carry on Binance, Gate, Hyperliquid and MEXC"))

    def test_horizon_takes_the_shortest_named(self):
        self.assertEqual(p.classify("Bybit trails Binance by 1 s, 30 day carry", p.HORIZON), "seconds")
        self.assertEqual(p.classify("hold 72 h, rebalanced weekly", p.HORIZON), "intraday")
        self.assertEqual(p.classify("L30 carry book", p.HORIZON), "multi_day")
        self.assertEqual(p.classify("nothing here", p.HORIZON), "unclassified")


class CostAndOverfit(unittest.TestCase):
    def test_cost_killed_counts(self):
        cells = [  # gross 5 net -1: killed; gross 5 net 2: survives; gross -1 net -3: gross-negative; no gross
            {"lane": "a", "window": "validation", "gross_bp_day": "5", "net_bp_day": "-1", "cost_bp_day": "6"},
            {"lane": "a", "window": "discovery", "gross_bp_day": "5", "net_bp_day": "2", "cost_bp_day": "3"},
            {"lane": "b", "window": "discovery", "gross_bp_day": "-1", "net_bp_day": "-3", "cost_bp_day": "2"},
            {"lane": "c", "window": "discovery", "gross_bp_day": "", "net_bp_day": "4", "cost_bp_day": ""},
        ]
        r = p.cost_killed(cells)
        self.assertEqual(r["cells_with_gross"], 3)
        self.assertEqual(r["cells_gross_positive"], 2)
        self.assertEqual(r["cells_gross_pos_net_nonpos"], 1)
        self.assertEqual(r["share_of_gross_positive_killed_by_cost"], 0.5)
        self.assertEqual(r["oos_cells_killed"], 1)
        self.assertEqual(r["lanes_with_a_killed_cell"], 1)
        # gross/cost: 5/6, 5/3, -1/2 -> sorted [-0.5, 0.833, 1.667], median 0.833
        self.assertAlmostEqual(r["median_gross_over_cost"], 0.833, places=3)

    def test_one_split_pbo_when_the_in_sample_winner_is_last(self):
        cells = []
        for label, is_net, oos_net in (("x", 9, -2), ("y", 5, 1), ("z", 1, 3)):
            cells.append({"lane": "L", "file": "t.csv", "label": label, "window": "discovery", "net_bp_day": is_net})
            cells.append({"lane": "L", "file": "t.csv", "label": label, "window": "validation", "net_bp_day": oos_net})
        r = p.one_split_pbo(cells)
        self.assertEqual(r["tables"], 1)
        self.assertEqual(r["pbo"], 1.0)
        # best in sample is x, last of 3 out of sample: w = 1/4, logit = ln(1/3) = -1.0986
        self.assertAlmostEqual(r["tables_detail"][0]["logit"], math.log(1 / 3), places=3)

    def test_ev_per_week(self):
        # 20,000 EUR x 3% x 0.8 / 1 week = 480 EUR a year per week of work
        self.assertAlmostEqual(p.ev_per_week(3.0, 0.8, 1), 480.0)
        self.assertAlmostEqual(p.ev_per_week(4.0, 0.35, 2), 140.0)

    def test_required_gross(self):
        # 11 bp round trip + 1.52 bp/day x 1 day = 12.52 bp; x 30 days = 11 + 45.6 = 56.6 bp
        self.assertAlmostEqual(p.required_gross_bp(11, 1), 12.52)
        self.assertAlmostEqual(p.required_gross_bp(11, 30), 56.6)


class MultipleTesting(unittest.TestCase):
    def test_bonferroni_holm_bhy(self):
        self.assertAlmostEqual(p.bonferroni_t(1), 1.6449, places=4)           # z(0.95)
        self.assertAlmostEqual(p.bonferroni_t(10), 2.5758, places=4)          # z(1 - 0.005)
        self.assertAlmostEqual(p.holm_t(10, 1), p.bonferroni_t(10), places=9)
        self.assertAlmostEqual(p.holm_t(10, 10), 1.6449, places=4)            # last step: alpha / 1
        self.assertAlmostEqual(p.bhy_t(1, 1), 1.6449, places=4)               # c(1) = 1
        self.assertAlmostEqual(p.bhy_t(2, 1), 2.1280, places=3)               # 0.05 / (2 x 1.5) = 0.016667

    def test_harmonic_matches_the_sum(self):
        m = 60
        self.assertAlmostEqual(p.harmonic(m), sum(1 / i for i in range(1, m + 1)), places=6)

    def test_haircut(self):
        sr, sr_adj, hc = p.haircut_sharpe(3.0, 1.0, 1)
        self.assertAlmostEqual(hc, 0.0, places=9)
        # p = 2 x sf(3) = 0.0026998; x 10 = 0.026998; t_adj = isf(0.013499) = 2.2111; haircut = 1 - 2.2111/3
        sr, sr_adj, hc = p.haircut_sharpe(3.0, 1.0, 10)
        self.assertAlmostEqual(sr_adj, 2.2111, places=3)
        self.assertAlmostEqual(hc, 0.2630, places=3)

    def test_deflated_sharpe_known_example(self):
        """Bailey and Lopez de Prado (2014)'s worked example, by hand: annual SR 2.5 on 1,250 days (250/yr), so
        sr = 2.5/sqrt(250) = 0.15811; V = 0.5/250 = 0.002; N = 100 gives E[max] factor
        0.42278 x 2.32635 + 0.57722 x 2.68009 = 2.5305, SR0 = 0.044721 x 2.5305 = 0.11317;
        skew -3, kurt 10: den = sqrt(1 + 3 x 0.15811 + 2.25 x 0.025) = 1.23716;
        z = (0.15811 - 0.11317) x sqrt(1249) / 1.23716 = 1.2838, DSR = 0.9004."""
        d = p.deflated_sharpe(2.5 / math.sqrt(250), 1250, 100, var_sr=0.5 / 250, skew=-3.0, kurt=10.0)
        self.assertAlmostEqual(d["sr0_per_period"], 0.11317, places=4)
        self.assertAlmostEqual(d["dsr"], 0.9004, places=3)

    def test_by_year_t(self):
        r = p.by_year_t([1.0, 2.0, 3.0])  # mean 2, sd 1, t = 2 / (1/sqrt 3) = 3.4641
        self.assertAlmostEqual(r["t"], 3.46, places=2)


class PowerAndSequential(unittest.TestCase):
    def test_power_formulas(self):
        z = 1.6448536 + 0.8416212  # z(0.95) + z(0.80) = 2.4864748
        self.assertAlmostEqual(p.days_for_power(z), 365.0, places=3)
        self.assertAlmostEqual(p.mde_sharpe(365), z, places=5)
        self.assertAlmostEqual(p.power_at(1.6448536), 0.5, places=6)

    def test_e_value_known_points(self):
        self.assertAlmostEqual(p.e_value_onesided(0.0, 0, 2.0, 1.0), 1.0, places=12)   # E_0 = 1
        # S = 0 and n tau^2 = sigma^2: E = 2 sqrt(1/2) x 1 x Phi(0) = 0.70711
        self.assertAlmostEqual(p.e_value_onesided(0.0, 4, 2.0, 1.0), 0.70711, places=5)
        self.assertGreater(p.e_value_onesided(40.0, 4, 2.0, 1.0), 20)

    def test_e_process_keeps_its_level_under_the_null(self):
        r = p.simulate_e_decisions(0.0, 1.0, 0.2, 0.05, 0.2, 0.10, 400, paths=1000, seed=1)
        self.assertLessEqual(r["pass_share"], 0.07)   # Ville: P(ever >= 20) <= 5%, plus Monte Carlo noise


class ReadsAndPaths(unittest.TestCase):
    def test_reserved_reads_parse(self):
        txt = "**Reads used per sample:** 2020 2/4, Gate 2/4, MEXC-only 1/4, Kraken 1/4. Upbit\nand Bithumb have none."
        r = p.reserved_reads(txt)
        self.assertEqual(r["2020"], {"used": 2, "budget": 4})
        self.assertEqual(r["MEXC-only"], {"used": 1, "budget": 4})
        self.assertEqual(len(r), 4)

    def test_path_class(self):
        self.assertEqual(p.path_class("experiments/x/journal/2026-12-01.md"), "forward_evidence")
        self.assertEqual(p.path_class("paper_ledger/ledger.csv"), "forward_evidence")
        self.assertEqual(p.path_class("experiments/x/FINDINGS.md"), "lanes_code_results")
        self.assertEqual(p.path_class("lab/gate.py"), "lanes_code_results")
        self.assertEqual(p.path_class("docs/reviews/a_20261222.md"), "reviews_docs")
        self.assertEqual(p.path_class("README.md"), "reviews_docs")

    def test_registry_fixture_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "registry").mkdir()
            (root / "experiments/l1").mkdir(parents=True)
            (root / "experiments/l1/FINDINGS.md").write_text("**Verdict: NULL** by the rule\n")
            (root / "registry/rounds.csv").write_text(
                "id,date,lane,title,status,verdict,trials,prereg_sha,path,notes\n"
                "R101,,l1,daily momentum on Binance,REGISTERED,PENDING,4,,experiments/l1,\n"
                "R102,,l2,30 d carry on gate+hyperliquid,DONE,CONFIRMED,6,,experiments/l2,\n")
            (root / "registry/methods.csv").write_text("id,method,data_held,status,cheap,note,source,rid\n"
                                                       "M1,carry,,TESTED,1,,,R102 CONFIRMED\n")
            (root / "registry/lane_families.csv").write_text("lane,family\nl1,xsec\nl2,carry\n")
            (root / "registry/edge_families.csv").write_text("id,group,family\nP1,Risk premia,Carry\n")
            (root / "registry/edge_map_links.csv").write_text("item,family\nM1,P1\n")
            out, rows = p.verdict_section(root)  # round ids have 3+ digits, as in the registry ("R2" is a family)
            self.assertEqual(out["rounds"], 2)
            self.assertEqual(out["effective_bucket"], {"negative": 1, "positive": 1})
            self.assertEqual(out["pending_rows_with_findings_verdict"], 1)
            self.assertEqual(out["by_lane_family"]["carry"]["positive"], 1)
            self.assertIn("P1 Carry", out["by_edge_family"])
            self.assertIn("gate", rows[1]["venues"])


if __name__ == "__main__":
    unittest.main()
