# FINDINGS: maker_seconds_v1 (R544). Half of R543's first-candle fills never happened: Kraken's candles open at the previous trade

**Verdict: INCOMPLETE** (frozen rule, `PREREG.md`, sha f58fef3d, frozen and pushed in `ca9ed9a7`; data pinned in
`dd53ec14` before the run).
- 136 of the 259 targets (53%) have no execution through their limit in the first candle, though R543's candle says
  there was one. The frozen rule allows at most 10% of targets bad.
  - The code's own count is 164 (63%): it also counts as bad the 28 stale targets that had no through print after 00:00.
- **Registry:** R544, 0 trials (a measurement). Run once on 2026-12-03, about 14:47 UTC.
- **Data:** 254 windows of Kraken executions in [t0 − 5 min, t0 + 5 min): none capped, none without data, one page
  each, at most 143 executions in a window.
- **Forecasts:** F104 (kept part at 5 s > 2.31 bp; 0.76) and F105 (kept is the main part; 0.54) did not happen.
  F106 (stale share > 0.20; 0.00) happened, at 0.2008.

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
- **All candles:** this holds for 477,848 of 477,848 non-empty five-minute candles on the 68 thin coins.
  - Example: PF_BOMEUSD, 2026-08-24, sell limit 0.0011924.
  - The 00:00 candle reads open and high 0.001200, the 23:50 candle's close.
  - Every execution after 00:00 was at 0.0011913 or lower.
- **The 136 disagreeing targets:**
  - in every one, the candle's extreme on the limit's side equals its open;
  - the open was through the limit, and the close was not;
  - the open comes from a trade a median of 40 minutes before 00:00.
- **The 36 stale targets:** the extreme equals the open in 89%, and the previous trade is a median of 5 minutes old.
- **The 87 kept targets:** the extreme equals the open in only 20%.
- **The mark is live; the old trade is the stale price.** Kraken's contract page (read on the page, 2026-12-03):
  "Calculation: Index Price + EMA_30seconds(Impact Mid Price - Index Price)"; "The premium for perpetual contracts is
  capped at 1%" (support.kraken.com/articles/4844359082772; `docs/reviews/room_20261203/reader_kraken_mark.md` C1-C3).
  - The hourly mark open is within 14 bp of the live mark at the first print (above).
  - A limit at mark × (1 ∓ hs) therefore sits near the live book, and a trade from 40 minutes earlier says nothing
    about whether the book was past it at 00:00.
  - **For the 136, no trade after 00:00 reached the limit, so a resting order would not have filled.** R513 and R543
    counted each one as a fill at the limit.

**How large this can be for R513 as a whole** (a candle-only bound, after the run, with R513's rules and k 1; the
script is copied as `results/openonly_bound.py`):
- **The flag.** An "open-only" fill is one whose only through candle is the first non-empty candle at or after the
  order's arrival, where the extreme equals the open and the close is not through. A real trade at exactly the open
  price would make it a true fill, so this is an upper bound.
- **Calibrated on the 259 by executions.**
  - 181 are flagged, and 164 (91%) of them had no execution through the limit after 00:00.
  - Of the 78 not flagged, none lacked a through print.

| Cell (k 1) | Orders | R513 level as run | Open-only fills | Level with them as misses |
|---|---|---|---|---|
| H 1 h, lat 0 | 12,376 | +8.23 bp | 1,207 (9.8%) | −0.68 bp |
| H 1 h, lat 5 min | 12,376 | +2.80 | 1,104 (8.9%) | −5.98 |
| H 6 h, lat 0 (R513's decided cell) | 12,376 | +4.91 | 806 (6.5%) | −8.29 |
| H 6 h, lat 5 min | 12,376 | +0.30 | 822 (6.6%) | −13.86 |

The levels as run reproduce R513 and R543 to the second decimal. Scaled by the calibration (91%), R513's decided
saving would be about **−7.1 bp**. That scaling is assumed: the 259 are not a random sample of the 806.

## What it means
- **R543's "first print of the t0 candle" was not a print after 00:00.** It was the candle's open: the last trade
  before 00:00, carried forward. R543's diagnostics (the 196 of 259 and the "first trade" gap of 35 bp) describe the
  last trade before the decision, often tens of minutes old, not the market at the decision.
  `experiments/maker_latency_v1/FINDINGS.md` carries a dated correction.
- **R513's maker saving is very likely an artifact of the candle convention.**
  - Its fill rule credits a fill whenever the last trade before the order's first candle was past the limit, even if
    no trade after the order ever reached it.
  - Removing the flagged fills turns every cell negative. The 91% calibration says most flags are true.
  - This is a bound and a calibration, not a frozen measurement. **R545 measures it on executions**: each flagged
    fill's first candle is checked trade by trade, and R513's own PASS rule is applied.
- **R514 (forward, sealed) uses the same candle rule.**
  - Its fill rule counts candles starting at or after the snapshot (`scripts/forward_passive_kraken.py:159-160`), and
    the first of them opens at the last trade before it.
  - Its read should be taken only beside a re-evaluation on executions (R546, frozen before that read).
  - Its journal was not opened.
- **The part that is real:** a bot resting within seconds of 00:00 keeps about 1.4-1.6 bp of R543's drop (79-87
  orders with a real print through the limit after it arrived). That is a third of the drop, and it sits on top of a
  level that R545 may remove.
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

   So the executions hold every price the candle shows except the carried open. The volume units of the candles and
   the executions differ (median ratio about 6,000), and I did not reconcile them.
3. **The book at 00:00 is unseen.** For the 36 stale targets, the book may still have been past the limit at 00:00,
   which makes the order marketable (a taker fill at a better price), not a miss. They are reported apart.
4. **One quarter, one decision hour, seen targets** (as R543).
5. **Five seconds is assumed** for a retail bot; the curve gives the others.
