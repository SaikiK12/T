"""R1450: the way out at the book, on invented books and prices."""
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_push_exit as e                                                       # noqa: E402

H = 3600000


def order(side, last, entry=100., out=10 * H, coin="AAA"):
    return {"at": 5 * H, "out": out, "coin": coin, "side": side, "gain": side * 1e4 * (last / entry - 1), "entry": entry, "last": last}


class Exit(unittest.TestCase):
    def test_a_market_order_eats_the_levels_and_the_rest_goes_at_the_last_one(self):
        self.assertEqual(e.walk([[10., 2.], [9., 5.]], 30., 10.), ((2 * 10 + 9) / 3, True))
        self.assertEqual(e.walk([[10., 3.]], 30., 10.), (10., True))
        self.assertEqual(e.walk([[10., 1.], [8., 1.]], 40., 10.), ((10 + 8 + 2 * 8) / 4, False))

    def test_a_purchase_is_sold_to_the_buyers_a_sale_is_bought_from_the_sellers(self):
        b = pd.DataFrame([{"coin": c, "out": 10 * H, "t": 10 * H, "bids": [[104., 99.]], "asks": [[106., 99.]]} for c in ("AAA", "BBB")])
        x = e.close_out(pd.DataFrame([order(1, 105.), order(-1, 105., coin="BBB")]), b, 50.)
        self.assertEqual(x.exit.tolist(), [104., 106.])
        fee = [1.5 + 4.5 * 1.04, 1.5 + 4.5 * 1.06]
        np.testing.assert_allclose(x.net, [400 - fee[0], -600 - fee[1]])
        np.testing.assert_allclose(x.cost, [100 + fee[0], 100 + fee[1]])       # one below or above the last trade, on 100, and the fees

    def test_without_a_photograph_the_old_count_stays_and_no_cost_is_written(self):
        b = pd.DataFrame([{"coin": "AAA", "out": 11 * H, "t": 11 * H, "bids": [[104., 9.]], "asks": [[106., 9.]]}])
        x = e.close_out(pd.DataFrame([order(1, 105.)]), b, 50.)
        self.assertAlmostEqual(x.net[0], 500 - 12.)
        self.assertTrue(np.isnan(x.cost[0]))

    def test_the_word(self):
        self.assertEqual([e.word(c) for c in (12., 12.1, 36., 36.1)], ["AS COUNTED", "DEARER", "DEARER", "TOO DEAR"])

    def test_the_photograph_is_the_first_of_the_hour_on_the_right_venue(self):
        level = pa.list_(pa.struct([("px", pa.string()), ("sz", pa.string()), ("n", pa.uint32())]))
        rows = [("AAA", "hyperliquid", 10 * H - 5, 1), ("AAA", "hyperliquid", 10 * H + 60000, 3), ("AAA", "hyperliquid", 10 * H + 40, 2), ("AAA", "xyz", 10 * H + 1, 4),
                ("AAA", "hyperliquid", 9 * H, 5), ("BBB", "hyperliquid", 10 * H, 6), ("CCC", "hyperliquid", 10 * H + 120000, 7)]
        book = lambda k: [{"px": f"{k}", "sz": "1.5", "n": 1}]                  # noqa: E731
        t = pa.table({"coin": [r[0] for r in rows], "dex": [r[1] for r in rows], "block_time_ms": pa.array([r[2] for r in rows], pa.int64()),
                      "bids": pa.array([book(r[3]) for r in rows], level), "asks": pa.array([book(r[3] + 10) for r in rows], level)})
        with tempfile.TemporaryDirectory() as d:
            pq.write_table(t, Path(d) / "x.parquet")
            x = e.photo(Path(d) / "x.parquet", pd.DataFrame({"coin": ["AAA", "AAA", "CCC"], "out": [10 * H] * 3}))
        self.assertEqual(x[["coin", "t"]].values.tolist(), [["AAA", 10 * H + 40]])
        self.assertEqual((x.bids.iloc[0], x.asks.iloc[0]), ([[2., 1.5]], [[12., 1.5]]))

    def test_the_orders_are_the_parents(self):
        with tempfile.TemporaryDirectory() as d:
            h = np.arange(0, 12)
            c = pd.DataFrame({"hour": h, "coin": "AAA", "close": 100.})
            c.loc[c.hour == 9, "close"], c.loc[c.hour == 5, "close"] = 95., 97.
            c.to_parquet(Path(d) / "close_00.parquet")
            pd.DataFrame([{"hour": 5, "coin": "AAA", "side": 1, "u800_3": 900., "w800_3": 7}]).to_parquet(Path(d) / "push_00.parquet")
            o, days = e.served(d)
            with unittest.mock.patch.object(e.r, "orders", lambda p, c, cost, f=e.r.orders: f(p, c, cost=cost).assign(gain=lambda x: x.gain + 1)), self.assertRaises(SystemExit):
                e.served(d)
        self.assertEqual((o.entry[0], o["last"][0], o.out[0], days), (92., 95., 10 * H, (0, 0)))
        self.assertAlmostEqual(o.gain[0], 1e4 * (95 / 92 - 1))


if __name__ == "__main__":
    unittest.main()
