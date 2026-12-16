# PREREG: R562 nq_round_v1, round NQ levels as first passages (Osler's order clusters on a cheap venue)

- **Registry id:** R562. **Family:** micro (levels with an order-flow mechanism). **Owner's request (2026-12-16):**
  "prédire les absorptions et jeux de ping-pong jusqu'à quitter cette plage, c'est un pari mais avec un coup de boost
  de bonne info" (register row RANGE1; CLAUDE.md rule 17).
- **A pilot.** The ten NQ weeks below were read by R558 and R559 for absorption at volume-profile nodes, never for
  round numbers. A pass earns unseen weeks, never money.

## 0. What the lab and the field know
- **R246** (`experiments/ictlevels_v1/FINDINGS.md:49-58`): on hourly bars of crypto perps, "Round numbers: crossings
  reverse, they do not run"; round levels minus a half-step-shifted grid, post hoc, −10.8 bp/day for a crossing book,
  NW t −3.30, negative every year.
- **R249** (`registry/rounds.csv`, row R249): the same difference on unseen 2024-25 data, +4.8 bp/day, t 2.53, for a
  fade; the book's gross 13.7 bp/day against a taker cost of 13.5. Killed by cost, not by the mechanism.
- **M232** (`registry/methods.csv:233`): the maker version, UNTESTED; "Crypto windows are all read for this idea".
- **R558/R559** (`experiments/nq_absorb_conf_v1/FINDINGS.md`): absorption fades at volume nodes on NQ, fixed 15-minute
  exit, NULL on nine unseen weeks (−0.69 bp net). Not round numbers, not a first passage.
- **Osler**, read in full on 2026-12-16 (FRBNY Staff Reports 125 and 150, EPR 2000; texts in the session scratchpad;
  a reader's report checked line by line on the texts):
  - SR150:515: "the average reversal frequency is 59.3 percent at round numbers and 54.8 percent at arbitrary
    numbers" (dollar-mark), 46 of 58 ten-day intervals;
  - SR150:430: dollar-mark "moves an average 0.061 percent during the 15 minutes after crossing a round number, but
    only 0.054 percent after crossing an arbitrary number";
  - SR150:677-678: "The tendency to reverse course at round numbers remains statistically significant less than
    thirty minutes … the average exchange-rate movement upon crossing a round number remains statistically
    significant for at least two hours";
  - SR125:953: stop-loss buy orders: "7.4 percent … at rates ending between 90 and 99 … 14.4 percent … between 01 and
    10" (just beyond the round number);
  - no cost or net figure in any of the three papers; FX spot 1996-2000.

## 1-6. The page
1. **Question.** Do resting take-profit orders at round NQ prices make a touch reverse more often than at other
   prices, and do stops just beyond make a cross run further, by enough to pay an MNQ round trip?
2. **Mechanism** (copied above, FX): take-profits at the round number, stops 1-10 pips beyond. On NQ it is
   **assumed** that orders cluster the same way at multiples of 50 points. **One feature-only observation supports
   it** (count run, no prices after a touch): with one absolute volume threshold (the round grid's weekly median of
   volume printed at L toward L in the 10 s after a touch, among touches whose level held), 526 round events pass,
   against 165-211 on each placebo grid of the same size. More aggressive volume trades exactly at round prices.
3. **Barrier.** None. Osler is 20 years old and market makers know where orders sit. If it pays, it pays little, and
   the venue's low cost is our only reach.
4. **Fermi and break-even.** NQ about 25,000, so 1 point = 0.4 bp. MNQ round trip 0.49 bp (fee 0.22 + spread 0.27,
   `experiments/nq_absorb_v1/PREREG.md:94-98`). A symmetric first passage at ±20 points that wins with probability
   0.5 + δ grosses 16δ bp. Net ≥ 0 needs δ ≥ 0.031; the net bar of 0.3 bp needs δ ≥ 0.049. Osler's δ is 0.045
   (59.3 − 54.8 points, on a different measure): **the money bar sits at Osler's own size, so the money pass is
   unlikely; the mechanism test is the main return of this cycle.**
5. **What we reach.** Tick trades with the quote before each (tbbo), a one-contract size, a fee 20 times below a
   crypto perp's.
6. **Cheapest decisive observation.** First passages from fresh touches of round levels against six placebo grids on
   held data, read in two minutes.

## Data (sha256 pinned; the runner refuses on a mismatch)
| file | sha256 |
|---|---|
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-01-05T000000Z_2026-01-10T000000Z.csv.zst | SHA_W01 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-02-02T000000Z_2026-02-07T000000Z.csv.zst | SHA_W02 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-03-02T000000Z_2026-03-07T000000Z.csv.zst | SHA_W03 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-04-13T000000Z_2026-04-18T000000Z.csv.zst | SHA_W04 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-05-11T000000Z_2026-05-16T000000Z.csv.zst | SHA_W05 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-06-22T000000Z_2026-06-27T000000Z.csv.zst | SHA_W06 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-07-20T000000Z_2026-07-25T000000Z.csv.zst | SHA_W07 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-08-17T000000Z_2026-08-22T000000Z.csv.zst | SHA_W08 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-09-28T000000Z_2026-10-03T000000Z.csv.zst | SHA_W09 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-11-30T000000Z_2026-12-05T000000Z.csv.zst | SHA_W10 |
| experiments/nq_round_v1/run.py | SHA_RUN |

Each week holds one instrument (count run). Trades only (side A or B), sorted by ts_event.

## Rules (code: `run.py`)
- **Levels.** Round grid: L = 50k points. Placebo grids: L = 50k + o, o ∈ {8, 13, 18, 32, 37, 42}, each at least 7
  points from a multiple of 25.
- **Fresh touch** of L: the first print at L, or the first print past L between two consecutive prints of one
  instrument, after some print at least 20 points from L since the previous touch of L (the first touch needs one
  before it). dirn = +1 when the print before the touch was below L, −1 above.
- **Fades** (fade_s_T): trade against dirn (short after a rise to L). Entry 1 s after the touch print, at the quote
  before the first trade at or after that time (a short sells the bid, a long buys the ask). Stop at L + dirn·s,
  target at L − dirn·T, checked on the exit side of the touch (a short's ask, a long's bid) at every later trade
  row; exit at that quote. (The stop and the target lie on opposite sides, so one quote cannot meet both.) Time
  cap: exit at the quote of the first trade
  at or after entry + 60 minutes. Dropped: a hold spanning a trade gap above 5 minutes, a different instrument at
  exit, a missing quote, or neither barrier before the data ends.
- **Break** (break_5_20): after a fresh touch, the first print 3 points beyond L in the approach direction within 30
  minutes, unless a print 20 points back came first. Entry 1 s after that print, with dirn; stop at L − 2·dirn (5
  points behind the break print), target at L + 23·dirn; same exits.
- **Absorption** (absorb_10_10, the owner's boost): a fresh touch whose level held for 10 s (no print 1 point or
  more beyond L) and where aggressive volume printed at L toward L (buyers on a rise, sellers on a fall) in those
  10 s is at least the round grid's weekly median among such touches. That threshold uses the whole week (a
  look-ahead in the threshold only, as in R558; disclosed) and applies unchanged to the placebo grids. Entry 1 s
  after the 10 s; then fade_10_10's barriers.
- **Returns,** in bp of the entry mid: gross = trade direction × (exit quote − entry quote), touch to touch (the spread
  paid is inside); net at k times the cost = gross − k × fee (0.603 points, MNQ) − (k − 1) × one tick per side.

## Decision (fixed now)
- **Primary:** fade_20_20.
  - **net:** mean net of round events at 1x, with a day-clustered SE.
  - **diff:** per day, the mean gross of round events minus the mean gross of all placebo events; mean, SE and t over
    days.
- **PROMISING** (a pilot: earns unseen weeks, never money): net ≥ 0.3 bp with t ≥ 2.24, and diff > 0 with t ≥ 1.96.
  **MECHANISM:** diff passes, net does not. **NULL:** (net ≤ 0 or net t < 1) and diff t < 1. **WEAK:** otherwise.
- **Secondary, Holm over four on the one-sided diff p:** fade_10_10, fade_5_20 (the convex fade: baseline hit
  s/(s+T) = 0.2), break_5_20 (the convex follow), absorb_10_10. Each reports net at 1x, 2x, 3x and the target-hit
  share against the placebo's.
- **Read before the headline:** the primary by week, with the largest week's share of the total net and the result
  without it; round levels at multiples of 100 against 50 (reported, not decided).

## Power (`power_sim.py` → `power_sim.txt`, calling the runner's `day_t`, `diff_t` and `decide`)
Fifty days of 135 round and 6 × 135 placebo fades, a day shock shared by every fade, a grid-day shock, and in the
third block a grid-week shock (dependence one level above the day pairing):

| δ | P(PROMISING) | P(MECHANISM or better) | P(NULL) |
|---|---|---|---|
| 0 | 0.000-0.000 | 0.035-0.058 | 0.81-0.84 |
| 0.0225 | 0.000-0.010 | 0.64-0.89 | 0.02-0.14 |
| 0.045 (Osler's size) | 0.08-0.20 | 0.99-1.00 | 0.000-0.005 |
| 0.09 | 0.90-1.00 | 1.00 | 0 |

The false alarm of the mechanism read is 3.5-5.8%, above the nominal 2.5%, under week-level dependence. PROMISING
is out of reach below δ ≈ 0.04 by design: the cost sets it.

## Supply
About 135 fresh round touches a day (6,757 in about 50 trading days, count run). Most overlap in time, and one
contract trades one at a time, so a book would take a fraction of them; that is a capacity question for a pass.

## Forecasts (into `registry/forecasts.csv` the same hour)
Base rates (`scripts/base_rates.py`): micro 12% of decided tests pass, charts 0%. The mechanism prior is higher than
the family's because the difference replicated on unseen crypto data (R249) and in FX (Osler): π(δ ≥ 0.02 on NQ)
0.35. π(δ ≥ 0.045) 0.10.

| id | event | p | why |
|---|---|---|---|
| F196 | R562 primary reads MECHANISM or PROMISING | 0.35 | π 0.35 × power about 0.85 + 0.65 × α 0.05 |
| F197 | R562 primary reads PROMISING | 0.05 | π 0.10 × power about 0.3 + the share at larger δ |
| F198 | fade_5_20, round grid: mean net at 1x > 0 | 0.20 | the convex fade needs δ ≥ 0.045 over its 0.2 baseline |
| F199 | break_5_20: diff > 0 (any t) | 0.45 | Osler's runs last two hours, but R246 saw crossings reverse in crypto |

P(PROMISING) is under 10%. The cycle is still worth it: the mechanism read decides whether unseen NQ weeks and the
maker version (M232 on a cheap venue) are worth buying, and it costs two minutes of held data.

## Pre-mortem (it misled because…)
1. These weeks are known for another signal (R559 NULL); a pass here is a pilot only.
2. Fades overlap in time and trend days hit all of them; the diff pairs by day, the net does not see that.
3. Osler's reversal fades within 30 minutes; ±20 points can take longer, diluting δ (fade_10_10 is beside it).
4. A taker entry 1 s late may already be beyond L; barriers are set on L, so s and T shrink or grow per event, the
   same on every grid.
5. Volume clusters at round prices, so a maker would sit deep in a queue there; this test cannot see maker fills.

## Blind zone
- It cannot see maker fills, queue position or effects below δ ≈ 0.02 (power under about 0.7).
- PROMISING is unreachable for δ under about 0.04 at 1x cost.
- A NULL closes the taker fade at these barriers on NQ, not M232, not other venues, not other barriers.
- MECHANISM can be a false alarm 3.5-5.8% of the time under week-level dependence.

## Runner
`run.py` (sha256 above): `--count-only` and `--weeks` refuse after the freeze; the run verifies this file's sidecar
and the 11 pins, writes `results/events.csv.gz`, `results/summary.csv`, `results/primary_by_week.csv`, and prints the
decision. Tests: `test_run.py` (23 hand-computed cases).

**Mutation pass (L116), before the freeze:** 27 single-line mutations of `run.py` on a scratch copy. The first pass
left 11 alive; eight hand-computed tests were added (the 20-point boundary, a partial retreat before a break, a stop at
its exact price, the day-clustered SE value, the fade's and the break's direction and barriers through
`trades_for_week`, the return sign, the inclusive absorption threshold, the one-sided "beyond" check, a first print
of a new instrument at L). Three remain alive and are equivalent: `dist = L - px` (every use is symmetric), the
both-barriers tie (impossible, above), and `diff_bp > 0` beside `diff_t ≥ 1.96` (a positive t implies it).
