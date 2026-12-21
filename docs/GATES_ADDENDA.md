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
