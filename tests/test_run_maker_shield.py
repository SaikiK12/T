"""Maker Protection pilot: the terms computed by hand."""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent.parent / "scripts")]
import run_maker_shield as m  # noqa: E402


class Shield(unittest.TestCase):
    def test_fills(self):
        """A resting buy at 99 under a mark of 100; the mark opens at 99.5 two minutes later (one full minute after) and 98 six minutes later."""
        d = pd.DataFrame(dict(t=[30_000, 30_000, 30_000], maker=["Post", "Limit", "Assignment"], taker="IoC", side=["Buy", "Sell", "Buy"], usd=1.0, price=[99.0, 101.0, 99.0], mark=100.0))
        x = m.fills(d, pd.Series({2: 99.5, 6: 98.0})); self.assertEqual(len(x), 2); a, b = x.iloc[0], x.iloc[1]
        self.assertAlmostEqual(a.half, 1e4 * (100 / 99 - 1)); self.assertAlmostEqual(a.keep1, 1e4 * (99.5 / 99 - 1)); self.assertAlmostEqual(a.keep5, 1e4 * (98 / 99 - 1)); self.assertAlmostEqual(b.keep1, -1e4 * (99.5 / 101 - 1))

    def test_cells_cap_the_dollars(self):
        """400 dollars at 10 bp and 5,000 counted as 500 at 1 bp: (4,000 + 500) / 900 = 5."""
        x = pd.DataFrame(dict(coin="A", day="d", usd=[400.0, 5000.0], half=[10.0, 1.0], keep1=0.0, keep5=0.0)); c = m.cells(x); self.assertEqual(c.w[0], 900.0); self.assertAlmostEqual(c.half[0], 5.0)

    def test_switch(self):
        """Covered contracts gain 3, the others 1: 2 due to the switch, no error since each group moves as one."""
        c = pd.DataFrame([(k, d, 100.0, v) for k, b, a in (("A", 1, 4), ("B", 2, 5), ("C", 0, 1), ("D", 5, 6)) for d, v in (("2026-09-23", b), ("2026-09-25", a))], columns=["coin", "day", "w", "keep1"]).astype({"keep1": float})
        x, e, a, b = m.switch(c, "keep1", {"A", "B"}, "2026-09-24"); self.assertAlmostEqual(x, 2.0); self.assertAlmostEqual(e, 0.0); self.assertEqual((a, b), (2, 2))

    def test_no_reserved_contract(self):
        w = set(m.waves().coin); self.assertFalse({"PF_CROUSD", "PF_AAPLXUSD", "PF_ZIGUSD", "PF_SNDKUSD"} & w); self.assertIn("PF_ATOMUSD", w)


if __name__ == "__main__":
    unittest.main()
