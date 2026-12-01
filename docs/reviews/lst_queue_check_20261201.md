# MA-S1: does stETH trade below the ETH it redeems for by more than the queue's time value? (2026-12-01, 0 trials)

**Question** (`docs/reviews/open_questions.md`, row MA-S1; the scout's report
`docs/reviews/room_20261201/scout_lst_queue.md`). A buyer of stETH at a discount who requests a Lido withdrawal gets
ETH at par after the queue. If the discount exceeds costs plus the queue's time value, the return is locked at entry,
like R335's cash-and-carry.

## What the lab knew
The scout searched for these terms: stETH, Lido, LST, liquid staking, withdrawal queue, redemption, wBETH, rETH and
cbETH.
- No round and no method row on the queue. The nearest row is M073, a wBETH/BNSOL depeg ladder, BLOCKED
  (`registry/methods.csv:74`).
- One sketch put the discount at "0.5% [I, not measured]" (`room_20261125/inventions.md:44-64`).

## The decisive observation: the Curve stETH/ETH pool, daily, 2023-05-01..2026-08-11
- **Source.** The public `prices.curve.finance` OHLC of the main pool (0xDC24…7022), stETH priced in ETH. Stored in
  `data/curve_steth/` (provenance `docs/provenance/curve_steth.json`). The series starts after Shapella opened
  withdrawals in April 2023.
- **Why not CoinGecko.** The scout's CoinGecko series is not used. Its median is 1.0019, and it shows a 0.766 print on
  2026-01-18 and "discount clusters" in December 2025 that the pool does not show: the pool's December 2025 closes are
  1.0002-1.0003.

| Year | Days | Lowest daily low | Median close | Days with low < 0.9975 | Days with close < 0.9975 | Days with low < 0.995 |
|---|---|---|---|---|---|---|
| 2023 (from 05-01) | 245 | 0.99851 | 1.00036 | 0 | 0 | 0 |
| 2024 | 364 | 0.99713 | 1.00035 | 1 | 0 | 0 |
| 2025 | 364 | 0.99975 | 1.00061 | 0 | 0 | 0 |
| 2026 (to 08-11) | 223 | 0.99979 | 1.00021 | 0 | 0 | 0 |

- **The threshold.** 0.9975 is a 25 bp discount: about 20 bp of round-trip cost plus about 5 bp of time value for a
  five-day queue at a 4% T-bill. All of these are assumed (the scout's figures).
- **The 2025 queue.** The July 2025 queue spike (235,728 stETH unfinalized, per the scout's secondary source) left no
  discount in the pool: 2025's lowest daily low was 0.99975.

## Reading
- **For stETH on its main pool, the offer has not existed since withdrawals opened.** In 3.3 years the pool never
  closed a day below a 25 bp discount, and one intraday low touched it, in 2024.
- **The mechanism is open to anyone.** Any ETH holder can redeem, so there is no barrier. The 2022 discounts of 5-7%
  came when no redemption existed.
- **Closed for stETH on the Curve pool.** The data covers the class: stETH, its main pool, and the period since
  redemptions opened.
- **Open, with the route beside it:**
  - thinner LSTs (rETH, cbETH, wBETH, weETH), whose redemptions are slower or gated. data.binance.vision serves
    WBETHETH hourly klines, which answered HTTP 200 on 2026-12-01;
  - a bunker-mode or slashing event, when redemption itself slows. That is a tail, not a supply of offers.
- **The CLAUDE.md lens "Count the chances before falling in love" applies:** one intraday touch in 3.3 years.

## What was not checked
- Intraday depth at the low (the 2024 touch).
- Other pools and venues: Aave, Balancer, CEX STETH pairs.
- The queue series itself; no free API was found.
- Lido's finalization rule.
