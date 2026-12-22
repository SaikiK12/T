"""lab/tbill: the T-bill hurdle on an investment basis, against the U.S. Treasury's published 13-week pairs."""
import unittest

from lab import tbill

# Daily Treasury Bill Rates, 13 weeks (bank discount, coupon equivalent), per cent; read 2026-12-22 from
# https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all
# ?type=daily_treasury_bill_rates
TREASURY_13W = {"2026-12-21": (4.34, 4.45), "2026-12-18": (4.30, 4.41), "2026-12-17": (4.29, 4.40)}


class CouponEquivalent(unittest.TestCase):
    def test_matches_the_treasury_published_pairs_to_the_cent(self):
        for day, (disc, ce) in TREASURY_13W.items():
            self.assertAlmostEqual(round(tbill.coupon_equivalent(disc), 2), ce, msg=day)

    def test_the_lab_accrual_is_below_the_investment_rate(self):
        # scripts/run_a_wfcarry.py:513 accrues DTB3 / 100 / 365: 4.02% (the R600 sealed mean) -> 1.101 bp a day; the
        # holder of the bill earns 4.118% a year -> 1.128 bp a day
        lab_daily = 4.02 / 100.0 / 365.0
        self.assertAlmostEqual(lab_daily * 1e4, 1.1014, places=4)
        self.assertAlmostEqual(tbill.daily_from_discount(4.02) * 1e4, 1.1281, places=4)
        self.assertAlmostEqual(tbill.coupon_equivalent(4.02) - 4.02, 0.0977, places=4)
        self.assertAlmostEqual(tbill.coupon_equivalent(3.32) - 3.32, 0.0746, places=4)

    def test_long_bills_are_refused(self):
        with self.assertRaises(ValueError):
            tbill.coupon_equivalent(4.0, days=364)


if __name__ == "__main__":
    unittest.main()
