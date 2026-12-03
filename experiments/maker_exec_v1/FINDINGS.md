# FINDINGS: maker_exec_v1 (R545). On Kraken's executions, 94-98% of R513's open-only fills were not fills, and no reading reproduces its decided saving; at 1 h the answer depends on the book at 00:00, which no record held here shows

**Verdict: ARTIFACT** (frozen rule, `PREREG.md`, sha 8691e715, frozen and pushed in `beb7187b`; data pinned in
`2a1f57c6` before the run).
- **Decided cell** (H 6 h, lat 0, k 1, 68 thin coins, 91 days). Under the frozen rule, a false fill is a miss, and the
  cell is **−7.78 bp** a leg-side (NW t −3.46). R513 had +4.91 (t 3.03).
- **The bound the frozen rule does not cover** (post hoc, after the critic, `docs/reviews/room_20261203/critic_r545_findings.md`
  row 1). If every false fill's order had been marketable at arrival, it would have been a taker order, with a saving
  of 0. The cell would then be **+2.93 bp (t 1.79)**: WEAK under the PREREG's table, still not R513's PASS.
  - Executions cannot show the book at 00:00, so the truth lies between −7.78 and +2.93.
- **Registry:** R545, 1 trial. Program trials 9,785,838 with R546. Run once on 2026-12-03, about 21:34 UTC.
- **Reproduction:** before any correction, the candle levels equal R513's and R543's to two decimals (8.23 / 2.80 /
  4.91 / 0.30).
- **Data:** 1,921 windows of Kraken executions. None failed, none was capped, and none was empty.
- **Forecasts:**
  - P(ARTIFACT) was written as 0.87 (F110). A literal run of the PREREG's own model gives 0.89, as the PREREG's
    critic found (`PREREG.md:100`); I did not save the run that gave 0.87.
  - P(WEAK) 0.10 and P(H 1 h mean ≤ 0) 0.12 were in the PREREG but not in the registry. They are added with their
    resolutions (F123-F126).

## Numbers (`results/summary.json`, `results/orders.parquet`)
| Cell (k 1, 12,376 orders each) | Fill rate, candles → executions | Open-only fills | Of them false (no execution through after arrival) | Saving as run | **Corrected, false = miss (decided)** | False = taker, all (post hoc bound) | Stale as taker (reported) |
|---|---|---|---|---|---|---|---|
| H 1 h, lat 0 (R514's horizon) | 0.636 → 0.544 | 1,207 | 1,135 (94%) | +8.23 (t 9.49) | **−0.02 (t −0.02)** | +5.51 (t 6.48) | +0.98 (t 0.72) |
| H 1 h, lat 5 min | 0.570 → 0.484 | 1,104 | 1,063 (96%) | +2.80 (t 2.76) | −5.66 (t −3.32) | +0.30 (t 0.29) | −3.38 (t −2.34) |
| **H 6 h, lat 0 (decided)** | 0.852 → 0.789 | 806 | 782 (97%) | +4.91 (t 3.03) | **−7.78 (t −3.46)** | +2.93 (t 1.79) | −6.59 (t −3.11) |
| H 6 h, lat 5 min | 0.831 → 0.766 | 822 | 808 (98%) | +0.30 (t 0.16) | −13.57 (t −5.91) | −1.73 (t −0.95) | −9.95 (t −4.45) |

- **The bound column** comes from `results/marketable_bound.py`, run on the saved orders and windows after the
  critic. It is a post-hoc reading, not a decided cell.
- **What the executions say about marketability** (post hoc, decided cell).
  - For 59 of the 782 false fills, a trade printed within 60 s after arrival, on the far side of the limit (above a
    buy limit, below a sell limit). So the best quote was outside the limit at that moment, and the order was not
    marketable then.
  - For the rest, the first trade after arrival came at a median of 17 minutes (p90 2.8 h). Reading only the 59 as
    misses and the others as taker gives +2.09 bp (t 1.25).
- **By side, decided cell, corrected:** buys −7.19 bp (t −1.48), sells −8.37 bp (t −1.95). Negative in sign on both,
  neither decided.
- **Share of days positive, decided cell:** 0.74 as run, 0.49 corrected.
- **Fills and misses, decided cell, corrected:** 9,762 fills average +28.75 bp; 2,614 misses average −144.22 bp.
- **R543's paired drop** (lat 0 minus lat 5, H 6 h): +4.62 as run, +5.78 corrected (t 8.38).
- **The flag's precision** on the full set is 97% at the decided cell, higher than the 91% on R544's selected 259.
- **Stale as taker.** A false fill counts as a taker order (saving 0) when the previous non-empty candle ended less
  than 5 minutes before arrival.
  - That candle's end is a proxy for the last trade, whose true age is at least as long. So the proxy over-marks
    stale fills, and −6.59 is a generous reading.
  - It covers 57 of the 782 false fills (7%; their median proxy age is 55 minutes).

## What it means
- **Measured: the candle rule's fills were mostly not fills.** Kraken's candle opens at the previous close (R544).
  So R513 credited fills from trades made before the order. On executions after the order, 94-98% of the open-only
  fills had no trade through the limit.
- **Not measured: what a false fill's order met at 00:00.** R513's limit is the hourly mark at 00:00 minus the
  coin's half-spread, not a live quote.
  - **If the book sat around the mark,** the limit was at about the bid, the order rested, and a false fill was a
    miss: −7.78 at 6 h, −0.02 at 1 h.
  - **If the book had moved below the mark** (for a buy), the order crossed at once as a taker order: up to +2.93 at
    6 h, +5.51 at 1 h.
  - Kraken's mark follows the book's impact mid within about 30 s (`docs/reviews/room_20261203/reader_kraken_mark.md`).
    On thin books, the top of the book can still sit far from an impact mid, so I cannot rule the second case out.
- **R513's decided cell is not reproduced under either reading.** CONFIRMED needs t ≥ 2; the most favourable
  reading gives t 1.79.
- **At 1 h, the question is open.** The result runs from −0.02 to +5.51 bp.
- **Misses are expensive.** Fills average +28.75 bp and misses −144.22 bp, so the mean depends on how many orders
  miss. This is consistent with adverse selection: an order that is not filled is left behind by a move. It is not a
  measured markout.
- **The failure is the candle open, not the touch rule.** R513 used strict-through fills, which answer the field's
  top-of-queue critique (`docs/reviews/room_20261203/reader_limit_fills.md:119`). What failed is the data field the
  rule read.

## What it changes
- **R513's PASS is superseded** (`docs/reviews/room_20261125/label_caveats.md`). Its decided cell is not reproduced
  in either reading.
  - R543's FRAGILE stands as measured on R513's rule, but that rule reads the carried open.
  - Taker stays the cost model, as it has been since R543.
- **MK3** (`docs/reviews/open_questions.md`):
  - at 6 h, not shown;
  - at 1 h, open between −0.02 and +5.51 bp.
  - **The route that could settle it:** the book at 00:00, rebuilt from Kraken's public order-event history, which
    shows whether each false fill's order was marketable.
- **R514** (forward, sealed) rests at the live best quote, so its orders cannot be marketable at the snapshot. For
  R514, the miss reading is the right one, and R545's analogue at H 1 h is −0.02 bp (SE 1.38).
  - Its read counts only beside R546 (frozen 2026-12-03).
  - The R546 forecasts are updated in new rows (F121, F122, both assumed). P(R546 PASS) goes from 0.30 to 0.15, and
    P(R514 PASS and R546 not) from 0.25 to 0.45.
  - **Why 0.15.** With a mean of 0 and R545's SE, P(t ≥ 2) is about 0.02. The rest is for what R545 did not measure:
    R514's liquid coins and its live quotes.
  - **Why 0.45.** P(R514's candle rule passes) is about 0.55, because its fill rule carries the same open. P(R546
    does not pass, given that) is about 0.85. The product is about 0.47.
- **Carry dossier, rung h.** The Kraken maker leg is not shown at the rung measured (R513's rule on executions). The
  next rungs are the 00:00 book from order events (cheap, public) and a real resting order with its queue (N2, the
  owner's act).
- **R498 (Gate)** reads the trade tape, so the candle convention does not touch it. Its own rule (every taker trade
  at the touch fills resting orders, queue ahead counted) is a separate assumption, not tested here.

## What could invalidate it
1. **The book at 00:00 is unseen.** This is the largest doubt: it moves the decided cell from −7.78 to as much as
   +2.93 (above).
2. **Executions might omit trades.** On R544's 254 windows, each candle's low and high equal the min and max of its
   open and the executions (`PREREG.md`, Data). An omitted trade would be one neither source reports. It would add
   true fills; 1.7-6.0% of the open-only fills were confirmed across the four cells.
3. **The pager.** A page of repeated uids is read as the end of a window (`scripts/run_maker_seconds.py:89-90`), so
   "none failed" rests on that rule. A cut window would hide fills and lower the corrected mean.
4. **The miss cost is R513's:** the drift of the hourly mark to t + H, plus the snapshot taker walk. The mark is not
   a traded price (R543: the live mark sits 14.1 bp from the hourly mark on average). No alternative miss cost was run.
5. **Strict inequality.** A print exactly at the limit never fills, as in R513 (1 of the decided cell's 782 false
   fills had its first print after arrival exactly at the limit).
6. **R513's selection:** 68 thin coins, one quarter (2026-08-17 to 11-15), seen candles, the decision at 00:00 UTC
   only.
7. **Overlap with the calibration.** 182 of the 1,921 windows were also in R544's set of 259, so the 91% there and
   the 97% here are not independent.
8. **Close-only fills** (65 of the decided cell's fills) were not checked on executions. If they are false too, the
   decided mean falls about 0.9 bp (the critic's estimate), which would strengthen ARTIFACT.
9. **No real order was placed** (N2 stays the owner's act). This closes a paper rule, not a measured fill.
