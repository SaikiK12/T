"""scripts/record_lighter_quoters.py: what a fill is worth for each side, which band an order falls in, which hours are written."""
import csv
import gzip
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import record_lighter_quoters as q  # noqa: E402

H0 = 500000 * q.HOUR                                                            # the start of an hour, ms


def trade(n, t, price, size, maker_ask, ask=1, bid=2, maker_fee=40, taker_fee=0):
    return {"trade_id": n, "timestamp": H0 + t, "price": str(price), "size": str(size), "usd_amount": str(price * size), "is_maker_ask": maker_ask,
            "ask_account_id": ask, "bid_account_id": bid, "maker_fee": maker_fee, "taker_fee": taker_fee}


class Quoters(unittest.TestCase):
    def test_what_a_fill_is_worth(self):
        h = q.Hours()
        h.quote("A", 99, 101, H0)                                               # middle 100
        h.trade("A", trade(1, 1000, 99, 2, False))                              # account 2 waited and bought 2 at 99
        h.trade("A", trade(1, 1000, 99, 2, False))                              # said twice, counted once
        h.quote("A", 97, 99, H0 + 5000)                                         # 98 at ten seconds
        h.quote("A", 96, 98, H0 + 11000 + 1)                                    # 97 one instant after the ten seconds: not yet seen at that date
        h.quote("A", 100, 102, H0 + 200000)                                     # 101 at five minutes
        h.settle("A", H0 + 400000)
        m, t = h.fills[500000, "A", 2, "M"], h.fills[500000, "A", 1, "T"]
        self.assertEqual(m[:3], [1, 198.0, 198.0 * 40 / 1e6])                   # 40 ticks = 0.4 bp
        self.assertEqual(m[3:7], [2.0, -2.0, -4.0, 4.0])                        # just before, 10 s, 60 s, 300 s
        self.assertEqual(t[3:7], [-2.0, 2.0, 4.0, -4.0])
        self.assertEqual(m[7], 0)                                               # half an hour has not come

    def test_the_seller_who_waited(self):
        h = q.Hours()
        h.quote("A", 99, 101, H0)
        h.trade("A", trade(1, 1000, 101, 1, True))                              # account 1 waited and sold at 101
        h.quote("A", 100, 102, H0 + 2000)
        h.settle("A", H0 + 20000)
        self.assertEqual(h.fills[500000, "A", 1, "M"][3:5], [1.0, 0.0])
        self.assertEqual(h.before("A", H0 + 2000), 100)

    def test_bands(self):
        h = q.Hours()
        o = lambda p, who: {"price": str(p), "remaining_base_amount": "1", "owner_account_index": who}
        h.snapshot("A", {"bids": [o(10000, 1), o(9999, 1), o(9996, 2), o(9940, 3)], "asks": [o(10001, 4), o(10001, 4)]}, H0 + 5)
        got = {k[2:]: v for k, v in h.book.items()}
        self.assertEqual(got, {("bid", 1, 0): 10000, ("bid", 1, 1): 9999, ("bid", 2, 5): 9996, ("ask", 4, 0): 20002})      # 60 bp away is left out
        self.assertEqual(h.snaps[500000, "A"], 1)

    def test_only_whole_hours_and_never_twice(self):
        h = q.Hours()
        h.quote("A", 99, 101, H0 - 10)
        for k in range(3):
            h.trade("A", trade(k, k * q.HOUR + 7, 100, 1, True))
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            out = Path(d)
            self.assertEqual(q.write(out, h, [(H0 - 5, H0 + 2 * q.HOUR + 1799_000)]), 1)      # the second hour lacks a second of its half hour
            files = sorted(out.rglob("*.gz"))
            self.assertEqual(len(files), 2)
            rows = list(csv.DictReader(io.StringIO(gzip.decompress(files[1].read_bytes()).decode())))
            self.assertEqual([(r["account"], r["role"], r["n"]) for r in rows], [("1", "M", "1"), ("2", "T", "1")])
            self.assertEqual(q.write(out, h, [(H0 - 5, H0 + 2 * q.HOUR + 1800_000)]), 1)      # the first hour is not written again
            self.assertEqual(q.write(out, h, [(H0 + 1, H0 + 9 * q.HOUR)]), 1)                 # the third hour only
            self.assertEqual(q.write(out, h, [(H0 - 5, H0 + 9 * q.HOUR)]), 0)


if __name__ == "__main__":
    unittest.main()
