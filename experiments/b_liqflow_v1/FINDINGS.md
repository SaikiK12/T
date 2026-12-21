# FINDINGS: b_liqflow_v1 (R650). A delayed passive fade of forced-liquidation bursts

**Verdict: NULL.** By the frozen rule gate 0 fails on dev (primary net -15.5 bp a trade at 2x, t -3.34), so the
holdout (2025-07-01..2026-12-01) stays sealed for a later lane. A passive order that fades a liquidation burst a few
seconds after the stream shows it earns about zero gross (-0.1 bp a trade on the primary) and loses the fees.

- **Registry row:** R650 (trials: 12; program trials 9,785,964 before, 9,785,976 after). Method M950 (links M435).
- **Reproduce:** prereg sha e7c5f36211a76730db9fbeede0337ab3c1ec550e4b2ee1d6351469457e898359 (frozen in 95f62515f);
  `PYTHONPATH=. .venv/bin/python scripts/run_b_liqflow.py dev` (the script needs the repo root on the path; 8 s on 4
  workers); data `docs/provenance/tardis_free.json` (combined sha256 532bcf4d…; every opened file checked against
  it); per-trade rows `results/dev_trades.parquet` (gitignored, sha256 in `results/dev_summary.json`).
- **Pre-freeze audits:** the counts-only audits that the PREREG cites at `/projects/sandbox/.uv/flows_b_audit*.py`
  are now in `audit/` with their original logs (see `audit/README.md`). audit2 and audit3 rerun from the repo copy
  give byte-identical logs; audit1 matches except its K lines, because it ran before KS was set to (0.1, 1).
- **Window:** 54 dev first-of-month days 2021-01-01..2025-06-01. Holdout not read.

## Numbers (dev, scored clock: orders at the received time + d)
Net is bp per filled trade (unit size). Per day = sum of trade nets / 54 days. t = one-sided calendar-day-clustered
(54 clusters). Fill rate = filled / all events (late events included in the denominator).

| K | d s | h s | events | filled | fill rate | gross | cost 1x | net 1x | net 2x | net 3x | t 2x | trimmed 2x | leave-2-days-out min 2x | boot p 2x | RW p 2x | net 2x per day |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | 1 | 30 | 5,415 | 3,739 | 0.69 | -0.95 | 7.61 | -8.56 | -16.17 | -23.78 | -19.53 | -16.02 | -16.99 | 1.00 | 1.00 | -1,120 |
| 0.1 | 1 | 300 | 5,415 | 3,739 | 0.69 | -0.81 | 7.60 | -8.41 | -16.02 | -23.62 | -9.35 | -12.46 | -17.01 | 1.00 | 1.00 | -1,109 |
| 0.1 | 5 | 30 | 5,415 | 3,675 | 0.68 | -1.23 | 7.60 | -8.82 | -16.42 | -24.02 | -22.29 | -16.14 | -17.23 | 1.00 | 1.00 | -1,118 |
| 0.1 | 5 | 300 | 5,415 | 3,673 | 0.68 | -0.88 | 7.59 | -8.47 | -16.06 | -23.65 | -9.31 | -12.87 | -17.11 | 1.00 | 1.00 | -1,092 |
| 0.1 | 10 | 30 | 5,415 | 3,637 | 0.67 | -1.42 | 7.60 | -9.01 | -16.61 | -24.21 | -19.08 | -16.37 | -17.46 | 1.00 | 1.00 | -1,119 |
| 0.1 | 10 | 300 | 5,415 | 3,629 | 0.67 | -1.40 | 7.59 | -8.99 | -16.57 | -24.16 | -10.20 | -13.43 | -17.57 | 1.00 | 1.00 | -1,114 |
| 1 | 1 | 30 | 770 | 420 | 0.55 | -0.14 | 7.75 | -7.89 | -15.63 | -23.38 | -9.31 | -15.81 | -16.98 | 1.00 | 1.00 | -122 |
| 1 | 1 | 300 | 770 | 419 | 0.54 | -2.79 | 7.70 | -10.50 | -18.20 | -25.91 | -4.23 | -14.49 | -20.03 | 1.00 | 1.00 | -141 |
| 1 | 5 | 30 | 770 | 410 | 0.53 | +0.42 | 7.73 | -7.31 | -15.04 | -22.76 | -7.76 | -16.05 | -16.88 | 1.00 | 1.00 | -114 |
| **1** | **5** | **300** | **770** | **408** | **0.53** | **-0.14** | **7.68** | **-7.82** | **-15.49** | **-23.17** | **-3.34** | **-13.35** | **-18.77** | **1.00** | **1.00** | **-117** |
| 1 | 10 | 30 | 770 | 411 | 0.53 | -0.30 | 7.73 | -8.03 | -15.77 | -23.50 | -8.71 | -16.78 | -17.94 | 1.00 | 1.00 | -120 |
| 1 | 10 | 300 | 770 | 409 | 0.53 | -1.94 | 7.70 | -9.65 | -17.35 | -25.05 | -3.64 | -15.90 | -20.48 | 1.00 | 1.00 | -131 |

Primary (bold), events: 408 filled, 181 unfilled, 152 late (received more than 60 s after the exchange time), 29
without an exit (day end). Exchange-day clustered t at 2x: -3.91. Per-trade gross sd 87 bp (the PREREG assumed 40).

**Gate 0, primary at 2x:** fills 408 >= 200 (holds); mean -15.49 > 0 (fails); t -3.34 >= 2.0 (fails); trimmed
-13.35 > 0 (fails); leave-two-days-out min -18.77 > 0 (fails); positive venues 0 of 3 (fails). **NULL.**

## Cost sensitivity (primary)
| | 1x | 2x | 3x |
|---|---|---|---|
| net bp a trade | -7.82 | -15.49 | -23.17 |
| day-clustered t | -1.69 | -3.34 | -5.00 |
| 5% trimmed mean | -5.73 | -13.35 | -20.97 |
| leave-two-days-out min | -11.10 | -18.77 | -26.43 |

No cell is positive even at 1x, and no cell has a positive gross above 0.42 bp. The cost at 1x averages 7.7 bp
(fees 7.0-7.5 bp plus half spreads of 0.34 bp on OKX, 0.46 on Bybit, 1.61 on Binance).

## Splits of the primary (not scored)
| split | n | gross | net 1x | net 2x | net 3x | t 2x |
|---|---|---|---|---|---|---|
| Binance | 8 | -59.6 | -68.2 | -76.8 | -85.5 | -3.96 |
| Bybit | 207 | +2.4 | -5.5 | -13.5 | -21.4 | -3.55 |
| OKX | 193 | -0.4 | -7.8 | -15.1 | -22.5 | -2.19 |
| fade forced sells (buy) | 224 | +6.1 | -1.6 | -9.3 | -17.0 | -3.04 |
| fade forced buys (sell) | 184 | -7.7 | -15.4 | -23.0 | -30.7 | -2.42 |
| BTC | 73 | +0.2 | -7.1 | -14.5 | -21.8 | -4.79 |
| ETH | 122 | -0.1 | -7.4 | -14.8 | -22.2 | -3.87 |
| SOL | 35 | +4.4 | -3.3 | -10.9 | -18.6 | -0.95 |
| XRP | 87 | +0.4 | -7.5 | -15.5 | -23.4 | -3.09 |
| DOGE | 91 | -2.8 | -10.9 | -19.0 | -27.1 | -0.94 |
| 2021 | 222 | +0.1 | -7.5 | -15.2 | -22.9 | -1.81 |
| 2022 | 61 | -7.9 | -15.7 | -23.6 | -31.4 | -4.89 |
| 2023 | 66 | +4.1 | -3.5 | -11.1 | -18.7 | -2.39 |
| 2024 | 34 | +0.4 | -7.3 | -14.9 | -22.5 | -2.38 |
| 2025 (to June) | 25 | +4.2 | -3.2 | -10.6 | -18.1 | -1.63 |

- **Side.** Over all 12 cells, fading forced sells (buying after long liquidations) has gross between -0.9 and +6.1 bp
  and fading forced buys between -9.1 and -0.8 bp. This is the opposite of R206's hourly reading on Gate (long
  cascades continue, short squeezes revert), and both are below the 7.7 bp cost. The best side cell (K = 1, d = 5,
  h = 300, fade forced sells) nets -1.6 bp at 1x. It was not scored, and it would be a selection from 24 side cells.
- **Reception lag** (the exchange-clock diagnostic: the same orders at exchange time + d, which nobody could place).
  The primary gross is -0.7 bp (n 423, net 2x -16.1, t -4.67): Bybit -0.9, OKX +1.9, Binance -59.2. Arriving
  1-8 s earlier (the Bybit and OKX median event lags) does not change the result. The stream's lag is not what kills the
  fade. The fade has no gross to begin with.
- **Lag distribution at events** (local - exchange time, ms, p50/p95): Binance 11/278 (K 0.1); Bybit 1,111 and 8,019
  at K 0.1 and 1, with an hours-long tail in 2021; OKX 2,270 and 3,314. The 60 s cut removed 152 of 770 K = 1 events
  and 541 of 5,415 K = 0.1 events.

## Program context
12 trials against 9,785,976 program trials. Every one of the 12 cells is negative at 1x, so the multiplicity
correction has nothing to correct: Romano-Wolf p is 1.00 in every cell.

## What this does not show
- **Order-transit and market-data latency** (added after review v1). The decision time is on the receive clock but
  the limit price and the fill test use exchange-clock bars with no delay: a trade stamped at or before T counts as
  received by T, and the order rests from exchange time T. Both flatter the rule. A NULL stays NULL, but a later
  maker lane must add an explicit delay (at least the per-venue print-lag floor plus an order round trip) to the
  limit price inputs and to the fill start.
- **Queue position.** A fill needs a strict trade-through, so fills that a front-of-queue maker would get at the
  touch are missed. Those are the less adversely selected fills. A queue-aware replay needs book data (Tardis
  `book_snapshot_25` or `incremental_book_L2` first-of-month days, not fetched).
- **Maker rebates or VIP tiers.** At 0 bp maker and 2-3 bp taker (VIP or market-maker programs), the cost at 1x is about
  3 bp. The best scored cell's gross is +0.4 bp, so the lane would still lose.
- **Binance.** The post-2021-04-27 forceOrder snapshot suppresses most Binance liquidations. Only 8 primary events
  are left, so this lane does not test Binance.
- **Days.** First-of-month days only (54). Intraday clustering is handled by the day cluster. The days are not a
  random sample of volatile days.
- **Spread.** The spread comes from taker vwaps in 100 ms bars, not a quoted book. It is small (0.3-1.6 bp) next to
  the fees, so its error does not change the sign.

## Next
- The lane stops here. The holdout stays sealed and can serve a later lane on the same files.
- M435's live Bybit tape has the same economics. A lane there would need a reason to expect gross above about 8 bp
  that this replay did not find, for example book-depth conditioning or queue-front fills.
- The forced-sell side's +6 bp gross at 300 s on K = 1 is a post-hoc observation from 24 unscored side cells. It does
  not support a new lane on its own.
