# PREREG: borrow_carry_v1, borrow-financed carry and its reverse (AL2), a measurement on held data

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R557
- **Owner (single writer):** Claude (session claude/yo-9a1k5w)
- **Date registered (UTC):** 2026-12-15
- **Question row:** AL2 in `docs/reviews/open_questions.md` (owner 2026-12-14: "essaye de trouver des arbitrages grâce
  à des emprunts"). The borrow-rate download was approved by the owner on 2026-12-15 ("Vasy").
- **Label: a measurement on seen data, not a test of money.** I have seen Hyperliquid funding by year
  (`docs/reviews/proofs_20261214/reels_check.txt`). Before writing this file I also printed the yearly means of the
  borrow series, to check their units. The decision below is therefore not blind. It decides only whether AL2 earns
  a forward lane.

## What the lab already knows
- **R430** (OKX X-Perp short with spot long, 1x-3x): NULL. Net on capital was under the T-bill.
- **R483** used Aave USDC supply as a hurdle. The lab never held a borrow series before today.
- **AL2's bounds** (12-14) used the supply rate as a floor for the borrow rate. In 2026 they gave −0.39 to +0.95 points
  a year per borrowed dollar.
- **The scout's card 2** (`docs/reviews/room_20261203/scout_defi_rates.md`) is about the Aave rate kink.

## Mechanism (records)
- **Perp funding.** Longs pay shorts when it is positive.
  - Hyperliquid pays hourly. The rate is the premium plus a clamped interest term of 0.01% per 8 h, the source of the
    1.25e-5 an hour floor (`docs/reviews/proofs_20261214/card_A1_axes.md`, page read 12-14).
  - Binance pays every 8 h (`data/fundingRate`).
- **Aave v3 variable borrow rate.** It is set by utilization. The supply rate equals the borrow rate × U × (1 − reserve
  factor).
  - This identity was checked on today's data. The implied reserve factor is 0.10 for USDC and USDT and 0.15 for WETH
    in every year. For WBTC it is 0.20, then 0.50 from 2025.
  - So the served APYs are in percent and mutually consistent.
- **Bitfinex margin funding.** A daily candle of the 2-30 day USD offer book, per day. It is reported only.

## Data (sha256 pinned; the runner refuses on a mismatch)
| file | sha256 |
|---|---|
| data/borrow_rates/aave_usdc.csv | 49032caee9dcdf9d0b218c8f95a06f19b59259ec32784121cc2ad6e8c0d32abf |
| data/borrow_rates/aave_usdt.csv | ed088455dcabbf020f22e9ccb686b5b91175b960f3465b125af05c212f247167 |
| data/borrow_rates/aave_weth.csv | 02929adb8d9390f7dcf9da2d3cf8272aceaecac873ec9002c57eb3988541dc06 |
| data/borrow_rates/aave_wbtc.csv | 9ec59e35245a3bf0c466bf5ff73486c84115b85c7226284393612475cda4966d |
| data/borrow_rates/bfx_fusd.csv | b35127eb3b4cddcdceffa136755e7c4640d4f0bff0007f1238f5a6f6b7b47bee |
| data/hyperliquid/funding/BTC.parquet | 01e5c052cddae4947efbe4e36e21132852023ad545e81e2280e9ee9024cc9972 |
| data/hyperliquid/funding/ETH.parquet | 03c4a9ff1ffe2aa8ae69c0d380580ce278c41d11b7c661e5606c9338f5bd262b |
| data/fundingRate/BTCUSDT.parquet | ae56a8dfb12478b0f7db470db87cc2c0d2752257043c9c062463ae6f592cdf9f |
| data/fundingRate/ETHUSDT.parquet | 47ad2aedbbf65119099163ec8683bf6a8e9a843dea442d81fd5e712a058da6ab |

- **Window.** The calendar UTC days with both a borrow row and a funding day.
  - Funding is cut strictly before 2026-11-18 00:00 UTC (the December reads' seal).
  - Binance's held funding ends 2026-09-30, and Hyperliquid's starts 2023-05-12.
  - Aave's series start 2023-02-06 (USDT 2023-02-13).
- **Funding day.** f = the sum of the day's rates × 365 × 100 (%/yr). A day needs every period present (24 hourly on
  Hyperliquid, 3 on Binance at 8 h), or it is dropped and counted.
- **Borrow day.** The DefiLlama row stamped that UTC date (a snapshot near 23:00 UTC, not a daily average).

## Measures
**(a) The loop: long spot held as Aave collateral, short perp at 3x, USDC borrowed on Aave.**
- **Identity.** Own capital K and borrowed B fund the spot S and the perp margin mS, with m = 1/3. Return =
  S(f + s) − rB, where s is the coin's Aave supply APY (the collateral earns it) and r the USDC variable borrow APY.
- **Per borrowed dollar:** A = (f + s)/(1 + m) − r.
- **Cost (assumed):** one round trip a year of spot and perp on the extra notional, 20 bp, so c = 0.20/(1 + m) =
  0.15 points a year per borrowed dollar. Net per borrowed dollar: A − c.
- **On own capital:**
  - R(b) = (1 + b)(f + s − 0.20)/(1 + m) − b·r, with b = B/K;
  - at b = 0, and at b = 0.82, which is LTV 0.60/(1 + m − 0.60) (assumed: a safe LTV of 0.60 under Aave's 0.805
    WETH maximum, also assumed);
  - reported in bp a day and € a day on 2,000 €, beside cash (4.13% = 1.13 bp, 0.23 €).
- **Variants, reported only:** r = Aave USDT, and r = Bitfinex fUSD (close × 365 × 100); s = 0 (collateral idle).

**(b) The reverse: borrow the coin on Aave, sell it, hold the perp long while funding is negative.**
- **Daily net per dollar of borrowed coin:** n = (−f − r_coin + s_usdc)/365, in %.
  - r_coin is the coin's Aave variable borrow APY.
  - s_usdc is the Aave USDC supply APY earned on the sale proceeds.
- **An event** is a maximal run of consecutive days with n > 0 whose summed n exceeds a 20 bp round trip (assumed).
  This uses perfect foresight, so it is an upper bound.
- **Counted** per calendar year, per (coin, venue).

All figures are by year (2023 partial, 2024, 2025, 2026 to the window's end), per coin (BTC, ETH) and venue
(Hyperliquid, Binance). Each also gets its share of negative-f days.

## Decision (fixed now; copied from the AL2 row's kill line, adapted as below)
- **(a) ALIVE** if, in 2026, A − c with Aave USDC is at least 0.71 points a year on at least one of the four (coin,
  venue) series. Otherwise **CLOSED for the 2026 regime**.
  - Why 0.71: the AL2 row's kill line is "adds less than 0.39 bp a day on own capital at two borrowed dollars per own
    dollar". That is a spread of 0.71 points a year per borrowed dollar.
  - Adaptation: two borrowed dollars per own dollar is not reachable at 3x under Aave's assumed 0.805 LTV (the maximum
    is about 1.5). So the threshold is kept as the per-dollar spread it implies.
  - The AL2 row said "in every year since 2025". I decide on 2026 alone, because 2026 is the regime a stake would
    meet. 2025 is reported.
- **(b) CLOSED** if every (coin, venue) series has fewer than 50 events in 2025 and fewer than 50 in 2026. Otherwise
  **ALIVE (upper bound)**.
- **Money.** None on this read. ALIVE buys a forward paper lane with its own PREREG. That lane would read
  Hyperliquid funding and Aave rates after 2026-12-15, at executed costs.

## Forecast (written before the run; I have seen the inputs' yearly means, so this is not blind)
- **(a)** My reckoning from the seen means is for ETH on Hyperliquid in 2026: A ≈ (5.87 + 1.6)/1.333 − 4.37 ≈ +1.2
  points. For BTC, WBTC's supply is near 0, so A ≈ −0.1. P((a) ALIVE) = 0.75.
- **(b)** P((b) CLOSED) = 0.85. Negative funding days are 18-20% of 2026 hours on Hyperliquid (seen), mostly short.
- **Base rate.** The carry family's pass share is 0.55 (Laplace, 29 decided; `scripts/base_rates.py`). It is a poor
  guide here, because the outcome is nearly arithmetic on seen means.

## Power, break-even, blind zones
- **Power.** Not a sampling test: the decision compares yearly means of near-deterministic rates. The read's
  uncertainty is the regime: 2026 has 10.5 months.
- **Break-even.** At b = 0.82, the levered own-capital return beats cash only if A − c > (1.13 bp a day − R(0))/0.82,
  and it beats the 1.52 bp a day stake bar only if A − c > (1.52 − R(0))/0.82, in bp a day.
- **Blind zones.** None of these is modelled.
  - Liquidation and cross-venue rebalancing: a fast ETH fall hurts the Aave leg while the perp gain sits on another
    venue. Ten or more 3-day falls of 20% or more in 2024-26 (reels_check).
  - Hyperliquid's venue risk, Aave's contract risk, gas.
  - Hourly borrow-rate spikes, because daily snapshots hide the kink hours.
  - Staking yield on ETH (wstETH), which would raise s.
  - Tax.
  - Perfect foresight in (b).
  - Aave LTVs and the 20 bp round trip are assumed.
  - The result can never say "a stake is due": the most it can return is "a forward lane is due".

## Pre-mortem ("it failed because…")
1. A Binance or Hyperliquid funding day has a missing hour and is averaged wrong. The runner drops incomplete days and
   counts them.
2. The DefiLlama snapshot near 23:00 UTC is joined to the wrong funding day. The join is on the UTC date of the
   snapshot. A one-day shift changes yearly means by under 1%.
3. APY is treated as APR. At 4-9% the difference is under 0.4 points a year, and it is written in FINDINGS.
4. The decision is carried by WETH's supply yield (s). FINDINGS shows the s = 0 variant beside it.
5. Binance's 2026 is only 9 months. It is labelled.

## Runner
`scripts/run_borrow_carry.py` verifies the hashes and this file's sidecar, writes `results/by_year.csv` and
`results/events_b.csv`, and prints the decision. Run once.
