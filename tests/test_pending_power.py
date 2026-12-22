"""scripts/pending_power.py: multi-look power, conditional power, journal safety, dead rules, classes, params sources."""
import csv
import math
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scipy.stats import multivariate_normal, norm

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pending_power as pp  # noqa: E402

PARAMS = ROOT / "docs" / "reviews" / "pending_power_20261222" / "params.csv"


class SeqPower(unittest.TestCase):
    def test_one_look_is_the_closed_form(self):
        theta, n, c = 0.2, 90, 2.5
        want = norm.cdf(theta * math.sqrt(n) - c)                     # 0.361
        self.assertAlmostEqual(pp.seq_power(theta, [(n, c, None)]), want, delta=0.005)

    def test_zero_drift_gives_the_size(self):
        self.assertAlmostEqual(pp.seq_power(0.0, [(90, 1.96, None)]), 0.025, delta=0.002)

    def test_two_looks_match_the_bivariate_normal(self):
        # pass at 90 if t >= 2.5, stop if t <= 0, else pass at 180 if t >= 2.5; corr(T90, T180) = sqrt(90/180)
        theta, n1, n2, c1, fut, c2 = 0.15, 90, 180, 2.5, 0.0, 2.5
        l1, l2, rho = theta * math.sqrt(n1), theta * math.sqrt(n2), math.sqrt(n1 / n2)
        mvn = multivariate_normal(mean=[0, 0], cov=[[1, rho], [rho, 1]])
        F = lambda a, b: mvn.cdf([a, b])                              # P(Z1 <= a, Z2 <= b), centred
        p1 = 1 - norm.cdf(c1 - l1)
        # P(fut < T1 < c1, T2 >= c2) = [P(T1<c1) - P(T1<c1,T2<c2)] - [P(T1<=fut) - P(T1<=fut,T2<c2)]
        mid = (norm.cdf(c1 - l1) - F(c1 - l1, c2 - l2)) - (norm.cdf(fut - l1) - F(fut - l1, c2 - l2))
        self.assertAlmostEqual(pp.seq_power(theta, [(n1, c1, fut), (n2, c2, None)]), p1 + mid, delta=0.005)

    def test_an_extra_look_never_lowers_power_without_futility(self):
        th = 0.18
        one = pp.seq_power(th, [(180, 2.5, None)])
        two = pp.seq_power(th, [(90, 2.5, None), (180, 2.5, None)])
        self.assertGreaterEqual(two, one)

    def test_conditional_power_hand_case(self):
        # R509 after R510's look: 118.95 bp over 30 days, sd 18 -> s0 = 6.6083, t1 = 1.2065; look at 90, t >= 2.5;
        # drift 6.65/18 = 0.36944: z = (60*0.36944 + 6.6083 - 2.5*sqrt(90)) / sqrt(60) = 0.6530 -> 0.7431
        s0, th = 118.95 / 18, 6.65 / 18
        t1 = s0 / math.sqrt(30)
        self.assertAlmostEqual(pp.conditional_power(t1, 30, 90, 2.5, th), 0.7431, delta=0.001)
        self.assertAlmostEqual(pp.seq_power(th, [(90, 2.5, None)], start=(30, s0)), 0.7431, delta=0.005)

    def test_looks_must_follow_the_conditioning_point(self):
        with self.assertRaises(ValueError):
            pp.seq_power(0.1, [(20, 2.0, None)], start=(30, 1.0))

    def test_looks_of_reads_the_params_columns(self):
        row = {"look1_n": "90", "look1_crit": "", "look1_fut": "0", "read_n": "180", "read_crit": "2.5"}
        self.assertEqual(pp.looks_of(row), [(90.0, None, 0.0), (180.0, 2.5, None)])
        row = {"look1_n": "125", "look1_crit": "", "look1_fut": "", "read_n": "500", "read_crit": "2.0"}
        self.assertEqual(pp.looks_of(row), [(500.0, 2.0, None)])


class JournalSafety(unittest.TestCase):
    def test_a_return_column_is_refused(self):
        for spec in ("tickets.csv|day|net=1", "tickets.csv|pnl|", "days.csv|day|book=A;fund_book!=0"):
            with self.assertRaises(ValueError):
                pp.check_spec("x", spec)

    def test_paths(self):
        self.assertEqual(pp.journal_path("lane", "tickets.csv"), "experiments/lane/journal/tickets.csv")
        self.assertEqual(pp.journal_path("mexc_seq", "mexc_fwd/journal/tickets.csv"),
                         "experiments/mexc_fwd/journal/tickets.csv")

    def test_counts_distinct_days_with_filters_and_ignores_other_columns(self):
        text = ("day,book,late,net\n2026-12-01,A,0,5\n2026-12-01,A,0,7\n2026-12-02,B,0,1\n"
                "2026-12-04,A,1,9\n2026-12-05,A,,-3\n")
        _, col, filters, names = pp.check_spec("x", "t.csv|day|book=A;late!=1")
        got = pp.count_text(text, col, filters, names)
        self.assertEqual((got["n"], str(got["first"]), str(got["last"]), got["max_gap"]),
                         (2, "2026-12-01", "2026-12-05", 4))
        self.assertNotIn("net", names)

    def test_epoch_ms_days(self):
        self.assertEqual(str(pp.parse_day("1797897600000")), "2026-12-22")


class DeadRules(unittest.TestCase):
    def test_lane_dead_after_three_cadences(self):
        self.assertTrue(pp.is_dead(3.1, 1))
        self.assertFalse(pp.is_dead(2.9, 1))
        self.assertFalse(pp.is_dead(5000, 0))           # a fixed-date read is never dead
        self.assertFalse(pp.is_dead(None, 24))

    def test_cron_matcher(self):
        m = pp.cron_matcher("15,45 22,23 * * 0")
        self.assertTrue(m(datetime(2026, 12, 27, 22, 15, tzinfo=timezone.utc)))       # a Sunday
        self.assertFalse(m(datetime(2026, 12, 28, 22, 15, tzinfo=timezone.utc)))      # a Monday
        both = pp.cron_matcher("0 0 1 * 1")                                            # the 1st OR a Monday
        self.assertTrue(both(datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)))       # Tuesday the 1st
        self.assertTrue(both(datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc)))       # Monday the 7th
        self.assertFalse(both(datetime(2026, 12, 8, 0, 0, tzinfo=timezone.utc)))
        self.assertTrue(pp.cron_matcher("47 */2 * * *")(datetime(2026, 12, 22, 4, 47, tzinfo=timezone.utc)))
        self.assertTrue(pp.cron_matcher("0 0 * * 7")(datetime(2026, 12, 27, 0, 0, tzinfo=timezone.utc)))

    def test_cron_fires(self):
        a = datetime(2026, 12, 21, 23, 15, tzinfo=timezone.utc)
        b = datetime(2026, 12, 22, 5, 20, tzinfo=timezone.utc)
        self.assertEqual(pp.cron_fires(["47 */2 * * *"], a, b), 3)                    # 00:47, 02:47, 04:47
        weekend = ["15,45 22,23 * * 0", "15,45 0,1,2 * * 1"]
        self.assertEqual(pp.cron_fires(weekend, datetime(2026, 12, 21, 5, 24, tzinfo=timezone.utc), b), 0)

    def test_workflow_dead_needs_missed_fires_and_a_long_gap(self):
        self.assertFalse(pp.workflow_dead(3, 6.1, 8.6))   # GitHub drops scheduled runs: 3 missed but within spacing
        self.assertTrue(pp.workflow_dead(3, 30.0, 8.6))
        self.assertFalse(pp.workflow_dead(2, 300.0, 8.6))

    def test_cost_is_shared_between_the_lanes_of_a_workflow(self):
        costs = {"a.yml": {"min_day": 240.0}, "b.yml": {"min_day": 10.0}}
        self.assertAlmostEqual(pp.lane_share(["a.yml", "b.yml"], costs, {"a.yml": 12, "b.yml": 1}), 30.0)


def row(**kw):
    base = {"rid": "R999", "book": "A", "lane": "zz_no_such_lane", "kind": "test", "unit": "day", "per_day": "1",
            "start": "2026-11-01", "read_n": "180", "read_crit": "2.5", "look1_n": "90", "look1_crit": "2.5",
            "look1_fut": "0", "effect": "6.0", "sd": "18", "deff": "1", "plan_effect": "", "read_date_fixed": "",
            "deadline": "", "bot": "x.yml", "cadence_h": "24", "count": "", "breadth": "", "power_override": "",
            "src_rule": "", "src_effect": "", "note": ""}
    base.update(kw)
    return base


class Classes(unittest.TestCase):
    now = datetime(2026, 12, 22, 5, 0, tzinfo=timezone.utc)

    def cls(self, **kw):
        return pp.analyse(row(**kw), "RUNNING", {}, self.now, {})

    def test_keep_extend_monitor_kill_accelerate(self):
        self.assertEqual(self.cls(effect="12")["class"], "KEEP")
        self.assertEqual(self.cls(effect="6")["class"], "EXTEND")           # 80% at half the effect in 2027-09
        self.assertEqual(self.cls(effect="1.5")["class"], "MONITOR-ONLY")
        self.assertEqual(self.cls(effect="1.5", cadence_h="1")["class"], "KILL-CANDIDATE")
        self.assertEqual(self.cls(effect="4.5", breadth="yes: more venues")["class"], "ACCELERATE")
        self.assertEqual(self.cls(effect="-1")["class"], "MONITOR-ONLY")

    def test_power_columns(self):
        r = self.cls(effect="6")
        lr = 18.0
        want = pp.seq_power(6 / lr, [(90, 2.5, 0.0), (180, 2.5, None)])
        self.assertAlmostEqual(float(r["power_full"]), want, delta=0.006)
        self.assertAlmostEqual(float(r["mde_read"]), (2.5 + norm.ppf(0.8)) * 18 / math.sqrt(180), delta=0.002)
        self.assertGreater(float(r["power_full"]), float(r["power_half"]))

    def test_no_sd_uses_the_prereg_power_without_crashing(self):
        r = self.cls(sd="", effect="0.92", power_override="0.64", breadth="yes: other LSTs")
        self.assertEqual((r["class"], r["power_full"]), ("ACCELERATE", "0.64"))

    def test_decided_rows(self):
        r = self.cls(kind="decided", read_date_fixed="2026-12-19", effect="", sd="")
        self.assertEqual((r["class"], r["read_date"]), ("DECIDED", "2026-12-19"))


class ParamsSources(unittest.TestCase):
    rows = list(csv.DictReader(open(PARAMS, newline="")))

    def test_cited_lines_exist(self):
        bad = []
        for r in self.rows:
            for src in (r["src_rule"], r["src_effect"], r.get("prereg_power", "")):
                for m in re.finditer(r"([\w./-]+\.(?:md|py|yml)):(\d+)(?:-(\d+))?", src):
                    p = ROOT / m.group(1)
                    if not p.exists():
                        bad.append(f"{r['rid']}: {m.group(1)} missing")
                        continue
                    if int(m.group(3) or m.group(2)) > len(p.read_text().splitlines()):
                        bad.append(f"{r['rid']}: {m.group(0)} beyond the file")
        self.assertEqual(bad, [])

    def test_operations_cites_point_at_the_lane(self):
        text = (ROOT / "lab" / "operations.py").read_text().splitlines()
        for r in self.rows:
            for m in re.finditer(r"lab/operations\.py:(\d+)(?:-(\d+))?", r["src_rule"]):
                block = "\n".join(text[int(m.group(1)) - 1:int(m.group(2) or m.group(1))])
                self.assertIn(r["rid"], block, f"{r['rid']} cites {m.group(0)}")

    def test_the_reflection_power_cite_shows_the_power_table(self):
        lines = (ROOT / "docs/archive/reflection_20261125_power.md").read_text().splitlines()[104:121]
        self.assertTrue(any("95%" in x and "32%" in x for x in lines))

    def test_effects_never_come_from_a_journal(self):
        for r in self.rows:
            self.assertNotIn("journal", r["src_effect"], r["rid"])
            self.assertNotIn("results/", r["src_effect"], r["rid"])

    def test_every_catalog_lane_and_task_is_covered(self):
        text = (ROOT / "lab" / "operations.py").read_text()
        rids = set(re.findall(r"Lane\(['\"](R\d{3})['\"]", text)) | set(re.findall(r"task\(\"(R\d{3})\"", text))
        covered = {r["rid"] for r in self.rows}
        self.assertEqual(sorted(rids - covered), [])

    def test_counts_name_only_safe_columns(self):
        for r in self.rows:
            if r["count"]:
                pp.check_spec(r["lane"], r["count"])

    def test_vault_template_has_no_pass_at_90(self):
        # R441-R449's 90-day look is EARNED-and-continue or NULL; CONFIRMED needs NW t >= 2.5 at 180
        for r in self.rows:
            if r["rid"] in ("R441", "R443", "R445", "R446", "R447", "R449"):
                self.assertEqual((r["look1_crit"], r["look1_fut"], r["read_crit"]), ("", "0", "2.5"), r["rid"])


if __name__ == "__main__":
    unittest.main()
