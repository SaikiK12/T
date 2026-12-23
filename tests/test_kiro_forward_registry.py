"""Known-answer tests for scripts/kiro_forward_registry.py (FWDREADS): resolve and verdict rows from read files.

Each case is a hand-made read file in a scratch root holding copies of registry/forecasts.csv and rounds.csv; the
expected outcome follows the forecast's event (registry/forecasts.csv) and the lane's PREREG rule, worked by hand
in the comments. The helper must print rows and never write a file.
"""
import csv
import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import kiro_forward_registry as reg  # noqa: E402


def digest(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(root).rglob("*")) if p.is_file()}


class Registry(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="fwdreads_reg_"))
        (self.root / "registry").mkdir()
        for f in ("forecasts.csv", "rounds.csv"):
            shutil.copyfile(ROOT / "registry" / f, self.root / "registry" / f)
        (self.root / "experiments" / "x_stepdecay_v1" / "results").mkdir(parents=True)
        shutil.copyfile(ROOT / "experiments" / "x_stepdecay_v1" / "results" / "summary.json",
                        self.root / "experiments" / "x_stepdecay_v1" / "results" / "summary.json")   # T1 NOT_STEP

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def put(self, rid, obj):
        folder, rel = reg.LANES[rid]
        p = self.root / "experiments" / folder / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj))

    def outcomes(self, rid):
        f, r, msgs = reg.rows_for([rid], self.root, date="2027-06-30")
        return {x["forecast_id"]: x["outcome"] for x in f}, r, msgs

    def test_r877_pass_and_t2b_null(self):
        # T2 PASS (diff +2.50, t 2.50, only_k +4.00 > 0): F380 (R877-T2) = 1; T2b NULL: F385 (R877-T2b) = 0.
        self.put("R877", {"T2": "PASS", "T2b_absD": {"verdict": "NULL", "b": -0.5, "t": -0.3},
                          "cells": {"2x": {"diff": [2.5, 1.0, 2.5, 39], "only_k": [4.0, 1.0, 4.0, 39]}}})
        o, r, _ = self.outcomes("R877")
        self.assertEqual(o, {"R877-T2": "1", "R877-T2b": "0"})
        self.assertEqual((r[0]["verdict"], r[0]["status"], r[0]["trials"], r[0]["lane"], r[0]["path"]),
                         ("CONFIRMED", "DONE", "0", "", ""))
        self.assertIn("lane verdict PASS", r[0]["notes"])
        self.assertIn("(74)", r[0]["notes"])                     # R877's own trials, not added again

    def test_r877_unreadable_t2b_stays_open(self):
        self.put("R877", {"T2": "FAIL", "T2b_absD": {"verdict": "UNREADABLE"}, "cells": {}})
        o, r, msgs = self.outcomes("R877")
        self.assertEqual(o, {"R877-T2": "0"})
        self.assertTrue(any("F385" in m and "left open" in m for m in msgs))
        self.assertEqual(r[0]["verdict"], "NULL")

    def test_r878_partial_and_inconclusive(self):
        # PARTIAL: F388 (CONFIRMED) = 0, F391 (CONFIRMED or PARTIAL) = 1; lane PARTIAL.
        self.put("R878", {"verdict": "PARTIAL", "G_bp_day": 1.4, "t_G_nw10": 2.7, "net_2x_bp": 0.6, "net_2x_t": 1.1})
        o, r, _ = self.outcomes("R878")
        self.assertEqual((o, r[0]["verdict"]), ({"R878-T2": "0", "R878-T2-ANY": "1"}, "PARTIAL"))
        self.put("R878", {"verdict": "INCONCLUSIVE"})
        o, r, msgs = self.outcomes("R878")
        self.assertEqual((o, r[0]["verdict"]), ({}, "NULL"))
        self.assertEqual(sum("left open" in m for m in msgs), 2)

    def test_r922_cells_at_their_boundaries(self):
        # T1 FAIL -> F908 0; 2x net 0.0 is not > 0 -> F909 0; share 0.5 >= 0.5 -> F910 1; G -2.93 <= -2.93 -> F911 1.
        self.put("R922", {"T1": {"verdict": "FAIL", "excess_2x_bp_day": -1.13, "t_nw10": -0.9},
                          "book": {"cells": {"2x": {"net_bp_day": 0.0}}}, "T2": {"design_share": 0.5},
                          "gap": {"G_bp_day": -2.93}, "registry_verdict": "NULL"})
        o, r, _ = self.outcomes("R922")
        self.assertEqual(o, {"R922-T1": "0", "R922-NET": "0", "R922-T2": "1", "R922-G": "1"})
        self.assertEqual(r[0]["verdict"], "NULL")
        # PASS with a positive net, share 0.31, G -2.92: 1, 1, 0, 0; registry CONFIRMED (PREREG PASS -> CONFIRMED).
        self.put("R922", {"T1": {"verdict": "PASS", "excess_2x_bp_day": 2.4, "t_nw10": 2.6},
                          "book": {"cells": {"2x": {"net_bp_day": 3.53}}}, "T2": {"design_share": 0.31},
                          "gap": {"G_bp_day": -2.92}, "registry_verdict": "CONFIRMED"})
        o, r, _ = self.outcomes("R922")
        self.assertEqual(o, {"R922-T1": "1", "R922-NET": "1", "R922-T2": "0", "R922-G": "0"})
        self.assertEqual(r[0]["verdict"], "CONFIRMED")
        # INCONCLUSIVE (venue stopped serving): F908 open, NaN cells open, registry NULL.
        self.put("R922", {"T1": {"verdict": "INCONCLUSIVE", "excess_2x_bp_day": float("nan")},
                          "T2": {"design_share": float("nan")}, "gap": {"G_bp_day": float("nan")},
                          "book": {}, "registry_verdict": "NULL"})
        o, r, msgs = self.outcomes("R922")
        self.assertEqual((o, r[0]["verdict"]), ({}, "NULL"))
        self.assertEqual(sum("left open" in m for m in msgs), 4)

    def test_r923_partial_because_t1_is_not_step(self):
        # T1 NOT_STEP at gate 0 (summary.json); T2 PASS (3.30 >= 3.225): F919 = 1; exactly one holds -> PARTIAL.
        self.put("R923", {"T2": "PASS", "N_fwd_2x": 3.30, "threshold_bp_day": 3.225, "N_post_2x": 4.311})
        o, r, _ = self.outcomes("R923")
        self.assertEqual((o, r[0]["verdict"]), ({"R923-T2": "1"}, "PARTIAL"))
        self.assertIn("T1 at gate 0 NOT_STEP", r[0]["notes"])
        self.put("R923", {"T2": "FAIL", "N_fwd_2x": 2.0, "threshold_bp_day": 3.225, "N_post_2x": 4.311})
        o, r, _ = self.outcomes("R923")
        self.assertEqual((o, r[0]["verdict"]), ({"R923-T2": "0"}, "NULL"))
        self.put("R923", {"T2": "UNDECIDABLE"})
        o, r, msgs = self.outcomes("R923")
        self.assertEqual(o, {})

    def test_r924_and_r926(self):
        self.put("R924", {"verdict": "PASS", "pair": "kraken_onetrading", "scored_days": 188,
                          "net_2x": {"net_bp": 2.4, "t_excess_over_cash": 2.2}})
        o, r, _ = self.outcomes("R924")
        self.assertEqual((o, r[0]["verdict"]), ({"R924-T3": "1"}, "CONFIRMED"))
        self.assertIn("PREREG silent", r[0]["notes"])
        self.put("R924", {"verdict": "INCONCLUSIVE", "net_2x": {}})
        o, r, _ = self.outcomes("R924")
        self.assertEqual((o, r[0]["verdict"]), ({}, "NULL"))
        # T3 FAIL (diff -0.20, week t -2.0): F940 = 0, NULL.
        self.put("R926", {"T3": "FAIL", "cells": {"skip1": {"2x": {"diff": [-0.2, 0.1, -2.0, 26],
                                                                   "net": [3.0, 1.0, 3.0, 26]}}}})
        o, r, _ = self.outcomes("R926")
        self.assertEqual((o, r[0]["verdict"]), ({"R926-T3": "0"}, "NULL"))

    def test_ids_order_placeholders_already_resolved_and_no_write(self):
        self.put("R877", {"T2": "FAIL", "T2b_absD": {"verdict": "SUPPORTED", "b": 1.2, "t": 2.4}, "cells": {}})
        self.put("R926", {"T3": "PASS", "cells": {}})
        before = digest(self.root)
        f, r, msgs = reg.rows_for(["R877", "R878", "R926"], self.root, date="2027-07-01",
                                  forecast_ids=["F1100", "F1101"], round_ids=["R990"])
        self.assertEqual([(x["row_id"], x["forecast_id"], x["outcome"]) for x in f],
                         [("F1100", "R877-T2", "0"), ("F1101", "R877-T2b", "1"), ("<F?>", "R926-T3", "1")])
        self.assertEqual([x["id"] for x in r], ["R990", "<R?>"])
        self.assertTrue(any(m.startswith("R878: not read yet") for m in msgs))
        self.assertEqual(digest(self.root), before)                 # nothing written
        for header, rows in ((reg.FORECAST_HEADER, f), (reg.ROUND_HEADER, r)):
            parsed = list(csv.reader(io.StringIO(reg.render(header, rows))))
            self.assertEqual({len(p) for p in parsed}, {len(header)})
        with open(self.root / "registry" / "forecasts.csv", "a", newline="") as fh:   # once resolved, skipped
            csv.writer(fh).writerow(["F1100", "resolve", "R877-T2", "2027-07-01", "", "", "x", "0", "test"])
        f, _, msgs = reg.rows_for(["R877"], self.root)
        self.assertEqual([x["forecast_id"] for x in f], ["R877-T2b"])
        self.assertTrue(any("already has a resolve row" in m for m in msgs))

    def test_forecast_keys_match_the_registry(self):
        with open(ROOT / "registry" / "forecasts.csv", newline="") as fh:
            rows = {r["row_id"]: r for r in csv.DictReader(fh)}
        for row_id, key in reg.FORECAST_KEYS.items():
            self.assertEqual((rows[row_id]["kind"], rows[row_id]["forecast_id"]), ("forecast", key), row_id)


if __name__ == "__main__":
    unittest.main()
