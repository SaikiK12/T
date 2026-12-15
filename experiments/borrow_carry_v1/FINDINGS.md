# FINDINGS: borrow_carry_v1 (R557), borrow-financed carry and its reverse (AL2)

- **Frozen PREREG:** sha256 ba2f1237…, committed in fe474ab03.
- **Run once:** 2026-12-15 17:13 UTC, `.venv/bin/python scripts/run_borrow_carry.py`. The output is in
  `results/by_year.csv`, `results/by_month.csv` and `results/events_b.csv`.
- **Label:** a measurement on seen data, not a blind test and not a test of money. The yearly means of the inputs were
  seen before the rules were written (PREREG, "Label" and "Decision").
- **Critic:** a Haiku critic read this page after the run: ACCEPT WITH FIXES, eighteen items, all applied. Its own
  recomputations of the decomposition below were checked by me with the frozen code.

**The frozen verdicts:**
- **(a) ALIVE, on ETH on Hyperliquid only.** The 2026 net spread per borrowed dollar is 1.32 points a year, against the
  0.71 bar. BTC on Hyperliquid is −0.29.
- **(b) CLOSED for BTC and ETH on Hyperliquid and Binance.**

**Read after the run** (section "What it means"):
- (a) rests on WETH's Aave supply yield and on July to September.
- With those months taken out, the 2026 mean is 0.17, under the bar.
- The spread fell from 8.80 (2024) to 1.82 (2025) to 1.32 (2026).

## Numbers first
All rows are from `results/by_year.csv` (columns named).
- **Units.** %/yr unless marked. A is per borrowed dollar, with c = 0.15.
- **On own capital.** R(0) and R(0.82) are on own capital; b = 0.82 is LTV 0.60, assumed.

**(a) The loop. 2026 is the deciding year; Hyperliquid decides and Binance is reported.**

| series | year | days | f | s | r (USDC) | A gross | A − c | A − c, s = 0 | A − c at 3x cost | R(0) | R(0.82) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ETH HL | 2024 | 365 | 22.12 | 1.85 | 9.03 | 8.95 | 8.80 | 7.41 | 8.50 | 17.82 | 25.04 |
| ETH HL | 2025 | 365 | 8.54 | 1.88 | 5.84 | 1.97 | 1.82 | 0.42 | 1.52 | 7.66 | 9.15 |
| **ETH HL** | **2026** | **318** | **5.99** | **1.68** | **4.28** | **1.47** | **1.32** | **0.06** | **1.02** | **5.60** | **6.68** |
| BTC HL | 2024 | 365 | 24.17 | 0.07 | 9.03 | 9.16 | 9.01 | 8.95 | 8.71 | 18.03 | 25.42 |
| BTC HL | 2025 | 365 | 10.63 | 0.01 | 5.84 | 2.15 | 2.00 | 1.99 | 1.70 | 7.84 | 9.48 |
| **BTC HL** | **2026** | **321** | **5.64** | **0.01** | **4.37** | **−0.14** | **−0.29** | **−0.29** | **−0.59** | **4.08** | **3.85** |
| ETH Binance | 2025 | 365 | 4.93 | 1.88 | 5.84 | −0.73 | −0.88 | −2.29 | −1.18 | 4.95 | 4.23 |
| ETH Binance | 2026 (Jan-Sep) | 270 | 2.03 | 1.73 | 4.16 | −1.34 | −1.49 | −2.78 | −1.79 | 2.67 | 1.46 |
| BTC Binance | 2025 | 365 | 5.13 | 0.01 | 5.84 | −1.98 | −2.13 | −2.14 | −2.43 | 3.70 | 1.96 |
| BTC Binance | 2026 (Jan-Sep) | 273 | 2.94 | 0.01 | 4.26 | −2.06 | −2.21 | −2.21 | −2.51 | 2.06 | 0.25 |

- **Days.** No funding day was dropped in 2025 or 2026 in any series (column `dropped_funding_days`). ETH on
  Hyperliquid has 318 days in 2026 against BTC's 321, because WETH's Aave row is missing on 2026-04-19 to 04-21.
- **ETH on Hyperliquid in 2026, with other borrow rates** (A − c): USDT 1.60, Bitfinex fUSD −0.39.

**Hyperliquid 2026 by month** (`results/by_month.csv`, A − c):

| coin | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov (17 d) | sum | t of the monthly mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ETH | 1.91 | −0.65 | −0.09 | −3.01 | 2.65 | −0.47 | 4.14 | 3.33 | 4.25 | 1.28 | −0.28 | 13.06 | 1.71 |
| BTC | 0.60 | −2.24 | −2.64 | −6.82 | −2.14 | 0.36 | 2.95 | 2.01 | 2.12 | 1.76 | 1.26 | −2.77 | −0.29 |

- **ETH's months.** July to September sum to 11.72 of 13.06. The other eight months average 0.17 (t 0.27). Six of
  eleven months are positive. The best month, September, is 0.33 of the sum.
- **BTC.** Seven of eleven months are positive. The sum is negative, through February to May.

**(b) The reverse, for 2025 and 2026, every series.**
- **Days.** 18-77 event days a year, against 18-80 negative-funding days.
- **Events.** 0-1 a year.
- **The largest yearly value** is 0.101% of notional (BTC Binance 2026), against the bar of 0.95%.
  - That bar rests on two assumptions: 0.67 own dollars per notional dollar, and LTV 0.75.
  - The value is an upper bound (perfect foresight), and still about 9x under the bar. So CLOSED does not depend on
    those assumptions.
- **2023-26 in all.** There were 8 events in the four series, five of them BTC on Hyperliquid in July to September
  2023. None is censored.

**Yield line, the yield first.** Own capital, ETH on Hyperliquid, 2026 to 11-17, in sample:

| | %/yr | bp/day | €/day on 2,000 € |
|---|---|---|---|
| Cash (T-bill, `docs/reviews/yields_20261203.md:8-10`) | 4.13 | 1.13 | 0.23 |
| Stake bar (counts venue failure) | 5.55 | 1.52 | 0.30 |
| R(0): long ETH on Aave, short perp at 3x, no borrowing | 5.60 | 1.53 | 0.31 |
| R(0.82): the same, with 0.82 USDC borrowed per own dollar | 6.68 | 1.83 | 0.37 |
| The borrowing's part, R(0.82) − R(0) | 1.08 | 0.30 | 0.06 |

- **Months.** In 2026, 6 of 11 months have A − c > 0. The worst month is April at −3.01: the borrowing's part ran at
  −2.47% a year that month, about −0.68 bp a day.
- **Venue risk.** R(0) carries no venue or liquidation risk, while the stake bar does. R(0) is 0.01 bp a day above
  the bar, in sample.

## Decision as frozen
- **(a) ALIVE.**
  - ETH on Hyperliquid's 2026 A − c is 1.318, against the bar of 0.71 (PREREG, "Decision"). BTC on Hyperliquid's is
    −0.288.
  - Binance, reported only, is −1.49 (ETH) and −2.21 (BTC) on January to September.
  - Two series could decide, with no multiplicity correction, as the PREREG disclosed.
  - ALIVE buys a forward paper lane with its own PREREG. It does not buy a stake.
- **(b) CLOSED** for BTC and ETH on these two venues. The AL2 row's count, under 50 events a year, also holds (0-1).
- **Forecasts:** F162 0.75, F164 0.72, F163 0.85 and F165 0.85 all resolve 1.

## What it means (read after the run; none of this is the frozen rule)
1. **The frozen bar is passed, and the level it buys is small because b is small.**
   - The bar is per borrowed dollar: A − c = 1.32 ≥ 0.71 holds at any b.
   - At b = 0.82 (LTV 0.60, assumed), the bar is worth 0.16 bp a day on own capital, and the borrowing adds 0.30.
   - The lab's standing overlay bar, 0.39 bp a day on own capital, is a separate yardstick. It needs b ≥ 1.08, which
     is LTV 0.69.
2. **What LTV costs in liquidation risk (assumed).**
   - The liquidation threshold is assumed at 0.83 for WETH; Aave's WETH parameters were not read.
   - With the debt fixed, the Aave leg is liquidated after an ETH fall of 28% at LTV 0.60, and of 17% at LTV 0.69.
     The short perp's gain sits on Hyperliquid, not on Aave, so it does not help unless it is moved in time.
   - PREREG's blind zone: ten or more 3-day falls of 20% or more in 2024-26 (`reels_check`, not re-opened).
   - So the 0.39 bar is reachable only at a leverage that 3-day falls have breached many times. This is unmeasured:
     no rebalancing rule was simulated.
3. **(a) rests on WETH's supply yield.**
   - With the collateral idle (s = 0), ETH on Hyperliquid's 2026 A − c is 0.06.
   - The AL2 row's opposite hypothesis (`docs/reviews/open_questions.md:79`): "lending rates and funding are two prices
     of the same leverage demand, so the spread between them is small once leverage is paid for". It holds in 2026
     without s.
   - What is left: ETH supplied on Aave earns 1.7% a year, and borrowing buys more of it.
4. **2026's ALIVE depends on one quarter, and the spread is decaying.**
   - Without July to September, the 2026 mean is 0.17, and the verdict would be CLOSED.
   - The monthly t is 1.71 on eleven months.
   - ETH on Hyperliquid fell from f 22.12 to 8.54 to 5.99 and A − c 8.80 to 1.82 to 1.32 over 2024-26 (-85% in two
     years).
5. **Why Hyperliquid and Binance differ.**
   - On the matched calendar (January to September 2026), Hyperliquid's funding is about 3x Binance's on ETH (5.77
     against 1.93) and 1.7x on BTC (5.06 against 2.94). Computed after the run with the frozen loader.
   - On Hyperliquid ETH over those 6,552 hours, the rate sits at the interest term, 1.25e-5 an hour, in 50.3% of
     hours. The premium is negative in 89.3%. That is the critic's count, re-run by me.
   - The interest term alone is 10.95% a year. Hyperliquid's level comes from that term partly offsetting a negative
     premium, which is the lab's design gap again, not a borrowing edge.
   - With the same Aave legs, A − c on Binance is negative in 2025 and 2026. Only Binance was tried as the second
     venue.
6. **(b) is closed for BTC and ETH on these two venues.**
   - Event days are frequent (18-77 a year). WETH and WBTC borrow cost less than the USDC supply rate in 2025-26:
     WETH 2.3-2.6% and WBTC 0.35%, against 3.2-4.1% for USDC supply, computed after the run with the frozen
     `derive_b`, not in an output file.
   - Yet only 0-1 runs a year sum past the 20 bp round trip.

## What could invalidate it
- **The decision was not blind.**
  - The 0.71 bar, 2026 only and Hyperliquid only were chosen after the yearly means were seen, as disclosed before
    the freeze.
  - ALIVE was forecast at 0.72-0.75, so the result adds little beyond the arithmetic.
- **The borrow rows are snapshots near 23:00 UTC,** not daily averages, so hourly kink spikes are invisible.
- **APY is used as APR.** With continuously compounded legs, ETH on Hyperliquid's 2026 A gross would be 1.55 instead
  of 1.47. That is +0.08, in ALIVE's favour; computed after the run.
- **The DefiLlama series are third-party aggregations of Aave v3 Ethereum Core.** They were checked only through the
  reserve-factor identity: USDC, USDT and WETH in every year. WBTC's 0.50 from 2025 is not checked.
- **The cost is assumed at 20 bp a year.** At 3x cost, A − c is 1.02, still above 0.71.
- **The window ends 2026-11-17,** and November is a partial month at −0.28.

## Blind zones carried from the PREREG (none modelled)
- Liquidation and cross-venue rebalancing (item 2 above).
- The margin earns nothing.
- Basis and oracle against mark.
- Hyperliquid venue risk, Aave contract risk, gas, tax.
- Staking yield (wstETH would raise s).
- Perfect foresight in (b).
- Coins Aave v3 Ethereum does not list (SOL).
- This read can never say "a stake is due".

## Next
- **The forward paper lane for (a) is allowed by the rule. I rank it low and do not start it now.**
  - Its own yield at LTV 0.60 is 0.30 bp a day, 0.06 € a day on 2,000 €.
  - The overlay bar needs LTV 0.69, which a 17% fall liquidates.
  - Its 2026 sign rests on s and on one quarter, and the spread is decaying.
- **The route that could flip it:** wstETH as collateral, whose s includes the staking yield (about 2-3%/yr, assumed).
  - This is the register's AL1 (looped LST carry, from reel 24 on 12-14), not a new idea. I first wrote it as new
    here and found AL1 afterwards.
  - AL1 noted the Aave borrow history as "not held", which is no longer true since 12-15.
  - It still needs the wstETH staking series, Aave's wstETH LTV and threshold from Aave's own page, and a premise
    check on wstETH's depeg risk.
- **(b) is closed for BTC and ETH on Hyperliquid and Binance.** SOL stays open in the AL2 row, through a venue that
  lends SOL.
