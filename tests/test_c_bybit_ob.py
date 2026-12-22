"""Bybit ob500/ob200 archive reader: snapshot + deltas give the right touch; size 0 deletes a level."""
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

from lab import c_bybit_ob as ob


def msg(typ, ts, b=(), a=()):
    return json.dumps({"topic": "orderbook.500.SOLUSDT", "type": typ, "ts": ts,
                       "data": {"s": "SOLUSDT", "b": [list(x) for x in b], "a": [list(x) for x in a]}})


class BybitObTest(unittest.TestCase):
    def test_snapshot_then_deltas(self):
        lines = [
            msg("snapshot", 1000, b=[("10.0", "1"), ("9.9", "2")], a=[("10.1", "3"), ("10.2", "4")]),
            msg("delta", 1100, b=[("10.05", "5")]),                   # better bid
            msg("delta", 1200, a=[("10.1", "0")]),                    # best ask deleted -> 10.2
            msg("delta", 1300, b=[("10.05", "0"), ("10.0", "0")]),    # two bids deleted -> 9.9
            msg("delta", 1400, b=[("9.9", "7")]),                     # size change at the touch
        ]
        r = ob.top_of_book(lines)
        self.assertEqual(r["ts"].tolist(), [1000, 1100, 1200, 1300, 1400])
        self.assertEqual(r["bid"].tolist(), [10.0, 10.05, 10.05, 9.9, 9.9])
        self.assertEqual(r["bsz"].tolist(), [1.0, 5.0, 5.0, 2.0, 7.0])
        self.assertEqual(r["ask"].tolist(), [10.1, 10.1, 10.2, 10.2, 10.2])
        self.assertEqual(r["asz"].tolist(), [3.0, 3.0, 4.0, 4.0, 4.0])

    def test_zero_size_deletes_and_empty_side_is_nan(self):
        lines = [msg("snapshot", 1, b=[("5", "1")], a=[("6", "1")]), msg("delta", 2, b=[("5", "0")])]
        r = ob.top_of_book(lines)
        self.assertTrue(np.isnan(r["bid"][1]))
        self.assertEqual(r["ask"][1], 6.0)

    def test_deep_update_does_not_change_touch_and_is_dropped(self):
        lines = [msg("snapshot", 1, b=[("5", "1")], a=[("6", "1")]), msg("delta", 2, b=[("4", "9")]),
                 msg("delta", 3, a=[("7", "9")])]
        r = ob.top_of_book(lines)
        self.assertEqual(r["ts"].tolist(), [1])

    def test_new_snapshot_resets_and_deltas_before_first_snapshot_ignored(self):
        lines = [msg("delta", 0, b=[("99", "1")]),
                 msg("snapshot", 1, b=[("5", "1")], a=[("6", "1")]),
                 msg("snapshot", 2, b=[("3", "1")], a=[("4", "1")])]
        st = {}
        r = ob.top_of_book(lines, stats=st)
        self.assertEqual(r["bid"].tolist(), [5.0, 3.0])
        self.assertEqual(st["snapshots"], 2)

    def test_same_ts_keeps_last_message(self):
        lines = [msg("snapshot", 1, b=[("5", "1")], a=[("6", "1")]), msg("delta", 2, b=[("5.5", "1")]),
                 msg("delta", 2, b=[("5.5", "0")])]
        r = ob.top_of_book(lines)
        self.assertEqual(r["ts"].tolist(), [1, 2])
        self.assertEqual(r["bid"].tolist(), [5.0, 5.0])

    def test_best_deleted_then_readded_same_message(self):
        lines = [msg("snapshot", 1, b=[("5", "1"), ("4", "1")], a=[("6", "1")]),
                 msg("delta", 2, b=[("5", "0"), ("5", "2")])]
        r = ob.top_of_book(lines)
        self.assertEqual(r["bid"].tolist(), [5.0, 5.0])
        self.assertEqual(r["bsz"].tolist(), [1.0, 2.0])

    def test_read_zip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.data.zip"
            body = "\n".join([msg("snapshot", 1, b=[("5", "1")], a=[("6", "1")]),
                              msg("delta", 2, a=[("5.5", "2")])]) + "\n"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("x.data", body)
            r = ob.read_zip(p)
            self.assertEqual(r["ask"].tolist(), [6.0, 5.5])


if __name__ == "__main__":
    unittest.main()
