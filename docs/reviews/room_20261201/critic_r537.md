# Critic report R537 (xyz_div_premium_v1)

## ERRORS
1. FINDINGS.md:44-45 "After 16:00 ET the xyz oracle follows the perp's own book (internal pricing). The premium is then blind." No source in docs/; PREREG.md:78-80 only asserts it. Data: weekday median |change in premium| by UTC stamp is lowest at 20 (0.71 bp) and rises at 21 (1.27 bp); premium sd does not fall after the close. The "blind" claim is unsourced and the data show a change, not a flat premium. F.
2. FINDINGS.md:38 and :41-42 "during the last regular session ... the arbitrage had not done it." The window is stamps 17-20 only, about the last 3-4 hours of a 6.5-hour session, and FINDINGS.md:44 says the post-16:00 hours are unmeasured. F.
3. PREREG.md:39 "rows stamped 17:00... which is 13:00-16:00 ET." These are stamp labels. The data (item 1) fit the row at stamp h averaging (h-1, h], so W averages 12:00-16:00 ET. The convention is not stated in the PREREG. The window is still inside the session under that reading, but "13:00-16:00" is the wrong period. N.
4. FINDINGS.md:5 "One run ... at 17:34:54 UTC." run.log:1 has no timestamp. The time is the mtime of results/summary.json (17:34:54.6), the same second as freeze commit 82ab442b (17:34:54). PREREG.md mtime is 17:34:40, and results were committed later in 2f662300 (17:36:29). Git cannot order freeze and run to the second. The hash check at run start (run.log:1) shows the content was fixed. N.
5. PREREG.md:12 says the first freeze was "at about 17:45 UTC"; :15 says "Refrozen at 17:34 UTC". The fetch manifest (data/xyz_premium/manifest.json, fetched_utc 17:33:12Z) precedes the refreeze, so the premium data were on disk before the freeze. PREREG.md:93 "No premium row was read by me before this freeze" cannot be checked from the files. The undone first freeze is in no commit. N.
6. FINDINGS.md:19 reports the placebo median but omits its verdict: results/summary.json "placebo_verdict_reported": "NOT_PRICED". The same rule calls a non-dividend placebo NOT_PRICED. FINDINGS.md:40 "The placebo reads near zero, so the design itself does not invent a shift" is weak: real median r 0.127 against placebo -0.089; placebo sd of r 0.45 against real 0.26; median W-B real -2.2 bp, placebo +1.2 bp; my bootstrap P(real median <= placebo median) = 0.08. F.
7. FINDINGS.md:52-53 "With maker legs, the median event nets about +4 bp." This assumes a short captures the full D, which FINDINGS.md:47-48 lists as open. The fee labels ("Assumed fees", :51) are correct. F.
8. FINDINGS.md:57 "That is the R507/R508 kind of gap, cross-venue settlement rules." CLAUDE.md lists R507/R508 as "Kraken's funding has no interest term, so others pay the floor": a different mechanism. F.
9. FINDINGS.md:77 "MA-D1 in the register: answered for the premium." Pre-mortem items 1 and 2 (PREREG.md:75-81) are open, and CLAUDE.md reserves status words for the decisive observation. F.
10. FINDINGS.md:58-59 "trade.xyz settles and reopens, while Binance has its own rule." No source in the files. N.
11. Omitted sign: 10 of 13 usable events have W-B < 0 (results/events.csv). FINDINGS does not mention it. The direction fits partial pricing, while NOT_PRICED is a magnitude rule. F.
12. FINDINGS.md:54-55 "a few hundred euros a year" gives no capital. The lab's stake is 2,000 EUR (docs/STATUS.md:84). N.

## WEAK POINTS
- Power (docs/reviews/room_20261201/spec_d1_premium.md:71-83) uses noise sd 3.8 bp from raw hourly AAPL premium. The statistic is a 4-hour mean minus a 21-day mean; observed per-event W-B sd is 5.1 bp (3.4 without BABA).
- AVGO 06-22 has a 10-day baseline, the minimum (events.csv). Disclosed.
- The 80% interval tops out at 0.291 against a 0.25 threshold.
- PREREG.md:39 prior: the carry_tradfi lane-pass base rate (2/7) is used as P(a money gap exists). These are different quantities.
- run.log does not record the unit-test result that the stop rule (PREREG.md:101-102) requires. Not checked here.

## VERIFIED
- All 13 event r values and W-B bp match results/events.csv and my recomputation. Median r 0.127; interval 0.035-0.291; 0 of 13 >= 0.5; 8 of 13 <= 0.25.
- D/P median 11.2 bp, mean 18.2, 12.1 without BABA; BABA 92.3 bp; MU 1.46 bp under the floor; GLW and LRCX have no rows.
- Placebo median -0.089 over 12 usable.
- Code matches PREREG: 2026 holidays; W is the last NYSE day before ex, stamps 17-20; baseline ex-35 to ex-6 with at least 10 days; |atom| >= 5 bp; thresholds 0.5 and 0.25 with n >= 8; bootstrap 10,000, seed 537; placebo shifted 7 days.
- 26 inputs; PREREG sha e66f1ffc matches PREREG.sha256 and run.log.
- All events fall May-Sep 2026, in EDT; 20:00 UTC = 16:00 EDT.
- Premium stamps sit on the hour with 0-177 ms of positive jitter; the floor mapping is correct.
- Freeze commit 82ab442b holds the PREREG; results were committed later (2f662300).

## VERDICT
The arithmetic passes. NOT_PRICED under the frozen rule stands as a number. The reading overreaches. Before it goes to the owner, change: item 1 (post-close "blind"), item 2 ("last session"), item 3 (window clock times), item 6 (placebo verdict and separation), item 7 (+4 bp net), item 8 (R507/R508), item 9 ("answered"), and the PREREG timeline (item 5). State that the placebo does not separate the real events well and that the sign is mixed.
