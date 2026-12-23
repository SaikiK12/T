"""Known-answer test for scripts/x_stepdecay_forward_label.py (R923 T2 label on the days unseen at the freeze), on the
synthetic root of tests/test_x_stepdecay.py: Kraken pays 2e-5/h on A, 1e-5/h on B, 0 on C, HL 0, identical prices,
K 3, decisions 2026-10-01..2026-10-30. Label window from 2026-10-11: 20 days, gross 20 x 7.2 = 144 bp, the 4 closing
leg-sides on the last day inside it, the 4 entry leg-sides on 10-01 outside it.
- 14 bp: (144 - 4 x 14) / (2 x 3) / 20 = 0.73333 bp/day; 7 bp: (144 - 28) / 120 = 0.96667; 21 bp: 0.5"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import x_stepdecay_forward_label as fl  # noqa: E402
from tests import test_x_stepdecay as base  # noqa: E402  (module import: its tests are not re-collected here)

H = fl.r.H


class TestLabel(unittest.TestCase):
    def test_known_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            arch, fwd, table, end, warm = base.TestForwardRead._root(None, tmp)
            out = Path(tmp) / "out"
            kw = dict(arch=arch, table=table, k=3, last_day="2026-10-31", warm=warm, label_first="2026-10-11",
                      check_prereg=False)
            with self.assertRaises(SystemExit):                    # the frozen decisive read must come first
                fl.label(fwd, now_ms=end + H, out_dir=out, n_post=0.6, **kw)
            res = fl.label(fwd, now_ms=end + H, out_dir=out, n_post=0.6, require_decisive=False, **kw)
            self.assertEqual(res["days"], 20)
            self.assertAlmostEqual(res["cells"]["2x"]["mean"], (144 - 56) / 120, places=9)
            self.assertAlmostEqual(res["cells"]["1x"]["mean"], (144 - 28) / 120, places=9)
            self.assertAlmostEqual(res["cells"]["3x"]["mean"], (144 - 84) / 120, places=9)
            self.assertAlmostEqual(res["threshold_frozen_bp_day"], 0.74800 * 0.6, places=4)
            self.assertEqual(res["vs_frozen_threshold"], "PASS")
            with self.assertRaises(SystemExit):                    # read once
                fl.label(fwd, now_ms=end + H, out_dir=out, n_post=0.6, require_decisive=False, **kw)


if __name__ == "__main__":
    unittest.main()
