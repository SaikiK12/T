import hashlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_ns as n                                                       # noqa: E402
import run_resting_weekend as r                                                  # noqa: E402

FRI = "2026-05-08"
SAT = int(pd.Timestamp("2026-05-09").value // 10 ** 6)
UP = lambda bp: 100 * __import__("numpy").exp(bp / 1e4)                           # noqa: E731


def bars(coin, closes, high=None, low=None, friday=SAT):
    out = [(coin, friday + (k - 51) * r.BAR, 100., 100., 100., 100., 1., 9) for k in range(50)]
    for k, c in enumerate(closes):
        h, lo = max((high or {}).get(k, c), c), min((low or {}).get(k, c), c)
        out.append((coin, friday + (k - 1) * r.BAR, UP(c), UP(h), UP(lo), UP(c), 1., 9))
    return pd.DataFrame(out, columns="coin t o h l c v n".split())


def market(*more, common=None, friday=SAT):
    flat = common or [0] * 14
    return pd.concat([bars(f"M{i}", flat, friday=friday) for i in range(6)] + list(more))


class RestingNs(unittest.TestCase):
    def test_the_same_fill_rule_as_the_share_book(self):
        p = market(bars("A", [0] * 14, low={3: -260}))
        q = r.fills(r.panel(p, ["2026-05-08"]))
        q = q[~q.coin.str.startswith("M")]
        self.assertEqual((len(q), q.side.iloc[0], q.bar.iloc[0]), (1, 1, 3))

    def test_a_quiet_fx_move_of_forty_bp_does_not_fill_at_two_hundred(self):
        p = market(bars("EUR", [0] * 14, low={3: -40}, high={5: 40}))
        q = r.fills(r.panel(p, ["2026-05-08"]))
        self.assertEqual(len(q[~q.coin.str.startswith("M")]), 0)

    def test_the_read_runs_once_and_only_on_the_frozen_page(self):
        p = market(bars("A", [0] * 14, low={3: -260}))
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d)
            (lane / "results").mkdir()
            (lane / "PREREG.md").write_text("page")
            (lane / "PREREG.sha256").write_text("0  PREREG.md\n")
            with patch.object(n, "LANE", lane), patch.object(n, "fetch", lambda: p), patch.object(n, "days", lambda: ["2026-05-08"]):
                with self.assertRaises(SystemExit):
                    n.main("read")
                (lane / "PREREG.sha256").write_text(hashlib.sha256(b"page").hexdigest() + "  PREREG.md\n")
                with redirect_stdout(StringIO()):
                    n.main("read")
                self.assertTrue((lane / "results/read.txt").exists())
                with self.assertRaises(SystemExit):
                    n.main("read")


if __name__ == "__main__":
    unittest.main()
