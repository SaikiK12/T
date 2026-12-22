# Same-day trend (dossier, opened 2026-12-22)

**In one line:** hold with the day's move, close every evening. It is a long option on the day paid in small losses instead of a premium.

## The formula
Let r₁ … r_T be the moves of a session cut in equal steps and X_t = r₁ + … + r_t the move since the open. A book that holds X_t at every step earns

  Σ X_t · r_{t+1} = ½ (X_T² − Σ r_t²)

(algebra, checked on every session). So its gross gain is half of (the day's move squared, less the realized variance on its own grid). In expectation it is ½ · RV · (VR − 1), with
VR the variance ratio of the session. **It earns only if sessions travel further than a random walk with the same half-hours; nothing else can pay it.** Exits, stops and
filters make another book, whose gain is no longer exactly this; on the five indices the published rule still follows it (last section).

**In units of past volatility.** A few wild days carry the plain ratio (March 2020 alone moves it from 1.10 to 1.04 on the S&P 500). A book sized by past volatility σ earns
½ (X_T² − Σ r²)/σ², so the ratio to read is the scaled one: mean(X²/σ²) over mean(Σ r²/σ²), with σ known before the start. It is 1 for any price without memory.

**With costs:** the book trades about |r| at each step, so with a cost c a fill and a step of volatility s (Gaussian steps, N of them), it needs
VR > 1 + 1.6 · (c/s) · (1 + 1/√N).
**Use:** before any backtest on a new market or session, measure the scaled ratio on seen data; at or below that line, stop.

**Measured on stock indices** (sessions of 2011 to 2024, half-hour grid, 14-day volatility): scaled ratio **1.13 on both** (t 3.0 on the S&P 500, 3.6 on the Nasdaq), for 1.04 and 1.02
needed. The published rule's gross gain by year follows that year's ratio with a correlation of 0.52 and 0.69 (14 years).

**Measured on crypto** (M589, `scripts/measure_variance_ratio.py`, Binance hours, 2020-22 / 2023-24 / 2025 to September 2026, 7 bp a fill), scaled ratio:
| Horizon (step × number) | BTC | ETH | Needed, BTC |
|---|---|---|---|
| 8 hours (1 h × 8) | 0.99 / 0.99 / 1.02 | 0.98 / 0.98 / 1.10 | 1.19 to 1.32 |
| a day (1 h × 24) | 1.10 / 1.07 / 1.06 | 1.06 / 1.02 / 1.21 | 1.17 to 1.29 |
| a week (8 h × 21) | **1.33 / 1.24 / 1.33** | **1.34 / 1.16 / 1.34** | 1.06 to 1.10 |
| 20 days (24 h × 20) | 1.31 / 1.21 / 1.21 | 1.39 / 1.03 / 1.37 | 1.03 to 1.06 |
- **Within a day crypto stays under its line,** but for Ether since 2025, which touches it (1.21 for 1.19, gross t 1.1). That is why R203 failed.
- **Over a week it is above, in all three periods.** The plain ratio (0.91 to 1.14) is as fair on average but twice as noisy: a few wild weeks carry it. This is a lead, seen on data every round has read:
  CTREND1 in the register.
- **As a book (M590, `scripts/measure_weekly_trend.py`):** the mean of 7, 14, 28 and 56 days on BTC and ETH, funding and 7 bp a fill counted, nets 3.7 bp a day on 2020 to 2026 (t 2.4, monthly skew +1.4); on the ten
  largest coins of each day, dead ones included, 2.6 (t 1.4). Its month is −1.3% + 9.5 × (the coins' month)²: a straddle paid in small losses.
- Small coins: the scaled ratio runs up to 2.0, driven by coins that barely traded before the start; some of their files also have holes, which the script takes for one step. Not used.

**The same formula with options.** To first order, over a horizon: an option buyer who does not hedge earns (move² − implied variance); one who hedges earns (realized − implied); a trend book
earns (move² − realized). So **trend = buying the straddle, and selling back the hedge**: it gets the big moves at the realized price instead of the implied one. It is the cheaper way to own them whenever
options cost more than what is realized, and options cost 8 volatility points more on Bitcoin over 30 days from 2021 to 2026 (0.7 in 2026; R411). An unhedged weekly straddle has paid nothing there:
premium 594 bp for a payoff of 566 on Bitcoin, 754 for 762 on Ether, at mid price, 2021 to 2026 (R409, saved figures). So a positive-skew candidate of rule 17 starts with the trend, not with the
option, unless something says when options are cheap.

## What it looks like (seen years, both indices, one minute late, 1x)
- Net by day against the open-to-close move is a V: best on the days that end far from the open, −20 to −35 bp on the middle half of days. The best tenth of days earns three times the total.
- After the first break of the morning the price does **not** go on by itself (+1 bp after 30 to 210 minutes, within noise; S&P 500, breaks before 12:30). The gain is 0.5 to 1.1 bp
  per half hour held, long or short, on new and on kept positions; the last hour gives 2.2 of the 6.1 bp a day (gross, S&P 500), 1.3 of 6.4 on the Nasdaq. So the hedging of
  options before the close is not the main source.
- Who feels what (a guess): on a day that travels, those who bet on a return keep closing with a loss all day long, not at one hour.

## The free minute quotes (HistData.com)
Their clock is New York's to 2018. **From 2019 it is a broker's server less seven hours, on European summer time:** an hour off New York in March and around the end of October
(measured on the opening bursts of three markets, `local` in the runner). Found by the critic of R572; my first check had looked at whole seasons only. March to July 2023 are holes.

## Sources
- Zarattini, Aziz and Barbon 2024, "Beat the Market", Swiss Finance Institute 24-97, version of February 2025: read in full, with the authors' code. Rule and figures in
  `experiments/noise_area_v1/PREREG.md`.
- Not read in full: Gao, Han, Li and Zhou 2018 (first half hour predicts the last); Baltussen, Da, Lammers and Martens 2021 (hedging demand and the last half hour).

## The lab's tests, by rung
| Rung | Test | Result |
|---|---|---|
| Last hour with the day's move, S&P 500 future | R528 (`experiments/gex_close_v1/`) | +0.78 bp a day after 1 bp, t 0.8 |
| The same family on Bitcoin | R203 | net negative |
| The full published rule, seen years, free quotes | M587 | reproduced, correlation 0.94 with the authors' months |
| The full rule, months after the paper and unread markets | R572 | **no:** −3.3 bp a day after the paper, +0.2 on the DAX and FTSE |
| The travel ratio of five indices, 2011 to 2026 | R572, after the verdict | Nikkei 1.15, Nasdaq 1.13, S&P 1.12, DAX 1.07, FTSE 1.03; the rule's gross: 3.7, 5.7, 5.1, 2.2, 1.2 bp a day |
| Where else the formula could pay: crypto, ten horizons | M589 | within a day below the line; over a week above it on BTC and ETH |
| The move of one to eight weeks, large coins | M590, then R573 before 2020; on paper R574 | **PASS: 10.3 bp a day on 2011-2019, +1.66% a month over holding (t 2.5); 2.6 since 2022.** Kiro's R800 (sign of 20, 60, 120 days) had passed on 2013-2019 before it; since May 2021 its timing adds 0.6 to 0.9 bp a day (t 0.5). Since 2022 it must be done every day: 1.7 a day late, 1.2 once a week |
| Not climbed | volume-weighted price (needs volume); options instead of the index (the authors' next paper); a market chosen by its VR | — |
