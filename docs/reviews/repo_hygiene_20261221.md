# Repo hygiene audit, 2026-12-21

The first run of the [repo hygiene playbook](../guides/REPO_HYGIENE.md), on branch `kiro/repo-hygiene` from the
default branch at commit `7a1e4a86b` (2026-12-21 12:19 UTC). The owner asked for a plan against bloat, temp data
that was never sanitized, and folders nested too deep, with a workflow or subagent for each step. This page records
what the audit found, what this change did, what it left alone and why, and the decisions that belong to the owner.

Command: `python scripts/repo_hygiene.py audit` (large is 5 MiB or more, deep is 7 path components or more).

## Headline

6,449 tracked files. Actions: **keep 240, review 11, safe-fix 0.** No finding is something the tool may remove on
its own.

| category | findings | files | keep | review (owner) | safe-fix |
|---|---:|---:|---:|---:|---:|
| temp_artifact | 0 | 0 | 0 | 0 | 0 |
| ignored_but_tracked | 0 (5 before this change) | 0 | 0 | 0 | 0 |
| large | 9 | 9 | 8 | 1 | 0 |
| empty | 5 | 5 | 5 | 0 | 0 |
| duplicate_blob | 11 groups | 108 | 11 | 0 | 0 |
| deep_nesting | 4 groups | 20 | 0 | 4 | 0 |
| logs_and_archives | 222 folders | 963 | 216 | 6 | 0 |
| root_entries | 0 | 0 | 0 | 0 | 0 |

Before the `.gitignore` change the totals were keep 245, review 11, safe-fix 0: the five ignored-but-tracked files
were all kept, and now have explicit `!` lines.

## What changed in this PR

- **`.gitignore`:** a block of OS, editor and shell leftovers (`.DS_Store`, `Thumbs.db`, `*.swp`, `*~`, `*.bak`,
  `*.orig`, `*.rej`, `*.tmp`, `.ipynb_checkpoints/`, `nohup.out`). It ignores no tracked file. Explicit keeps for
  `engine/Cargo.lock` (CI runs `cargo test --locked`; 11 frozen PREREGs hash it) and four lane results named in their
  FINDINGS: `experiments/maker_exec_v1/results/orders.parquet`,
  `experiments/maker_latency_v1/results/rows_h6.parquet`, `experiments/sizing_v1/results/daily.npz`,
  `experiments/weekly_rotation_v1/results/search_returns.npz`. `git ls-files -ci --exclude-standard` now prints
  nothing.
- **The checker:** [`scripts/repo_hygiene.py`](../../scripts/repo_hygiene.py) with `audit` and `check`, its tests in
  `tests/test_repo_hygiene.py`, and a fourth line in [`.githooks/pre-commit`](../../.githooks/pre-commit) so every
  commit refuses a newly added temp file, ignored file, oversized file or undescribed root file or folder. The
  hook judges the index only; a pull request is judged from the merge base, and a large lane file passes when the
  PR lists it in [`.github/hygiene-allow.txt`](../../.github/hygiene-allow.txt) (changes after review v1).
- **The workflow:** [`.github/workflows/repo-hygiene.yml`](../../.github/workflows/repo-hygiene.yml), jobs `audit`,
  `check` and `review`, on pull requests, by hand and weekly. Read-only.
- **The subagents:** four stage subagents in [`.claude/agents/`](../../.claude/agents/), and the
  [playbook](../guides/REPO_HYGIENE.md) that ties the stages together.

No tracked file was deleted or moved.

## What was left alone, and why

| Finding | Why it stays |
|---|---|
| Five empty `experiments/*/results/.read_started` files (lst_discount_v1, pendle_exit2_v1, pendle_pt_fix_v1, pendle_pt_v1, stockperp_gap_v1) | One-read state markers. `.github/workflows/claude-lst-fwd-read.yml` and the lanes' PREREG or FINDINGS rely on them; removing one would let a reserved sample be read twice. |
| 12 `experiments/*/gates_at_registration.md`, byte-identical to `docs/GATES.md` | Deliberate snapshots of the gates in force when each lane registered. GATES.md itself is hashed by 65 PREREGs. |
| 53 identical `[]` files under `experiments/adlstress_v1/raw/gate/` and 287 `.zip` files under `experiments/adlstress_v1/raw/binance/` (654 raw files in all) | Raw inputs of a registered lane (it has a PREREG.md). An empty answer from the venue is part of the record. |
| 20 files at depth 10 or 11 under `research/intake/maker_pilot_20261107/source/data/{hft,lighter_trades,rawtape,tape}/` | The source tape exactly as the recorder laid it out. `experiments/maker_pilot_v1`, `lighter_trade_contract_v1` and `paper_quote_scope_v1` name these paths in their inputs. Listed below for the owner because no frozen pin protects them. |
| `research/mexc_funding_forecasts/data/captures/` (26 files) | The protocol is hashed (`PROTOCOL.sha256`); the folder layout is part of it. |
| The eight large lane files (largest `experiments/atlas_tape_v1/results/grid.csv.gz`, 19.7 MiB) | Lane evidence or frozen inputs (`xvfac_v1` and `pitfac_v1` factors, `level_probability_v2` events). |
| 216 folders of `.log`, `.gz`, `.zip` and `.tar.gz` under lane folders | Lane evidence; each lane has a PREREG.md or names the file. |

## Owner decisions

Each item below is labelled `review (owner)`: no rule protects it, but deleting or moving it needs the owner
(AGENTS.md rule 5). The recommendation in each row is the checker's default; nothing happens until the owner answers.

| # | Path | Size | Inbound references | Recommendation |
|---:|---|---:|---|---|
| 1 | `research/datasets/unlock_market_data_v1/market-data.tar.gz` | 14.7 MiB | `research/datasets/unlock_market_data_v1/QUALITY.json` describes it; `experiments/unlocks_funding_bounds_v1/INPUTS.json` hashes its `.json` sidecar | Keep. If space matters, move it to the `data-archive` branch and keep the hash. |
| 2 | `research/intake/maker_pilot_20261107/source/data/hft/` (3 files, depth 10) | 0.6 MiB | named in lane inputs | Keep the layout: lane inputs name these paths. |
| 3 | `research/intake/maker_pilot_20261107/source/data/lighter_trades/` (5 files, depth 10) | 0.1 MiB | named in lane inputs | Keep the layout. |
| 4 | `research/intake/maker_pilot_20261107/source/data/rawtape/` (6 files, depth 11) | under 0.1 MiB | named in lane inputs | Keep the layout. |
| 5 | `research/intake/maker_pilot_20261107/source/data/tape/` (6 files, depth 11) | 0.7 MiB | named in lane inputs | Keep the layout. |
| 6 | `research/intake/` archives (62 `.gz`, 1 `.tar.gz`) | 2.5 MiB | received source bodies inside intake entries that `research/intake/README.md` lists | Keep: they are the received sources. |
| 7 | `experiments/copylead_data/` (44 `.csv.gz`) | 14.6 MiB | 17 of the folder's 53 tracked files are hashed by a frozen PREREG (`frozen_inputs_check.py --list`); `experiments/hl_winners_v1` and `experiments/okx_leads_v1` read the folder | Keep. The hashed files can never move, and the others are the same series. |
| 8 | `docs/reviews/room_20261202/m047_discovery/wide2023.log` | 651 B | `m047_discovery/README.md:42` and `room_20261202/critic_carry_dossier.md:12` cite it | Keep: it is the output a review quotes. |
| 9 | `experiments/forward_lag/loop.log` | 914 B | none found by `git grep` | Owner may delete; it looks like a stale loop log. |
| 10 | `experiments/recorders/tick.log` | 26.4 KiB | none found by `git grep` | Owner may delete, or keep as recorder history. |
| 11 | `research/datasets/unlock_market_data_v1/market-data.tar.gz` (as an archive) | 14.7 MiB | same file as row 1 | Answered by row 1. |

Inbound references were found with `git grep -n -F` on the path and the basename on 2026-12-21; a script that builds
a path at run time can still use a file that grep does not find.

## Next run

The `Repo hygiene` workflow runs every Sunday at 03:53 UTC and on every pull request. The next dated page is written
when the counts change or the owner answers the table above.

## Decisions on the owner-review items (2026-12-22)

The owner asked for the bloat to go and gave full latitude. Each item was decided on evidence:
- **`experiments/forward_lag/loop.log`: removed.**
  - No reader or writer: `scripts/forward_loop.sh` now writes its `loop.log` under `FORWARD_STATE_DIR`, outside the
    checkout (line 12).
  - No PREREG pins it, and the folder has no PREREG.
  - Git history keeps the file.
- **`experiments/recorders/tick.log`: kept.**
  - `scripts/dashboard_jobs.py:148` reads `experiments/<lane>/tick.log` as the legacy status source. The `recorders`
    lane is named by the REC_TICKER and REC_FUNDING tasks (`lab/operations.py:191-192`).
  - The first audit's full-path `git grep` missed this read because the path is built from a pattern. Pattern-built
    reads like this one are the audit's known blind spot.
- **`research/datasets/unlock_market_data_v1/market-data.tar.gz` (14.7 MiB): kept.** It is the dataset the
  unlock-market-data work hashed, and replacing it with a download would make that evidence depend on a source that
  can change.
- **The deep `research/intake/maker_pilot_20261107/source/data/*` folders: kept.** They are received source evidence
  under their intake bundle. Flattening them would break the bundle's own relative paths.

Net effect: one 914-byte file removed. Nothing else in the tracked tree is both unreferenced and unprotected. The
repository's size comes from evidence that frozen lanes and the forward bots need, not from temporary files.
