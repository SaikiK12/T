import unittest
from unittest import mock

from scripts import append_only_check as a

DIFF = """diff --git a/docs/LESSONS.md b/docs/LESSONS.md
--- a/docs/LESSONS.md
+++ b/docs/LESSONS.md
@@ -14,2 +14,0 @@
-## L094 · an old lesson
-- a line
@@ -30,0 +29,1 @@
+## L095 · a new lesson
diff --git a/docs/GATES.md b/docs/GATES.md
--- a/docs/GATES.md
+++ b/docs/GATES.md
@@ -87,3 +87,1 @@
-| 1 | R286 `experiments/reserved_batch1` | 2026-10-21 | 2020 1/4 | 10 | on or after 2026-11-03 |
-| Kraken 1 | R547 `experiments/stockperp_gap_v1` | 2026-12-07 | Kraken 1/4 | 1 | one run |
-Some prose under the table that may be rewritten.
+Rewritten prose.
diff --git a/registry/rounds.csv b/registry/rounds.csv
--- a/registry/rounds.csv
+++ b/registry/rounds.csv
@@ -400,0 +401,1 @@
+R548,2026-12-08,new_v1,a new row
"""


class AppendOnly(unittest.TestCase):
    def test_parses_removed_lines_by_file(self):
        r = a.removed_lines(DIFF)
        self.assertEqual(len(r["docs/LESSONS.md"]), 2)
        self.assertEqual(len(r["docs/GATES.md"]), 3)
        self.assertNotIn("registry/rounds.csv", r)            # an appended row removes nothing

    def test_whole_files_are_protected(self):
        bad = a.violations(a.removed_lines(DIFF))
        self.assertEqual(sum(p == "docs/LESSONS.md" for p, _ in bad), 2)
        self.assertNotIn("docs/GATES.md", {p for p, _ in bad})   # frozen input: frozen_inputs_check guards it
        self.assertIn("docs/GATES_ADDENDA.md", a.WHOLE)

    def test_rows_protect_matching_lines_only(self):
        rows = {"docs/GATES.md": __import__("re").compile(r"^\| *(\d+|[A-Za-z]+ \d+) *\| *R\d+ ")}
        with mock.patch.object(a, "ROWS", rows):
            gates = [ln for p, ln in a.violations(a.removed_lines(DIFF)) if p == "docs/GATES.md"]
        self.assertEqual(len(gates), 2)                        # the two reads rows, not the prose line
        self.assertTrue(all(ln.startswith("| ") for ln in gates))

    def test_allow_lets_a_deliberate_removal_pass(self):
        bad = a.violations(a.removed_lines(DIFF), {"docs/LESSONS.md", "docs/GATES.md"})
        self.assertEqual(bad, [])

    def test_a_new_branch_has_nothing_to_compare(self):
        self.assertEqual(a.diff_text(a.NULL_SHA, "HEAD"), "")


if __name__ == "__main__":
    unittest.main()
