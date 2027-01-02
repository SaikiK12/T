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


if __name__ == "__main__":
    unittest.main()
