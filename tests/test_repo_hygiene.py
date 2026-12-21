import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import repo_hygiene as h

WORKFLOW = """on:
  push:
    paths: ['tests/**', 'experiments/*/results/**']
jobs:
  tick:
    steps:
      - run: python scripts/forward_y.py && git add experiments/lane_a/journal/ experiments/
"""
LANES = {"experiments/lane_a": {"prereg": True, "text": ""},
         "experiments/lane_b": {"prereg": False, "text": "| results/daily.npz | sha256 abc |"}}


def ctx():
    return h.context(frozen={"scripts/run_x.py": 3}, append_only=["docs/LESSONS.md"], workflow_texts=[WORKFLOW],
                     lanes=LANES)


class TempNames(unittest.TestCase):
    def test_temp_names(self):
        for p in ["a/x.tmp", "x.bak", "docs/.notes.md.swp", "notes.md~", "d/.DS_Store", "Thumbs.db", "nohup.out",
                  "lab/__pycache__/m.cpython-312.pyc", "nb/.ipynb_checkpoints/a.ipynb", "a.orig", "a.rej",
                  ".forward_loop.pid", "X.TMP"]:
            self.assertTrue(h.is_temp(p), p)
        for p in ["template.py", "docs/bak_notes.md", "scripts/tmp_report.py", "x.tmpl", "pidfile.md",
                  "experiments/a/results/.read_started", "README.md"]:
            self.assertFalse(h.is_temp(p), p)


class Protection(unittest.TestCase):
    def test_reasons_per_source(self):
        c = ctx()
        self.assertEqual(h.protection("scripts/run_x.py", c), ["frozen: hashed by 3 PREREG(s)"])
        self.assertEqual(h.protection("docs/LESSONS.md", c), ["append-only journal"])
        self.assertEqual(h.protection("scripts/forward_y.py", c), ["named in a workflow"])
        self.assertEqual(h.protection("experiments/lane_a/journal/2026.csv", c),
                         ["lane evidence: experiments/lane_a has PREREG.md", "named in a workflow"])
        self.assertEqual(h.protection("experiments/lane_b/results/daily.npz", c),
                         ["named in experiments/lane_b FINDINGS/PREREG/hash list"])
        self.assertEqual(h.protection("scripts/README.md", c), ["generated view"])
        self.assertTrue(h.protection("research/mexc_funding_forecasts/data/a.json", c)[0].startswith("hashed"))

    def test_unprotected_paths(self):
        c = ctx()
        for p in ["experiments/lane_b/results/other.npz", "tests/test_a.py", "docs/notes.md",
                  "experiments/lane_c/x.csv"]:
            self.assertEqual(h.protection(p, c), [], p)

    def test_actions(self):
        self.assertEqual(h.action("temp_artifact", []), "safe-fix")
        self.assertEqual(h.action("ignored_but_tracked", []), "safe-fix")
        self.assertEqual(h.action("large", []), "review (owner)")
        self.assertEqual(h.action("temp_artifact", ["a", "b"]), "keep (protected: a; +1 more)")
        self.assertEqual(h.action("duplicate_blob", ["a"], all_protected=False), "review (owner)")


class Audit(unittest.TestCase):
    FILES = {
        "experiments/lane_b/raw/1.json": ("b1", 2), "experiments/lane_b/raw/2.json": ("b1", 2),
        "experiments/lane_b/raw/3.json": ("b1", 2), "docs/a.md": ("b2", 10), "docs/b.md": ("b2", 10),
        "a/b/c/d/e/f/g.txt": ("b3", 1), "a/b/c/d/e/f/h/i.txt": ("b4", 1), "a/b/c/d/e/x/y.txt": ("b5", 1),
        "a/b/c/d/e/z.txt": ("b6", 1),
        "experiments/lane_a/results/.read_started": ("e0", 0), "experiments/lane_a/x.tmp": ("b7", 3),
        "docs/old.bak": ("b8", 3), "research/big.bin": ("b9", 50), "experiments/lane_a/run.log": ("b10", 4),
        "experiments/lane_a/raw.tar.gz": ("b11", 4), "README.md": ("b12", 5), "stray.txt": ("b13", 1),
    }
    WHAT = {"README.md", "a", "docs", "experiments", "research"}

    def run_audit(self):
        return h.audit(self.FILES, ["engine/Cargo.lock"], ctx(), self.WHAT, large_bytes=50, depth_limit=7)

    def by(self, cat):
        return [f for f in self.run_audit() if f["category"] == cat]

    def test_duplicates_group_at_three_paths(self):
        dup = self.by("duplicate_blob")
        self.assertEqual(len(dup), 1)
        self.assertEqual(len(dup[0]["paths"]), 3)
        self.assertEqual(dup[0]["action"], "review (owner)")      # lane_b has no PREREG and names none of them

    def test_deep_nesting_grouped_by_the_folder_that_crosses_the_limit(self):
        deep = {f["note"]: f["paths"] for f in self.by("deep_nesting")}
        self.assertEqual(deep, {"depth 7-8 under a/b/c/d/e/f/": ["a/b/c/d/e/f/g.txt", "a/b/c/d/e/f/h/i.txt"],
                                "depth 7 under a/b/c/d/e/x/": ["a/b/c/d/e/x/y.txt"]})

    def test_other_categories_and_actions(self):
        fs = self.run_audit()
        temp = {f["paths"][0]: f["action"] for f in fs if f["category"] == "temp_artifact"}
        self.assertEqual(temp["docs/old.bak"], "safe-fix")
        self.assertTrue(temp["experiments/lane_a/x.tmp"].startswith("keep"))     # a PREREG lane is never safe-fix
        self.assertEqual([f["paths"] for f in fs if f["category"] == "large"], [["research/big.bin"]])
        self.assertEqual([f["paths"] for f in fs if f["category"] == "empty"],
                         [["experiments/lane_a/results/.read_started"]])
        self.assertEqual([f["paths"] for f in fs if f["category"] == "root_entries"], [["stray.txt"]])
        logs = [f for f in fs if f["category"] == "logs_and_archives"]
        self.assertEqual([f["note"] for f in logs], ["experiments/lane_a: 1 .log, 1 .tar.gz"])
        self.assertEqual([f["paths"] for f in fs if f["category"] == "ignored_but_tracked"], [["engine/Cargo.lock"]])
        self.assertTrue(all(f["action"] for f in fs))
        s = h.summary(fs)
        self.assertEqual(s["categories"]["temp_artifact"]["safe-fix"], 1)
        self.assertEqual(sum(s["actions"].values()), len(fs))
        md = h.render_md({"head": "0" * 40, "tracked": len(self.FILES), "large_mib": 5, "depth": 7, "summary": s,
                          "findings": fs})
        for cat in h.CATEGORIES:
            self.assertIn(f"| {cat} |", md)


class Check(unittest.TestCase):
    WHAT = {"README.md", ".gitignore"}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.git("init", "-q")
        self.write("README.md", "x")
        self.write(".gitignore", "*.lock\n!keep.lock\n")
        self.write("big.bin", "b" * 2000)
        self.commit()

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@t"}
        return subprocess.run(["git", *args], cwd=self.root, env=env, check=True, capture_output=True,
                              text=True).stdout

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "c")
        return self.git("rev-parse", "HEAD").strip()

    def check(self, *args, **kw):
        return h.run_check(*args, root=self.root, what=self.WHAT, max_mib=0.001, **kw)   # 0.001 MiB = 1048 bytes

    def test_added_temp_and_ignored_files_fail(self):
        self.write("src/x.tmp", "t")
        self.write("src/a.lock", "l")
        self.write("src/keep.lock", "k")
        self.git("add", "-f", "src/x.tmp", "src/a.lock", "src/keep.lock")
        fails, _ = self.check()
        self.assertEqual(len(fails), 2, fails)
        self.assertTrue(fails[0].startswith("ignored by .gitignore but added: src/a.lock"))
        self.assertTrue(fails[1].startswith("temp artifact added: src/x.tmp"))

    def test_normal_file_passes_and_modified_large_file_passes(self):
        self.write("src/a.py", "print(1)\n")
        self.git("add", "src/a.py")
        self.write("big.bin", "b" * 5000)
        self.assertEqual(self.check(), ([], []))
        self.write("src/b.tmp", "t")                  # control: the same diff with one temp file fails
        self.git("add", "-f", "src/b.tmp")
        self.assertEqual(self.check()[0], ["temp artifact added: src/b.tmp"])

    def test_new_large_file_fails_unless_allowed_lane_evidence(self):
        self.write("src/new.bin", "n" * 5000)
        self.write("experiments/l/PREREG.md", "# PREREG\n")
        self.write("experiments/l/results/big.bin", "n" * 5000)
        self.git("add", "src/new.bin", "experiments/l")
        fails, _ = self.check(allow={"src/new.bin", "experiments/l/results/big.bin"})
        self.assertEqual(len(fails), 1)
        self.assertTrue(fails[0].startswith("large file added: src/new.bin"))
        fails, _ = self.check()
        self.assertEqual(len(fails), 2)

    def test_deep_path_only_warns_and_untracked_root_file_fails(self):
        self.write("a/b/c/d/e/f/g.txt", "x")
        self.git("add", "a")
        fails, warns = self.check()
        self.assertEqual((fails, warns), ([], ["deep path added (depth 7): a/b/c/d/e/f/g.txt"]))
        self.write("notes.txt", "x")
        fails, _ = self.check()
        self.assertEqual(fails, ["new root file not described in scripts/repo_tree.py WHAT: notes.txt"])

    def test_commit_range(self):
        base = self.git("rev-parse", "HEAD").strip()
        self.write("src/x.bak", "t")
        self.write("big.bin", "b" * 9000)
        head = self.commit()
        fails, _ = self.check(base, head)
        self.assertEqual(fails, ["temp artifact added: src/x.bak"])


if __name__ == "__main__":
    unittest.main()
