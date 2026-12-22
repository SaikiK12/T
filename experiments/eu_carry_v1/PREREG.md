# R566 eu_carry_v1: carry between One Trading and Bitstamp, two EU-regulated venues, on October-December 2026

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-22, before any October-December rate of One Trading was
read. Register rows ONEX1 and BSTP1 (`docs/reviews/open_questions.md`), method M577. One trial.

## 1. The question
Longs on One Trading were paid, and longs on Bitstamp mostly paid, from January to September 2026. Does a book that goes
long where funding is lower and short where it is higher, between these two venues only, earn more than the 3-month bill
after costs, on days nobody here has opened?

## 2. What the lab already knows
- The class is P1 (cross-venue carry). It passed 55% of its decided tests. All its books use venues that exclude France
  or are not licensed in the EU, except Kraken's (R507, R510). No round used One Trading or Bitstamp perpetuals
  (`scripts/seen_rounds.py --pages "One Trading"`, `"Bitstamp"`, 2026-12-22: access and options pages only).
- **The development window has been seen in full** (nine coins, 2026-01-20 to 2026-09-29). Mean of the coins' monthly mean
  gaps, bp a day of one leg's notional: 3.6 (January, eight coins), 5.6, 4.3, 6.7, 5.3, 9.9, 12.9, 11.3, 7.2. Not every
  coin was positive every month (ADA, February: −0.9). Sixteen settings (lookback 3, 7, 14, 30 days; band 0, 1, 2, 4) made
  4.4 to 7.3 net of 2x costs; the one frozen here, 7.0 (`power.txt`), is inside that plateau, not its maximum. The
  choice of this pair of venues came after seeing each one against Binance.
- **With One Trading's new rule (section 3) applied to the whole development window,** the same sixteen make 1.2 to 4.2, and
  the frozen one 3.5 (week-clustered t 5.5): January to September 0.1, 0.8, 0.4, 2.7, −0.3, 3.7, 6.9, 8.2, 6.0. This is
  the number the test window should be compared with, not 7.0.
- **Seen outside the development window:** for BTC on Bitstamp only, a count of the last 100 rates (14 zero, others up
  to 0.8 bp in the most common values) and four October rates between 1.5 and 1.9 bp; the live price and spread of both
  venues on 2026-12-22; that bitcoin fell from about 84,000 on 30 September to about 45,500 dollars.

## 3. The mechanism, from the venues' own records
- **Bitstamp** (`bitstamp.net/derivatives/perpetual-futures/trading-information/`, section 1.5, read 2026-12-22): every 8
  hours, rate = max(1 bp, P) + min(−1 bp, P). P is the time-weighted premium of the $10,000 impact price. No interest.
- **One Trading.** The documentation gives half of [P + clamp(r' − P, ±5 bp)]. The settled rates say otherwise. Recomputed
  from the venue's own minute index and mark (`funding-rate/index-prices`) for 104 settlements of ADA, BTC and LTC outside
  the flat zone, January to September 2026: rate = r + (P beyond ±5 bp), r = 0.179 bp per 4 hours, with a median error
  of 0.004 bp, a standard deviation of 0.015 and a largest one of 0.09.
  From the settlement of 2026-09-24 12:00 UTC, **half** of that excess is paid (LINK: 1.000 at 08:00, 0.499 at 12:00;
  ADA and LTC the same day; XRP switches too but fits less well, 0.4 to 0.8 after). So the same discount pays half as much on that leg through the whole test window, against
  one week of the development window.
- **Who pays:** shorts on One Trading, whose price sat 5 to 10 bp under the index, and longs on Bitstamp, where
  Robinhood's retail clients trade. Why One Trading's shorts accept it is not known: **assumed** hedgers or clients with
  no other regulated venue. **Barrier:** two onboardings with an appropriateness test, small open interest (0.15 to 5
  million dollars on Bitstamp outside BTC), collateral split in two accounts.
- **What could close it:** more arbitrage capital (the discount narrowed in August and September), Revolut's clients
  arriving on One Trading on 9 December 2026.

## 4. The rule (`scripts/run_eu_carry.py`, `lab/eu_perps.py`)
- Coins: ADA, BTC, DOGE, ETH, LINK, SOL, SUI, TAO, XRP: every coin listed on both venues with a history before October.
- Daily gap = sum of Bitstamp's three rates minus sum of One Trading's six, UTC day, the 00:00 settlement closing the day
  before. A day with a missing settlement has no gap and earns no funding.
- Signal: mean of the last 14 daily gaps up to the day before (seven needed). Above +2 bp: long One Trading, short
  Bitstamp. Below −2 bp: the reverse. In between: keep the position.
- Each coin has one ninth of the capital, equal notional on both legs, always the same notional (no compounding). A coin
  with gaps on fewer than 90% of the days is not traded and its ninth earns nothing.
- Price leg: daily change of log(One Trading's mark at midnight / Bitstamp's daily close). Bitstamp days with under
  1,000 dollars traded give no price; the next change then spans the days between, and counts only if the position is
  the one held on the last priced day.
- Costs, 1x: 7 bp of one leg's notional to open or to close both legs once (taker 1.5 + 1.5; half-spreads and depth 4.0,
  against 2.2 + 1.5 measured on both books on 2026-12-22 for the nine coins, up to 5,000 dollars). The book opens on
  1 October and closes on 21 December, both charged.

## 5. The test
- Days 2026-10-01 to 2026-12-21 (82 days). Statistic: mean over the nine ninths of the whole net (funding, price leg, 2x
  costs), bp a day of one leg's notional; standard error by weeks from 1 October (12 weeks), Student with weeks − 1
  degrees of freedom.
- **PASS:** t at or above the 97.5% point and the mean at leverage 2 at or above 1.21 bp a day of capital (the 3-month
  bill of 2026-12-18). At leverage 2 on each account the mean per notional equals the mean per capital. **HARM:** t at or
  below minus the 97.5% point. **NULL** otherwise. **INCOMPLETE** if fewer than seven coins cover 90% of the days, or if
  the new download's gaps differ from the development files by more than 0.01 bp on any day from 2 to 29 September, or
  if fewer than 200 coin-days can be compared.
- Under no effect, the simulation below gives PASS 1% and HARM 5% of the time (nominal 2.5% each).
- One run: the first call of `run` leaves `results/attempt.txt`, and any later call is refused, whatever the first did.
  `fetch` runs after the freeze.
- Reported, no decision: 1x and 3x costs; funding only; always long One Trading; one day late; One Trading's app fee (20
  bp a side); months; coins; without the best coin; skew, worst day and week, best day.

## 6. Power and forecasts (`power.txt`)
Weeks of the development book under the new rule, drawn at random, mean scaled, same decision code. PASS: 0.90 at a mean
of 3.5 bp a day, 0.61 at 2.65, 0.25 at 1.8, 0.11 at 1.2, 0.01 at 0. The draws break the months apart, and the months
differ (−0.3 to 8.2), so these are upper bounds.
- F520: PASS, 0.40 = 0.6 × 0.62 + 0.4 × 0.05. The 0.6 is the chance that the gap survives at 1.5 to 4 bp (the family passes
  55%), 0.62 the average power there, 0.05 the chance of passing with what is left otherwise.
- F521: mean whole net at 2x costs above 0, 0.78.

## 7. It failed because... (written before)
1. Robinhood's longs left during the fall, and Bitstamp's premium went to zero or below.
2. The discount on One Trading closed, and half of what was left is paid.
3. The two marks moved apart during the crash and the price leg swamped the funding.
4. The 14-day signal flipped several times in a changing regime and paid costs.
5. Bitstamp's served history has holes, and the lane is INCOMPLETE.

**Critic (Haiku, 2026-12-22, before the freeze):** three blocking points, all fixed: the mean divided by the coins kept
instead of nine; a run that ended INCOMPLETE could be started again; the forecast ignored the halved rule. Its other
points are in the text above. Not checked by anyone: that Bitstamp's daily candle is stamped at its opening (assumed; a
one-day shift would show as noise in the price leg, whose development mean is 0.0 bp).

## 8. What a PASS buys, and what it does not
A forward paper lane, and the question of access. **No stake.** On 2026-12-22 no page read shows that a retail client in
France may trade on either venue: One Trading's terms (1.7) keep the right to refuse countries and are published in
English, Lithuanian, Polish, Portuguese and Romanian; the press says Revolut's offer on it leaves France out; Bitstamp
publishes its key information document in French and says that some countries are open to professionals only. The marks
are not fills: the sizes are small, and the book was measured on one night.
