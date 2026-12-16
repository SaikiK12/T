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
