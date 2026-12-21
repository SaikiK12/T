# Track D campaign 1 (cross-asset, macro and spot): summary, 2026-12-21

Branch `kiro/edge-xasset-1` (from `claude/yo-9a1k5w` at dce427328). Prior-work map and data probes:
[`edge_xasset_1_prior_20261221.md`](edge_xasset_1_prior_20261221.md). Ids used: rounds R750-R754, methods
M1050-M1052, forecasts F230-F247, lane folders `experiments/d_*`.

**Result in one line.** No lane passed. R750's continuation rule after US releases is PARTIAL (+3.4 bp an event at
2x, t 0.17), so it got one exploratory forward monitor (R754, which superseded R753
before its first event; read 2027-12-20). The event-day straddle premium
(R751) is NULL, and stablecoin lending (R752) pays about the T-bill gross and less than cash net (FAIL). Nothing here
is a money question for the owner.

## 1. Data downloaded (all with provenance records)

| Dataset | Coverage | Size | Provenance |
|---|---|---|---|
| Binance USD-M 1m klines BTCUSDT, ETHUSDT, SOLUSDT (data.binance.vision monthly zips, 2 SOL gaps filled from daily zips) | 2020-01-01..2026-11-30 (SOL from 2020-09-14), 0 missing minutes | 512,106,145 B, 4 files | `docs/provenance/klines_1m_xasset.json` |
| Binance USD-M 1h klines BTCUSDT, ETHUSDT | 2020-01-01..2026-11-30 | 9,163,204 B, 3 files | `docs/provenance/klines_1h_xasset.json` |
| US release calendar: CPI and NFP from ALFRED first vintages (CPIAUCSL, PAYEMS), FOMC from federalreserve.gov | 232 rows, releases 2020-01..2026-12, FOMC to 2027-11 | 14,721,720 B, 164 files (raw ALFRED bodies) | `docs/provenance/macro_calendar.json`; committed copy `research/intake/macro_calendar_20261221/` |
| BLS 2027 CPI and Employment Situation schedule (Wayback captures of bls.gov pages, 2026-12-13/14) | 24 releases 2027-01-08..2027-12-10 | 110,836 B, 2 pages | `research/intake/bls_schedule_20261221/receipt.json` |
| Deribit BTC and ETH option trades, D 07:00-11:00 UTC every day (history.deribit.com) | 760 days 2024-11-21..2026-12-20; BTC 1,840,126 trades, ETH 1,143,443 | 101,205,183 B, 53 files | `docs/provenance/deribit_windows.json` |
| DefiLlama stablecoin lending pools (26 + sUSDe), coin prices, DGS3MO from ALFRED | 2022-10-06..2026-12-21 | 16,995,111 B, 64 files | `docs/provenance/defi_yields.json` |
| growthepie daily median transaction cost (Ethereum, Arbitrum, Base) | Ethereum 2020-01-01.., Base 2023-07-30..2026-12-20 | 1,161,081 B, 5 files | `docs/provenance/gas_costs.json` |
| Deribit fee and margin pages (help-center API) | read 2026-12-21 | text | `research/intake/deribit_fees_20261221/` |
| Aave V3, Compound III, Morpho, Spark rate-model pages | read 2026-12-21 | text | `research/intake/defi_rates_20261221/` |

All data files are in the gitignored `data/` folder; about 1.1 GB on disk.

**Source failures.** bls.gov answers 403 to curl, even with the User-Agent `lab/1` that worked on 2026-11-03.
FRED `fredgraph.csv` returns HTTP 200 with an "Access Denied" HTML body, so check the body and not the status.
ALFRED `alfredgraph.csv` works with curl's User-Agent and times out with a browser one. fapi.binance.com answers 451.
deribit.com/kb is behind Cloudflare. Its help-center API works.

**Deribit retention finding.** The public history server (history.deribit.com,
`get_last_trades_by_currency_and_time`) now serves option trades only from **2024-11-21** (first BTC trade 00:00:02
UTC, BTC-22NOV24-95000-P; ETH from 00:01:57). Days 2024-11-18..20 are empty, and so is BTC futures on 2024-06-01.
The lab's older 2019-2026 `deribit_trades` folder is on no disk this campaign could reach. Any options lane now has
about two years of history unless that folder is found. The two years held here are complete: 760 days, no empty
day.

## 2. Lanes and verdicts

Costs are 1x/2x/3x of each lane's frozen cost. The bp/day column is net per day of stake: an overlay on idle cash for
R750/R751, and the whole stake for R752. Compare it with cash at 1.13 bp/day and the bar at 1.52 bp/day.

| Round | Lane | Question | Verdict (frozen rule) | Net per unit at 1x / 2x / 3x | bp/day 1x / 2x / 3x |
|---|---|---|---|---|---|
| R750 | `d_macro_release_v1` | After a US CPI, NFP or FOMC release, does the first 15-minute move of BTC/ETH/SOL perps continue (T1) or reverse (T2) over 4 h? 91 verdict events 2024-01..2026-11 | **T1 PARTIAL, T2 PARTIAL** (gross \|t\| 1.33 is above the NULL bar 1.0; no PASS condition met) | T1 +15.4 / +3.4 / -8.6 bp an event (gross +27.4, t 1.33; 2x t 0.17, bootstrap t 0.16; placebo difference t 0.88) | T1 +1.32 / +0.29 / -0.74 |
| R751 | `d_event_vol_v1` | Is the one-day Deribit BTC/ETH ATM straddle rich on days holding a US release? 62 event days 2024-11-21..2026-11-29 | **T1 NULL, T2 NULL** | T1 (short) -5.1 / -14.1 / -23.1 bp an event (gross +3.8, t 0.18) | T1 -0.43 / -1.18 / -1.93 |
| R752 | `d_defi_yield_v1` | Does blue-chip stablecoin lending (26 pools) beat cash and the bar after gas, swaps and a 0.5%/yr haircut? Verdict year 2025-12..2026-11 | **T1 FAIL, T2 FAIL** (1x excess over the bill t -4.59 and -2.54) | T1 basket 1.94%/yr net; T2 rotation 2.45%/yr; cash in window 3.86%/yr | T1 0.53 / 0.25 / -0.03; T2 0.67 / 0.21 / -0.26 |

What the numbers say:
- **R750.** The verdict sample's positive mean comes from 2024 (95% of the 1x net sum) and one FOMC (2024-03-20, 47%).
  Without that event the 1x net is +8.3 bp. On 2021-2023 the sign flips: T1 gross -28.6 (t -1.04). Only the FOMC
  subset looks large (+69 bp, t 1.67, 23 events), and it was -15 bp in discovery. Most likely there is no edge.
- **R751.** The release-day premium is priced. Per coin and post hoc, BTC's event IV runs higher (46.0 against 38.5)
  with the same moves (T1 gross +32 bp, t 1.78), while ETH loses (-24.5). The two cancel. The useful fact is the
  **measured cost**: a taker one-day ATM straddle costs about 8 bp of spot on BTC and 10 bp on ETH (half-spread plus
  6 bp fees), half the 16 bp that O3b assumed. It comes from trades takers chose to make, so it is a **lower bound**
  on what a fixed-clock taker pays at 10:00 (R751 FINDINGS, note of 2026-12-21).
- **R752.** Before costs, lending paid about the bill (basket 3.47%/yr against 3.86%). Gas and the haircut put it
  under cash. sUSDe paid 3.79%/yr in the verdict year, the same as cash, against 10.45%/yr in 2024-02..2025-11. sUSDe
  is not offered to EU residents.

Registry state: the rows R750-R752 stay REGISTERED/PENDING (rounds.csv is append-only and ids are unique). Their
verdicts are recorded in `docs/reviews/room_20261125/label_caveats.md`, the lab's way to close a registered row.
Forecasts F230-F241 were written before each freeze and resolved after each run: every PASS forecast resolved 0.
"Both NULL" resolved 0 for R750 (PARTIAL) and 1 for R751.

## 3. Forward lane

The campaign rule: a lane survives if a trial PASSED, or ended PARTIAL with a positive net at 2x. Only **R750 T1**
qualifies (+3.4 bp at 2x). R750 T2 is negative at 2x (-51.4), and R751 and R752 have no survivor.

- **R754 `experiments/d_macro_release_fwd_v2/`**, labelled **exploratory**. PREREG sha cd7f0e84…, frozen 2026-12-21.
  It supersedes **R753** (`experiments/d_macro_release_fwd/`, sha d5ebfa71…), registered earlier the same day and
  never run. Review v1 found failure paths in R753's frozen runner (see R753's [`NOTES.md`](../../experiments/d_macro_release_fwd/NOTES.md)), so R754 keeps R753's
  question, rule, window, costs, read and forecasts, and only changes the failure handling (below). It copies R750's
  T1 rule by importing R750's frozen code (`scripts/run_d_macro_release.py`; parent PREREG sha
  606247403e92…).
- **Window:** start 2026-12-22, events with t0 up to 2027-12-10: 32 events (12 CPI, 12 NFP, 8 FOMC).
  - CPI and NFP 2027 dates come from the BLS schedule pages via the Wayback Machine. These are the only 2027 BLS dates
    reachable: the Wayback copy of `bls.ics` is the same file as the 2026-11-03 archive and ends 2026-12-30.
  - Each run re-checks the BLS pages (live, else Wayback) and the Fed calendar, and logs any moved or removed date.
    A release absent from a later pre-release capture of its type and year is dropped and listed (this covers an
    FOMC meeting moved into another month, which R753 would have traded twice).
- **Prices:** data.binance.vision daily 1m zips, checked against Binance's CHECKSUM. Replaying R750's event of
  2026-11-10 through the forward code reproduced R750's numbers exactly (R753's code, and R754's row for row).
- **Failure handling (R754):** a file that keeps failing (HTTP error other than 404, network error, checksum
  mismatch) or a missing `.CHECKSUM` makes only its event wait; the run exits 1 so the job shows it. After the
  file's 7-day grace the coin is ticketed `missing`, with the reason in `files.csv`. Files used without a published
  checksum are counted in `status.json` and the read. The read is computed before `results/.read_started` is
  written, so a read-time exception is retried the next day instead of losing the lane. The read code was dry-run on
  a scratch lane holding the replayed 2026-11-10 event.
- **Journal:** append-only `journal/tickets.csv` (one row per clock and coin, events and placebos), `files.csv` and
  `calendar_checks.csv`. `results/status.json` holds counts only.
- **Runner:** `scripts/forward_d_macro_release_v2.py`, 29 tests, seven mutations caught. Workflow
  `.github/workflows/claude-d-macro-release-fwd.yml`, daily at 09:23 UTC:
  - actions pinned by SHA (copied from `claude-lst-fwd-read.yml`), `permissions: contents: write` only;
  - uv sync from the hashed lock;
  - commits only `experiments/d_macro_release_fwd_v2`, with a pull --rebase retry loop;
  - actionlint clean.
- **Local run 2026-12-21 (R754):** "before the start 2026-12-22T00:00:00Z: nothing fetched, nothing written". A
  scratch copy of the lane, run with a clock one day later, read the live Fed page and the Wayback BLS captures
  (bls.gov 403). It appended nothing because the captures agree, and wrote only `status.json` (32 events, 0 due, 0
  dropped).
- **Read date: 2027-12-20.** The read applies R750's `trial_stats`/`decide` and `lab.gate.go_real` at 2x.
- **Power, stated honestly.** The event sd implied by R750 is 195.8 bp. With 32 events, the expected gross t is
  **0.43 at 15 bp** and **0.79 at 27 bp**, and the expected 2x net t is 0.10 at 27 bp. 80% power at 27 bp needs about
  413 events, about 13 years of releases. **R754 is a monitor, not a decider.** A PASS there would buy a confirmatory
  lane, not money. Forecasts F246 (PASS 0.02), F247 (forward gross mean > 0, 0.55); R753's F242/F243 are voided by
  F244/F245.

## 4. Checks run, against the FEAT-001 baseline

The baseline at 3777ba73a:
- full unittest: 4 failures + 2 errors (test_doc_indexes preannouncement.md, forward_xfund_bfx and forward_xfund_dhl
  empty journal, test_run_pendle_pt_fix, two m090 openssl setUpClass errors);
- `lab check --suite fast`: 1F + 2E;
- `lab integrity`: 4 lane-metadata errors (idx_residual_v1 x2, llm_replay_v1, nq_round_v1).

| Check | Result at the final commit | Against the baseline |
|---|---|---|
| `python -m unittest discover -s tests -t .` | 4,010 tests, 4 failures + 2 errors, 7 skipped (410 s; after the review v1 fixes) | the same 6 names |
| `python -m lab check --suite fast` | 3,970 tests, 1F + 2E (313 s) | the same 3 |
| `python -m lab integrity` | 4 errors, 19 warnings | same 4 errors |
| `scripts/catalog.py --check`, `scripts/carte.py --check` | 0, 0 | same |
| `scripts/check_doc_links.py --max 3` | 0 (the 3 old links in `room_20261208/audit_docs.md`) | same |
| `scripts/precommit_guard.py`, `append_only_check.py`, `frozen_inputs_check.py` | clean, 0, 0 | same |
| actionlint on the new workflow (after repointing it to R754) | 0 | new |

Each lane also has mutation checks: R750 4 mutations, R751 6, R752 7 (one more was not caught on its own; it is
disclosed in R752's PREREG), R753 4, R754 7. Every lane was hand-checked against raw data, and each run checked its data
files against their provenance hashes before and after.

## 5. What was not checked

- **No Haiku or other model critic** read any of the four PREREGs. Each carries a written pre-mortem, a look-ahead
  audit and a self-check in its place.
- **R750:**
  - consensus surprises: the lab holds no consensus data, so the signal is the price move only;
  - maker entry, the first 1-5 minutes on a seconds clock, the 14:30 ET press conference, other coins;
  - the 2020 reserved sample (by rule).
- **R751:** whether quotes (not trades) at 10:00 would give a different premium. Only trade IVs were used. Live
  bid/ask was not recorded.
- **R752:**
  - survivorship: /pools lists live pools only;
  - the gas multiple and haircut are assumptions;
  - Fluid's docs were not read in full;
  - the USDC print of 2026-01-18 (1.00828) is probably a coins.llama.fi artefact; it is the worst day of both
    trials and was kept.
- **R754:** the workflow has not run on GitHub. It runs only on the default branch after a merge. The removal rule
  trusts the page parsers: a page that parses only part of a year would drop a release that still happens (it would
  be listed in `status.json`).
- The orchestrator pushes this branch. Nothing here was pushed.

## 6. Merge-collision risks with the other tracks

- **Forecast ids F230-F247** are taken in `registry/forecasts.csv`. Other tracks pick the next free F id in their own
  checkouts, so the same ids may come back from them. `merge=union` keeps both lines, and the duplicate ids then need
  a renumbering row.
- **Appends to `docs/reviews/room_20261125/label_caveats.md`** (R750, R751, R752 sections) and
  **`docs/GATES_ADDENDA.md`** (R750's disclosed 2020 power read). Both files are append-only. label_caveats has
  `merge=union`; GATES_ADDENDA does not, so a conflict there must keep both sides.
- **`registry/lane_families.csv`** (5 rows `d_*`) and **`registry/methods.csv`** (M1050-M1052 appended; M290's rid
  edited). Both files end in rows that every track appends to.
- Regenerated files: `docs/guides/CARTE.fr.md`, `experiments/README.md`, `scripts/README.md`, `lab/README.md`. After
  a merge, rerun `scripts/catalog.py` and `scripts/carte.py`; do not hand-merge them.
- **`README.md`** dated-reviews list (two lines) and `research/intake/README.md` (four rows).
- **`.gitattributes`** (one `-text` line for R753's hashed BLS pages) and `scripts/data_provenance.py` (`--name`
  option, FEAT-002).

## 7. Best next campaign for track D

Ranked by value x probability / cost. Value is in owner terms (bp/day of stake if it works, scale 1-5). Probability
is the chance of a frozen PASS that survives forward, from the family pass shares in
[`family_ledger.md`](family_ledger.md) (corrected 2026-12-01) adjusted by these results. Cost is in worker sessions.

| Rank | Campaign | Value | P | Cost | Score | Why |
|---|---|---|---|---|---|---|
| 1 | **One-day Deribit straddle by weekday at the measured cost** (O3b's Saturday-rich, Sunday-cheap pattern, repriced at R751's 8-10 bp instead of 16, on the 760 days already on disk, then forward from the live API) | 2 | 0.05 | 0.5 | 0.20 | Cheapest: data held, cost model measured, but R751's 8-10 bp is a lower bound for a fixed 10:00 taker, so the lane must decide at 2x and 3x of it. O3b's Saturday row was -47.8 bp move minus premium over 2022-2026 but +14.6 in 2026, so the in-sample window is mostly seen and the read is gate 0. Its purpose is to decide whether a forward weekday-vol lane is worth a slot |
| 2 | **Stock and commodity perps against their underlying across closed-market gaps** (Hyperliquid xyz, MEXC TradFi, Kraken; underlying from Yahoo via `lab/markets.py`, CME settlements for commodities): weekend and holiday gaps, the reopen convergence, cross-venue spreads | 4 | 0.12 | 3 | 0.16 | Calendar (15-21%) and carry_tradfi (29%) are the lab's best non-carry families. R462's weekend fade holds in sample, and R530 is forward. R547's single-stock Kraken/xyz funding gap failed (0.41 bp/day), so the open rungs are commodities and indices, holiday closures, and the reopen leg on venues other than xyz. Cost is in fetching venue histories |
| 3 | **Deribit skew and term structure with real bid/ask from a live chain recorder** (forward only) | 3 | 0.05 | 3 | 0.05 | Options are 0 of 14 decided. R751 shows half-spreads of 0.35-0.53 vol points on BTC, so quoted costs are low enough to test. But no history of quotes exists, so this needs months of recording first |
| 4 | **LST discounts and Pendle PTs forward** | 3 | 0.15 | 0.2 | n/a | Already running (R555 reads 2027-06-13 and 2027-12-13; R551 open). Nothing to start: wait for the reads |
| 5 | **Dealer gamma, next gex.md rung** (rung g: Deribit futures and perp flow as the hedging venue, possible for 2024-11-21+) | 2 | 0.03 | 1.5 | 0.04 | R292, R416, R539 and R540 are all NULL. Deribit history serves futures only from late 2024 too |
| 6 | **R750 follow-ups** (FOMC-only, maker entry, seconds clock) | 2 | 0.03 | 1.5 | 0.04 | The FOMC subset is post hoc and flipped sign between samples. R754 already records the 2027 events, so the cheapest follow-up is to wait for its read and pool the 123 events |

**Recommendation.** Run rank 1 first as a single frozen gate-0 read (half a session, data on disk). Then make rank 2,
the stock and commodity perps, the track's campaign 2: it has the most value if it works. Yield ideas from R752 are closed for blue-chip lending: it pays the bill. Only lanes with a
priced risk premium above the bill (HLP/LLP, R446/R447 forward; LST/PT) stay open, and those are already forward.
