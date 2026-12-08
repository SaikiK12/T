import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("gemini_intake", ROOT / "scripts" / "gemini_intake.py")
gi = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gi)


def write(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


class IntakeTest(unittest.TestCase):
    def test_sorts_every_kind_and_never_takes_protected_or_ledger(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            ours, theirs = Path(a), Path(b)
            for rel, text in {"server.ts": "old", "scripts/claude_tool.py": "mine", "docs/LESSONS.md": "L1\nL2\n",
                              "registry/rounds.csv": "a\n", "scripts/gem_tool.py": "v1", "same.md": "x"}.items():
                write(ours, rel, text)
            for rel, text in {"server.ts": "new", "scripts/claude_tool.py": "stale copy", "docs/LESSONS.md": "L1\nL3\n",
                              "registry/rounds.csv": "b\n", "scripts/gem_tool.py": "v2", "same.md": "x",
                              "scripts/brand_new.py": "n", "experiments/r1/PREREG.md": "p",
                              "paper_ledger/book.csv": "sealed", "node_modules/x.js": "x"}.items():
                write(theirs, rel, text)
            p = gi.plan(theirs, ours, added={"scripts/gem_tool.py"})
            self.assertEqual(p["new"], ["scripts/brand_new.py"])
            self.assertEqual(sorted(p["update"]), ["scripts/gem_tool.py", "server.ts"])
            self.assertEqual(p["kept ours"], ["scripts/claude_tool.py"])
            self.assertEqual(sorted(p["refused"]), ["docs/LESSONS.md", "experiments/r1/PREREG.md", "registry/rounds.csv"])
            self.assertEqual(p["appended lines"], {"docs/LESSONS.md": 1, "registry/rounds.csv": 1})
            self.assertNotIn("paper_ledger/book.csv", sum((p[k] for k in ("new", "update", "kept ours", "refused")), []))

    def test_refuses_a_copy_inside_the_repo(self):
        with self.assertRaises(SystemExit):
            gi.main([str(ROOT / "docs")])


if __name__ == "__main__":
    unittest.main()
