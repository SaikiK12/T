import unittest

import numpy as np
import pandas as pd

from scripts import read_combined_gap3_fast as r
from scripts import read_gap3_fast_30d as r30


def lane(days, fund, net):
    return pd.DataFrame({"day": days, "fund_book": fund, "net_book": net})


class ThirtyDayLook(unittest.TestCase):
    def test_thirty_day_look(self):
        rng = np.random.default_rng(0)
        days = [f"d{i:03d}" for i in range(40)]
        good = 0.0005 + rng.normal(0, 0.0002, 40)
        c = r.combine(*(lane(days, good, good) for _ in range(3)))
        self.assertEqual(r.decide(c.iloc[:30]), (20, "PASS"))            # the frozen reader stops at 20
        self.assertEqual(r30.decide30(c.iloc[:29]), "RUNNING")
        self.assertEqual(r30.decide30(c.iloc[:30]), "PASS")
        late = np.r_[good[:30], np.full(10, -0.006)]                    # a lane's kill switch after day 30
        k = r.combine(lane(days, good, good), lane(days, good, good), lane(days, good, late))
        self.assertEqual(r30.decide30(k), "FAIL (a lane's kill switch)")
        bad = r.combine(*(lane(days, -np.abs(good), good) for _ in range(3)))
        self.assertEqual(r30.decide30(bad), "FAIL")
        noisy = r.combine(*(lane(days, rng.normal(0.00005, 0.001, 40), good) for _ in range(3)))
        self.assertIn(r30.decide30(noisy), ("NOT CONFIRMED", "FAIL"))
        self.assertEqual(r30.decide30(r.combine(*(lane(days, good, good).iloc[0:0] for _ in range(3)))), "RUNNING")


if __name__ == "__main__":
    unittest.main()
