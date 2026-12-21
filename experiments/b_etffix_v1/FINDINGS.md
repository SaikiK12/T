# FINDINGS: b_etffix_v1 (R651). The US spot-ETF fixing hour on Binance BTC and ETH perps

**Verdict: NULL.** By the frozen rule gate 0 fails on dev: the primary (BTC, follow the move since the previous
16:00 New York, held over the 15:00-16:00 fixing hour) earns +1.4 bp a day gross (NW t 0.62) and -20.6 bp a day at 2x
taker (NW t -9.03). The holdout (2026-10-01..2026-12-18) stays sealed for a later lane.

- **Registry row:** R651 (trials: 6; program trials 9,785,976 before, 9,785,982 after). Method M951 (links M304).
- **Reproduce:** prereg sha 1706b08fb79f2a868b2497bca62a8e31a48c3ffc2cae63f2d92a397c2d6cf261 (frozen in 59d54ae7a);
  `PYTHONPATH=. .venv/bin/python scripts/run_b_etffix.py dev` (12 s; the script needs the repo root on the path);
  data `docs/provenance/binance_1m.json` (combined sha256 0fef5206…; every opened zip checked against it); per-day
  rows `results/dev_days.csv.gz`, cells `results/dev_cells.csv`, everything in `results/dev_summary.json`, the
  decision in `results/dev_verdict.json`. Tests `tests/test_run_b_etffix.py` (21).
- **Pre-freeze audit:** the counts-only audit that the PREREG cites at `/projects/sandbox/.uv/flows_etf_audit.py` is
  now in `audit/` with its original log (see `audit/README.md`); a rerun from the repo copy gives a byte-identical log.
- **Window:** dev NYSE full trading days 2024-01-11..2026-09-30 (BTC 676, ETH 545 from 2024-07-23); placebos P1
  (weekends and NYSE holidays over the same span: BTC 312, ETH 250) and P2 (NYSE full trading days 2023-01-03 to the
  day before launch: BTC 255, ETH 386). Holdout not read.

## Numbers (dev, Binance USDT-M perp, bp per trade day, one trade a day)
Taker cost 1x = 11 bp a round trip (2 x 5.0 fee + 2 x 0.5 half spread); maker 1x = 4 bp (2 x 2.0, fills assumed).
t = Newey-West, lag 5 calendar days.

| Coin | Cell | n | gross (t) | hit | taker 1x / 2x / 3x | t taker 2x | maker 1x / 2x / 3x | t maker 2x | trimmed taker 2x | halves taker 2x | leave-2-out min taker 2x | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC | (a) long the hour | 676 | -2.44 (-1.09) | 50% | -13.44 / -24.44 / -35.44 | -10.94 | -6.44 / -10.44 / -14.44 | -4.67 | -23.48 | -26.77 / -22.11 | -25.05 | 1.00 |
| **BTC** | **(b) chase (primary)** | **676** | **+1.42 (0.62)** | **49%** | **-9.58 / -20.58 / -31.58** | **-9.03** | **-2.58 / -6.58 / -10.58** | **-2.89** | **-21.46** | **-19.63 / -21.52** | **-21.42** | **1.00** |
| BTC | (c) post-fix reversal | 675 | +1.86 (1.05) | 56% | -9.14 / -20.14 / -31.14 | -11.38 | -2.14 / -6.14 / -10.14 | -3.47 | -17.98 | -17.40 / -22.87 | -20.63 | 1.00 |
| ETH | (a) long the hour | 545 | +1.47 (0.49) | 50% | -9.53 / -20.53 / -31.53 | -6.81 | -2.53 / -6.53 / -10.53 | -2.17 | -20.18 | -19.08 / -21.98 | -21.75 | 1.00 |
| ETH | (b) chase | 545 | -1.92 (-0.59) | 48% | -12.92 / -23.92 / -34.92 | -7.38 | -5.92 / -9.92 / -13.92 | -3.06 | -25.03 | -22.30 / -25.54 | -25.13 | 1.00 |
| ETH | (c) post-fix reversal | 544 | -2.05 (-0.70) | 54% | -13.05 / -24.05 / -35.05 | -8.16 | -6.05 / -10.05 / -14.05 | -3.41 | -20.60 | -23.57 / -24.54 | -25.30 | 1.00 |

Every cell is negative at 1x taker and at 1x maker. The largest gross is +1.9 bp a day (BTC post-fix reversal,
t 1.05). The sd of a day's gross is 57 bp for BTC in the fixing hour (assumed 50 in the PREREG) and 75 bp for ETH.

**Placebo comparison (gross, trade days minus placebo, Welch t):**

| Coin | Cell | trade | P1 weekends/holidays | diff P1 (t) | P2 pre-launch | diff P2 (t) |
|---|---|---|---|---|---|---|
| BTC | (a) | -2.44 | -2.33 | -0.10 (-0.03) | +1.17 | -3.61 (-0.68) |
| **BTC** | **(b)** | **+1.42** | **-4.06** | **+5.48 (1.79)** | **+11.76** | **-10.34 (-1.96)** |
| BTC | (c) | +1.86 | +2.18 | -0.32 (-0.10) | -1.29 | +3.15 (0.73) |
| ETH | (a) | +1.47 | -2.76 | +4.23 (0.93) | +0.56 | +0.91 (0.17) |
| ETH | (b) | -1.92 | +0.63 | -2.55 (-0.56) | +5.93 | -7.86 (-1.47) |
| ETH | (c) | -2.05 | -1.18 | -0.87 (-0.16) | -2.25 | +0.20 (0.04) |

**Gate 0 (primary BTC (b) at 2x taker):** n 676 >= 250 holds; mean -20.58 > 0 fails; NW t -9.03 >= 2.0 fails;
trimmed -21.46 > 0 fails; halves -19.63 / -21.52 > 0 fails; diff P1 t 1.79 >= 1.65 holds; diff P2 t -1.96 >= 1.65
fails. Five of seven conditions fail, so the verdict is NULL; condition 1 holds, so it is not INSUFFICIENT.

**Diagnostics (not scored):**
- Primary by year, gross / 2x taker / 2x maker: 2024 (242 days) +10.5 / -11.5 / +2.5; 2025 (247) -4.2 / -26.2 / -12.2;
  2026 to September (187) -2.9 / -24.9 / -10.9. The only positive year is the launch year, and even there 2x taker
  loses 11.5 bp a day.
- The chase rule was **stronger before the ETFs existed** (2023 trading days +11.8 bp gross, t 2.30, at 1x taker
  +0.8 bp, at 2x taker -10.2 bp) than after them (+1.4). That is the opposite of the mechanism. It is one of 18
  placebo figures and was not a hypothesis, so it is not a finding; a lane on it would need unseen days.
- Binance spot gives the same picture: primary gross +1.58 bp (t 0.69); all six spot cells within -2.6..+2.1 bp on
  trade days.
- Early-close days (reported only; BTC 6, ETH 5): too few to read (BTC (b) +8.6 bp gross, t 0.51).

## Cost sensitivity
Even at 1x maker with free fills, the primary loses 2.6 bp a day and no cell is positive. At taker cost the breakeven
gross would need to be 11 bp (1x), 22 bp (2x) or 33 bp (3x) a day; the largest gross is 1.9 bp.

## What this does not show
- No ETF flow series was available, so the lane tests the price-based proxy (flows chase the move since the last
  NAV), not the flows themselves. A day-of-flow signal published before 15:00 New York does not exist in public data.
- Binance is not a BRR constituent venue. A footprint confined to Coinbase or Kraken spot for seconds would not show
  here, but anything lasting minutes would be arbitraged onto Binance.
- The dev days had been read at hourly resolution by R532 (same window, slope near zero) and R289; this lane's
  primary is a sign-rule cousin of R532's slope and agrees with it.
- Six cells against 9,785,982 program trials; the decision rested on the one primary.

## Next
The lane stops. The holdout 2026-10-01..2026-12-18 stays sealed (gate 0 failed). M304 is closed in its price-proxy
form: the fixing hour shows no drift that pays a retail fee. It would reopen only with a point-in-time daily flow
series (for example a forward scrape of bitbo.io from today) and a flow-sized effect at maker cost.
