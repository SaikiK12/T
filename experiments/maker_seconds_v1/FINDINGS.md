# FINDINGS: maker_seconds_v1 (R544). Half of R543's first-candle fills show no trade through the limit: Kraken's candles open at the previous trade

**Verdict: INCOMPLETE** (frozen rule, `PREREG.md`, sha f58fef3d, frozen and pushed in `ca9ed9a7`; data pinned in
`dd53ec14` before the run).
- 136 of the 259 targets (53%) have no execution through their limit in the first candle, though R543's candle says
  there was one. The frozen rule allows at most 10% of targets bad.
  - The code's own count is 164 (63%): it also counts as bad the 28 stale targets that had no through print after 00:00.
- **Registry:** R544, 0 trials (a measurement). Run once on 2026-12-03, about 14:47 UTC.
- **Data:** 254 windows of Kraken executions in [t0 − 5 min, t0 + 5 min): none capped, none without data, one page
  each, at most 143 executions in a window.
- **Forecasts:** F104 (kept part at 5 s > 2.31 bp; 0.76) and F105 (kept is the main part; 0.54) did not happen.
  F106 was registered as "stale share of the drop > 0.20" with P 0.00 and resolved 1 (0.2008).
  - But the PREREG derived it on the share of targets that are stale (`PREREG.md:83-91`), which came out at 0.139
    (36 of 259): on that quantity it did not happen.
  - The registry row named the wrong quantity, my error (the critic's row 14). It stays as registered, since the
    scorer refuses a second resolution.
- **Corrected after the room's critic** (`docs/reviews/room_20261203/critic_r544_findings.md`, 29 rows: 15 ok, the
  rest applied except row 11, see below).

## Numbers (frozen measurement, `results/summary.json`)
Per order over all 12,376 of R543's orders; 95% intervals from 2,000 bootstraps over days.

| Part, at a bot latency of 5 s | Targets | bp of R543's 4.62 bp drop | Share of the drop |
|---|---|---|---|
| kept (a print through the limit at 5 s or later) | 79 | 1.42 (0.97-1.93) | 0.31 (0.23-0.40) |
| immediate (marketable on arrival) | 8 | 0.13 (0.03-0.28) | 0.03 (0.01-0.06) |
| lost | 0 | 0.00 | 0.00 |
| stale (the last print in the 5 min before 00:00 already through) | 36 | 0.93 (0.51-1.45) | 0.20 (0.13-0.28) |
| **no through print after 00:00** | **136** | **2.13 (1.51-2.83)** | **0.46 (0.37-0.56)** |
| no data | 0 | 0 | 0 |

- **No main part:** no share's interval lies above one half.
- At 0 s, kept is 87 targets (1.56 bp). At 30 s, kept is 56 (0.97), immediate 27 (0.53) and lost 4 (0.06).
- **Recovery curve** (kept only, paired daily against R543's lat-5 min cell, 91 days):
  - 0 s +1.56 bp (t 5.9); 5 s +1.42 (t 5.5); 30 s +0.97 (t 5.4); 120 s +0.34 (t 3.3); 299 s 0.
  - Counting immediate as well: 5 s +1.56; 60 s +1.39; 120 s +0.82.
- **Also:**
  - 76% of windows have no print in the five minutes before 00:00;
  - 1.5% of targets had a through print in the first second;
  - the first through print came at a median of 42 s (10-90%: 7-163 s);
  - the live mark carried by the first execution differs from R513's hourly mark open by a mean 5.6 bp (mean
    |gap| 14.1 bp, n 259).
- The stale part valued at R513's lat-0 level is 0.067 bp (0.04-0.10).

## Why the candles and the executions disagree (measured after the run; not part of the frozen rule)
**A Kraken trade candle opens at the previous non-empty candle's close, not at its own first trade.**
- **All candles:** this holds for 477,848 of 477,848 consecutive pairs of non-empty five-minute candles on the 68
  thin coins (477,916 candles; the critic also found 1,801,660 of 1,801,660 pairs when empty candles are included).
  - Example: PF_BOMEUSD, 2026-08-24, sell limit 0.0011924.
  - The 00:00 candle reads open and high 0.001200, the 23:50 candle's close.
  - Every execution after 00:00 was at 0.0011913 or lower.
- **The 136 disagreeing targets:**
  - in every one, the candle's extreme on the limit's side equals its open;
  - the open was through the limit, and the close was not;
  - the open comes from a trade a median of 40 minutes before 00:00.
- **The 36 stale targets:** the extreme equals the open in 89%, and the previous trade is a median of 5 minutes old.
- **The 87 kept targets:** the extreme equals the open in only 20%.
- **The mark follows the book; the old trade is the stale price** (an inference from Kraken's rule, not a book
  observation).
  - **Kraken's contract page** (my own download of support.kraken.com/articles/4844359082772, 2026-12-03) reads
    "Calculation: Index Price + EMA_30seconds(Impact Mid Price - Index Price)". The same page says "The premium for
    perpetual contracts is capped at 1%".
    - The critic's row 11 placed the cap quote on another article. It is on this one too, so the citation stands.
  - Two older Kraken pages describe the mark differently (`reader_kraken_mark.md` C9, C10): one is the book's mid
    bounded by the index, the other the index plus a premium. All three tie the mark to the book or the index, not
    to the last trade.
  - **The hourly mark open and the live mark** carried by the first execution after 00:00 differ by a mean |gap| of
    14.1 bp (median 7.6, 90th percentile 34, maximum 145; the critic's recomputation).
  - **So, as an inference:** a limit at mark × (1 ∓ hs) sits near the live book, and a trade from 40 minutes earlier
    says nothing about whether the book was past it at 00:00. No book at 00:00 is observed in this lane.
  - **The 136: no execution through the limit in the first five minutes.** In the rest of the 6 h, no candle went
    through either (they are R543's lat-5 misses). Every extreme of those later candles is a trade after 00:00, by
    the open convention.
  - **So a resting order near the book would not have filled.** R513 and R543 counted each one as a fill at the limit.

**How large this can be for R513 as a whole** (a candle-only bound, after the run, with R513's rules and k 1; the
script is copied as `results/openonly_bound.py`):
- **The flag.** An "open-only" fill is one whose only through candle is the first non-empty candle at or after the
  order's arrival, where the extreme equals the open and the close is not through.
  - In such a candle the evidence of a through trade rests on the open. A real trade inside the candle between the
    open and the limit can still exist: 17 of the 181 flagged below had one.
  - So the flag over-includes true fills, and the bound is an upper bound on the damage.
- **Calibrated on the 259 by executions.**
  - 181 are flagged, and 164 (91%) of them had no execution through the limit in the first five minutes.
  - Of the 78 not flagged, none lacked a through print.
- **At lat 5 min the carried open can be a real trade.** It is the close of the 00:00 candle: a trade after 00:00 but
  before the order's arrival.
  - The critic counts 206 of the 822 H 6 h flags of this kind. By R544's own parts, such an order is marketable on
    arrival ("immediate"), not a miss.
  - Kept as fills, the lat-5 cell's bound is about −9.6 bp, not −13.86 (the critic's figure, not recomputed by me).

| Cell (k 1) | Orders | R513 level as run | Open-only fills | Level with them as misses |
|---|---|---|---|---|
| H 1 h, lat 0 | 12,376 | +8.23 bp | 1,207 (9.8%) | −0.68 bp |
| H 1 h, lat 5 min | 12,376 | +2.80 | 1,104 (8.9%) | −5.98 |
| H 6 h, lat 0 (R513's decided cell) | 12,376 | +4.91 | 806 (6.5%) | −8.29 |
| H 6 h, lat 5 min | 12,376 | +0.30 | 822 (6.6%) | −13.86 |

The levels as run reproduce R513 and R543 to the second decimal.
- **Scaled by the calibration** (164/181), R513's decided saving would be about **−7.0 bp**. That scaling is
  assumed: the 259 are not a random sample of the 806.
- **The fill rate of the decided cell** falls from 0.852 to 0.787 without the 806 flagged fills. MK1's break-even
  was 0.822 (`docs/reviews/open_questions.md`).

## What it means
- **R543's "first print of the t0 candle" was not a print after 00:00.** It was the candle's open: the last trade
  before 00:00, carried forward. R543's diagnostics (the 196 of 259 and the "first trade" gap of 35 bp) describe the
  last trade before the decision, often tens of minutes old, not the market at the decision.
  `experiments/maker_latency_v1/FINDINGS.md` carries a dated correction.
- **R513's maker saving is in doubt; its size after correction is not measured here.**
  - Its fill rule credits a fill whenever the last trade before the order's first candle was past the limit, even if
    no trade after the order ever reached it.
  - The bound is negative in every cell, and 91% of the flags checked were false. But the calibration set was
    selected, the flag over-includes, and the lat-5 cell is overstated.
  - **R545 measures it on executions:** each flagged fill's first candle is checked trade by trade, and R513's own
    PASS rule is applied.
- **R514 (forward, sealed) uses the same candle rule.**
  - Its fill rule counts candles starting at or after the snapshot (`scripts/forward_passive_kraken.py:159-160`), and
    the first of them opens at the last trade before it.
  - Its read should be taken only beside a re-evaluation on executions (R546, frozen before that read).
  - Its journal was not opened.
- **Kept, as reported** (the frozen rule names no main part, so the split is reported as it is): at 5 s, 79 orders
  had a real print through the limit after arrival, 1.42 bp, a share of 0.31 (0.23-0.40).
  - For 20 of them, the carried open (the last trade before 00:00, 10-260 minutes old) was also through. If the book
    at 00:00 sat near the mark, as inferred above, they are real fills. If it was still past the limit, they were
    marketable orders.
  - So kept lies between about 1.18 and 1.42 bp (the critic's count).
- **Nothing changes in money:** the Kraken legs have been at taker cost since R543.

## What could invalidate it
1. **The flag's calibration comes from a selected set.** The 259 were filled in the first candle and never again; the
   806-1,207 flagged orders also include orders with no trade in the first five minutes. R545 checks each one.
2. **Executions may omit some trades** (for example, liquidations or block trades, if Kraken reports them elsewhere).
   Checked after the run on the 254 windows:
   - the candle's low equals the minimum of its open and the executions in 254 of 254, and its high the maximum in
     254 of 254;
   - its close equals the last execution in 243 (the other 11 differ by one tick, likely the order of executions in
     the same millisecond).

   So the executions hold every price the candle shows except the carried open. Volumes were not compared.
3. **The book at 00:00 is unseen.** For the 36 stale targets, the book may still have been past the limit at 00:00,
   which makes the order marketable (a taker fill at a better price), not a miss. They are reported apart.
4. **One quarter, one decision hour, seen targets** (as R543).
5. **Five seconds is assumed** for a retail bot; the curve gives the others.
