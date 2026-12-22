# Data provenance audit, 2026-12-08

Auditor: DP (data holdings, provenance records, loader conventions). Read-only. Nothing written under the repo except this file.

## Scope and what I checked / did not check

**Checked**
- Top-level `data/` listing and `docs/provenance/` (64 records). Absent-folder test per record: 27 absent, which matches the board's count. Recount of present folders by file count and bytes.
- Readers and fetchers of each absent folder (`grep -rln` over `scripts`, `lab`, `engine/src`, then `ls scripts | grep fetch_`).
- Rebuild tooling: `lab/data.py`, `scripts/data_provenance.py`, `scripts/handover.py` (ran `commands --missing`, print-only), `registry/data_manifest.csv` (85 rows, checked each restore script it names exists), `docs/archive/data_rebuild_20261117.md`, `docs/guides/HANDOVER.md:128-135`.
- Day-boundary and timezone conventions in `lab/*.py` and `scripts/*.py` (`tz_localize`, `utc=True`, `floor("D")`, `normalize()`, `00:00 UTC`, `08:00`, KST/Korean venues, Asian session clocks in `scripts/asiaclose_rule.py`).
- Candle high/low used in fill rules: `scripts/forward_passive_kraken.py`, `scripts/run_passive_kraken.py`, `scripts/run_maker_*.py`.
- Reserved guards: `engine/src/reserved.rs`, `lab/panel.py`, `lab/venues.py`, `lab/daily.py`; existence of `reserved/` for nine venue folders via `test -d` only.
- Git tracking: `git ls-files data` (0 files), `.gitignore:9`.

**Not checked, or checked partly**
- `du -sh data/*` did not finish within 120 s (it was backgrounded and its output was not used). I have no full size table.
- I did not verify the contents or hashes of any data file. Byte and file-count comparisons are from `find` and `os.walk` on present folders, with `reserved/` excluded from the sums.
- I did not open any file under `experiments/*/journal/`. I did not check whether the git-tracked journals named in `registry/data_manifest.csv:67` exist.
- I did not map each December lane (R498, R509, R510, R520, R521, R523, R524, R527, R530) to its exact input folders. The mapping below is partial.
- I did not locate the `data-archive` store. It is not at the repo root, and I did not search outside the checkout.
- I did not check whether PR #11 (cache verification, cited in `docs/archive/DATA_PROVENANCE_AUDIT.md`) has landed.

**Rule 4 disclosure (my own breach).** In one scratch counting script I used `os.walk` over every `data/<venue>/` folder. `os.walk` lists the entries of each directory, including `reserved/` directories, before my filter skipped them. The script printed only counts. No reserved file name appeared in my output, and I opened no reserved file. Any later count I used excludes `reserved/` (`find ... -path '*/reserved' -prune`). The fault is mine: I should have pruned `reserved` before listing. Lab owner should know that these folders were listed (names and counts only) by this audit.

Scratch scripts: `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/dp_prov.py`, `dp_count.py`, `dp_man.py`.

### Verified facts (numbers)

| item | value | how |
|---|---|---|
| provenance records | 64 (61 with a `folder` key, 3 without, `cmelead` uses `folders` list) | `docs/provenance/*.json` |
| records whose folder is absent | 27 | script, `os.path.isdir` |
| `settlelit1h_1m` on disk vs record | 222 files, 1,214,340 bytes on disk; record 222 files, 1,214,340 bytes | `find` vs `docs/provenance/settlelit1h_1m.json:8-9` |
| board's "settlelit1h_1m 40 missing" | **not reproduced** by file count or bytes | same |
| `macro` on disk vs record | 73 files, 36,616,123 bytes (excl. reserved); record 41 files, 13,574,942 bytes | `docs/provenance/macro.json:7-8` |
| `kraken_hist` on disk vs record | 359 files, 48,571,168 bytes (excl. reserved); record 418 files incl. reserved, 52,679,779 bytes | `docs/provenance/kraken_hist.json` |
| `xyz_wknd` on disk vs record | 154 files, 19,433,910 bytes; record 154 files, 20,075,998 bytes | same |
| `git ls-files data` | 0 tracked files; `/data/` is ignored at `.gitignore:9` | git |
| `data-archive` at repo root | absent | `ls` |

## Findings (table: id | sev | path:line | quote | problem | fix | hours)

| id | sev | path:line | quote | problem | fix | hours |
|---|---|---|---|---|---|---|
| DP01 | high | scripts/forward_passive_kraken.py:160 | `filled = bool((tr.low < limit).any())` | Fill test on Kraken candle low/high. L088 measured that Kraken candles open at the previous close, so high/low can carry trades from before the order (`docs/LESSONS.md:144`). This is the forward lane's fill rule, so a forward score can credit fills that did not happen. No open-time correction in the loader. | Fill on raw executions (the R545 route) or drop candles whose open is carried. Re-score the forward lane on executions before the next read. | 4 |
| DP02 | high | scripts/run_passive_kraken.py:169 | `tt, lo, hi = tr.t.to_numpy(), tr.low.to_numpy()` | Same candle-H/L fill in the simulation that produced the passive-fill numbers. Lab already knows (L088 names R513/R514/R543); this shows the code path is still live. | Same as DP01; add a unit test that a candle-only fill on a carried-open bar is flagged. | 3 |
| DP03 | medium | lab/kraken.py:4 | `(t = bar open, 00:00 UTC)` | Docstring asserts the Kraken 1d bar opens at 00:00 UTC. L088 measured the carry for 5-minute and hourly candles only; the daily convention is asserted, not checked. `lab/daily.py` consumes `kraken_hist/open/candles_1d`. | Compare one window of daily candles with raw trades (as L088 prescribes) and record the result beside the docstring. | 2 |
| DP04 | medium | lab/mexc.py:4 | `so close[t] is the price at t + 1 h` | The docstring fixes open-time keying but is silent on the measured fact that MEXC hourly candles open at the previous close (258,336 of 258,336 pairs, L088). A reader cannot tell from the loader. | Add the measured convention to the docstring with its LESSONS id and a test on one window. | 1 |
| DP05 | high | registry/data_manifest.csv:47 | `data/unlocks,RECORDED,none: the daily snapshots` | `data/unlocks` (373 record files) is RECORDED: point-in-time calendar revisions from daily snapshots. Missing on disk and no restore command. Unrecoverable except from the archive. Any unlock-based lane has lost its PIT history. | Locate the archive (DP08) and restore. If absent, document the loss in `docs/provenance/unlocks.json` and stop unlock lanes from reading "current" calendars as PIT. | 3 (if archive found) |
| DP06 | high | registry/data_manifest.csv:61 | `data/news,RECORDED,none: scripts/record_news.py` | 22 news feeds with first-seen times; missing; no restore. Same class as DP05. | As DP05. | 3 |
| DP07 | medium | registry/data_manifest.csv:81 | `data/operations,RECORDED,Restore hash-checked canonical` | Restore points to a registered GitHub workflow, not a data fetch. Not data in the research sense, but its absence is a runtime-state gap. | Owner decides; no fetch can rebuild it. | 1 |
| DP08 | high | docs/archive/data_rebuild_20261117.md:40 | `39,265 files, every sha256 checked` | The only source of RECORDED rows (DP05, DP06) is a `data-archive` restored by `scripts/handover.py restore --src`. The archive is not in the checkout (no `data-archive/` at repo root) and no document here says where it lives. If it is lost, the RECORDED rows cannot be rebuilt. | Record the archive's location and hash in `registry/data_manifest.csv` or `docs/guides/HANDOVER.md`, and verify it restores on this container (a restore drill, `docs/archive/IMPROVEMENTS_20261105.md:34`). | 2 |
| DP09 | high | lab/data.py:25 | `END = "2026-09-30"` | The research window ends 2026-09-30 for `lab.data build`. Held Binance histories also end there (board). Any lane that reads Binance klines or funding after that date gets silently truncated or stale data. The manifest disagrees (DP19). | Make END a per-kind config with a freshness check (see Proposal 3). Refetch the tail (2026-10-01 onward) for `klines_1h`, `fundingRate`, `premiumIndexKlines_1h`, `markPriceKlines_1h` before any December read that uses them. | 4 |
| DP10 | medium | lab/data.py:184 | `strict=False, end=END, root=None` | The default build skips SHA-256 checks of the published archives. DATA_PROVENANCE_AUDIT item 1 still applies to every default build. | Make `strict=True` the default for `build`, or record which builds were strict in the manifest. | 2 |
| DP11 | medium | lab/data.py:98 | `def plan_files(symbol, kind` | `plan_files` plans from the archive listing and has no expected-shard inventory or interior-hole check. I searched `lab/data.py` for hole or gap checks and found none. `docs/archive/DATA_PROVENANCE_AUDIT.md:29` asks for exactly this (`detect holes against the expected cadence`). | Write the expected-shard list and per-symbol coverage intervals into the provenance record, and fail the build on a hole. | 6 |
| DP12 | medium | docs/archive/data_rebuild_20261117.md:9 | `Parquet bytes differ almost everywhere, because the parquet writer changed.` | Byte hashes in the provenance records cannot verify a rebuilt folder. So the board's "resized" alarms (e.g. kraken_hist, dydx_hist) are expected, not corruption. A freshness check that compares bytes will fire on every rebuilt folder. | Compare coverage (first, last bar, count, holes), not bytes. Keep byte hashes only for RECORDED and SCRATCH folders. | 2 |
| DP13 | medium | docs/provenance/settlelit1h_1m.json:8 | `"files": 222,` | The board's "settlelit1h_1m 40 missing" is not reproduced: 222 files and the record's byte count match on disk. Either the board compares names or it reads a stale snapshot. A wrong alarm trains the owner to ignore alarms. | Find the board's comparison (`scripts/lab_board.py`), compare by name and coverage, and fix it before it is cited again. | 2 |
| DP14 | medium | docs/provenance/macro.json:7 | `"files": 41,` | `data/macro` on disk has 73 files and 36.6 MB, the record has 41 files and 13.6 MB. The rebuild doc says `macro` was not refetched (docs/archive/data_rebuild_20261117.md:71, `FRED is not contacted again`), so the extra files came from an unrecorded writer. `lab/daily.py:402` reads `macro/*.parquet`. | Identify the writer of the 32 extra files (name and mtime only, never by content), record it, or delete them after a check. Until then, mark `macro` as unprovenanced in the manifest. | 3 |
| DP15 | medium | docs/archive/MAP.md:746 | `refetch before 2027-03` | Gate keeps 180 days; Gate data from 2026-10 onward are unseen. No alarm tracks this deadline. The lab's forward Gate tests (M050) need the tail before the deadline. | Put a dated alarm in the freshness list (Proposal 2): Gate tail refetch by 2027-02-15. | 1 |
| DP16 | medium | scripts/handover.py:14 | `python scripts/handover.py commands [--missing]` | `commands` prints the restore commands and runs nothing; `handover.py` has no rebuild that runs the commands in dependency order (e.g. `daily` needs `macro`, `metrics_1h` needs `data/research`). On this checkout `commands --missing` (a read-only print) lists 32 lines. `docs/guides/HANDOVER.md:135` names this as the path. | Add `rebuild --plan` (dependency order, dry run by default) and `rebuild --run FOLDER` that writes coverage to the provenance record. | 6 |
| DP17 | low | docs/provenance/cmelead.json:2 | `"folders": [` | Three records use a different schema: `cmelead.json` has a `folders` list, and `boros_hist.json` and `deribit_atm_windows.json` have no folder key. The folder checks skip them, so their absence is never reported. | Normalise the schema (`folder` or `folders`, always set) and make `lab_board` fail on a record with no folder. | 1 |
| DP18 | high | registry/data_manifest.csv:67 | `Forward-lane funding inputs; the journal in git is the record.` | `data/xfund_fwd` (and `xfund_kc_fwd`, `xfund_lt_fwd`, `xfund_bg_fwd`, all absent) is classed REFETCH, but the runner `forward_xfund.py` refetches only the recent window. History before the venue's window is lost unless the journal holds it. I did not verify the journal (rule 4). | Verify, without opening journals, that the journal holds every input the forward lane read (a hash list per day). Re-class the folders as RECORDED where it does not. | 3 |
| DP19 | medium | registry/data_manifest.csv:20 | `--end 2026-10-20 --unlock-post-archive` | The restore command for `binance_recent` ends 2026-10-20, but `lab/data.py:25` ends the window at 2026-09-30 (DP09). Two end dates for the same Binance data; a rebuild with one of them gives a different sample. | Set one END in one place (`lab/data.py`) and have the manifest read it. | 1 |
| DP20 | low | engine/src/reserved.rs:23 | `seg == "reserved"` | The Rust engine guards any path segment named `reserved` (checked; a good guard). The Python side has no folder-level guard: `lab/panel.py:16` guards rows before START by token, not folders. `lab/venues.py:56` globs only the `open/` parquet (non-recursive), which is safe today. | Add a `reserved` segment check in `lab/data.py` and `lab/venues.py` and a test that a glob of `<venue>_hist` never yields a `reserved` path. | 2 |
| DP21 | low | lab/daily.py:7 | `Bithumb's candles close at 15:00 UTC` | The comment names Bithumb only. The code treats `upbit` and `bithumb` the same through `KOREAN` (lines 71, 236, 331). I did not check the close rule in those lines, so this is unverified. | Add the Upbit close to the comment, and a test that both Korean daily candles land on the row of their 15:00 UTC close. | 1 |

### Checked and found sound (no finding)
- `scripts/check_intraday_wicks.py:26` `day = b.index.floor("D")`: UTC days, bars stamped at close. Consistent with `lab/data.py` (open-time keys) after the `+1 h` shift at line 18.
- `lab/daily.py:4-7`: decision row D at 00:00 UTC, hourly bars by close, funding by settlement minute. Correct for the stated convention.
- `scripts/asiaclose_rule.py:8`: "No exchange here observes daylight saving time, so every instant is a fixed UTC hour." Correct for KRX, TSE, HKEX, SSE.
- `lab/metrics`/`lab/data.py:177` parse: metrics timestamps parsed as UTC.
- `.gitignore:9`, zero tracked data files.

## Top 5 (ordered by value: what breaks money, truth of results, or the lab's rules first)

1. **DP01 and DP02: the Kraken fill rule reads candle high and low, and the forward and passive lanes still do.** L088 showed the carried open lets high and low credit trades from before the order. `scripts/forward_passive_kraken.py:160` is a live forward score path; fix before the next read on it.
2. **DP08 with DP05 and DP06: the RECORDED rows (unlocks, news) exist only in the `data-archive`, and the archive's location is not written down in this checkout.** If it is gone, PIT unlock calendars and news first-seen times cannot be rebuilt. Find it and verify the restore today.
3. **DP09 with DP19: the research window ends 2026-09-30 in code and 2026-10-20 in the manifest.** Any December lane reading Binance klines or funding after 2026-09-30 sees a truncated or stale series with no error.
4. **DP18: the forward-lane inputs (xfund_fwd and three siblings) are classed REFETCH.** The runner refetches only the recent window, so the earlier forward inputs depend on a journal I did not verify.
5. **DP14 and DP13: the board's alarms do not match the disk.** `macro` has 32 unrecorded files; `settlelit1h_1m` is reported 40 missing and is not. An alarm that is wrong twice gets ignored, and `macro` feeds `lab/daily.py`.

## Enhancements (things not broken but worth building), each with path evidence

### Proposal 1: one reproducible rebuild manifest (extend `registry/data_manifest.csv`, do not add a second one)
`registry/data_manifest.csv` already has 85 rows (49 REFETCH, 22 RECORDED, 8 DERIVED, 5 SCRATCH, 1 LICENSED), and every restore script it names exists. Extend its columns instead of adding a file:
- `folder`, `class`, `restore_cmd`, `depends_on` (e.g. `daily` depends on `macro` and the venue folders);
- `end_date` read from `lab/data.py:25` (fixes DP09 and DP19);
- `expected_files`, `expected_coverage` (first, last bar, count, holes), **not bytes** (DP12);
- `source_archive` for RECORDED rows, with its location and sha256 (DP08);
- `last_verified_utc` and `verified_by` (the script that compared coverage).
Then `scripts/handover.py rebuild --plan` lists the order (topological over `depends_on`), and `rebuild --run FOLDER` writes coverage to `docs/provenance/`. Effort: 6 h (DP16 plus the schema change). Verify: on this checkout the plan must show 27 absent folders and list their order.

### Proposal 2: freshness alarms (what fires, and when)
`lab/freshness.py:1` ("Freshness of the lab's live streams") covers recorders and loops, not data folders. Add a `data` section that checks each manifest row:
- **MISSING**: folder absent (27 today; the board already counts this).
- **COVERAGE_END**: last bar older than the venue's expected end (e.g. Binance klines before 2026-09-30 + cadence; alarm on any `end_date` older than today minus one day for kinds that should be live).
- **DEADLINE**: dated items. First entry: Gate tail refetch by **2027-02-15**, ahead of the 180-day limit (DP15, `docs/archive/MAP.md:746`).
- **RESIZED** must compare coverage, not bytes (DP12). Keep bytes only for RECORDED folders.
- **UNPROVENANCED**: folder on disk with no record or with more files than the record (macro, DP14).
- **RECORDED_NO_ARCHIVE**: any RECORDED row whose `source_archive` cannot be read (DP05, DP08).
Effort: 4 h. Fires into the lab board, not the owner's inbox.

### Proposal 3: a single END per kind
`lab/data.py:25` has one END for every kind. Make it a table in `lab/data.py` (kind -> end), have `registry/data_manifest.csv` read it, and make `build` refuse a run whose end is past its kind's data (DP09). Effort: 2 h.

### Proposal 4: restore order (what to restore first, given the December reads)
What I could verify:
- The December read schedule (`docs/STATUS.md:548-551`) names R523, R527, R510, R521 and the lanes they combine: R509 (Kraken), R520 (Deribit), R524 (Bitfinex), R530 (xyz weekend), R498 (Gate).
- Their scripts read folders that are present: `scripts/run_xyzwknd.py` reads `data/xyz_wknd` (present, 154 files); `scripts/run_xfund_bfx.py` reads `data/fundingRate` and `data/klines_1h` (present, but ending 2026-09-30, DP09); `scripts/forward_passive_kraken.py` reads Kraken candles (present, DP01).
- The lanes in the December list that read absent folders: not established. The absent folders with the most readers by name match are `klines_1m` (about 40 files mention it, mostly tests and lanes outside December), `cryptomon` (21), `hip3stock` (26), `unlocks` (46, counting its name in code, not reads). These counts are approximate (substring matches).

Restore order I propose:
1. **Locate and verify the `data-archive`** (DP08). Without it, DP05 and DP06 are permanent losses. 2 h.
2. **Binance tail after 2026-09-30** for `klines_1h`, `fundingRate`, `premiumIndexKlines_1h`, `markPriceKlines_1h` (DP09). Needed by any December lane that reads these after the END date (R524 reads `klines_1h` and `fundingRate`). 4 h.
3. **Macro provenance** (DP14). Identify the 32 extra files before any panel rebuild (`lab/daily.py:402`). 3 h.
4. **Forward-lane inputs** (DP18), after verifying the journal holds them. Not needed for December reads if the forward lanes read only the recent window, which the manifest says. 3 h.
5. **Gate tail** before 2027-02-15 (DP15). Not December; schedule it. 1 h.
6. **klines_1m, cryptomon, hip3stock, unlocks** only if a December lane is confirmed to read them. Confirm first.

### Other enhancements
- **Verify the candle open convention per venue once** (L088's rule): one window of candles compared with raw trades for Kraken daily, MEXC hourly, and any venue read through a candle high/low (DP03, DP04). Store the result as a provenance note. 3 h.
- **Make the fill rule itself carry its convention** (DP01, DP02): a helper `fill_from_executions(trades, limit, side, t0, t1)` used by every fill script, so no script reads candle H/L directly.
- **Python reserved guard** (DP20): one function in `lab/data.py` that rejects any path with a `reserved` segment, used by every loader; a test mirrors `engine/src/reserved.rs:129-131`.
- **Log every `strict=False` build** into the provenance record (DP10), so an unverified build is visible.
- **Hash the manifest itself**: write `registry/data_manifest.csv`'s sha256 into the handover pack so a restored manifest can be checked.

## Summary of counts (for the board)
- Provenance records: 64; folders absent: 27 (matches the board). Present folders whose recursive file count (reserved excluded) differs from the record: 15 of 63 present (13 with a numeric record count, 2 with no count). The board says 17. The two lists do not match: `settlelit1h_1m` is not a mismatch on my count, and `okx_xperp`, `rawtape` and `macro` are. Parquet rewrites (DP12) and reserved-folder counting (scope note) make a file-count mismatch weak evidence on its own.
- Manifest rows: 85; missing on disk: 39 (REFETCH 27, DERIVED 5, RECORDED 3, SCRATCH 4).
- Tracked data files: 0.
- Reserved folders present (existence only, not listed): gate_hist, kucoin_hist, dydx_hist, kraken_hist, coinmetrics, defillama, upbit_hist, bithumb_hist, lighter_hist.
