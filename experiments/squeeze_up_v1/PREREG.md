# PREREG: squeeze_up_v1 (R571). Buy a coin that is rising while its shorts are the ones paying

Written 2026-12-22, before any outcome of the two unseen samples was read. Runner: `scripts/run_squeeze_up.py`. One trial.

## 0. What the lab already has
- **Where the rule comes from:** the chart lane of 2026-12-22 (owner: "tu vois la courbe, tu te poses pas de questions ?"). An Opus reader drew 203
  Binance coins before 2025, tried 75 variants, and kept this one. So everything before 2025 on those coins is in sample.
- **Nearest round:** R273 (`experiments/fundext_v1/FINDINGS.md`), extreme negative funding: long 72 h has a positive mean and a negative median, no
  strategy passed. It read 2025-26 outcomes for funding below −1% a settlement, whatever the trend. This rule asks for −0.05% a day and a rise.
- **Hindsight in the first sample:** the 203 coins are the ones that matter today. A long rule on rising coins gains from that choice. The test
  uses the 661 crypto contracts the lab holds from Binance's archive, dead ones included.
- **What the first sample says about its two halves:** rising while longs pay makes −33 bp a trade at 2x (t −4.6), not rising while shorts pay −54
  (t −5.0). Only the two together paid (+125.5, t 2.4, median −135), so a PASS would be about the conjunction, not about negative funding.

## 1. Question and mechanism
A coin is up more than 20% in 30 days and its perpetual still trades below the spot index, so shorts pay to stay. Shorts who are losing and
paying must buy back; if they do it over days, the coin goes on rising against the market. Opposite: the discount is informed selling (an unlock,
insiders hedging a holding), and the coin falls back. **Assumed**, not read in a record: who the shorts are.
**Barrier:** none known, which lowers the prior. **Who feels what:** the short feels regret and hurry; the holder who sold early feels regret.

## 2. The rule (all fixed; from the chart lane, not refitted)
At the close of each hour i, for each USDT perpetual on a crypto asset (201 contracts on shares, funds, metals and energy are out, from Binance's own
contract type saved on 2026-12-16; stablecoins are out too):
- liquid: mean traded value above 2 M$ a day over 7 days, traded in more than 98% of those hours and in more than 720 of the last 744 hours (so never in
  a coin's first month);
- close up more than 0.20 (log) in 720 hours, and the funding of the last 24 hours sums to less than −5 bp;
- **in** at the close of hour i+1, **out** 72 hours later, or at the last traded price if the contract dies. One trade at a time per coin;
- **against** a short of equal value in every other liquid coin, equal weights, same hours; funding of both sides counted
  when it settles after the entry bar opens its next hour and up to the exit. The other coins are chosen at the signal;
- **cost:** 7 bp a fill at 1x, four fills (coin in and out, basket in and out), so 28 bp a trade at 1x and 56 bp at 2x, which decides.

## 3. Samples never read with this rule
| Sample | Signals | Weeks |
|---|---|---|
| All crypto coins, signals from 2025-01-01, out by 2026-09-30 (637 contracts, 483 with a signal) | 3,213 | 92 |
| Coins outside the first sample, 2021 to 2024 (131 with a signal) | 904 | 179 |

The signals were counted before the freeze; no price after a signal was read. The second line covers calendar weeks the
chart lane also saw, on other coins, and its short basket holds the coins it saw. So it is not independent of what was seen; that is why PASS also
needs the first line alone to be above zero.

## 4. Decision
The mean net return a trade at 2x, both samples pooled, with t clustered by week (seven days from a Thursday, UTC) and the one-sided 2.5% critical value (about 1.97):
- **PASS:** t at or above the critical value, and the mean since 2025 above zero.
- **KILLED:** not PASS, and the mean is below 125.5 bp (the size on the first sample at 2x) by at least the critical value in standard errors.
  The seen size is taken as given, although its own standard error is 53 bp and it is the best of 75 variants: KILLED says that size is not there, not
  that nothing is.
- **OPEN:** neither. No variant follows; the rule may only be watched forward.

## 5. Power, from the first sample's own spread (whole weeks and single trades drawn from it, 4,000 times)
| True net at 2x | 0 bp | 40 | 63 | 125 |
|---|---|---|---|---|
| PASS | 1% | 6% | 12% | 45% |
| KILLED | 50% | 31% | 21% | 5% |

A PASS is hard to get: one week moves all these coins together (a week's common part has a standard deviation of 705 bp), so more coins do not help.
**Why run it all the same:** the data are held, the read takes a minute, and it answers a second question the lab needs, how much of a chart
finding survives the coins and years its finder did not look at. The blind zone: a true +40 bp stays OPEN most of the time.

## 6. Forecast
F562 PASS 0.10: family pass share 7% (flow) to 14% (cross-section); half of the seen size is my best guess if it is real, with a chance of 45%.
F563 KILLED 0.38.

## 7. Reported, not decided
Each sample alone; by year; exits of contracts that stopped trading, and the mean with those exits at −50%; trades that met no funding; 1x and 3x; long only, without the short leg; a day late; without the best coin and the three best; old and fresh coins;
two controls on the same hours (rising while longs pay; not rising while shorts pay); a book of ten slots, in bp of capital a day.

## 8. It failed because…
1. the first sample held the winners of today; 2. alts' common moves in two or three weeks decide the mean; 3. the crowd on this signal is larger since 2025
(3,213 signals in 21 months against 994 in five years); 4. a coin that dies leaves here at its last print, which nobody may have been able to sell at; 5. 14 bp a leg is too cheap for small coins
in a squeeze, which would make a PASS too kind.

## 9. If it passes
No money. The next step is the venue the owner can reach (Kraken or OKX EEA), its own costs, and a forward paper lane.

## 10. Frozen with this page
Read by a Haiku critic before the freeze (4 blocking points and 7 others, applied here); 17 tests; the 8 mutations that passed the first suite are now
caught. sha256 of the runner, its tests and the list of contracts left out:
- `scripts/run_squeeze_up.py` 22538df4f0011207ec5fe50d87d5093431bd3ffd11ce2b4ee4ab3c68dfc75ce0
- `tests/test_squeeze_up.py` 23d132e645ab62f994ab66a789099e743d41cdd81edbc5c9c99b88a30e9f5b88
- `experiments/venue_gap_v1/results/tradfi_symbols.json` af7b1a0fbf99471720f765ece0b16734b88247aa84feb7f21137103500d983ea
