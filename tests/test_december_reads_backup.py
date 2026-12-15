import importlib.util
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("december_reads_backup", ROOT / "scripts" / "december_reads_backup.py")
db = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(db)

ZERO = {"R523": lambda: None, "R527": lambda: None, "R510": lambda: 0, "R512": lambda: 0, "R514": lambda: 0,
        "R521": lambda: 0, "R509": lambda: 0, "R520": lambda: 0, "R524": lambda: 0}


class DecemberReadsBackupTest(unittest.TestCase):
    def test_nothing_before_start(self):
        p = db.plan(date(2026, 12, 12), ZERO)
        self.assertTrue(all(state == "before start" for _, state, _, _ in p))

    def test_gates_by_count_and_picks_the_latest_look(self):
        c = dict(ZERO, R510=lambda: 29)
        self.assertEqual({r: s for r, s, _, _ in db.plan(date(2026, 12, 19), c)}["R510"], "gated")
        c = dict(ZERO, R510=lambda: 30)
        row = [x for x in db.plan(date(2026, 12, 19), c) if x[0] == "R510"][0]
        self.assertEqual((row[1], row[3][-1]), ("run", "1"))
        c = dict(ZERO, R510=lambda: 45)
        row = [x for x in db.plan(date(2026, 12, 19), c) if x[0] == "R510"][0]
        self.assertEqual(row[3][-1], "2")
        # a counter is never called before the read's start date
        boom = dict(ZERO, R521=lambda: (_ for _ in ()).throw(AssertionError("counted early")))
        db.plan(date(2026, 12, 20), boom)

    def test_r527_twenty_day_pass_is_blocked_and_the_thirty_day_look_runs(self):
        self.assertIn("Pas de mise sur ce regard à 20 jours", db.action_fr("R527", "PASS"))
        self.assertIn("Mise 1", db.action_fr("R527-30", "PASS"))
        self.assertIn("R510", db.action_fr("R527-30", "NOT CONFIRMED"))
        states = {r: (s, cmd) for r, s, _, cmd in db.plan(date(2026, 12, 25), ZERO)}
        self.assertEqual(db.plan(date(2026, 12, 24), ZERO)[2][1], "before start")
        self.assertEqual(states["R527-30"], ("run", ["scripts/read_gap3_fast_30d.py"]))

    def test_writes_only_a_new_verdict(self):
        verdicts = iter(["RUNNING", "NOT YET", "NOT YET", "PASS"])
        calls = []

        def runner(cmd):
            calls.append(cmd)
            return {"common_scored_days": 20, "verdict": next(verdicts)}
        c = dict(ZERO)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            for day in (13, 14):
                db.main(["--today", f"2026-12-{day}"], runner=runner, out=out, counters=c)
            self.assertEqual(sorted(p.name for p in out.glob("R523_*.json")), ["R523_2026-12-14.json"])
            db.main(["--today", "2026-12-15"], runner=runner, out=out, counters=c)   # R523 NOT YET again, R527 PASS
            names = sorted(p.name for p in out.glob("R5*.json"))
            self.assertEqual(names, ["R523_2026-12-14.json", "R527_2026-12-15.json"])
            self.assertEqual(json.loads((out / "R527_2026-12-15.json").read_text())["verdict"], "PASS")
            st = json.loads((out / "status.json").read_text())
            self.assertEqual(st["reads"]["R510"], {"state": "before start", "scored_days": None})

    def test_french_page_says_what_the_table_says(self):
        verdicts = iter(["PASS", "FAIL"])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            db.main(["--today", "2026-12-15"], runner=lambda cmd: {"verdict": next(verdicts)}, out=out,
                    counters=dict(ZERO))
            page = (out / "LISEZMOI.md").read_text()
            self.assertIn("| R523 | 13-12 | lue |", page)
            self.assertIn("Kraken + Hyperliquid seulement", page)          # R523 PASS
            self.assertIn("Comme R523 : pas de mise", page)                 # R527 FAIL
            self.assertIn("| R510 | 19-12 | pas commencée |", page)

    def test_dry_run_runs_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            db.main(["--dry-run", "--today", "2026-12-30"], runner=lambda cmd: self.fail("ran a read"),
                    out=Path(d), counters=ZERO | {"R523": lambda: None})
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_actions_for_the_words_the_audit_named(self):
        self.assertIn("R546", db.action_fr("R514", "H1:PASS|H6 (reported):RUNNING"))     # H = 1 h decides
        self.assertIn("coût taker", db.action_fr("R514", "H1:FAIL|H6 (reported):PASS"))
        self.assertIn("regards de R509", db.action_fr("R510", "NO EARLY PASS (R509's looks decide)"))
        self.assertIn("second regard", db.action_fr("R510", "NOT YET"))
        self.assertIn("accès aux dérivés Kraken EEA", db.action_fr("R510", "PASS"))
        self.assertIn("R512 échoue", db.action_fr("R512", "FAIL (kill switch, day 40)"))
        self.assertIn("pas de mise sur ce seul verdict", db.action_fr("R512", "PASS (day 41)"))
        self.assertIn("5 % par an", db.action_fr("R509", "PASS (degraded timing)"))
        self.assertIn("180 jours", db.action_fr("R520", "CONTINUE (after look 1)"))

    def test_full_looks_gate_at_90_then_180(self):
        c = dict(ZERO, R509=lambda: 89)
        self.assertEqual({r: s for r, s, _, _ in db.plan(date(2027, 2, 10), c)}["R509"], "gated")
        c = dict(ZERO, R509=lambda: 180)
        row = [x for x in db.plan(date(2027, 5, 20), c) if x[0] == "R509"][0]
        self.assertEqual((row[1], row[3][-1]), ("run", "2"))
        self.assertEqual({r: s for r, s, _, _ in db.plan(date(2027, 1, 31), dict(ZERO))}["R520"], "before start")

    def test_a_failed_read_does_not_stop_the_others(self):
        def runner(cmd):
            if "read_combined_gap_fast.py" in cmd[0]:
                raise RuntimeError("boom")
            return {"verdict": "PASS"}
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            code = db.main(["--today", "2026-12-15"], runner=runner, out=out, counters=dict(ZERO))
            st = json.loads((out / "status.json").read_text())
            self.assertEqual((code, st["reads"]["R523"]["state"]), (1, "error"))
            self.assertEqual(st["reads"]["R527"]["verdict"], "PASS")          # the next read still ran
            self.assertIn("| R523 | 13-12 | erreur |", (out / "LISEZMOI.md").read_text())

    def test_verdict_of_nested(self):
        self.assertEqual(db.verdict_of({"H1": {"verdict": "PASS"}, "H6 (reported)": {"verdict": "RUNNING"}}),
                         "H1:PASS|H6 (reported):RUNNING")


if __name__ == "__main__":
    unittest.main()
