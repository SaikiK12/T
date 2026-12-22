# R568 carry_habits_v1: read the gap faster, leave only when it turns, on 659 coins the rule has never read

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-22, before any funding file of the fresh coins was opened by this
rule. Register row CEQ5, rung o3 of `docs/methods/carry.md`. Two trials.

## 1. The question
R565 passed: thresholds computed every month from a pair's own past beat R275's fixed rule. Read afterwards on the same days, one
hand-set rule did as well (`experiments/carry_band_v1/FINDINGS.md`): the gap's exponential mean at 0.3 a day, enter from
7 bp a day, leave at −3. Those three numbers were chosen after seeing R565's fits. Do they hold on coins they were not chosen on?
And under that rule, do 5 slots still beat 20?

## 2. What the lab already knows
- **On R565's coins (203, spent):** habits minus fixed, 20 slots, 2x costs, mean of these three pairs: +0.34 bp of capital a day,
  t 4.5, 69 months, above 0 on each pair and in five years of six; +0.11 at 1x, +0.57 at 3x (`dev.txt`). So most of it is
  cost saved: 1.1 legs a day against 2.4, for almost the same funding (2.40 against 2.48).
- **On the coins of this test the fixed rule has been read:** R275's grid (867 Binance coins, `experiments/xfund_v1/results/
  strategies.csv`), slots included: five slots made about twice what twenty did on Binance + Gate at 2x. R275 also saw that
  shorter flat windows with the exit at half lose to turnover. So the second trial is partly known; the first is not.
- No round has read an exit below zero, or an exponential mean, on these coins.
- The dates are the same as R565's, so a market-wide month hits both samples: the coins are fresh, the calendar is not.

## 3. Mechanism
Who pays is unchanged: leveraged longs on one venue, through a funding rule that differs from the other's. The habits change the
harvest only. A pair whose gap has faded to zero costs nothing to hold, and leaving it costs four legs over its life; so waiting for
the gap to turn saves a trade whenever the gap comes back. Limit of the argument: the slot. A faded pair keeps a wider one out.

## 4. The books (`scripts/run_carry_habits.py`, engine `lab/xfund_v2.py`, tests `tests/test_run_carry_habits.py`)
- **Fixed:** R275, flat 14-day mean, enter at 5% a year, leave at half, widest first.
- **Habits:** exponential mean of the daily gap (weight 0.3, missing days skipped, 14 days at least), enter when it is 7 bp a day or
  more, widest first; leave when the held side's mean is −3 or less. Nothing is fitted.
- Same first day, freshness and identity guards, blowout stop and dead-leg rule for both. Slots 20 and 5. Costs 7, 14 and 21 bp a leg.
- Decision and trade at the same day's close, as in every carry lane here; `late20` acts a day later (reported).

## 5. Data
- `symbols.csv`: the 659 coins on Binance and Gate among R525's 882 keys that are not in R565's 203; 457 also have a
  KuCoin contract, 420 of them with both files in the open sample (the other files are absent and stay out).
- Pairs: Binance + Gate, Binance + KuCoin, Gate + KuCoin. Hyperliquid lists 85 of them and is left out.
- 2021-01-01 to 2026-09-30, open samples only; the runner refuses a row at or after 2026-10-01, parses every file before the run
  is spent, and starts only when each pair has at least 400 coins with prices and funding on both venues. `results/inputs.csv`
  hashes every file. Funding is the settled rate of each settlement, summed by day (`lab/xfund.py:47`), whatever its interval.
- No contract is shared with R565's list. Five coins changed name and sit on both sides, one contract after the other (TON then
  GRAM; EOS, A; MKR, SKY; RNDR, RENDER; AGIX, FET): kept.

## 6. The decision (`decide()`), t clustered by calendar month, Student's 97.5% point
- **T1:** habits minus fixed, 20 slots, 2x costs, mean of the three pairs. PASS at t ≥ critical, HARM at t ≤ −critical, else NULL.
- **T2:** habits with 5 slots minus 20, 3x costs. COUNTS at t ≥ critical and above 0 on two pairs at least, else NO.
- Fewer than three pairs: INCOMPLETE.
- **A PASS buys:** the habits as the rule of the forward paper lane that R565 already bought on Kraken + Hyperliquid, in place of
  the monthly fit; T2 its number of slots. No stake, no change to the owner's ticket.
- **A NULL or HARM closes:** this one rule on these pairs. R565's own PASS stands.

## 7. Break-even and power (`power.txt`, months redrawn from the development contrast)
- A round trip costs 56 bp at 2x. The habits must lose less than 0.46 bp a day of gross to win if they save as many legs as in
  development (1.3 a day × 14 bp, over the 40 units of leg capital of 20 slots).
- **T1:** at the development gain the power is 99%, 82% or 45% with the monthly noise as seen, x1.6 or x2.5; at half the gain
  63%, 29%, 14%. No effect: 2.5%.
- **T2:** 99%, 71%, 21% at the development gain (+1.05); 42%, 11%, 4% at half. The monthly differences are skewed to the right, so
  the test is hard to pass (0.5% with no effect) and falls on the loss side 10% of the time: a NO is weak evidence.
- Blind zone: small coins are noisier than the development coins (assumed), so the middle column is the honest one.

## 8. Forecast (`registry/forecasts.csv` F546, F547)
- **T1 PASS 0.37.** With the middle column of section 7: full gain or more 0.35 × 0.82, half 0.25 × 0.29, a quarter or none
  0.25 × 0.06, a loss 0.15 × 0. The family passes 55%.
- **T2 COUNTS 0.40:** known direction (R275), but five of the widest gaps among 659 small coins are the likeliest to break.

## 9. Pre-mortem: it failed because…
1. the fast mean picks one-day spikes, common on small coins, which fade before they repay 56 bp;
2. slots stay full of faded pairs while wider ones wait outside (`habits20_held` and the funding a day);
3. a coin about to be delisted or migrated shows the widest gap (R567), and five slots hold it;
4. price legs: a faded pair held longer collects the basis moves of a thin contract;
5. one year carries it (by year, in `decision.json`).

## 10. What will be written whatever the result
Every contrast at 1x, 2x and 3x by year and by pair; each book's net, deviation, skew, share of days up, worst day and month, best
month's share, funding, price, legs and pairs held; the coins that carry the T1 difference and the difference without the best
three; exits by reason; the same rule one day late. Then a critic, before any figure goes to the owner.

## 11. Critic before the freeze (2026-12-22)
Accepted: every file is parsed before the run is spent; the forecast follows the power table; the denominator is named; the
renamed coins are listed. Refused after a check in the code: "the funding interval is ignored" (the files hold settled rates, one per
settlement, so their daily sum is the payment). Not checked by it: the Hyperliquid count, `power_sim.py`.
