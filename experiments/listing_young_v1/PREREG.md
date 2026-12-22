# R570 listing_young_v1: does carry pay more in a contract's first weeks?

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-22, before any rate or price was read by this rule on these venues; only
listing dates were counted. Register row EARLY1, rung q of `docs/methods/carry.md`. Two trials.

## 1. The question
"Arriver tôt paie" was told to the owner on 2026-12-22 as the first place to look. It rests on two examples: Kraken + Hyperliquid
(14.5 bp a day in January 2026, 4.1 in September) and R516 (young contracts on Binance + Hyperliquid, most of the gain in 2023).
This lane measures one of its two meanings, the age of the **contract**: when a venue lists a coin that another has traded for
30 days or more, does the funding gap of the first five weeks pay, and more than an ordinary pair would? The age of the **venue** is
the other meaning and is not tested here.

## 2. What the lab already knows
- R516 PASS: 73 trades, 2023-06 to 2026-09, +1.48% a trade net at 2x costs (sd 2.6%), 20 days held; by year of entry
  +1.93% (43 trades), +1.17% (15), +1.05% (9), −0.40% (6), all at 2x costs. It dried up: 12 events in 2025, 6 in 2026.
- R275, R565 and R568 read these venues' funding, but their rule needs 14 days of funding and 20 of returns on both sides, so it never
  held a contract in its first three weeks.
- R188 and R189 sold new Binance perps outright (NULL); that is the price risk of one leg, here hedged.
- R567 (NULL) and FUTPERP's reading: a very wide gap often announces a contract about to stop.

## 3. Mechanism
Who pays: the crowded side of a new, thin book, through a funding rule that passes the premium. Barrier (assumed): the arbitrageur
must post margin on both venues before the first settlement, and new contracts have low position limits. If the barrier is real the
gap is wide while the contract is young and closes with age. Opposite: professional desks list, quote and hedge from the first hour,
and what is left is price risk.

## 4. The books (`scripts/run_listing_young.py`; the rule is R516's `ListingBook`, unchanged; engine `lab/xfund_v2.py`)
- **young:** younger contract aged 3 to 21 days, partner at least 30 days older, prices within 5%, funding gap over min(14, age) days at
  least 20% a year, widest first, 10 slots; out when the gap is under half, at day 35, on a 20% move of the legs' ratio, or when a leg stops.
- **ordinary:** R275's rule at the same threshold and slots (14 days of funding, return guard), same days, same venues.
- One book over Binance, Gate and KuCoin; for a coin, the widest eligible pair. Costs 7, 14, 21 bp a leg.
- One addition to R516, on dates only: a contract is not "young" when its prices start more than 7 days before its first funding row, when it
  never traded, or when the older venue first traded the coin less than 23 days before (one listing seen twice). 38 contracts, 34 of them
  in August 2021, when KuCoin's price files start.
- Out "at day 35" is R516's code: the exit happens on the first day the age exceeds 35.
- The ordinary book may hold a young contract from its 20th day or so: T2 compares two ways to use a slot, not two disjoint sets. The share of
  its pair-days on contracts of 35 days or less is written (`ordinary_young_share`).
- Reported, not decided: `young10` and `young50` (thresholds 10% and 50% a year).

## 5. Data
862 coins: R565's 203 and R568's 659 (`experiments/carry_habits_v1/symbols.csv`), open samples, 2021-01-01 to 2026-09-30. Books
start 2023-06-01. 463 events by dates alone, 210 since 2025 (coin and venue), on 150 coins since December 2024. Many of 2026's are stock contracts
(11 on Gate on 2026-09-03 alone). Binance's archive keeps closed contracts; whether Gate's and KuCoin's miss some is not known: a missing
one would flatter the book. `data_manifest.csv` pins the 4,738 files (sha256); the runner refuses any difference.

## 6. The decision (`decide()`), from 2025-01-01, net at 2x costs, t clustered by calendar month, Student's 97.5% point
- **T1:** the young book's net per calendar day, empty days counted as zero. PASS when t ≥ critical, and the mean stays above 0 without its two best coins and without every
  trade whose legs parted by more than half (L124), trades entered since 2025. FAIL when the mean is ≤ 0. Else NULL.
- **T2:** net per day on the capital in use, young minus ordinary, standard error by leaving one month out. COUNTS at t ≥ critical,
  REVERSED at t ≤ −critical, else NO.
- 2025 is the start because the effect fell with the years in R516: a pass carried by 2023 would not be money.
- **A PASS with COUNTS buys** a paper lane that gives young contracts priority on venues the owner can reach. **PASS alone:** the young
  phase pays but no better than an ordinary pair; nothing to build. **REVERSED:** the message to the owner is corrected the same day. No stake in any case.

## 7. Break-even and power (`power.txt`: R516's trades re-centred, on this lane's dates, through `decide()`)
- A round trip costs 56 bp at 2x; at 20 days, the gap must exceed 10% a year on one leg's notional to repay it.
- **T1:** with the mean trade at +1.5%, 1.0%, 0.5% and 0: 99%, 85%, 37% and 5% when 80% of coins qualify, a monthly shock of 1% being
  shared; 93%, 73%, 24%, 4% when 40% qualify. So a false PASS is about 5%, twice the nominal 2.5%.
- **T2** depends on the ordinary book's yield on capital in use, which is not known at this threshold. R568's (5% threshold, 20 slots) made 6.2 bp a
  day since 2025; a young book at R516's +1.5% a trade makes about 3.7. Against an ordinary book at 3.5, 6.2 and 10 bp: COUNTS 0%, 0%, 0% at
  +1.5% a trade and 43%, 0%, 0% at +2.5%; REVERSED 0%, 24%, 100% at +1.5% and 20%, 97%, 100% at +0.5%. At equal yields neither appears.
  T2 sees a disadvantage much better than an advantage.
- Blind zone: the simulation has R516's price risk; coins here are smaller, so gaps and jumps may both be larger.

## 8. Forecast (`registry/forecasts.csv` F556, F557)
- **T1 PASS 0.38:** +1% or more 0.35 × 0.87; about +0.5% 0.30 × 0.32; about +0.2% 0.15 × 0.12; nothing or a loss 0.20 × 0.04: 0.43; then
  0.9 for fatter jumps than R516's. The family passes 55%.
- **T2 COUNTS 0.08;** REVERSED about 0.55.

## 9. Pre-mortem: it failed because…
1. a gap after a listing is a squeeze: the legs part by more than 20% and the blowout exit pays the jump;
2. the first three days hold the money and the rule waits for them;
3. two or three coins carry it;
4. ages come from data files, and a hole looks like a listing;
5. depth: 14 bp a leg may be too cheap in a contract's first week (3x is reported; no order book is held).

## 10. What will be written whatever the result
Each book at 1x, 2x, 3x, by year, capital in use, funding, exits, pairs, trades by year, best and worst trade, skew, best month's share, parted
trades. A critic before any figure goes to the owner.

## 11. Critic before the freeze (2026-12-22)
Accepted: the power table is saved and read against three yields of the ordinary book; the manifest is checked before the read; the older venue's first trade
is checked too (SOXS was one listing seen twice); a contract that never traded is no event; only trades entered since 2025 are removed in the two
robustness means; a book without capital raises instead of returning NO; R516's event counts and the forecast's sum are corrected.
