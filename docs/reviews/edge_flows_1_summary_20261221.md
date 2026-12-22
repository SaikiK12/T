# Track B forced flows, campaign 1: three lanes, all NULL at gate 0 (2026-12-21, 26 trials)

Task edge-flows-1, branch `kiro/edge-flows-1`. The campaign asked whether forced flows pay a taker or a patient maker
at their own clock: liquidation bursts (R650, R652) and the US spot-ETF fixing hour (R651). All three lanes fail gate
0 on their development samples. Every holdout stays sealed and unspent. No forward lane and no workflow were added,
because the frozen rule of FEAT-006 gives a forward lane only to a lane that passes or reads DEV_ONLY.

## Data downloaded

All data sit in the gitignored `data/` folder (4.3 GB of the track's 18 GB budget). Details, URLs and missing files
are in [edge_flows_1_sources_20261221.md](edge_flows_1_sources_20261221.md).

| Folder | Script | Content | Files | Size | Provenance |
|---|---|---|---|---|---|
| data/tardis_free/liquidations | scripts/fetch_tardis_free.py | Tardis free first-of-month liquidation prints, binance-futures, bybit, okex-swap, 2021-01-01..2026-12-01 (72 days a venue) | 216 of 216 exchange-days | 73 MB | [tardis_free.json](../provenance/tardis_free.json) |
| data/tardis_free/bars100ms | scripts/fetch_tardis_free.py | 100 ms trade bars built while streaming the Tardis trade files (BTC, ETH, SOL, XRP, DOGE on 3 venues; 1.44 billion trades) | 1062 of 1080 | 3.9 GB | [tardis_free.json](../provenance/tardis_free.json) |
| data/tardis_free/okx_instruments.json | scripts/fetch_tardis_free.py | OKX contract values (ctVal) of the five swaps, current values | 1 | 4 KB | [tardis_free.json](../provenance/tardis_free.json) |
| data/binance_1m | scripts/fetch_binance_klines_1m.py | Binance 1m klines BTCUSDT and ETHUSDT, USD-M and spot, 2023-01..2026-12-20, every zip checked against its `.CHECKSUM` | 268 of 268 zips | 359 MB | [binance_1m.json](../provenance/binance_1m.json) |

The 18 missing trade files are instruments not yet listed (Bybit SOL, DOGE and XRP in the first half of 2021, OKX SOL
on 2021-01-01). No 2020 file was requested (reserved sample, docs/GATES.md).

## Missing sources and probes

- **ETF flows.** No no-key daily history of US spot-ETF net flows was found. farside.co.uk returns 403, coinglass needs
  a key, iShares downloads return the site page, SEC EDGAR gives shares outstanding quarterly only. bitbo.io shows
  about the last 10 trading days, so it is a forward scrape route only. R651 therefore ran without a flow cell.
- **OKX liquidation-orders REST** works without a key but serves only the last few hours (an `after` cursor 1 to 30
  days back returns nothing). It can feed a live recorder, not a backfill.
- **OKX daily trade zips** exist for every calendar day from some date between 2021-03-15 (404) and 2022-06-15
  (present), about 22 MB zipped a day for BTC-USDT-SWAP. They carry no liquidation flag.
- **Binance and Bybit REST** are blocked here (fapi.binance.com 451, api.bybit.com 403). Coinbase 1m candles work.
- **Not fetched:** Tardis free quotes and 25-level book snapshots on the same first-of-month days (BTC and ETH on three
  venues would be about 9 GB raw).

## Lanes and verdicts

Costs: 1x is VIP0 fees plus half spreads as frozen in each PREREG; 2x and 3x double and triple that cost. Units are
bp per trade (R650, R652) or bp per trade day (R651). t is clustered on calendar days (R650, R652) or Newey-West
(R651).

| Round | Lane | Primary rule | n | Gross | Net 1x | Net 2x | Net 3x | t at 2x | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| R650 | [b_liqflow_v1](../../experiments/b_liqflow_v1/FINDINGS.md) | Passive fade of a liquidation burst, K=1, post d=5 s after receipt, exit h=300 s | 408 fills | -0.14 | -7.82 | -15.49 | -23.17 | -3.34 | NULL |
| R651 | [b_etffix_v1](../../experiments/b_etffix_v1/FINDINGS.md) | BTC: hold 15:00-16:00 New York on the side of the move since the previous 16:00 (taker) | 676 days | +1.42 | -9.58 | -20.58 | -31.58 | -9.03 | NULL |
| R651 | same, maker cost | same rule at 4 bp maker round trip | 676 days | +1.42 | -2.58 | -6.58 | -10.58 | -2.89 | NULL |
| R652 | [b_liqlag_v1](../../experiments/b_liqlag_v1/FINDINGS.md) | Taker follow on each other venue after a burst, K=1, d=1 s, exit h=60 s | 1,165 legs | -3.62 | -14.55 | -25.48 | -36.41 | -15.13 | NULL |

Diagnostics that matter for what comes next:

- **R650 by venue (2x):** Binance -76.8 bp (n 8; its forceOrder stream shows at most one print a second, so few
  bursts reach K), Bybit -13.5 bp (n 207, gross +2.4), OKX -15.1 bp (n 193, gross -0.4). None of 3 venues is
  positive. All 12 cells are negative at 1x; the best gross is +0.42 bp against a 1x cost near 7.7 bp. Trading on
  the exchange clock (zero print lag) gives gross -0.7 bp, so latency is not the cause.
- **R650 by side:** fading forced sells (buying after long liquidations) has gross +6.1 bp (n 224, net -1.6 bp at 1x,
  t about 1 on a per-trade sd of 87 bp). Fading forced buys has gross -7.7 bp (n 184). This is a post hoc read of 24
  unscored side cells.
- **R652 by pair and side:** 0 of the 4 venue pairs with at least 20 legs is positive at 2x (the gate's minimum).
  The two Binance-as-A pairs are too small to count: Binance > OKX is +9.5 bp at 2x (n 8) and Binance > Bybit +7.4
  bp at 1x (n 2). The other venues have already moved about +2.5 bp
  (median +0.7) in the forced direction when the order arrives, then partly revert. Following forced sells loses 7.4
  bp gross (n 663); following forced buys makes +1.3 bp gross (n 502). The 84 legs where venue B had not yet moved
  lose 4.4 bp gross. The exchange-clock reading is -3.8 bp, so again latency is not the cause.
- **R651 by year:** the primary rule made +10.5 bp gross in 2024, -4.2 in 2025 and -2.9 in 2026. The same chase rule
  was stronger in 2023, before the ETFs launched (+11.8 bp gross, t 2.30), which is the opposite of the mechanism. The
  weekend and holiday placebo difference is +5.48 bp (t 1.79). Every one of the 6 cells is negative at 1x maker.

On the side split, prices revert up after long liquidations: +6.1 bp gross at 300 s on the burst venue (R650) and
+7.4 bp at 60 s on the other venues (R652, the opposite of its follow rule). This is one post hoc observation on one
event set, not two. R652 imports R650's detector, so both lanes read the same bursts, and the other venues' prices
move almost one for one with the burst venue's. It was picked from 40 unscored side cells (24 in R650, 16 in R652).
The size is below the 1x cost of a taker exit.

## Holdouts still sealed

| Round | Holdout | Status |
|---|---|---|
| R650 b_liqflow_v1 | 18 first-of-month days 2025-07-01..2026-12-01, 3 venues | unread |
| R651 b_etffix_v1 | 55 NYSE full days 2026-10-01..2026-12-18 | unread |
| R652 b_liqlag_v1 | same 18 days as R650 (shared files) | unread |

R650 and R652 share their 18 holdout days. A later lane may spend them once, with its rule frozen before any read.

## Forward lanes

None. No lane passed or read DEV_ONLY, so no forward PREREG, script or `.github/workflows/kiro-b-*.yml` was created.

## Registry

- `registry/rounds.csv`: R650 (appended before its run, RUNNING/PENDING, 12 trials), R651 (DONE/NULL, 6 trials), R652
  (DONE/NULL, 8 trials). The R650 row still reads RUNNING/PENDING. The file is append-only
  (scripts/append_only_check.py), `lab.registry.validate` and `lab.registry.append` both reject a second row with
  the same id, and the repo has no precedent for a status-only correction row: earlier corrections are new rounds
  with their own id that supersede the old one (R200, R500, R502, R504, R505). So the row was left as it is. The
  verdict of R650 is NULL in its FINDINGS.md, in `registry/methods.csv` M950 and here. **Open owner question:** the
  repo holds 72 RUNNING rows, mostly live forward lanes, so this stale row reads like a live one, and AGENTS.md makes
  rounds.csv the authority for verdicts. The owner should choose between a status-close helper in `lab.registry`
  (a closing row that names the round it closes) and a superseding round id (for example "R65x closes R650: NULL, 0
  new trials"). Neither was added in this campaign, because either one sets a registry-wide rule.
- `registry/methods.csv`: M950, M951, M952 TESTED (each NULL). Source methods updated: M435 (live Bybit liquidation
  tape, UNTESTED -> TESTED, rid R650 and R652; the live tape itself is not yet tested) and M304 (ETF fixing hour,
  QUEUED -> TESTED, rid R651; the flow-conditioned form stays untested).
- Program trials: 9,785,964 before the campaign, 9,785,990 after R652 (`lab.registry.program_trials`).

## Tests

Baseline (FEAT-001, HEAD dce427328): full unittest 3865 run, 4 failures and 2 errors, 7 skipped; fast suite 1 failure
and 2 errors plus one timing flake; lab integrity 4 ERRORs; catalog --check, frozen_inputs_check and append_only_check
exit 0. The failures are test_doc_indexes (root index misses docs/methods/preannouncement.md),
test_forward_xfund_bfx and test_forward_xfund_dhl (empty journal), test_run_pendle_pt_fix, and two openssl setUpClass
errors in test_m090_capture and test_record_m090_content.

New tests in this campaign: tests/test_fetch_tardis_free.py (10), tests/test_fetch_binance_klines_1m.py (5),
tests/test_run_b_liqflow.py (29), tests/test_run_b_etffix.py (21), tests/test_run_b_liqlag.py (23): 88 tests, all
pass.

Final run on this commit (logs /projects/sandbox/.uv/logs/flows_final_*.log):

| Check | Baseline | Final |
|---|---|---|
| Full unittest | 3865 run, 4 F, 2 E, 7 skipped | 3953 run (+88 new), 4 F, 2 E, 7 skipped, the same six |
| lab check --suite fast | 3825 run, 1 F, 2 E, plus timing flake | 3913 run, 1 F, 2 E (the same three; the flake did not fire) |
| lab integrity | 4 ERRORs | 4 ERRORs, the same four (idx_residual_v1 x2, llm_replay_v1, nq_round_v1) |
| catalog.py --check, carte.py --check | exit 0 | exit 0 |
| frozen_inputs_check.py | exit 0 | exit 0 |
| append_only_check.py (working tree and dce427328..HEAD) | exit 0 | exit 0 |

The new index line for this page leaves test_doc_indexes failing only on docs/methods/preannouncement.md, which was
missing from the index before the campaign.

## Review v1 fixes

- The holdout power for the proposed forced-sell reversion rule is restated for that rule alone (next campaign, item
  1), and the R650 and R652 side readings are described as one observation on one event set.
- R652's pair condition reads "0 of the 4 pairs with at least 20 legs" here and in its FINDINGS.
- The counts-only audits that the frozen PREREGs cite at `/projects/sandbox/.uv/` are now tracked in
  `experiments/b_liqflow_v1/audit/`, `experiments/b_liqlag_v1/audit/` and `experiments/b_etffix_v1/audit/` with
  their original logs and the as-run sha256s. Reruns from the repo copies reproduce the logs byte for byte, except
  the K lines of the first R650 audit, which ran before K was set to (0.1, 1).
- Both burst FINDINGS now state that the fill and entry model has no order-transit or market-data delay, and item 1
  below makes an explicit delay part of the follow-up.
- `okx_ct_vals` in `scripts/fetch_tardis_free.py` now returns ctVal alone, like the frozen runners, and raises on any
  instrument with ctMult other than 1 (all five swaps have ctMult 1, so no stored bar changes). Two tests in
  tests/test_fetch_tardis_free.py cover the agreement and the refusal.
- The R650 RUNNING/PENDING row stays as it is, pending the owner question in the Registry section.

Checks after these fixes (log /projects/sandbox/.uv/logs/flows_rv1_fast.log): lab check --suite fast 3915 run (+2
new), 1 F, 2 E, the same three as the baseline; the 90 campaign tests pass; catalog.py --check, carte.py --check,
frozen_inputs_check.py and append_only_check.py (working tree and dce427328..HEAD) exit 0.

## Next campaign for track B, ranked

1. **Long-liquidation reversion at maker cost: build and freeze on dev, but keep the shared holdout sealed.** The
   one sign worth following is the rebound after forced sells (one post hoc observation, see above). A taker exit
   cannot pay it, so the rule must enter and exit passively, and passive fills after a burst are exactly where trade
   bars mislead (queue position, adverse selection). Fetch Tardis free quotes for BTC and ETH on the three venues for
   the 54 dev days (about 7 GB raw, reduced to 100 ms top-of-book bars while streaming), build a queue-aware fill
   model on dev that adds an explicit delay to both the limit-price inputs and the fill start (at least the
   per-venue print-lag floor, Bybit 37-58 ms and OKX 43-222 ms, plus an order round trip; R650 and R652 had none),
   and freeze one rule (fade forced sells only, maker in, maker or short-timeout taker out).
   **Power of the 18 holdout days for that rule** (dev parquet of R652, primary cell, forced-sell legs only): 2024
   and 2025 gave 100 legs on 18 dev days (64 and 36), 2.0 legs per event, so 50 events. Their reversion is +4.9 bp
   gross at sd 22 bp, smaller than the +7.4 bp pooled over 2021-2025, which 2021 (+10.1 bp, 362 legs) dominates. At
   that rate 18 holdout days carry about 100 legs and 50 events, and the expected t is about 2.2 iid, 1.6 clustered
   on events and 1.4 clustered on days, before any maker-fill haircut. With an expected t near 1.5, a one-sided t
   >= 2 test has roughly a 30% chance of passing even if the rebound is real. Spending the only shared holdout on
   this rule alone would most likely waste it. Instead, score the frozen rule on the holdout and on new first-of-month
   Tardis free days (2027-01-01 onward) pooled, read once, when the pooled sample reaches about 80 events (event-level
   t 2 at 4.9 bp and sd 22), which is about 29 days at 2.8 events a day: the 18 holdout days plus about 11 new
   monthly days, so late 2027. A maker-rebate tier (negative maker fee) is what would make the side pay; VIP0 cannot.
   Quotes alone are not worth fetching for the other rules: their gross is near zero or negative, and better fill
   modelling only makes passive fills worse.
2. **A live OKX liquidation-orders recorder, with the matching OKX daily trade zips.** It costs no trials, starts the
   only fresh sample of liquidation prints at the event's own clock, and adds forward events for item 1. It grows by
   one day a day: OKX gave about 3.6 filled fades a day at K=1 in R650, so reaching the roughly 840 fills that a +6 bp
   effect at sd 87 bp needs for t 2 would take more than a year on OKX alone. The OKX daily trade zips (about 1,600 to
   2,100 days, 20 times the 72 first-of-month days) give a far larger sample only for questions about trades, since
   they carry no liquidation flag; a proxy built from large taker bursts would have to be validated against the
   recorder first. Record M177 (insurance fund and ADL stress) in the same job.
3. **Other forced-flow families not yet tested.** Token unlocks (scheduled, size known in advance, perps on most
   unlocked coins allow a short) and index reconstitution (M494, payer is index-tracking products at a published
   date) are different payers from liquidations and may not share their near-zero gross. Both are blocked on a dated,
   point-in-time event history; the first step is a zero-trial source probe. Stablecoin and liquid-staking redemption
   queues already have lanes elsewhere in the repo (the LST forward read), so they are lower priority for track B.
4. **ETF fixing hour with flows.** The unconditioned rule is dead (all 6 cells negative at 1x maker, stronger before
   the ETFs existed). Only the flow-conditioned M304 form is untested, and it needs a forward scrape of the bitbo
   table for months before any test. Lowest priority.
