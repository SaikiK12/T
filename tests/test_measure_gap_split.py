"""scripts/measure_gap_split.py: the split is an identity, and the walk-forward finds the part that persists."""
import unittest

import numpy as np
import pandas as pd

from scripts import measure_gap_split as m
from scripts.measure_capped_funding import rate


class GapSplit(unittest.TestCase):
    def hours(self, days=3, seed=0):
        rng = np.random.default_rng(seed)
        t = 1767225600000 + np.arange(1, 24 * days + 1) * 3_600_000
        p = rng.normal(0, 8e-4, len(t))
        return (pd.DataFrame({"t": t, "rate": rate(p), "premium": p}),
                pd.DataFrame({"t": t, "rate": rng.normal(0, 1e-5, len(t))}))

    def test_identity(self):
        h, k = self.hours()
        z = m.day_parts(h, k)
        self.assertEqual(len(z), 3)
        g = (h.rate.to_numpy() - k.rate.to_numpy()).reshape(3, 24).sum(axis=1) * 1e4
        self.assertTrue(np.allclose(z.D + z.S, g))

    def test_a_pinned_hour_by_hand(self):
        h, k = self.hours(1)
        h["premium"], h["rate"], k["rate"] = 3e-4, rate(np.full(24, 3e-4)), 2e-5
        z = m.day_parts(h, k).iloc[0]
        self.assertAlmostEqual(z.D, 24 * (1e-4 - 3e-4) / 8 * 1e4)       # clamp gives r - P: the pin at r
        self.assertAlmostEqual(z.S, 24 * (3e-4 / 8 - 2e-5) * 1e4)

    def test_features_look_only_back_and_target_only_ahead(self):
        z = pd.DataFrame({"D": np.arange(60.0), "S": 0.0}, index=range(100, 160))
        f = m.features(z, "X").set_index("day")
        self.assertAlmostEqual(f.loc[130, "D"], np.arange(17, 31).mean())
        self.assertAlmostEqual(f.loc[130, "y"], np.arange(31, 45).mean())

    def test_walk_forward_prefers_the_part_that_persists(self):
        rng = np.random.default_rng(1)
        day0, rows = pd.Timestamp("2026-01-01").value // 86_400_000_000_000, []
        for c in range(30):
            d, s = rng.normal(5, 3), rng.normal(0, 3, 240)
            rows.append(pd.DataFrame({"coin": c, "day": day0 + np.arange(240), "D": d, "S": s, "G": d + s,
                                      "y": d + rng.normal(0, 1, 240)}))
        r = m.walk(pd.concat(rows, ignore_index=True))
        self.assertGreater((r.ea.sum() - r.eb.sum()) / r.e0.sum(), 0.3)
        self.assertEqual(str(r.month.min()), "2026-03")


if __name__ == "__main__":
    unittest.main()
