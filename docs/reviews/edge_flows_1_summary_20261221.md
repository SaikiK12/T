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
- **R652 by pair and side:** 0 of 6 venue pairs is positive. The other venues have already moved about +2.5 bp
  (median +0.7) in the forced direction when the order arrives, then partly revert. Following forced sells loses 7.4
  bp gross (n 663); following forced buys makes +1.3 bp gross (n 502). The 84 legs where venue B had not yet moved
  lose 4.4 bp gross. The exchange-clock reading is -3.8 bp, so again latency is not the cause.
- **R651 by year:** the primary rule made +10.5 bp gross in 2024, -4.2 in 2025 and -2.9 in 2026. The same chase rule
  was stronger in 2023, before the ETFs launched (+11.8 bp gross, t 2.30), which is the opposite of the mechanism. The
  weekend and holiday placebo difference is +5.48 bp (t 1.79). Every one of the 6 cells is negative at 1x maker.

R650 and R652 point the same way on the side split: after long liquidations, prices revert up over 60 to 300 seconds
on the burst venue and on the others. The size (+6 to +7 bp gross) is below the 1x cost of a taker exit and was found
after the fact.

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
  verdict of R650 is NULL in its FINDINGS.md, in `registry/methods.csv` M950 and here.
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

## Next campaign for track B, ranked

1. **Long-liquidation reversion at maker cost, with quotes.** The one consistent sign in this campaign is the
   rebound after forced sells: +6.1 bp gross on the burst venue at 300 s (R650) and +7.4 bp gross on the other venues
   at 60 s (R652, read as the opposite of the follow rule). A taker exit cannot pay it, so the rule must enter and exit
   passively, and passive fills after a burst are exactly where trade bars mislead (queue position, adverse
   selection). Fetch Tardis free quotes for BTC and ETH on the three venues for the 54 dev days (about 7 GB raw,
   reduced to 100 ms top-of-book bars while streaming), build a queue-aware fill model on dev, freeze one rule (fade
   forced sells only, maker in, maker or short-timeout taker out), then open the shared 18-day holdout once. Power is
   thin: 18 days carry about 220 cross-venue legs, enough to see +7 bp gross at sd 35 bp (t near 3) but not to
   separate a 1 to 2 bp net edge from zero. A maker-rebate tier (negative maker fee) is what would make the side pay;
   VIP0 cannot. Quotes alone are not worth fetching for the other rules: their gross is near zero or negative, and
   better fill modelling only makes passive fills worse.
2. **A live OKX liquidation-orders recorder, with the matching OKX daily trade zips.** It costs no trials, starts the
   only fresh sample of liquidation prints at the event's own clock, and is the forward route for item 1. It grows by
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
