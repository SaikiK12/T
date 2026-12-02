"""Tests for scripts/kappa_flow.py: signs of the dealers' gamma and hedge flow, the position clock, the IV rule, the
perp hour alignment and the point-in-time Kyle lambda. Synthetic data only."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import kappa_flow as K  # noqa: E402

T0 = int(pd.Timestamp("2025-03-01", tz="UTC").value // 1_000_000)
EXP = int(pd.Timestamp("2025-03-28 08:00", tz="UTC").value // 1_000_000)


def flow(rows):
    f = pd.DataFrame(rows, columns=["t", "instrument", "expiry_ms", "strike", "cp", "buy", "sell", "block_buy",
                                    "block_sell", "iv"])
    f["instrument"] = f.instrument.astype("category")
    return f


class Signs(unittest.TestCase):
    def setUp(self):
        self.f = flow([(T0 + 2 * K.H, "BTC-28MAR25-100000-C", EXP, 100000.0, "C", 10.0, 0.0, 0.0, 0.0, 50.0),
                       (T0 + 5 * K.H, "BTC-28MAR25-100000-P", EXP, 100000.0, "P", 0.0, 4.0, 0.0, 4.0, 50.0)])
        self.S = pd.Series(100000.0, index=np.arange(T0, T0 + 24 * K.H, K.H))
        self.d = K.hourly_features(self.f, self.S, T0, T0 + 24 * K.H).set_index("t")

    def test_taker_call_buy(self):
        h2, h3 = T0 + 2 * K.H, T0 + 3 * K.H
        self.assertGreater(self.d.D[h2], 0)                  # dealers buy the underlying to hedge a sold call
        self.assertAlmostEqual(self.d.G[h2], 0.0)            # the position counts from the next hour start
        self.assertLess(self.d.G[h3], 0)                     # dealers short the call: short gamma
        self.assertAlmostEqual(self.d.D[h3], 0.0)

    def test_taker_put_sale_and_blocks(self):
        h5, h6 = T0 + 5 * K.H, T0 + 6 * K.H
        self.assertGreater(self.d.D[h5], 0)                  # takers sold puts: dealers long puts (delta < 0) buy
        self.assertAlmostEqual(self.d.D_ex[h5], 0.0)         # the put sale was a block
        self.assertGreater(self.d.G[h6], self.d.G[h5])       # the long put adds gamma back
        self.assertLess(self.d.G_ex[h6], self.d.G[h6])       # without the block, only the short call remains
        self.assertAlmostEqual(self.d.G_ex[h6] / self.d.G[h5], 1.0, places=2)

    def test_iv_needs_an_earlier_hour(self):
        f = flow([(T0, "BTC-28MAR25-100000-C", EXP, 100000.0, "C", 1.0, 0.0, 0.0, 0.0, 50.0)])
        d = K.hourly_features(f, self.S, T0, T0 + 24 * K.H).set_index("t")
        self.assertEqual(d.dropped_share[T0 + K.H], 0.0)     # the IV of hour 0 is known at hour 1
        d = K.hourly_features(f, self.S, T0, T0 + 24 * K.H, iv_days=0).set_index("t")
        self.assertEqual(d.dropped_share[T0 + 2 * K.H], 1.0)  # stale beyond iv_days, no same-expiry fallback


class Perp(unittest.TestCase):
    def test_alignment_and_lambda(self):
        rng = np.random.default_rng(0)
        n = 2000
        nf = rng.normal(0, 1e8, n)
        r = 2e-11 * nf + rng.normal(0, 1e-4, n)
        c = 100.0 * np.exp(np.cumsum(r))
        qv = np.full(n, 1e9)
        k = pd.DataFrame({"t": T0 + np.arange(n) * K.H, "close": c, "quote_volume": qv,
                          "taker_buy_quote_volume": (nf + qv) / 2, "count": 1})
        p = K.perp_hourly(k)
        self.assertAlmostEqual(p.S.iloc[5], c[4])
        self.assertAlmostEqual(p.r.iloc[5], np.log(c[5] / c[4]))
        lam = K.kyle_lambda(p)
        self.assertTrue(np.isnan(lam[K.LAM_MIN]))            # bar 0 has no return, so 600 valid bars end at 600
        self.assertAlmostEqual(lam[-1] / 2e-11, 1.0, delta=0.05)
        p2 = p.copy()
        p2.loc[p2.index[-1], "r"] = 1.0                      # the current bar never enters its own lambda
        self.assertEqual(K.kyle_lambda(p2)[-1], lam[-1])


if __name__ == "__main__":
    unittest.main()
