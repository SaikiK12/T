# FINDINGS R589 / M617 `zero_fee_book_v1`: the gain of many minute signals covered the cost of a venue without fees until mid-2025; since then it is not seen

**Answer of the frozen rule: UNDECIDED** (gate 0: a cousin of the rule had already read this window). Read once, 2026-12-24, 2024-01-01 to 2026-09-30.

| Net a day on capital, bp | 2024 | 2025 | 2026 to Sept. | whole window (error) | above cash, t | at twice the cost | from July 2025 (t) |
|---|---|---|---|---|---|---|---|
| **relearned every day, knows its cost** | +9.11 | +4.06 | −1.23 | **+4.46 (2.28)** | +1.43 | +2.68 | −0.65 (−0.56) |
| fixed: slopes of 2021-2023 | +4.62 | −0.99 | +2.37 | +1.97 (3.20) | +0.24 | −4.69 | −0.58 (−0.15) |
| one signal: R349's rule, five coins | +2.79 | −4.72 | −0.21 | −0.76 (1.65) | −1.19 | −3.18 | −1.68 (−0.67) |

Cash is 1.21. On 2,000 €: +0.89 € a day over the window, against 0.24 € for cash; −0.13 € a day since July 2025. Learning years 2021 to 2023: +26.6 bp a day.
Shape: days above zero 43%, skew −1.8, worst month −7.9%; the best month (+14.2%) is 32% of the total and 2024 is 74% of it; +1.24 bp a day without the ten best days (`results/read.txt`).

## The owner's question: does the gain per order exceed the true cost?
- **Over the whole window, yes:** +1.24 bp gained per unit traded for a cost of 0.35.
- **Since July 2025, no:** −0.27 against 0.33 (`results/after_read.txt`). By half-year: +1.15, +1.45, +2.04, then +0.42, −2.15, −5.36 on very few trades.
- So a fee of zero is not enough by itself: for this book the gain is not seen since July 2025 (−0.65 a day, error 1.16). It is not shown to be gone for good: the fixed
  book still gained +4.8 a day before costs over those 15 months (0.30 per unit, for a cost of 0.33), and +9.6 net in its last three.

## What learning brought
- **Over the window, a lead that is not established:** +2.50 bp a day over the fixed book (t 1.05); most of it comes from costs, since it traded a quarter as much (5.0 times the capital a day against 19.7)
  and earned less before them (+6.25 against +8.62).
- **It almost stopped trading:** 13.3 times the capital a day in early 2024, 0.2 in early 2026, 0.4 in the last quarter. Why was not measured (its slopes or the share of its forecasts that came true).
- **In 2026 it did worse than the rule that learned nothing since 2023:** −1.23 against +2.37. So learning limited the trading; it neither found a new gain nor kept the old one.
- Against the one-signal rule, filled a full minute late like the others and on five coins: +5.22 bp a day (t 2.23). R349 as published was filled at the next open, on three coins, and had made +7.11.

## Where the gain was
- SOL makes 3.16 of the 4.46 (71%); bitcoin 0.01, ether 0.23. Without SOL: +1.30 a day, which is about cash. Since July 2025, 18 trades on BNB add +0.93 a day: without them −1.58 instead of −0.65.
- 12,644 trades of 8 minutes (the middle one), 60% winners, +1.77 bp each on the coin's stake: purchases +4.40, sales −1.22.
- Speed: filled at the second minute after the signal +4.46, the third +3.14, the sixth −1.32.
- The mechanism is assumed, not shown: pay for standing against people in a hurry. The largest slope on the last learning day is the one against moves beyond two deviations in 15 minutes.

## What could make this wrong
1. The costs are those of one quiet week of November 2026, applied to years when Lighter did not exist or was small. At three times the cost: +0.90 a day.
2. The prices are Binance's. A minute late, Lighter's are assumed to be the same (R348).
3. If half of the old gain remained, UNDECIDED was 96% likely; the estimate and its error say more than the word.
4. The window had been seen by R349's rule, so nothing here is fresh evidence.
5. A different choice in the learning years (enter at three round trips, or at one) was not read on 2024-2026 and will not be.

## What it closes, what stays open
- **No paper lane at this rung** (as frozen): market orders on BTC, ETH, SOL, XRP, BNB at minutes, with returns and taker flow. Undecided, not closed; more tries on these years would not be evidence.
- **Open:** the program (relearned slopes, the share of forecasts that came true, a limit set by the cost) is kept for a source of gain that has a payer and a barrier; it is not shown to beat fixed slopes. Signals that these five coins' own bars do not hold (other venues' books, listings, funding clocks) were not tried here.
- Forecasts: PAYS no, FADED no, UNDECIDED yes, LOSES no, relearned above fixed yes, gain above cost over the window yes, since July 2025 no.
