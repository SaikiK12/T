# FINDINGS: borrow_carry_v1 (R557), borrow-financed carry and its reverse (AL2)

- **Frozen PREREG:** sha256 ba2f1237…, committed in fe474ab03.
- **Run once:** 2026-12-15 17:13 UTC, `.venv/bin/python scripts/run_borrow_carry.py`. The output is in
  `results/by_year.csv`, `results/by_month.csv` and `results/events_b.csv`.
- **Label:** a measurement on seen data, not a blind test and not a test of money. The yearly means of the inputs were
  seen before the rules were written (PREREG, "Label" and "Decision").
- **The frozen verdicts:**
  - (a) is ALIVE, on ETH on Hyperliquid only.
  - (b) is CLOSED for BTC and ETH on these two venues.
- **(a) hangs on two things:** WETH's Aave supply yield, and one quarter (July to September 2026).
- **What the borrowing adds:** at the leverage Aave allows with a margin of safety, it adds 0.30 bp a day on own
  capital. That is under the 0.39 bp a day overlay bar. This conclusion is read after the run.

## Numbers first
All rows are from `results/by_year.csv` (columns named). Units: %/yr unless marked. A is per borrowed dollar, c = 0.15.
R(0) and R(0.82) are on own capital.

**(a) The loop. 2026 is the deciding year; Hyperliquid decides and Binance is reported.**

| series | year | days | f | s | r (USDC) | A gross | A − c | A − c, s = 0 | A − c at 3x cost | R(0) | R(0.82) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ETH HL | 2024 | 365 | 22.12 | 1.85 | 9.03 | 8.95 | 8.80 | 7.41 | 8.50 | 17.82 | 25.04 |
| ETH HL | 2025 | 365 | 8.54 | 1.88 | 5.84 | 1.97 | 1.82 | 0.42 | 1.52 | 7.66 | 9.15 |
| **ETH HL** | **2026** | **318** | **5.99** | **1.68** | **4.28** | **1.47** | **1.32** | **0.06** | **1.02** | **5.60** | **6.68** |
| BTC HL | 2024 | 365 | 24.17 | 0.08 | 9.03 | 9.16 | 9.01 | 8.95 | 8.71 | 18.03 | 25.42 |
| BTC HL | 2025 | 365 | 10.63 | 0.01 | 5.84 | 2.15 | 2.00 | 1.99 | 1.70 | 7.84 | 9.48 |
| **BTC HL** | **2026** | **321** | **5.64** | **0.01** | **4.37** | **−0.14** | **−0.29** | **−0.29** | **−0.59** | **4.08** | **3.85** |
| ETH Binance | 2025 | 365 | 4.93 | 1.88 | 5.84 | −0.73 | −0.88 | −2.29 | −1.18 | 4.95 | 4.23 |
| ETH Binance | 2026 (Jan-Sep) | 270 | 2.03 | 1.73 | 4.16 | −1.34 | −1.49 | −2.78 | −1.79 | 2.67 | 1.46 |
| BTC Binance | 2025 | 365 | 5.13 | 0.01 | 5.84 | −1.98 | −2.13 | −2.14 | −2.43 | 3.70 | 1.96 |
| BTC Binance | 2026 (Jan-Sep) | 273 | 2.94 | 0.01 | 4.26 | −2.06 | −2.21 | −2.21 | −2.51 | 2.06 | 0.25 |

**ETH on Hyperliquid in 2026, with other borrow rates** (A − c): USDT 1.60, Bitfinex fUSD −0.39.

**ETH on Hyperliquid, 2026 by month** (`results/by_month.csv`, A − c):

| Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov (17 d) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.91 | −0.65 | −0.09 | −3.01 | 2.65 | −0.47 | 4.14 | 3.33 | 4.25 | 1.28 | −0.28 |

- Six of eleven months are positive.
- July to September sum to 11.72 of the eleven months' 13.06. The other eight months sum to 1.34.
- The best single month is 0.33 of the sum.

**(b) The reverse, for 2025 and 2026, every series.**
- Event days per year: 18-77.
- Events per year: 0-1.
- The largest yearly value is 0.101% of notional (BTC Binance 2026), against the bar of 0.95%.
- Over 2023-26 there were 8 events in all four series. Five of them are BTC on Hyperliquid in July to September 2023,
  and none is censored.

**Yield line, the yield first** (own capital; bp a day and € a day on 2,000 €; seen data, in sample, 2026 to 11-17):

| ETH on Hyperliquid, 2026 | %/yr | bp/day | €/day on 2,000 € |
|---|---|---|---|
| Cash (T-bill, `yields_20261203.md:8-10`) | 4.13 | 1.13 | 0.23 |
| Stake bar | 5.55 | 1.52 | 0.30 |
| R(0): long ETH on Aave, short perp at 3x, no borrowing | 5.60 | 1.53 | 0.31 |
| R(0.82): the same, with 0.82 USDC borrowed per own dollar | 6.68 | 1.83 | 0.37 |
| The borrowing's part alone, R(0.82) − R(0) | 1.08 | 0.30 | 0.06 |

- **The borrowing's part** is an overlay on R(0). Its own yield is 0.30 bp a day, under the overlay bar of 0.39.
- **The months:** in 2026, 6 of 11 months have A − c > 0.
- **The worst month** of A − c is April, at −3.01 points a year per borrowed dollar. At b = 0.82, the borrowing's part
  ran at −2.47% a year that month, about −0.68 bp a day.

## Decision as frozen
- **(a) ALIVE.**
  - ETH on Hyperliquid's 2026 A − c is 1.318, against the bar of 0.71.
  - BTC on Hyperliquid's is −0.288.
  - Binance, reported only, is −1.49 (ETH) and −2.21 (BTC) on January to September.
  - By the PREREG, ALIVE buys a forward paper lane with its own PREREG. It does not buy a stake.
- **(b) CLOSED** for BTC and ETH on Hyperliquid and Binance. The AL2 row's count of 50 events a year is also met (0-1).
- **Forecasts:** F162 0.75, F164 0.72, F163 0.85 and F165 0.85 all resolve 1.

## What it means (read after the run; these are not the frozen rule)
1. **(a) rests on WETH's supply yield.**
   - With the collateral idle (s = 0), ETH on Hyperliquid's 2026 A − c is 0.06.
   - The spread between perp funding and the Aave USDC rate is close to zero once the margin is paid for. That is
     the "opposite" hypothesis in the AL2 row, and it holds in 2026 without s.
   - What is left is that ETH supplied on Aave earns 1.7% a year, and borrowing buys more of it.
2. **One quarter carries 2026.** July to September give 11.72 of the year's 13.06 monthly points. The other eight
   months average 0.17, under the 0.71 bar. The PREREG named this blind zone, and the monthly table was written to catch it.
3. **The bar at b = 2 is not reachable on Aave WETH.**
   - The AL2 row's kill line, 0.39 bp a day at two borrowed dollars per own dollar, needs an LTV of
     2(1 + m)/3 = 0.89. That is above Aave's WETH maximum (assumed near 0.80, not read).
   - At the PREREG's b = 0.82 (LTV 0.60), the same A − c adds 0.30 bp a day.
   - The highest b with LTV 0.80 is 1.50, which would add 0.54 bp a day. But that sits at the liquidation edge, and
     the 3x perp short adds its own.
   - So the per-dollar bar was right as algebra, and wrong as a statement of what a client can hold.
4. **Hyperliquid funding is twice Binance's in 2026** (5.6-6.0 against 2.0-2.9%/yr, on January to September for
   Binance).
   - With the same Aave legs, A − c on Binance is negative in 2025 and 2026.
   - This is the lab's design gap again: Hyperliquid's funding has an interest term (L-rows on the floor). It is not
     a borrowing edge.
   - So R(0) at 5.60% is Hyperliquid's floor plus the WETH supply yield. Single-venue carry of that kind sits at the
     stake bar (1.53 bp a day against 1.52) before any venue or liquidation risk.
5. **(b) is closed on the majors.**
   - Runs of negative funding long enough to pay a 20 bp round trip are rare: 0-1 a year since 2024.
   - The coin's borrow cost is below the USDC supply rate in 2025-26 (WETH 2.3-2.6% and WBTC 0.35%, against
     3.2-4.1%). So n > 0 on nearly every negative day: 18-77 event days a year, against 18-80 negative days. Even so,
     the runs are too short (a post-run count from the frozen code, not an output file).

## What could invalidate it
- **The decision was not blind.** The 0.71 bar, 2026-only and Hyperliquid-only were chosen after the yearly means were
  seen (disclosed before the freeze). ALIVE was forecast at 0.72-0.75, so the result adds little information beyond
  the arithmetic.
- **The borrow rows are snapshots near 23:00 UTC,** not daily averages. Hourly kink spikes are invisible. USDC
  utilization was above 0.92 on many 2026 days (a scout's count, not checked).
- **APY is used as APR.** At 1.7-9% the difference is under 0.4 points a year on the levels. It is about 0.05 on
  A − c in 2026 (assumed, not computed).
- **The DefiLlama series are third-party aggregations of Aave v3 Ethereum Core.** They were checked only through the
  reserve-factor identity (USDC, USDT, WETH in every year; WBTC's 0.50 from 2025 is not checked).
- **The 20 bp a year cost is assumed.** At 3x cost, ETH on Hyperliquid's 2026 A − c is 1.02, still above 0.71.
- **The window ends 2026-11-17,** and November is a partial month at −0.28.

## Blind zones carried from the PREREG (none modelled)
- Liquidation and cross-venue rebalancing: the Aave leg and the perp sit on two venues. Ten or more 3-day falls of
  20% or more in 2024-26.
- The margin earns nothing.
- Basis and oracle against mark.
- Hyperliquid venue risk, Aave contract risk, gas, tax.
- Staking yield (wstETH would raise s).
- Perfect foresight in (b).
- Coins Aave v3 Ethereum does not list (SOL).
- This read can never say "a stake is due".

## Next
- **The forward paper lane (a) is allowed by the rule. I rank it low and do not start it now.** It would read
  Hyperliquid funding and Aave rates from 2026-12-15 at executed costs.
  - At a safe LTV its own yield is 0.30 bp a day, which is 0.06 € a day on 2,000 €.
  - Its sign rests on s and on one quarter.
  - The register (AL2) keeps it, with its value and the route that could flip it: wstETH as collateral raises s by
    the staking yield (about 2-3%/yr, assumed). That route needs Aave's wstETH supply and LTV series and a premise
    check on wstETH's own depeg risk.
- **(b) is closed for BTC and ETH.** SOL stays open in the AL2 row through a venue that lends SOL.
