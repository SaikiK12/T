"""The recorder of Lighter's best prices: what is kept, and only whole hours."""
import csv
import gzip
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import record_lighter_best as r                                                  # noqa: E402

H = 1_000_000 * 3600_000                                                        # an hour's first ms


class T(unittest.TestCase):
    def feed(self, *q):
        b = r.Best()
        for s, bid, ask, bu, au in q:
            b.quote("BTC", bid, ask, bu, au, H + int(s * 1000))
        return b

    def rows(self, b):
        return [(x[0], x[4], x[5]) for v in b.rows.values() for x in v]

    def test_state_at_the_end_of_the_second(self):
        b = self.feed((0.1, 100, 101, 5000, 5000), (0.9, 200, 201, 5000, 5000), (1.0, 300, 301, 5000, 5000))
        self.assertEqual(b.rows[1_000_000], [(0, "BTC", "200", "201", 1, 1)])

    def test_quiet_seconds_are_thinned_but_ten_seconds_never_pass(self):
        b = self.feed(*((s, 10000, 10001, 5000, 5000) for s in range(0, 25)))
        self.assertEqual([x[0] for x in self.rows(b)], [0, 10, 20])

    def test_a_move_and_a_spread_are_kept_a_depth_alone_waits(self):
        b = self.feed((0, 10000, 10001, 5000, 5000), (1, 10002, 10003, 5000, 5000), (2, 10002, 10004, 5000, 5000), (3, 10002, 10004, 1999, 5000), (4, 10002, 10004, 1999, 5000), (12, 10002, 10004, 1999, 5000), (13, 10002, 10004, 1999, 5000))
        self.assertEqual(self.rows(b), [(0, 1, 1), (1, 1, 1), (2, 1, 1), (12, 0, 1)])

    def test_a_missing_side_changes_nothing(self):
        b = self.feed((0, 100, 101, 5000, 5000), (1, 0, 101, 0, 5000), (2, 100, 101, 5000, 5000))
        self.assertEqual(self.rows(b), [(0, 1, 1)])

    def test_only_whole_hours_and_never_twice(self):
        b = self.feed((0, 100, 101, 5000, 5000), (5, 200, 201, 5000, 5000), (3600, 300, 301, 5000, 5000), (3605, 400, 401, 5000, 5000))
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(r.write(Path(d), b, [(H + 1, H + 7_200_000)]), 1)                 # the first hour lacks its first millisecond
            f = list(Path(d).glob("*/*.csv.gz"))
            self.assertEqual(list(csv.reader(gzip.open(f[0], "rt"))), [["s", "coin", "bid", "ask", "deep_bid", "deep_ask"], ["0", "BTC", "300", "301", "1", "1"]])
            self.assertEqual(r.write(Path(d), b, [(H, H + 7_200_000)]), 1)
            self.assertEqual(r.write(Path(d), b, [(H, H + 7_200_000)]), 0)

    def test_flush_during_listen_keeps_a_closed_hour(self):
        b = self.feed((0, 100, 101, 5000, 5000), (5, 200, 201, 5000, 5000), (3600, 300, 301, 5000, 5000), (3605, 400, 401, 5000, 5000))
        with tempfile.TemporaryDirectory() as d:
            live = [(H, H + 3_605_000)]
            self.assertEqual(r.write(Path(d), b, live), 1)
            self.assertTrue(list(Path(d).glob("*/*.csv.gz")))


if __name__ == "__main__":
    unittest.main()
