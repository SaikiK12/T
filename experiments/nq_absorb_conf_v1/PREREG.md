# PREREG: nq_absorb_conf_v1, R558's absorption fade on nine unseen 2026 NQ weeks, and a split-sample optimisation

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R559
- **Owner (single writer):** Claude (session claude/yo-9a1k5w)
- **Date registered (UTC):** 2026-12-16
- **Source of the question:** R558 (`experiments/nq_absorb_v1/FINDINGS.md`), WEAK: at 15 minutes net +3.70 bp, t 2.12
  against a bar of 2.24, day-clustered t 1.51, 75% of the total from one day. Its "Next" section
  (`experiments/nq_absorb_v1/FINDINGS.md:156-163`) names this round: unseen weeks, the 15-minute fade as the only
  primary, the bar kept at t ≥ 2.24, the sign flip blocked by day.
- **The owner's yes:** 2026-12-16 08:16 UTC, "Vasy mais essaye d'optimiser" (`docs/OWNER_LEDGER.md`, entry of that time), in reply to my question about spending 47.22 $ on
  eight weeks. I read "optimise" two ways, both fixed here before any data: (a) the same budget buys weeks spread over
  the year instead of eight weeks in a row; (b) the rule's knobs are optimised honestly, chosen on the first five
  weeks and read once on the last four. The yes covered a spend of up to 47.22 $; nine weeks at 38.34 $ (at most
  43.97 $, below) stay inside it.
- **Read before the freeze by a room critic** (`docs/reviews/room_20261215/critic_r558.md`, section R559): NOT READY
  on seven blocking items:
  1. the pinned paths did not parse, so the run would have refused;
  2. a timestamp unit not checked;
  3. the dropped week's rule was misstated;
  4. weekly regimes inflate the day-level gates;
  5. a claim that one strong week cannot pass;
  6. the by-week and by-day tables were missing;
  7. the placeholders.

  This version answers each (the critic file lists how). A second pass found the code sound and asked for five
  fixes to the text and records, all made:
  - the owner's yes cited from the ledger;
  - the real order of the draw and the purchases;
  - the false-positive rates with their Monte Carlo error;
  - the checks' outputs saved;
  - the validation's α.
- **Label: a blind test on bought data.** Before this file, the nine weeks were read only for structure (instrument
  ids per week, prints per segment) and for event counts per knob cell and week (features only, the R558 detection
  code). No return conditional on an event has been computed on them. The counts are in "Design steps".
- **Disclosure:** R558's week (2026-11-30..12-04) informed this design: the primary cell, the 15-minute horizon, and
  the decision to block the flip by day all come from having seen it. That week is not reused here.

## 0. What the lab already knows (pages and rounds)
- **R558** (`nq_absorb_v1`, the same rule on one week): WEAK. The primary cell's 15-minute net is +3.70 bp, t 2.12,
  iid sign-flip p 0.009, band 4/5; at 1 minute it is −0.22. The day-clustered net t is 1.51 and the day-blocked exact
  flip p is 0.125 one-sided. Longs +7.26 bp (t 3.03), shorts +0.69. 2026-12-04 is 75% of the total. Within-day SD of
  the net about 14.2 bp, about 14 events a day (run on R558's `results/events.csv`, 2026-12-16; numbers below in
  "Power").
- **R290** (`auction_v1`) and **R349/M306** (`minflow_v1`): absorption and exhaustion on crypto 1-minute bars, NULL.
  R349's fade of flow extremes was positive gross, killed by cost outside the zero-fee venue
  (`docs/archive/hybrid_intraday_review_20261029.md:33`).
- **The field:** Frey and Sandås (Xetra DAX-30, 2004) read in full for R558 (`experiments/nq_absorb_v1/PREREG.md:35-50`):
  the full regression predicts a smaller continuation after a hit iceberg (+0.94 + 0.26 s bp for large stocks), not
  a reversal, and the authors read the pattern as liquidity, not information (L117). The field does not predict this
  fade.
- **Family base rate:** micro, 1 pass in 7 decided tests (14%; `scripts/base_rates.py`, run 2026-12-16).

## 1. The economic question
Does heavy aggressive volume that fails to move NQ past a price predict a move back over the next 15 minutes, by
more than a retail taker pays on MNQ with 1 s of latency, on weeks spread over January-September 2026, not only the
week that suggested it?

## 2. Mechanism (records)
The records are copied in R558's PREREG with their pages and dates (`experiments/nq_absorb_v1/PREREG.md:56-76`):
CME display-quantity orders replenish "as a new order at the bottom of the book"; NQ is "$20 x Nasdaq-100 Index",
MNQ "$2 x Nasdaq-100 Index", tick 0.25. As in R558, the round does not observe icebergs: volume ≥ 3 times the
largest size shown before the trades at L is a proxy for a refill. Who must trade: nobody is forced; it is an
information or liquidity story (assumed), so the barrier is speed.

## 3. The barrier
None for the information (footprint charts are sold to retail). Market makers see the same refills in microseconds.
A fade that survives 1 s of latency at 15 minutes would be slow information or a premium for holding against flow.

## 4. Fermi size and capacity
- **Cost of a MNQ taker round trip:** about 0.49-0.50 bp: the quoted NQ spread, about 0.27 bp (R558's week), plus
  fees of 0.603 points (0.22 bp at R558's 27,258, 0.23 bp at 26,268): IBKR 0.25 $ and CME 0.353 $ per side per MNQ, read on the IBKR pages on 2026-12-15
  (`experiments/nq_absorb_v1/PREREG.md:86-101`). Clearing and NFA fees: not checked; the 2x and 3x lines cover them.
- **Size if true (assumed):** at half R558's in-sample net (Thorp: +1.85 bp) and about 14 trades a day on one MNQ
  (notional about 52,500 $ at the page's last price 26,268.25), a trade earns about 10 $ and a day about 140 $. Cash is
  1.13 bp a day, 0.23 € a day on 2,000 €.
- **Margin (page, read in the browser 2026-12-16):** CME's MNQ margins page,
  https://www.cmegroup.com/markets/equities/nasdaq/micro-e-mini-nasdaq-100.margins.html: "MNQ 12/2026 4,152 USD
  3,910 USD" (maintenance long, maintenance short). That is above the owner's 2,000 € stake (about 2,300 $ at an
  assumed 1.15): one MNQ cannot be held overnight on the stake. Broker intraday rates are not read. Any yield in the
  FINDINGS is stated on the margin one MNQ needs (about 4,600 $ with a 110% initial, assumed), beside cash.
- **Capacity:** one to a few MNQ per trade, far below the displayed size; the owner's margin binds, not the market.

## 5. What we see that others do not
Nothing. The test says whether the public, retail version of the idea pays after cost and latency.

## 6. The cheapest decisive observation
Nine unseen weeks of NQ trades with the quote before each (tbbo), already bought: 45 trading dates and 711 events at
the primary cell (count below), so a day-clustered SE near 0.6-1.0 bp at 15 minutes.

## Week sample (the draw fixed before any purchase; replayed from the quotes on 2026-12-16)
The order, from file times and the manifest:
- free quotes of the 44 weeks, 08:19:42 UTC;
- the fetch script naming the ten weeks drawn (11-23 already dropped by the cap), 08:20:21;
- the purchases, 08:21:12-08:23:54 (`data/databento/nq_tbbo/manifest.csv`);
- the cut of 10-26, about 08:24;
- the choice of nine weeks after that cut.

`results/quotes_20261216.txt` is a later copy of the quotes. No return was read at any step.

- **Eligible:** Mondays 2026-01-05..2026-11-23, without the roll weeks (03-09, 06-08, 09-07), the expiry weeks
  (03-16, 06-15, 09-14), and weeks from 11-30 (R558's and the sealed-forward period): 41 weeks. The free quotes for all
  44 non-roll weeks are in `results/quotes_20261216.txt`.
- **Draw:** every fourth eligible week from a seeded start, `np.random.default_rng(559).integers(0, 4)` = 0: 11 weeks.
  While the quoted total exceeded the owner's 47.22 $, the latest week was dropped: 11-23 (total 50.13 $ → 43.97 $).
- **The download of 10-26 was cut at 21% when the disk filled** (2026-12-16 08:24 UTC); the partial file was deleted
  and nothing reads it. Databento's pages do not say whether a cut stream is billed, and no API returns the balance.
  The budget is the owner's cap on total spend, 47.22 $. The branches:

  | case | weeks | total spend |
  |---|---|---|
  | cut stream not billed, 10-26 re-bought | 10 | 43.97 $ |
  | cut stream billed, 10-26 re-bought | 10 | 49.59 $, above the cap |
  | 10-26 not re-bought (this design) | 9 | 38.34 $ if not billed, 43.97 $ if billed |

  The second branch would need the owner's yes, and I cannot tell it from the first. So I chose 9 weeks, which stays
  under the cap in every branch. This is a spending decision taken before any return was read; the quoted-total rule
  above did not force it. Known spend: 38.34 $ (`data/databento/nq_tbbo/manifest.csv`).
- **The nine weeks:** 01-05, 02-02, 03-02, 04-13, 05-11 (training), 06-22, 07-20, 08-17, 09-28 (validation). Each
  file runs Monday 00:00 UTC to Saturday 00:00 UTC. They cover January to September only; October-November is not
  sampled.

## Data (sha256 pinned; the wrapper refuses on a mismatch)
| file | quoted $ | sha256 |
|---|---|---|
| `data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-01-05T000000Z_2026-01-10T000000Z.csv.zst` | 3.155300 | 1f5c72c61c9fe0feaec1091cad6d00f45acdcadccf17bff18f84133518274add |
| `data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-02-02T000000Z_2026-02-07T000000Z.csv.zst` | 4.955364 | c2d8efa6c2b285f0e768d1d7ca88b81954ccec3c97fad79b2bd605f98d723693 |
| `data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-03-02T000000Z_2026-03-07T000000Z.csv.zst` | 4.918900 | 82e49a6d4383aac64ff19f4567d0a71044b90a120db9a8a94081d80cab1fc15c |
| `data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-04-13T000000Z_2026-04-18T000000Z.csv.zst` | 3.544978 | 34663e99f486f752ea9c706326f3059b045188da3a419f660c5ad105e3b96693 |
| `data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-05-11T000000Z_2026-05-16T000000Z.csv.zst` | 4.494931 | 06da254dbb79fc3de67e61a46f32c04e89a01e9da5d9414a2fa513258a804a68 |
| `data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-06-22T000000Z_2026-06-27T000000Z.csv.zst` | 4.807509 | e9d6c1aadceebc5d0809b9fd3ad18ecbd2520b418f470a81b706d52e078cc34f |
| `data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-07-20T000000Z_2026-07-25T000000Z.csv.zst` | 3.937463 | 1a680af8e173863248a1a542408864684e8d42a7a78fdc4c7baf0bb95bb0d45d |
| `data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-08-17T000000Z_2026-08-22T000000Z.csv.zst` | 3.818078 | f6e63ae2530bfeac484ea569821c4af913a8e4fb00f1d6c59603905052e42a96 |
| `data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-09-28T000000Z_2026-10-03T000000Z.csv.zst` | 4.710680 | 8699eb227e69c01b25e741fdaa63d1e06201e345cc0b003be73493f03fe91f3f |
| `scripts/run_nq_absorb.py` | R558's runner, unchanged | 3aa06aaea186f4c92f0b6bd814c8b23081240acbb78566e84348082a317e3bf2 |
| `scripts/run_nq_absorb_weeks.py` | this round's wrapper | 3d718ebc11bccc8ede88d715df4df70d2b2be01b9ceb03efb8e5b6a751190935 |
| `tests/test_run_nq_absorb_weeks.py` | its tests | e74056f3be19d24c4a3b3bedff1fec4ab11fbd233c26a8a343876cd67e7ad51a |

Environment: Python 3 with pandas 2.2.3 in the lab's `.venv`. The wrapper refuses any timestamp outside 1.7e18-2.0e18
ns, in case a parser returns microseconds. Databento's CSV carries nine fractional digits. Its TBBO page, read in the
browser on 2026-12-16 (https://databento.com/docs/schemas/tbbo), says TBBO "provides every trade event alongside the
BBO immediately before the effect of each trade". It describes `side` as "Ask for a sell aggressor in a trade, Bid for a
buy aggressor". R558's runner reads B as buyers and fades them short.

## Rules (code: `scripts/run_nq_absorb_weeks.py`, which imports R558's runner unchanged)
- **Detection, trade, cooldown, key level and returns:** R558's rules, word for word
  (`experiments/nq_absorb_v1/PREREG.md:130-153`), through the runner's own `events`, `trade`, `hvn_flags` and `cell`.
  The trigger floor q is the percentile of each contract segment, which is the week, since every week holds one
  contract. It is a look-ahead in the threshold only, as in R558, and disclosed.
- **Weeks and contracts:** each week is split by instrument_id. A contract with fewer than 1,000 prints in a week,
  before or after R558's `prep` (which drops prints with no aggressor side), is dropped, and no trade spans two
  contracts. Every week of the sample holds one contract (count below).
- **Warm-up:** R558 dropped triggers before 2026-11-30 12:00 UTC; here the same 12 hours apply to each segment, from
  its first print. It feeds the key-level profile and is kept for the primary too, so the rule is R558's word for
  word. It removes Monday 00:00-12:00 UTC from each week (about 10% of the hours).
- **Returns:** net at k times the cost = gross − k × (gross − touch move) − k × the MNQ fee, in bp of the entry mid.

## Decision (fixed now)
- **Primary:** W 10 s, 99th percentile, all events, 15 minutes, MNQ fees at 1x, the nine weeks pooled.
- **Gate:** all four must hold.
  1. n ≥ 20 and a mean net ≥ 0.5 bp.
  2. **The net t, with errors clustered by day, ≥ 2.24.** The SE is the runner's `day_se`, with no small-sample
     correction (about 45 clusters, so about 1% too small).
  3. **A sign flip of whole days on the net ≤ 0.0125.** One-sided, Monte Carlo with 20,000 draws and seed 559 (an MC
     error of about 0.08 points at 0.0125). All trades of a day share one sign, and the null is break-even (net
     symmetric about 0).
  4. **An exact sign flip of whole weeks on the net ≤ 0.05.** All 512 patterns of the nine weekly sums, the observed
     one included, so the smallest p is 1/512.

  Notes on the gate:
  - Gates 2 and 3 are stricter than R558's (an iid t on the net, an iid flip on the gross). Both were chosen before
    any data, because R558's week showed the events cluster by day. The bar stays at 2.24, although one horizon alone
    would justify 1.96.
  - Gate 4 answers the critic. Days of one week can share a regime (a trend week), and the day-level gates assume
    independent days; the simulation below shows their false-positive rate rising with a weekly shock. The week flip
    is exact whatever happens within a week, but nine weeks cannot reach 0.0125 with useful power, so its bar is 0.05.
    Together with gates 2 and 3, the false-positive rate is the one simulated below under a Gaussian model, not a
    nominal 1.25%. The week flip's power at 0.0125 was not simulated; 0.05 was chosen so that gate 4 costs gates 2-3
    little power (table: 0.472 against 0.475 at half the effect without a weekly shock).
- **PROMISING:** the gate holds and at least 3 of the other 5 band cells have mean net > 0 (MNQ, 1x, all events,
  15 minutes). **FRAGILE:** the gate holds, fewer than 3 agree. **NULL:** net ≤ 0 or the day-clustered t < 1 (a cell with no events has no t and reads NULL).
  **WEAK:** otherwise.
- PROMISING or FRAGILE earns a forward paper lane on MNQ (a new id, the margin read first), never money.
- **Secondary, reported, not decided:**
  - `results/by_week.csv` and `results/by_day.csv` (primary, 15 min, all, 1x), read before the headline;
  - the best week's and the best day's share of the summed net, the number of weeks with a positive mean, and the
    primary's n, net and day-clustered t with the best week left out;
  - long and short; 1 and 5 minutes; cost 2x and 3x; at a key level and off; the gross flip p.

## Split-sample optimisation (secondary; the owner's "optimise")
One split, five weeks to choose and four to read, not a rolling walk-forward; the rolling version is a later rung.
- **Configurations:** 6 band cells × 3 horizons (1, 5, 15 min) × 3 side sets (all, long only, short only) = 54.
- **Choice:** on the five training weeks (01-05..05-11), the configuration with the largest day-clustered net t among
  those with n ≥ 20. Ties go to the earlier row in the code's order: cells in R558's FAMILY order (W 10, 30, 60;
  99 before 99.5), then horizon 1, 5, 15, then side all, long, short. It is read once on the four validation weeks
  (06-22..09-28).
- **VALIDATES:** n ≥ 20, net ≥ 0.5 bp, day-clustered t ≥ 1.96 and the day-blocked flip p on the net ≤ 0.025.
  - A single chosen rule read once on new weeks needs no multiplicity bar beyond that; the 54 trials count in the
    program total.
  - Four weeks cannot carry a week-level flip (its smallest p is 1/16), so this rule has no guard against a weekly
    regime. Its false-positive rate is the simulated one below, up to about 10%.
  - VALIDATES never upgrades the confirmation's verdict.
- VALIDATES earns a forward paper test of that one configuration (a new id), never money. If the confirmation and
  the optimisation disagree, the FINDINGS reports both and money waits for the forward test.

## Design steps taken before the freeze (features only, no returns)
- **The command:** `python scripts/run_nq_absorb_weeks.py --count-only` (R558's detection only: no trade, no return),
  run on 2026-12-16. Its output is in `results/count_only.txt`.
- **Contracts:** one instrument per week.
  - 42002475 (NQH6) for 01-05, 02-02 and 03-02.
  - 42004058 (NQM6) for 04-13 and 05-11.
  - 42004177 (NQU6) for 06-22, 07-20 and 08-17.
  - 261401 (NQZ6, R558's contract) for 09-28.
  - The weeks hold 1.51 to 2.38 million prints each.
- **Events by cell, nine weeks, before the 15-minute exit filter:**

  | W (s) | percentile | events |
  |---|---|---|
  | 10 | 99 | 711 |
  | 10 | 99.5 | 527 |
  | 30 | 99 | 371 |
  | 30 | 99.5 | 262 |
  | 60 | 99 | 237 |
  | 60 | 99.5 | 147 |

- **Primary events by week:**

  | week | 01-05 | 02-02 | 03-02 | 04-13 | 05-11 | 06-22 | 07-20 | 08-17 | 09-28 |
  |---|---|---|---|---|---|---|---|---|---|
  | events | 37 | 71 | 116 | 87 | 111 | 103 | 71 | 44 | 71 |

  That makes 422 training events and 289 validation events, about 16 a day over 45 dates. R558 had 73 in its week.
- **What was decided from the counts:** nothing changed in the rule. The power simulation keeps 14 a day, which is
  slightly conservative.

## Power (simulation calls the wrapper's own `measure`, `decide` and `validates`)
- **Model, fitted on R558's week** (seen data; run on `experiments/nq_absorb_v1/results/events.csv`, primary cell,
  15 minutes, 2026-12-16):
  - the net of a trade is the effect + a day shock (SD τ) + a trade noise (SD σ = 14.2 bp, the within-day SD);
  - R558's five days give τ ≈ 4.1 bp, from day means with an SD of 5.5 bp against 3.7 expected from σ alone;
  - about 14 events a day (72 in five days), Poisson by day;
  - nine weeks of five days (45 days), the validation half four weeks (20 days), and a weekly shock ω of 0, 2 or 4 bp
    added to every trade of a week, because R558's single week cannot measure it;
  - 600 draws per cell. The script is `power_sim.py` beside this file (`python experiments/nq_absorb_conf_v1/
    power_sim.py 600 14 5591`) and its output is `results/power_sim.txt`. It calls the wrapper's `measure`, `decide`
    and `validates`.
- **"Effect" is the true mean net at MNQ 1x.** R558 measured +3.70; half is 1.85 and a quarter is 0.9.

Each cell gives three rates, in this order:
- R558's day gates alone (gates 1-3);
- this round's gate, with the week flip;
- VALIDATES, on four weeks.

| true net (bp) | weekly shock 0 | weekly shock 2 | weekly shock 4 |
|---|---|---|---|
| 0 (false positives) | 0.008 / **0.008** / 0.037 | 0.022 / **0.022** / 0.053 | 0.082 / **0.058** / 0.102 |
| 0.9 (a quarter) | 0.100 / **0.093** / 0.103 | 0.118 / **0.105** / 0.140 | 0.197 / **0.107** / 0.167 |
| 1.85 (a half) | 0.475 / **0.472** / 0.293 | 0.453 / **0.418** / 0.290 | 0.362 / **0.258** / 0.297 |
| 3.7 (R558's) | 0.977 / **0.970** / 0.817 | 0.935 / **0.907** / 0.732 | 0.803 / **0.693** / 0.580 |

An earlier run without the weekly shock (400 draws, day gates only; `results/design_checks.txt` §1) gave the
following at half the effect:
- 0.86 with no day shock (τ 0);
- 0.44 with τ 4;
- 0.23 with τ 6.

A separate null check of the day gates (2,000 draws, τ 0 and 4, no weekly shock) gave false positives of 0.0145 and
0.0135. That is the nominal 0.0125 within its Monte Carlo error.

- **Reading:**
  - At half R558's effect the gate sees it 26-47% of the time, by weekly shock. At R558's full size it sees it
    69-97% of the time; at a quarter, about 10%.
  - **False positives, at zero effect, in this Gaussian model:**
    - with no weekly shock, 0.8% (600 draws, Monte Carlo SE 0.4 points), or 1.35-1.45% for the day gates alone
      (2,000 draws, SE 0.25 points, `results/design_checks.txt` §2). That is about the nominal 1.25%;
    - 2.2% at a 2 bp weekly shock and 5.8% at 4 bp.
  - The validation half is weaker, and its false positives run 3.7%, 5.3% and 10.2% at the same three shocks.
- So a WEAK or a NULL closes "an effect of R558's size", not "any effect".

## Forecast (Ioannidis; into `registry/forecasts.csv` the same hour)
- **Family base rate:** micro, 1 pass in 7 decided (14%).
- **Prior π that a net effect of at least about 1 bp exists:** about 0.10. Before R558 it was 0.05. R558's
  day-clustered t of 1.51 gives a minimum Bayes factor exp(−1.51²/2) = 0.32, so P(real) is at most 0.14. The field's
  best study predicts a continuation, not a fade (section 0), which pulls it down.
- **Power:** about 0.45, this round's gate at half R558's effect with a weekly shock of 0-2 bp (0.47, 0.42). Half
  the effect is the central case (Thorp).
- **α:** about 0.02, the simulated false-positive rate: 0.008-0.058 across weekly shocks of 0-4 bp, with 0.022 at
  2 bp.
- **P(gate holds, PROMISING or FRAGILE) = π·power + (1 − π)·α ≈ 0.10 × 0.45 + 0.90 × 0.02 ≈ 0.06** (F175).
  It is below 10%. The run is still worth a cycle:
  - the data are bought and the run costs about three hours of CPU;
  - the owner asked for this test;
  - a NULL or WEAK closes the reel's taker rung at half R558's effect with power 0.44-0.86 (τ 4 to 0).
- **P(split-sample VALIDATES) ≈ 0.15 × 0.29 + 0.85 × 0.053 ≈ 0.09** (F176).
  - π here is that some one of the 54 configurations is real (0.15).
  - 0.29 is the validation power at half the effect.
  - 0.053 is its simulated false-positive rate at a 2 bp weekly shock (0.037-0.102). At the mean of the three, 0.064,
    the forecast would be 0.10.
- **F174** (written after R558: the confirmation passes, P 0.2) resolves with this round's gate.
- **Harvey, before the run:** a gate pass at t = 2.24 with π = 0.10 leaves P(null) ≥ exp(−2.24²/2) × 9 / (1 + exp(−2.24²/2) × 9) ≈ 0.42.
  That is above 10%, so a pass buys a forward paper period, not money.

## Pre-mortem ("it failed because…")
1. **R558's week was luck.** One day carried 75% of it, and the field predicts a continuation, not a fade. Likely;
   the design cannot fix it, only measure it, which is the point.
2. **The effect is real but smaller than the bar can see.** At a quarter of R558's size (about 0.9 bp net), power is
   low (table). A NULL there closes this rung (taker, 1 s, 15 min), not the mechanism.
3. **Regime:** the weeks span calm and volatile months; a fade that pays only in high-volatility days would show in
   the by-week table, not in the gate.
4. **The trigger floor uses the week's own volume distribution.** A week with a volume burst gets a higher floor and
   fewer events; the live rung (a trailing percentile) is untested.
5. **Costs:** clearing and NFA fees not read, and the MNQ spread is taken from NQ's quotes. The 2x and 3x lines show
   how much room is left.

## Blind zones (what the guards cannot see)
- The day-level gates treat days as independent. A weekly regime inflates them, and the week flip is the guard; with
  nine weeks it can only be set at 0.05. A weekly regime larger than the simulated range is not covered.
- One strong week: no gate forbids it outright. The week flip makes it unlikely: a test with one week of +20 bp and
  eight weeks summing to zero gives p > 0.3, though that is a special case. The FINDINGS gives the gate's numbers
  with the best week left out.
- R558's `day_se` returns a tiny positive SE for a constant net, so the t would be huge. Real NQ nets are not
  constant; a cell whose t exceeds 50 is to be read as this artefact.
- The optimisation's validation half has about 20 days: at the in-sample effect it can validate; at half of it, its
  power is low (table), so a FAILS there is weak evidence.
- Nothing here observes queue position or icebergs; a maker version of the fade is not tested.

## Checks before the freeze
- Unit tests: `tests/test_run_nq_absorb_weeks.py` (28 tests, OK in the lab's .venv). The output and script of the
  mutation pass are in `results/design_checks.txt` §3. Mutation pass on the wrapper: 65 mutations of its formula, boundary, selection and guard lines; 63 killed, 2 equivalent (the size filter before `prep`, which the filter after it repeats; signs in {0,1} for the week flip, which gives the same p because the ± sum of a subset is 2 × its sum − the total).
- R558's runner hash unchanged (3aa06aae…), its own 29 tests OK.
- `--count-only` refuses after the freeze; the full run refuses before it and on any hash mismatch.
