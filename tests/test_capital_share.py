"""Known-answer tests for scripts/capital_share.py. Existing result files only."""
import unittest

from scripts import capital_share as cs


class Figures(unittest.TestCase):
    def test_corrected_figures_match_the_result_files(self):
        f = cs.load_figures()
        self.assertAlmostEqual(f["weekend_us"], 4.32)
        self.assertAlmostEqual(f["asia_weekend"], 0.85)
        self.assertAlmostEqual(f["asia_t"], 0.94)
        self.assertAlmostEqual(f["people"], 1.91)
        self.assertAlmostEqual(f["people_t"], 3.02)
        self.assertAlmostEqual(f["push"], 1.91)
        self.assertAlmostEqual(f["push_t"], 0.73)
        self.assertAlmostEqual(f["weekend_fut"], 1.18)
        self.assertEqual(cs.LANES["weekend_fut"]["source"], "experiments/resting_futures_v1/results/read.txt:2")
        self.assertIn("+1.18 euros a day", (cs.ROOT / "experiments/resting_futures_v1/results/read.txt").read_text(encoding="utf-8").splitlines()[1])
        self.assertAlmostEqual(f["asia_nights"], -0.69)
        self.assertAlmostEqual(f["assignee"], 3.27)

    def test_weekend_and_asia_nights_do_not_overlap(self):
        self.assertEqual(cs.overlap_hours("weekend_us", "asia_nights"), 0)
        self.assertGreater(cs.overlap_hours("weekend_us", "people"), 0)
        self.assertGreater(cs.overlap_hours("weekend_us", "asia_weekend"), 0)


class Rotations(unittest.TestCase):
    def by_pair(self):
        return {(r["from"], r["to"]): r for r in cs.rotations()}

    def test_same_venue_hand_off_is_kept(self):
        r = self.by_pair()[("weekend_us", "asia_nights")]
        self.assertFalse(r["drop"])
        self.assertEqual(r["fee"], 0.0)
        self.assertEqual(r["delay_h"], 0.0)

    def test_paradex_exit_misses_saturday_open(self):
        r = self.by_pair()[("people", "weekend_us")]
        self.assertTrue(r["late"])
        self.assertTrue(r["drop"])
        self.assertGreater(r["delay_h"], r["gap_h"])

    def test_monday_handoff_to_kraken_is_late(self):
        r = self.by_pair()[("weekend_us", "assignee")]
        self.assertEqual(r["gap_h"], 0.0)
        self.assertTrue(r["drop"])
        self.assertAlmostEqual(r["fee"], 1.0033)

    def test_honest_sum_excludes_the_losing_lane(self):
        a, b = cs.honest_sum(False), cs.honest_sum(True)
        self.assertAlmostEqual(a["eur_day"], 4.32)
        self.assertAlmostEqual(a["haircut_day"], 4.32 - 0.052 * 0.49 * 2000 / 365)
        self.assertEqual(a["added"], ["weekend_us"])
        self.assertEqual(a["excluded"], ["asia_nights"])
        self.assertEqual(b["added"], a["added"])
        self.assertFalse(a["lev1"])

    def test_mechanical_sum_falls_when_late_rotations_are_dropped(self):
        keep, drop = cs.mechanical_sum(False), cs.mechanical_sum(True)
        self.assertGreater(keep["eur_day"], drop["eur_day"])
        self.assertIn("assignee", keep["kept"])
        self.assertNotIn("assignee", drop["kept"])

    def test_idle_cash_after_two_transfers_stays_under_the_weekend(self):
        c = cs.cash_rotation()
        self.assertLess(c["eur_day"], 4.32)
        self.assertGreater(c["fees_day"], c["cash_idle"])


class HaircutAndShrink(unittest.TestCase):
    def test_failure_haircut_is_probability_times_severity_times_capital(self):
        h = cs.haircut(4.32, "trade.xyz")
        self.assertAlmostEqual(h["fail"], 0.052 * 0.49 * 2000 / 365)
        self.assertAlmostEqual(h["net"], 4.32 - h["fail"])

    def test_frozen_weekend_is_haircut_only(self):
        row = cs.adjusted(4.32, "trade.xyz", "frozen_or_corrected")
        self.assertEqual(row["factor"], 1.0)
        self.assertAlmostEqual(row["shrunk"], 4.32)
        self.assertAlmostEqual(row["net"], 4.32 - 0.052 * 0.49 * 2000 / 365)
        self.assertGreater(row["net"], cs.CASH)

    def test_corrected_humans_and_shock_are_not_shrunk_again(self):
        for venue in ("paradex+lighter", "hyperliquid"):
            row = cs.adjusted(1.91, venue, "frozen_or_corrected")
            self.assertEqual(row["factor"], 1.0)
            self.assertAlmostEqual(row["net"], cs.haircut(1.91, venue)["net"])

    def test_first_paper_notebook_insurance_is_shrunk_then_haircut(self):
        row = cs.adjusted(1.07, "deribit+lighter", "first_paper")
        self.assertEqual(row["factor"], 0.08)
        self.assertAlmostEqual(row["shrunk"], 1.07 * 0.08)
        self.assertAlmostEqual(row["net"], cs.haircut(1.07 * 0.08, "deribit+lighter")["net"])

    def test_ranking_is_labelled_retrospective(self):
        self.assertIn("retrospective", cs.RANKING_WHEN)
        ranked = cs.ranking()
        self.assertEqual(ranked[0]["name"], "weekend_us")
        names = [r["name"] for r in ranked]
        self.assertNotIn("notebook_weekend", names)
        self.assertIn("trend_low", names)

    def test_weekend_exposure_is_not_leverage_one(self):
        lane = cs.LANES["weekend_us"]
        self.assertFalse(lane["lev1"])
        self.assertAlmostEqual(lane["avg_gross"], 244 / 49 * 0.30)
        self.assertAlmostEqual(lane["peak_gross"], 4.20)
        self.assertIn("cumulative", lane["exposure"])
        self.assertAlmostEqual(lane["margin_line"], 0.06)
        self.assertIn("resting_fwd/PREREG.md:13", lane["exposure"])
        self.assertIn("6%", lane["exposure"])
        self.assertIn("4.2x", lane["exposure"])
        self.assertIn("resting_served/PREREG.md:11", lane["exposure"])
        self.assertIn("4e89fda33", lane["exposure"])
        self.assertIn("1fe886ac1", lane["exposure"])
        self.assertIn("in-sample", lane["exposure"])
        self.assertIn("resting_fwd/PREREG.md:24", lane["exposure"])
        self.assertIn("R1422", lane["exposure"])

    def test_report_leaves_the_leverage_one_companions_pending(self):
        text = cs.report()
        self.assertNotIn("r1435_weekend_pair", text)
        self.assertIn("bc-e44bc9c8", text)
        self.assertIn("headline_raw 4.32 in_sample not_leverage_1 served_700usd 244_of_265", text)
        self.assertIn("headline_after_haircut 4.18 in_sample not_leverage_1", text)
        self.assertIn("2.23 EUR/day in-sample, pending verification (PR #226)", text)
        self.assertIn("young venue (trade.xyz): out of the real-money ranking under rule 8", text)
        self.assertIn("established_real_money_shared_total not_established", text)
        self.assertIn("headline_weaknesses in_sample not_leverage_1", text)
        self.assertIn("resting_fwd/PREREG.md:24", text)
        self.assertIn("margin_6pct risk_6pct gross_up_to_4.2x", text)
        self.assertIn("resting_served/PREREG.md:11 commit 4e89fda33 2026-12-28 before replay 1fe886ac1 2026-12-31", text)
        self.assertIn("R1422 15pct_a_fill first_19 not_this_headline", text)

    def test_pooled_and_family_medians_are_the_auditor_figures(self):
        self.assertEqual(cs.SHRINK["pooled"], 0.26)
        self.assertEqual(cs.SHRINK["family"], 0.17)
        self.assertEqual(cs.SHRINK["wipe"], 0.41)


if __name__ == "__main__":
    unittest.main()
