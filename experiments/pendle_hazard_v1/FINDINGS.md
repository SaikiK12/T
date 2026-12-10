# FINDINGS: pendle_hazard_v1 (R556). The tokens Pendle's stablecoin PTs pay in failed at 12.3% per coin-year

**Status:** run once on 2026-12-10 from the frozen PREREG (sha256 57965572…) and the hashed probe (85fa3620…). A
measurement (gate 0): no money verdict was set. Every number in sections 1-4 comes from `results/summary.json`,
`results/by_year.csv` and `results/tokens.csv`. Rows marked "post hoc" come from `posthoc/posthoc_20261210.py`
(output beside it), written after the run; they are descriptive. A Haiku critic read the PREREG and runner before the
freeze (`docs/reviews/room_20261210/critic_r556_prereg.md`, 1 blocking item answered) and another read this page
(`docs/reviews/room_20261210/critic_r556_findings.md`).

## 1. By year (population E, the yield tokens, peak reference, main reading; quoted coin-years)
| Year | Coin-years | Failures | Rate | Tokens that failed (day) |
|---|---|---|---|---|
| 2023 | 0.71 | 0 | 0% | |
| 2024 | 5.99 | 1 | 16.7% | eUSD (Lybra, 01-17) |
| 2025 | 33.20 | 6 | 18.1% | sUSDaf (08-04), xUSD (11-04), sdeUSD (11-07), YU (11-18), yUSD (11-20), vyUSD (11-20) |
| 2026 (to 11-30) | 49.57 | 4 | 8.1% | USR (03-23), msUSD (06-21), wstUSR (07-30), GHOUSR-gauge (07-30) |
| **All** | **89.5** | **11** | **12.3%** | |

- 2025 holds 6 of 11 failures, 5 of them in the November 2025 wave. 2026 holds 55% of the coin-years.
- **The four 2026 failures all came after the token's last universe market expired** (post hoc: USR's last expiry
  2025-12-04, wstUSR 2026-06-25, GHOUSR-gauge 2025-09-25, msUSD 2026-04-09). A PT holder of these markets, redeeming
  at expiry, bore none of them. The live cell (section 3) counts only exposure up to expiry.

## 2. Coverage, before any rate
| Item | E (yield tokens) | A (accounting assets) |
|---|---|---|
| Distinct tokens in R551's universe (349 markets) | 146 | 66 |
| With any DefiLlama price | 124 | 57 |
| Judged (measured, peak reference) | 122 | 55 |
| Unjudged: no price / one quote / constant | 22 / 2 / 0 | 9 / 1 / 1 |
| Not dollar-scaled at entry (left out of par only) | 3 (fUSDC, atvUSDC ×2) | 3 (deUSD, atv111, USP) |

- **Unjudged E tokens** (`summary.json` coverage): eACRED ×2, ctDefiUSDT, sUSDa, ctStablefrxUSD, ctStableUSDT ×2,
  mROX, atvUSDC, a token named USDe at `0x98e5…` (not Ethena's main USDe address), mixUSDC, eEARN, ROY-JT/ST-apyUSD,
  csUSDL, slpUSDC, yvBal-GHO-USDf, Mock-USDG, coreUSDC, eTHIRD, TermMax-USDC-Vault-V2, sThUSD; one quote: wstUSDN,
  loAZND. Most are vault and curator wrappers. R551 left 29 exits unpriced; these are largely the same tokens, so the
  rate cannot see their failures, if any.
- **The four issuers that cost R551 money are all inside population E, priced, judged and failing:** xUSD
  (2025-11-04), sdeUSD (2025-11-07), YU (2025-11-18), yUSD and vyUSD (2025-11-20). In population A only YU and sdeUSD
  appear; xUSD, yUSD and vyUSD have USDC as their accounting asset. deUSD (A only) has a constant DefiLlama series
  and is unmeasured.

## 3. Rates per coin-year
Intervals: exact Poisson 95%, bootstrap over tokens 95%, bootstrap over issuers 95%. Word: the point against the h*
band (2.56-14.45%).

| Population, reference, reading | Tokens entered | Failures | Coin-years | Rate | Poisson | Token boot | Issuer boot | Word |
|---|---|---|---|---|---|---|---|---|
| **E, peak, main (primary)** | 146 | 11 | 89.5 | **12.3%** | 6.1-22.0% | 5.6-20.9% | 4.7-23.4% | inside |
| E, peak, carry | 146 | 13 | 106.2 | 12.2% | 6.5-20.9% | 6.0-19.9% | 5.1-22.7% | inside |
| E, par, main | 143 | 8 | 89.8 | 8.9% | 3.8-17.6% | 3.3-15.9% | 2.9-18.1% | inside |
| E, par, carry | 143 | 10 | 106.2 | 9.4% | 4.5-17.3% | 4.1-15.9% | 3.3-18.3% | inside |
| **E, live, main** | 146 | 7 | 46.8 | **15.0%** | 6.0-30.8% | 4.7-27.8% | 4.4-31.4% | above |
| E, live, carry | 146 | 7 | 57.2 | 12.2% | 4.9-25.2% | 3.8-22.6% | 3.6-25.5% | inside |
| A, peak, main | 66 | 6 | 58.0 | 10.3% | 3.8-22.5% | 3.1-20.7% | 2.9-22.3% | inside |
| A, peak, carry | 66 | 7 | 61.9 | 11.3% | 4.5-23.3% | 3.9-21.4% | 3.8-23.2% | inside |
| A, par, main | 63 | 6 | 57.5 | 10.4% | 3.8-22.7% | 3.2-20.7% | 3.1-22.4% | inside |
| A, par, carry | 63 | 7 | 61.1 | 11.5% | 4.6-23.6% | 4.2-21.6% | 4.0-23.4% | inside |
| A, live, main | 66 | 4 | 37.1 | 10.8% | 2.9-27.6% | 2.3-23.8% | 2.2-24.9% | inside |
| A, live, carry | 66 | 4 | 39.7 | 10.1% | 2.7-25.8% | 2.2-22.0% | 2.1-23.0% | inside |

- **Against R550:** the primary 12.3% is 4.6 times R550's book class (2.69%) and just below R550's all dollar coins
  (12.6%). Its Poisson interval's lower end, 6.1%, is above 2.69%.
- **Peak against par on E:** the peak reference adds three failures par cannot see, all yield-bearing tokens that fell
  10% from their own level while staying above $0.90: yUSD (1.135 to 0.983), vyUSD (1.050 to 0.907) and sUSDaf (post
  hoc). R551's two YieldFi exits read 0.87 of entry, so the peak rule matches their realized loss.
- **Live (the exposure a PT holder bore, E):** 7 failures in 46.8 coin-years, 15.0%, all of them before the token's
  last expiry: eUSD, sUSDaf and the five November 2025 failures.
- **Carry-only failures:** lvlUSD (2026-07-05, one print at 0.8988 after a gap, back to 0.999 within 30 days, 59 of
  60 later days at or above 0.90 of peak; post hoc: a false alarm of the carry reading) and msY (2026-07-30, Main
  Street, 0.33; real, msUSD's sibling).

## 4. Translation to a PT book (outside the measurement; h × L / 365 × 10⁴ bp a day)
| Rate | L 0.5 | L 0.75 | L 0.97 |
|---|---|---|---|
| E primary 12.3% | 1.68 | 2.53 | 3.27 |
| E live 15.0% | 2.05 | 3.07 | 3.97 |
| R550 book class 2.69% (for reference) | 0.37 | 0.55 | 0.72 |

- R551's realized loss on reading 2 was 2.23 bp a day (`experiments/pendle_pt_fix_v1/FINDINGS.md`). The primary
  rate predicts 1.68-3.27, which contains it. R550's book class predicted 0.37-0.72, which does not.
- Against R551's promise (2.76 bp a day), a loss of 2.5-3.1 bp a day at L 0.75 leaves 0 to 0.3: under the 1.52 bar.
  This is a translation, not a test: equal weight per token, capital-days not weighted, and the same November 2025
  wave is in both R551's book and this rate.

## 5. Forecasts
| Id | Event | p | Outcome |
|---|---|---|---|
| F150 | The rate on Pendle's own underlyings is above 2.69% | 0.7 | yes (12.3%) |
| F156 | Primary above 2.69% | 0.75 | yes |
| F157 | Primary inside the h* band | 0.7 | yes (12.3% in 2.56-14.45%) |

## What could invalidate it
1. **Seen data.** R551's six losses were known before the freeze, and five of the eleven failures are those tokens.
   Without them, the primary is 6 / 89.5 = 6.7% (post hoc arithmetic), still above 2.69%.
2. **sUSDaf is a single-print failure** (post hoc). Its last quote, 1.0797 on 2025-08-04, is 0.861 of a peak near
   1.254 set by the 7-day median, and it has no later quote: R550's quote-stop exception made it a failure. The
   peak may be a held high print (the critic's item 3). Without it, the primary is 10 / 89.5 = 11.2%.
3. **Unpriced tokens.** 22 E tokens have no DefiLlama price, mostly vault wrappers; their failures are invisible.
4. **Coin-years are few.** 89.5 for 146 tokens: exposure starts at listing (2023 on) and counts quoted days only.
   The intervals span 5-23%.
5. **One wave.** Five of eleven failures are in November 2025. The bootstraps assume independent tokens or issuers.
6. **Population.** R551's universe only: matured Ethereum markets to 2026-11-26. Tokens only in later markets and
   other chains are out.
7. **Post-expiry failures.** Four 2026 failures happened after the token's markets expired. They are a hazard of the
   token, not of a PT held to expiry; the live cell excludes them.

## Weakest link
Eleven failures, five of them the November 2025 wave already in R551, on 89.5 coin-years. The rate says the tokens a
Pendle stablecoin book buys fail about as often as DefiLlama's dollar coins at large (12.6%), not like R550's book
class (2.7%). It does not say how often the next ones will.

## Files
`results/summary.json`, `results/by_year.csv`, `results/tokens.csv`, `results/probe.tar.gz` (the hashed probe),
`posthoc/posthoc_20261210.py` and `.txt`.
