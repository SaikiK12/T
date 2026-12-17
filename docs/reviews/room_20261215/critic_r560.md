# Critics of R560 (hl_winners_v1) and R561 (okx_leads_v1), 2026-12-16

Haiku critics, one report each; their claims checked by me before use. Reports summarised, items numbered as given.

## R560 PREREG critic (before the freeze): 6 blocking, 7 minor
1. Two pins were placeholders. **Fixed:** real hashes, plus the fetcher pinned.
2. The PREREG said nothing after 11-06 01:30Z is read, but the funding account list used the 10:00 and 14:00 hours of
   the 11-06 accounts file. **Fixed:** the text now says so; all of it is before the seal.
3. "Missing" on 11-06 tracks losses (the filter drops accounts that fell under all three bars). **Fixed:** every win
   share is also reported with missing counted as a loss.
4. The 10-19→10-22 gap is 2.67 days, not 3.7. **Fixed.**
5. Reading rules not decidable: which row, F183, the "unreliable" flag not wired. **Fixed:** the "all" row, the F183
   rule, and the runner prints the flag.
6. Flat market makers are never maker-like. **Fixed:** flat T ≥ 100 picks counted beside the flag.
- Minor, applied: hit rate NaN, the equity test, the HIP-3 funding split, fee_high labelled an upper bound, a second
  route for `kept` in the self-check.
- Minor, kept: NaN turnover cannot occur here (equity ≥ 1 M$).

## R560 FINDINGS critic (after the run): 5 blocking, 8 minor; every number reproduced
1. The 57% rests on two accounts: 29% of positive PnL; without them 39.9%. **Checked by me (0.290, 0.492, 0.399) and
   added.**
2. Persistence and the high-turnover "lead" were stated without Part A's flag and the PREREG's wording. **Fixed.**
3. "The check was badly designed" and "looks like mark-to-market" rescued the story. Transfers counted in PnL fit the
   post-hoc correlation equally well. **Fixed:** the flag stands, and both readings are given.
4. "Market makers are not where the money was" said more than the test can: a market maker spread over many
   addresses looks low-turnover. **Fixed,** with the upper version (1.3%).
5. "Shorts won in both windows" was unsourced. **Removed.**
- Minor, applied: fees are against net PnL, funding is "received", 2.3 points (not 2.4), kept n 24, the third winner
  (flat, 1.3 B$ volume) named, the high-turnover mean and p10 given, the Part A n header, "patient" dropped.
- The critic's note on direction: almost every interpretive sentence leaned toward the cleaner story. That is the
  fifth time a critic has found this (self-review 4).

## R561 PREREG critic (before the freeze): 9 blocking, 7 minor
1. avg_down used close times after the cut. **Fixed:** close times capped at C. Positions still open on the pull day
   (current.csv) are added as open at C, so the set is what an observer saw at C. Hand-tested on invented data.
2. The realized outcome leaves out open positions. **Kept, labelled:** unrealized pnl was not pulled. The primary
   outcome (accumulated pnl) includes it.
3. "Gone" must use the codes. **Fixed:** 59269 or 59243 is gone, 0 is alive, anything else is an error, excluded.
4. Is lastDays 3 enough history? **Checked on the page:** "3: last 90 days", and the probe returned 90 rows.
5. Set 1's definition. **Fixed:** all 247 with the gone bounds.
6. The alive win share counted leads without an outcome. **Fixed.**
7. Pins. **Filled after the pull.**
8. Truncated leads. **Fixed:** T1 and T2 are also reported without them.
9. Net-mode sign. **Checked on the page:** "Long positions have positive subPos; short positions have negative
   subPos".
- Minor, applied: Holm ignores NaN, snapshot numerics, D shares over defined features, the multiplicity note on T3,
  a post-window drawdown added.

## R561 FINDINGS critic (Haiku, 2026-12-16, after the run)
Six blocking items, all verified on `results/leads.csv` and the pull, all applied:
1. Set 3 against set 1 is 51 to 67 points, not 45 to 67; the "selection works" verdict is now written out.
2. The realized outcome's 57% agreement is mechanical: 96 leads closed nothing after the cut (77% among the 128 that
   did); its window starts 16 hours earlier than the primary's. Rewritten.
3. The pull has no row starting 12-15 16:00Z, so the PREREG text's "last day" was not met; the frozen code used the
   12-14 16:00Z row for all leads. Disclosed as a deviation.
4. "Almost entirely high win rate… short-convexity shape" was not supported (median win rate 0.62; 4 of 76 small wins
   big losses). Restated as a tilt.
5. "Five" fixed take-profit leads is four. Fixed.
6. "The 90-day ratio did predict" was a post-hoc verdict outside the reading rules. Labelled.
- Overclaims removed: "gave back what it showed", "matches Dorfleitner", "worst choice measured", "a −43% month",
  alive-only medians named as such.
- Minor, applied: post-hoc labels on every table in that section; dormant leads (29) and the result without them;
  leverage beside R_pre (t −2.34 and −1.47, n 78); the candle dates; T1 without the 5 largest leads (−0.402); medians
  without each set's largest lead; T3's weak power; 38 days, not 39.
- Not applied: "rule 17 does not exist". It was added the same day (CLAUDE.md rule 17).

## R562 PREREG critic, first pass (Haiku, 2026-12-16, before the freeze)
Three blocking items, all applied before the freeze:
1. The six placebo grids (offsets 8-42) held a round level inside their ±20-point barriers, so a round effect could
   move the placebo and make "round minus placebo" pass with nothing round-specific. Replaced by the half-step grid
   (the lab's own R249/M230 control) for every cell and offsets 12, 13, 37, 38 for the 10-point cells only, each
   checked to keep every barrier strictly between two round levels.
2. A trade whose hold spanned a 5-minute gap was dropped after its exit: selection on the path. Now kept and flagged.
3. Section 0 missed M011, M230, CPT-ROUND-TAKEPROFIT and M203. Added. My `seen_rounds.py --pages "round number"`
   search had returned one page; "round" returns twelve (L120's lesson, the same day).
- Minor, applied: freshness now ignores the touch print itself (2 of 6,757 touches); the fee is 0.24 bp at 25,000 and
  the quoted spread is 0.5-1.16 points, so the cost is 0.44-0.71 bp; the "break" leg (3 points, firing on 88% of
  touches) became cross_7_17 at 5 points with a stated baseline; the power sim states its sigmas, uses one control
  grid and 1,000 draws; the count run's reading of prints after touches is disclosed with the two quantities it
  printed; UTC day and the one-sided "beyond" are stated; forecasts recomputed (F196-F199 voided, F204-F207); R246's
  "every year" is 2021-23; Osler's gap is an analogy for δ, not the bar's basis.
- Checked myself: buys at the ask 89.7%, sells at the bid 89.6% on the 01-05 week.

## R562 FINDINGS critic (Haiku, 2026-12-17), after the run
- Verified by the critic: the NULL follows the frozen rule; the paired diff (−0.1174, SE 0.1642) and the paired hit
  difference (−0.0043, SE 0.0109) reproduced from `results/events.csv.gz`; the week table and the δ arithmetic hold.
- Blocking, all applied: (1) cross_7_17's t is 0.57, not 0.10 (I read the SE as the t; erratum row F216);
  (2) "closed" limited to ±20 points, 1 s taker entry, the ten seen weeks; (3) "no round effect at all" contradicted
  the round firing rate 0.810 against 0.79-0.80, reworded; (4) the absorption diff is post hoc and Holm 1.0, not a
  direction; (5) the pooled gross difference is +0.12 bp against the paired −0.12, both within about one SE, now
  stated; (6) a per-trade net was set beside cash per day, now "not computed as a net per day" with the reason.
- Minor, applied: t −0.71 not −0.72; the interval with t(49) 2.01; break-even hit rates written (0.24-0.27 and
  0.34-0.37); "largest week" is by net loss; drops are data end, roll or no quote; Osler's FX measure named.

## R563 room and pre-freeze critic (Haiku, 2026-12-17)
- Room of four on the replay's rules (execution, leakage, statistics, a trader's practice): what I took and left is in
  `experiments/llm_replay_v1/PREREG.md`, section "Rules decided with the room". Checked myself: Binance taker 0.05% and
  maker 0.02% on the FAQ page (a web reader, 2026-12-17); Binance hourly opens equal the previous close in about half
  the hours (so not L088's carried open); the metrics coverage look-ahead (`scripts/fetch_metrics_full.py:4-8`), fixed
  by a complete fetch.
- Pre-freeze critic, eight blocking items. Applied: H2 on the orders as set at entry (the managed mirror copies a
  timing chosen on my side; −0.016 R on driftless paths in the critic's run), the momentum test dropped from Holm (not
  a sign-flip statistic), the reflected entry stated, H3 stated as gross, the mask's derivability and the window on
  disk disclosed, the breadth count removed (it revealed delistings). Checked and tested, not a bug: pending entries
  (an entry's 24 h life equals the step spacing, so none is pending at the next step). Kept as a disclosure: the BTC
  prices of October and December (deleting the line would hide a fact I hold), with a market-neutral calls measure and
  a reading rule added against it. Minor items applied (forecasts recomputed after a new power run, funding not
  scaled at 2x/3x, days per day conservative, post-look exclusion of MSTR and NVDA disclosed).

## R563 FINDINGS critic (Haiku, 2026-12-17, after the score): 16 major, 21 minor; every number reproduced
- Verdicts confirmed under PREREG.md:160-164: trading NULL, calls none (Holm 1.0 on H1-H3; H2 lower tail 0.34).
- Checked myself before applying (`results/post_score.txt:59-69`, lines added after the critic):
  - the market-neutral line's week-clustered t p, 0.026;
  - confidence 2 at SE 0.077;
  - the 123 calls against momentum carry the whole difference with momentum (p 0.195), identical on the 352 others;
  - without the best trade, skew +0.90 and mean −0.084 R;
  - mine +0.003 R against my orders' mirror +0.045 R;
  - the time caps (71 at 120 h, 1 at 48 h, in orders.jsonl);
  - H3 SE 0.033.
- Applied:
  - The descriptive line is renamed as a re-definition after the score, with always long +0.230 R beside it, both
    p-values (exact flip 0.0085, t 0.026, neither multiplicity-corrected) and week 6's share of 46%.
  - Selection −0.071 R is stated as disagreeing with it.
  - "Momentum explains most" is replaced by the contrarian subset.
  - The confidence gap is given with its SE.
  - "A NULL bounds q at 0.60-0.65" is replaced by the estimate q ≈ 0.51 (0.43-0.58), flagged as approximate.
  - Unmeasured regime and fill stories are removed. The crowding lesson rested on one revert trade.
  - Omissions added: the trade count against the design (72 orders against about 200), the no-skill net (+0.023 R),
    style, managed X, funding not multiplied, the 7% day-count caveat, the leak rule not triggered, 11 cards removed,
    and the metrics on disk before the first step.
  - LESSONS L121 and STATUS were re-worded the same way.
- Process note: L121, STATUS and CLAUDE.md were edited before the critic read the page, against "the critic reads the
  table before any conclusion is written". They were corrected the same hour, before any commit.
