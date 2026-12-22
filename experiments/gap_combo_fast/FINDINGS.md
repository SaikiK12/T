# FINDINGS: gap_combo_fast (R523), look 2

**PASS at 30 common days, by the frozen rule: NW t 3.10 for a bar of 3.0, cumulative net +0.64%.** The verdict is final. **It adds
almost nothing to R510's PASS, and it changes no decision:**
- **All of it is Kraken + Hyperliquid.** That lane brings +1.89 bp of the 1.72; Deribit + Hyperliquid brings −0.16 and failed its own
  read the same day ([R521](../xfund_dhl_fast/FINDINGS.md)).
- **27 of the 30 days are the days R510 had already read.**
- **It sits on its bar because one cost falls outside its window.** The Kraken book paid its opening (17.5 bp of its capital) on 20
  November, three days before the first common day. Charged on day 1, t falls to 1.85 and the rule says NO EARLY PASS.

- **Registry row:** R523 (trials: 1; the row stays RUNNING / PENDING, rows are not edited; the verdict is here).
- **Reproduce:** `python scripts/read_combined_gap_fast.py`, run once for this look on 2026-12-22 at 09:21 UTC (the six frozen inputs and
  the PREREG match their hashes). Look 1, at 20 days, had read NOT YET (`docs/reviews/december_reads/R523_2026-12-14.json`).
- **Every number below:** [`R523_look2_table.txt`](../../docs/reviews/december_reads/R523_look2_table.txt).
- **Not blind.** R510's PASS and R527's PASS on overlapping days were known, and R521 had been read a minute before.

## Numbers (bp of two-leg capital a day, at 1x, half in each lane)
| Series | Mean | NW t (lag 5) | Cumulative | Positive days | Worst / best day | Skew |
|---|---|---|---|---|---|---|
| **fund_book (decides)** | **1.72** | **3.10** | +0.52% | 27 of 30 | −7.9 / +5.3 | −2.12 |
| **net_book (guard)** | **2.14** | 1.52 | **+0.64%** | 18 of 30 | −23.7 / +21.5 | −0.34 |
| net_book, measured costs doubled | 1.24 | 0.79 | +0.37% | 18 of 30 | −23.7 / +20.9 | −0.28 |
| net_book minus cash (1.21) | 0.93 | 0.66 | +0.28% | 16 of 30 | | |
| Kraken lane's half of fund_book | 1.89 | 4.70 | +0.57% | 29 of 30 | −0.9 / +5.1 | 0.31 |
| Deribit lane's half of fund_book | −0.16 | −0.44 | −0.05% | 19 of 30 | −10.1 / +1.3 | −4.12 |

- **On 2,000 €:** net 0.43 € a day, 0.37 € with Kraken's opening charged, against 0.24 € for cash. The excess over cash is not
  established (t 0.66).
- **By ten days, net:** 1.24, 4.96, 0.21. The last ten days are under cash.
- **Correlation of the two lanes:** −0.05 on fund_book, but **0.59 on the net**. The plan counted on −0.04, measured on funding only. The
  price legs share Hyperliquid, so mixing the two pairs cuts the risk far less than the plan said.
- **Thirty days hold no full calendar month,** so there is no worst month and no best-month share.

## What the pass earns
- **By the mapping written before the read** (`docs/archive/december_decision_20261125.md` §2): a stake on Kraken + Hyperliquid only. R510
  had already released it (stake 1). The first pass releases, the others confirm; there is no second stake and no larger one.
- **Nothing for Deribit.** Its own read failed.

## What could invalidate this
- **The window's start flatters it:** Deribit's opening is inside (at an assumed 21 bp a leg), Kraken's is outside. The two errors
  pull in opposite directions; the page gives both.
- **Three reads of one book.** R510, R527 and R523 are correlated. Counting them as three passes would be wrong.
- One funding regime, Hyperliquid short on most pairs, paper fills.

## Forecast
F011 (2026-11-24), "R523 passes at its read", P 0.45: resolved yes (F555).
