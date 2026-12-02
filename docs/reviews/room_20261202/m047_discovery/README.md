# M047 discovery: a simplified perp-spot convergence trade on Binance, 2021-2023 only (2026-12-02)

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
- **A simplified variant, not HMRW's rule.** They use the impact-price premium sampled every 5 seconds, a
  clamp-adjusted target (ρ = 0, not b = 0), both sides (short spot when ρ < 0), and maker fees.
- Rows are shifted as hours. `spot_1h` has holes in 273 files (23,133 hours, `docs/provenance/spot_1h.json`); the ten
  liquid coins miss 14 to 134 hours in 2021-23 (critic's count), so their result holds; the wide run is unchecked.

## Numbers
**Ten liquid coins, one-hour lag, c = 30 bp, cost 19 bp** (`byyear.py`):

| Year | Trades | Mean per trade | Winners |
|---|---|---|---|
| 2021 | 338 | +54.4 bp | 82% (not saved; from the run's output) |
| 2022 | 8 | −20.8 bp | 0% |
| 2023 | 0 | — | — |

**Where the 2021 money came from** (`split.py`, the same 338 trades): the basis leg gives **+16.1 bp**, below the
19 bp cost, and the funding collected while short the perp gives **+57.3 bp**. Median holding 30 hours; 30% of trades
hit the 72-hour cap. **So the 2021 gain is funding income** (perp-spot carry entered when the premium is high), not
convergence.

**Per coin, 2021-2023, one-hour lag** (c 20 / 30 / 50 bp; from the run's output, not saved): every coin positive.
BTC +51.5 / +71.2 / +98.3 bp per trade on 23 / 7 / 2 trades. Almost all of these trades fall in 2021.

**Every spot-paired perp with the same symbol, 2022-2023, c = 30 bp, one-hour lag** (`wide2023.log`):

| Year | Trades | Mean | Median | Winners |
|---|---|---|---|---|
| 2022 | 1,494 | −1,371 bp (delisting blow-ups) | −19.0 bp | 31% |
| 2023 | 2,320 | +14.8 bp | −13.4 bp | 31% |

The 2023 mean is positive (+14.8 bp) but the median is −13.4 bp. Five coins with a median hourly perp volume of
$0.00-0.14M (BTS, RAY, SC, CVC, TLM) give 408 trades and more than the whole 2023 total (critic's arithmetic from the
log). Whether their basis is a stale quote (zero-volume or unchanged bars) is not tested.

## Reading (discovery; decides nothing)
- On ten liquid coins at 30 bp, this variant found no entry after 2021 within 2021-23 (8 in 2022, 0 in 2023), and
  its 2021 gain was funding income, not convergence. The wide universe's median trade loses about the cost.
- The fall in chances matches HMRW's fall in the mean absolute deviation (about −80% after 2022). Their trade's
  zero-cost Sharpe stayed high in 2022-23 (BTC 37.85 and 15.37, Table 6) at a much smaller deviation, with maker
  fees and the clamp-adjusted target, which this variant does not use.
- **What this does not close** (rule 5):
  - HMRW's exact version: clamp-adjusted target, impact-price premium, both sides, maker fees. Its zero-cost
    performance stayed high in 2023-24 (Table 6), and 2024's return was mostly funding (Table 8: 21.44 = price 3.30
    + funding 18.15).
  - Validation 2024-01..2026-09, which was not read.
  - Venues other than Binance, where premiums are wider (the lab's carry books pay on thin venues).
- **Next on this rung, if chosen:** a frozen test on 2024-26 of the clamp-adjusted rule at maker cost, on coins with
  a volume floor, reported as basis and funding separately. P(PASS) assumed about 0.05-0.10 (carry's 16 of 29 are
  in-sample passes; here the liquid coins gave no entry after 2021 and the wide median is negative). Not registered;
  no forecast row until it is.
