# PREREG: borrow_carry_v1, borrow-financed carry and its reverse (AL2), a measurement on held data

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R557
- **Owner (single writer):** Claude (session claude/yo-9a1k5w)
- **Date registered (UTC):** 2026-12-15
- **Question row:** AL2 in `docs/reviews/open_questions.md` (owner 2026-12-14: "essaye de trouver des arbitrages grâce
  à des emprunts"). The borrow-rate download was approved by the owner on 2026-12-15 ("Vasy").
- **Label: a measurement on seen data, not a test of money.**
  - I have seen Hyperliquid funding by year (`docs/reviews/proofs_20261214/reels_check.txt`).
  - Before writing this file, I printed the borrow series' yearly means to check their units.
  - The decision below is therefore not blind. It decides only whether AL2 earns a forward lane.
- **Read before the freeze by a room critic twice.** Pass 1 was NOT READY on ten items, and pass 2 NOT READY on four
  blocking items (`docs/reviews/room_20261215/critic_r557.md`). This version answers both.

## What the lab already knows
- **R430** (OKX X-Perp short, spot long, 1x-3x): NULL. Its net on capital was under the T-bill.
- **R483** used Aave USDC supply as a hurdle. The lab held no borrow series before today.
- **AL2's bounds** (12-14) used the supply rate as a floor for the borrow rate. In 2026 that gave −0.39 to +0.95 points
  a year per borrowed dollar.
- **The scout's card 2** (`docs/reviews/room_20261203/scout_defi_rates.md`): the Aave rate kink.

## Mechanism (records)
- **Perp funding.** Longs pay shorts when it is positive.
  - Hyperliquid pays hourly: the premium plus a clamped interest term of 0.01% per 8 h. That term is the 1.25e-5 an
    hour floor (`docs/reviews/proofs_20261214/card_A1_axes.md`, page read 12-14).
  - Binance pays every 8 h (`data/fundingRate`; every held row has `interval_h` 8).
- **Aave v3 variable borrow rate.** Utilization sets it, and supply = borrow × U × (1 − reserve factor).
  - The identity, checked on today's data, implies a reserve factor of 0.10 for USDC and USDT and 0.15 for WETH in every
    year. For WBTC it implies 0.20, then 0.50 from 2025.
  - Whether Aave set 0.50 for WBTC is not checked; it may be a break in the identity.
  - The USDC, USDT and WETH values say the served APYs are in percent and mutually consistent.
- **Bitfinex margin funding.** A daily candle of the 2-30 day USD offer book, per day, reported only. The fetch keeps
  rows through 2026-11-18, which is later than the funding cut, so those rows are never joined.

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

- **Window.** The calendar UTC days on which every series below has a value.
  - Funding stops strictly before 2026-11-18 00:00 UTC, the December reads' seal.
  - Binance's held funding ends 2026-09-30, so Binance's 2026 is January to September.
  - Hyperliquid's file starts 2023-05-12, but its complete hourly days start 2023-06-08. A structural check before the
    freeze printed only row counts and date ranges: 30 Hyperliquid days are dropped. Of these, 27 (2023-05-12 to
    06-07) carry three 8-hourly rates, and 3 (2023-07-02, 2023-08-23, 2024-08-15) have 23 hours. None is in 2026.
  - Aave starts 2023-02-06, with USDT from 2023-02-13. Aave rows after the cut are pinned but never used.
- **Funding day.**
  - Timestamps `t` are in ms (checked: 1.58e12-1.80e12); the runner asserts it.
  - Rows are deduplicated on `t`. A Hyperliquid row is then floored to its hour, and a second row in the same hour is
    dropped (the last kept).
  - A Hyperliquid day needs 24 distinct hours. A Binance day needs its periods' `interval_h` to sum to 24.
  - Otherwise the day is dropped and counted, by year.
  - f = the sum of the day's rates × 365 × 100, in %/yr.
- **Borrow day.** The DefiLlama row stamped that UTC date (a snapshot near 23:00 UTC, not a daily average). A
  duplicated date keeps its last row.
- **One day set for (a).** Per (coin, venue), a day enters (a) only if the funding, Aave USDC, Aave USDT, the coin's own
  Aave series (WETH or WBTC) and Bitfinex fUSD all have a value. Every (a) variant of that series is then a mean over the
  same days.
- **The day set for (b).** The days where the funding, the coin's Aave borrow rate and the Aave USDC supply rate have a
  value. A gap in a series (b) does not use cannot split a (b) run.

## Measures
**(a) The loop: long spot held as Aave collateral, short perp at 3x, USDC borrowed on Aave.**
- **Setup.** Own capital K and borrowed B fund the spot S and the perp margin mS, with m = 1/3.
- **Return.** Return = S(f + s) − rB.
  - s is the coin's Aave supply APY, which the collateral earns.
  - r is the USDC variable borrow APY.
  - The perp margin earns nothing.
- **Per borrowed dollar, gross:** A = (f + s)/(1 + m) − r.
- **Cost (assumed).** 20 bp of the spot notional S a year in total. That is four trades a year (spot buy and sell,
  perp open and close, both legs of notional S) at 5 bp each. For a borrowed dollar it is c = 0.20/(1 + m) = 0.15 points
  a year. Net per borrowed dollar: A − c.
  - Also reported at 2x and 3x the cost (c = 0.30 and 0.45). The 2x line equals the reading "20 bp on each leg".
- **On own capital:** R(b) = (1 + b)(f + s − 0.20)/(1 + m) − b·r, with b = B/K.
  - The increment R(b) − R(0) = b(A − c) is exact, so a per-dollar bar holds at any b.
  - Reported at b = 0, and at b = 0.82. That is LTV 0.60/(1 + m − 0.60), with LTV 0.60 assumed, below Aave's WETH
    maximum (not checked here). WBTC's LTV differs and is not modelled: b = 0.82 is the same number on both coins.
  - Reported in %/yr, bp a day and € a day on 2,000 €, for both b = 0 and b = 0.82, with the break-even A − c for cash
    and for the stake bar (below). Beside them: cash at 4.13% (1.13 bp a day, 0.23 €) and the stake
    bar at 5.55% (1.52 bp a day), both from `docs/reviews/yields_20261203.md:8-10`.
- **Variants, reported only:**
  - r = Aave USDT;
  - r = Bitfinex fUSD (close × 365 × 100);
  - s = 0 (collateral idle);
  - A gross (no cost).

**(b) The reverse: borrow the coin on Aave, sell it, hold the perp long, only on days with negative funding.**
- **Daily net per dollar of borrowed coin:** n = (−f − r_coin + s_usdc)/365, in % a day.
  - r_coin is the coin's Aave variable borrow APY.
  - s_usdc is the Aave USDC supply APY on the sale proceeds.
- **An event day** has f < 0 and n > 0.
- **An event** is a maximal run of event days on consecutive calendar days whose summed n exceeds a 20 bp round trip
  (assumed). A day that is missing, has f ≥ 0, or has n ≤ 0 ends the run.
  - This uses perfect foresight, so it is an upper bound.
- **Counting.** Per calendar year by the run's start date, per (coin, venue). A run still open on the series' last
  day is counted, and flagged censored.
- **Yearly value.** The sum over the year's events of (summed n − 0.20), in % of notional a year, with perfect
  foresight. It is also shown in bp a day on own capital, at 0.67 own dollars per notional dollar (assumed).
  - The 0.67 is the extra Aave collateral, 0.33 at an assumed LTV of 0.75 with the sale proceeds supplied as
    collateral, plus the perp margin of 1/3.

All figures are by year (2023 partial, 2024, 2025, 2026 to the window's end), per coin (BTC, ETH) and venue
(Hyperliquid, Binance). Each also gets its share of negative-f days and its count of dropped funding days.

## Decision (fixed now)
- **(a) ALIVE** if, in 2026, A − c with Aave USDC is at least 0.71 points a year on ETH or BTC on Hyperliquid.
  Otherwise **CLOSED for the 2026 regime**. Binance is reported only.
- **(b) CLOSED** if every (coin, venue) series has a yearly value under 0.95% of notional in 2025 and in 2026.
  Otherwise **ALIVE (upper bound)**.
  - 0.95% of notional is the overlay bar, 0.39 bp a day on own capital (1.42% a year), times 0.67.
  - The AL2 row's count, under 50 events a year, is printed beside it and does not decide.
  - Critic pass 2 found that a count alone cannot see an event's size. The value bar was written after that pass. I
    had seen a related number on 12-14 (`proofs_20261214/al2_reverse_supply.txt`): days below −10%/yr were worth
    0.1-0.5% of notional a year before cost. That page used a stricter threshold, but it is the same quantity.
- **What this rule changed from the AL2 row's kill line,** "adds less than 0.39 bp a day on own capital at two borrowed
  dollars per own dollar in every year since 2025". Each choice below was made after the yearly means were seen:
  - **The bar.** 0.39 bp a day at b = 2 is 0.71 points a year per borrowed dollar. Since R(b) − R(0) = b(A − c), the
    bar is the same at any b.
  - **Net, not gross.** The AL2 row did not say which. Its cheapest experiment reads "at measured costs", so the bar is
    applied net. This is the stricter reading. The gross A is reported.
  - **2026 only for (a).** A carry level decays from year to year (L003; Borri et al.), and a stake would meet 2026.
    2025 was the stronger year in the seen means, so dropping it can only lower the chance of ALIVE. (b) is a count of
    rare events, so it keeps both years.
  - **Hyperliquid only for (a).** It is the venue the lab proved reachable from France (`card_A1_axes.md`: not on the
    AMF blacklist). Whether Binance's perps are open to a French retail client is not checked here. That leaves two
    series, and either may decide, with no multiplicity correction. Both are printed.
- **Money.** None on this read. ALIVE buys a forward paper lane with its own PREREG. That lane would read Hyperliquid
  funding and Aave rates after 2026-12-15, at executed costs.

## Forecast (written before the run; the inputs' yearly means were seen, so this is not blind)
- **(a)** From the seen means, ETH on Hyperliquid in 2026 gives A ≈ (5.87 + 1.6)/1.333 − 4.37 ≈ +1.2 points gross,
  about +1.1 net. BTC's WBTC supply is near 0, so A ≈ −0.1.
  - P((a) ALIVE on at least one of the four series) = 0.75 (F162).
  - P((a) ALIVE as decided, on Hyperliquid) = 0.72 (F164).
- **(b)** Negative funding is 18-20% of 2026's hours on Hyperliquid (seen), mostly in short spells.
  - P(every series under 50 events in 2025 and 2026) = 0.85 (F163), printed and scored, not deciding.
  - P((b) CLOSED as decided, by the value bar) = 0.85 (F165).
- **Base rate.** The carry family's pass share is 0.55 (Laplace, 29 decided; `scripts/base_rates.py`). It guides
  little here: the outcome is close to arithmetic on seen yearly means.

## Power, break-even, blind zones
- **Power.** This is not a sampling test. Its uncertainty is the regime: 2026 is 10.5 months on Hyperliquid, and the
  rates move daily while the decision reads yearly means.
- **Break-even, in %/yr.**
  - At b = 0.82, the levered own-capital return beats cash only if A − c > (4.13 − R(0))/0.82.
  - It beats the stake bar only if A − c > (5.55 − R(0))/0.82.
- **Blind zones (none modelled):**
  - Liquidation and cross-venue rebalancing: a fast ETH fall hurts the Aave leg while the perp's gain sits on another
    venue. There were ten or more 3-day falls of at least 20% in 2024-26 (reels_check).
  - The 3x short's margin rebalancing grows with volatility, and the 20 bp a year is a fixed guess.
  - Size: a larger borrow raises Aave's utilization and its rate; the series are for a price-taker.
  - The margin earns nothing, although it could.
  - The spot-perp basis, and the Aave oracle price against the perp mark.
  - Hyperliquid's venue risk, Aave's contract risk, gas, tax.
  - Hourly borrow-rate spikes, because daily snapshots hide the kink hours.
  - Staking yield on ETH (wstETH), which would raise s.
  - Dropped funding days may cluster on volatile days.
  - Perfect foresight in (b). The Aave LTVs and the 20 bp round trip are assumed.
  - The result can never say "a stake is due"; the most it can say is "a forward lane is due".
- **Blind zone of each threshold (L104).**
  - **The 0.71 bar on (a).**
    - It reads a 2026 mean, so it cannot see the path: a quarter of negative A inside a positive year, or a liquidation.
    - It can raise a false ALIVE from a level carried by a few months. The runner writes `results/by_month.csv` (A − c
      by month for the Hyperliquid series), and FINDINGS reports the share of positive months beside the verdict.
    - It cannot return a stake verdict.
  - **The 0.95% bar on (b).**
    - Perfect foresight overstates the value, so it can return ALIVE from foresight alone. ALIVE means only that an
      executable rule is worth designing.
    - It cannot see SOL or any coin that Aave v3 Ethereum does not list. AL2's 12-14 count found more negative funding
      on SOL. CLOSED closes BTC and ETH on these two venues only.
  - **The 0.20 round trip.** It is fixed for every run, so a long run pays it once. A rule that re-enters inside a run
    would pay it more often.
  - **2026 only for (a).** It cannot say whether 2026 is a trough or a peak of the cycle; 2024 and 2025 are printed.

## Pre-mortem ("it failed because…")
1. A funding day with a missing or duplicated hour is summed wrong. The runner deduplicates on t, drops incomplete days
   and counts them.
2. The DefiLlama snapshot near 23:00 UTC is joined to the wrong funding day. The join is on the snapshot's UTC date. A
   one-day shift would change yearly means little (assumed, not measured).
3. APY is treated as APR. At 4-9% the difference is under 0.4 points a year, which FINDINGS states.
4. The decision rests on WETH's supply yield (s). FINDINGS shows the s = 0 variant beside it.
5. The (b) count picks up days the USDC supply spread pays without negative funding. The f < 0 condition excludes them.
6. A count of events decides without seeing their size. The value bar decides (b); the count is printed.

## Runner
`scripts/run_borrow_carry.py`, under `.venv/bin/python`. It verifies the hashes and this file's sidecar, writes
`results/by_year.csv`, `results/by_month.csv` and `results/events_b.csv`, and prints the decision. It stops, with no
verdict, if any (coin, venue) series lacks a 2025 or 2026 row. Run once.
