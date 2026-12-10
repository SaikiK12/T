# FINDINGS: pendle_exit2_v1 (R554). OPEN, R551 unchanged: the DEX source priced 7 of the 29 exits; reading 2 moves from +0.84 to −0.12 bp a day, and three single-pool quotes cause all of the drop

Frozen at `a5f7ea7` (PREREG sha256 8bbd530b…). Run once on 2026-12-09 (`results/.read_started`, exit 0). The
run finished before the account's usage limit stopped this session at 22:52 UTC, so it was not interrupted and not
restarted. Every number below comes from `results/summary.json`, `results/by_year.csv`, `results/exit2.csv` and
`results/calibration.csv`, or is recomputed from them with R549's `position` and `y_bp`. Three sensitivities were
computed after the run and are labelled as such. Archive: `results/raw.tar.gz` (sha256 cc2aaed2…, 2,543 cached
responses). Log: `results/run.log`.

## Numbers (1x, the decision cost)
| Quantity | R551 | R554 (with the second price) | Source |
|---|---|---|---|
| Verdict (R549's frozen truth table) | OPEN | **OPEN** (`verdict_rule` OPEN, no gate fired) | summary.json |
| Reading 2 (bp/day) | +0.84 | **−0.12**; bootstrap by issuer 90% −2.80 to +1.80 | `y_book_1x.v2`, `boot_v2` |
| Null q05 on reading 2 (CLOSED needs less) | −1.65 | −1.59 | `null_low_v2` |
| Reading 1 (bp/day) | −14.36 | −11.63 | `y_book_1x.v1` |
| Null q95 on reading 1 (PROMISING needs more) | 2.755 | 2.755, the promise | `threshold_v1` |
| Promised (bp/day) | 2.76 | 2.76 | `y_promised_1x` |
| Unpriced exits | 29 | **22** (7 priced by the DEX quote) | `exit2` |
| Of R551's 11 par defaults, priced now | n/a | 1 (USDaf) | `exit2` |
| Cost 2x / 3x, reading 2 | +0.32 / −0.20 | −0.64 / −1.15 | `y_book_by_cost` |
| Cost 2x / 3x, reading 1 | −14.80 / −15.24 | −12.09 / −12.54 | `y_book_by_cost` |
| Entered on the filter (143) / by the flag bound (60), reading 2 | +2.03 / −2.55 | +1.38 / −4.40 | `y_filter_v2`, `y_flag_bound_v2` |
| Median quoted pool instead of the best (sensitivity) | n/a | −0.62 | `y_median_pool_v2` |
| Calibration: priced book exits quoted / median abs. miss / share within 1% | n/a | 100 of 174 / 0.10% / 86% | `exit2` |

## By expiry year (reading 2 with the second price)
| Expiry year | Book positions | Capital-days (R551) | Reading 1 | Reading 2 (R551) | Reading 2 (R554) | Promised | Contribution to the total, bp × capital-days |
|---|---|---|---|---|---|---|---|
| 2024 | 20 | 2,111 | −3.46 | +5.91 | **+1.68** | 6.00 | +3,544 |
| 2025 | 114 | 10,918 | −12.10 | −0.98 | **−1.87** | 2.42 | −20,432 |
| 2026 | 69 | 6,467 | −13.51 | +2.25 | **+2.24** | 2.26 | +14,463 |
| **All** | **203** | **19,497** | **−11.63** | **+0.84** | **−0.12** | **2.76** | −2,425 |

- 2026 alone carries the positive side and 2025 the negative. The total's sign is the difference of two large
  contributions of opposite sign, so no single year "carries" a positive result. The negative total is the 2025
  failure wave plus the new 2024-2025 quotes below.
- 2024 drops from +5.91 to +1.68 on one position, fUSDC (below).

## The yield, per day
- **Reading 2 with the second price: −0.12 bp a day, −0.02 € a day on 2,000 €.** Beside it:
  - the bar, 1.52 bp;
  - USD T-bill cash, 1.13 bp (0.23 €);
  - Livret A, 0.47 bp (0.09 €).
- The 90% bootstrap band (−2.80 to +1.80) holds zero and both cash lines. The point is below all three lines.
- **Window:** entirely in sample (2024-2026 expiries, seen data). There are no daily marks: each position is held to
  expiry, so there is no share of positive days and no worst month.

## The seven new prices (`results/exit2.csv`)
| Asset | Expiry | Entry | Best quote (USD/token) | Pools listed / quoted | Best pool | V / A₀ (R551 reading 2 → R554) | Change to reading 2, bp/day |
|---|---|---|---|---|---|---|---|
| fUSDC (Fluid) | 2024-12-26 | flag bound | 0.00257 | 8 / 1 | uniswap_v3, to `0x96f6ef…` | 1.000 → **0.118** | **−0.458** |
| sUSDe (Bera Concrete, ctsUSDe) | 2025-04-10 | filter | 0.598 | 2 / 1 | uniswap_v3, to USDC | 1.000 → **0.512** | **−0.262** |
| USDe (Bera Concrete, ctUSDe) | 2025-04-10 | filter | 0.598 | 4 / 1 | uniswap_v3, to USDC | 0.999 → **0.598** | **−0.217** |
| USDaf (Asymmetry) | 2025-11-13 | flag bound | 0.962 | 3 / 3 | curve, to USDT | 1.000 (par default) → 0.962 | −0.020 |
| slvlUSD (Level) | 2026-03-26 | flag bound | 1.137 | 7 / 1 | curve | 0.998 → 0.990 | −0.004 |
| syrupUSDC (Maple) | 2025-04-24 | filter | 1.095 | 20 / 1 | uniswap_v3, to USDC | 1.000 → 0.999 | −0.001 |
| DUSD (Makina) | 2025-12-18 | flag bound | 1.008 | 14 / 1 | curve, to USDC | 1.000 → 0.999 | −0.001 |

- **Three quotes cause the whole drop** (−0.94 of the −0.96): fUSDC, ctsUSDe and ctUSDe. On each, **one pool
  out of the listed ones gave a quote**, and it reads 12% to 60% of the accounting value.
- These may be real (Concrete's Berachain vaults were locked deposits; a thin exit market is what a holder of the
  token had). They may also be what the calibration shows on 2 of the 95 healthy priced exits (below): a thin pool
  where $1,000 moves the price to near zero. A $1,000 quote cannot tell the two apart.
- **USDaf**, one of R551's 11 par defaults: the best of three quotes is 0.962. The median quote is 0.012, so
  the three Curve pools disagree widely.
- fUSDC's unit was chosen by the index alone (R551). Its anchor (best quote / accounting price) is 0.118, inside the
  frozen [0.1, 10], so it counts. At 0.09 it would have read "unit unresolved".

## Calibration (the same quote on R551's priced exits; `results/calibration.csv`)
- 100 of the 174 priced book exits got a quote. The median miss against DefiLlama is −0.05%, the median absolute
  miss 0.10%, and 86% are within 1%. The gate (median above 2%) did not fire.
- **5 of the 100 miss by more than 5%, all downward:**
  - three are R551's priced failures, where both sources read a loss: sdeUSD ×2 (DefiLlama 0.0020, DEX 0.00001) and
    YU (0.297, 0.104);
  - **two are DEX quotes near zero where DefiLlama read near par:** Silo's scrvUSD-CRV (2024-06-27,
    DefiLlama 1.089, DEX 0.002; a normal exit in R551) and YieldFi's yUSD (2025-11-27, 0.984, 0.0008; R551 reads
    E 0.867 there, a partial loss, not a total one).
- **So the DEX source reads a near-total loss that DefiLlama does not see on 2 of the 97 non-failed exits it quoted**
  (2%), where only one thin pool is quotable. The three single-pool losses above are 3 of 7 new prices, far above that rate. The source favours a
  loss, and the median gate cannot see this (PREREG blind zone).

## The 22 still unpriced
- **16 "no quoted pool":** the token has pools, but none of a quoted type gave a priced quote.
  - The census of the 29's listed pools: 174 Uniswap v4, 13 Curve, 8 Uniswap v3, 4 Ekubo, 4 Balancer v3, 3 Fluid,
    3 DODO, 2 Balancer v2, 1 Uniswap v2, 1 PancakeSwap.
  - Uniswap v4 is where these tokens trade (1,503 of the 2,381 pools listed over the whole book), and v4 is not quoted
    (blind zone).
- **3 "no pool listed":** sUSDaf, wstUSDN, eACRED.
- **3 "pool list did not answer":** atvUSDC, USDe (2026-09-24) and USDG. GeckoTerminal answered 404, which passes as
  "not listed" by rule, and a 404 is not cached.
- **10 of R551's 11 par defaults are still at par** in reading 2′: sUSDa, ysyBOLD, slpUSDC, sUSDaf, wstUSDN, USD3
  (2026-01-29), loAZND, sNUSD (2026-09-24), USDe (2026-09-24) and USDG.

## What the verdict means
- **OPEN by R549's frozen truth table** (R551's own rule, called unchanged):
  - reading 2′ (−0.12) is not below its null's q05 (−1.59);
  - reading 1′ (−11.63) is not above its q95 (2.755).
- **R551 stays OPEN.** The decisive observation R551 named resolved 7 of 29 exits, not the 29.
- **The reading moved down, not toward a pass.**
  - Point estimate: from 0.84 (30% of the promise) to −0.12, below cash and the bar.
  - The band (−2.80 to +1.80) still holds both.
  - It took 6 severe losses at E 0.1 to close in the power simulation. This round found three partial ones, on
    single thin pools.
- **Sensitivity (computed after the run, not deciding):** keeping R551's values for the three single-pool quotes,
  reading 2′ is +0.81 and the verdict OPEN. So all of R554's change is three quotes that the calibration says
  the source can produce falsely.
- **No forward lane is earned.** PROMISING was out of reach (PREREG), and nothing moved toward it.

## What could invalidate this reading
1. **The three single-pool quotes.** The source reads false total losses on 2% of healthy exits. Three of seven
   here could be that, or real illiquidity at maturity. A second quote (Uniswap v4 pools, or the issuer's own
   redemption) would decide each.
2. **Best-of-pools was meant as the generous choice**, yet it still gave these three. The median-pool sensitivity is
   −0.62.
3. **Uniswap v4 is unquoted**, and it is where most of these tokens trade: 16 exits stay unpriced for that reason
   alone. A v4 quote (PoolKey from the pool id, V4Quoter) is the next rung.
4. **The token out is priced by DefiLlama** (USDC, USDT, `0x96f6ef…` for fUSDC). fUSDC's token out was not
   identified by name in this run.
5. **10 par defaults remain:** reading 2′ is still high on the tokens most likely to have failed.
6. **Seen data, one window,** everything under R551's and R549's "What could invalidate it".

## Forecasts (`registry/forecasts.csv`)
- F145, P(CLOSED) = 0.12: resolved 0 (F147).
- F146, P(at least 15 of 29 priced) = 0.45: resolved 0, 7 priced (F148).

## Files
- `PREREG.md` (frozen), `scripts/run_pendle_exit2.py`, `tests/test_run_pendle_exit2.py` (18 tests).
- `results/summary.json`, `results/exit2.csv`, `results/calibration.csv`, `results/by_year.csv`, `results/run.log`,
  `results/raw.tar.gz` (`results/raw/` is ignored by git).
- Critics: `docs/reviews/room_20261210/critic_r554_draft.md` (before the freeze) and `critic_r554_findings.md`
  (after the run).
