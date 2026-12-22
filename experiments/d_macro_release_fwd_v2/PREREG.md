# PREREG: d_macro_release_fwd_v2. R750's T1 after US releases, read forward (exploratory; supersedes R753)

- **Registry id:** R754
- **Owner (single writer):** the Track D worker of campaign edge-xasset-1 (branch `kiro/edge-xasset-1`); after the
  merge, the workflow `.github/workflows/claude-d-macro-release-fwd.yml` writes `journal/` and `results/` of this
  folder and nothing else
- **Date registered (UTC):** 2026-12-21
- **Code:** `scripts/forward_d_macro_release_v2.py`, tests `tests/test_forward_d_macro_release_v2.py`
- **Parent:** R750 `experiments/d_macro_release_v1/PREREG.md`, frozen sha256
  606247403e9253ed2ea98c143582c6a5189b7014950eade3569eafa25ede3905, trial T1 only. Queue M1050 (child of M290).
  Family: events.
- **Supersedes R753** (`experiments/d_macro_release_fwd/PREREG.md`, frozen sha256 d5ebfa71…, registered and frozen
  2026-12-21), before R753's first event (2027-01-08) and before any forward price was read. R753 never wrote a
  ticket: its workflow only runs after the merge, and its one local run printed "before the start". Review v1 of the
  campaign (2026-12-21) found four failure paths in R753's frozen runner that could cost the lane its record (section
  What changed). R753's runner is frozen, so the fix is this new lane id. Question, rule, window, costs, read date,
  power and forecasts are R753's; only the handling of failed downloads, unpublished checksums, removed or moved
  releases and a failed read differs.
- **Label: exploratory.** R750 T1 ended PARTIAL, not PASS (`experiments/d_macro_release_v1/FINDINGS.md`). This lane
  exists because the campaign rule gives a PARTIAL with a positive 2x net a forward lane. It is a monitor. It cannot
  decide anything at the power it has (section Power).

Freeze with `lab.prereg.freeze()` before the first forward event (2027-01-08). After that, this file is never edited.

## Question
On US CPI, payrolls (NFP) and FOMC releases from 2026-12-22 to 2027-12-10, none of which existed when R750 was
frozen or run, does R750's T1 rule (trade the first 15-minute move of BTC, ETH and SOL perps in its own direction
from t0+16 to t0+256) keep a positive mean, and at what net at 1x, 2x and 3x?

## The one-page approach (CLAUDE.md)
As R753, unchanged:
0. **What the lab knows.** R750 (frozen rule, 91 verdict events 2024-01..2026-11): T1 gross +27.4 bp an event
   (t 1.33), net 1x +15.4, 2x +3.4 (t 0.17), 3x -8.6; event-minus-placebo +19.8 (t 0.88); 2024 holds 95% of the 1x
   net sum; one FOMC (2024-03-20) holds 47%; without it +8.3 at 1x. On 2021-2023 (96 events) the sign is the
   opposite: gross -28.6 (t -1.04). R750's FINDINGS read this as no edge. M191/R242 pre-FOMC drift NULL; R368 EIA
   first-minute continuation NULL.
1. **Economic question.** As R750: do crypto perps finish pricing a US macro surprise in 15 minutes?
2. **Mechanism.** As R750 section 2 (Yang and Wang SSRN 6299551; Shen, Urquhart and Wang, Financial Review 57;
   Mercik and Bedowska-Sojka SSRN 7434697).
3. **Barrier.** Speed and cost, as R750: 24 bp a round trip at 2x against a 27 bp gross mean.
4. **Fermi.** 32 events in the window. At R750's verdict mean the 1x yield on the stake would be about
   32 x 15.4 / 354 = 1.4 bp a day as an overlay on idle cash, 0.3 bp a day at 2x.
5. **What we see that others do not.** Nothing. Public calendars and Binance's public archive.
6. **Cheapest decisive observation.** None at this size: one year of releases is 32 events. This lane records them
   with a fixed rule so a pooled read is possible later.

## Data
- **Prices:** Binance USD-M perps BTCUSDT, ETHUSDT, SOLUSDT, daily 1m kline zips from
  `https://data.binance.vision/data/futures/um/daily/klines/<SYM>/1m/<SYM>-1m-<YYYY-MM-DD>.zip`, each checked against
  Binance's `.CHECKSUM` file. fapi.binance.com answers 451 on US runners; the archive does not. A replay of R750's
  verdict event CPI 2026-11-10 13:30Z through this lane's code (fresh downloads into a scratch folder, not the journal;
  18 files, all checksums matched) gave the same 9 clock-coin rows as R753's replay, which matched R750's
  `results/events.csv` and `placebo.csv` to the last digit.
- **Calendar:** as R753.
  - FOMC 2027 from the committed `research/intake/macro_calendar_20261221/releases.csv` (8 meetings, the last
    2027-11-17; statement 14:00 ET).
  - CPI and NFP 2027 from `research/intake/bls_schedule_20261221/releases_2027.csv` (BLS schedule pages via their
    Wayback captures of 2026-12-13 09:41:58Z and 2026-12-14 05:40:11Z): 12 CPI (2027-01-13 .. 2027-12-10) and 12 NFP
    (2027-01-08 .. 2027-12-03), all 08:30 ET. Receipt: `research/intake/bls_schedule_20261221/receipt.json`.
  - **Every run** also reads the BLS pages (live, else the newest Wayback capture) and the live Fed calendar page,
    and appends a capture's rows to `journal/calendar_checks.csv` when it changes a date, adds a release, or no
    longer lists a release still to come in a year it lists. For each release the record used is the one from the
    latest capture taken before that record's own release time. A capture taken after a release is never used for
    it. A failed check is printed and does not block the tickets.
  - **New in R754: removed or moved releases.** A release is dropped when a capture of its own type (BLS CPI page,
    BLS NFP page, Fed page), taken after its record and before its release time, lists releases in the same year
    but not this one. This handles an FOMC meeting moved into another month (FOMC records are keyed by statement
    month, so R753 would have traded both the old and the new clock) and a cancelled release. A dropped release's
    New York day stays a release day for the placebo choice. Dropped releases are listed in `results/status.json`
    and in the read.
- **Window:** t0 in [2026-12-22 00:00, 2027-12-11 00:00) UTC; 32 events (12 CPI, 12 NFP, 8 FOMC, no shared clock;
  a test pins this count on the committed files, with none dropped). Release days for the placebo choice: the New
  York dates of every scheduled release in both files (any year), as R750.

## Feature lineage and point-in-time availability
Identical to R750's table and R753's (signal r0 from the open of minute t0 to the close of minute t0+14, entry at
the open of t0+16, exit at the open of t0+256, secondary exits t0+76 and t0+1456, first passage on minutes
t0+16..t0+255, placebos at the same New York clock 7 and 14 days earlier on non-release days). The code is R750's,
imported: `signal`, `hold_return`, `side_of`, `first_passage`, `measure`, `event_return`, `placebo_times`,
`trial_stats` and `decide` from `scripts/run_d_macro_release.py` (hash below). Only the price loader differs from
R750 (daily zips instead of the monthly parquet). The calendar is the schedule published before each release.

## Rule (one trial)
R750's T1, unchanged: per coin, side = sign(r0); gross = side x ln(exit / entry); event return = mean over coins that
trade; 1x = 12 bp a coin round trip (5 bp taker + 1 bp slippage a side), 2x = 24, 3x = 36.

## Tickets
- One row per clock time (event, or placebo 1 or 2 weeks before) and coin in `journal/tickets.csv`: r0, side, entry
  and exit opens, 60 min / 4 h / 24 h returns, gross and net at 1x/2x/3x, first-passage outcome. Status `ok`,
  `absent` (a minute missing inside a published file) or `missing` (no usable file for the coin 7 days after the day
  ended).
- A ticket is written once every file of the event's clock times is out: the UTC day of each clock and the next one.
- **What changed against R753 (review v1).** Each file has one 7-day grace after its UTC day ends. Inside it:
  - a 404 on the zip waits (as R753);
  - a 404 on its `.CHECKSUM` waits too (R753 accepted the zip unchecked at once);
  - any other failure after 4 tries (an HTTP error other than 404, a network error) or a checksum mismatch makes
    the event wait and the run report `ERROR`. R753 raised on the first such file, which stopped every later event,
    the status update and the read until someone fixed it. The other events of the run go on; the run exits 1 at
    the end so the workflow shows the failure; a mismatched file is not kept.
  - any other exception while ticketing one event (for example a corrupt cached file) stays with that event the
    same way.
  Past the grace, the coin is ticketed `missing` and `journal/files.csv` records why (`missing`, `error` or
  `bad_checksum`); a zip whose `.CHECKSUM` never appeared is used with checksum `none published`.
- Downloaded files go to `journal/files.csv` (url, status, sha256, Binance checksum match).
- **Append-only.** Rows are never rewritten or deleted; an event already in the journal is skipped; a rerun on the
  same day changes no byte. A correction is a new row that names the old one.
- `results/status.json` holds counts only (events in window, ticketed, waiting, waiting on a file error, to come;
  files by status and those without a checksum; dropped releases). No running PnL is printed or written before the
  read, so no read is taken early.

## Read
- **Read date: 2027-12-20** (the last event's files are out and their grace has passed by then), run once by the
  first scheduled run on or after it. Output `results/read.json`.
- **What changed against R753 (review v1):** the whole read is computed first; only then is `results/.read_started`
  created (exclusive create, which blocks a second read) and `read.json` written. In R753 the marker came first, so
  an exception inside the statistics would have left the lane "already read" with no read. Here such an exception is
  printed as `ERROR`, no marker is written, and the next daily run retries. The journal is fixed by then, so a retry
  reads the same numbers. The read code was dry-run on a scratch lane holding the replayed R750 event of 2026-11-10
  (already read by R750): it wrote `read.json` and a second call returned "already read".
- Reported: R750's `trial_stats` for T1 on the forward events (gross and net 1x/2x/3x with t, stationary bootstrap t,
  placebo difference, without-largest, by year, by type, by coin, horizons, first passage), the bp/day line over 354
  days against cash 1.13 and the bar 1.52, and `lab.gate.go_real()` on the 2x event nets (unlevered fractions, entry
  day as cluster key; `lab/config.py` GO_REAL: at least 20 scored, mean > 0, hit rate >= 0.55, worst >= -40%). Also
  reported: events without a ticket, event coin rows by status, files by status and how many had no published
  checksum, and dropped releases.
- **Labels.** R750's `decide()` is applied as written (PASS / PARTIAL / NULL) and reported. Because this lane is
  exploratory and underpowered:
  - a PASS by R750's rule and go_real passing at 2x buys a new, confirmatory forward lane with a fresh id and a
    pooled-sample power plan. It buys no money.
  - anything else (the expected case) is recorded as a monitor read. The 32 forward events can later be pooled with
    R750's 91 verdict events in a separately registered read.
- No interim read and no early stop. If the data source dies, tickets turn `missing` and the read reports how many
  events have no usable coin.

## Power (before the freeze; `python scripts/forward_d_macro_release_v2.py power`)
As R753. Event sd from R750's verdict T1: 27.4 x sqrt(91) / 1.33 = **195.8 bp**. n = 32 forward events.

| True gross per event | Expected gross t | Expected 2x net t | P(2x t >= 2) |
|---|---|---|---|
| 15 bp | 0.43 | -0.26 | 0.012 |
| 27.4 bp (R750's verdict mean) | 0.79 | 0.10 | 0.029 |
| 40 bp | 1.16 | 0.46 | 0.062 |
| 78 bp (R750's 80%-power effect) | 2.25 | 1.56 | 0.33 |

80% power for a gross t >= 2 at 27.4 bp needs about 413 events, about 13 years of these releases. **This lane is a
monitor, not a decider.** What it can show in one year: a large effect (78 bp or more), the sign (P(mean > 0 | 27 bp
true) is about 0.79), and whether the data path holds.

## Pre-mortem: "it failed because..."
1. The rule has no edge (R750's discovery and verdict samples disagree in sign); the forward mean is noise around
   zero. Most likely.
2. One or two events (an FOMC that starts a trend) carry the year either way, as 2024-03-20 did in R750.
3. A release moved and the capture came too late, so a ticket used the wrong clock (r0 measures noise). The calendar
   checks and the journal make that visible.
4. Binance stopped publishing daily UM files or changed their format; tickets turn `missing`.
5. The workflow stops committing (a lock change, a hash edit to a frozen input, a failed push) and nobody notices
   until the read date. A file error now fails the job daily while it lasts, which makes this more visible than in
   R753, but nobody may be watching.
6. (New) A BLS or Fed page parses only part of a year, and the removal rule drops a release that still happens. The
   drop is listed in status.json and the read, so the read can show it; the frozen parser read all 12 CPI, 12 NFP
   and 8 FOMC rows of the committed captures.

## Look-ahead audit (written by me; no critic available)
- Every event is after the freeze (first t0 2027-01-08 13:30Z; freeze 2026-12-21). No price after 2026-12-21 was
  read before the freeze; the only prices read for this lane were the replay of R750's event 2026-11-10, already
  read by R750.
- Signal, entry and exit minutes are R750's code. The ticket is computed after the fact from the archive, but the
  rule is mechanical and the journal is append-only, so a late ticket cannot choose.
- The schedule is a published one: a capture is used for a release, or to drop it, only if it was taken before that
  release.
- The placebo choice uses the calendar only.
- The changes against R753 were written from a code review of failure paths, before any forward price existed; none
  of them can see a return.

## Self-check (no Haiku critic was available)
- Tests on synthetic zips (29), no network: R753's 18 (ported) plus: an FOMC moved into another month is traded once
  and the old one is listed as dropped; a capture taken after the release, or of another year, drops nothing; a
  capture that only removes a release is appended once, not daily; the committed calendar gives 32 events and drops
  none; a bad checksum inside the grace waits with an error and keeps no file, past the grace the coins are missing
  with file status bad_checksum; a 503 on every try on one file of an earlier event lets a later event be ticketed,
  then turns the coin missing past the grace; a corrupt cached file stays with its event; a missing `.CHECKSUM` waits,
  then is used and counted; `main` exits 1 on an error line; a read-time exception leaves no marker and the next run
  reads. R753's slow test (about 21 s of retry sleeps) runs in milliseconds here (sleeps go through `SLEEP`).
- Mutations of the runner, each caught: an error past the grace re-raised; the generic per-event catch narrowed; the
  removal rule disabled; the checksum wait disabled; a removal re-flagged on every run; the marker never written; the
  marker written before the statistics.
- The replay of R750's CPI 2026-11-10 event matched R753's replay row for row.

## Multiplicity
One trial (T1), the trial R753 registered; R754 carries 0 trials, as R500, R502 and R504 did when they superseded
their lanes. Program trials (`lab.registry.program_trials('registry/rounds.csv')`): **9,785,971** before and after.
The trial is a forward read of a rule chosen on R750's verdict sample after R750 saw both directions; the choice of
T1 over T2 used R750's outcome, which is why this lane is exploratory.

## Forecast (outside view, written before the freeze)
As R753 (F242, F243), which are voided and re-entered for R754:
- **Family: events.** `python scripts/base_rates.py --family events`: 0.14 (Laplace, 12 decided).
- π = 0.05 that T1 truly carries 40 bp or more gross an event. Power at 40-78 bp: 0.06-0.33, about 0.15 averaged.
  α about 0.003.
- **P(PASS by R750's rule at the read) ≈ 0.05 x 0.15 + 0.95 x 0.003 ≈ 0.01**, written as **0.02**.
- **P(forward T1 gross mean > 0) = 0.55**.

## Evidence lineage and admission
- Canonical method ids: M1050 (child of M290). Parent round: R750 (gate 0, PARTIAL). Superseded lane: R753.
- Samples: every forward event is new data (gate 1 on freshness). The rule was chosen after R750, so gate 1 on
  selection is not met: exploratory. `docs/GATES.md` sha256 e7dd02fa… (hashed below).
- A PASS earns a confirmatory lane, not money (section Read).

## Stop rules
- One read. No new horizons, coins, costs, signal lengths or calendars after the freeze; a changed idea is a new lane
  id.
- The workflow commits only `experiments/d_macro_release_fwd_v2`.

## Inputs
The runner refuses to run if any of these changed (`check_hashes`), and checks R750's PREREG sha.

| File | sha256 |
|---|---|
| `scripts/forward_d_macro_release_v2.py` | 108bf1cea61cb6c0f4b9433bae307b1be7f9fc3ced16a37845bb2b8e2f651155 |
| `tests/test_forward_d_macro_release_v2.py` | bf6371dc105b49b62c7123863e9e7391b663e0eaf0e2f9e864ec9542aea5d45f |
| `scripts/run_d_macro_release.py` | 0be7284c25c92a4c79545a6ab17623a9a6e80f338d6f375e7f76262973d7ce6f |
| `experiments/d_macro_release_v1/PREREG.md` | 606247403e9253ed2ea98c143582c6a5189b7014950eade3569eafa25ede3905 |
| `experiments/d_macro_release_fwd/PREREG.md` | d5ebfa716538ea37b6dc7e27a1014b8e1b522368498a7ef8d4c5c6ff89c87f38 |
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
