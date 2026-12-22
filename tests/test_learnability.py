import unittest

import numpy as np

from scripts import learnability as ln


class Learnability(unittest.TestCase):
    def test_share_known(self):
        self.assertAlmostEqual(ln.captured(1.0), 2 - np.sqrt(3), places=12)       # 1 - (sqrt(3) - 1)
        self.assertAlmostEqual(ln.captured(4.0), 0.5, places=12)                  # 1 - (3 - 1) / 4
        self.assertAlmostEqual(ln.captured(1e-4) / 1e-4, 0.5, places=3)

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
