# FINDINGS: pick_costs_v1 (R542). R541's re-choice clears cash at the stake's leg size; R275's best book clears zero, not cash

**Verdicts at $250 per order** (frozen reading rule, `PREREG.md`):

| Book | Threshold set | Imputed cost (bp/leg-side) | Cash level | Break-even | Verdict |
|---|---|---:|---:|---:|---|
| NW_GH (R541's yearly NW picks, 2024-25) | as measured | **16.67** | 23.0 | 30.9 | **CLEARS_CASH** |
| R275_BEST (gate+hyperliquid L14d th5% K20) | shrunk 0.48 | **17.17** | 1.3 | 23.0 | **CLEARS_ZERO** |

- **Run:** 2026-12-04, from PREREG sha256 `6d92fafa…`; `run` verified all seven frozen inputs and refused a second
  run. `results/summary.json` and `results/leg_costs_primary.csv` hold the numbers.
- **What the verdicts mean.** At the €2,000 stake's leg size, R541's re-choice pays today's taker cost and still
  beats the USD cash hurdle on the two measured passes. R275's fixed best book keeps a positive net at today's cost
  but does not beat cash after the 0.48 shrink. Neither is a forward result: the menu was chosen with hindsight,
  2026 carries 43% of R541's sum, and today's books are not 2024-25 books.
- **Capacity.** $1,000 a leg still clears cash for NW_GH (20.13 bp) and clears zero for R275_BEST (21.07 bp).
  $5,000 fails both (43.59 bp and 47.54 bp against 30.9 and 23.0). The useful size is therefore between $1k and
  $5k per order on these books, before any stress-exit slippage.

## Pass 3 limitation (read this before the verdicts)

The frozen design called for three order-book passes 90+ minutes apart. Passes 1 and 2 (2026-12-03 12:26 and
14:01 UTC) contain 156 Gate and 142 Hyperliquid legs each. **Pass 3 (2026-12-04 12:56 UTC) contains no books:**
`lab.venues.table()` builds its symbol map from the historical `data/` tree, which is absent in this checkout, so
every leg was recorded as missing. The runner's frozen rule requires a leg to be valid in at least two passes, so
the two valid passes still determine every coin cost, and legs absent from either are imputed at the venue's 90th
percentile as the PREREG requires. The verdicts above are the frozen rule's output on those two passes.

Consequences:

- the costs are a **two-pass median**, not the intended three-pass median, and cover two hours of one day;
- legs missing from one of the two valid passes are imputed rather than measured, which is conservative;
- the empty third pass is a data-environment failure, not a market observation, and is recorded as such.

A third valid pass is the obvious robustness check. It needs the historical venue map (or the mapping already
inside passes 1-2) and a new lane id, because R542's runner refuses a second run.

## Costs

| Book | $250 survivors | $250 imputed | 90% coin-bootstrap | $1,000 imputed | $5,000 imputed |
|---|---:|---:|---|---:|
| NW_GH | 14.73 | **16.67** | 15.46-18.02 | 20.13 | 43.59 |
| R275_BEST | 16.08 | **17.17** | 16.34-18.09 | 21.07 | 47.54 |
| NW_2026_HL (Hyperliquid leg only, no verdict) | 12.42 | **12.93** | 11.86-14.10 | 15.72 | 27.44 |

- Median leg cost at $250: **Gate 17.72 bp**, **Hyperliquid 10.52 bp** (half-spreads 7.73 and 5.67 bp).
- By year, NW_GH costs 14.83 bp (2024) and 19.00 bp (2025); R275_BEST 14.90 / 17.77 / 18.60 (2024-26).
- Gate at 5 bp instead of 7.5 bp lowers the two decided books to 15.43 and 15.92 bp; neither verdict changes.
- The five mids flagged over 5% are all 1000-unit contracts (1000BONK, 1000FLOKI, 1000LUNC, 1000PEPE,
  1000SHIB). Their raw price ratio is the expected contract scaling, not a new identity failure.

## What this allows

- **NW_GH CLEARS_CASH:** a forward paper lane of the re-choice rule may be registered at the stake's leg size.
  It is not a money authorization. The forward lane must use the same rule, record its own fills/costs, and keep
  the 2026 concentration and hindsight-menu caveats attached.
- **R275_BEST CLEARS_ZERO:** no cash-clearing claim and no new money lane on this evidence.
- Binance legs remain unmeasured (HTTP 451). NW_2026_HL is a one-leg Hyperliquid figure, not a pair cost.

## Forecasts

| Forecast | Event | P | Outcome |
|---|---|---:|---:|
| F095 | NW_GH CLEARS_CASH at $250 | 0.55 | 1 |
| F096 | NW_GH FAILS at $250 | 0.15 | 0 |
| F097 | R275_BEST CLEARS_ZERO at $250 | 0.75 | 1 |

## Reproduce

`python scripts/run_pick_costs.py fetch --pass 3` then `python scripts/run_pick_costs.py run` (the runner verifies
the frozen PREREG and inputs first). The empty pass 3 is preserved as fetched; it is not replaced.

## Erratum, 2026-12-06 (after the adversarial audit, `docs/reviews/room_20261204/audit_new_code.md`)

- **Table fix.** The "Costs" table above has a header with 6 columns and a delimiter row with 5, so it will not
  render. The numbers are correct: they match `results/summary.json` (NW_GH 14.73 / 16.67 / 15.46-18.02 / 20.13 /
  43.59; R275_BEST 16.08 / 17.17 / 16.34-18.09 / 21.07 / 47.54; NW_2026_HL 12.42 / 12.93 / 11.86-14.10 / 15.72 /
  27.44), as do the Gate and Hyperliquid medians and the by-year figures.
- **Cost multiples.** The PREREG measures taker cost in basis points at three order sizes, not 1x/2x/3x. The 1x/2x/3x
  comparison is R541's: its 2x and 3x correspond to 14 and 21 bp a leg-side. The measured NW_GH cost of 16.67 bp at
  $250 sits between R541's 2x and 3x, and R275_BEST's 17.17 bp likewise.
- **Registry row.** `registry/rounds.csv` still reads `REGISTERED,PENDING` for R542, because rows are append-only and
  are not edited by hand. This FINDINGS file and forecasts F115-F117 are the record of the result.
- **Decision strength.** The primary verdict rests on two valid passes 95 minutes apart and the median of two is
  their mean, so it has no outlier protection. NW_GH's margin to the cash level is 6.3 bp. Treat CLEARS_CASH as
  "not refuted at stake size", not as a measured margin. The coin-bootstrap interval resamples coins, not snapshots.
