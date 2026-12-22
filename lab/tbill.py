"""The 3-month T-bill hurdle on an investment basis: DTB3 is a bank-discount rate, not a 365-day yield.

FRED's DTB3 ("3-Month Treasury Bill Secondary Market Rate, Discount Basis") quotes d = (face - price) / face x 360 /
days. What a holder earns is the coupon-equivalent (investment) rate on the price paid, (face - price) / price x 365 /
days, which the U.S. Treasury publishes beside the discount rate ("13 WEEKS BANK DISCOUNT" and "13 WEEKS COUPON
EQUIVALENT" in https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv,
type daily_treasury_bill_rates). For a bill of at most half a year:

    coupon equivalent = 365 x d / (360 - d x days)

On 2026-12-21 the 13-week bill was 4.34% discount and 4.45% coupon equivalent. Lab runners that accrue DTB3 / 100 /
365 a day (scripts/run_a_wfcarry.py:513 `tbill_daily`, which R601 and R602 reuse; scripts/forward_lockcarry.py:136,
scripts/forward_lockcarry2.py:139, scripts/lockcarry_rule.py, scripts/run_okxcarry.py) set the cash hurdle about 2.5%
too low in relative terms: 0.08 to 0.11 points a year at 3.3% to 4.3% rates. Those files are frozen inputs; new lanes
use `daily_from_discount`.
"""
BILL_DAYS = 91


def coupon_equivalent(discount_pct, days=BILL_DAYS):
    """Investment (coupon-equivalent) rate, per cent a year, of a bill quoted at `discount_pct` (bank discount)."""
    d = discount_pct / 100.0
    if not 0 < days <= 182:
        raise ValueError("the simple coupon-equivalent formula covers bills of at most 182 days")
    return 100.0 * 365.0 * d / (360.0 - d * days)


def daily_from_discount(discount_pct, days=BILL_DAYS):
    """The daily simple return (fraction) a bill quoted at `discount_pct` pays its holder."""
    return coupon_equivalent(discount_pct, days) / 100.0 / 365.0
