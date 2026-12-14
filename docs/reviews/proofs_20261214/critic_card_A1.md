# Critic of the card A1 proof table (Haiku, 2026-12-14), and my checks

The critic re-ran `scripts/proof_a1_axes.py` and reproduced the first `proof_a1_run.txt` byte for byte. Verdict on the
first version: **NOT READY**, 7 blocking and 9 minor items. Its report, condensed to its claims (quotes are its own):

| # | Kind | Item | My check | Fix in this version |
|---|---|---|---|---|
| 1 | Blocking | Row 8 called 79 bp the break-even; the recost row reads "95.8 \| 79.1" under "Break-even c (bp) \| Cash c (bp)" | Confirmed at `docs/reviews/recost_20261130.md` (kraken+hyperliquid row) | Row 8 gives both: break-even 95.8, cash 79.1 |
| 2 | Blocking | Row 4 said "Proven with an exception" while the record contradicts the page: one contract at 0.01, 70 prints above 0.5%, 18 above 1% | Confirmed: run §4 now prints KAITO at 0.01; run §1 prints 70 and 18 | Row 4 verdict: "Contradicted on a few contracts"; the counts are in the run |
| 3 | Blocking | Row 6: 18 trades had "no HL file" (BONK, FLOKI, NEIRO are kBONK, kFLOKI, kNEIRO); "mostly delisted" was not shown | Confirmed: after the k-prefix map, run §3 checks all 238 (0 missing), max 7.3% CHILLGUY. New in run §2: 100.0% of zero prints come after the coin's last non-zero print | Script maps the names; row 6 quotes the new lines |
| 4 | Blocking | Row 15 called both Kraken rows impersonations; "www.krakenaccess.com" is "Biens_divers/Crypto-actif" | Confirmed in the raw CSV | Row 15 names each row's category |
| 5 | Blocking | Row 13: "about 5% a year" from one snapshot | Confirmed: the record has no removal dates | "5 of 111 absent in one snapshot; no annual rate" |
| 6 | Blocking | R555 fee: 7.5 bp exists only with BNB | Confirmed; R555's PREREG states the BNB assumption at `experiments/lst_fwd_v1/PREREG.md:111` | "10 bp regular, 7.5 bp only when fees are paid in BNB" |
| 7 | Blocking | The page cited this report before it existed | Confirmed | This file |
| 8 | Minor | Row 10: "23 dlt-only" not in the run; 59% had no formula | Run §4 now prints 81 + 2 with "europa", 21 "dlt" only, 2 none. The 59% comes from x = (1/L − m)/(1 + m), the lab's formula at `docs/reviews/answers_20261124.md:15` | Row 10 states the split and the formula (58.7%; 61.7% on entry notional) |
| 9 | Minor | Row 12: the FAQ's termination concerns the losing, liquidated position | Agreed | Row 12 rests the naked-leg risk on the "settle any contract" clause |
| 10 | Minor | Row 1 rests on "no dampening" plus prints; the run's "about half the time" was unsourced | The stated formula holds the premium only; the benchmark is Hyperliquid's own 51.84% (run §2) | Row 1 cites both; the run line now points to section 2 |
| 11 | Minor | Row 3 should state the band where F sits at the floor | Agreed | \|0.01% − P\| ≤ 0.05% per 8 h |
| 12 | Minor | Row 17: range, SE, partial year; STRATEGY_BOOK says −34% | Run §6 now prints range −21.6 to −108.6%, mean −51.2, SE 12.4, last day 2026-09-30 | Row 17 and the card show the median with its range |
| 13 | Minor | Row 16: "occasional" is the author's reading | Confirmed at `answers_20261124.md:42-44` | Row 16: occasional status and the rate assumed |
| 14 | Minor | Row 5: "No A1 rule reads the cap" had no path | grep finds only a docstring at `scripts/run_xfund_eea.py:4` | Rows 4 and 5 cite the grep |
| 15 | Minor | Row 12b: the ADL trigger was not quoted | Agreed | Trigger quoted |
| 16 | Minor | No sizing line for 100 € cases; no exit path for a delisted contract | The card's exit rule names a withdrawn contract (`docs/strategies/STRATEGY_BOOK.md:70`); how Kraken closes it was not read; minimum lots were not checked | Listed under "Not checked" |

Every item was accepted. As in L051 and L053, all seven blocking items leaned toward the cleaner story.
