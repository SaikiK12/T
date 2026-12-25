"""Guards of scripts/x_redeem_fwd.py (R942 T3): refusal before 2027-06-30T01:00Z, the preflight, the one-shot read."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import x_redeem_fwd as F  # noqa: E402

BEFORE = F.READ_FROM - 1
AFTER = F.READ_FROM + 60


class Guards(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_refuse_before_the_read_date(self):
        for fn in (F.fetch, F.read):
            with self.subTest(fn=fn.__name__):
                with self.assertRaises(F.Refused) as cm:
                    fn(now=BEFORE)
                self.assertIn("on or after 2027-06-30T01:00Z", str(cm.exception))
        self.assertEqual(F.READ_FROM, 1814317200)            # 2027-06-30T01:00:00Z
        self.assertEqual(F.END_TS, 1814313600)               # 2027-06-30T00:00:00Z, window end (exclusive)

    def test_preflight_fails_without_the_fetch_and_writes_no_marker(self):
        folder, res = self.tmp / "fwd", self.tmp / "results"
        folder.mkdir()
        self.assertEqual(F.read(now=AFTER, folder=folder, res=res), F.PREFLIGHT_EXIT)
        self.assertFalse((res / ".fwd_read_started").exists())

    def test_preflight_share_rule(self):
        folder = self.tmp / "fwd"
        folder.mkdir()
        for n in F.NEEDED:
            (folder / n).write_text("")
        recs = [{"url": "u", "status": 200}] * 2 + [{"url": "u", "status": 429}] * 2
        (folder / "fetch_log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
        self.assertTrue(any("DATA_GAP" in b for b in F.preflight(folder)))      # 50% < 75%
        recs = [{"url": "u", "status": 200}] * 3 + [{"url": "u", "status": 429}]
        (folder / "fetch_log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
        self.assertEqual(F.preflight(folder), [])                                  # 75%

    def test_second_read_refused(self):
        folder, res = self.tmp / "fwd", self.tmp / "results"
        folder.mkdir()
        res.mkdir()
        for n in F.NEEDED:
            (folder / n).write_text("")
        (folder / "fetch_log.jsonl").write_text(json.dumps({"url": "u", "status": 200}) + "\n")
        (res / ".fwd_read_started").write_text("2027-06-30T01:05:00Z")
        with self.assertRaises(F.Refused) as cm:
            F.read(now=AFTER, folder=folder, res=res)
        self.assertIn("already ran", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
