"""R1446: R1445's program pointed at four coins and other days."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "scripts")]
import run_announced_big as big  # noqa: E402

ann, M, D0 = big.ann, 60000, int(pd.Timestamp("2026-10-05").value // 10 ** 6)


def order(i, coin="BTC", start=D0, who=1, buy=True): return dict(who=who, id=i, start=start + 30000, coin=coin, sym=coin, size=1e6, minutes=60, end=np.nan, buy=buy, how="finished", reduce=False)


class Lane(unittest.TestCase):
    def setUp(self):
        saved = ann.DATA, ann.CACHE, ann.pick.__defaults__, ann.daily_gain.__defaults__
        def back(): ann.DATA, ann.CACHE, ann.pick.__defaults__, ann.daily_gain.__defaults__ = saved
        self.addCleanup(back); self.d = Path(self.enterContext(tempfile.TemporaryDirectory())); (self.d / "lighter").mkdir(); (self.d / "results").mkdir()
        rows = [order(1), order(2, "HYPE", buy=False), order(3, "DOGE"), order(4, start=D0 - 5 * ann.DAY), order(5, start=D0 + 83 * ann.DAY + 23 * 60 * M), order(6, "ETH", D0 + 82 * ann.DAY, who=9)]
        pd.DataFrame(rows).to_parquet(self.d / "orders.parquet"); days = [D0 + k * ann.DAY for k in range(-8, 90)]
        pd.DataFrame([(s, t, 1., 1440e4) for s in ("BTC", "ETH", "HYPE", "DOGE") for t in days], columns=["sym", "t", "close", "usd"]).to_parquet(self.d / "daily.parquet")
        (self.d / "costs.csv").write_text("sym,id,bp\nBTC,1,0.7\nETH,0,0.1\nHYPE,24,1.6\nDOGE,3,1\n"); self.enterContext(mock.patch.object(big, "DATA", self.d)); self.enterContext(mock.patch.object(big, "LANE", self.d))

    def test_four_coins_and_the_days_of_the_page(self):
        big.use(); p, cost = big.orders(); self.assertEqual(sorted(p.id), [1, 2, 6]); self.assertEqual(len(ann.daily_gain(pd.DataFrame({"day": [], "bp": []}))), 88); self.assertEqual((big.FIRST, big.LAST), ("2026-10-01", "2026-12-27"))

    def test_the_read(self):
        import hashlib
        (self.d / "PREREG.md").write_text("x"); (self.d / "PREREG.sha256").write_text(hashlib.sha256(b"x").hexdigest()); (self.d / "inputs.json").write_text("{}"); (self.d / "fresh_accounts.json").write_text("[9]")
        with self.assertRaisesRegex(SystemExit, "windows of prices"): big.read()
        big.use(); p, _ = big.orders()
        for s, a in ann.windows(p): (self.d / "lighter" / f"{s}_{a}.json").write_text(json.dumps([[a + k * M, 100. + .01 * k, 1.] for k in range(500)]))
        text = big.read(); r = pd.read_csv(self.d / "results/orders.csv"); np.testing.assert_allclose(r.bp, [58., -62., 58.]); self.assertIn("accounts that had no part in the first page: 1 orders, +58.0 bp", text); self.assertIn("5 bp more a round trip: 3 orders, +13.0 bp", text)
        self.assertIn("  HYPE: 1 orders, -62.0 bp", text)
        with self.assertRaisesRegex(SystemExit, "already"): big.read()


if __name__ == "__main__":
    unittest.main()
