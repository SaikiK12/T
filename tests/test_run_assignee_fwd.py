"""R1435: the week's ask, computed by hand."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent.parent / "scripts")]
import run_assignee_fwd as f  # noqa: E402


def q(*rows): return pd.DataFrame(rows, columns=["day", "ask", "part", "before"])


class Forward(unittest.TestCase):
    def test_dates(self):
        self.assertEqual([str(pd.Timestamp(t, unit="s")) for t in (f.START, f.END)], ["2026-12-30 00:00:00", "2027-04-01 00:00:00"])
        self.assertEqual([f.monday(d) for d in ("2026-12-28", "2026-12-30", "2027-01-03", "2027-01-04")], ["2026-12-28"] * 3 + ["2027-01-04"])
        self.assertLessEqual(f.WARM, f.START - 30 * 86400)

    def test_best_ask(self):
        """2,000 x (23 - 15) = 16,000 against 1,000 x (30 - 15) = 15,000, then 1,100 x 15 = 16,500."""
        x = q(("2026-12-07", 23.0, 2000.0, 0), ("2026-12-27", 30.0, 1000.0, 0)); self.assertEqual(f.best_ask(x, "2026-12-28"), 23.0)
        x = q(("2026-12-07", 23.0, 2000.0, 0), ("2026-12-27", 30.0, 1100.0, 0)); self.assertEqual(f.best_ask(x, "2026-12-28"), 30.0)

    def test_best_ask_reads_28_days_and_never_the_week_itself(self):
        x = q(("2026-11-29", 60.0, 9e5, 0), ("2026-11-30", 23.0, 100.0, 0), ("2026-12-28", 50.0, 9e5, 0)); self.assertEqual(f.best_ask(x, "2026-12-28"), 23.0)

    def test_best_ask_without_lots_is_the_dearest(self):
        self.assertEqual(f.best_ask(q(), "2026-12-28"), 60.0)

    def test_follow(self):
        """The first week's ask comes from December; the absent lot (before 90) never chooses an ask; days outside the window are left out."""
        x = q(("2026-12-20", 23.0, 2000.0, 0), ("2026-12-21", 40.0, 9e5, 90), ("2026-12-29", 23.0, 7.0, 0), ("2026-12-30", 23.0, 8.0, 0), ("2026-12-30", 30.0, 1.0, 0),
              ("2027-01-02", 30.0, 3000.0, 0), ("2027-01-05", 30.0, 9.0, 0), ("2027-01-05", 23.0, 1.0, 0), ("2027-01-04", 23.0, 4.0, 0), ("2027-01-06", 30.0, 5.0, 40), ("2027-01-07", 30.0, 6.0, 0))
        got, asks = f.follow(x, "2026-12-30", "2027-01-06"); self.assertEqual(asks, {"2026-12-28": 23.0, "2027-01-04": 30.0}); self.assertEqual(got.part.tolist(), [8.0, 9.0])
        self.assertEqual(f.follow(x, "2026-12-30", "2027-01-06", 1e9)[0].part.tolist(), [8.0, 9.0, 5.0])

    def test_sell_uses_three_times_our_dollars(self):
        y = pd.DataFrame(dict(t=[6000, 7000], side="Buy", maker="Limit", price=[99.9, 99.8], mark=100.0, usd=[300.0, 300.0]))
        e = pd.DataFrame([("PF_XBTUSD", "Buy", 0, 0, 100.0, 200.0)], columns=["coin", "side", "t0", "t1", "mark", "part"]); s = f.sell(e, lambda _: y); self.assertEqual(s.end5[0], 7000); self.assertAlmostEqual(s.after5[0], (10.01 + 20.04) / 2, 1)

    def test_a_change_of_the_rules_ends_the_window(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "change.csv"; self.assertEqual(f.last_day(p), f.END); p.write_text("date,url,quote,read_on\n2027-03-10,u,q,r\n2027-02-13,u,q,r\n"); self.assertEqual(f.last_day(p), f.START + 45 * 86400)
            p.write_text("date,url,quote,read_on\n2027-02-12,u,q,r\n"); self.assertRaises(SystemExit, f.last_day, p)

    def test_seal(self):
        """A changed page or a changed program stops the look."""
        with tempfile.TemporaryDirectory() as d, mock.patch.object(f, "R", Path(d)):
            p = Path(d); (p / "PREREG.md").write_text("page"); (p / "x.py").write_text("1"); h = {n: hashlib.sha256((p / n).read_bytes()).hexdigest() for n in ("PREREG.md", "x.py")}
            (p / "PREREG.sha256").write_text(h["PREREG.md"] + "  PREREG.md\n"); (p / "inputs.json").write_text(json.dumps({"x.py": h["x.py"]})); self.assertEqual(f.frozen(p), h["PREREG.md"])
            (p / "x.py").write_text("2"); self.assertRaises(SystemExit, f.frozen, p); (p / "x.py").write_text("1"); (p / "PREREG.md").write_text("Page"); self.assertRaises(SystemExit, f.frozen, p)

    def test_plain(self):
        """200 dollars bought 23 bp under 100, sold at 99.95: 23 - 10 - 5 = 8 bp = 0.16 dollar, over two days."""
        y = pd.DataFrame(dict(t=[6000], side="Buy", maker="Limit", price=[99.95], mark=100.0, usd=[600.0]))
        e = pd.DataFrame([("PF_XBTUSD", "Buy", 0, 0, 100.0, 200.0, 23.0, "2027-01-01")], columns=["coin", "side", "t0", "t1", "mark", "part", "ask", "day"])
        self.assertIn("1 lots, 200 $ taken, +0.08 $ a day", f.plain(e, lambda _: y, "2027-01-01", "2027-01-02")); self.assertEqual(f.plain(e[:0], None, "2027-01-01", "2027-01-02"), "no lot")

    def test_an_empty_window_says_too_few_and_the_side_line_has_no_word(self):
        z = pd.DataFrame(columns=["coin", "side", "t0", "t1", "mark", "usd", "left", "part", "ask", "day", "before"]).astype({"part": float, "ask": float, "before": float, "day": str})
        with mock.patch.object(f, "store", return_value=(None, None)), mock.patch.object(f, "lots", side_effect=lambda *_: z.copy()): s = f.answer([], f.START, f.END)
        self.assertEqual(s.count("WORD"), 1); self.assertIn("WORD: TOO FEW", s)

    def test_no_look_before_the_date(self):
        with mock.patch.object(f.dt, "datetime") as d:
            d.now.return_value.timestamp.return_value = f.END + 3600
            with self.assertRaises(SystemExit) as e: f.look()
        self.assertIn("not before", str(e.exception))


if __name__ == "__main__":
    unittest.main()
