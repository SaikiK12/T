# GATES addenda: dated amendments and the reserved-sample reads table

`docs/GATES.md` is a frozen input:
- 61 frozen PREREGs hash it at `e7dd02fa…`, the version of 2026-11-17 (`python scripts/frozen_inputs_check.py --list
  docs/GATES.md`);
- R547's PREREG hashes the version of 2026-12-07 (`aad7b27c…`, `git show 2b1b1a340:docs/GATES.md`).

Editing GATES.md breaks the re-run check of every lane that froze it. So:
- GATES.md stays at `e7dd02fa…`, restored 2026-12-08 (repo audit, critic CR-01);
- amendments and the reads table live here, appended and dated;
- this file is append-only (`scripts/append_only_check.py`).

R547 never runs again (`experiments/stockperp_gap_v1/results/.read_started`). Its frozen GATES version stays readable
from git history.

## 2026-12-07: Kraken, Lighter, Upbit and Bithumb reserved samples
Written in GATES.md on 2026-12-07 (2b1b1a340) and moved here on 2026-12-08, word for word:

- **Kraken, Lighter, Upbit and Bithumb** (same script and rule, `docs/DATA_SOURCES.md`; written here 2026-12-07): each
  venue's contracts with no Binance perp, in `data/<venue>_hist/reserved/`. Kraken's holds 31 contracts, among them its
  stock, commodity and FX perps (`data/kraken_hist/contracts.csv`, `route`). Read only by a frozen batch PREREG that
  declares `RESERVED-VENUE-READ`, under the rules below. (Written by Claude under the existing per-venue rule; the
  owner is told in the message of 2026-12-07.)

"The rules below" are GATES.md's "Rules" for reserved samples: batch reads only, with Bonferroni over the batch and
1x/2x/3x costs; a read budget of 4 batches per sample, about every 2 weeks from 2026-11-03.

## Reads so far (supersedes the table in GATES.md, which stops at batch 1)

| Batch | Round | Frozen | Reads | Candidates | Read on |
|---|---|---|---|---|---|
| 1 | R286 `experiments/reserved_batch1` | 2026-10-21 | 2020 1/4, Gate 1/4, MEXC-only 1/4 (KuCoin and dYdX 0/4) | 10 | on or after 2026-11-03 |
| 2 | R391 `experiments/reserved_batch2` | 2026-11-03 | KuCoin 1/4, dYdX 1/4, Lighter 1/4 long tail, paired with MEXC (the engine's freshness rule kept dYdX out of every trade: audit 2026-11-04 in its registry row) | 1 | 2026-11-03 22:22 UTC |
| 3 | R392 `experiments/reserved_batch3` | 2026-11-10 | 2020 2/4, Gate 2/4 | 3 | 2026-11-10 03:15 UTC |
| Kraken 1 | R547 `experiments/stockperp_gap_v1` | 2026-12-07 | Kraken 1/4 (twelve contracts: nine stocks decide; gold, copper, EUR reported) | 1 (C1; R275's book and a spike sensitivity reported, not candidates) | one run, after the freeze |

**Reads used per sample:** 2020 2/4, Gate 2/4, MEXC-only 1/4, KuCoin 1/4, dYdX 1/4, Lighter 1/4, Kraken 1/4. Upbit
and Bithumb have none.

**Sources.**
- Rows 2 and 3: `registry/rounds.csv` (R391, R392) and `experiments/reserved_batch2/FINDINGS.md:8`.
- Row "Kraken 1": as written in GATES.md on 2026-12-07.
- R391's verdict word: `docs/reviews/room_20261125/label_caveats.md` (R391 section).

## 2026-12-21: partial read of the 2020 sample by R750's power step (disclosed, not a batch)
Before the freeze of R750 `experiments/d_macro_release_v1`, its power step (`scripts/run_d_macro_release.py power`)
read BTCUSDT 1m opens at 233 placebo clock times of 2020-2023 (non-release days, 4 h returns, one sd; no rule
statistic), about 58 of them in 2020. The reserved-sample rule was then applied: R750's window starts 2021-01-01, its
runner reads no minute before it, and its frozen power uses 2021-2023 only. Like R244's, this is a BTC-only partial
read; the 2020 read budget (2/4) is unchanged.
## 2026-12-22: are our rules too strict, too rigid, or bent? (RULE1; the money rule below is a proposal, the owner decides)
The owner asked whether our rules distort the results, and for a mathematical base that bends. Every number is printed by
`scripts/rule_check.py` (`gate`, `bayes`, `pairs`, `worlds`, `turn`, `lean`) from `registry/headline_t.csv` or from made-up books. A critic refused the first version
of this section: eight of its "fresh" pairs were not fresh, and it said "real" where it meant "large enough to see".

| Question | Measured | Reading |
|---|---|---|
| Do the test bars throw strategies away? | 78 refused tests print a t. 3 are more likely than not to hold a true t above 1: R213 (a delay measured on known years), R249 (a gap between two books, neither tradable) and R566 (carry, t 2.26, but a mean below cash) | Few effects large enough to see were refused. For small ones the tests cannot tell: a tiny edge and none look alike |
| What is a t worth here? | Outside carry a t of 2.0 is worth 1.2 and 2.8 is worth 2.6; on fresh rows alone 0.7 and 2.4. In carry 1.9 and 3.0; fresh 1.7 and 2.1 (16 tests) | 2.0 and 2.8 are not the same news. One word, NULL or PASS, hides it |
| Does the first look flatter? | 9 rules were picked at t 2 or more, then read on a window that played no part in the choice: 5 above zero, 1 at t 2 (R349). The median rule keeps 11% of its gain; the nine go from −67% to +82% | Yes, on nine pairs. This is where our results were bent, and towards too good. Selection, fading and noise are not separated |
| Is the money gate fair? | 60 trades without any edge: it opens for 44% of books with rare big losses and 68% of those hiding one. With a true edge of 0.20 sd a trade: 0% with a quarter of winners, 25% with 40% | No. It judges the shape of the gains, not the gain |

- **The repair offered to the owner that afternoon was wrong as well.** "Mean above zero and a fall under 20%" depends on the size of a trade. After 200 trades with a
  true edge of 0.20 sd, it opens for 24% of the books at 5% a trade. At 1% it opens for all of them, and for half of the empty ones.
- **Proposed money rule, one frozen input: the worst single loss one can imagine.** (1) Add that loss to the record, as if it had happened once. (2) Stake only while the mean
  is 2 standard errors above zero, on at least 20 results summed by week when they lean on each other. (3) Stake 20% divided by that loss, never more than all of it. This caps
  one such loss, not a run of losses. (4) Read again as results come: under 2, the stake goes back to zero.
- **It shuts out no shape for good.** After 60 trades it opens for 0 to 1% of the empty books whatever their shape. After 200 trades with a true edge of 0.20 sd it opens for 65 to 100%; the 55% gate gives 0% to 100%. At 60 trades, with the same edge, it opens for 0 to 18%.
- **Where it fails.** If an edge turns, the rule is slow to leave: with +0.2 sd a trade for 310 trades, then −0.2 for 250, it stays in for 46 to 47% of the bad time and gives back two thirds of what it had won
  (`turn`). Results that lean on each other and are read one by one open it for 21.5% of the empty books, against 1.4% when summed by week; the worst of 1,000 empty books loses 69 to 130% of the stake over 250 trades.
- **On seven made-up worlds** (60 trades on paper, then 250 with money, read every 10): growth of the money, 55% gate read again −12.7 to +19.9%, positive in one world; proposed rule −0.3 to +17.9%,
  positive in five. Books that lose half: 19 to 26% against 0.1 to 3.0%.
- **What it costs: time.** With a true edge of 0.20 sd a trade, one read at 60 trades opens for 18% of the good books at best. Without the imagined loss the rule is faster and grows more in the two worlds where
  the edge lasts (+6.0 against +5.3%, +22.2 against +17.9%), less where 95% are empty (−0.3 against +0.3%), and it opens for 31% of the empty books that hide a loss. R510 (30 days, 3.97 bp a day) would open near day 88
  if its worst day is 1% and its days are separate, by its summary numbers alone; summed by week, not before day 140 (20 weeks).
- **The fuller formula was tried and is not proposed.** `evidence_stake` (`scripts/stake_kelly.py`) moves a prior by Bayes and stakes half Kelly on the result. Told rightly that half of the books are real, it grows more than the
  simple rule (+25.0 against +17.9%); told 15%, less (+15.6), with fewer books cut in half (0.8 against 2.1%). It needs five inputs: the gain, the prior, the spread, the worst loss and the cost. The simple rule needs one.
- **What never bends:** the frozen test, the single read, the count of tries, the sealed windows. The third line of the table is what happens when a winner is read on the window that picked it.
- **Weakest links.** 139 of 288 pages print no t. Nine pairs are few, one second window is short (47 days for R535), and neighbouring rounds had read R303's years (`experiments/capit_v1/PREREG.md:30`). The worlds are invented: they compare rules, they do not predict gains, and they test neither the 20 results nor the weekly sum.
  The fuller formula is fooled in the same way by results that lean on each other (`lean`).
- **What the field says.** Chen and Dim, "High-Throughput Asset Pricing" ([arXiv 2311.10685v3](https://arxiv.org/pdf/2311.10685v3), read in full), on 136,000 stock strategies: "Multiple testing methods popular in finance fail to identify most
  out-of-sample performers" (abstract). A correction by family predicts better, except after "a structural break in predictability around 2004" (its figure note).

## 2026-12-26: measured rules for lanes frozen from today (R946 and `docs/reviews/rules_audit_20261226.md`)
The owner asked whether the basic rules are the best ones. These apply to new lanes only; nothing frozen changes.
- **One pass look, at the planned end.** Keep the futility stop and the kill switch; calibrate the bar on the lane's own
  noise. On made-up books at the same false-pass rate, one look at day 180 passed 79% of real edges of 3.33 bp a day,
  two looks (90, 180) 71% (R946).
- **No pass on repeated daily looks at t >= 2** (8.5% of empty books pass R514's form, 54% with a hidden loss).
- **No pass on an e-value with an estimated variance when the series may have no loss yet** (R946, hidden-loss book).
  Use `lab/anytime_v2.py`; `lab/anytime.py` floors the tail and stays only for R512.
- **Plan with the measured survival** of a gain (carry 0.18, all claims 0.15, `truth_math_20261222/shrink_fits.csv`),
  not "half".
- **Costs from the book** where it can be walked: R509's legs cost 12 to 22 bp against the flat 7.
- **The money rule of 2026-12-22 stays a proposal** until the owner answers.

## 2026-12-26: the money rule is adopted
The owner was asked whether to adopt the rule of 2026-12-22 and answered "Fais juste les bons choix" (just make the
right choices). Kiro adopted it. He can reverse it by saying so.
- **What decides a stake:** `lab.money.decide(results, worst_loss, week=None)`: mean two standard errors above zero with
  one imagined worst loss added, at least 20 results (summed by week when they lean on each other, the loss counted
  twice), stake 20% divided by that loss. The imagined loss is never smaller than the worst one seen.
- **Why not both rules together:** `go_real()` opened for up to 68% of made-up books with no edge and never for books
  whose gains are rare and large; requiring both would have kept the second fault.
- **`go_real()`** stays in `lab/gate.py` for the lanes frozen with it, and reports beside; it no longer decides. The
  allocator's page still prints it.
- **Unchanged:** a frozen test passed on unseen data first, small stakes, placed by the owner, no order from the lab.
- **Today it changes nothing:** no lane has 20 weeks of forward results.

## 2026-12-28: four reserved Kraken contracts opened by mistake (Claude)
- **What happened.** For a pilot I downloaded one-minute trade and mark candles of 149 Kraken coin contracts, 1 to 14 July
  2026, without taking out the reserved ones. Four were reserved (no Binance perp): CRO, CSPR, MNT and ZIG. No frozen page
  declared `RESERVED-VENUE-READ`. This broke the rule of 2026-12-07 above.
- **What was seen.** Only totals over all the coins together; no figure of any of the four by name. The four were taken out
  of the scratch file the same hour and the pilot was run again without them.
- **Consequence.** Those four contracts, 1 to 14 July 2026, are spent: no later batch may count them as unread. The read
  budget is left at 1/4, because no candidate was tested; the owner or another agent may count it as a read.
- **Why it could happen.** I built the list from the exchange's own page. `data/kraken_hist/contracts.csv` here marks all 195
  contracts `reserved` since the download of 2026-12-22, so its `route` column no longer tells which are. Until it is
  rebuilt, the list to use is the 31 names under `reserved/candles_1d/` in `docs/provenance/kraken_hist.json`.

## 2027-01-02: R1458 look uses the corrected runner
The 8 June 2027 look of R1458 experiments/resting_1x_fwd runs python scripts/run_resting_1x_fwd_fixed.py look, not the frozen runner scripts/run_resting_1x_fwd.py. The frozen runner is superseded: it omits lines the page promises, and both runners write 
esults/look.txt. docs/GATES.md is a frozen input of 83 PREREGs, so this note is appended here.

## 2027-01-02: R1458 withdrawn before any read
The note above, that the 8 June 2027 look of R1458 runs the corrected runner, is withdrawn. R1458 is retired before any read: CLAUDE.md rule 8, young venue. R1425 is read on 8 June 2027 with its own frozen runner. Nothing is added to that read.
Correction of the 2027-01-02 look note: the path was results/look.txt. A carriage return split that word when the note was appended. The note itself is withdrawn with R1458.
