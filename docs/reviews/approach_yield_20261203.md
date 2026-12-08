# Approach page: an edge whose net per day stays above 1.5 bp live (2026-12-03, owner: "Okay bah go")

The bar (`docs/reviews/yields_20261203.md`): cash is 1.13 bp a day; the stake's break-even, venue failure counted, is
1.52 bp a day at 1x. Everything below is in bp of capital per day unless marked. Rewritten the same evening after its
critic (`docs/reviews/room_20261203/critic_approach_yield.md`, 24 rows, all applied) and after the measurement in §6.

## 0. What the lab already knows (searched before writing; each line checked on its page)
- **A1 fades as a trend:** −0.88 bp a day per month at 3x (SE 0.19), from 14.0 in January 2026 to 1.8 in October and
  −1.3 in November 1-15 (`docs/reviews/yields_20261203.md`).
- **The book follows same-month dispersion** (correlation 0.91), but last month's predicts this month's at only 0.27
  (`docs/reviews/reflection_20261125_decay.md`, §4.2). Timing by a switch on that state loses; a continuous tilt would
  need about 9 years of forward data (`docs/reviews/room_20261125/framework.md:13-14`). So regime timing is not new
  and not cheap.
- **Lighter's carry sets shrink from 2025 to 2026:** 0.73-1.70 bp a day at 1x over 2025-26 (`experiments/xfund_lt_v1/FINDINGS.md:27-34`,
  6.20 to 2.65%/yr), 0.38-1.45 in 2026 alone. This is Lighter's sets only: R541's re-choice rose from +8.5%/yr in
  2025 to +18.0 in 2026 at 2x (`docs/reviews/yields_20261203.md:28`).
- **The listing phase paid +15.9%/yr at 1x on the capital in use** over 2023-06..2026-09 on Binance + Hyperliquid,
  then dried up (R516, `experiments/xfund_listing_v1/FINDINGS.md:25`). Its FINDINGS named Kraken, a late lister, as
  the next route. Counted today from `data/kraken_hist/contracts.csv` against the first Hyperliquid funding date per
  base name: 25 Kraken listings with Hyperliquid 30 or more days ahead in 2024 and 6 in 2025. **2026 is not testable
  this way:** 36 of Kraken's 40 listings in 2026 are tokenized stocks, indices and commodities (TSLAX, NVDAX, XAU,
  WTIOIL, US100…), and only one of the 40 has a Hyperliquid funding file (PONS, 25 days ahead). Kraken's crypto
  listing supply in 2026 is a handful.
- **Perp against spot on one venue** (rung a): its holdout earned +1.45% in total (R191, t 2.07, 25% invested).

## 1. The market's own carry, on the per-day scale
Short the Binance perp, long spot, always on (the trade every basis fund and Ethena runs). Funding alone, before
costs, from `data/fundingRate/*.parquet` (held to 2026-09-30), annualised as the sum of rates over the hours covered
(recomputed by the critic within 0.05%/yr):

| Year | BTC %/yr (bp a day) | Hours at the 0.01% floor | ETH %/yr (bp a day) | SOL %/yr (bp a day) |
|---|---|---|---|---|
| 2021 | 30.6 (8.39) | 43% | 37.5 (10.28) | 28.6 (7.83) |
| 2022 | 4.2 (1.14) | 31% | 0.8 (0.22) | −38.0 (−10.41) |
| 2023 | 7.9 (2.15) | 39% | 8.3 (2.26) | 1.3 (0.36) |
| 2024 | 11.9 (3.27) | 42% | 13.0 (3.55) | 13.6 (3.73) |
| 2025 | 5.1 (1.40) | 17% | 4.9 (1.35) | 0.4 (0.10) |
| 2026, Jan-Sep | **2.9 (0.80)** | **7%** | **1.9 (0.53)** | **−1.1 (−0.31)** |
| 2026, Q3 only | **6.5 (1.78)** | — | (1.34 bp) | — |

- **Over January-September 2026 the market's carry paid less than cash;** February-April were negative. **In Q3 it
  recovered:** BTC 6.66, 7.28 and 5.51%/yr in July, August and September, 1.78 bp a day for the quarter, above the
  bar before costs. Nothing after 09-30 is held.
- So A1's fade is not the market's fade: A1 fell from 7.9 bp a day in June to 3.1 in September while the market's
  BTC carry rose. Carry levels move with leverage demand (8-10 bp a day in 2021, 3-4 in 2024), but no leverage or
  open-interest series was read here, so that is a reading, not a measurement.

## 2. The mechanism of a per-day yield
net per day on capital = (harvest rate on the notional) × (notional per unit of capital) − (cost per day).
- **The harvest rate** comes from a payer. Candidate payers other than funding:
  1. **protocol issuance** (staking rewards, paid by dilution of non-stakers): hedged staking, an LST against a short
     perp. Not in the registry (searched "stak", "LST", "jito", "restak": only R487's ADL stress touches LSTs);
  2. **liquidity takers and liquidated traders** (market making, LP vaults): R522 was picked off at −27 bp a fill;
     HLP and LLP (R446, R447) and the hedged JLP and GM pools (R449) run forward;
  3. **hedgers' insurance demand** (volatility risk premium): R411 measured DVOL's premium (DATA_PASS); O7d's Sunday
     straddle was too expensive in 2026;
  4. **forced flows at a known time** (settlements, index rebalances, delistings): settle passes 43% of decided tests;
     the R355 settlement hop runs forward.
- **The notional per unit of capital** is where portfolio margin matters: in R445, holding the spot as the short's
  collateral (capital N × 1.1) earned +10.06%/yr against +7.38 at N × 1.5, a factor of 1.36
  (`experiments/hlspot_pm_v1/FINDINGS.md:16,19`).
- **The cost per day** is entry and exit spread over the hold. For an always-on hedge it is near zero; for a 20-day
  trade it is the round trip divided by 20.

## 3. Every lane on the per-day scale (the room's three extractions, verified where they decide)
Sources: `docs/reviews/room_20261203/yield_lanes_a.md` (carry), `yield_lanes_b.md` (yield products), `yield_lanes_c.md`
(non-carry passes). All vault rows are in sample, on gate-0 windows ending 2026-11-10; their forward windows run from
11-11 and are sealed.

| What, 2026 where available | Net bp a day | Window | Status | Source |
|---|---|---|---|---|
| LLP, Lighter's liquidity pool (deposit) | 2.96 (+10.80%/yr; excess t 3.27) | 2026-01..11-10 | gate 0; forward from 11-11 (R446). Worst day −6.73% (2025-03-03), max drawdown −9.11% | `experiments/dexvault_v1/FINDINGS.md:34-35,44-46` |
| HLP, Hyperliquid's vault (deposit) | 2.92 (+10.65%/yr; excess t 0.89, not significant); last 180 days 1.32, last 90 days 2.38 | 2026-01..11-10 | same (R446); its own FINDINGS: "most likely CONTINUE at 90 days and NULL at 180" | `experiments/dexvault_v1/FINDINGS.md:20-21,37-39` |
| LIT staked + LLP, LIT hedged with its perp | 2.75 at 1x, 2.68 at 3x (+10.04%/yr, excess t 3.94, max DD −0.35%) | 2026-01-15..11-10 | gate 0 CONTINUE; forward (R447) | `experiments/llpstake_v1/FINDINGS.md:16` |
| GM ETH-USDC hedged (GMX) | 1.97 (+7.17%/yr) | 2026 to 11-10 | forward (R449) | `experiments/jlphedge_v1/FINDINGS.md` by-year table |
| JLP hedged (Jupiter) | 1.53 (+5.58%/yr; 2024 +43.9, 2025 +16.2) | 2026 to 11-10 | forward (R449) | `experiments/jlphedge_v1/FINDINGS.md:7` |
| Kraken + Aster carry (R511), 3x, by month | Sep. 0.4 · Oct. 0.2 · Nov. 1-15 4.3 | 2025-12-31..2026-11-15 | gate 1 PASS on the whole window | `experiments/xfund_kaster_v1/results/daily.csv` |
| HYPE + BTC spot against perp on Hyperliquid (R445) | 1.14 (+4.15%/yr) | 2026 | forward | `experiments/hlspot_pm_v1/FINDINGS.md:36` |
| A1 Kraken + Hyperliquid, 3x | Oct. 1.8 · Nov. 1-15 −1.3 | 2026 | in sample | `docs/reviews/yields_20261203.md` |
| BTC cash-and-carry on Binance (funding only) | 0.80 Jan-Sep; 1.78 in Q3 | 2026 | market benchmark | §1 |
| Settlement hop, exit T+5 (R356) | 1.41 at 1x (t 4.08), 0.27 at 3x (t 1.44) | 2025-26 | gate 0 PARTIAL; PASS needs t ≥ 2.0 at 1x | `experiments/settlehop_exit_v1/FINDINGS.md:11,17` |

## 4. The vaults: be the house (the hypothesis before §6)
- **Who pays.** A counterparty pool (JLP, GMX's GM, Gains, Ostium) takes the other side of every trade; a
  market-making vault (HLP, LLP, dYdX's MegaVault) quotes the book and backstops liquidations. The payers are the
  traders who cross the spread and the ones liquidated. That traders lose on net to these pools is the pools'
  own claim; it is measured here only through the pools' returns.
- **Its risks.** A night when traders win together; an oracle or a thin market manipulated (HLP's JELLY, March 2025);
  a key or contract compromise that drains the pool; the venue failing.
- **The barrier:** none for a small depositor. The yield is open to anyone, so it is a premium for those risks.

## 5. What a better approach would have done first (the critic's §D, done in §6)
Before choosing "widen the vaults", test the two premises the choice rested on: that the vaults' payer does not move
with leverage demand, and that their bad nights differ. Both are measurable on held gate-0 outputs.

## 6. Measured tonight (post hoc on gate-0 outputs already read; no money decision rests on it)
Script: `docs/reviews/room_20261203/house_mix.py`, on `experiments/jlphedge_v1/results/gate0/daily.csv`
(J, G), `experiments/dexvault_v1/results/gate0/llp_periods.csv` (LLP, daily) and `hlp_periods.csv` (HLP, fortnights
dated by their end, spread evenly over the days before the end point, so a return lands up to 14 days before the
point that realised it; R446 books it on the end day), and Binance funding (BTC, ETH, SOL mean). Corrected after its
critic (`docs/reviews/room_20261203/critic_approach_yield_s6.md`): rows HLP and dYdX, items 1, 2, 4 and 5, and §7.

| Book | 2026 to 11-09, bp a day | € a day on 2,000 € | 12 months to 2026-09-30 (the crash inside) | Crash fortnight 2025-10-01..14 | Worst day since 2025-04 | Monthly rank correlation with funding, 2025-04..2026-09 (n 18) |
|---|---|---|---|---|---|---|
| LLP | **2.99** (70% of days positive; 10 of 11 months positive, March −0.06) | 0.60 | 2.19 | **−378 bp** | −535 bp (2025-10-11) | 0.57 |
| HLP | 2.94 (945 bp over 24 periods ending in 2026). One fortnight (to 02-04, +7.00%) makes 700 bp: **without it 0.80**. A 2.1-day stub to 11-10 adds +139.5 bp (not checked); without both 0.33 | 0.59 | 4.50 | **+929 bp** | worst booked period −80 bp (14 days to 2025-11-12); the spread's −6 bp a day is an artefact | 0.15 |
| HLP + LLP, half each | **2.97** | 0.59 | 3.34 | +276 bp | −234 bp | — |
| G (GM hedged) | 1.97 | 0.39 | 1.78 | +88 bp | −107 bp | 0.56 |
| J (JLP hedged) | 1.51 | 0.30 | 1.40 | +41 bp | −41 bp | 0.50 |
| All four, equal | 2.35 | 0.47 | 2.47 | — | −130 bp | — |
| dYdX MegaVault (new, from its indexer) | **not usable yet:** the PnL series gives 1.92 bp a day over 83 days to 12-03 (lowest day +0.16), but its equity does not reconcile with it (equity-based −361 bp against PnL-based +170 bp over the window, the critic's computation); equity $1.77M | — | — | — | — | — |

What it says:
1. **The steady houses move with the market's funding.** LLP, GM and JLP have rank correlations of 0.50-0.57 with
   it month by month (n 18; funding is a proxy for leverage demand, not a measure of it), and all fell from 2024-25 to 2026 (JLP 43.9 → 5.6%/yr; GM 19.4 → 7.2; LLP 129
   → 10.8; HLP 17.5 → 10.7). The premise "a payer that does not move with funding" is wrong for them.
2. **HLP is different: a crash earner.** Its month is not tied to funding (0.15). It earns in liquidation cascades:
   +9.70% in the fortnight to 2025-10-15 (the 10-10 crash), +7.00% in the fortnight to 2026-02-04, and 0.80 bp a
   day over the rest of 2026, below cash (0.33 without the unchecked 2-day stub to 11-10). LLP loses on the same crash (−5.35% on 2025-10-11) and gained through the 2026-02 one (+41 bp on 02-03).
3. **So the two vaults are complements, not duplicates:** on the one crash both saw, half each gained +2.8% in the
   fortnight. Their monthly correlation is −0.25. That is one event; it is a reading, not a law.
4. **The 2026 level is LLP's level in a year without a crash day for it.** LLP's 12 months with the crash inside give 2.19 bp a day, against 2.99
   in 2026 alone.
5. **The tail that matters for a deposit is the drain, not the bad night.** Verified tonight:
   - Drift, 2026-04-01: about $285-295M of user assets drained (Drift's recovery page; The Block, Decrypt), attributed
     to a DPRK-linked group after a six-month social-engineering campaign.
   - Ostium, 2026-07-15: 23.75M USDC drained from its OLP vault, 38% of the about $63M of TVL reported before the
     attack. Early reports named a compromised oracle signer key; the post-mortem, as The Block reported it
     (2026-07-30), blamed an off-chain infrastructure compromise. The full post-mortem was not read.
   - Drift is a venue's user funds lost, a venue failure, not a house pool drained; it is not in the count below.
   - Room, secondary, not checked: GMX v1's GLP exploit (2025-07, about $42M); Adrena in maintenance mode
     (2025-11); Zeta folded; Flash Trade wound down.
   - **Assumed hazard of a pool drain:** one (Ostium) in roughly 30 house-pool-years (an assumed count of about 15
     pools above $10M over 2025-26, no source), with 38-100% lost when it happens: about 1.3-3.3%/yr expected,
     **0.35-0.9 bp a day**. Against the excess over cash (LLP 2026: 1.86 bp a day), that is a fifth to a half of it,
     at an unmeasured rate.
   - **Venue failure is on top**, and the 1.52 bar does not cover it here: that bar is the stake's break-even on A1's
     venues (Kraken, Hyperliquid), not on Lighter. With Drift counted as a venue failure, the 2026 record holds one
     large perp-DEX failure.

## 7. The choice, after the measurement (P from base rates, never my feel; value assumed; hours)
| Option | P (base rate) | Value if true, €/yr over cash on 10k€ (assumed) | Cost | P × value ÷ cost |
|---|---|---|---|---|
| **Register now, before R446's read, a half-HLP half-LLP book on the same sealed forward data** (one decision for the money question; complements on a crash) | 0.25 (a Laplace prior: vaults 0 of 2 decided, (0+1)/(2+2); `scripts/base_rates.py` has no vault rate) | 2.97 − 1.13 = 1.84 bp a day in 2026: 670; through the crash year 3.34 − 1.13: 800 | 3 h | 56-67 €/h |
| dYdX MegaVault as a third steady house: reconcile its equity and PnL first, then France access and a gate-0 | 0.25 | not valued until its series reconciles | 3 h | — |
| Hedged staking (JitoSOL against a short SOL perp) | Fermi first | 2026: JitoSOL 5.38%/yr (DefiLlama, room) − 1.1%/yr paid by the short (SOL funding Jan-Sep) ≈ 4.28% on the notional, 0.15 point over cash before margin; with the short's margin at 20-33% of notional (assumed) idle, 3.2-3.6% on capital, below cash | — | closed at the Fermi rung for 2026; reopens if SOL funding turns positive |
| Kraken stock perps (TSLAX, NVDAX… listed 2026) against trade.xyz's: a cross-venue carry on a new asset class | carry 0.55 (`CLAUDE.md` rule 7, from `scripts/base_rates.py`) | unknown until the funding of both is read | 4 h (Kraken's stock-perp funding is not held) | to the register, next breadth sweep |

- **Binding constraint:** an idea that pays above the bar in a low-leverage-demand year. **Work:** the HLP+LLP book,
  pre-registered before its data are read; it is one of two measured payers above the bar over the last 12 months with
  a crash inside (the other: hedged GM, 1.78 bp a day, +88 bp in the crash fortnight). **Lens:** who pays, and when (crash earner against calm earner).
- **Not allowed:** HLP and LLP data after 2026-11-10 are R446's and R447's forward windows. They are not fetched or
  read before those reads (2027-02-08 and 2027-05-09).
- **What could invalidate §6:** HLP's returns are fortnightly, so its daily path and intraday losses are invisible;
  one crash makes the complement story; the hazard count is assumed; LLP's 2026 yield may include incentives the page
  did not separate (R447's parts: LLP +7.65%/yr of the stake's +10.04).
