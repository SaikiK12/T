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

    def test_honest_sum_is_the_same_with_and_without_drops(self):
        a, b = cs.honest_sum(False), cs.honest_sum(True)
        self.assertAlmostEqual(a["eur_day"], 4.32 - 0.69)
        self.assertAlmostEqual(b["eur_day"], a["eur_day"])
        self.assertEqual(a["added"], ["weekend_us", "asia_nights"])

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

    def test_first_paper_notebook_weekend_is_shrunk_then_haircut(self):
        row = cs.adjusted(5.05, "trade.xyz", "first_paper")
        self.assertEqual(row["factor"], 0.08)
        self.assertAlmostEqual(row["shrunk"], 5.05 * 0.08)
        self.assertAlmostEqual(row["net"], cs.haircut(5.05 * 0.08, "trade.xyz")["net"])

    def test_ranking_rule_is_frozen_and_puts_haircut_weekend_first(self):
        self.assertEqual(cs.RANK_RULE[0], "frozen_or_corrected: haircut only")
        ranked = cs.ranking()
        self.assertEqual(ranked[0]["name"], "weekend_us")
        self.assertEqual(ranked[0]["stage"], "frozen_or_corrected")
        names = [r["name"] for r in ranked]
        self.assertLess(names.index("weekend_us"), names.index("notebook_weekend"))

    def test_pooled_and_family_medians_are_the_auditor_figures(self):
        self.assertEqual(cs.SHRINK["pooled"], 0.26)
        self.assertEqual(cs.SHRINK["family"], 0.17)
        self.assertEqual(cs.SHRINK["wipe"], 0.41)


if __name__ == "__main__":
    unittest.main()
