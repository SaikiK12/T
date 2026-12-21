# FINDINGS: b_liqlag_v1 (R652). Follow a forced-liquidation burst on one venue with a taker order on the other two

**Verdict: NULL.** By the frozen rule gate 0 fails on dev (primary net -25.5 bp a leg at 2x, day-clustered t -15.1),
so the holdout (2025-07-01..2026-12-01) stays sealed. After a liquidation burst on Bybit or OKX reaches the public
stream, the same coin on the other venues has already moved about 2.5 bp in the forced direction, and over the next
60 s it gives back more than that: the follow grosses -3.6 bp a leg before 10.9 bp of cost at 1x.

- **Registry row:** R652 (trials: 8; program trials 9,785,982 before, 9,785,990 after). Method M952 (links M435,
  M950).
- **Reproduce:** prereg sha e4ea16c12c44e4343bf7081d3ed9dc4c7c9134f4285deb897a87c1bf3e7f2e44 (frozen in 85eb19945);
  `PYTHONPATH=. .venv/bin/python scripts/run_b_liqlag.py dev` (8.5 s on 4 workers; log
  `/projects/sandbox/.uv/logs/flows_liqlag_dev.log`); events from the frozen `scripts/run_b_liqflow.py` (imported);
  data `docs/provenance/tardis_free.json`, every opened file checked against it; per-leg rows
  `results/dev_trades.parquet` (gitignored, sha256 b970dce4… in `results/dev_summary.json`).
- **Pre-freeze audit:** the counts-only audit that the PREREG cites at `/projects/sandbox/.uv/flows_lag_audit.py` is
  now in `audit/` with its original log (see `audit/README.md`); a rerun from the repo copy gives a byte-identical log.
- **Window:** 54 dev first-of-month days 2021-01-01..2025-06-01. Holdout not read.

## Numbers (dev, scored clock: orders on B at the received time + d)
Net is bp per leg (unit size, one leg per event and other venue). t = one-sided calendar-day-clustered (54 clusters).
Orders = all event legs including late ones. Cost at 1x = 2 x B's VIP0 taker fee + entry and exit half spreads.

| K | d s | h s | orders | traded | late | gross | gross sd | cost 1x | net 1x | net 2x | net 3x | t 2x | trimmed 2x | leave-2-days-out min 2x | boot p 2x | max-t p | RW p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | 1 | 10 | 10,454 | 9,137 | 1,078 | +0.02 | 20.0 | 10.90 | -10.88 | -21.78 | -32.68 | -73.5 | -21.91 | -21.98 | 1.00 | 1.00 | 1.00 |
| 0.1 | 1 | 60 | 10,454 | 9,137 | 1,078 | -1.24 | 35.1 | 10.90 | -12.14 | -23.05 | -33.95 | -45.7 | -23.38 | -23.35 | 1.00 | 1.00 | 1.00 |
| 0.1 | 5 | 10 | 10,454 | 9,138 | 1,078 | -0.10 | 16.6 | 10.90 | -11.00 | -21.91 | -32.81 | -94.1 | -21.99 | -22.08 | 1.00 | 1.00 | 1.00 |
| 0.1 | 5 | 60 | 10,454 | 9,138 | 1,078 | -1.35 | 33.4 | 10.91 | -12.26 | -23.17 | -34.07 | -52.8 | -23.52 | -23.39 | 1.00 | 1.00 | 1.00 |
| 1 | 1 | 10 | 1,496 | 1,165 | 304 | -1.10 | 20.2 | 10.93 | -12.03 | -22.97 | -33.90 | -31.4 | -22.53 | -23.64 | 1.00 | 1.00 | 1.00 |
| **1** | **1** | **60** | **1,496** | **1,165** | **304** | **-3.62** | **35.3** | **10.93** | **-14.55** | **-25.48** | **-36.41** | **-15.1** | **-24.50** | **-26.70** | **1.00** | **1.00** | **1.00** |
| 1 | 5 | 10 | 1,496 | 1,165 | 304 | -1.65 | 19.4 | 10.93 | -12.58 | -23.52 | -34.45 | -34.5 | -22.79 | -24.25 | 1.00 | 1.00 | 1.00 |
| 1 | 5 | 60 | 1,496 | 1,165 | 304 | -3.42 | 35.3 | 10.93 | -14.35 | -25.29 | -36.22 | -14.2 | -24.14 | -26.72 | 1.00 | 1.00 | 1.00 |

Primary (bold): 1,165 legs traded; 304 late (152 events received more than 60 s after the exchange time, two legs
each); 26 without a half spread; 1 stale; 0 without an exit. Exchange-day clustered t at 2x: -20.1. All 54 days have
legs. Mean half spread on B: OKX 0.24 bp, Binance 0.42, Bybit 0.50.

**Gate 0, primary at 2x:** legs 1,165 >= 200 (holds); mean -25.48 > 0 (fails); t -15.13 >= 2.0 (fails); trimmed
-24.50 > 0 (fails); leave-two-days-out min -26.70 > 0 (fails); positive pairs 0 of the 4 pairs with at least 20
legs, against 4 needed (fails). The two Binance-as-A pairs (n 2 and 8) cannot count under the 20-leg minimum; both
are positive at 1x and Binance > OKX is +9.5 bp at 2x (see the splits). **NULL.**

## Cost sensitivity (primary)
| | 1x | 2x | 3x |
|---|---|---|---|
| net bp a leg | -14.55 | -25.48 | -36.41 |
| day-clustered t | -8.80 | -15.13 | -21.18 |
| 5% trimmed mean | -13.67 | -24.50 | -35.34 |
| leave-two-days-out min | -15.70 | -26.70 | -37.70 |

No cell is positive at 1x. The best gross of the 8 cells is +0.02 bp (K = 0.1, d = 1, h = 10). Even at zero fees,
the half spreads alone (about 0.7-1 bp a round trip) exceed every cell's gross.

## Splits of the primary (not scored)
| split | n | gross | cost 1x | net 1x | net 2x | net 3x | t 2x |
|---|---|---|---|---|---|---|---|
| Binance > Bybit | 2 | +18.9 | 11.5 | +7.4 | -4.1 | -15.5 | n/a (2 legs) |
| Binance > OKX | 8 | +30.6 | 10.6 | +20.1 | +9.5 | -1.0 | 1.76 |
| Bybit > Binance | 359 | -3.6 | 10.7 | -14.3 | -25.0 | -35.8 | -12.54 |
| Bybit > OKX | 345 | -3.6 | 10.5 | -14.1 | -24.5 | -35.0 | -13.55 |
| OKX > Binance | 251 | -5.7 | 11.0 | -16.7 | -27.8 | -38.8 | -6.98 |
| OKX > Bybit | 200 | -2.7 | 12.0 | -14.7 | -26.7 | -38.7 | -9.54 |
| after forced sells (sell B) | 663 | -7.4 | 11.0 | -18.4 | -29.4 | -40.4 | -16.99 |
| after forced buys (buy B) | 502 | +1.3 | 10.8 | -9.5 | -20.3 | -31.1 | -9.26 |
| BTC | 215 | +0.2 | 10.2 | -10.0 | -20.2 | -30.5 | -11.08 |
| ETH | 343 | -1.4 | 10.3 | -11.7 | -22.0 | -32.2 | -14.20 |
| SOL | 116 | -5.4 | 11.3 | -16.7 | -27.9 | -39.2 | -4.17 |
| XRP | 242 | -4.5 | 11.6 | -16.1 | -27.7 | -39.2 | -11.91 |
| DOGE | 249 | -8.3 | 11.7 | -20.0 | -31.6 | -43.3 | -6.01 |
| 2021 | 618 | -5.3 | 10.7 | -16.0 | -26.7 | -37.4 | -9.78 |
| 2022 | 208 | +2.4 | 11.3 | -8.9 | -20.2 | -31.5 | -6.87 |
| 2023 | 170 | -5.2 | 11.3 | -16.4 | -27.7 | -38.9 | -7.35 |
| 2024 | 107 | -3.8 | 11.3 | -15.0 | -26.3 | -37.6 | -6.18 |
| 2025 (to June) | 62 | -3.0 | 10.5 | -13.5 | -24.0 | -34.5 | -8.57 |
| B = Binance | 610 | -4.5 | 10.9 | -15.3 | -26.2 | -37.0 | -13.28 |
| B = Bybit | 202 | -2.5 | 12.0 | -14.5 | -26.4 | -38.4 | -9.53 |
| B = OKX | 353 | -2.8 | 10.5 | -13.3 | -23.8 | -34.2 | -12.97 |
| B had not yet moved | 84 | -4.4 | 11.2 | -15.6 | -26.8 | -38.0 | -8.50 |
| B had moved | 1,081 | -3.6 | 10.9 | -14.5 | -25.4 | -36.3 | -15.09 |

- **B has already moved by the entry, then reverts.** B's move in the forced direction from the exchange time of the
  burst to the entry (d = 1 s after reception) averages +2.5 bp (median +0.7): +2.3 bp after Bybit bursts, +2.8 after
  OKX bursts, +8.5 after the 10 Binance-as-A legs. The 60 s follow after that loses 3.6 bp gross. Arbitrage has
  carried the move to B before the public stream shows the burst, and the move then partly reverts on B, as R650 saw on
  A for forced-sell bursts.
- **Side.** Following forced sells (selling B) loses 7.4 bp gross; following forced buys makes +1.3 bp gross, far below
  10.8 bp of cost. Over all 16 side cells, gross ranges from -7.4 to +1.3 bp. The rebound after forced sells is
  the same post hoc observation as R650's forced-sell side: this lane imports R650's detector, so both read the same
  burst events, and B's price moves almost one for one with A's. It does not confirm R650 independently.
- **"B had not yet moved"** (84 legs) is no better: -4.4 bp gross.
- **Reception lag** (exchange-clock diagnostic: orders at A's exchange time + d, which no one can place): primary gross
  -3.8 bp (n 1,163, net 2x -25.6). Removing the stream's lag does not help: the follow has no gross at 1 s after the
  exchange time either.
- **Binance as A** (10 legs on 3 days) is the only positive split: +28 bp gross, +17.5 bp net at 1x, t 2x 1.0. The
  Binance stream arrives in about 11 ms, so it is the only source here that might beat the arbitrage. With 10 legs
  this is an anecdote from an unscored split, and Binance's forceOrder snapshot after 2021-04-27 suppresses most of its
  bursts, so these files cannot test it further.
- Per-leg gross sd at 60 s is 35 bp (the PREREG assumed 30).

## Program context
8 trials against 9,785,990 program trials. Every cell is negative at 1x, so the max-t and Romano-Wolf p values are
1.00 everywhere and the multiplicity correction has nothing to correct.

## What this does not show
- **Faster reception.** A co-located desk reading the venues' own liquidation feeds (or inferring the burst from A's
  trade tape in milliseconds) is not modelled. The exchange-clock diagnostic at t + 1 s is already negative, so the
  window, if any, is under one second.
- **Binance-led bursts.** The Binance stream is fast but its liquidation history after 2021-04-27 is a 1 s snapshot,
  so only 8 K = 1 Binance events exist on dev. A live recorder of Binance `!forceOrder@arr` would not fix the
  suppression either.
- **Maker entry on B.** Not tested; a passive order on B in the forced direction is filled only when B moves
  against it, the same adverse selection R650 met on A.
- **Spread** comes from taker vwaps in 100 ms bars (0.2-0.5 bp), small next to 10-11 bp of fees.
- **Order-transit latency** (added after review v1). The taker entry is priced at B's mid at exactly the receive time
  plus d, with no order trip and no market-data delay on B's bars. That flatters the follow; it cannot rescue a gross
  of -3.6 bp.

## Next
- The lane stops here; the holdout stays sealed for a later lane on the same files.
- The cross-venue half of M435 is closed on history for the public-stream clock. A follow-up needs sub-second
  information (venue-own liquidation feeds or A's trade tape), which the live raw-tape recorder could provide for
  Bybit-led bursts on Binance; this replay says the expected gross after 1 s is negative.
