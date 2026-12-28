# Critic, 2026-12-28, waiting-order cost and R1426

Read after the numbers, against the files.

| Claim | File | Check |
|---|---|---|
| R1422 replay +168.8 bp, 319 fills, 4.16 € | `recost.txt` lines 2-3 | matches `experiments/resting_weekend_v1/results/read.txt` lines 2-3 |
| measured cost 4.25 bp, account +173.7, 4.28 € | `recost.txt` line 4; `cost.txt` line 15 | 4.25 is the median maker-taker before 11 December |
| saving 0.12 € a day | 4.28 − 4.16 | yes |
| non-stock read UNDECIDED +12.5 t 0.76, 0.31 € | `experiments/resting_ns_v1/results/read.txt` lines 1-3 | yes |
| FX and indices never filled | replay of the same candles: EUR GBP JPY SP500 XYZ100 absent from the 70 fills | yes |
| week-ends from 13 November prices not opened | cost script reads cost columns only | yes |
| BVIV Hyperliquid not used | no BVIV read in this pass | yes |

Faults: none that move the word. The mean maker-taker cost (9.08 bp) sits above 7.85; the note uses the median, as R530 did. R1426's week-ends were already opened by R464: gate 0, written on the FINDINGS.

VERDICT: CLEAN
