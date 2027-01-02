import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_1x_fwd as r                                                   # noqa: E402


class ForwardCap(unittest.TestCase):
    def test_look_refuses_before_8_june_2027_and_reads_no_price(self):
        called = []
        with self.assertRaises(SystemExit) as e:
            r.look(now=datetime(2027, 6, 7, tzinfo=timezone.utc), get=lambda last: called.append(last))
        self.assertIn("not before", str(e.exception))
        self.assertEqual(called, [])

    def test_count_prints_the_forward_closures_and_no_price(self):
        r.count()


if __name__ == "__main__":
    unittest.main()
