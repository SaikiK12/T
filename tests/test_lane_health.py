"""Known-answer tests for scripts/lane_health.py on fixtures (no git history, no network)."""
import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import lane_health as lh  # noqa: E402

NOW = datetime(2026, 12, 23, 5, 0, tzinfo=timezone.utc)


def run(conclusion, hours_ago, status="completed"):
    t = (NOW - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"id": 1, "event": "schedule", "status": status, "conclusion": conclusion, "created_at": t}


def writes(*hours_ago, author="github-actions[bot]"):
    return [(NOW - timedelta(hours=h), author, "tick") for h in hours_ago]


class Cron(unittest.TestCase):
    def test_daily_window_cron_gap_is_17_hours(self):
        # '29 0-7 * * *' fires 00:29..07:29; the longest gap is 07:29 -> 00:29 next day = 17 h.
        self.assertAlmostEqual(lh.cron_cadence_h(["29 0-7 * * *"], NOW), 17.0)

    def test_weekly_cron_is_168_hours(self):
        self.assertAlmostEqual(lh.cron_cadence_h(["23 4 * * 1"], NOW), 168.0)

    def test_sub_hourly_cron_is_floored_at_one_hour(self):
        self.assertEqual(lh.cron_cadence_h(["17,32,47 * * * *"], NOW), 1.0)

    def test_union_of_two_crons(self):
        # 00:29, 00:47, ..., 07:29, 07:47, then 00:29: the longest gap is 07:47 -> 00:29 = 16 h 42 min.
        self.assertAlmostEqual(lh.cron_cadence_h(["29 0-7 * * *", "47 0-7 * * *"], NOW), 16.7)

    def test_day_of_month_or_day_of_week(self):
        # Vixie cron: a set day-of-month and day-of-week match either. 2026-12-01 is a Tuesday.
        start = datetime(2026, 11, 30, tzinfo=timezone.utc)
        ts = lh.cron_times("0 0 1 * 1", start, start + timedelta(days=8))
        self.assertEqual([t.date() for t in ts], [date(2026, 11, 30), date(2026, 12, 1), date(2026, 12, 7)])

    def test_step_and_range(self):
        start = datetime(2026, 12, 1, tzinfo=timezone.utc)
        ts = lh.cron_times("3 */3 * * *", start, start + timedelta(days=1))
        self.assertEqual([t.hour for t in ts], [0, 3, 6, 9, 12, 15, 18, 21])

    def test_prereg_cadence_word(self):
        self.assertEqual(lh.prereg_cadence_h("The lane books one day daily after 00:00 UTC."), (24.0, "daily"))
        self.assertEqual(lh.prereg_cadence_h("no word here"), (None, ""))

    def test_git_cadence_is_the_median_bot_gap(self):
        # gaps 1, 1, 2, 20 h -> median (1 + 2) / 2 = 1.5 h; a human commit is ignored.
        w = writes(0, 1, 2, 4, 24) + [(NOW - timedelta(hours=30), "Claude", "manual")]
        self.assertAlmostEqual(lh.git_cadence_h(sorted(w, reverse=True)), 1.5)
        self.assertIsNone(lh.git_cadence_h(writes(0, 1, 2)))


class Writers(unittest.TestCase):
    WF = {
        "a.yml": "on:\n  schedule:\n    - cron: '29 0-7 * * *'\njobs:\n  x:\n    steps:\n      - run: |\n"
                 "          git add -A experiments/lane_a/journal\n",
        "b.yml": "env:\n  LANES: lane_b lane_c\nsteps:\n  - run: |\n          for l in $LANES; do\n"
                 "            git add -A \"experiments/$l/journal\"\n          done\n",
        "c.yml": "# reads lane_d, stages docs only\n  - run: git add docs/reviews/december_reads\n",
        "d.yml": "# lane_e and lane_b2\n  - run: |\n          git add -A\n",
        "e.yml": "# names lane_f, commits nothing\n  - run: python scripts/x.py lane_f\n",
    }

    def test_writer_detection(self):
        lanes = ["lane_a", "lane_b", "lane_c", "lane_d", "lane_e", "lane_f", "lane_b2"]
        w = lh.find_writers(self.WF, lanes)
        self.assertEqual(w["lane_a"], ["a.yml"])                  # literal path
        self.assertEqual(w["lane_b"], ["b.yml"])                  # variable path + name; not d.yml (lane_b2 only)
        self.assertEqual(w["lane_c"], ["b.yml"])
        self.assertEqual(w["lane_d"], [])                         # named, but stages another folder
        self.assertEqual(w["lane_e"], ["d.yml"])                  # bare git add -A + name
        self.assertEqual(w["lane_f"], [])                         # named, commits nothing
        self.assertEqual(w["lane_b2"], ["d.yml"])

    def test_crons_of_a_workflow(self):
        self.assertEqual(lh.workflow_crons(self.WF["a.yml"]), ["29 0-7 * * *"])


class Flags(unittest.TestCase):
    OPEN = [{"id": "R1", "status": "RUNNING", "verdict": "PENDING", "lane": "x"}]
    WF = {"w.yml": "on:\n  schedule:\n    - cron: '0 6 * * *'\n"}   # daily: 24 h cadence, STALE after 48 h

    def row(self, rounds=None, writers=("w.yml",), runs=None, wr=None, has_journal=True, prereg=""):
        return lh.lane_row("x", self.OPEN if rounds is None else rounds, prereg, list(writers), self.WF,
                           {"w.yml": runs or []}, [], wr if wr is not None else [], NOW, has_journal=has_journal)

    def test_done(self):
        r = self.row(rounds=[{"id": "R1", "status": "DONE", "verdict": "NULL", "lane": "x"}])
        self.assertEqual(r["flags"], "DONE")

    def test_null_but_running_is_not_done(self):
        r = self.row(rounds=[{"id": "R1", "status": "RUNNING", "verdict": "NULL", "lane": "x"}],
                     wr=writes(3), runs=[run("success", 3)])
        self.assertEqual(r["flags"], "OK")

    def test_a_later_row_decides(self):
        rounds = [{"id": "R1", "status": "RUNNING", "verdict": "PENDING", "lane": "x"},
                  {"id": "R1", "status": "DONE", "verdict": "NULL", "lane": "x"}]
        self.assertEqual(self.row(rounds=rounds)["flags"], "DONE")

    def test_orphan_and_idle(self):
        self.assertEqual(self.row(writers=())["flags"], "ORPHAN")
        self.assertEqual(self.row(writers=(), has_journal=False)["flags"], "IDLE")

    def test_ok_at_cadence(self):
        r = self.row(wr=writes(30), runs=[run("success", 23)])
        self.assertEqual((r["flags"], r["cadence_h"], r["age_h"]), ("OK", "24", "30.0"))

    def test_stale_with_a_green_writer_is_not_an_alarm(self):
        r = self.row(wr=writes(49), runs=[run("success", 1)])
        self.assertEqual(r["flags"], "STALE")
        self.assertEqual(lh.at_risk([r]), [])
        self.assertEqual(lh.flagged([r]), [r])

    def test_stale_and_silent_is_an_alarm(self):
        r = self.row(wr=writes(49), runs=[run("success", 49)])
        self.assertEqual(r["flags"], "STALE SILENT")
        self.assertEqual(lh.at_risk([r]), [r])

    def test_failing_needs_three_completed_failures(self):
        self.assertEqual(self.row(wr=writes(1), runs=[run("failure", 1), run("cancelled", 2), run("failure", 3),
                                                       run("timed_out", 4), run("success", 5)])["flags"], "FAILING")
        self.assertEqual(self.row(wr=writes(1), runs=[run("failure", 1), run("failure", 2), run("success", 3)])
                         ["flags"], "OK")
        self.assertEqual(self.row(wr=writes(1), runs=[run("failure", 1), run("failure", 2)])["flags"], "OK")
        self.assertEqual(self.row(wr=writes(1), runs=[run(None, 0, "in_progress"), run("failure", 1),
                                                       run("failure", 2), run("failure", 3)])["flags"], "FAILING")

    def test_waiting(self):
        self.assertEqual(self.row(runs=[run("success", 1)])["flags"], "WAITING")

    def test_letters(self):
        self.assertEqual(lh.letters([run("success", 1), run("failure", 2), run(None, 0, "queued")]), "SFR")


class Reads(unittest.TestCase):
    def test_prereg_read_lines_win(self):
        text = "x\n- **Look 90:** It reads on or after **2027-03-23**, once.\n- read on or after 2026-12-01\n" \
               "- **Read date: 2027-12-20** (the last event)\n"
        self.assertEqual(lh.read_dates(text, [{"rid": "R9", "book": "A", "start": "2026-11-19", "per_day": "1",
                                               "read_n": "90", "look1_n": ""}], date(2026, 12, 23)),
                         [(date(2027, 3, 23), "PREREG.md:2"), (date(2027, 12, 20), "PREREG.md:4")])

    def test_look_schedule_from_params(self):
        p = [{"rid": "R509", "book": "A", "start": "2026-11-19", "per_day": "1", "look1_n": "90", "read_n": "180",
              "read_date_fixed": ""}]
        self.assertEqual(lh.read_dates("", p, date(2026, 12, 23)),
                         [(date(2027, 2, 17), "params.csv R509/A look1_n=90"),
                          (date(2027, 5, 18), "params.csv R509/A read_n=180")])


class Logs(unittest.TestCase):
    def test_error_line_and_context(self):
        log = ("2026-12-23T01:00:00.1Z ##[group]Run x\n2026-12-23T01:00:01.2Z fetching\n"
               "2026-12-23T01:00:02.3Z Traceback (most recent call last)\n"
               "2026-12-23T01:00:02.4Z KeyError: 'close'\n"
               "2026-12-23T01:00:02.5Z ##[error]Process completed with exit code 1.\n")
        self.assertEqual(lh.cause_lines(log),
                         ["fetching", "Traceback (most recent call last)", "KeyError: 'close'",
                          "##[error]Process completed with exit code 1."])

    def test_group_of_a_round(self):
        log = ("2026-12-23T01:00:00Z ##[group]R514\n2026-12-23T01:00:00Z snapshots 0\n"
               "2026-12-23T01:00:00Z evaluations 0\n2026-12-23T01:00:00Z R514 exit 0 after 1 s\n"
               "2026-12-23T01:00:00Z ##[endgroup]\n2026-12-23T01:00:00Z ##[group]R520\n")
        self.assertEqual(lh.cause_lines(log, ["passive_kraken_fwd", "R514"]),
                         ["snapshots 0", "evaluations 0", "R514 exit 0 after 1 s"])


class Alarms(unittest.TestCase):
    def test_merge_keeps_the_radar_schema(self):
        stale = {"lane": "x", "rounds": "R1", "flags": "STALE SILENT", "age_h": "50.0", "cadence_h": "24",
                 "next_read": "2027-01-01", "writers": "w.yml"}
        green = dict(stale, lane="y", flags="STALE")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "alarms.json"
            p.write_text(json.dumps({"schema": "radar-alarms/1", "generated_utc": "2026-12-23T00:00:00Z",
                                     "strategies": [{"id": "CARRY_KHL", "level": "OK"}]}))
            lh.merge_alarms(p, [stale, green, dict(stale, lane="z", flags="ORPHAN")], NOW)
            al = json.loads(p.read_text())
            self.assertEqual(al["strategies"], [{"id": "CARRY_KHL", "level": "OK"}])
            self.assertEqual(al["generated_utc"], "2026-12-23T00:00:00Z")
            lhk = al["lane_health"]
            self.assertEqual((lhk["level"], [x["lane"] for x in lhk["lanes"]], lhk["stale_writer_green"],
                              lhk["orphans"]), ("ALARM", ["x"], ["y"], ["z"]))
            p.write_text(json.dumps({"schema": "other"}))
            lh.merge_alarms(p, [stale], NOW)
            self.assertNotIn("lane_health", json.loads(p.read_text()))


if __name__ == "__main__":
    unittest.main()
