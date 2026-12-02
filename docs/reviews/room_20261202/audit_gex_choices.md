# Audit: design choices in the GEX and signed-option-flow tests (room 2026-12-02)

Read-only audit. Sources: the PREREG and FINDINGS files named in the task, `registry/rounds.csv` rows 202 and 308,
`registry/methods.csv` rows listed, `docs/reviews/reflection_20261125_greeks.md`, and the current
`experiments/kappa_amplify_v1/FINDINGS.md` (changed on disk during the audit; I used its current numbers).
Abbreviations: DM = Diebold-Mariano; NW = Newey-West; RT = round trip.

## 1. One row per test or method

| id | target | horizon | underlying and venue | gamma model | dealer sign | normalization | window | verdict and key t | could not see |
|---|---|---|---|---|---|---|---|---|---|
| R292 / M308 (`dealerflow_v1`) | next-UTC-day log RV (5-min) vs HAR; hourly ac summed over 24 bars (PREREG:102-106) | day D close to D+1 | Deribit BTC/ETH inverse options (positions); Binance USD-M perp (F, target) | Black-76, r=0, F = perp close at D close; IV = last traded within 7 d, else same-expiry median (PREREG:86-94) | all makers = dealers; position = cumulative taker net since listing; blocks by Deribit side (PREREG:80-84, 158-161) | g = GEX / 30-day perp quote ADV (PREREG:98-99); short = GEX<0 | fit 2021-04..2023-12; read 2024-01..2026-09 | NULL. Best validation t: DM −1.23 (g), −0.52 (short); ac valid −0.06 / −0.82 (FINDINGS:31-36) | intraday and sub-daily hedging; 08:00 expiry effects; open-interest GEX; Deribit's own perp/futures as hedge venue; strike profile; flip level; change in GEX; nonlinearity; 1-4 h ac (see section 4) |
| R295 / M311 (`optflow_v1`) block_delta, screen_delta | perp log return over next h = 1, 4, 24 h (PREREG:94, 101) | hourly decisions, h = 1, 4, 24 | Deribit options, taker side; Binance perp | none; Black-76 delta only to weight flow, at row IV, index F, r=0 (PREREG:75-76) | none: taker side read as the informed direction | signal summed over h hours, z-scored on own prior 720 h, winsorized ±5 (PREREG:89-93); no ADV, no λ | same as R292 | NULL. block_delta 1 h: disc +2.48, valid +0.62. screen_delta 4 h: valid +3.02 but disc −0.82, so the sign rule fails (FINDINGS:30-37, 54-57). Bar 2.94 | sub-hour leads (FINDINGS:97-98); unusual-size filters (FINDINGS:100-101); other venues; open vs close; maker execution |
| R295 / M313 (same run) drift, drift_otm, drift_screen | same | same | same | none; premium × F × imbalance (PREREG:82-84) | same as M311 | same as M311 | same | NULL. Best validation drift_screen 4 h: +2.45 with disc −0.82. Every validation rule is negative at 1x, e.g. drift 4 h −9.5 bp net (FINDINGS:70-71) | premium approximated from the hourly total (PREREG:141); combos not split; platform's own read not run (FINDINGS:101-102) |
| R296 / M303-M309 reading A (`charm_expiry_v1`) | fade of the 07:30-08:00 move, forward 60 and 120 min from 08:01 (PREREG:103-104) | Friday, 1-2 h | Deribit Friday 08:00 options; Binance perp closes at 07:30 and 08:00 | expiry step delta, not Black-76 (PREREG:87-89); dose = gross |position| within 2% of price | makers = dealers (PREREG:91-93) | N/ADV, log, standardized on prior 52 Fridays (PREREG:93-99) | NULL. Slope t disc −0.13 / −0.59, valid +0.13 / +0.44 (FINDINGS:37-38). Bar 2.58 | Deribit's own index and TWAP (PREREG:179-180); Deribit futures hedges (PREREG:178); open interest (FINDINGS:109-110); 48 h pinning; Black-76 near the money (PREREG:181); non-Friday expiries |
| R296 / M317 readings B and C | B: log return 08:01 to +60/120 min; C: 07:31 to 07:59 (PREREG:104-105, 113) | 30 min and 2 h after expiry | same | expiry step delta × position × P (PREREG:94-95); no vanna | makers = dealers | D/ADV, scaled by RMS of prior 52 Fridays (PREREG:98-99) | same | NULL. B h60: disc +1.55, valid −1.55; C: disc −0.61, valid +1.32 (FINDINGS:39-41). Bar 2.58 | same as reading A; the dealers' delta sign is a coin flip, long on 41-53% of Fridays (FINDINGS:85-88, 97-98) |
| R538 (`kappa_amplify_v1`) GEX × net-premium mix | hourly perp return r (bp) and next bar r1; flow f / qv (PREREG:26-34) | one hour; next hour | Deribit BTC/ETH hourly flow; Binance hourly klines | Black-Scholes; GEX at last IV ≤ 7 d, else same-expiry median; D at the hour's own IV (PREREG:32-33) | makers = dealers; g = −GEX/qv, g > 0 is short gamma | qv = mean hourly quote volume over 720 bars; λ × qv as liquidity control L | disc 2023; valid 2024-01..2026-09 | T1 NULL (pooled t −1.56; BTC −1.11, ETH −1.76). T2 NULL (BTC +1.98, ETH −5.13). T3 NULL (+0.05). T1m REJECTED: ratio −0.057 and −0.170, upper ends +0.044 and +0.019 against a bound of 0.3 (FINDINGS:22-34) | flow beyond one hour; minutes; square-root impact (the model is linear); hedging off Binance (s); sticky-strike surfaces; a same-hour IV for GEX |
| R416 / M486 (`gexfilter_v1`, rounds.csv:202) | BTC and ETH log RV over the next US session | daily | S&P 500 GEX (SqueezeMetrics) to Binance BTC/ETH | vendor's GEX; method not replicated (FINDINGS:55-56) | vendor's convention | rank of GEX over 252 days (FINDINGS:12) | IS 2021-01..2025-06; HOLD 2025-07..2026-09 | NULL. BTC IS −0.78, HOLD −1.30; ETH +0.21 / 0.00 (FINDINGS:16-19) | crypto's own gamma; intraday; flip level; the vendor's sign on crypto |
| R528 (`closing_momentum_v1`, rounds.csv:308) | ES 15:00-16:00 NY return; sign of prev close to 10:00 (A) or to 15:00 (B) (FINDINGS:13-18) | last hour, daily | CME ES.v.0 hourly bars | none; the dealer hedge is cited as payer, not measured | none | none; bp per trade at 1, 2, 3 bp | decided 2018-2026; 2010-2017 reported | NULL. B +0.78 bp at 1 bp, t +0.76; A −0.97 bp, t −0.91 (FINDINGS:15-17) | last half hour (FINDINGS:50-51); gamma conditioning (blocked, FINDINGS:46); negative-gamma days; options |
| M300 (QUEUED) | regime: RV and trend continuation vs net GEX; levels: strikes with largest |GEX| (methods.csv:272) | hourly | Deribit chain from 2026-10-21 | sum over strikes, calls + puts − | none | none | no test | everything: only a recording exists |
| M310 (QUEUED) | perp drift after FOMC vol falls, dose = put vanna × IV change (methods.csv:282) | 24-72 h | Deribit DVOL and BVOL | vanna | puts short | none | none | no test; about 8 events a year | the vanna channel was never measured |
| M316 (QUEUED, post hoc) | mean reversion of next-day hours when screen makers are short gamma (methods.csv:288) | next UTC day | Deribit flow, blocks excluded | as R292 | screen makers | as R292 | unseen data only | no test; picked from 8 R292 variants (t −2.53 disc, −2.62 valid) | the R292 variant is one of 8 looks; no forward read yet |
| M440 (UNTESTED) | BTC reversal into 08:00 and burst fade; state = expiring ATM OI over total OI (methods.csv:346) | 07:00-10:00 UTC, daily expiries | Deribit chain, forward recording from 2026-10-29 | none; the note bars OI-as-gamma | not inferred | expiring OI ÷ total OI | forward only | no test | every expiry day (R296 used Fridays only) |
| M235 / M237 (BLOCKED) | QQQ / SPX GEX-level setups (methods.csv:299, 301) | intraday | none | vendor GEX, unspecified | unspecified | unspecified | none | no test: narrated setups, no rules or costs | everything |

## 2. GEX variants no lab test has tried, ranked by how much each could change the verdict

Each line is inference, not a lab result.

1. **Normalize by the window where the hedge must trade, not by daily ADV.** R292 normalizes by daily volume
   (PREREG:98-99), and its verdict rests on "The hedge is a rounding error next to perp volume" (FINDINGS:55). The
   lab's own Fermi rule asks for "the liquidity in the window where it must trade" (CLAUDE.md:54). Inference: R292's
   median net GEX of −$20.1M per 1% against 0.13% of ADV implies ADV near $15.5B a day (FINDINGS:49-52). That makes
   an average hour about $645M, so the same hedge is about 3% of an hour, and about 6% against the median-hour
   figure of $330M in methods.csv:280. The gap is about 24×, and the verdict could move.
2. **Hedge venue.** R292, R295, R296 and R538 all read the Binance perp (PREREG:76, charm PREREG:178 "Dealers may not
   hedge on Binance."). If hedging runs on Deribit's own perp or futures, the price impact shows on Deribit, and
   the Binance tests miss it. Untested.
3. **Sub-daily horizons (5-60 min).** Gamma hedging is continuous (R292 PREREG:169 "The daily UTC close is a
   convention"). R292 used daily targets and R295 and R538 used hourly ones. No gamma test used 5-60 minute returns.
4. **Change in GEX (dGEX), not its level.** Every test used the level. The hedge flow is ∂exposure/∂t times the move,
   so a level can be near zero while the flow is large. No lab test used the change.
5. **Square-root impact instead of a linear share.** The lab already holds the law: "The square-root impact law
   (impact ≈ σ_window × √(Q/V)" (reflection:89). Inference: at a share of 0.13%, √ gives impact about 28 times the
   linear reading (1/√0.0013). Under an assumed daily σ of 2-3%, that is several bp, not nothing. No crypto gamma test
   used it.
6. **Distance from the zero-gamma (flip) level.** Not tested. R292 used the sign of total GEX at the close, a crude
   proxy for which side of the flip the spot sits on. Inference: the flip distance is nonlinear in spot, and the
   sign can change with price even when the total is far from zero.
7. **Sticky-strike vs sticky-delta IV.** GEX used each option's last traded IV (R292 PREREG:86-88; R538 PREREG:32-33).
   A moving surface changes gamma near spot and near expiry. R538 names this as a limit (FINDINGS "What could
   invalidate it", item 3). Untested.
8. **Gamma profile by strike (local gamma near spot).** Only R296 reduced to strikes within 2% (PREREG:93), and it used
   taker position, not gamma. Total-GEX tests (R292, R538) cannot see where the gamma sits.
9. **Open-interest GEX (the dashboards' convention).** R292 explicitly does not test it (FINDINGS:100-101). The
   chain recorder holds it only from 2026-10-21, and M440 notes that history cannot be rebuilt (methods.csv:346).
10. **0DTE and daily-expiry gamma.** R296 tested Fridays, and R292 ran a variant without expiries under 24 h
    (PREREG:144-145), the opposite of the question. M440 is untested.
11. **Block-side identity and customer proxies.** Every test takes Deribit's side as the dealer's position or
    excludes blocks. A desk-signed block variant (Paradigm, which the task names) and a size-based customer proxy
    were never run. The files read do not name Paradigm.
12. **Equity underlyings with gamma-weighted flow.** R416 used a vendor GEX on crypto, and R528 used ES with no gamma.
    The reflection measured TSLA gross gamma at about 18% of daily volume (reflection:110), but the dealer sign is
    open. No equity test took dealer flow from option trades.
13. **Nonlinear, banded re-hedging.** Every test is linear in GEX. A dealer who re-hedges only beyond a band is
    nonlinear, and it can explain a null under a linear test.

## 3. Inconsistencies found

- **Denominator mix in the reflection.** The Fermi row at reflection:74 pairs "$633M" gross gamma with "BTC perp
  daily volume (about $330M per median hour)" and reads "gross about 8%". With the ADV implied by R292 (about
  $15.5B a day), gross is about 4%. The 8% uses roughly $7.9B a day, which is 24 times the median hour, not the
  ADV.
- **M308 spec versus the test.** methods.csv:280 specifies "1-4 h return autocorrelation". R292 tested only the
  24-hour, day-level ac (PREREG:105-106). The 1-4 h version and the regime switch were never tested, yet the row
  reads TESTED.
- **M313 coverage.** The row is TESTED (methods.csv:285), but "unusual hours only" and the platform's own read were
  not among R295's 15 trials (FINDINGS:100-102).
- **A cited page is missing.** The current kappa FINDINGS cites `docs/methods/gex.md` for the rungs not climbed. That
  file does not exist in the repo at the time of this audit, so I could not check it against this list.

## 4. Not checked

- The R416 and R528 FINDINGS were read in full only to the points cited. The remaining R528 by-year table was not
  checked.
- The kappa T1m and verdict arithmetic was read from the file, not recomputed.
- No journal folder was opened, and no recursive search over experiments/ was run.
