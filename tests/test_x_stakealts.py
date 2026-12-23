"""Known-answer tests for the STAKEALTS additions to lab/yieldtri.py (R872-R874). Numbers computed by hand."""
import math
import unittest

from lab import yieldtri as yt


class TestStakeAlts(unittest.TestCase):
    def test_apr(self):
        # 3.65%/yr = 0.0365 / 365 = 0.0001 a day = 1 bp/day; ATOM flexible 9.54% -> 2.6137 bp/day
        self.assertAlmostEqual(yt.apr_pct_bp_day(3.65), 1.0, places=9)
        self.assertAlmostEqual(yt.apr_pct_bp_day(9.54), 9.54 / 3.65, places=9)

    def test_day_gross_signs(self):
        # notional share 0.5, stake 2, spot +100 bp, perp +98 bp (the short loses 98, the spot gains 100), funding 3
        # to the short: 0.5 x (2 + 100 - 98 + 3) = 3.5 bp of capital
        self.assertAlmostEqual(yt.cross_day_gross_cap(0.5, 2.0, 100.0, 98.0, 3.0), 3.5, places=9)
        # negative funding: the short pays 4 bp/day; flat prices; stake 1 -> 0.5 x (1 - 4) = -1.5
        self.assertAlmostEqual(yt.cross_day_gross_cap(0.5, 1.0, 0.0, 0.0, -4.0), -1.5, places=9)

    def test_reset_and_spell(self):
        # moved 20% of notional, n = 2/3, Kraken spot 40 bp + HL 7.6 bp: 47.6 x 2/3 x 0.2 = 6.34667 bp of capital
        self.assertAlmostEqual(yt.cross_reset_cost_cap(0.2, 2 / 3, 40.0, 7.6), 47.6 * 2 / 3 * 0.2, places=9)
        # one side of a spell at L 2: 2/3 x (40 + 7.6) + (2/3 / 2) x 20 = 31.7333 + 6.6667 = 38.4 bp of capital
        self.assertAlmostEqual(yt.spell_cost_cap(2 / 3, 2.0, 40.0, 7.6, 20.0), 38.4, places=9)
        # no margin conversion at L 1, n 0.5: 0.5 x 47.6 = 23.8
        self.assertAlmostEqual(yt.spell_cost_cap(0.5, 1.0, 40.0, 7.6), 23.8, places=9)

    def test_unbond_and_mm(self):
        # 21-day unbonding, hurdle 0.679 bp/day, staked share 2/3: 21 x 0.679 x 2/3 = 9.506 bp of capital
        self.assertAlmostEqual(yt.unbond_charge_cap(21.0, 0.679, 2 / 3), 9.506, places=9)
        # Hyperliquid max leverage 5x -> maintenance 10%; at L 2 the short survives a rally of (0.5 - 0.1) / 1.1
        mm = yt.hl_maintenance(5.0)
        self.assertAlmostEqual(mm, 0.1, places=12)
        self.assertAlmostEqual(yt.short_liq_move(2.0, mm), 0.4 / 1.1, places=12)

    def test_pass_through(self):
        # funding 0.5 bp/day below the unstaked reference on a 2 bp/day stake: the staker keeps 75%
        self.assertAlmostEqual(yt.pass_through(-0.5, 2.0), 0.75, places=12)
        # funding above the reference: more than full pass-through
        self.assertAlmostEqual(yt.pass_through(0.2, 1.0), 1.2, places=12)
        self.assertTrue(math.isnan(yt.pass_through(-0.5, 0.0)))


if __name__ == "__main__":
    unittest.main()
