# PREREG: R562 nq_round_v1, round NQ levels as first passages (Osler's order clusters on a cheap venue)

- **Registry id:** R562. **Family:** micro (levels with an order-flow mechanism). **Owner's request (2026-12-16):**
  "prédire les absorptions et jeux de ping-pong jusqu'à quitter cette plage, c'est un pari mais avec un coup de boost
  de bonne info" (register row RANGE1; CLAUDE.md rule 17).
- **A pilot.** The ten NQ weeks below were read by R558 and R559 for absorption at volume-profile nodes, never for
  round numbers. A pass earns unseen weeks, never money.
- **Revised after the pre-freeze critic** (`docs/reviews/room_20261215/critic_r560.md`, R562 section): the placebo
  grids of the first draft held a round level inside their barriers, and a trade spanning a halt was dropped after
  the fact. Both are fixed below.

## 0. What the lab and the field know
- **The lab's round-number line:**
  - M011 (`registry/methods.csv:12`), round-number levels as stop-run magnets, TESTED: R246 NULL on hourly crypto
    bars; it sits in the KILLED_NULL list of `docs/reviews/untested_26_empirical_proof_20261208.md:22` with M001-M014.
  - R246 (`experiments/ictlevels_v1/FINDINGS.md:49-58`): "Round numbers: crossings reverse, they do not run"; post hoc,
    round levels minus a half-step-shifted grid, −10.8 bp/day for a crossing book, NW t −3.30, negative in each of
    2021, 2022 and 2023.
  - M230 (`registry/methods.csv:231`) and R249 (`registry/rounds.csv`, row R249): the low-turnover fade with the
    half-step grid as the control; on unseen 2024-25 data the difference was +4.8 bp/day, t 2.53; the book's gross
    13.7 bp/day against a taker cost of 13.5. Killed by cost, not by the mechanism.
  - M232 (`registry/methods.csv:233`), the maker version, UNTESTED: "Crypto windows are all read for this idea".
  - CPT-ROUND-TAKEPROFIT (`registry/methods_aliases.csv:105`), "Round-number reversal with non-round placebo; fade
    side of M011", untested: this round is its first test on a venue other than crypto.
  - M203 (`registry/methods.csv:204`), floor pivots, PARTIAL, cites Osler 2000 for support and resistance.
- **R558/R559** (`experiments/nq_absorb_conf_v1/FINDINGS.md`): absorption fades at volume nodes on NQ, fixed 15-minute
  exit, NULL on nine unseen weeks (−0.69 bp net). Not round numbers, not a first passage.
- **Osler**, read in full on 2026-12-16 (FRBNY Staff Reports 125 and 150, EPR 2000; texts in the session scratchpad;
  a reader's report checked on the texts):
  - SR150:515: "the average reversal frequency is 59.3 percent at round numbers and 54.8 percent at arbitrary
    numbers" (dollar-mark), 46 of 58 ten-day intervals;
  - SR150:430: dollar-mark "moves an average 0.061 percent during the 15 minutes after crossing a round number, but
    only 0.054 percent after crossing an arbitrary number";
  - SR150:677-678: "The tendency to reverse course at round numbers remains statistically significant less than
    thirty minutes … the average exchange-rate movement upon crossing a round number remains statistically
    significant for at least two hours";
  - SR125:953: stop-loss buy orders: "7.4 percent … at rates ending between 90 and 99 … 14.4 percent … between 01 and
    10" (just beyond the round number);
  - no cost or net figure in any of the three papers; FX spot 1996-2000. Osler's 4.5-point gap is a reversal
    frequency on her own measure; below it is used only as an analogy for the size of δ.

## 1-6. The page
1. **Question.** Do resting take-profit orders at round NQ prices make a touch reverse more often than at other
   prices, and do stops just beyond make a cross run further, by enough to pay an MNQ round trip?
2. **Mechanism** (copied above, FX): take-profits at the round number, stops 1-10 pips beyond. On NQ it is
   **assumed** that orders cluster the same way at multiples of 50 points.
   - **What the count run read before this freeze** (`run.py --count-only`, first draft, all ten weeks): fresh
     touches per grid, and, to locate the break and absorption events, prints up to 30 minutes after each touch. No
     trade or return was computed, but those prints are path data after the touch, and two quantities from them were
     printed and are disclosed here:
     - the share of touches that went 3 points beyond the level before 20 points back (the first draft's "break"):
       round 0.879, the six first-draft placebo grids 0.861-0.870;
     - absorption candidates (the level held 10 s): with one absolute threshold (the round grid's weekly median of
       volume printed at L toward L), 526 round events and 165-211 on each first-draft placebo grid. The round grid
       passes half by construction, so only the placebo rate (16-20% of its candidates) carries information: less
       aggressive volume prints at arbitrary prices than at round ones. That is volume at a price, not an order.
   - **The final count run** (this runner, `--count-only`, all ten weeks, 2026-12-17, before the freeze), with the
     controls above: fresh touches round 6,755, controls 6,831-6,938; the frozen cross rule's firing rate (cross
     events per fresh touch: 5 points beyond before 20 back, within 30 minutes) round 0.810, controls 0.790-0.797;
     absorption events after the weekly threshold round 526, half-step 354, the 10-point controls 165-217; no entry
     fell after the data end. The firing rate is a path quantity after the touch; it was seen, and F211 below was
     left at 0.5 after seeing it.
3. **Barrier.** None. Osler is 20 years old and market makers know where orders sit. If it pays, it pays little, and
   the venue's low cost is our only reach.
4. **Fermi and break-even.** NQ about 25,000, so 1 point = 0.4 bp. MNQ fee 0.603 points a round trip = 0.24 bp
   (`experiments/nq_absorb_v1/PREREG.md:94-98`, IBKR pages read 2026-12-15). Quoted spread before each trade (count,
   no outcome): mean 0.50, 1.16 and 0.75 points in the 01-05, 06-22 and 11-30 weeks, so one spread a round trip is
   0.20-0.46 bp and the cost about 0.44-0.70 bp (0.54 at the 11-30 mean). A symmetric first passage at ±20 points
   that wins with probability 0.5 + δ grosses 16δ bp. Net ≥ 0 needs δ ≥ 0.034; the net bar of 0.3 bp needs
   δ ≥ 0.052. Osler's FX gap of 4.5 points is a reversal frequency on another measure, used only as an analogy for
   δ ≈ 0.045, not as the centre of the prior. **The money bar sits above that analogy, so the money pass is unlikely;
   the mechanism read is this cycle's main return.**
5. **What we reach.** Tick trades with the BBO recorded before each (Databento tbbo; on the 01-05 week 89.7% of buys
   print at the ask and 89.6% of sells at the bid, counted 2026-12-16), a one-contract size, a fee 20 times below a
   crypto perp's.
6. **Cheapest decisive observation.** First passages from fresh touches of round levels against a half-step control
   on held data, read in two minutes.

## Data (sha256 pinned; the runner refuses on a mismatch)
| file | sha256 |
|---|---|
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-01-05T000000Z_2026-01-10T000000Z.csv.zst | 1f5c72c61c9fe0feaec1091cad6d00f45acdcadccf17bff18f84133518274add |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-02-02T000000Z_2026-02-07T000000Z.csv.zst | c2d8efa6c2b285f0e768d1d7ca88b81954ccec3c97fad79b2bd605f98d723693 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-03-02T000000Z_2026-03-07T000000Z.csv.zst | 82e49a6d4383aac64ff19f4567d0a71044b90a120db9a8a94081d80cab1fc15c |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-04-13T000000Z_2026-04-18T000000Z.csv.zst | 34663e99f486f752ea9c706326f3059b045188da3a419f660c5ad105e3b96693 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-05-11T000000Z_2026-05-16T000000Z.csv.zst | 06da254dbb79fc3de67e61a46f32c04e89a01e9da5d9414a2fa513258a804a68 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-06-22T000000Z_2026-06-27T000000Z.csv.zst | e9d6c1aadceebc5d0809b9fd3ad18ecbd2520b418f470a81b706d52e078cc34f |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-07-20T000000Z_2026-07-25T000000Z.csv.zst | 1a680af8e173863248a1a542408864684e8d42a7a78fdc4c7baf0bb95bb0d45d |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-08-17T000000Z_2026-08-22T000000Z.csv.zst | f6e63ae2530bfeac484ea569821c4af913a8e4fb00f1d6c59603905052e42a96 |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-09-28T000000Z_2026-10-03T000000Z.csv.zst | 8699eb227e69c01b25e741fdaa63d1e06201e345cc0b003be73493f03fe91f3f |
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-11-30T000000Z_2026-12-05T000000Z.csv.zst | 2b0ca19d4ae9af940fd42af14b9a98ae3cad45e26e51794faad33482cf16ea4c |
| experiments/nq_round_v1/run.py | 2da6e14984398bb55f5fb2eae7661e96f00e5d12e3f36bf9339eda6401377f62 |

Each week holds one instrument (count run). Trades only (side A or B), sorted by ts_event.

## Rules (code: `run.py`)
- **Levels.** Round grid: L = 50k points. Control grids, chosen so that every barrier of a control event lies strictly
  between two round levels (critic item 1):
  - the half-step grid L = 50k + 25 (the lab's R249/M230 control) for every cell;
  - for the two 10-point cells also L = 50k + 12, 13, 37, 38.
  A quarter level (25) may attract orders itself; if so, the half-step control understates the round effect (a bias
  toward NULL).
- **Fresh touch** of L: the first print at L, or the first print past L between two consecutive prints of one
  instrument, when some print strictly before it, after the previous touch of L, was at least 20 points from L (the
  first touch of a level needs such a print before it). dirn = +1 when the print before the touch was below L.
- **Fades** (fade_s_T): trade against dirn (short after a rise to L). Entry 1 s after the touch print, at the quote
  before the first trade at or after that time (a short sells the bid, a long buys the ask). Stop at L + dirn·s,
  target at L − dirn·T, checked on the exit side of the touch (a short's ask, a long's bid) at every later trade row;
  exit at that quote (a jump through a barrier fills at the quote that crossed it). Time cap: exit at the quote of
  the first trade at or after entry + 60 minutes. A hold that spans a trade gap above 5 minutes (a halt) is kept and
  flagged; its fill is the first quote after the gap (critic item 2: dropping it would select on the path). Dropped
  only: neither barrier met before the data ends, an instrument change at exit, a missing quote.
- **Cross** (cross_7_17, the convex follow): after a fresh touch, the first print 5 points or more beyond L in the
  approach direction within 30 minutes, unless a print 20 points back came first. Entry 1 s after that print, with
  dirn; stop at L − 2·dirn (7 points behind the cross level), target at L + 22·dirn (17 beyond it); same exits. The
  driftless baseline hit rate is 7/24 = 0.29.
- **Absorption** (absorb_10_10, the owner's boost): a fresh touch whose level held for 10 s, meaning no print 1 point
  or more beyond L in the approach direction (a pull-back away from L does not count), and where aggressive volume
  printed at L toward L (buyers on a rise, sellers on a fall) in those 10 s is at least the round grid's weekly median
  among such touches. That threshold uses the whole week (a look-ahead in the threshold only, as in R558; disclosed)
  and applies unchanged to the control grids. Entry 1 s after the 10 s; then fade_10_10's barriers.
- **Returns,** in bp of the entry mid: gross = trade direction × (exit quote − entry quote), touch to touch, so one
  spread is inside; net at k times the cost = gross − k × fee (0.603 points) − (k − 1) × the spread quoted at entry.
- **Day** = the UTC date of entry; it cuts the Globex session at 00:00 UTC.

## Decision (fixed now)
- **Primary:** fade_20_20, control the half-step grid.
  - **net:** mean net of round events at 1x, with a day-clustered SE.
  - **diff:** per day, the mean gross of round events minus the mean gross of control events; mean, SE and t over
    the days with both.
- **PROMISING** (a pilot: earns unseen weeks, never money): net ≥ 0.3 bp with t ≥ 2.24, and diff > 0 with t ≥ 1.96.
  **MECHANISM:** diff passes, net does not. **NULL:** (net ≤ 0 or net t < 1) and diff t < 1. **WEAK:** otherwise.
- **Secondary, Holm over four on the one-sided diff p:** fade_10_10 (five control grids), fade_5_20 (the convex fade:
  baseline hit s/(s+T) = 0.2), cross_7_17 (the convex follow; its crossing frequency was seen, above), absorb_10_10
  (five control grids). Each reports net at 1x, 2x, 3x, the target-hit share against the control's, and the share of
  holds spanning a halt.
- **Read before the headline:** the primary by week, with the largest week's share of the total net and the result
  without it; round levels at multiples of 100 against odd 50s (reported, not decided).

## Power (`power_sim.py` → `power_sim.txt`, calling the runner's `day_t`, `diff_t` and `decide`)
Fifty days of 135 round and 135 control fades at ±20 points, 1,000 draws per row. A trade wins with probability
0.5 + δ (round) or 0.5 (control) plus three shocks: a day shock shared by every fade (σ 0.05 or 0.10), a grid-day shock
(σ 0.02 or 0.04), and in the third block a grid-week shock (σ 0.02), dependence one level above the day pairing.
Outcomes are ±20 points less the cost (fee 0.24 bp, spread 0.30 bp); the sim has no time-cap exits, no drops and no
clustering of touches within a day, and its grid-week shock is drawn per grid (not shared by the round grid and its
control), so its false-alarm rate is a floor, not a ceiling.

| δ | P(PROMISING) | P(MECHANISM or better) | P(NULL) |
|---|---|---|---|
| 0 | 0.000 | 0.021-0.051 | 0.79-0.84 |
| 0.0225 | 0.000-0.004 | 0.45-0.65 | 0.12-0.22 |
| 0.045 | 0.07-0.15 | 0.91-1.00 | 0.00-0.01 |
| 0.09 | 0.86-1.00 | 1.00 | 0 |

The mechanism read's false alarm is 2.1-5.1% (Monte Carlo error about ±0.7 points). PROMISING is out of reach below
δ ≈ 0.04 by design: the cost sets it.

## Supply
About 135 fresh round touches a day (6,755 in about 50 trading days, final count run). Most overlap in time, and one
contract trades one at a time, so a book would take a fraction of them; that is a capacity question for a pass.

## Forecasts (into `registry/forecasts.csv` the same hour)
Base rates (`scripts/base_rates.py`): micro 12% of decided tests pass, charts 0%. The mechanism prior is above the
family's because the difference replicated on unseen crypto data (R249) and in FX (Osler): π(δ ≥ 0.02 on NQ) 0.35,
π(δ ≥ 0.045) 0.10, π(δ ≥ 0.09) 0.02. The first draft's F196-F199 are voided by rows F200-F203 (the design changed before the freeze).

| id | event | p | why |
|---|---|---|---|
| F204 | R562 primary reads MECHANISM or PROMISING | 0.29 | π 0.35 × power about 0.75 (0.45-1.00 over δ 0.0225-0.045) + 0.65 × α 0.04 |
| F205 | R562 primary reads PROMISING | 0.03 | π(δ ≥ 0.09) 0.02 × 0.95 + π(0.045 ≤ δ < 0.09) 0.08 × 0.1 |
| F210 | fade_5_20, round grid: mean net at 1x > 0 | 0.06 | it grosses 10δ bp, so net ≥ 0 needs δ ≥ 0.054, where π is about 0.06 |
| F211 | cross_7_17: diff > 0 (any t) | 0.50 | Osler's FX runs last two hours (SR150:677-678) but R246 saw round crossings reverse in crypto: no NQ evidence either way |

F206 and F207 were voided by rows F208 and F209 before the freeze (second critic): F206's 0.10 sat above the π its
own bar implies, and F207's reason cited a path quantity from the superseded count run.

P(PROMISING) is under 10%. The cycle is still worth it: the mechanism read decides whether unseen NQ weeks and the
maker version (M232 on a cheap venue) are worth buying, and it costs two minutes of held data.

## Pre-mortem (it misled because…)
1. These weeks are known for another signal (R559 NULL); a pass here is a pilot only.
2. The net's day-clustered SE handles overlap within a day; with about 50 days it cannot see trends lasting several
   days.
3. Osler's reversal fades within 30 minutes; ±20 points can take longer, diluting δ (fade_10_10 is beside it).
4. A taker entry 1 s late may already be beyond L; barriers are set on L, so s and T shrink or grow per event, the
   same on every grid.
5. Volume clusters at round prices, so a maker would sit deep in a queue there; this test cannot see maker fills.

## Disclosures of the second critic (minor, not changed)
- One instrument per week, so no hold spans a roll.
- Absorption: the 10 s hold check ends at touch + 10 s, and entry is 1 s later; a print beyond L in that last second
  is not checked. The weekly threshold is the median over all candidates, including ones later dropped for no exit.
- Cross: when the touch print itself jumps 5 points or more past L, the cross fires on that print. The same holds on
  every grid.
- Entries with no row after them (the data end) are counted per grid and printed, never traded; the run prints each
  grid's cross firing rate (cross events per fresh touch) beside them.
- The secondary one-sided p is Student t with (days with both − 1) degrees of freedom.

## Blind zone
- It cannot see maker fills, queue position or effects below δ ≈ 0.02 (power about 0.5).
- PROMISING is unreachable for δ under about 0.04 at 1x cost.
- A NULL closes the taker fade at these barriers on NQ, not M232, not other venues, not other barriers.
- MECHANISM can be a false alarm 2-5% of the time in the simulation, more if the real dependence is stronger.
- If quarter levels attract orders, the half-step control hides part of a round effect.

## Runner
`run.py` (sha256 above): `--count-only` and `--weeks` refuse after the freeze; the run verifies this file's sidecar
and the 11 pins, writes `results/events.csv.gz`, `results/summary.csv`, `results/primary_by_week.csv`, and prints the
decision. Tests: `test_run.py` (28 hand-computed cases).

**Mutation pass (L116), before the freeze:** 32 single-line mutations of `run.py` on a scratch copy; 28 fail a test.
The four alive are equivalent: `dist = L - px` (every use is symmetric), a quote meeting both barriers (impossible:
they lie on opposite sides), `diff_bp > 0` beside `diff_t ≥ 1.96` (a positive t implies it), and dropping the
`days >= 2` guard of the p (Student t with 0 degrees of freedom already returns nan).
