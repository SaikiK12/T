"""scripts/record_xyz_trades.py: the clock, each trade counted once, who waited, and which minutes are kept when runs overlap."""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import record_xyz_trades as r  # noqa: E402

M = 60000


def at(*a):
    return datetime(*a, tzinfo=timezone.utc)


def trade(tid, minute, side="B", px="10", sz="2", coin="xyz:A", users=("0xBuyer", "0xSeller")):
    return {"coin": coin, "tid": tid, "time": minute * M + 5, "side": side, "px": px, "sz": sz, "users": list(users)}


def book(trades, heard):
    b = r.Book()
    for t in trades:
        b.add(t, 0)
    b.heard = heard
    return b


class Trades(unittest.TestCase):
    def test_the_clock(self):
        self.assertEqual(r.closure(at(2027, 1, 9, 12)), (at(2027, 1, 9).date(), at(2027, 1, 8, 23), at(2027, 1, 11, 6)))
        self.assertEqual(r.closure(at(2026, 12, 31, 21, 30)), (at(2027, 1, 2).date(), at(2026, 12, 31, 23), at(2027, 1, 4, 6)))   # New Year's Day, a Friday
        self.assertEqual(r.closure(at(2027, 1, 19, 5)), (at(2027, 1, 16).date(), at(2027, 1, 15, 23), at(2027, 1, 19, 6)))        # Martin Luther King, a Monday
        self.assertEqual(r.closure(at(2027, 1, 11, 5, 59))[2], at(2027, 1, 11, 6))
        for open_ in (at(2027, 1, 8, 20), at(2027, 1, 11, 6), at(2027, 1, 13, 12), at(2027, 1, 12, 3)):
            self.assertIsNone(r.closure(open_))

    def test_counted_once_and_who_waited(self):
        b = book([trade(1, 3), trade(1, 3), trade(2, 3, sz="1", users=("0xBuyer", "0xOther")), trade(3, 3, side="A"), trade(4, -1)], [])
        self.assertEqual(sorted(b.cells), [("A", 3, "A", "10"), ("A", 3, "B", "10")])
        size, n, makers = b.cells["A", 3, "B", "10"]
        self.assertEqual((size, n), (3.0, 2))
        name = lambda x: r.hashlib.sha256(x.encode()).hexdigest()[:8]
        self.assertEqual(dict(makers), {name("0xseller"): 2.0, name("0xother"): 1.0})        # who crossed bought: the sellers waited
        self.assertEqual(dict(b.cells["A", 3, "A", "10"][2]), {name("0xbuyer"): 2.0})

    def test_whole_minutes(self):
        self.assertEqual(book([], [(10, 3 * M), (4 * M, 5 * M), (7 * M + 1, 7 * M + 9)]).minutes(0), [(1, 2), (4, 4)])

    def test_overlapping_runs(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            kept, day = Path(d) / "kept", "2027-01-09"
            r.write(Path(d) / "1/trades" / day, "a", book([trade(1, 1), trade(2, 2, sz="1")], [(0, 2 * M + 9)]), 0)       # hears minutes 0 and 1 whole, a part of 2
            r.write(Path(d) / "2/trades" / day, "b", book([trade(1, 1), trade(2, 2, sz="1"), trade(3, 2, sz="4"), trade(4, 5, sz="7")], [(M, 5 * M)]), 0)
            for k in "12":
                self.assertEqual(r.main(["--out", str(kept), "--add", str(Path(d) / k)]), 0)
            f = kept / "trades" / day
            self.assertEqual([x[1] for x in r.unpack(f / "b.csv.gz")], ["2", "5"])                                       # minute 1 was already heard whole
            got, whole = r.load(f)
            self.assertEqual(whole, {0, 1, 2, 3, 4})
            self.assertEqual({k: sum(x[2] for x in v) for k, v in got.items()}, {("A", 1): 2.0, ("A", 2): 5.0, ("A", 5): 7.0})

    def test_the_line_drops(self):
        """Two lines: the second sends again what the first had said; the minutes between them are not heard."""
        import asyncio
        import json
        clock = [0.0]

        class Line:
            def __init__(self, script):
                self.script = list(script)
            async def __aenter__(self):
                return self
            async def __aexit__(self, *a):
                return False
            async def send(self, x):
                pass
            async def recv(self):
                if not self.script:
                    raise OSError("gone")
                clock[0], m = self.script.pop(0)
                return json.dumps(m)
        ok = {"channel": "subscriptionResponse", "data": {"subscription": {"coin": "xyz:A"}}}
        said = lambda *t: {"channel": "trades", "data": list(t)}
        lines = [Line([(30, ok), (130, said(trade(1, 1), trade(2, 2)))]), Line([(250, ok), (400, said(trade(2, 2), trade(3, 6)))])]
        import websockets
        real = websockets.connect, r.time.time, r.asyncio.sleep
        async def nap(_):
            return None
        websockets.connect, r.time.time, r.asyncio.sleep = (lambda *a, **k: lines.pop(0)), (lambda: clock[0]), nap
        try:
            b = r.Book()
            with redirect_stdout(io.StringIO()):
                asyncio.run(r.listen(b, ["xyz:A"], 0, 400000))
        finally:
            websockets.connect, r.time.time, r.asyncio.sleep = real
        self.assertEqual(len(b.seen), 3)
        self.assertEqual(b.heard, [(30000, 130000), (250000, 400000)])
        self.assertEqual(b.minutes(0), [(1, 1), (5, 5)])


if __name__ == "__main__":
    unittest.main()
