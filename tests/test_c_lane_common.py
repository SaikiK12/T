"""Track C lane guard rails: implementation lock, commit check and data verification against provenance."""
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import c_lane_common as c


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


class LaneCommonTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "t@t")
        git(self.root, "config", "user.name", "t")
        (self.root / "lane").mkdir()
        (self.root / "impl.py").write_text("x = 1\n")
        git(self.root, "add", "impl.py")
        git(self.root, "commit", "-qm", "impl")

    def tearDown(self):
        self.tmp.cleanup()

    def test_lock_then_check_needs_commit(self):
        c.lock_impl("lane", ["impl.py"], root=self.root)
        with self.assertRaises(c.LaneError):            # the lock itself is not committed yet
            c.check_impl("lane", root=self.root)
        git(self.root, "add", "lane/IMPL.sha256")
        git(self.root, "commit", "-qm", "lock")
        self.assertEqual(len(c.check_impl("lane", root=self.root)), 1)

    def test_lock_refuses_overwrite_and_detects_change(self):
        c.lock_impl("lane", ["impl.py"], root=self.root)
        with self.assertRaises(c.LaneError):
            c.lock_impl("lane", ["impl.py"], root=self.root)
        (self.root / "impl.py").write_text("x = 2\n")
        with self.assertRaises(c.LaneError):
            c.check_impl("lane", root=self.root, require_git=False)

    def test_missing_lock(self):
        with self.assertRaises(c.LaneError):
            c.check_impl("lane", root=self.root, require_git=False)

    def test_verify_files(self):
        d = self.root / "data"
        d.mkdir()
        (d / "a.bin").write_bytes(b"abc")
        sha = hashlib.sha256(b"abc").hexdigest()
        prov = {"files": {"data/a.bin": {"status": "ok", "bytes": 3, "sha256": sha},
                          "data/b.bin": {"status": "failed", "bytes": None, "sha256": None}}}
        (self.root / "p.json").write_text(json.dumps(prov))
        self.assertEqual(c.verify_files("p.json", ["data/a.bin"], root=self.root), {"data/a.bin": sha})
        self.assertEqual(c.ok_files("p.json", root=self.root), ["data/a.bin"])
        with self.assertRaises(c.LaneError):
            c.verify_files("p.json", ["data/b.bin"], root=self.root)
        (d / "a.bin").write_bytes(b"abd")
        with self.assertRaises(c.LaneError):
            c.verify_files("p.json", ["data/a.bin"], root=self.root)


if __name__ == "__main__":
    unittest.main()
