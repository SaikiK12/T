# FINDINGS: nq_absorb_v1 (R558), absorption at key levels on one week of NQ (reel 26)

**Verdict (frozen rule): WEAK.**
- **At 15 minutes,** the fade nets +3.70 bp a trade at MNQ costs. Its t is 2.12, below the 2.24 bar (Bonferroni over two
  horizons).
  - The iid one-sided sign-flip test (p 0.009) and the band (4 of 5 cells) are the other two gates, and both pass. Without
    the Bonferroni factor (t ≥ 1.96), the frozen rule would have read PROMISING. The verdict therefore rests on a gap of
    0.12 in t; it is a near miss, not a pass.
- **The day structure weakens it further.** The net t with errors clustered by day is 1.51, and an exact sign flip of whole
  days gives p 0.125 one-sided (0.25 two-sided).
- **One day carries it.** 12-04 makes 75% of the 15-minute total, and the longs carry it.
- **At 1 minute** there is nothing (−0.22 bp).
- **The reel's size (5 bp at 15 minutes) is neither confirmed nor rejected.** The point estimate is 4.2 bp gross, and the
  upper end of the interval is 7.6 bp.
- **The reel's "key level" part is not measured.** Only 7 of 72 events sat at a volume-profile node, this round's proxy
  for a key level.

**Files.**
- PREREG `experiments/nq_absorb_v1/PREREG.md`: sha 29552177, frozen and pushed in 36b80f48 before the run.
- Runner pinned at 3aa06aae.
- Outputs: `results/summary.csv` (one row per cell, horizon, set, fees and cost multiple), `results/events.csv` and
  `results/run.log`.
- Post-run diagnostics, which are not part of the decision: `experiments/nq_absorb_v1/post_run.py`, output in
  `results/post_run.txt`.

## Numbers (primary cell: W 10 s, 99th percentile, MNQ fees at 1x unless written)
| row | n | gross bp (SE) | gross t | sign-flip p (iid, one-sided) | day-clustered SE | net bp (t) | hit | source |
|---|---|---|---|---|---|---|---|---|
| 1 min, all | 73 | +0.29 (0.74) | 0.39 | 0.350 | 0.59 | −0.22 (−0.30) | 0.48 | summary.csv:2 |
| 5 min, all | 72 | +2.19 (1.07) | 2.04 | 0.021 | 1.21 | +1.68 (1.57) | 0.57 | summary.csv:30 |
| **15 min, all** | **72** | **+4.20 (1.74)** | **2.41** | **0.009** | **2.47** | **+3.70 (2.12)** | **0.57** | summary.csv:58 |
| 15 min, MNQ 2x | 72 | | | | | +3.20 (1.84) | | summary.csv:59 |
| 15 min, MNQ 3x | 72 | | | | | +2.70 (1.55) | | summary.csv:60 |
| 15 min, NQ fees 1x | 72 | | | | | +3.84 (2.20) | | summary.csv:61 |
| 15 min, at a volume-profile node | 7 | +10.37 (6.35) | 1.63 | 0.063 | 6.08 | +9.90 (1.56) | 0.86 | summary.csv:62 |
| 15 min, off a node | 65 | +3.54 (1.81) | 1.96 | 0.027 | 3.17 | +3.03 (1.68) | 0.54 | summary.csv:66 |
| 15 min, shorts (absorbed buyers) | 39 | +1.19 (2.43) | 0.49 | 0.312 | 3.25 | +0.69 (0.29) | 0.54 | summary.csv:70 |
| 15 min, longs (absorbed sellers) | 33 | +7.76 (2.39) | 3.24 | 0.001 | 2.66 | +7.26 (3.03) | 0.61 | summary.csv:74 |
| 15 min, RTH 14:30-20:59 UTC | 35 | +5.16 (2.77) | 1.86 | 0.034 | 3.40 | +4.74 (1.71) | 0.57 | summary.csv:78 |
| 15 min, overnight | 37 | +3.30 (2.19) | 1.51 | 0.070 | 2.56 | +2.72 (1.25) | 0.57 | summary.csv:82 |

**The decision line** (`results/run.log:111`) reads: "1 min n 73 net -0.223 bp t -0.30 flip p 0.3498, band 0/5 > 0; 15 min
n 72 net 3.702 bp t 2.12 flip p 0.0093, band 4/5 > 0 -> WEAK".
- The sign-flip p in the runner is one-sided, which matches the PREREG's one-sided 1.25%. The PREREG's Decision section
  does not say "one-sided" for it.
- **The reel's size at 15 minutes:** the upper end of the 95% interval is 7.62 bp for all events and 22.82 bp at a node
  (n 7); neither rejects 5 bp.
- **Overlap:** 5 pairs of short and long trades were open at the same time at 15 minutes.

**The day structure, 15 minutes, gross** (`results/post_run.txt`):

| test | value |
|---|---|
| net t, errors clustered by day (five clusters) | 1.51 (gross 1.70) |
| exact sign flip of whole days (32 sign patterns), one-sided / two-sided p | 0.125 / 0.25 |

- Under the day structure, the iid gates would fail: t 1.51 is below 2.24, and p 0.125 is above 0.0125.
- With five days, this week cannot tell a fade from a run of lucky days.

**The band:** the other five cells, mean net at MNQ 1x, all events.

| cell (W s, pct) | n | 1 min | 5 min | 15 min (t) | source |
|---|---|---|---|---|---|
| 10, 99.5 | 51 / 50 | −0.10 | +2.50 | +3.86 (1.76) | summary.csv:86, 90, 94 |
| 30, 99 | 32 | −0.27 | +1.34 | +4.01 (1.29) | summary.csv:98, 102, 106 |
| 30, 99.5 | 25 | −1.04 | +0.53 | +3.25 (0.85) | summary.csv:110, 114, 118 |
| 60, 99 | 21 | −1.91 | −0.82 | −0.31 (−0.08) | summary.csv:122, 126, 130 |
| 60, 99.5 | 12 | −1.61 | −0.72 | +7.72 (1.54) | summary.csv:134, 138, 142 |

- The cells share many events with the primary and with each other, so 4 of 5 is not independent support.
- One of the four positive votes comes from a cell of 12 events.

**By day, 15 minutes, primary cell, MNQ 1x** (`results/post_run.txt`):

| day | n | gross bp | net bp | net sum bp | $ on 1 MNQ | longs: n, mean move bp | shorts: n, mean move bp | NQ move, points |
|---|---|---|---|---|---|---|---|---|
| 11-30 (from 12:00 UTC) | 13 | +6.12 | +5.63 | +73.2 | +397 | 7, +1.10 | 6, −11.97 | +220 |
| 12-01 | 15 | −2.45 | −2.90 | −43.6 | −240 | 5, +7.37 | 10, +7.36 | +336 |
| 12-02 | 12 | −0.47 | −0.95 | −11.4 | −63 | 4, −0.96 | 8, +0.23 | −296 |
| 12-03 | 14 | +3.97 | +3.49 | +48.9 | +267 | 7, +10.78 | 7, +2.83 | +396 |
| 12-04 | 18 | +11.66 | +11.08 | +199.5 | +1,078 | 10, +14.00 | 8, −8.74 | −696 |
| week | 72 | | | +266.5 | +1,440 | | | |

- **Columns.** "Mean move" is the raw mid move after entry: a long gains when it is positive, a short when it is
  negative. "NQ move" is the mid from the first to the last minute of each day in the tape (11-30 from 12:00 UTC).
- **One day.** 12-04, −696 points on about 27,000 (about −2.6%), gives 199.5 of the 266.5 bp (75%). Three days of five are positive. 10 of the
  33 longs fall on 12-04.
- **Drift check** (diagnostic, after the result):
  - The week's mean 15-minute move is −0.02 bp. By day: +1.07, +1.65, −0.89, +1.45, −2.94.
  - The fade's gross minus each day's mean move, signed, is +4.34 bp: iid t 2.48, day-clustered t 1.75.
  - Drift does not explain the mean. But the drift is estimated from the same five days, so this cannot separate a fade
    from a regime.
  - On 12-04 both sides won (longs +14.0 bp, shorts +8.7) on a falling day.
- **Bug hunt** (diagnostic, after the result, because the result pleases):
  - The spread paid per round trip at 15 minutes is 0.25 to 1.875 points (`results/post_run.txt`; none below one tick).
  - The gross median is +3.30 bp, and the mean trimmed by 7 trades a tail is +3.55, against a mean of +4.20.
  - Without the top three trades, the mean is +2.61 bp. The three largest gross trades are +43.9 bp (12-03), +43.0
    (12-01) and +35.9 (12-04).

## The yield line (the owner's frame: in sample, one week, not a pass, not a money figure)
- **Assumption:** 1 € ≈ 1.15 $, so the 2,000 € stake ≈ 2,300 $.
- **Per trade at 15 minutes:** +3.70 bp of notional net. On one MNQ (about 54,500 $ notional, about 24x the stake), that is
  about +20 $ a trade.
- **Per day:** about 16 trades. In that week, +1,440 $ over 4.5 trading days is about +320 $ a day on one MNQ, about
  +280 €, or about 1,400 bp of capital a day.
- **Spread of the days:** three days of five were positive. The worst day (12-01) was −240 $ (about −10% of the stake),
  the best (12-04) +1,078 $.
- **Risk:** the 15-minute SD per trade is about 14.8 bp (SE 1.74 × √72), about 81 $. A day of 16 trades swings about
  ±320 $, about 14% of the stake.
- **Cash** pays 1.13 bp a day, 0.23 € a day on 2,000 € (`docs/reviews/yields_20261203.md:8`).
- **That week's number is not an estimate of the edge.**
  - Halving it (Thorp) gives about +1.85 bp a trade.
  - The leverage alone (about 24x on 2,000 €) means one bad week can wipe out the stake: four days like 12-01 in a row is
    about −42%.
- **In-sample Bayes floor (Harvey;** this is not a forward look):
  - The gross z of 2.41 gives a minimum Bayes factor exp(−2.41²/2) = 0.055.
  - With π 0.05 (the PREREG's prior), P(null) ≥ 0.51. With the micro base rate π 0.14, P(null) ≥ 0.25.
  - On the net t of 2.12, P(null) ≥ 0.67 at π 0.05.
  - Every floor is above 10%, so the result buys a second sample, not money.

## What it means
- **1 minute: nothing** (gross +0.29 bp, sign-flip p 0.35).
  - In RTH, NQ prints about 1,026 trades a minute, so the field's 30-trade horizon (Frey and Sandås) is about 1.8 s
    here (`results/post_run.txt`).
  - At 1 minute after a 1 s delay, neither their continuation nor the reel's fade shows.
- **15 minutes (the primary): in this week, the fade earned on average.**
  - The split by side is a secondary cut (one of six, not corrected for multiplicity), read after the result.
  - Fading absorbed sellers carried it (+7.26 bp net, t 3.03), and 10 of those 33 trades fall on 12-04. Fading absorbed
    buyers did not (+0.69 bp, t 0.29).
  - Five days, a one-sided split and one day at 75% are consistent with a single regime. The frozen rule calls it WEAK,
    and the day structure calls it weaker.
- **Key levels: not measured.** This round's "key level" is a node of the 12-hour volume profile (an HVN proxy), not the
  trader's own levels.
  - Only 7 events sat at a node. Their numbers lean the reel's way (+10.4 bp gross) with an SE of 6.4 bp.
- **The reel's 5 bp: neither confirmed nor rejected.** The point estimate is 4.2 bp gross, and this week cannot tell 4 bp
  from 7 bp. Forecast F171 (rejected, 0.6) resolves 0.

## What could invalidate this
1. **One regime.** One week of five days, with 75% of the total from one day; the day-clustered t is 1.51.
2. **The refill is a proxy.** tbbo shows one snapshot of the size per trade, so some events may be ordinary heavy
   volume at a local extreme.
3. **The volume floor looks ahead.** It is the week's own percentile (a look-ahead in the threshold, disclosed), which
   puts more events on busy days (18 on 12-04).
4. **Fills are assumed.** MNQ fills are taken at NQ's touch, for 1 lot, with no queue. Clearing and NFA fees are not
   checked; at 3x costs the net is still +2.70 bp.
5. **Events are not independent.** The day-clustered SE is 2.47 bp against 1.74 iid, and 5 short-long pairs overlap.
6. **The primary is the most permissive cell,** chosen on counts.
7. **The key level is a volume-profile node.** The trader's own levels (prior highs and lows, round numbers) were not
   tested.
8. **Some checks came after the result.** The drift check, the day-blocked flip and the bug hunt are diagnostics.

## Forecasts
- F170 (pass, 0.04): resolves 0 (WEAK).
- F171 (the reel's 5 bp rejected at 15 minutes, all events, 0.6): resolves 0 (upper end 7.62 bp).

## Next: the cheapest decisive observation
**A new round with its own PREREG, on weeks the lab has not seen** (its R-number is taken from `registry/rounds.csv`
at the freeze).
- The event rule and the runner's detection stay unchanged.
- The 15-minute fade is the only primary.
- **The bar stays at t ≥ 2.24.** A single horizon would justify 1.96 (one-sided 2.5%), but 1.96 is exactly the bar at
  which this week would have passed, and that choice would be made after seeing the result.
- The sign-flip gate is blocked by day, not iid.
- The by-day and by-side tables are read first.

**Data:** NQ tbbo, quoted for free on 2026-12-15 (`results/quotes_20261215.txt`):
- 11-02 to 11-28: 27.52 $;
- 10-05 to 11-28: 47.22 $;
- 12-07 to 12-13: 5.67 $.

**Power** at t ≥ 2.24 (normal approximation; the in-sample effect is subject to the winner's curse, and Thorp halves it):
- **Four weeks:** about 290 events, SE 0.87-1.30 bp at 15 minutes (this week's SD of 14.8 bp, or the unconditional 17.1 ×
  1.3).
  - At the in-sample +3.7 bp net, the power is 0.73-0.98.
  - At half the effect, it is 0.21-0.45.
- **Eight weeks:** about 580 events, SE 0.61-0.92 bp. The power is 0.96-1.00 at the in-sample effect and 0.41-0.79 at
  half of it.
- At half the effect, only eight weeks give an even chance, so eight weeks (47.22 $) is the purchase that can decide.

**Conditions:** the purchase needs the owner's yes (AGENTS.md: larger acquisitions are the owner's). Until then: no
money, no forward paper lane.
