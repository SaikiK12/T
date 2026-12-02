# M047 discovery: the perp-spot convergence trade on Binance, 2021-2023 only (2026-12-02)

M047 ("basis-premium arbitrage": short the perp and buy spot when the premium exceeds the round trip) was BLOCKED for
"spot klines for top-50" (`registry/methods.csv:48`). `data/spot_1h` has held 482 Binance spot pairs since
2026-10-20 (`docs/provenance/spot_1h.json`), so the blocker was stale (`docs/reviews/room_20261202/audit_blocked_a.md`).
It is the trade of He, Manela, Ross and von Wachter (HMRW), whose net Sharpe at the high fee tier is 3.27 (BTC) to
6.63 (BNB) on Binance 2020-01..2024-03, with the average deviation down "almost 80%" after 2022 (arXiv 2212.06888,
PDF p.44 and p.30, checked by me on the PDF).

**This is a discovery read** (2021-01..2023-12; nothing from 2024 on was read). The scripts ran from the session
scratchpad, so their paths point there; they are kept here as the record.

## Design (`fermi.py`)
- Basis b = perp close / spot close − 1, Binance hourly klines (`data/klines_1h`, `data/spot_1h`), at each hour's
  close.
- Enter (short perp, long spot) when b > c; exit when b ≤ 0 or after 72 hours. Funding received while open
  (`data/fundingRate`). Cost per round trip 19 bp (retail-like: both legs, both sides), 30 bp at c = 50 bp.
- `trades_lag`: signal at close i, entry at close i+1, exit one close after the exit signal. This is the version to
  read; the same-close version flatters the trade.
- Not HMRW's exact rule: they use the impact-price premium sampled every 5 seconds, a clamp-adjusted target
  (ρ = 0, not b = 0), both sides (short spot when ρ < 0), and maker fees.

## Numbers
**Ten liquid coins, one-hour lag, c = 30 bp, cost 19 bp** (`byyear.py`):

| Year | Trades | Mean per trade | Winners |
|---|---|---|---|
| 2021 | 338 | +54.4 bp | 82% |
| 2022 | 8 | −20.8 bp | 0% |
| 2023 | 0 | — | — |

**Per coin, 2021-2023, one-hour lag** (c 20 / 30 / 50 bp): every coin positive. BTC +51.5 / +71.2 / +98.3 bp per
trade on 23 / 7 / 2 trades. Almost all of these trades fall in 2021 (table above).

**Every spot-paired perp with the same symbol, 2022-2023, c = 30 bp, one-hour lag** (`wide2023.log`):

| Year | Trades | Mean | Median | Winners |
|---|---|---|---|---|
| 2022 | 1,494 | −1,371 bp (delisting blow-ups) | −19.0 bp | 31% |
| 2023 | 2,320 | +14.8 bp | −13.4 bp | 31% |

The 2023 trades concentrate in illiquid or dying coins. Several of the coins with the largest gains have a median
hourly perp volume of $0.00M, so their basis is a stale price, not a tradable gap.

## Reading (discovery; decides nothing)
- At retail cost, the convergence trade on Binance is a 2021 phenomenon. After 2021 the liquid coins give it almost
  no chances (8 in 2022, 0 in 2023 at 30 bp), and the wide universe loses the cost on the median trade.
- This matches HMRW's decay (−80% after 2022) and the lab's own carry decay (`docs/reviews/approach_20261124.md`
  §4d).
- **What this does not close** (rule 5):
  - HMRW's exact version: clamp-adjusted target, impact-price premium, both sides, maker fees. It still showed
    deviations in 2023-24 (their Table 6 by year).
  - Validation 2024-01..2026-09, which was not read.
  - Venues other than Binance, where premiums are wider (the lab's carry books pay on thin venues).
- **Next on this rung, if chosen:** a frozen test on 2024-26 of the clamp-adjusted two-sided rule at maker cost, on
  coins with a volume floor. The expected P(PASS) is low: no chances on the liquid coins since 2022, and a
  negative median elsewhere.
