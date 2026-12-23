"""Known-answer tests for THINBOOK (R927): order-event book, impact mid, trimmed premium, hourly rate, fetch bounds."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from lab import thinbook as tb  # noqa: E402
import thinbook_fetch as tf  # noqa: E402


def el(ts, kind, uid, d, q, px, ot="Post", reason="", lu=None):
    o = {"uid": uid, "direction": d, "quantity": str(q), "limitPrice": str(px), "orderType": ot,
         "lastUpdateTimestamp": lu or ts}
    key = {"OrderUpdated": "newOrder", "OrderEditRejected": "oldOrder"}.get(kind, "order")
    return {"timestamp": ts, "event": {kind: {key: o, "reason": reason}}}


class TestThinBook(unittest.TestCase):
    def test_trimmed_mean_middle_30_of_60(self):
        # 1..60: drop 15 low and 15 high -> mean of 16..45 = 30.5
        self.assertAlmostEqual(tb.trimmed_mean(range(1, 61)), 30.5)

    def test_hourly_rate_units_and_cap(self):
        # premium 0.24% every minute -> 0.0024 / 24 = 0.0001 per hour = 24 bp/day
        r = tb.hourly_rate([0.0024] * 60, 24.0, 0.0025)
        self.assertAlmostEqual(r, 0.0001)
        self.assertAlmostEqual(float(tb.bp_day(r)), 24.0)
        # premium 12% -> 0.5%/h, clamped to the 0.25%/h cap; negative side too
        self.assertAlmostEqual(tb.hourly_rate([0.12] * 60), 0.0025)
        self.assertAlmostEqual(tb.hourly_rate([-0.12] * 60), -0.0025)

    def test_impact_mid_hand_case(self):
        bids, asks = [(10.0, 1.0), (9.0, 1.0)], [(11.0, 1.0), (14.0, 1.0)]
        # size 2: sell avg (10 + 9) / 2 = 9.5, buy avg (11 + 14) / 2 = 12.5 -> impact mid 11.0; plain mid 10.5
        self.assertAlmostEqual(tb.impact_mid(bids, asks, 2.0), 11.0)
        self.assertAlmostEqual(tb.impact_mid(bids, asks, 0.0), 10.5)
        # size 3 exceeds the depth: strict -> None, partial -> average of what is there
        self.assertIsNone(tb.impact_mid(bids, asks, 3.0))
        self.assertAlmostEqual(tb.impact_mid(bids, asks, 3.0, partial=True), 11.0)
        # premium sign: impact mid above the index is a positive premium
        self.assertAlmostEqual(tb.premium(11.0, 10.0), 0.1)

    def test_book_events(self):
        ev = [el(1, "OrderPlaced", "a", "Buy", 5, 10.0), el(2, "OrderPlaced", "b", "Sell", 4, 11.0),
              el(3, "OrderUpdated", "a", "Buy", 2, 10.0, reason="partial_fill"),
              el(4, "OrderPlaced", "c", "Sell", 1, 12.0, ot="IoC"),          # not resting
              el(5, "OrderEditRejected", "d", "Buy", 7, 9.0, lu=0),          # reveals an older resting order
              el(6, "OrderUpdated", "b", "Sell", 0, 11.0, reason="full_fill")]
        bk = tb.Book()
        for e in ev:
            bk.apply(tb.parse(e))
        bids, asks = bk.levels()
        self.assertEqual(bids, [(10.0, 2.0), (9.0, 7.0)])
        self.assertEqual(asks, [])
        bk.apply(tb.parse(el(7, "OrderCancelled", "a", "Buy", 2, 10.0)))
        self.assertEqual(bk.levels()[0], [(9.0, 7.0)])

    def test_uncross_drops_staler(self):
        bk = tb.Book()
        bk.apply(tb.parse(el(1, "OrderPlaced", "old", "Buy", 1, 11.0)))
        bk.apply(tb.parse(el(9, "OrderPlaced", "new", "Sell", 1, 10.5)))
        self.assertEqual(bk.uncross(), 1)
        self.assertEqual(bk.levels(), ([], [(10.5, 1.0)]))

    def test_fetch_bounds(self):
        ms = tf.ms
        self.assertTrue(tf.bounds_ok("cal", ms("2026-01-05T11:30"), ms("2026-01-05T13:00")))
        self.assertFalse(tf.bounds_ok("cal", ms("2026-06-01T23:30"), ms("2026-06-02T00:30")))
        self.assertFalse(tf.bounds_ok("cal", ms("2025-12-16T23:00"), ms("2025-12-17T01:00")))
        self.assertTrue(tf.bounds_ok("oot", ms("2025-12-16T22:00"), ms("2025-12-17T00:00")))
        self.assertFalse(tf.bounds_ok("oot", ms("2025-12-16T23:30"), ms("2025-12-17T00:20")))
        self.assertFalse(tf.bounds_ok("oot", ms("2026-10-01T00:00"), ms("2026-10-01T01:00")))


if __name__ == "__main__":
    unittest.main()
