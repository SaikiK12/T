"""scripts/measure_slot_margin.py on two-leg accounts computed by hand."""
import unittest

import numpy as np

from scripts import measure_slot_margin as m


def flat(nd, v=100.0):
    return [np.full(24 * nd, v) for _ in range(3)]


class Account(unittest.TestCase):
    def test_short_leg_that_spikes(self):
        c, h, l = flat(4)
        h[30] = 160.0                                        # day 1, hour 6: up 60%, then back
        d, e, n = m.account([("X", -1, 1, 3)], {"X": (c, h, l)}, 4, 2)
        self.assertAlmostEqual(e[1, 6], -0.3)                # half the account is this leg
        self.assertAlmostEqual(n[1, 6], 0.8)
        self.assertEqual(d.tolist(), [0, 0, 0, 0])
        lev, when = m.safe(d, e, n, 0.10, 1)
        self.assertAlmostEqual(lev, 1 / (0.3 + 0.08))
        self.assertEqual(when, 1)

    def test_losses_add_up_until_the_transfer(self):
        c, h, l = flat(5)
        for d in range(1, 4):                                # the close falls 10 a day; the low is the close
            c[24 * d: 24 * d + 24] = l[24 * d: 24 * d + 24] = 100 - 10 * d
            h[24 * d: 24 * d + 24] = 100 - 10 * d
        d, e, n = m.account([("X", 1, 1, 4)], {"X": (c, h, l)}, 5, 1)
        self.assertAlmostEqual(d[1], -0.1)
        self.assertAlmostEqual(m.safe(d, e, n, 0.0, 1)[0], 1 / 0.1)
        self.assertAlmostEqual(m.safe(d, e, n, 0.0, 3)[0], 1 / 0.3)
        self.assertAlmostEqual(m.safe(d, e, n, 0.5, 3)[0], 1 / (0.3 + 0.35))

    def test_a_long_and_a_short_offset(self):
        c, h, l = flat(3)
        c[24:] = h[24:] = l[24:] = 150.0
        d, e, n = m.account([("X", 1, 1, 2), ("Y", -1, 1, 2)], {"X": (c, h, l), "Y": (c, h, l)}, 3, 2)
        self.assertAlmostEqual(np.abs(e).max(), 0.0)


if __name__ == "__main__":
    unittest.main()
