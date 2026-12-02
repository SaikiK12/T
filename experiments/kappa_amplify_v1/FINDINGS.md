# FINDINGS: kappa_amplify_v1 (R538). Dealer gamma from Deribit taker flow does not amplify the impact of order flow in BTC or ETH; the feedback model is rejected at its own size, and the GEX × net-premium mix is NULL

**Verdicts** (frozen rule, `PREREG.md`, "Decision"):

| Trial | Verdict |
|---|---|
| T1 | NULL |
| T2 | NULL |
| T3 | NULL |
| T1m | **REJECTED** |

- **The run.** One run on 2026-12-02 at about 08:10 UTC, from PREREG `a9c68e04`. The freeze was pushed in
  `f5624183` before the run. All 122 inputs matched (`run.log:1`).
- **The tests.** 7 unit tests passed before the freeze.
- **No P&L.** This is a mechanism test.
- **A reporting bug, corrected after the run.** The frozen `by_year()` listed only 2024 and 2026, because it took the
  years of each frame's first and last row. `by_year_fix.py` recomputes every year with the frozen functions,
  unchanged (`by_year_fix.log`, `results/by_year_T1.csv`). The bug touches no verdict.

## Numbers (validation 2024-01-01..2026-09-30; `run.log`, `results/summary.json`)
| Trial | Pooled coef (t) | BTC coef (t) | ETH coef (t) | Hours | Verdict |
|---|---|---|---|---|---|
| T1, perp flow × dealer short gamma | −75.3 (−1.56) | −54.7 (−1.11) | −391.0 (−1.76) | 48,188 | NULL |
| T2, option hedge flow × gamma | −2.3 (−0.01) | +685.9 (+1.98) | −11,781 (−5.13) | 48,188 | NULL (the coins disagree) |
| T3, the mix, next hour | +18.1 (+0.05) | +72.6 (+0.18) | −912.3 (−0.45) | 48,184 | NULL |

**T1m, observed slope / the model's slope at s = 1** (95% interval):

| Coin | Model slope at s = 1 | Ratio | Rule |
|---|---|---|---|
| BTC | 951.9 | −0.057 [−0.159, +0.044] | upper end < 0.3 |
| ETH | 2,305.0 | −0.170 [−0.358, +0.019] | upper end < 0.3 |

Both are REJECTED.

**Reported variants (decide nothing):**

| Variant | T1 pooled t (BTC, ETH) | T2 pooled t (BTC, ETH) | T3 pooled t |
|---|---|---|---|
| G without block trades | **−2.91** (BTC −225, t −2.00; ETH −1,139, t −3.11) | −1.68 (BTC t −0.23; ETH t −2.79) | −0.09 |
| G without options under 24 h | −0.81 | +0.19 (BTC t +2.98; ETH t −4.76) | −1.04 |

**T1 by year** (`by_year_fix.log`):

| Year | All positions: pooled coef (t) | BTC / ETH t | No blocks: pooled coef (t) |
|---|---|---|---|
| 2024 | +73.4 (+0.36) | +0.26 / +0.28 | +9.2 (+0.02) |
| 2025 | +6.5 (+0.09) | −0.03 / +0.64 | −134.4 (−0.91) |
| 2026 (to 09-30) | −119.3 (−1.89) | −1.17 / −4.55 | −566.2 (−3.49) |

- **The best year's share.** The pooled sign is negative only because of 2026: 2024 and 2025 are both positive and
  near zero. 2026 carries the whole negative lean.

## What it says (my reading; only the verdict lines are decided)
- **The amplification law does not hold at the size the model gives it.**
  - The model makes the price impact of flow about 9-12% larger at the median κ, at s = 1. At s = 0.3 the
    prediction is 30% of the slope in the table.
  - The observed slope is −6% (BTC) and −17% (ETH) of the s = 1 prediction. Its upper ends are +4% and +2%.
  - For the model to fit at the upper ends, s would have to be at most 0.044 (BTC) and 0.019 (ETH). That means
    Binance's hourly flow coefficient would be about 23 and 50 times the market's per-dollar impact. The lab has no
    measure of s, so I do not call that implausible. The alternative is that the hedgers' gamma is a small fraction
    of what the taker-signed positions say.
- **The size prediction fails as a whole, and the test does not say which input fails.** The candidates:
  - s is far below 0.3;
  - the makers are not the hedgers;
  - the hedgers do not re-hedge on the perp within the hour;
  - their gamma is a small share of the measured gamma;
  - the liquidity control L absorbs part of the feedback (item 5 below).
- **The owner's mix is NULL.** The dealers' hedge of the option trades (the net premium in delta units) does not
  move the price more when dealers are short gamma (T2). It does not predict the next hour either (T3).
  - BTC and ETH disagree on T2 (+1.98 against −5.13). I have no mechanism for that difference and do not read it.
- **A post-hoc variant, one of four reported, leans the other way from the theory.**
  - With positions from screen trades only (no blocks), the impact of flow is lower when "dealers" are short gamma:
    pooled t −2.91, both coins negative.
  - Had it been the decider, it would clear the frozen DAMPS bar. It was not; it is a variant read after the fact.
  - In validation it rests on 2026 (t −3.49; 2024 +0.02, 2025 −0.91).
  - In discovery (2023) the same variant read pooled t −1.87: ETH −2.12, BTC +0.62.
  - It has the same sign as R292's discovery, which did not hold in R292's validation, and as M316's post-hoc
    reading.
  - If it were real, the screen makers' measured "short gamma" would mark a damped market. That is the opposite of
    the folklore.
  - It is a variant, read after the fact, and it is not a result. It goes to the register with its test: a forward
    read on hours after 2026-10-01 that no round has used. Binance klines from October 2026 are needed first.
- **GEX for crypto, three cheap versions now** (each on one rung of the method's ladder: hourly or daily horizon,
  Binance λ, Black-Scholes gamma at the last IV, makers read as dealers; the rungs not climbed are in
  `docs/methods/gex.md`, owner's remark of 2026-12-02):
  - alone (R292): NULL;
  - with the net premium (R295 alone, R538 mixed): NULL;
  - as a multiplier of flow (R538 T1m): rejected at its own size.
  - A trading rule built on Deribit GEX would rest on a mechanism that this data does not show at the hourly
    horizon.

## Forecasts (`registry/forecasts.csv`)
| Forecast | Event | P | Outcome |
|---|---|---|---|
| F063 | T1 AMPLIFIES | 0.04 | 0 |
| F064 | T1m REJECTED | 0.50 | 1 |
| F065 | T2 or T3 in the model's sign | 0.05 | 0 |

## What could invalidate it
1. **Binance's λ as the market's.** T1m assumes s ≥ 0.3. The model's size would fall into the interval only if
   Binance's hourly flow coefficient were about 23 (BTC) and 50 (ETH) times the market's per-dollar impact. The lab
   has no measure of s.
2. **Positions from 2022-01.** The first flow row of any option expiring after 2022 is on 2022-03-24 (room audit,
   section 4), so options alive in 2024-26 first traded after the held files begin. Flow rows are trades, not
   listings. Taker signs on block trades may still be wrong. The no-blocks variant is the check, and it is more
   negative than the main reading (t −2.91 against −1.56).
3. **Black-Scholes gamma at the last IV.** A sticky-strike surface would shift G near expiry. Without options under
   24 h, T1 weakens to t −0.81, so the near-expiry hours carry part of the negative lean.
4. **One horizon.** Hedging inside the hour and next-hour continuation were tested. Hedging over days (R292's
   horizon) and minutes was not, in this round.
5. **The liquidity control L** (past λ × volume) is strong (t 17-27 in T1). If it absorbs part of the feedback, T1
   is biased toward zero. T1m's interval would still have to reach 30% of the model.

## Trials
- 4 (gate 0). Program trials are counted by `registry.program_trials()` from this row.

## Corrections after the critic (`docs/reviews/room_20261202/critic_r538.md`)
I checked all fifteen items against the files and accepted them. Ten ran toward a cleaner story.

| # | Finding | Change |
|---|---|---|
| 1 | "Under about 4%" understated the ETH bound | s ≤ 0.044 (BTC) and ≤ 0.019 (ETH) |
| 2 | "Not plausible" was unsourced; the lab has no measure of s | Withdrawn |
| 3 | "More than three times" was wrong | About 23 (BTC) and 50 (ETH) times |
| 4 | "One input is wrong… it is absent" overclaimed | The size prediction fails as a whole; the candidates are listed, with L |
| 5 | The PREREG and the page said "ETH already rejects in discovery"; the discovery verdict was MIXED | ETH alone met the per-coin bound. The PREREG is frozen; the page is corrected |
| 6 | The 2023 no-blocks reading (t −1.87; BTC +0.62, ETH −2.12) was omitted | Added |
| 7 | R292's discovery sign is cited, but it failed in R292's validation | Stated |
| 8 | "The lead that remains" read a post-hoc variant as a near-result | Reworded: a variant, one of four, after the fact |
| 9 | "It leans the other way" pointed the wrong way | It is more negative than the main reading |
| 10 | The PREREG gives P(REJECTED) about 0.55 in the power section and F064 = 0.50 | Both stated; F064 stands as registered |
| 11 | The best year's share, required by the PREREG, was missing | Added: 2026 carries the whole negative lean |
| 12 | The page's "a hundred times larger than D" | About 21-26 times (2023 median \|f\| 0.038 against \|D\|/qv 0.0015-0.0018) |
| 13 | The page did not apply the 0.5% forced-flow stop to D (median 0.20%) | Stated: D alone is a stop at the median; the test went through on the multiplier |
| 14 | The page's "$300M (discovery log)" and its σ were unsourced | Sourced from the klines (2023 median $301.6M); σ = 0.5 stated; ETH clock flow added |
| 15 | The positions' completeness was stated more strongly than the audit | Reworded from audit section 4 |
