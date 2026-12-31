"""The recorder of Hyperliquid's sliced orders, on answers written by hand."""
import csv
import gzip
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import record_hl_twap as rec  # noqa: E402

T = 1798700000000
order = lambda user, t, buy=True, s="5.0", m=60, **k: {"time": t, "user": user, "action": {"type": "twapOrder", "twap": {"a": 0, "b": buy, "s": s, "r": False, "m": m, "t": False}}, "error": None, "ended": None} | k  # noqa: E731
row = lambda i, t, status, start, side="B", sz="5.0", done="0.0", m=60: {"time": t // 1000, "twapId": i, "status": {"status": status}, "state": {"coin": "ETH", "side": side, "sz": sz, "executedSz": done, "executedNtl": "9", "minutes": m, "reduceOnly": False, "randomize": True, "timestamp": start}}  # noqa: E731


class Recorder(unittest.TestCase):
    def test_a_rejected_order_is_not_seen_and_the_first_sight_stays(self):
        seen = {}; rec.add(seen, [order("0xA", T), order("0xB", T, ended="error"), order("0xC", T, error="no margin")], 7); rec.add(seen, [order("0xA", T)], 9); rec.add(seen, None, 10)
        self.assertEqual(seen, {("0xa", True, 5.0, 60, T // 60000): 7})

    def test_one_line_an_order_with_its_last_word(self):
        seen = {("0xa", True, 5.0, 60, T // 60000 - 1): 77}
        h = [row(2, T + 9000000, "activated", T + 9000000, "A"), row(1, T + 60000, "terminated", T, done="2.0"), row(1, T, "activated", T), row(0, T - 90000000, "finished", T - 90000000)]
        w = rec.who("0xA"); self.assertEqual(rec.history("0xA", h, seen, T - 1000), [[1, w, "ETH", 1, "5.0", 60, 0, 1, T, 77, T + 60000, "terminated", .4], [2, w, "ETH", 0, "5.0", 60, 0, 1, T + 9000000, "", "", "activated", 0.0]])
        self.assertEqual(rec.history("0xA", h[::-1], seen, T - 1000)[0][11], "terminated"); self.assertEqual(rec.history("0xA", None, seen, 0), [])

    def test_an_account_is_four_digits(self): self.assertRegex(rec.who("0xABC"), "^[0-9a-f]{4}$"); self.assertEqual(rec.who("0xABC"), rec.who("0xabc"))

    def run_it(self, answers, minutes="10"):
        now, asked = [T / 1000], []
        def sleep(s): now[0] += s
        def get(url, body=None): asked.append(body and body["user"]); return answers(url, body)
        with tempfile.TemporaryDirectory() as d:
            rc = rec.main(["--out", d, "--minutes", minutes], lambda: now[0], sleep, get); f = list(Path(d).rglob("*.gz"))
            return rc, asked, list(csv.DictReader(io.StringIO(gzip.decompress(f[0].read_bytes()).decode()))) if f else None, [str(x.relative_to(d)) for x in f]

    def test_a_whole_run(self):
        rc, asked, rows, f = self.run_it(lambda u, b: [row(1, T, "activated", T)] if b else [order("0xA", T)])
        self.assertEqual((rc, asked), (0, [None] * 3 + ["0xa"])); self.assertEqual(f, ["2026-12-31/0653.twap.csv.gz"]); self.assertEqual((rows[0]["coin"], rows[0]["seen"], "9" in rows[0].values()), ("ETH", str(T), False)); self.assertEqual(list(rows[0]), rec.COLS)

    def test_a_silent_list_is_an_error(self): self.assertEqual(self.run_it(lambda u, b: None)[0], 1)

    def test_it_stops_by_itself(self):
        with tempfile.TemporaryDirectory() as d: self.assertEqual(rec.main(["--out", d], lambda: 1809302400, None, None), 0); self.assertEqual(list(Path(d).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
