"""The owner's notebook says what its sources say (scripts/calepin.py)."""
import csv
import unittest

from scripts import calepin as c


class Calepin(unittest.TestCase):
    def test_the_pages_are_up_to_date(self):
        stale = [p for p, t in c.pages().items() if (c.ROOT / p).read_text(encoding="utf-8") != t]
        self.assertEqual(stale, [], "run python scripts/calepin.py")

    def test_the_chances_are_the_forecasts_on_file(self):
        p = {r["row_id"]: float(r["p"]) for r in csv.DictReader(open(c.ROOT / "registry/forecasts.csv", encoding="utf-8")) if r["kind"] == "forecast" and r["p"]}
        for name, _, _, (a, ok), (b, up), *_ in c.METHODS:
            self.assertAlmostEqual(p[a], ok / 100, places=3, msg=name)
            self.assertAlmostEqual(1 - p[b] if name == "weekend" else p[b], up / 100, places=3, msg=name)      # F882 is the chance of a loss
            self.assertGreaterEqual(up, ok)

    def test_the_state_is_a_rule(self):
        m = [f"2026-{k:02d}" for k in range(1, 9)]
        word = lambda e: c.state(m, e)[0]                                        # noqa: E731
        self.assertEqual(word([50, 51, 50, 50, 50, 50, 50, 50]), "En forme.")
        self.assertEqual(word([90, 91, 90, 90, 90, 30, 30, 30]), "S'essouffle.")
        self.assertEqual(word([90, 91, 90, 90, 90, 5, 5, 5]), "En panne.")
        self.assertEqual(word([-9, -9, 90, -9, -9, 50, 50, 50]), "Par à-coups.")
        self.assertEqual(word([500, 1, -300, 1, 1, 40, 40, 40]), "Par à-coups.")  # the best month is the whole gain
        self.assertEqual(c.state(m, [31, 31, 31, None, None, None, None, None])[5], "janvier à mars")

    def test_a_red_month_before_the_table_is_counted(self):
        m = c.data()["methods"][[x[0] for x in c.METHODS].index("push")]
        self.assertEqual((m["red"], m["known"]), (3, 14))
        self.assertAlmostEqual(m["every"], (sum(v for v in m["eur"] if v is not None) - 159) / 397, places=2)

    def test_every_page_named_exists(self):
        for m in c.METHODS:
            self.assertTrue((c.ROOT / m[7]).exists(), m[7])
        pages = {m[0]: m[7] for m in c.METHODS}
        self.assertEqual(pages["insurance"], "experiments/vol_sale_v1/FINDINGS.md")
        self.assertNotIn("vrpsell_v2", pages["insurance"])

    def test_weekend_euros_a_day_match_the_served_replay(self):
        m = c.data()["methods"][[x[0] for x in c.METHODS].index("weekend")]
        self.assertAlmostEqual(m["every"], 1717 / 49 * 45 / 365, places=2)
        self.assertAlmostEqual(m["every"], 4.32, places=2)
        served = (c.ROOT / "experiments/far_still_v1/results/served.txt").read_text(encoding="utf-8")
        self.assertIn("+4.32 euros a day on 2,000", served)

    def test_headlines_are_the_frozen_or_verified_figures(self):
        page = (c.ROOT / "docs/CALEPIN.md").read_text(encoding="utf-8")
        people = (c.ROOT / "experiments/people_patient_v1/FINDINGS.md").read_text(encoding="utf-8")
        push = (c.ROOT / "experiments/push_exit_v1/FINDINGS.md").read_text(encoding="utf-8")
        trend = (c.ROOT / "experiments/big_trend_v1/FINDINGS.md").read_text(encoding="utf-8")
        self.assertIn("+1.91 dollars a day on 2,000 (9.6 bp), t 3.02", people.splitlines()[2])
        self.assertIn("**1.91** (t 0.73)", push.splitlines()[9])
        self.assertIn("0.44 to 0.55 € a day", trend.splitlines()[17])
        self.assertIn("| 1,91 $ |", page)
        self.assertIn("| 0,44–0,55 |", page)
        self.assertNotIn("| 2,43 |", page.split("## Mois par mois")[0])
        self.assertNotIn("| 3,44 |", page.split("## Mois par mois")[0])
        self.assertNotIn("| 1,11 |", page.split("## Mois par mois")[0])
        shown = {m["id"]: m["shown"] for m in c.data()["methods"]}
        self.assertEqual(shown["people"], "1,91 $")
        self.assertEqual(shown["push"], "1,91")
        self.assertEqual(shown["trend"], "0,44–0,55")
        self.assertIn("PREREG.md:13", page)
        self.assertIn("levier 1", page)

    def test_notebook_months_match_the_frozen_reads(self):
        rows = {r["month"]: r for r in csv.DictReader(open(c.ROOT / "registry/calepin.csv", encoding="utf-8"))}
        read = (c.ROOT / "experiments/people_patient_v1/results/read.txt").read_text(encoding="utf-8").splitlines()[5]
        self.assertIn("2025-12 +52", read)
        self.assertIn("2026-01 +40", read)
        self.assertIn("2026-02 +24", read)
        self.assertIn("2026-03 -14", read)
        self.assertEqual(rows["2025-12"]["people"], "52")
        self.assertEqual(rows["2026-01"]["people"], "40")
        self.assertEqual(rows["2026-02"]["people"], "24")
        self.assertEqual(rows["2026-03"]["people"], "-14")
        book = (c.ROOT / "experiments/push_exit_v1/results/first.txt").read_text(encoding="utf-8").splitlines()[4]
        self.assertIn("'2025-12': 91", book)
        self.assertEqual(rows["2025-12"]["push"], "91")
        fresh = (c.ROOT / "experiments/push_exit_v1/results/first.txt").read_text(encoding="utf-8").splitlines()[16]
        self.assertIn("'2026-12': -53", fresh)
        self.assertEqual(rows["2026-12"]["push"], "-53")

    def test_rest_and_red_months_share_the_headline_basis(self):
        methods = {m["id"]: m for m in c.data()["methods"]}
        people = (c.ROOT / "experiments/people_patient_v1/FINDINGS.md").read_text(encoding="utf-8")
        self.assertIn("Without October 2025 | +1.19", people)
        self.assertEqual(methods["people"]["shown_rest"], "1,19 $")
        self.assertEqual(methods["people"]["shown_red"], "1 sur 6")
        push_months = (c.ROOT / "experiments/push_exit_v1/FINDINGS.md").read_text(encoding="utf-8").splitlines()[11]
        self.assertIn("+7, +3, +200, −53", push_months)
        self.assertEqual(methods["push"]["shown_rest"], "−0,83 €")
        self.assertEqual(methods["push"]["shown_red"], "1 sur 4")
        trend = (c.ROOT / "experiments/big_trend_v1/FINDINGS.md").read_text(encoding="utf-8")
        self.assertIn("0.5 a day without it", trend.splitlines()[16])
        self.assertEqual(methods["trend"]["shown_rest"], "0,10 €")
        self.assertEqual(methods["trend"]["shown_red"], "—")
        for m in methods.values():
            if m["id"] in c.BASIS:
                self.assertLessEqual(c.BASIS[m["id"]]["rest_v"], c.BASIS[m["id"]]["head_v"], m["id"])
            else:
                self.assertLessEqual(m["rest"], m["every"] + 1e-9, m["id"])
        page = (c.ROOT / "docs/CALEPIN.md").read_text(encoding="utf-8").split("## Mois par mois")[0]
        self.assertNotIn("| 2,62 |", page)
        self.assertNotIn("| 1,86 |", page)


if __name__ == "__main__":
    unittest.main()
