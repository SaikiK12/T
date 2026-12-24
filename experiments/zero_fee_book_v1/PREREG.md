# R589 / M617 `zero_fee_book_v1`: many small signals in one book that relearns every day, at the cost of a venue without fees

Question of the owner (2026-12-24 15:11): « ce qu'on a pas fait ce qui pourrait être le plus judicieux », dynamic rather than static, with fees
as low as those of the people who succeed. In technical words: **does the gain per unit traded of an adaptive, cost-aware book of many
minute signals exceed the true cost of a market order on Lighter?** If not, the idea is dead for the owner and stops here.

## What is known before this page
- The lab's one-signal version (R349, `experiments/minflow_v1/FINDINGS.md`): against the extreme 5-minute flow of BTC, ETH, SOL: +7.11 bp a day
  of capital over 2024-01 to 2026-09 (t 3.48), +11.81 before July 2025, +1.48 after, −0.5 in 2026. On nine other coins it lost (R351).
  **So the window below has been seen by a cousin of this rule: this is gate 0, a test that can kill, not one that can pay.**
- Never done: these signals together, relearned daily, with the entry limit set by the cost. The merges R186 and R187 used hourly cells, a
  half-year refit and ordinary fees. Page search of 2026-12-24 on "zero fee", "Lighter", "minute": nothing nearer than R349.
- Fees of a standard account on Lighter's perpetuals: 0 for both sides, 300 ms of delay on market orders (docs.lighter.xyz/trading/trading-fees,
  page read 2026-12-24). Cost of a $1,000 market order, one side: BTC 0.28, ETH 0.31, SOL 0.32, XRP 0.77, BNB 0.82 bp (`costs.csv`: mean of
  166 hourly books, 11 to 17 November 2026).
- Tried on 2021 to 2023 only, all counted: 12 hourly books of 50 coins (`pilot_hourly.py`; best net +3.2 bp a day, t 0.8: dropped), 4 of them
  with bitcoin hedged out (worse), 6 minute books, 27 ways of sizing: **49 tries**. The rule below is one of the 27, not the best of them.

## The rule (`scripts/run_zero_fee_book.py`, one version, no choice left)
- **Data:** Binance perpetual one-minute bars of BTC, ETH, SOL, XRP, BNB (`data.binance.vision`), 2021-01-01 to 2026-09-30.
- **Signals**, known at the end of minute t, for each coin: its return over n = 1, 5, 15, 60 and 240 minutes divided by s√n, s its one-minute
  deviation over the last 1,440 minutes, no mean removed (kept within 6); the amount bought less sold by those who cross the spread over n = 1, 5, 15 and 60 minutes, divided by √n
  times the mean volume of a minute over the last 1,440 (same limit); the part beyond 2 of the returns over 1, 5, 15 and of the flows over 5, 15; the returns of bitcoin over 1, 5, 15 (zero for bitcoin itself); the
  mean return of the five over 1, 5, 15; the 5-minute return times min(its volume over the usual one, 5) / 5. 21 in all, no constant; floors of 1e-5 on s and 1 dollar on volume.
- **Learning:** the gain over the 5 minutes that follow the fill, divided by s√5 and kept within 5, is regressed on the 21 signals, all coins and
  all minutes together; sums of squares weighted with half-lives of 30, 90 and 365 days, small ridge (1% of the mean square), mean of the three
  sets of slopes, refitted each day (from day 30) on days up to two days before. The forecast is multiplied by the slope of past gains on past
  forecasts, Σfy / Σf² (half-life 90 days, kept between 0 and 1).
- **Trade:** one fifth of the capital per coin, never more. Enter when the forecast exceeds twice the round trip of that coin; leave when its
  sign changes. The price is the open of the minute after the next one: a full minute late.
- **Rivals:** *fixed*, the same with slopes and share learned once on 2021-2023; *one signal*, R349's rule on the same five coins.
- Cost: the table above for every trade of every year. Funding is left out (coins are held 8% of the time, for minutes; R349 measured 0.001 bp a trade).

## The answer: 2024-01-01 to 2026-09-30, 1,004 days, read once
Net gain a day on capital of *relearned* less cash (1.21 bp a day), t with 5 lags (Newey-West):
- **FADED:** t ≥ 2 on the whole window, but not above cash from 2025-07-01 to 2026-09-30. - **PAYS:** otherwise, t ≥ 2.8 and above cash at twice the cost.
- **LOSES:** t ≤ −2, which says "less than cash", not always "money lost". - **UNDECIDED:** the rest.

Also printed, without a word attached: gain per unit traded beside the cost (the owner's question), years, coins, both rivals and the differences.
- PAYS opens a paper lane on Lighter's own quotes (gate 1); no money. FADED, UNDECIDED or LOSES: no lane for these five coins at this rung.

## What the learning years say (`results/learn.txt`, `results/power.txt`)
- Relearned: +1.14 bp per unit traded against a cost of 0.35; net +26.6 bp a day (error 5.2); by year +60.7, +26.1, +9.8. Fixed +20.6 (its
  slopes come from these same years). One signal +4.1.
- Chance of PAYS: 99% if the gain before costs lasts (+38.5 a day, so +26.6 net), 4% if half of it does (+7.3 net: UNDECIDED 96%), 0% at a quarter
  (−2.3 net) or nothing. In the likely cases the read is its estimate and error, not its word. An error of about 4.7 bp a day is expected.
- Looked at by the critic, same years, same rule filled later still: three minutes +23.5 (2023: +2.7), six minutes +12.9 (2023: +5.6).

- A second program written from this page alone, without the first: net +26.2 a day against +26.6; +63.2, +24.7, +9.0 by year. The gaps came from four
  definitions that the page left open and now states; with them it gives +26.60. Of 37 faults planted one at a time in a copy, the 14 tests see 36;
  the last changes no result (a coin already held is entered again on the same side).

## It failed because…
1. The gain has shrunk every year (60, 26, 10) and R349's was nil in 2026: the most likely end.
2. Lighter's perpetuals opened to all in 2025; earlier years are priced with books that did not exist.
3. The cost comes from one quiet week. After the 10% largest hourly moves of that week it was 1.1 to 1.5 times the mean; the rule trades at such times.
4. Binance's price is assumed to be Lighter's a minute later (R348: the gap closes within a second).
5. 49 tries on the learning years, 27 of them on the way of sizing (51 looks with the critic's two).
6. What is left in 2023 depends on speed: filled one minute later still, that year gives +2.7 instead of +9.8.

## Forecast, written before the freeze
Family micro 9% (1 of 11). The learning years' decline and R349's years put about half of the gain in 2024 and early 2025, near nothing after.
PAYS 0.07, FADED 0.13, UNDECIDED 0.70, LOSES 0.10 (FADED needs about +10 a day on the whole window, as much as 2023 gave, and nothing at the end); relearned above fixed 0.65; gain per unit traded above the cost over the whole window 0.75, from July 2025 0.45.
