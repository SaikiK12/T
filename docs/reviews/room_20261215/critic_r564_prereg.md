# Pre-freeze critic: R564 idx_residual_v1 (draft PREREG, read-only review)

Scope: PREREG.md (draft), run.py, test_run.py, power_sim.py (no power_sim.txt yet), nq_absorb_v1 PREREG cost lines,
CLAUDE.md "4. Make". Nothing was written under /home/user/T. Two power-sim draws were run in memory (no files).

Lab check (seen_rounds): `--pages "lead-lag"` hits are EDGE_MAP, MEXC_EDGES, REELS_TRANSCRIPT, VENUE_STRUCTURE and
archive pages, all crypto or cross-venue. `--pages "residual"` hits are miss_151_a.md (R287 perp residual, NULL),
options and factor reviews. None covers CME index futures. The only prior mention is docs/reviews/open_questions.md:88
(IDXRES1, the same question, not yet tested). I did not re-search "ES NQ" beyond a grep, which found no earlier NQ/ES
residual test.

## Verified clean

- **Look-ahead (A): no leak found in the runner.**
  - run.py:53 "A bar starting at T - 1 min closes at T, so it is the price 'at T'." The merge_asof at run.py:57 is
    `direction="backward"` on `end = start + 1 min`, so only bars already closed at T are used.
  - run.py:80 "# the previous `window` complete rows, strictly before T": the window excludes row T.
  - run.py:105 "t0 = sig.index + pd.Timedelta(minutes=lag)": entry is at T+1 with the bar ending T+1.
  - The q quantile (run.py:85) uses the same strictly-prior window.
  - The 17:00-18:00 halt and weekends are NaN through the 5-minute staleness rule (run.py:58-59).
  - Costs use the entry price (run.py:118-119); no future price enters the sizing.

- **Units and fees (C), checked by hand:**
  - MNQ fee: run.py:36 `"micro": {"NQ": 1.206 / 2, ...}`. $0.603 per side pair, 2 $/point, gives 0.603 points. Correct.
  - MES fee: run.py:36 `"ES": 1.206 / 5`. 5 $/point gives 0.2412 points. Correct.
  - ES leg scaling: the hedge in dollars is b x N_NQ/N_ES, so its cost in bp of NQ notional is b x cost_pt/ES_price x 1e4.
    run.py:118-119 does this. Correct.
  - Fermi (PREREG:51-53): NQ 0.50 bp, ES leg 1.3 x 0.491/6900 = 0.93 bp, total 1.43 bp. Arithmetic agrees.
  - Hedge sign (run.py:111-114): gross = d(rn - b*re) with d = -sign(gap). Correct.

- **Day-clustered t (D):** run.py:137 `se = sqrt(sum((s_g - m n_g)^2))/n * sqrt(G/(G-1))` is the correct cluster-robust
  SE of the trade mean.

- **Roll and grid:** run.py:66 NaNs a return across an instrument change. The per-leg iid check (run.py:108) drops
  trades that roll inside the hold. Correct for the .v.0 series.

- **Tests:** test_run.py has 19 `def test_`, matching PREREG:80. The "mutation 21 of 21" claim has no file in the
  folder, so I could not verify it (see item M-10).

Items below are numbered. BLOCKING means the test can return a false PASS or the design cannot certify the decision
as written. MINOR means it should be fixed or stated, but does not change the verdict by itself.

## Items

**1. BLOCKING (A, E): the regression window mixes overnight and RTH rows, so the fit, b and q are not the RTH scale.**
- run.py:81 (PREREG line 81) "5-minute marks on all Globex minutes": the grid is every Globex 5-minute mark, about 276 a
  day (23 h x 12, assumed from the CME Globex schedule). The 663-row window is therefore about 2.4 trading days, and
  about 73% of its rows are overnight.
- Decision rows are RTH only (run.py:31, `RTH = ("09:35", "15:50")`). RTH 5-minute residual variance is much larger
  than the overnight variance, so q (the window's P90 of |residual|, run.py:85) is set on an overnight-dominated scale.
  RTH gaps then exceed q more often than 10%, and the trades are the RTH tail, not the reel's 10% rule.
- The fit also mixes betas. If RTH beta on ES differs from the overnight beta, the RTH gap contains
  (b_RTH - b_mix) x ES_return. The position is then net long or short ES, and the trade becomes a bet on ES's own last
  5-minute return. That is a known intraday reversal channel that the power sim cannot produce (item 6).
- **Fix:** fit and take q on RTH rows only (663 RTH rows is about 8.5 days), or standardise the gap by the RTH residual
  scale. Report supply (the share of RTH marks above q) and the mean hedge error (b_mix against b_RTH) as primary rows.

**2. BLOCKING (E): ZN is fit but not hedged, so the trade carries an unhedged ZN bet.**
- run.py:114 `gross = d * (rn - sig.b_es.values * re)`: the P&L has no ZN term, but the gap does (run.py:86,
  `gap = y[t] - X[t] @ b` with b from ES and ZN).
- So d = -sign(gap) depends on ZN_T through b_zn, while the P&L carries NQ's exposure to ZN over the next 5 minutes. Any
  ZN 5-minute reversal or drift that correlates with the sign of d lands in the gross as edge.
- PREREG:87 "ZN is not traded, as in the reel". REELS_TRANSCRIPT.md:797 shows the reel's hedge was ES only. Replicating
  the reel is fine, but the test must not count this channel as edge.
- **Fix:** run a labelled control regressing the trade's gross on the next 5-minute ZN return, or hedge ZN with its own
  ratio. Report both. Without this, a PASS cannot be attributed to the NQ residual.

**3. BLOCKING (B): the design does not separate the bias that a t of 2 can see.**
- The SE is small. With 1,700 trades and a trade sd near the residual sd (2.7 bp, PREREG:114), SE = 2.7/sqrt(1700) =
  0.065 bp. PREREG:62 says "a mean's SE near 0.2 bp" (arithmetic does not match its own sd; see item 12).
- At 0.065 bp, a PASS (t >= 2) needs a net bias of only about 0.13 bp. Any bias from the price construction is larger
  than that. So the false-pass risk is bias, not noise.
- The primary cell (entry at T+1, run.py:105) removes bounce and asynchrony that finish within one minute. It does not
  remove:
  - bounce or asynchrony that persists past T+1 (the exit at T+6 is also a last-trade price; its noise is unrelated to
    the gap, so it adds noise, not bias, but a fast-moving ES after a release can have a persistent sign);
  - the news effect in item 8;
  - the fact that the close is the last print before T+1, not an executable price at T+1 (see item 4).
- **Fix:** before the freeze, add placebo cells that must come out at zero: (i) entry at T+2 and T+3 (gross should decay;
  a flat profile means a price artifact); (ii) random decision times with the same |gap| distribution; (iii) TBBO mid
  for both the gap and the entry, once the nq_tbbo data are restored. State the gross bias each placebo allows.

**4. MINOR (B): the entry price is not an executable fill.**
- run.py:105-109 uses the close of the bar ending T+1 (the last print before T+1). An order sent at T+1 fills at the next
  print after T+1 plus latency. The runner's price can be up to a minute older than the decision.
- The stance is conservative for a reversion (the within-minute reversal is skipped), but the cell is not a fill.
  State the fill rule. The entry-at-T cell (PREREG:104-105, "the optimistic entry at T") is labelled correctly.

**5. BLOCKING (C): the cost provenance is not recorded, and the cost decides the PASS.**
- run.py:35 `SPREAD_PT = {"NQ": 0.745, ...}`; PREREG:20 "spread 0.745 points on its trades (run)".
- The only source is nq_absorb_v1/PREREG.md:84-86: "the quoted spread before each NQ trade has mean 0.745 points,
  median 0.75, 12% of prints at one tick". No results file in experiments/nq_absorb_v1/results shows 0.745. The closest
  output, results/post_run.txt:27, is a different quantity: "spread paid per round trip, points: min 0.25 max 1.875
  median 0.625".
- A median of 0.75 is three NQ ticks, which is implausible for RTH. It may be the whole Globex session, a quote-timing
  artefact, or a thin-hour sample. The CLAUDE.md rule ("A number the lab has already measured is quoted from its file
  with path:line") is not met.
- The cost is 1.43 bp per trade, of which 0.93 bp is the ES leg. The ES leg is "one tick (assumed)" (PREREG:54).
- **Fix:** name the file, the window and the session of the 0.745 figure, and rerun it on the RTH window of the
  decision. Quote the ES spread from a measured TBBO or MBP sample of MES or ES in RTH. Report net at 1x, 2x and 3x as
  the decision (2x is already in the PASS rule, PREREG:94).

**6. BLOCKING (D): day clustering is too fine for a rule that can be driven by regimes.**
- run.py:128-137 clusters by ET day. Days in a week share volatility, news flow and sometimes a drift. With weekly
  shocks, the day-clustered SE understates the true SE by up to sqrt(5) for a five-day week, so t = 2 can be t = 0.9.
- The lab rule (CLAUDE.md "Make", "dependence one level above the level it blocks on") says the false-alarm simulation
  uses one level up. power_sim.py:35 draws only a weekly volatility multiplier, with no weekly mean shock, so it cannot
  produce the false pass that weekly clustering would catch.
- **Fix:** cluster t by week (and report day clustering as a sensitivity), and add a weekly common mean shock to the null
  in power_sim.py.

**7. BLOCKING (G): scheduled-news minutes are not excluded and can drive the gap.**
- PREREG:133 "The release minutes (08:30 and 10:00 ET) fall at or before the first decision time, or on one mark, and are
  not excluded."
- Example: decision T = 10:05. The return (10:00, 10:05] (run.py:63-67 via price_at, run.py:53-57) contains the 10:00
  release shock. The gap is the fast-leg divergence after release, and the entry at T+1 is 6 minutes after the release,
  after the asynchronous catch-up has largely happened. A catch-up of a lagging leg is a spurious reversal that this rule
  would count.
- FOMC (14:00 ET) and the 08:30 releases inside the 663-row window (run.py:80) also inflate q.
- **Fix:** exclude decision times within 15 minutes after each scheduled release and FOMC, and the 663 window's rows in
  those minutes, in the primary. Report the news-minute cell separately.

**8. MINOR (G): no CME holiday or half-day calendar.**
- run.py:103-104 uses weekdays only (`loc.dayofweek < 5`). Thanksgiving, Christmas Eve and similar half-days have thin
  prints after the early close. The staleness rule (run.py:58) catches most of it, but not thin trades that are not
  stale.
- **Fix:** an explicit CME holiday and early-close list (from the CME calendar), excluded from the primary, with the
  count of excluded trades reported.

**9. MINOR (G): ZN's afternoon is thin, and its prices are stale within the 5-minute tolerance.**
- ZN's cash session ends about 15:00 ET (assumed from the CBOT schedule; not checked in the sources held). From 15:00 to
  15:50 its bars are sparse. A stale ZN price inside STALE (run.py:29) gives zero ZN returns and then a jump, which feeds
  the gap through b_zn.
- **Fix:** report the primary with decision times up to 14:55 as a sensitivity, and check the fraction of ZN 5-minute
  returns that are exactly zero.

**10. MINOR (C): integer contracts and fees.**
- At b = 1.3, one MNQ (54,000 USD notional at 27,000) needs 2.03 MES (34,500 USD per contract). The runner uses the
  fraction (run.py:118). Expected cost is linear in |b|, so rounding changes the mean little, but not the tracking
  error (PREREG pre-mortem 4). The 2x cell covers part of it.
- Clearing, NFA and any exchange fee not in IBKR's line are not in the 1x cost (PREREG:94 says so, not checked). Fine if
  the 2x and 3x rows are reported as the decision, as in item 5.

**11. MINOR (E): q uses in-sample residuals.**
- run.py:84-85 takes the 90th percentile of residuals from a fit on the same window. Shrinkage is about sqrt((n-2)/n) =
  0.998, so the effect is negligible. State it, do not fix it.

**12. MINOR (PREREG arithmetic):**
- PREREG:55-56 says the mean |gap| beyond P90 is "about 5.3 bp" for a Gaussian. With sigma = 4.45/1.645 = 2.7, the
  Gaussian value is 2.7 x phi(1.645)/(1 - Phi(1.645)) = 2.7 x 0.1031/0.05 = 5.6 bp. Fix the number.
- PREREG:62 "mean's SE near 0.2 bp (assumed residual sd)": at sigma 2.7 the SE is 0.065 bp (item 3). Give both, with
  the sd used.

**13. MINOR (F): the residual sd of 2.7 bp understates a heavy-tailed residual.**
- The sd is backed out from P90 = 4.45 bp under a Gaussian (PREREG:114, power_sim.py:19). For Student-t with 3 degrees
  of freedom, the 95th percentile of |X| is 1.36 sd, so sd = 4.45/1.36 = 3.3 bp. For t5, sd = 2.85 bp.
- **Fix:** add scenarios at sd 3.3 bp and 5.5 bp, both with the t-distribution, and state which the real residual will
  resemble (measure its kurtosis in the RTH window before the freeze).

**14. BLOCKING (F): the power simulation does not run the runner's grid or its decision timing. Its power and false-alarm
rows cannot certify the decision as written.**
- power_sim.py:3 "Synthetic RTH days": the grid is 79 RTH marks a day (power_sim.py:27, `marks()` 09:30 to 16:00).
  The runner's grid is every Globex mark (run.py:193). The sim's window (663 rows) is about 8.4 trading days; the real
  one is about 2.4 days. So the sim's threshold and b are estimated on a different window.
- power_sim.py:6-7: "Prices move only at the 5-minute marks, so the entry one minute after T fills at T's price (the
  runner's lag-1 cell without the asynchronous-close effect)." The code agrees: power_sim.py:49-51 builds the 1-minute grid
  as M + k for k = 0..4, all carrying the mark's price. So P(T+1) = pn[T] and the sim's entry is at T's price. That is
  the lag-0 cell, not lag-1. The sim also has no within-minute reversal, so it cannot test the lag-1 cell's loss of the
  first minute.
- Missing from the null: intraday volatility shape (U-shape), overnight rows, the release shocks (item 7), bounce and
  asynchronous closes, the ES-beta mismatch (item 1), unhedged ZN (item 2), weekly mean shocks (item 6), and fat tails
  (item 13).
- My two-draw check (in memory, no files): sigma 2.7 with rev 0 gives NULL, gross -0.06, net -1.67 bp, 1,870 trades;
  sigma 2.7 with rev 0.35 gives LEAN, gross +1.74, net +0.13, 1,887 trades. The gross tracks rev x mean|gap|, so the
  sim is internally consistent with the runner's trade function, but it is one draw each.
- **Fix:** build the sim on the runner's full Globex grid (synthetic overnight and RTH with their own vol and beta), with
  the lag-1 entry drawn at T+1 (within-minute price path), and add items 6, 7 and 13. Run 150 draws a row as planned, and
  report the sim's P(NULL) at sd 2.7, 3.3 and 5.5.

**15. MINOR (G): the month rule counts months with trades, equally weighted.**
- run.py:147-149 and PREREG:94-95: `pos = (by_m > 0).sum()` over months that have trades, so a month with one trade
  counts like a month with fifty. The 60% rule is therefore a count of noise in thin months.
- **Fix:** count months with at least 10 trades, or weight by trade count; state the rule before the freeze.

**16. MINOR (D): decide's PASS needs 2x > 0 (m2) but not its t.**
- run.py:150 requires `m2 > 0` on the mean of net2 with no SE. Fine as a sign check, but the 2x cell should be reported
  with its SE beside it (the rule's own standard).

**17. MINOR (G): the data window and the seen-before check.**
- PREREG:67 pulls "2026-01-01 to 2026-11-21". That is the same calendar as R558 and R559 (NQ, one week of TBBO,
  STATUS.md:158-171). Overlap with a lane that found NQ flows to be weak is not independence; state the overlap.
- The data (ES, NQ, ZN 1-minute) have not been checked against the sealed-window list (CLAUDE.md "sealed-window list").
  Check before the freeze.

## Table

| Item | Type | Fix in one line |
|---|---|---|
| 1 | BLOCKING | Fit b and q on RTH rows only (or standardise the gap by RTH scale); report RTH supply and beta mismatch. |
| 2 | BLOCKING | Hedge ZN too, or add a control regressing gross on next ZN return; report with and without. |
| 3 | BLOCKING | Add placebo cells (entry T+2, T+3, random times, TBBO mid) that must give zero bias. |
| 4 | MINOR | State the fill rule (next print after T+1 plus latency), and label the bar close as not executable. |
| 5 | BLOCKING | Name the file and session of the 0.745 spread, rerun it on RTH, and measure the ES spread rather than assume one tick. |
| 6 | BLOCKING | Cluster t by week (day as sensitivity); add weekly mean shocks to the sim null. |
| 7 | BLOCKING | Exclude 15 minutes after 08:30, 10:00, 14:00 releases and FOMC from the primary; report them separately. |
| 8 | MINOR | Add a CME holiday and early-close calendar; exclude and count. |
| 9 | MINOR | Report a sensitivity with decisions up to 14:55 (ZN thin after 15:00); count zero-return ZN bars. |
| 10 | MINOR | State the fractional-hedge rule; add clearing and NFA fees to the 2x line. |
| 11 | MINOR | State the in-sample residual quantile; no change. |
| 12 | MINOR | Fix 5.3 to 5.6 bp and show SE both at sd 2.7 (0.065) and as written (0.2), with the sd used. |
| 13 | MINOR | Add sd 3.3 and t-distributed scenarios; measure kurtosis of the real residual before the freeze. |
| 14 | BLOCKING | Run the sim on the full Globex grid, with lag-1 entry on a within-minute path, and items 6, 7, 13 added. |
| 15 | MINOR | Count months with at least 10 trades, or weight by trade count. |
| 16 | MINOR | Report the 2x SE beside its mean. |
| 17 | MINOR | State the overlap with R558/R559 dates; check the sealed-window list. |
| M-10 | MINOR | The "mutation 21 of 21" claim has no file in the folder; attach the mutation script or drop the claim. |

Blocking count: 8 (items 1, 2, 3, 5, 6, 7, 14, plus the regime point in item 1). Freeze is not ready until the blocking
items are fixed and the power sim is rerun on the corrected design. The reel's own result is one paper trade
(REELS_TRANSCRIPT.md:797-798: "long 1 NQ, short 2 ES", "paper trade, before commissions"), so no pass or fail on it is
evidence.

## What I verified (2026-12-18, main session)
- Items 1, 2, 6, 7 and 14 are true on the code, and are fixed in `experiments/idx_residual_v1/run.py` and
  `power_sim.py`; the PREREG's "Critic" section gives the fix for each.
- Item 3 is half true: the SE is about 0.1 bp, but a PASS needs net > 0 at 2x (a gross near 2.9 bp), so a 0.13 bp bias
  cannot make one. It can make a gross verdict; decay cells (T+2, T+5) and an ES-direction diagnostic were added.
- Item 5 is partly wrong: the 0.745 points has a source (`experiments/nq_absorb_v1/PREREG.md:84-86`, measured before
  R558's freeze), and R559 measured 0.71 points on nine 2026 weeks (`experiments/nq_absorb_conf_v1/results/post_run.txt:28`).
  The ES tick stays assumed.
- The rebuilt power simulation then showed two errors of my own: the mutation harness counted import failures as kills
  (fixed with an unmutated control), and the simulated 5-minute marks drifted after day 1 (`iloc[::5]` on 391-minute
  days; fixed by selecting marks by clock time). Both are in the PREREG and in L122.
