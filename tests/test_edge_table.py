"""Known-answer tests for scripts/edge_table.py (MENDELEEV, 2026-12-23): classification rules, round outcomes,
Jeffreys intervals, the candidate score and an end-to-end build on a five-round fixture; round 2 (MENDELEEV2): the
PARTIAL-as-half sensitivity, the day's before/after delta and round-level overrides."""
import csv
import importlib.util
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("edge_table", ROOT / "scripts" / "edge_table.py")
et = importlib.util.module_from_spec(spec)
spec.loader.exec_module(et)


def write(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


class Rules(unittest.TestCase):
    def test_precise_keyword_beats_family(self):
        self.assertEqual(et.classify("Hedged staking S1: a non-rebasing LST in a wallet", family="P2")[0], "protocol")

    def test_family_default(self):
        self.assertEqual(et.classify("Market-cap size factor (Liu, Tsyvinski & Wu)", family="P6"),
                         ("classic", "family:P6"))

    def test_owner_stake_is_not_staking(self):
        # in this lab "stake" is the owner's capital; only staking/staked/stakers mean protocol staking
        mech, rule = et.classify("What the owner's stake earns at a regulated venue")
        self.assertNotEqual(mech, "protocol")

    def test_broad_keyword_and_curve_case(self):
        self.assertEqual(et.classify("Kraken capacity curve: walk cost at three sizes per decision"),
                         ("none", "keyword:cost"))
        loc, loc2, _ = et.locate("Kraken capacity curve: walk cost at three sizes per decision")
        self.assertEqual(loc, "cex_perp")   # lower-case "curve" is not the Curve AMM

    def test_location_primary_and_secondary(self):
        loc, loc2, rule = et.locate("Hedged staking S1: wstETH with a Hyperliquid short")
        self.assertEqual((loc, loc2), ("lst", "dex_perp"))
        self.assertEqual(et.locate("no venue words here")[0:2], ("cex_perp", ""))

    def test_override(self):
        self.assertEqual(et.classify("anything", override="segment"), ("segment", "override"))


class Outcomes(unittest.TestCase):
    def test_registry_rules(self):
        self.assertEqual(et.round_outcome({"verdict": "CONFIRMED"})[0], "PASS")
        self.assertEqual(et.round_outcome({"verdict": "PARTIAL",
                                           "notes": "Frozen verdict PASS (gate 0, seen years), recorded as PARTIAL"})[0],
                         "PASS")
        self.assertEqual(et.round_outcome({"verdict": "NULL"})[0], "FAIL")
        self.assertEqual(et.round_outcome({"verdict": "PARTIAL", "notes": "small"})[0], "PARTIAL")
        self.assertEqual(et.round_outcome({"status": "REGISTERED", "verdict": "PENDING"}),
                         ("OPEN", "registered/pending"))

    def test_lagging_registry(self):
        row = {"status": "RUNNING", "verdict": "PENDING", "notes": ""}
        self.assertEqual(et.round_outcome(row, ["PASS"]), ("PASS", "methods rid annotation"))
        self.assertEqual(et.round_outcome(row, ["PASS", "NULL"])[0], "FAIL")   # the cautious annotation wins
        self.assertEqual(et.round_outcome(row, (), "**T1 FAIL, T2 REVERSED.** A contract's first weeks pay less"),
                         ("FAIL", "FINDINGS headline"))

    def test_rid_annotation_regex(self):
        self.assertEqual(et.RID_OUTCOME.findall("R508 PASS (FINDINGS 2026-11-18: +24.28/+...)"), [("508", "PASS")])
        self.assertEqual(et.RID_OUTCOME.findall("R800 CONFIRMED on 2013-2019"), [("800", "CONFIRMED")])


class Numbers(unittest.TestCase):
    def test_jeffreys_closed_form(self):
        # Beta(1/2, 3/2) has CDF (2/pi)(asin(sqrt u) + sqrt(u(1-u))): the k=0, n=1 upper bound solves it = 0.975
        lo, hi = et.jeffreys(0, 1)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(2 / math.pi * (math.asin(math.sqrt(hi)) + math.sqrt(hi * (1 - hi))), 0.975, places=9)
        lo, hi = et.jeffreys(1, 2)
        self.assertAlmostEqual(lo + hi, 1.0, places=12)   # symmetric when k = n/2
        self.assertEqual(et.jeffreys(3, 3)[1], 1.0)
        self.assertEqual(et.jeffreys(0, 0), (0.0, 1.0))

    def test_shrink_and_score(self):
        self.assertAlmostEqual(et.shrunk_rate(1, 1, 0.154), (1 + 1.54) / 11, places=12)
        self.assertAlmostEqual(et.score(0.2, 2.0, 1, 1.0), 0.4, places=12)
        self.assertAlmostEqual(et.score(0.3, 1.5, 2, 0.8), 0.18, places=12)

    def test_mde_matches_hand_value(self):
        from lab import power
        # (z_0.95 + z_0.80) x 10 / sqrt(20) = (1.644854 + 0.841621) x 2.236068 = 5.5599
        self.assertAlmostEqual(power.mde(10, 20, deff=1.0), 5.5599, places=3)


class EndToEnd(unittest.TestCase):
    def test_fixture_build(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write(root / "registry" / "methods.csv", ["id", "method", "data_held", "status", "cheap", "note", "source", "rid"], [
                ["M1", "Hedged staking of wstETH with a Hyperliquid short", "Y", "TESTED", "1", "", "", "R101"],
                ["M2", "Listing fade: short new perps, 14 d returns", "Y", "TESTED", "1", "", "", "R102 NULL"],
                ["M3", "Cross-venue funding carry on Kraken + Hyperliquid", "Y", "TESTED", "1", "", "",
                 "R103 PASS (FINDINGS)"],
                ["M4", "Engine cross-check: push one fixed signal through two engines", "Y", "TESTED", "1", "", "", "-"],
            ])
            write(root / "registry" / "rounds.csv",
                  ["id", "date", "lane", "title", "status", "verdict", "trials", "prereg_sha", "path", "notes"], [
                      ["R101", "", "a", "hedged staking", "DONE", "CONFIRMED", "1", "", "", ""],
                      ["R102", "", "b", "listing fade", "DONE", "NULL", "1", "", "", ""],
                      ["R103", "", "c", "carry", "RUNNING", "PENDING", "1", "", "", ""],
                      ["R104", "", "d", "options straddle on Deribit", "DONE", "PARTIAL", "1", "", "",
                       "Frozen verdict PASS (gate 0)"],
                      ["R105", "", "e", "macro release", "REGISTERED", "PENDING", "1", "", "", ""],
                  ])
            write(root / "registry" / "edge_map_links.csv", ["item", "family"], [["M2", "E4"], ["M4", "X0"]])
            write(root / "registry" / "lane_families.csv", ["lane", "family"],
                  [["a", "carry"], ["b", "events"], ["c", "carry"], ["d", "options"], ["e", "events"]])
            write(root / "research" / "discovery" / "edge_candidates.csv", et.CAND_FIELDS, [
                ["K1", "test", "protocol", "lst", "", "", "", "", "1.0", "", "", "2.0", "1", "10", "20", "1", "", "", "",
                 "", "bp/day", "", "", "2"]])
            table, rounds, view = et.build(root)
            got = {t["id"]: (t["mechanism"], t["location"]) for t in table}
            self.assertEqual(got, {"M1": ("protocol", "lst"), "M2": ("forced", "cex_perp"),
                                   "M3": ("segment", "dex_perp"), "M4": ("none", "cex_perp")})
            out = {r["id"]: (r["outcome"], r["cells"]) for r in rounds}
            self.assertEqual(out["R101"], ("PASS", "protocol|lst"))
            self.assertEqual(out["R102"], ("FAIL", "forced|cex_perp"))
            self.assertEqual(out["R103"], ("PASS", "segment|dex_perp"))
            self.assertEqual(out["R104"], ("PASS", "insurance|options"))
            self.assertEqual(out["R105"][0], "OPEN")
            self.assertIn("| Protocol cash flow (staking, revenue share) | 1 | 1 | 1 | 0 | 0 | 100% |", view)
            self.assertIn("| Forced flow (rebalances, liquidations, unlocks, expiries, listings) | 1 | 1 | 0 | 0 | 1 | 0% |",
                          view)
            # candidate prior: p0 = 3 passes of 4 decided; row and column both 1 of 1 -> (1 + 7.5) / 11
            sc = et.score_candidates(et.read_candidates(root), et.rates(rounds, "mechanism"),
                                     et.rates(rounds, "location"), 0.75)
            self.assertAlmostEqual(sc[0]["prior"], round(8.5 / 11, 3), places=6)
            self.assertAlmostEqual(sc[0]["score"], round(8.5 / 11 * 2.0, 3), places=6)
            self.assertAlmostEqual(sc[0]["mde"], 5.56, places=2)
            self.assertIn("| 1 | K1 | 2 | test |", view)   # round-2 marker in the ranking


class RoundTwo(unittest.TestCase):
    """MENDELEEV2 additions: PARTIAL-as-half sensitivity, the day's before/after delta, round-level overrides."""

    def test_half_rate_by_hand(self):
        from collections import Counter
        self.assertAlmostEqual(et.half_rate(Counter(PASS=2, PARTIAL=1, FAIL=1)), 2.5 / 4, places=12)
        self.assertAlmostEqual(et.strict_rate(Counter(PASS=2, PARTIAL=1, FAIL=1)), 0.5, places=12)
        self.assertIsNone(et.half_rate(Counter()))

    def test_day_delta(self):
        rows = [{"id": "R1", "outcome": "PASS", "cells": "protocol|lst"},
                {"id": "R2", "outcome": "FAIL", "cells": "protocol|lst segment|cex_perp"},
                {"id": "R3", "outcome": "PARTIAL", "cells": "protocol|lst"}]
        before, after, day = et.day_delta(rows, "mechanism", day=("R2", "R3"))
        self.assertEqual((before["protocol"]["PASS"], sum(before["protocol"].values())), (1, 1))
        self.assertEqual(sum(after["protocol"].values()), 3)
        self.assertAlmostEqual(et.half_rate(after["protocol"]), 1.5 / 3, places=12)
        self.assertEqual(day["protocol"], ["R2 FAIL", "R3 PARTIAL"])
        self.assertNotIn("segment", before)

    def test_round_override_replaces_linked_cells(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write(root / "registry" / "methods.csv", ["id", "method", "data_held", "status", "cheap", "note", "source", "rid"], [
                ["M1", "Points-season-end exit discount (farmers leave at once) on ezETH", "Y", "PARTIAL", "1", "", "", "R885"],
            ])
            write(root / "registry" / "rounds.csv",
                  ["id", "date", "lane", "title", "status", "verdict", "trials", "prereg_sha", "path", "notes"],
                  [["R885", "", "x", "price of waiting", "DONE", "NULL", "22", "", "", ""]])
            write(root / "registry" / "edge_map_links.csv", ["item", "family"], [])
            table, rounds, view = et.build(root)
            self.assertEqual(rounds[0]["cells"], "time|lst")
            self.assertTrue(rounds[0]["via"].startswith("override:"))


if __name__ == "__main__":
    unittest.main()
