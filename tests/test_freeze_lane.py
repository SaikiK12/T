import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import freeze_lane as F  # noqa: E402

HEAD = "# P\n\n- **Registry id:** R9. **Family:** calendar. **Method:** M1 (parents M2; rounds R3).\n"


class Freeze(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for d in ("tests", "scripts", "experiments/x/results"):
            (self.root / d).mkdir(parents=True)
        for f, t in (("tests/test_x.py", "a"), ("scripts/x.py", "b"), ("experiments/x/results/power.txt", "c"), ("experiments/x/PREREG.md", HEAD)):
            (self.root / f).write_text(t)
        self.addCleanup(self.tmp.cleanup)

    def go(self, code=0, files=("scripts/x.py", "tests/test_x.py")):
        return F.freeze("experiments/x", list(files), self.root, lambda *a, **k: SimpleNamespace(returncode=code))

    def test_freezes_once(self):
        rid, digest, names = self.go()
        self.assertEqual((rid, names), ("R9", ["scripts/x.py", "tests/test_x.py", "experiments/x/results/power.txt"]))
        self.assertEqual((self.root / "experiments/x/PREREG.sha256").read_text().split()[0], digest)
        self.assertEqual(json.loads((self.root / "experiments/x/inputs.json").read_text())["scripts/x.py"], F.sha(self.root / "scripts/x.py"))
        with self.assertRaises(SystemExit):
            self.go()

    def test_refuses(self):
        for change in ({"code": 1}, {"files": ["scripts/x.py"]}):
            with self.assertRaises(SystemExit):
                self.go(**change)
        (self.root / "experiments/x/PREREG.md").write_text(HEAD.replace("(parents M2; rounds R3)", "after R3"))
        with self.assertRaises(SystemExit):
            self.go()
        self.assertFalse((self.root / "experiments/x/PREREG.sha256").exists())
        self.assertFalse((self.root / "experiments/x/inputs.json").exists())


if __name__ == "__main__":
    unittest.main()
