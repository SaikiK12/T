# FINDINGS: fund_weekend_v1 (R1407)

**Verdict: PAYS by the frozen rule, on week-ends never looked at; the money is small and no fill is proven.** A fund worth two or three times a share (MEXC contracts), once it had drifted from its multiple by Sunday 16:00 New York, gave back 0.67 of the drift by midnight: +12.1 bp a week-end after costs (t 3.13), 22 week-ends from 12 June to 6 November 2026, 69 trades. Since August it is +6 to +7. MEXC refuses French residents.

**Yield (2,000 €, a calendar day, cash 0.24 €; computed by the critic's program):**

| Dollars of legs per dollar of capital | € a day | Worst week-end | Largest fall |
|---|---|---|---|
| all trades together capped at 1 | 0.35 | −1.4 € | 1.4 € |
| capped at 2 | 0.53 | −2.8 € | 2.8 € |
| capped at 5 | 0.89 | −2.8 € | 2.8 € |
| one dollar in every trade (up to 8) | 0.92 | −2.8 € | 2.8 € |

Week-ends won 86%, skew +2.3 (rare larger gains), best week-end +75 bp, worst −7.

Run: `python scripts/run_fund_weekend.py read`, 2026-12-25 06:49 UTC, once, after the freeze (page sha `5f988d2b…`) pushed in `96f8e92db`. Output: [`results/read.txt`](results/read.txt). The first fetch stopped on one empty answer of trade.xyz's public interface; the missing hourly files were asked again with the same request, counts only, before the read. Description after the read: [`results/after.py`](results/after.py), [`after.txt`](results/after.txt).

## Part A, which decides
| Week-ends | n | After costs, bp of all legs | t | Won |
|---|---|---|---|---|
| All | 22 | +12.1 | 3.13 | 86% |
| before costs | 22 | +18.1 | 4.71 | 95% |
| at twice the costs | 22 | +6.2 | 1.58 | 55% |
| without the best | 21 | +9.1 | 3.54 | 86% |
| without SOXX's two pairs | 20 | +8.5 | 3.9 | |
| June, July | 3, 5 | +30.3, +18.1 | 1.3, 2.0 | |
| August, September, October, November | 4, 4, 5, 1 | +5.7, +7.0, +6.3, +3.1 | | |

All eleven funds are above zero after costs. Sold when too dear +10.3, bought when too cheap +11.2. Drifts under twice the cost, not traded: −2.0 a trade.

## Part B, a description: six week-ends of trade.xyz's cousins, 2 October to 6 November
28 trades, +9.5 bp a week-end after costs (t 0.65), +0.8 without the best one. Its mean is above zero, so the page's next step is a forward page on recorded books. The critic did not recompute part B: its figures come from one program only.

## What draws this curve
- **Formula.** Fair value is 1 + L × (the share's move): no news can separate the two, so the share given back should be near one. It is 0.67 to 0.70. With a true distance, R1405's fund gave 0.55 (news and mistake about equal), and the receipt near zero.
- **The clock.** The drift grows from +12 bp on Saturday evening to +24 at 16:00 on Sunday, stays near +22 until 18:00, then falls in two steps: 7 bp in the hour after 18:00, when New York's futures reopen, and 8 in the hour after 20:00, when its overnight market opens; +3 by Monday morning. (Part of the peak at 16:00 comes from choosing the trades at that hour.)
- **Which leg.** The fund moves back; the share moves the same way and gives back a part.

## What could make it false (critic with a second program: same 69 trades, same mean and t)
1. **The prices may be the exchange's own small prints.** In the hour of the entry the middle five-minute volume of most funds, and of SOXX, is 340 to 390 dollars. When the fund printed 600 dollars or less the trade earned +9.0, above that +19.1. Taking the worst close of fifteen minutes on every leg, both ways, turns the gain into −3.1.
2. **Costs** come from two readings of the books, both on 25 December.
3. **It shrank:** half of the summer's gain since August.
4. **One week-end** gives 3 of the 12 bp.
- Not the explanation: a stale print. Decided 30 minutes earlier +11.1; entered 15, 30, 55 minutes later +12.8, +10.9, +10.6; closed 1 or 5 hours later +13.4, +16.6; at volume-weighted prices of fifteen minutes +11.7. Sign flips by week-end: p 0.0001.
- **Not checked:** fills on raw trades, margins, payments on MEXC, tax, failure of the exchange.

## What this changes
- **M633 TESTED, first rung.** Next: R1408 (`experiments/fund_weekend_fwd`), the same rule on the recorded books of trade.xyz and Lighter, which a French resident can use, with the holidays of HOLI1.
- **For the class:** over a closed market the relative move is a mistake; the nearer the two contracts are to the same thing, the larger the share that comes back, and the smaller the distance that is left to earn.
- **A limit of the idea itself:** a true mistake is small, so it pays 0.35 to 0.53 € a day on 2,000 € without heavy borrowing. It is one more small independent bet, not the large one.
- No money. No order.
