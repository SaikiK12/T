# Approach page: an edge whose net per day stays above 1.5 bp live (2026-12-03, owner: "Okay bah go")

The bar (`docs/reviews/yields_20261203.md`): cash is 1.13 bp a day; the stake's break-even, venue failure counted, is
1.52 bp a day at 1x. Everything below is in bp of capital per day unless marked.

## 0. What the lab already knows (searched before writing; each line checked on its page)
- **A1 fades as a trend:** −0.88 bp a day per month at 3x (SE 0.19), from 14.0 in January 2026 to 1.8 in October and
  −1.3 in November 1-15 (`docs/reviews/yields_20261203.md`).
- **The book follows same-month dispersion** (correlation 0.91), but last month's predicts this month's at only 0.27
  (`docs/reviews/reflection_20261125_decay.md`, §4.2). Timing by a switch on that state loses; a continuous tilt would
  need about 9 years of forward data (`docs/reviews/room_20261125/framework.md:13-14`). So regime timing is not new
  and not cheap.
- **Every carry set shrinks from 2025 to 2026**, Lighter's zero-fee sets included: 1.0-1.9 bp a day at 1x over
  2025-26, below cash at 3x for most (`experiments/xfund_lt_v1/FINDINGS.md`, by-year table).
- **The listing phase paid about 16%/yr on the capital in use in 2023-25, then dried up** on Binance + Hyperliquid
  (R516). Its own FINDINGS named Kraken, a late lister, as the next route. **Counted today:** Kraken listings with
  Hyperliquid 30 or more days ahead were 25 in 2024, 6 in 2025 and **0 in 2026** (`data/kraken_hist/contracts.csv`
  against the first Hyperliquid funding date per coin). Closed by supply, the cheapest kill.
- **Perp against spot on one venue** (rung a): its holdout earned +1.45% in total (R191, t 2.07, 25% invested).

## 1. New today: the market's own carry, on the per-day scale
Short the Binance perp, long spot, always on (the trade every basis fund and Ethena runs). The figures below are the
funding alone, before costs, from `data/fundingRate/*.parquet` (held to 2026-09-30):

| Year | BTC %/yr (bp a day) | Hours at the 0.01% floor | ETH %/yr (bp a day) | SOL %/yr (bp a day) |
|---|---|---|---|---|
| 2021 | 30.6 (8.39) | 43% | 37.5 (10.28) | 28.6 (7.83) |
| 2022 | 4.2 (1.14) | 31% | 0.8 (0.22) | −38.0 (−10.41) |
| 2023 | 7.9 (2.15) | 39% | 8.3 (2.26) | 1.3 (0.36) |
| 2024 | 11.9 (3.27) | 42% | 13.0 (3.55) | 13.6 (3.73) |
| 2025 | 5.1 (1.40) | 17% | 4.9 (1.35) | 0.4 (0.10) |
| 2026 (to Sep.) | **2.9 (0.80)** | **7%** | **1.9 (0.53)** | **−1.1 (−0.31)** |

- **In 2026, the market's carry pays less than cash.** Even on BTC, the floor that paid 11%/yr in calm markets is hit
  in only 7% of hours, and February-April were negative.
- **So A1's fade is not ours alone:** it is the market's leverage demand falling. Carry is pro-cyclical: it paid 8-10
  bp a day in 2021, 3-4 in 2024, under 1 in 2026.
- **What it means for the search.** No edge whose payer is leverage demand (funding, basis, lending) will hold 1.5 bp a
  day in this regime unless its harvest rate is several times the market's (A1's was, from cross-venue dispersion,
  and it shrinks with it). The search has to go to payers that do not depend on leverage demand, or wait for the
  regime.

## 2. The mechanism of a per-day yield
net per day on capital = (harvest rate on the notional) × (notional per unit of capital) − (cost per day).
- **The harvest rate** comes from a payer. The payers that do not depend on leverage demand:
  1. **protocol issuance** (staking rewards, paid by dilution of non-stakers): hedged staking, an LST against a short
     perp. Not in the registry (searched "stak", "LST", "jito", "restak": only R487's ADL stress touches LSTs);
  2. **liquidity takers' impatience** (market making, LP vaults): R522 was picked off at −27 bp a fill; HLP and LLP
     vaults (R446, R447) and the hedged JLP pools (R449) run forward;
  3. **hedgers' insurance demand** (volatility risk premium): R411 measured DVOL's premium (DATA_PASS); O7d's Sunday
     straddle was too expensive in 2026;
  4. **forced flows at a known time** (settlements, index rebalances, delistings): settle passes 43% of decided tests;
     the R355 settlement hop runs forward.
- **The notional per unit of capital** is where portfolio margin matters: spot that backs its own short (R445 on
  Hyperliquid: BTC LTV 0.5, HYPE 0.65) roughly doubles the yield on capital against 1x on two accounts.
- **The cost per day** is entry and exit spread over the hold. For an always-on hedge it is near zero; for a 20-day
  trade it is the round trip divided by 20.

## 3. Open for the choice table (filled after the room's three extractions, `room_20261203/yield_lanes_*.md`)
## 3. Every lane on the per-day scale (the room's three extractions, verified where they decide)
Sources: `docs/reviews/room_20261203/yield_lanes_a.md` (carry), `yield_lanes_b.md` (yield products), `yield_lanes_c.md`
(non-carry passes). The rows that decide the choice were checked by me on their pages.

| What, 2026 where available | Net bp a day | Window | Status | Source |
|---|---|---|---|---|
| **LLP, Lighter's liquidity pool (deposit)** | **2.96** (2026: +10.80%/yr, NW t 3.27; daily sd 0.080%) | 2026-01..11-10 | gate 0, in sample; forward from 11-11 (R446) | `experiments/dexvault_v1/FINDINGS.md:34-35` |
| **HLP, Hyperliquid's vault (deposit)** | **2.92** (2026: +10.65%/yr, NW t 0.89; last 180 days 1.32) | 2026-01..11-10 | same (R446) | `experiments/dexvault_v1/FINDINGS.md:37-39` |
| **LIT staked + LLP, LIT hedged with its perp** | **2.75 at 1x, 2.68 at 3x** (+10.04%/yr, t 3.94, max DD −0.35%) | 2026-01-15..11-10, 300 days | gate 0 CONTINUE; forward (R447) | `experiments/llpstake_v1/FINDINGS.md:16` (room b) |
| JLP hedged (Jupiter pool) | 1.53 (2026 +5.6%/yr; 2024 +43.9, 2025 +16.2) | 2024-02..2026-11 | forward (R449) | `experiments/jlphedge_v1/FINDINGS.md:7` (room b) |
| Kraken + Aster carry (R511), 3x, by month | Sep. 0.4 · Oct. 0.2 · Nov. 1-15 4.3 | 2025-12-31..2026-11-15 | gate 1 PASS on the whole window | `experiments/xfund_kaster_v1/results/daily.csv` (mine) |
| HYPE + BTC spot against perp on Hyperliquid (R445) | 1.14 (2026 +4.15%/yr) | 2026 | forward | `experiments/hlspot_pm_v1/FINDINGS.md:36` (room b) |
| A1 Kraken + Hyperliquid, 3x | Oct. 1.8 · Nov. 1-15 −1.3 | 2026 | in sample | `docs/reviews/yields_20261203.md` |
| BTC cash-and-carry on Binance (funding only) | 0.80 | 2026-01..09 | market benchmark | §1 |
| Settlement hop, exit T+5 (R356), 3x | 0.27 | 2025-26 | gate 0 PASS (PARTIAL) | `experiments/settlehop_exit_v1/FINDINGS.md:11` (room b) |

- **The 2026 rows above the bar are the vaults.** Their payer is the traders who take liquidity and the ones who get
  liquidated, not leverage demand.
  - LLP's daily sd in 2026 is 0.080%, so a forward read accumulates t quickly. R446 expects t about 2.2 at 90 days
    for LLP.
  - Their tail is a crash day. LLP lost 5.35% on 2025-10-11, about six months of its 2026 return.
- **Carry books average 2-4 bp a day over 2021-2026 at 3x** (R439 five venues 4.27, R437 3.79; in sample). In
  2026's autumn, every carry row is near or below the bar.

## 4. The mechanism of the vaults: be the house
- **Who pays, and why they must.**
  - Retail traders on perp DEXes pay the spread and, on net, lose their bets: fees, overtrading, liquidations.
  - A counterparty pool (JLP, GMX's GM, Gains) takes the other side of every trade. A market-making vault (HLP, LLP)
    quotes the book and backstops liquidations.
  - Either way, the pool is the house. Its edge is the takers' impatience and leverage, which persists in bear
    markets, though volume shrinks.
- **Its risk is a casino's:** a night when the punters win together (a squeeze), an oracle or a thin market
  manipulated (HLP's JELLY event, March 2025), a platform failure.
- **The barrier:** none for a small depositor. The yield is open to anyone, so it is a premium for those risks, not a
  secret. "Better" here comes from diversifying across houses whose bad nights differ, and from choosing those whose
  terms (lockups, deposit caps, required tokens) keep crowds out.
- **Data:** each vault's share price is public, on-chain or via an API; DefiLlama's yields API gives daily APY and TVL
  for most pools.

## 5. The choice (P from base rates; value assumed; hours)
| Option | P | Value if true (assumed) | Cost | P × value ÷ cost |
|---|---|---|---|---|
| **Widen the house vaults:** inventory of perp-DEX vaults reachable from France, a gate-0 measurement of each one's 2025-26 per-day yield, worst day, the 2025-10-10 crash and correlations, then a forward basket lane | 0.5 (the vaults family has 0 of 2 decided, too few; the evidence: all five measured vaults positive in 2026, 1.5-3.0 bp a day) | a basket at 2-3 bp a day on 10k€: about 400-700 €/yr over cash | 6 h | highest |
| Hedged staking (SOL LST, short SOL perp: protocol issuance) | 0.4 | about 6%/yr gross, near the bar on capital without portfolio margin: 0-300 €/yr per 10k€ | 4 h | lower |
| A tilt of the carry books on dispersion (D1) | 0.2 (framework: about 9 years to decide forward) | small | 3 h | lowest |
| The December reads (R523, R527, R510, R514+R546, R521) | due | — | on their dates | an obligation, not a choice |

- **Binding constraint:** an idea, meaning a payer that does not depend on leverage demand. **Work:** widen the vaults.
  **Lens:** who pays, and why must they.
- **Beat the plan.** A forward basket of several low-correlation vaults gives a faster read than R446's two books.
  Proof speed is the value, so the basket lane is registered as soon as gate 0 is read.
- **Not allowed:** HLP and LLP data after 2026-11-10 are R446's and R447's forward windows. They are not fetched
  before those reads.
