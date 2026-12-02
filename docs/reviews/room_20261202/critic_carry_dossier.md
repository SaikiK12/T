# Critic report: carry dossier, M047 discovery, triage (room, 2026-12-02)

The critic (a Haiku room agent) returned its report as a message and did not write this file. I transcribed its
findings here, in short, with what I checked. Its full text is in the session record.

## What held (the critic's checks)
- HMRW: eq. 7, the clamp quote, 5-second sampling, "almost 80%", 3.27 and 6.63, Table 8 (BTC 37.61 of 52.55), trend
  −0.22, portfolio margin 3.3-7.8 pp, the ±3% outer cap, Prop. 3 eq. 10, eq. 17. SST: 88% / 1%, 10%, 60%, 44%,
  "more than half of the months". AHJ Prop. 3 and Cor. 3.
- The audit's counts (93 rounds, 68/15/10, 60/17, 75/9, 33/29/21, 2 maker, 88 equal weight).
- `scripts/base_rates.py`: carry 16 of 29, all 19%, settle 3 of 7.
- M047: a rerun gives 338 trades at +54.4 bp in 2021; `wide2023.log` matches `wide2023.py`.

## Findings (22, plus minor), each checked by me against the named file
1. The 2021 M047 gain is funding, not convergence: basis +16.1 bp, funding +57.3 bp, cost 19 (I reproduced it:
   `m047_discovery/split.py`).
2. HMRW Table 6 is zero-cost performance, not deviations; Table 8 gives 2024 = price 3.30 + funding 18.15.
3. "A 2021 phenomenon" overreaches a 2021-23 read with 2024+ unread.
4. "Stale price" was not tested; the 2023 wide mean is +14.8 bp, concentrated in five near-zero-volume coins.
5. Row g gave 19 bp as the entry; it is the cost (entry 30 bp).
6. HMRW's 80% is the mean absolute deviation, not the trade's return; M047 is a simplified variant.
7. Settle's 3 of 7 are gate-0 passes recorded PARTIAL (`settlehop_pred_v1`, `settlehop_exit_v1`, `settlelit_v1`).
8. Carry's 16 of 29 are in-sample or gate-0 passes; none has passed forward paper.
9. Dated futures: R502 CARRY_WEAK, R505 CARRY_NULL, R506 GRID_WEAK; R405 ABANDONED; R335 and R536 measurements.
10. The settle rung mixed the last settled rate (R223, R353, R387) with the predicted rate.
11. The forward decisions are in 2027 (R278, R390, R509); December reads are early looks.
12. The design-gap rows omitted capacity, the cash comparison and the October-November reads.
13. "Measured costs at size": the walks are $1,000-2,500 per leg.
14. The −30%/yr decay is R508's one-year window (cycle 8), not R525.
15. Nulls, R439 (+18.46%/yr, NW t 8.71, gate 0) and the ML test R531 (FAIL) were missing from the ladder.
16. R191's numbers (+1.45% in total, t 2.07, 25% invested) were missing.
17. AHJ's "(r_a − r_b)/κ" basis is the reader's derivation.
18. The Lucca-Moench "inflation" is the reader's inference; HMRW's Sharpe uses that annualization.
19. `deriv.md` has 44 lines: the draft bound is line 9, κ = 1095 line 7; the band attribution is in
    `library_digest_20261119.md:58-62`.
20. The triage cited `rounds.csv` for a quote that is in `methods.csv:57`, and misdescribed R216.
21. "No supply after 2021" in the triage: no liquid-coin supply; the wide universe had 2,320 trades in 2023.
22. The triage ranked without P, value or cost.
- Minor: `spot_1h` holes (liquid coins fine, wide run unchecked); A0's S1 run not in the repo; R498 still RUNNING;
  R531/R533/R535/R536 verdicts live in `label_caveats.md`; the cost and engine counts were incomplete; page labels
  mix printed and PDF pages; the SST 44% quote dropped "(relative to total open interest)"; the M047 P(PASS) had no
  number.

All accepted and applied (`docs/methods/carry.md`, corrections table; `m047_discovery/README.md`;
`triage_blocked.md`). Item 7's classifier question (should a gate-0 pass recorded PARTIAL count as a pass in
`scripts/base_rates.py`?) is left open: changing it moves every family's prior, so it needs its own decision.
