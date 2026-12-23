import unittest

import numpy as np

from scripts import learnability as ln


class Learnability(unittest.TestCase):
    def test_share_known(self):
        self.assertAlmostEqual(ln.captured(1.0), 2 - np.sqrt(3), places=12)       # 1 - (sqrt(3) - 1)
        self.assertAlmostEqual(ln.captured(4.0), 0.5, places=12)                  # 1 - (3 - 1) / 4
        self.assertAlmostEqual(ln.captured(1e-4) / 1e-4, 0.5, places=3)

    def test_price_of_being_out(self):
        self.assertAlmostEqual(ln.out_gain(1.0, 0.36, 0.0, 12), -0.2, places=12)                  # 1 - sqrt(0.64)
        self.assertAlmostEqual(ln.out_gain(0.0, 0.25, 0.1, 100), 0.5, places=12)                  # 10 x 0.1 x 0.5
        self.assertAlmostEqual(ln.out_gain(2.0, 0.36, ln.out_needed(2.0, 0.36, 252), 252), 0.0, places=12)
        rng = np.random.default_rng(3)                                                            # and on a long made-up record
        on, z = rng.random(400_000) > 0.36, rng.normal(size=400_000)
        r = 0.02 + 0.05 * (on - 0.64) / 0.48 + z * np.sqrt(1 - 0.05 ** 2)
        S = r.mean() / r.std() * np.sqrt(252)
        x = on * r
        self.assertAlmostEqual(x.mean() / x.std() * np.sqrt(252) - S, ln.out_gain(S, 1 - on.mean(), np.corrcoef(on, r)[0, 1], 252), delta=0.01)

    def test_wild_periods_out(self):
        self.assertAlmostEqual(ln.out_gain(0.5, 0.25, 0.0, 252, ln.wild_needed(0.25)), 0.0, places=12)   # sqrt(1.75 / 0.75) = 1.53
        self.assertAlmostEqual(ln.wild_needed(0.5), np.sqrt(3), places=12)
        self.assertAlmostEqual(ln.out_gain(1.0, 0.5, 0.0, 252, 2.0), np.sqrt(2.5 * 0.5) - 1, places=12)
        rng = np.random.default_rng(4)                                                            # blind to the mean, out when it is wild
        on = rng.random(400_000) > 0.26
        r = 0.03 + rng.normal(size=400_000) * np.where(on, 1, 2)
        q, rho, wild, S, real, price, knows, calm = ln.parts(on, r, 252)
        self.assertAlmostEqual(real, price + knows + calm, delta=0.001)
        self.assertTrue(real > 0 > price and calm > 0)

    def test_ewma_sees_only_the_past(self):
        b = np.array([[1., 2., 4., 100.]])
        self.assertTrue(np.allclose(ln.ewma(b, 1), [[0, 1, (0.5 + 2) / 1.5, (0.25 + 1 + 4) / 1.75]]))

    def test_book_and_trades(self):
        X = np.zeros((1, 4, 2), "float32")
        X[0, :, 0], X[0, :, 1] = [-.375, -.125, .125, .375], [.375, .125, -.125, -.375]
        w = ln.book(X, np.ones((1, 2)))
        self.assertTrue(np.allclose(w[:, 0], [-.375, -.125, .125, .375]))
        z = ln.spread(w, np.array([[2, 2], [0, 0], [1, 1], [4, 4]]), 5)
        self.assertTrue(np.allclose(z[:, 0], [-.125, .125, -.375, 0, .375]))
        self.assertAlmostEqual(float(np.abs(np.diff(z, axis=1)).sum()), 2.0, places=6)

    def test_slope_of_a_known_line(self):
        x = ln.ranks(np.arange(40.)[:, None])
        y = 0.02 * x + 0.01
        s = ln.slopes(x[None].astype("float32"), y.astype(float))[0, 0]
        self.assertTrue(0.0185 < s < 0.02)                                        # trimmed ends and the ridge take a little off

    def test_roll_and_missing(self):
        x = np.array([[1., np.nan, 3., 5.]])
        self.assertTrue(np.allclose(ln.roll(x, 2)[0, 1:], [1, 3, 4]))


if __name__ == "__main__":
    unittest.main()
