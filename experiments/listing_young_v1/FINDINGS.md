# FINDINGS: listing_young_v1 (R570, EARLY1)

**T1 FAIL, T2 REVERSED. A contract's first weeks pay less than an ordinary pair, not more.** Since January 2025, net of twice the usual
costs, the book of young contracts made −0.38 bp of capital a day (−0.08 € a day on 2,000 €), against 1.21 for cash (0.24 €).
- **Registry row:** R570 (trials: 2; the row is not edited, the verdict is here). Forecasts: F556 (T1 PASS, 0.38) no; F557 (T2 COUNTS, 0.08) no.
- **Reproduce:** `python scripts/run_listing_young.py`, run once on 2026-12-22 at 10:04 UTC, frozen at 10:04:02 (PREREG sha256 7437ac65…, 4,738 input files checked).
- **What it changes:** the message of 2026-12-22 that "arriving early pays" rested on two examples. For the age of a **contract** it is wrong.
  The age of a **venue** (Kraken's gap with Hyperliquid was wide in January and narrow in October) was not tested here: one or two venues.

## By year first (net at 2x costs, bp of two-leg capital a day)
| Book | 2023 (from June) | 2024 | 2025 | 2026 (to Sept.) | Since 2025 |
|---|---|---|---|---|---|
| **Young (decides)** | 0.87 | 0.01 | 0.18 | −1.11 | **−0.38** |
| Ordinary rule, same venues and days (benchmark) | 3.64 | 2.32 | 9.24 | 14.57 | 11.52 |

- The two other thresholds, reported and not deciding, lose too since 2025: −0.58 at 10% a year, −0.13 at 50%.
- At 1x and 3x the young book makes +0.02 and −0.78 since 2025. Without its two best coins, −0.53. No trade parted by more than half.
- T1: t −0.82 (critical 2.09, 21 months). T2: young minus ordinary, per day of capital in use, −12.5 bp, t −4.06.
- **Shape:** skew −3.9, days up 45%, worst day −164 bp, worst month −176 bp, best month +171 bp.

## Why: 180 trades since 2025
| Per trade | Young | Ordinary (229 trades) |
|---|---|---|
| Funding received | +0.34% | +6.18% |
| Price legs | −0.25% | +0.73% |
| Net at 2x costs | −0.47% | +6.35% (one trade of +262% gives 1.1 points) |
| Trades up | 32% | 59% |

1. **The gap closes before it repays the round trip.** A round trip costs 0.56% at 2x (0.28% at 1x); 142 of 180 trades ended because the gap had
   halved, after 13 days on average. Measured on the trades themselves: had the entry gap lasted as long as the trade, each would have received
   3.2% on average; they received 0.34% (median 0.12%), and only 34% of them received more than the round trip.
2. **The price legs lose** a little on average, with rare large losses: the worst trade lost 36% (PIPPIN).

## The formula, fitted after the verdict (descriptive, same sample)
The median size of the gap on a contract aged `a` days, in bp a day: **|gap|(a) = 2.97 + 4.10 × exp(−(a − 1) / 7.4)**.
- The extra gap of youth halves every 5 days. Bootstrap by coin, 95%: base 2.7 to 3.2, extra 2.4 to 6.8, time constant 3.2 to 18.9 days.
- **Added over a contract's whole life, youth is worth about 32 bp on the pair (19 to 62), 25 from day 3 on: about one round trip at 1x (28 bp),
  half of one at 2x.** The curve agrees with the trades above, but it does not prove them: it is a median over all contracts, not the traded gaps.
- The yearly fits move a lot. 2025: time constant 1.7 days. 2026, the year with 109 of the 180 trades: no decay seen (time constant at the bound
  of 60 days, 162 bp of extra), and yet the trades of 2026 lost the most. So the curve is an average, not a law; the verdict rests on the trades.

## Looked at after the verdict, on the spent sample
Entering on day 1 instead of day 3: 12 variants (threshold, entry day, exit). The one
closest to the frozen rule (20% a year, held to day 35, 148 trades) makes +48 bp a trade on average and −27 at the median; without its three best trades, −1. Two variants at a 100% threshold
reach 80 to 86 bp on 53 trades; 10 of the 12 are negative without their three best trades. Nothing to follow.

## The benchmark is not an offer
The ordinary book's 11.5 bp a day is a comparison, on three venues whose derivatives the owner cannot reach. One trade (ALPACA, +262%) comes from
a contract being delisted, whose last prints nobody may have been able to trade (L124); the best month is 20% of the total. **Its ten best
trades make 68% of what its 229 trades earned**: from trades entered since 2025 it makes 11.4 a day, and 3.6 without them. So T2's −12.5 bp
compares the young book with about ten lucky trades; T1, which needs no comparison, decides.

## What could make this wrong
- The ages come from data files; a hole can look like a listing (the runner drops 38 such cases).
- 14 bp a leg may be too cheap in a first week. A higher cost makes the verdict stronger.
- Many 2026 contracts are on stocks, not coins: the 2026 figure mixes two worlds. By dates, not separated here.

## What stays open
- The age of a venue: descriptive only, in the register (EARLY2).
- No variant of this rule follows.
