# Critic on R543 FINDINGS (maker_latency_v1), room 2026-12-03

Scope: checks the FINDINGS against summary.json, a recomputation from results/rows_h6.parquet (148,512 rows, H 6 h,
lat 0/5/15, k 0.5-2), the frozen PREREG and run_maker_latency.py. Recomputation scripts are in the session scratchpad
(room_20261203d/recalc.py to recalc4.py). The verdict FRAGILE is applied correctly. The interpretation is where the
trouble is.

## Ranked findings

| # | path:line | quote | problem | fix |
|---|---|---|---|---|
| 1 | FINDINGS.md:31-33 | "The saving R513 measured came from a few orders ... Those 259 orders carry the whole saving." | Wrong decomposition. At lat 0 the 259 contribute +0.59 bp of the 4.91; the other 12,117 orders contribute 4.32 bp at both latencies. At lat 5 the 259 contribute -4.03 bp (their misses), leaving 0.30. They take 4.62 bp away; they do not carry the saving. | Give the split: lat 0 = 4.32 (rest) + 0.59 (259); lat 5 = 4.32 - 4.03. Say "the 259 subtract 4.6 bp when they become misses". |
| 2 | FINDINGS.md:37-42, 58-60 | "Part of it may be the decision price ... Five-minute candles cannot separate this from a real early dip." | The FINDINGS omit the split that bears on it. 196 of the 259 newly missed orders (76%) had the t0 open already past their limit. They carry 3.37 of the 4.62 bp drop (73%). These are not resting fills: a real order at t0 would have executed at the open. The open is the first print at or after 00:00 UTC, so the "real early dip" alternative is weaker than stated. | Add: "196 of 259 (76%) were marketable at placement and carry 3.37 of 4.62 bp." Replace the "cannot separate" sentence with that split. Illustrative only (not a verdict): dropping those 196 gives a drop of 1.25 bp (NW SE 0.24, upper 1.72). |
| 3 | PREREG.md:117-120 | "The rule counts that order only if a later candle also goes through" | The frozen text does not match the code. The code counts a marketable order on the t0 candle alone: `first_fill = bool(through[i0])` (run_maker_latency.py:67) and `sel = inside & (tt >= t0 + lat*60000)` includes i0 at lat 0 (line 69-70). The "about right for the price" claim therefore does not describe the rule that ran. | Record as a deviation between the frozen text and the code in FINDINGS "What could invalidate it". Do not edit the frozen PREREG. |
| 4 | FINDINGS.md:34-36 | "Waiting is then worse than crossing at once: fills that come later come with the price moving against the order" | Compares a delayed maker with an undelayed taker. PREREG.md:67-69 says the verdict is "not a comparison of two delayed orders". A delayed taker's drift is not measured anywhere. "Price moving against the order" for later fills is not in the data: a later fill's cost is fixed at the limit. | "At 15 min the maker saving is -5.7 bp against an undelayed taker; a delayed taker is not measured." |
| 5 | FINDINGS.md:44-46, 51-52 | "R514's design (live quote, H 1 h) is the one this run finds most robust." | The lane tests no live quote. What survives is the horizon: H 1 h keeps 34% of its saving at lat 5 (2.80 / 8.23), H 6 h keeps 6% (0.30 / 4.91). By the lane's own yardstick H 1 h also loses more than half: drop 8.23 - 2.80 = 5.43 bp against half of 8.23 = 4.11 (not decided, the frozen rule is for H 6 h). The claim that the live quote "removes the decision-price gap" is untested here. | "H 1 h keeps 34% at lat 5 (the most of any horizon here), still under half. Whether a live quote removes the decision-price effect is not tested in this lane." |
| 6 | FINDINGS.md:30-33 (missing) vs PREREG.md:96, 100 | prior f1 "10-30%"; M_new "20-155 bp" | Realized inputs fall outside the frozen priors. f1 = 33.8% (above 30%), M_new = 211.5 bp (above 155). The decomposition still holds: 0.852 x 0.338 x (1 - 0.927) x (211.5 + 9.29) = 4.62 bp. The FINDINGS does not say the drop sits near the 60th percentile of the frozen prior (median 3.6, 90% 9.3; PREREG.md:105). | Add a line: "f1 and M_new were above their frozen prior ranges; the drop was in the prior's body." |
| 7 | FINDINGS.md:63-65 | "It is the same in both cells, so it does not bias the drop, only its size." | The miss cost is the drop: drop = 0.852 f1 (1-r)(M + 9.29). A bias in M (drift measured mark to mark, taker walk at $1,000) moves the drop in proportion. "Only its size" is the point. | "It sets the drop's size; any bias in it moves the drop one for one in proportion." |
| 8 | FINDINGS.md:37-40 | "On first-candle fills, the first trade already sits 14.7 bp past the mark on the limit's side" | The +14.7 is a conditional mean, and conditioning on the candle going through the limit shifts it. By side, the first-candle-fill signed gap is 25.9 (buy) and 2.8 (sell), against unconditional 10.1 and -10.1. A shift of 13-16 bp on both sides looks like selection. The informative number is a share: 55.8% of first-candle fills (1,989 of 3,565) had the open past the limit, against an unconditional 42% (buy) and 29% (sell). | Report the share and its baseline, not the mean alone. The 14.7 vs -26.5 contrast is partly mechanical. |
| 9 | FINDINGS.md:35 | "At five minutes' latency the saving is zero" | It is +0.30 bp, NW t 0.16 (SE about 1.8 bp, from summary.json decided.drop/level). The honest phrase is "not distinguishable from zero". | "At five minutes the saving is +0.30 bp (t 0.16), not distinguishable from zero." |
| 10 | FINDINGS.md:6, 5 | "Its lower 95% bound, 3.68 bp" | 4.6158 - 1.96 x 0.48052 (the lab's SE, summary.json decided.drop.se_bp) = 3.674, which rounds to 3.67. The registry (registry/forecasts.csv:103) also says 3.68. My NW SE of 0.478 gives 3.68. Rounding only, not a verdict change. | Use 3.67 (lab SE) or state the SE used. |
| 11 | FINDINGS.md:48-50 | "The December page already reads the costs at 2-3x ... so its mapping does not move." | Not checked here (the December page is not in this room's files). | Keep as stated, or cite the page with path:line. |
| 12 | FINDINGS.md:48 | "the Kraken legs stay at taker cost, R508's 3x line" | Wording: the 3x line is a cost multiple, not "taker cost". PREREG.md:85-87 says "back to the 3x line". | "stay on R508's 3x line" |

## Check 1: numbers (recomputed from rows_h6.parquet and summary.json)

All of these match: 68 coins, 91 days, 12,376 orders; fill 0.852 / 0.831 / 0.803 (lat 0/5/15); saving H 6 h
4.91 / 0.30 / -5.68 (t 3.03 / 0.16 / -2.82); H 1 h 8.23 / 2.80 (t 2.76) / -3.74; placement lat 0 3.53 / 4.91 / 4.68 /
4.76 and lat 5 -1.16 / 0.30 / 0.24 / 0.57; drop 4.62 (my NW SE 0.478; lab 0.4805, t 9.6); drop by side buy 5.08 (SE 0.83),
sell 4.16 (SE 0.79); first-candle share 33.81%; refill 92.73% (3,565 first-candle fills, 3,306 refilled); newly missed
259 = 2.09% of orders (all first-candle fills); miss cost mean 211.5, median 173.6 bp; signed gap +14.72 / -26.53;
coin-days 2,771; mean gap -10.09, median -3.73, mean |gap| 35.28; share |gap| > hs 71.8%; reproduction 24,752 rows.

Decomposition (per order, divided by N = 12,376):
- lat 0 saving 4.914 = rest 4.324 + newly 0.590.
- lat 5 saving 0.298 = rest 4.324 + newly -4.026.
- drop = 4.616 = newly contribution 4.616.
- newly orders: lat 0 saving mean +28.2, lat 5 saving mean -192.4, miss cost mean 211.5 (5% -31, 25% 98, 50% 174,
  75% 294, 95% 585, max 1,867).

Verdict: lower bound 4.616 - 1.96 x 0.4805 = 3.674 > 2.46, so FRAGILE. Level 0.298 > 0, so only the drop clause
applies. Correct under PREREG.md:82-84 and run_maker_latency.py:78-87.

## Check 2: the verdict under the frozen rule

Correctly applied. The reading rule (PREREG.md:48-60) is the paired drop of R513's cell minus the decided cell,
per coin-day, with NW lag 5 and bounds mean +/- 1.96 SE. The code matches (run_maker_latency.py:78-87, 85).
Registry rows F101-F103 record the resolutions (registry/forecasts.csv:102-104).

## Check 3: interpretation

- "The saving R513 measured came from a few orders": overstated. The drop comes from 259 orders (2.1%), but the
  level at lat 0 is 88% from the other orders (row 1). Supported only as "a few orders take away 4.6 bp at 5 min".
- "Those 259 orders carry the whole saving": wrong (row 1). 4.62 against 4.91 is the drop, not the level.
- "Part of it may be the decision price": supported, and understated. 76% of the 259 were marketable at the open (row 2).
- The sign of the decision-price argument is right. I checked it in code (run_maker_latency.py:125): positive means
  the first print is on the limit's side. A buy limit below the mark with an open below the mark gives a positive
  sign, and "a real order there executes at once as a taker at a better price" follows.
- "Waiting is then worse than crossing at once": overstated (row 4).
- "At a 1-hour fallback the saving partly survives latency": supported (34% retained). "the one this run finds most
  robust" for R514's design: not supported (row 5). H 1 h is R514's decided horizon (experiments/passive_kraken_fwd/
  PREREG.md:37-41), so that link is correct.
- "The placement does not rescue it": supported. Lat 5 is flat (-1.2 to +0.6 bp, all within about 1.8 bp SE).

## Check 4: what the FINDINGS say it changes

Proportionate to FRAGILE under PREREG.md:82-89: maker not adopted, carry books back to the 3x line, R514 must report
its first-minute fills. Consistent with the frozen rule. However, row 2 means the FRAGILE mechanism sits mostly in
orders that were marketable at placement, a case the cost model does not treat as a resting order at all. So the
caution is sound, but the reason given (early dips) is not what the data point to. The line about R514's live quote
(FINDINGS.md:51-52) should carry the same caveat as row 5.

## Check 5: what is missing (cheap, on the saved rows)

- Concentration, days: top 5 days carry 25% of the drop; 82 of 91 days have a positive drop; drop without the top 5
  days is 3.65 bp.
- Concentration, coins: top 5 coins (SAND, SYN, STX, NIGHT, DEXE) carry 22%; without them the drop is 3.59 bp.
- Newly missed orders cluster weakly: 60 coins and 82 days. Top 5 days hold 19% (14, 11, 10, 7, 7 orders). Top coins:
  SAND 12, DEXE 11, KAITO 10, MORPHO 7, NIGHT 7 (18%). Top 5 orders hold 9.5% of their miss cost.
- Mean drift of the newly missed orders is 192 bp, against 162 bp for all 2,091 unfilled-at-lat-5 orders. The orders
  that dip into the limit at the open and then run away are the main story, not a few large single moves.
- The split by marketable-at-placement (row 2) and a one-minute-candle or live-quote check are the decisive
  observations the FINDINGS name but do not run. Row 2 is cheap and is on the saved rows.
- Frozen-prior comparison of the realized inputs (row 6).

## What I could not check

- Whether the mark (hourly open) and the trade price differ by a basis, which would make the decision-price gap
  partly an artifact. The mark series was not opened.
- The December page's cost mapping (FINDINGS.md:48-50).
- The P(FRAGILE) = 0.51 simulation (PREREG.md:105-106): the draws were not saved, so I could not reproduce it.
- H 1 h drop and its SE: summary.json holds only the H 1 h cell means, and rows_h6.parquet holds only H 6 h. The
  5.43 bp H 1 h drop is a difference of means, not a paired test.
- The sensitivity drop without the 196 marketable orders (1.25 bp, NW SE 0.24) treats them as having no latency cost,
  which is crude. It shows where the verdict sits; it is not a verdict.
- Whether the first trade at t0 is at the decision instant: the candle open is the first print in the 5-minute bar
  (volume > 0 filter), not the timestamped first trade after 00:00:00.
- Whether the registry's resolution rows (F101-F103) were written by the lab's own tools. I read them only.
- No git command or write was run. Scratch files are in
  /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room_20261203d/.
