# PREREG: d_macro_release_fwd. R750's T1 continuation rule after US releases, read forward (exploratory monitor)

- **Registry id:** R753
- **Owner (single writer):** the Track D worker of campaign edge-xasset-1 (branch `kiro/edge-xasset-1`); after the
  merge, the workflow `.github/workflows/claude-d-macro-release-fwd.yml` writes `journal/` and `results/` and nothing
  else
- **Date registered (UTC):** 2026-12-21
- **Code:** `scripts/forward_d_macro_release.py`, tests `tests/test_forward_d_macro_release.py`
- **Parent:** R750 `experiments/d_macro_release_v1/PREREG.md`, frozen sha256
  606247403e9253ed2ea98c143582c6a5189b7014950eade3569eafa25ede3905, trial T1 only. Queue M1050 (child of M290).
  Family: events.
- **Label: exploratory.** R750 T1 ended PARTIAL, not PASS (`experiments/d_macro_release_v1/FINDINGS.md`). This lane
  exists because the campaign rule gives a PARTIAL with a positive 2x net a forward lane. It is a monitor. It cannot
  decide anything at the power it has (section Power).

Freeze with `lab.prereg.freeze()` before the first forward event (2027-01-08). After that, this file is never edited.

## Question
On US CPI, payrolls (NFP) and FOMC releases from 2026-12-22 to 2027-12-10, none of which existed when R750 was
frozen or run, does R750's T1 rule (trade the first 15-minute move of BTC, ETH and SOL perps in its own direction
from t0+16 to t0+256) keep a positive mean, and at what net at 1x, 2x and 3x?

## The one-page approach (CLAUDE.md)
0. **What the lab knows.** R750 (frozen rule, 91 verdict events 2024-01..2026-11): T1 gross +27.4 bp an event
   (t 1.33), net 1x +15.4, 2x +3.4 (t 0.17), 3x -8.6; event-minus-placebo +19.8 (t 0.88); 2024 holds 95% of the 1x
   net sum; one FOMC (2024-03-20) holds 47%; without it +8.3 at 1x. On 2021-2023 (96 events) the sign is the
   opposite: gross -28.6 (t -1.04). R750's FINDINGS read this as no edge. M191/R242 pre-FOMC drift NULL; R368 EIA
   first-minute continuation NULL.
1. **Economic question.** As R750: do crypto perps finish pricing a US macro surprise in 15 minutes?
2. **Mechanism.** As R750 section 2, unchanged (Yang and Wang SSRN 6299551; Shen, Urquhart and Wang, Financial Review
   57; Mercik and Bedowska-Sojka SSRN 7434697).
3. **Barrier.** Speed and cost, as R750: 24 bp a round trip at 2x against a 27 bp gross mean.
4. **Fermi.** 32 events in the window. At R750's verdict mean (27.4 bp gross) the 1x yield on the stake would be
   about 32 x 15.4 / 354 = 1.4 bp a day as an overlay on idle cash, 0.3 bp a day at 2x.
5. **What we see that others do not.** Nothing. Public calendars and Binance's public archive.
6. **Cheapest decisive observation.** None at this size: one year of releases is 32 events. This lane records them
   with a fixed rule so a pooled read is possible later.

## Data
- **Prices:** Binance USD-M perps BTCUSDT, ETHUSDT, SOLUSDT, daily 1m kline zips from
  `https://data.binance.vision/data/futures/um/daily/klines/<SYM>/1m/<SYM>-1m-<YYYY-MM-DD>.zip`, each checked against
  Binance's `.CHECKSUM` file (a mismatch stops the run). fapi.binance.com answers 451 on US runners; the archive does
  not. One file per coin and UTC day; R750 used the monthly zips of the same archive. A replay of R750's verdict event
  CPI 2026-11-10 13:30Z through this lane's code on daily zips (into a scratch folder, not the journal) reproduced
  R750's `results/events.csv` and `placebo.csv` for all 9 clock-coin rows (r0, 60 min, 4 h, 24 h, first passage) to
  the last digit.
- **Calendar:**
  - FOMC 2027 from the committed `research/intake/macro_calendar_20261221/releases.csv` (R750's calendar, from
    federalreserve.gov fomccalendars.htm; 8 meetings, the last 2027-11-17; statement 14:00 ET).
  - CPI and NFP 2027 from `research/intake/bls_schedule_20261221/releases_2027.csv`: the BLS schedule pages
    `https://www.bls.gov/schedule/news_release/cpi.htm` and `empsit.htm`, read through their Wayback Machine captures
    of 2026-12-13 09:41:58Z and 2026-12-14 05:40:11Z (bls.gov answers 403 to scripts). 12 CPI (2027-01-13 ..
    2027-12-10) and 12 NFP (2027-01-08 .. 2027-12-03), all 08:30 ET. Their Oct and Nov 2026 rows agree with R750's
    ALFRED calendar (4 of 4). The Wayback copy of bls.ics (2026-12-05) has the same bytes as the 2026-11-03 archive
    and ends 2026-12-30, so it holds no 2027 date. Receipt: `research/intake/bls_schedule_20261221/receipt.json`.
  - **Every run** also reads the BLS pages (live, else the newest Wayback capture) and the live Fed calendar page,
    and appends their rows to `journal/calendar_checks.csv` when a capture changes a date or adds a release. For each
    release the record used is the one from the latest capture taken before that record's own release time, so a
    moved release is traded at its new, pre-announced time (the 2025 shutdown moved CPI and NFP dates). A capture
    taken after a release is never used for it. A failed check is printed and does not block the tickets. A release
    removed from the schedule is not handled: its old clock stays and the journal shows what traded.
- **Window:** t0 in [2026-12-22 00:00, 2027-12-11 00:00) UTC; 32 events (12 CPI, 12 NFP, 8 FOMC, no shared clock).
  Release days for the placebo choice: the New York dates of every scheduled release in both files (any year), as
  R750.

## Feature lineage and point-in-time availability
Identical to R750's table (signal r0 from the open of minute t0 to the close of minute t0+14, entry at the open of
t0+16, exit at the open of t0+256, secondary exits t0+76 and t0+1456, first passage on minutes t0+16..t0+255,
placebos at the same New York clock 7 and 14 days earlier on non-release days). The code is R750's, imported:
`signal`, `hold_return`, `side_of`, `first_passage`, `measure`, `event_return`, `placebo_times`, `trial_stats` and
`decide` from `scripts/run_d_macro_release.py` (hash below). Only the price loader differs (daily zips instead of the
monthly parquet). The calendar is the schedule published before each release.

## Rule (one trial)
R750's T1, unchanged: per coin, side = sign(r0); gross = side x ln(exit / entry); event return = mean over coins that
trade; 1x = 12 bp a coin round trip (5 bp taker + 1 bp slippage a side), 2x = 24, 3x = 36.

## Tickets
- One row per clock time (event, or placebo 1 or 2 weeks before) and coin in `journal/tickets.csv`: r0, side, entry
  and exit opens, 60 min / 4 h / 24 h returns, gross and net at 1x/2x/3x, first-passage outcome. Status `ok`,
  `absent` (a minute missing inside a published file) or `missing` (the day's file still absent 7 days after the day
  ended).
- A ticket is written once every file of the event's clock times is out: the UTC day of each clock and the next one.
  If a file is not out yet and still inside its 7-day grace, the whole event waits for a later run.
- Downloaded files go to `journal/files.csv` (url, sha256, Binance checksum match).
- **Append-only.** Rows are never rewritten or deleted; an event already in the journal is skipped; a rerun on the
  same day changes no byte. A correction is a new row that names the old one.
- `results/status.json` holds counts only (events in window, ticketed, waiting, to come). No running PnL is printed
  or written before the read, so no read is taken early.

## Read
- **Read date: 2027-12-20** (the last event's files are out and its grace has passed by then), run once by the first
  scheduled run on or after it; `results/.read_started` blocks a second read. Output `results/read.json`.
- Reported: R750's `trial_stats` for T1 on the forward events (gross and net 1x/2x/3x with t, stationary bootstrap t,
  placebo difference, without-largest, by year, by type, by coin, horizons, first passage), the bp/day line over 354
  days against cash 1.13 and the bar 1.52, and `lab.gate.go_real()` on the 2x event nets (unlevered fractions, entry
  day as cluster key; `lab/config.py` GO_REAL: at least 20 scored, mean > 0, hit rate >= 0.55, worst >= -40%).
- **Labels.** R750's `decide()` is applied as written (PASS / PARTIAL / NULL) and reported. Because this lane is
  exploratory and underpowered:
  - a PASS by R750's rule and go_real passing at 2x buys a new, confirmatory forward lane with a fresh id and a
    pooled-sample power plan. It buys no money.
  - anything else (the expected case) is recorded as a monitor read. The 32 forward events can later be pooled with
    R750's 91 verdict events in a separately registered read.
- No interim read and no early stop. If the data source dies, tickets turn `missing` and the read reports how many
  events have no usable coin.

## Power (before the freeze; `python scripts/forward_d_macro_release.py power`)
Event sd from R750's verdict T1: 27.4 x sqrt(91) / 1.33 = **195.8 bp**. n = 32 forward events.

| True gross per event | Expected gross t | Expected 2x net t | P(2x t >= 2) |
|---|---|---|---|
| 15 bp | 0.43 | -0.26 | 0.012 |
| 27.4 bp (R750's verdict mean) | 0.79 | 0.10 | 0.029 |
| 40 bp | 1.16 | 0.46 | 0.062 |
| 78 bp (R750's 80%-power effect) | 2.25 | 1.56 | 0.33 |

80% power for a gross t >= 2 at 27.4 bp needs about 413 events, about 13 years of these releases. At 15 bp the
expected t is 0.43 and at 27 bp it is 0.79. **This lane is a monitor, not a decider.** What it can show in one year: a
large effect (78 bp or more), the sign (P(mean > 0 | 27 bp true) is about 0.79), and whether the data path holds.

## Pre-mortem: "it failed because..."
1. The rule has no edge (R750's discovery and verdict samples disagree in sign); the forward mean is noise around
   zero. Most likely.
2. One or two events (an FOMC that starts a trend) carry the year either way, as 2024-03-20 did in R750.
3. A release moved and the Wayback capture came too late, so a ticket used the wrong clock (r0 measures noise).
   The calendar checks and the journal make that visible.
4. Binance stopped publishing daily UM files or changed their format; tickets turn `missing`.
5. The workflow stops committing (a lock change, a hash edit to a frozen input, a failed push) and nobody notices
   until the read date.

## Look-ahead audit (written by me; no critic available)
- Every event is after the freeze (first t0 2027-01-08 13:30Z; freeze 2026-12-21). No price after 2026-12-21 was
  read before the freeze; the only price read for this lane was the replay of R750's event 2026-11-10, already read
  by R750.
- Signal, entry and exit minutes are R750's code. The ticket is computed after the fact from the archive, but the
  rule is mechanical and the journal is append-only, so a late ticket cannot choose.
- The schedule is a published one: a capture is used for a release only if it was taken before that release.
- The placebo choice uses the calendar only.

## Self-check (no Haiku critic was available)
- Tests on synthetic zips (18): nothing fetched or written before the start; not due until the last day has ended;
  ticket numbers (r0, side, entry, exit, nets at 1x/2x/3x, placebo sides) on a known path; rerun on the same day
  changes no byte and fetches nothing; the journal only grows; a file in grace defers the whole event; a file missing
  past grace marks that coin missing; a bad checksum stops the run; status holds no PnL; moved release uses the
  latest capture before it and ignores later captures; BLS page parser across DST; a failed calendar check never
  raises; only a changing capture is appended; the read runs once with R750's rule and go_real.
- Four mutations of the runner (skip of journaled events removed, capture-after-release filter removed, cost multiple
  fixed at 1x, grace removed), each caught by the tests.
- The replay of R750's CPI 2026-11-10 event matched R750's numbers exactly.

## Multiplicity
One trial (T1). Program trials before this round (`lab.registry.program_trials('registry/rounds.csv')`):
**9,785,970**; after: 9,785,971. The trial is a forward read of a rule chosen on R750's verdict sample after R750
saw both directions; the choice of T1 over T2 used R750's outcome, which is why this lane is exploratory.

## Forecast (outside view, written before the freeze)
- **Family: events.** `python scripts/base_rates.py --family events`: 0.14 (Laplace, 12 decided).
- π = 0.05 that T1 truly carries 40 bp or more gross an event (below R750's 0.08: R750's two samples disagree in
  sign). Power at 40-78 bp: 0.06-0.33, about 0.15 averaged. α about 0.003 (2x t >= 2 under zero gross needs about 2.7
  sd of luck).
- **P(PASS by R750's rule at the read) ≈ 0.05 x 0.15 + 0.95 x 0.003 ≈ 0.01**, written as **0.02**.
- **P(forward T1 gross mean > 0) = 0.55** (0.5 under no effect; a little more for the small effect R750's verdict
  sample allows).

## Evidence lineage and admission
- Canonical method ids: M1050 (child of M290). Parent round: R750 (gate 0, PARTIAL).
- Samples: every forward event is new data (gate 1 on freshness). The rule was chosen after R750, so gate 1 on
  selection is not met: exploratory. `docs/GATES.md` sha256 e7dd02fa… (hashed below).
- A PASS earns a confirmatory lane, not money (section Read).

## Stop rules
- One read. No new horizons, coins, costs, signal lengths or calendars after the freeze; a changed idea is a new lane
  id.
- The workflow commits only `experiments/d_macro_release_fwd`.

## Inputs
The runner refuses to run if any of these changed (`check_hashes`), and checks R750's PREREG sha.

| File | sha256 |
|---|---|
| `scripts/forward_d_macro_release.py` | 419f0ce02461070667fafab72268d3b5b8618a07137403fa26746943c2cc05df |
| `tests/test_forward_d_macro_release.py` | 950c2e98e4a9f0edccd854577578dbc9c7c19a8a41f47e50a414bbb5d7780cd7 |
| `scripts/run_d_macro_release.py` | 0be7284c25c92a4c79545a6ab17623a9a6e80f338d6f375e7f76262973d7ce6f |
| `experiments/d_macro_release_v1/PREREG.md` | 606247403e9253ed2ea98c143582c6a5189b7014950eade3569eafa25ede3905 |
| `scripts/fetch_release_calendar.py` | 743529cdcd2d498d74b39b41d3cf61fadfb0e0d37abf589c1ad3cb24ad483806 |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `lab/inference.py` | 96053b6a8ba4e22469acfa4da4fb59f1d56e610e5b18460a50e40e82da8d4a6f |
| `lab/gate.py` | 2658c3b776cf61d920f4d0542ebd4c4f2fda6efe5f0798bc7938b383983c8899 |
| `lab/config.py` | bcfb9b3376e8f7be62940288a8d358f72597a2b95bbde84f76d409b00f4b8e59 |
| `research/intake/macro_calendar_20261221/releases.csv` | 57cc1ffcea3abb609e9edd1f164eb135bc7280812ae6050b5a3496e84019a4c5 |
| `research/intake/bls_schedule_20261221/releases_2027.csv` | 8fd253bb881ed76cc4bf21eb3b20e70c43d974e8fa2a197748344720f62b226c |
| `research/intake/bls_schedule_20261221/cpi.htm` | 03d8ae706002d30efe72ab92b71902a4a58d3f5b17a7fcc5b06eafc2a1ee752f |
| `research/intake/bls_schedule_20261221/empsit.htm` | 6416c0c679f8fa99a1bf8ad0b701b98913a09dd7eee14ef3a927c6af37abadbb |
| `docs/GATES.md` | e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 |
