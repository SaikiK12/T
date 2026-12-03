# FINDINGS: maker_latency_v1 (R543). R513's resting-order saving rests on the first five minutes: without them it falls from +4.91 to +0.30 bp per leg-side

**Verdict: FRAGILE** (frozen rule, `PREREG.md`, sha 765d753f, frozen and pushed in `01a369c9` before the run).
- The paired daily drop, R513's cell minus the decided cell (lat 5 min, k 1, H 6 h), is **+4.62 bp** (SE 0.48, NW t
  9.6). Its lower 95% bound, 3.67 bp, is above half of R513's saving (2.46 bp).
- At five minutes' latency, the saving is **+0.30 bp** (NW t 0.16), against R513's +4.91 (t 3.03).
- **Registry:** R543, 1 trial. Program trials 9,785,836. Run once on 2026-12-03, about 14:25 UTC.
- **Reproduction:** lat 0, k 1 equals R513's `results/rows.parquet` on all 24,752 thin-coin rows (H 1 and 6 h);
  largest deviation 0.0 bp.
- **Forecast:** P(FRAGILE) was 0.51, derived from stated priors (F100).

## Numbers (from `results/summary.json` and `results/rows_h6.parquet`)
| Quantity | Value |
|---|---|
| Thin coins, days, orders at H 6 h | 68, 91, 12,376 |
| Saving at lat 0 / 5 / 15 min (k 1, H 6 h) | **+4.91 / +0.30 / −5.68 bp** (NW t 3.03 / 0.16 / −2.82) |
| Fill rate at lat 0 / 5 / 15 min | 0.852 / 0.831 / 0.803 |
| Drop, lat 0 minus lat 5 (decided) | +4.62 bp, SE 0.48; buys +5.08 (SE 0.83), sells +4.16 (SE 0.79) |
| Share of fills that came in the first candle (lat 0) | 33.8% |
| Of those, filled again later in the 6 h | 92.7% |
| Newly missed at lat 5 | 2.09% of orders (259); their miss cost 211.5 bp mean, 173.6 median |
| Saving at H 1 h, lat 0 / 5 / 15 min | +8.23 / **+2.80** (t 2.76) / −3.74 bp |
| First trade (open of the t0 candle) against the mark at t0 | mean −10.1 bp, median −3.7, mean \|gap\| 35.3; \|gap\| above the coin's half-spread on 72% of 2,771 coin-days |
| Signed gap (+ = on the limit's side), first-candle fills / other orders | +14.7 / −26.5 bp |
| Placement at lat 0, H 6 h: k 0.5 / 1 / 1.5 / 2 half-spreads | +3.53 / **+4.91** / +4.68 / +4.76 bp |
| Placement at lat 5, H 6 h | −1.16 / +0.30 / +0.24 / +0.57 bp |

The drop's decomposition checks: 0.0209 × (211.5 + 9.29) = 4.6 bp.

**Where the saving sits** (per order, over all 12,376; corrected after the critic, `docs/reviews/room_20261203/critic_r543_findings.md`, row 1, and recomputed by me):

| Orders | Saving at lat 0 | Saving at lat 5 |
|---|---|---|
| the 12,117 others | +4.32 bp | +4.32 bp |
| the 259 newly missed | +0.59 bp (each about +28) | −4.03 bp (each about −192) |
| all | +4.91 bp | +0.30 bp |

- Of the 259, **196 (76%) had the first print of the t0 candle already past their limit;** they carry 3.37 of the
  4.62 bp drop. Over all first-candle fills, 55.8% had that open past the limit, against 42% (buys) and 29% (sells)
  of all orders (the critic's count; the 196 and 3.37 recomputed by me).
- **Concentration** (the critic's counts): the five largest days carry 25% of the drop (82 of 91 days positive;
  without them 3.65 bp); the five largest coins 22% (without them 3.59 bp).

## What it means
- **The saving is not carried by a few orders; it is exposed to them.** 98% of the orders save about +4.3 bp at any
  latency up to five minutes. The other 2% (259) filled in the first candle, and were followed by large moves away
  from the limit, so each costs about 212 bp when missed. Five minutes of latency turns them into misses, and they
  subtract 4.0 bp from the average. The maker saving is fragile because its misses are fat-tailed.
- **At five minutes' latency the saving is not distinguishable from zero** (+0.30 bp, t 0.16); at fifteen it is
  −5.7 bp (t −2.8). That is a delayed resting order against a taker with no delay; a delayed taker is not measured.
- **Most of the drop points to the decision price, not to resting.** The hourly mark sits far from the traded price
  on these thin coins (mean |gap| 35 bp, larger than the half-spread on 72% of days). For 196 of the 259, the first
  print after 00:00 was already past the limit (3.37 of the 4.62 bp). If the market was already there at the
  decision, a real order executes at once as a taker, and R513's taker benchmark, which assumes the market sits at
  the mark, overstates what crossing would have cost. The candle's first print can come seconds or minutes after
  00:00, so the candles cannot say whether the market was there before the decision. R544 reads the executions
  around 00:00 to settle it (`experiments/maker_seconds_v1/`).
- **The placement does not rescue it.** Resting deeper (k 1.5-2) changes little at lat 0 and nothing at lat 5.
- **At a 1-hour fallback the saving partly survives latency:** +2.80 bp (t 2.76) at lat 5, 34% of +8.23, against 6%
  at 6 h. By this lane's yardstick H 1 h also loses more than half (a drop of 5.43 bp, a difference of means, not
  decided). H 1 h is R514's decided horizon; R514 places from the live best quote, which this lane does not test.

## What it changes
- **The maker route is not adopted** in any cost model. For the carry books, the Kraken legs are read at the measured
  taker cost (R508 near its 3x line), not at the 2x line R513 suggested
  (`experiments/passive_kraken_v1/FINDINGS.md:55-58`). The December page already reads R508's real costs at 2-3x its
  1x assumption (`docs/reviews/december_decision_20261125.md`, §1), so its mapping does not move.
- **R514's read** (sealed; read on its date, not before) must report its own first-minute fills before its saving is
  used, as R543's frozen rule says.
- **MK1** (`docs/reviews/open_questions.md`): the queue premise was answered by reasoning before the run (L086);
  latency is answered here. Open: the decision-price share, which needs a book snapshot at each decision (R514 has
  one) or one-minute candles.

## What could invalidate it
1. **Five minutes is coarser than a bot's latency.** A bot in the book within seconds of 00:00 UTC keeps every lat-5
   fill and part of the first candle's. Its saving lies between +0.30 and +4.91 bp. One-minute candles would place
   it; they were not fetched.
2. **The decision instant.** All decisions are at 00:00 UTC. If prints cluster at that minute for a reason specific
   to the hour, another decision time could differ.
3. **Seen window, one quarter** (2026-08-17..11-15), falling prices; buys and sells both drop (+5.08 and +4.16 bp).
4. **The miss cost** is R513's (each order's own drift to H, plus the taker cost at a snapshot's $1,000 walk). It
   sets the drop's size: a bias in it moves the drop in proportion.
6. **My priors were outside the result.** The forecast assumed a first-candle share of 10-30% and a miss cost of
   20-155 bp; the run gave 33.8% and 211.5 bp (refill 92.7%, inside 50-95%). The forecast's FRAGILE (0.51) held for
   reasons partly outside its ranges.
7. **The frozen pre-mortem (item 2) speaks of an order arriving late.** At lat 0 the code, as R513's rule, counts an
   order already marketable at t0 as a maker fill at its limit on the first candle (`scripts/run_maker_latency.py:67-70`).
   That is the case the 196 orders above raise.
5. **No real fills.** Neither cell is a real order (N2 is the owner's act).

## Correction (2026-12-03, after R544; the verdict and the numbers above are unchanged)
- **"The first print of the t0 candle" is not a print after 00:00.** A Kraken trade candle opens at the previous
  non-empty candle's close (477,848 of 477,848 consecutive pairs of candles on the 68 thin coins). The "first trade (open of the t0
  candle)" row and the 196 of 259 describe **the last trade before 00:00**, a median of 5-40 minutes old, not the
  market at the decision (`experiments/maker_seconds_v1/FINDINGS.md`).
- **So R513's rule, and this lane's lat-0 cell, count fills that never happened.** For 136 of the 259 newly missed
  orders, no execution in the first five minutes reached the limit (and no later candle did); the only through price was the carried open. FRAGILE stands as
  measured on R513's rule, but the rule itself is in doubt. R545 re-measures R513 on executions.
- **Item 7 above** (an order already marketable at t0) is mostly this: the order was not marketable at 00:00. The
  last trade, tens of minutes old, was past the limit, while the live mark (index plus a 30-second average of the
  book's premium) sat near the book.
