"""scripts/record_xyz_minutes.py: the clock, what is kept, and what a failed run leaves behind."""
import gzip
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import record_xyz_minutes as r  # noqa: E402


def at(*a):
    return datetime(*a, tzinfo=timezone.utc)


class Minutes(unittest.TestCase):
    def test_the_clock(self):
        day, a, b = r.window(at(2027, 1, 11, 6, 23))                            # a Monday
        self.assertEqual((str(day), a, b), ("2027-01-09", at(2027, 1, 8, 23), at(2027, 1, 11, 6)))
        self.assertEqual(str(r.window(at(2027, 1, 12, 2, 0))[0]), "2027-01-09")
        for late in (at(2027, 1, 11, 5, 0), at(2027, 1, 12, 12, 0), at(2027, 1, 14, 12, 0)):
            self.assertIsNone(r.window(late))
        self.assertGreater(at(2027, 1, 8, 23) + timedelta(minutes=5000), at(2027, 1, 12, 9))

    def test_long_week_ends(self):
        self.assertEqual(r.window(at(2027, 1, 4, 6, 11)), (at(2027, 1, 2).date(), at(2026, 12, 31, 23), at(2027, 1, 4, 6)))      # New Year's Day is a Friday
        self.assertIsNone(r.window(at(2027, 1, 18, 8, 11)))                     # Martin Luther King, a Monday: not over
        self.assertEqual(r.window(at(2027, 1, 19, 6, 11)), (at(2027, 1, 16).date(), at(2027, 1, 15, 23), at(2027, 1, 19, 6)))
        self.assertGreater(at(2026, 12, 31, 23) + timedelta(minutes=4950), at(2027, 1, 4, 8, 11))

    def run_(self, d, broken=()):
        now, t0 = at(2027, 1, 11, 6, 23), int(at(2027, 1, 8, 23).timestamp() * 1000)

        def ask(body):
            if body["type"] == "meta":
                return {"universe": [{"name": "xyz:A"}, {"name": "xyz:B"}, {"name": "xyz:OLD", "isDelisted": True}]}
            if body["req"]["coin"] in broken:
                raise OSError("no")
            c = {"o": "1", "h": "2", "l": "1", "c": "2", "v": "5"}
            return [{"t": t0 + m * 60000, "n": n, **c} for m, n in ((-1, 3), (0, 3), (1, 0), (3299, 1), (3300, 1))]
        with redirect_stdout(StringIO()):
            return r.record(d, now, ask, 0)

    def test_minutes_inside_the_window_with_a_trade_are_kept_once(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_(d), 0)
            f = Path(d) / "minutes/2027-01-09.csv.gz"
            self.assertEqual(gzip.decompress(f.read_bytes()).decode().split("\n")[:3], ["coin,minute,o,h,l,c,v,n", "A,0,1,2,1,2,5,3", "A,3299,1,2,1,2,5,1"])
            f.write_bytes(b"x")
            self.assertEqual(self.run_(d), 0)
            self.assertEqual(f.read_bytes(), b"x")

    def test_backup_cutoff_and_byte_identical_file(self):
        # Monday 4 Jan 2027: 09:11 Paris is 08:11 UTC; 10:30 Paris is 09:30 UTC. The frozen recorder refuses after that.
        self.assertIsNotNone(r.window(at(2027, 1, 4, 8, 11)))
        self.assertIsNone(r.window(at(2027, 1, 4, 9, 31)))
        self.assertIsNotNone(r.window(at(2027, 3, 29, 8, 11)))  # Monday after Good Friday
        self.assertIsNone(r.window(at(2027, 3, 29, 9, 31)))
        now, t0 = at(2027, 1, 4, 8, 11), int(at(2026, 12, 31, 23).timestamp() * 1000)

        def ask(body):
            if body["type"] == "meta":
                return {"universe": [{"name": "xyz:A"}]}
            c = {"o": "1", "h": "2", "l": "1", "c": "2", "v": "5"}
            return [{"t": t0, "n": 3, **c}]

        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            with redirect_stdout(StringIO()):
                self.assertEqual(r.record(a, now, ask, 0), 0)
                self.assertEqual(r.record(b, now, ask, 0), 0)
            fa, fb = Path(a) / "minutes/2027-01-02.csv.gz", Path(b) / "minutes/2027-01-02.csv.gz"
            self.assertEqual(fa.read_bytes(), fb.read_bytes())
            before = fa.read_bytes()
            with redirect_stdout(StringIO()):
                self.assertEqual(r.record(a, now, ask, 0), 0)
            self.assertEqual(fa.read_bytes(), before)
            with redirect_stdout(StringIO()):
                self.assertEqual(r.record(a, at(2027, 1, 4, 9, 31), ask, 0), 0)
            self.assertEqual(fa.read_bytes(), before)

    def test_a_run_that_misses_contracts_writes_nothing_and_says_so(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_(d, broken=("xyz:A",)), 1)
            self.assertFalse((Path(d) / "minutes").exists())


if __name__ == "__main__":
    unittest.main()
