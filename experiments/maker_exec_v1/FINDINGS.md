# FINDINGS: maker_exec_v1 (R545). On Kraken's executions, R513's resting-order saving is gone: −7.8 bp at 6 h, zero at 1 h

**Verdict: ARTIFACT** (frozen rule, `PREREG.md`, sha 8691e715, frozen and pushed in `beb7187b`; data pinned in
`2a1f57c6` before the run).
- Corrected decided cell (H 6 h, lat 0, k 1, 68 thin coins, 91 days): **−7.78 bp** a leg-side, NW t −3.46, against
  R513's +4.91 (t 3.03).
- **Registry:** R545, 1 trial. Program trials 9,785,838 with R546. Run once on 2026-12-03, about 21:34 UTC.
- **Reproduction:** before any correction, the candle levels equal R513's and R543's to two decimals (8.23 / 2.80 /
  4.91 / 0.30).
- **Data:** 1,921 windows of Kraken executions. None failed, none was capped, and none was empty.
- **Forecast:** P(ARTIFACT) was 0.87 (F110).

## Numbers (`results/summary.json`, `results/orders.parquet`)
| Cell (k 1, 12,376 orders each) | Fill rate, candles → executions | Open-only fills | Of them false (no execution through after arrival) | Saving as run | **Corrected** | Stale as taker (reported) |
|---|---|---|---|---|---|---|
| H 1 h, lat 0 (R514's horizon) | 0.636 → 0.544 | 1,207 | 1,135 (94%) | +8.23 (t 9.49) | **−0.02 (t −0.02)** | +0.98 (t 0.72) |
| H 1 h, lat 5 min | 0.570 → 0.484 | 1,104 | 1,063 (96%) | +2.80 (t 2.76) | −5.66 (t −3.32) | −3.38 (t −2.34) |
| **H 6 h, lat 0 (decided)** | 0.852 → 0.789 | 806 | 782 (97%) | +4.91 (t 3.03) | **−7.78 (t −3.46)** | −6.59 (t −3.11) |
| H 6 h, lat 5 min | 0.831 → 0.766 | 822 | 808 (98%) | +0.30 (t 0.16) | −13.57 (t −5.91) | −9.95 (t −4.45) |

- **By side, decided cell, corrected:** buys −7.19 bp (t −1.48), sells −8.37 bp (t −1.95).
- **Share of days positive, decided cell:** 0.74 as run, 0.49 corrected.
- **R543's paired drop** (lat 0 minus lat 5, H 6 h): +4.62 as run, +5.78 corrected (t 8.38).
- **The flag's precision** on the full set is 97% at the decided cell, higher than the 91% on R544's selected 259.
- **Stale as taker.** In the reported sensitivity, a false fill whose last trade ended less than 5 minutes before
  arrival counts as an immediate taker order (saving 0). It moves the decided cell by +1.2 bp only.

## What it means
- **The resting-order saving on Kraken's thin perps was the candle convention.**
  - Kraken's candle opens at the previous close, so R513 credited fills from trades made before the order.
  - Counted only from trades after the order, the saving at 1 h is zero. At 6 h, a resting order does worse than a
    taker order by 7.8 bp a leg-side.
- **Adverse selection.** An order that rests and is not filled is left behind by a move. Its miss then costs that
  move plus the taker cost. The orders that do fill at a profit are too few to pay for it. This is the field's
  warning about touch-based fills (Lo-MacKinlay-Zhang, `docs/reviews/room_20261203/reader_limit_fills.md`), which
  R513 had appeared to beat.
- **It holds under the stated doubts.**
  - It stays negative when the stale false fills are read as taker orders.
  - It is negative on both sides.
  - The share of positive days falls to one half.

## What it changes
- **R513's PASS is superseded** (`docs/reviews/room_20261125/label_caveats.md`). R543's FRAGILE stands as measured on
  R513's rule, but that rule is wrong. The maker route on Kraken's thin legs is not shown. Taker stays the cost model,
  as it has been since R543.
- **MK3 is answered: no** (`docs/reviews/open_questions.md`).
- **R514** (forward, sealed) uses the same candle rule and is decided at H 1 h, where the corrected saving here is
  zero.
  - Its read counts only beside R546 (frozen 2026-12-03).
  - Before that read, the R546 forecasts are updated in new rows: P(R546 PASS) drops from 0.30 to 0.15, and
    P(R514 PASS and R546 not) rises from 0.25 to 0.45. Both are assumed, from this result.
- **Carry dossier, rung h:** the Kraken maker leg is closed at the rung measured (R513's rule on executions). R498
  (Gate, fills from the trade tape with the queue) is separate and unaffected.

## What could invalidate it
1. **Executions might omit trades.** On R544's 254 windows, the candle equals its open plus the executions, so any
   omission would be one that neither source reports. Such a trade would add true fills, and the 3-6% confirmed
   shows how few the candles' interior holds.
2. **The book at the decision is unseen.** A false fill may have been marketable. The stale-as-taker sensitivity
   covers fills whose last trade is recent, and it stays negative at 6 h.
3. **R513's miss cost** (drift to H plus the snapshot taker walk) sets every correction's size. At 1 h the result is
   zero either way.
4. **One quarter** (2026-08-17 to 11-15), seen candles; the decision at 00:00 UTC only.
5. **Close-only fills** (65 of the decided cell's fills, the pre-freeze critic's count) were not checked on
   executions.
6. **No real order was placed** (N2 stays the owner's act). This closes a paper rule, not a measured fill.
