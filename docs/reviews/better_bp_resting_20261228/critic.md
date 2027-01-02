# Critic, 2026-12-28, waiting-order cost and R1428

Read after the numbers, against the files.

| Claim | File | Check |
|---|---|---|
| R1422 replay +168.8 bp, 319 fills, 4.16 € (not leverage 1) | `recost.txt` lines 2-3 | matches `experiments/resting_weekend_v1/results/read.txt` lines 2-3 |
| pooled median maker-taker 4.25 bp | `cost.txt` line 15 | yes, over names and hours |
| own-contract median 4.14 € a day, third quartile 4.07 € (not leverage 1) | `experiments/resting_weekend_v1/results/own_cost.txt` lines 5-6 | yes; mean fill cost 7.8 and 9.7 |
| non-stock read UNDECIDED +12.5 t 0.76, 0.31 € (not leverage 1) | `experiments/resting_ns_v1/results/read.txt` lines 1-3 | yes |
| FX and indices never filled | replay of the same candles: EUR GBP JPY SP500 XYZ100 absent from the 70 fills | yes |
| week-ends from 13 November prices not opened | cost script reads cost columns only | yes |
| BVIV Hyperliquid not used | no BVIV read in this pass | yes |

Correction, 2027-01-02: the first critic marked CLEAN a 4.28 € recost at the pooled median 4.25 bp. That median is not the account's cost. R1422's fills sit on the thinner names; charged with each contract's own recorded cost the book is 4.14 € a day at the own median and 4.07 € at the own third quartile (not leverage 1). The 7.85 charged by the frozen page is next to the 7.8 bp mean of those fills. "Cost is not the wall" still holds. The non-stock read is R1428; R1426 is the Asian weekday nights. R1452 later asked 1% on indices, metals and currencies. Every EUR/day figure here is not leverage 1: the resting lanes put 15% of capital per fill, on at most the first 19 fills (up to 2.85x capital gross); 5x is the suggested margin setting.

Faults: the first recost used the pooled median. R1428's week-ends were already opened by R464: gate 0, written on the FINDINGS.

VERDICT: the 4.28 € headline is withdrawn; own-contract cost 4.14 € / 4.07 € (not leverage 1); R1428 UNDECIDED stands.
