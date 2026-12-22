# PREREG: big_trend_v1 (R573). The move of one to eight weeks, followed on Bitcoin and Ether, before 2020

Written 2026-12-22, before any price of these years was fetched. Runner: `scripts/run_big_trend.py`. One trial, one decision.

## 0. What is already known
- **Seen here (M590, `scripts/measure_weekly_trend.py`):** Binance perps, March 2020 to September 2026, funding and 7 bp a fill counted.
  - Bitcoin and Ether, the rule of section 2: net 3.7 bp of capital a day (3.3 at 2x), Sharpe 0.96, t by month 2.4, monthly skew +1.4, worst month −4.1%, best +16.1% (18% of the
    total). By year: +30, +9, +3, +15, +16, −1, +18%. It holds 17% of the capital on average.
  - The same rule on the ten largest coins of each day, dead ones included: 2.6 a day, Sharpe 0.48, t 1.4. **So "Bitcoin and Ether only" is the better of two sets looked at**, six
    horizons and their mean each: 14 variants on the same years. The mean of four was taken so as not to choose a horizon; 28 days alone made more (5.0), 90 days less (1.6).
  - Always long the two coins, at the same usual risk and paying the same for being long, makes 2.3 a day, Sharpe 0.55. The book adds **0.90% of capital a month** to its share (0.27) of
    that, t 1.97: the decision of section 4, applied to the years it comes from, says PASS. With a holder who pays nothing for being long it would be 0.77%, t 1.6.
  - Its month is a straddle: −1.3% + 9.5 × (the coins' month)², t of the square 14. It is the formula of `docs/methods/same_day_trend.md` on another clock: the book buys
    big moves and pays in small losses, and the decision asks whether it paid too little for them. It says nothing on why they came.
- **The lab's rounds:** R242 (28-day trend on 50 perps: first half t 2.1, second 0.5), R229 (long-only spot trend, six coins, 2022 to 2026: no better than holding), R203 (inside a day:
  no), R237 (12-month trend on 23 other markets, 2001 to 2012: t 1.0). None read a crypto price before 2020.
- **Published:** Liu and Tsyvinski (2021) report that Bitcoin's return of one to four weeks predicts the next weeks, on 2011 to 2018 (not read in full here). **So this read is mostly a
  replication: what is unseen is unseen by the lab, not by the field.** R572's lesson of today holds: a published result is worth its unseen part, and for this one that is 2020 to 2026, above.
- **Why now:** among the three things ready (this; carry by age of the venue, EARLY2; extreme sellers, PSY1), it is the only one with a positive skew and with seen years above zero, and it
  costs an hour.

## 1. Question and mechanism
Does the rule add something to simply holding the coins, on the years before the lab's data? **Assumed mechanism:** news about a coin with no cash flow is learned by watching its price; buyers come
in waves, and leveraged sellers and buyers are pushed out along the way. Opposite: Bitcoin rose a hundredfold, and any rule that is often long looks clever. That is why the
decision is on what the rule adds to holding. **Barrier:** none, except that the losses are long and small, and most people stop.

## 2. The rule (that of M590, no number changed)
- Each day at 00:00 UTC, for each coin: the mean over 7, 14, 28 and 56 days of (its log move ÷ its daily volatility of the last 30 days ÷ √days), each cut at ±2.
- Position = that mean × 10% a year ÷ (the coin's yearly volatility) ÷ √(coins alive). Long or short. Filled one hour later, held a day; closed at the coin's last fill.
- Costs: 7 bp a fill (today's price of a perp fill; the fees of the time were higher). Funding did not exist or is not held: a long pays 6 bp a day, twice the usual floor; a short receives nothing.
- A day without a trade between 00:00 and 06:00 keeps its position. An hour more than 25% away from the median of the five before it is a bad print and is dropped (a true jump is seen three hours late).

## 3. What is read, once
Bitcoin at Bitstamp from September 2011, Ether at Bitfinex from March 2016, hourly last trades, to December 2019: about 98 months. Before the freeze, only the date of each series' first
candle was asked for. Ten other coins of the time at Bitfinex (LTC, XRP, EOS, BCH, IOTA, NEO, XMR, ETC, ZEC, DASH; from 2013 to 2017 on) are reported, not decided: they are the ones I
remember, so the list is hindsight.

## 4. Decision, on Bitcoin and Ether together, by month
Regress the book's month (after costs and the charge for being long) on the month of the always-long book: the same coins, at the same usual risk, with the same charge. The intercept is what the
rule adds.
- **PASS:** the intercept's t (White) is at or above the one-sided 5% value (1.66), and the mean at 2x costs is above zero.
- **KILLED:** the intercept is at or below zero **and** 0.90% a month is at least 1.66 standard errors above it. A zero that is only bad luck does not kill.
- **OPEN:** otherwise.
A PASS opens a paper lane (daily, free). It brings no money: real money waits for the gate of AGENTS.md. A KILLED closes this rule. An OPEN leaves it in the register, no lane.

## 5. Power (98 months drawn from the seen book, 3,000 times, through the runner's own decision; one by one / in blocks of three)
| What the rule truly adds, as a share of the size seen (0.90% a month) | 0 | 0.25 | 0.5 | 0.75 | 1 | 1.5 |
|---|---|---|---|---|---|---|
| PASS | 3 / 1% | 10 / 6% | 23 / 18% | 45 / 41% | 68 / 70% | 95 / 97% |
| KILLED | 56 / 58% | 33 / 31% | 16 / 12% | 7 / 4% | 1 / 1% | 0% |

**False alarms when nothing trends:** 750 made-up histories of the same length (random walks, volatility that changes, coins that drift up 0, 5 and 10% a month): PASS in 0.4, 0 and 0%, KILLED in 90, 86
and 92%. A rise alone does not pass.

**Blind zones:** half of the seen size passes one time in five; the years before 2020 moved more than the seen ones, which this draw does not know; costs of the time were higher.

## 6. Forecast
Belief on the size, as a share of the seen one: none 30%, half 25%, the same 27%, one and a half times 18%. Through the table: **F576, PASS: 0.41. F577, KILLED: 0.21.** The families' base rates (charts
0 of 20, options 0 of 14, events 8%) would say 5 to 15%. What lifts it is one thing: the published result on the same coin and years, known here from summaries, not read in full.

## 7. Pre-mortem: "it failed because…"
1. 2013 and 2017 made everything and holding explains them. 2. Bitcoin turned too fast in 2014 to 2016. 3. The weeks of 2018 bounced. 4. One coin alone before 2016 leaves the book thin.
5. Thin prices of 2011 and 2012.

## 8. Reported, not decided
Each coin alone; the ten others; by year; 2x and 3x; the month's skew, worst, best and best share; the mean without the best month; long and short sides; always long; **the same rule never short, on coins held, 25 bp a fill, no funding** (what a person without a derivatives account can do: on the seen years
3.5 bp a day for 11% of the capital in coins, worst month −3.1%, where always holding a quarter of the capital made 3.7 with a worst month of −9.6%).

## 9. Frozen with this page
A Haiku critic read the page and the code before the freeze. Applied: the bad-print filter saw two hours ahead, the sizing knew who would trade that night, a dead coin was held for ever,
the always-long book paid no charge, KILLED fell on bad luck alone, the count of variants was missing. Not applied: its demand that the book beat a straddle fitted to the book's own months,
which is the book itself. 22 tests on prices built by hand; 32 one-line errors put in the runner, all caught. The same code on the seen years gives 3.6 bp a day where M590, with the funding
really charged, gives 3.7. sha256:
- `scripts/run_big_trend.py` dc68ceaa066e82b055cee3ad0479bf49317f88198b139d4b7ce987a8ae78a497
- `tests/test_big_trend.py` b628a5846452b9cb808feeb7e567f7998b047ed5f60d7768dfa54dd69c66cc9c
