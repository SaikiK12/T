# Secrets hygiene, .gitignore and repository size audit, 2026-12-08

## Scope and what I checked / did not check

Checked:
- Secret scan of 5,959 tracked files, excluding `/journal/` and `data/`. Only credential shapes were matched (AWS key id, `sk-`, `ghp_`, `xox[bp]-`, PEM private-key headers, and quoted literals assigned to api_key, secret, password or token names). Values were never printed.
- Email scan of the same list, excluding noreply addresses. Paths only.
- `.gitignore` (63 lines), `git ls-files -i -c --exclude-standard`, tracked `*.log` files, tracked files over 1 MiB, and history blob sizes.
- `paper_ledger/`: sizes and tracking status only, per the coordinator's rule.

Not checked, or checked with a caveat:
- **paper_ledger contents were not inspected.** My first secret-scan run included paper_ledger files internally before I stopped it. That run printed only file:line and kind, and I did not view its output. The rerun excluded paper_ledger. So paper_ledger has no secret verdict from this audit.
- Excluded by the room rules: `*/journal/` and `data/` paths. No `experiments/*/journal/`, `data/*/reserved/` or `forward_status` file was opened, and no recursive grep ran over `experiments/`.
- No history rewrite was tested. Savings below are measured from `git rev-list` and `du`, not from a dry run.
- I did not run any script, test or git write command.

Measured numbers: `.git` is 2.3 GB. The lab board's count of 50 files over 1 MB is 49 files over 1 MiB by my count (`du -k` > 1024). The 222 tracked log files total 1,336 KB, which is small. The 1 MB file total is about 195 MB by the lab board.

## Findings

| id | sev | path:line | quote | problem | fix | hours |
|---|---|---|---|---|---|---|
| SS-01 | medium | tests/test_fee_evidence.py:116 | `p.write_text(json.dumps(payload(api_key=` | A quoted literal is assigned to an `api_key` name in a test fixture. My masked check shows it is quoted, but I did not confirm it is a fake sentinel. Line 103 uses a `sentinel` variable, so this is probably a fixture. If it is a real key it would be a leak. | Confirm the value is a fake, then use the `sentinel` variable on line 116 too. Add a scan in CI for key-shaped literals. | 0.5 |
| SS-02 | medium | .gitignore:3 | `*.lock` | The rule ignores `*.lock`, yet `engine/Cargo.lock` is tracked (it is in the ignored-but-tracked list). The ignore is therefore not effective for that file. | Decide: keep `engine/Cargo.lock` tracked and add `!engine/Cargo.lock` next to the existing `!requirements-test.lock`, or untrack it. | 0.25 |
| SS-03 | medium | .gitignore:12 | `experiments/*/results/*.parquet` | The rule says parquet results are not committed, yet `experiments/maker_exec_v1/results/orders.parquet` is tracked. Git ignores tracked files, so the rule only stops new files. | `git rm --cached` the tracked parquet, with the sha256 kept in its hashes file as the other rules do. | 0.5 |
| SS-04 | medium | (no single .gitignore line: policy gap) | no quote, measured by `git ls-files -i -c --exclude-standard` | `experiments/sizing_v1/results/daily.npz` and `experiments/weekly_rotation_v1/results/search_returns.npz` are tracked. Neither path is covered by a `.npz` rule in `.gitignore`, so this is a policy gap, not a rule failure. The git check lists 5 tracked-but-ignored files in total. | Add the `.npz` results rule used for `equations_v1`, or untrack these files and record their hashes. | 0.5 |
| SS-05 | high | (not a line in .gitignore) | tracked `*.log` files | 222 tracked log files. The largest directories are `experiments/reserved_batch1` (5), `experiments/merge_v2` (5), `experiments/merge_v1` (5), `experiments/atlas_v1` (4), `experiments/atlas_tape_v1` (4). The total is 1,336 KB, so the cost is file count and noise, not size. Logs in git make every run a diff. | Add `*.log` to `.gitignore`, then `git rm -r --cached` for the tracked logs, keeping them on disk. | 1 |
| SS-06 | high | research/intake/maker_pilot_20261107/chunk-00006.tar.gz | (binary archive, no quote) | A tarball is tracked in the tree. Its history also holds chunk-00001 to chunk-00048 archives, the largest 61.7 MB (`c99106647f`, chunk-00033). These are the main source of the 2.3 GB `.git`. | Untrack the tree copy. Store chunk archives outside git (object store or release asset) and record sha256 in the intake card. | 2 |
| SS-07 | high | experiments/flow72_fwd2 (history) | (directory, about 5,855 history objects) | This directory dominates history: about 5.8 GB of unique uncompressed blobs, versus 11 MB in the tree now. Many versions of one growing file. Other large history directories: `variational/stats` 599 MB, `hlp/positions` 305 MB, `manifest.json` 282 MB, `lighter/books` 249 MB, `main/books` 235 MB. | Stop committing growing forward logs. Put them in a versioned store with the hash in git. Use the history rewrite (below) only for this path. | 3 |
| SS-08 | medium | scripts/precommit_guard.py:19 | `SHRINK = 0.10   # a file now below 10% of its HEAD size fails` | The guard blocks shrinking files but has no size limit on added files. A new 60 MB blob passes. | Add `MAX_NEW_BLOB_MB = 5` with an allowlist (for example a `.sizeallow` file), and fail on staged blobs above it. | 1.5 |
| SS-09 | medium | git history | `753` tick commits of `1050` | 753 of 1,050 commits (72%) have "tick" in the subject. They do not add size directly, but they multiply the number of tree states that `git gc` must pack, and they make `git log` noisy for audits. | Squash or use a separate branch for bot ticks, or stop writing one commit per tick. | 2 |
| SS-10 | high | paper_ledger/ | `paper_ledger/*_cache.json` (.gitignore:61) | 10 files tracked, 636 KB in total, last touched by one commit. The `.gitignore` has cache and tmp rules for this folder, yet its journal and state files are tracked. This needs a decision by the owner or coordinator. I did not read the contents, so I cannot say whether the tracked files are sensitive. | Owner or coordinator decides: track the report JSON, untrack the live state and journal (`live_paper_state.json`, `live_paper_journal.jsonl`, `parallel_arena_*`), and add those to `.gitignore`. | 1 |
| SS-11 | low | .gitignore:9 | `/data/` | `data/` is ignored at the root, yet the rule that `data/` must not be committed does not cover the `experiments/*/data/` tree. The rule at `experiments/*/data/` covers it. Checked: 0 tracked files under `data/`. | No change needed. Record in the `.gitignore` header that `/data/` is third-party market data. | 0.1 |

Gap that is not a finding but must be reported: no credential shape was found in any tracked file outside SS-01. The databento key is read from `/root/.config/databento/env` (`scripts/fetch_databento.py:26`) and no key value is referenced in any `.py` or `.yml` file. The `.pem` files in `research/intake/m090_content_v2/` contain no PRIVATE KEY header (checked by header only). Their content is not inspected beyond that.

Email addresses: 13 tracked files (excluding noreply) contain an email-shaped string. Paths only: `experiments/confidence_v1/financial_review.md`, `experiments/optimizer_v1/verify_synthetic.py`, `experiments/spot_perp_costs_v1/ws_source_review.md`, `experiments/spot_perp_inputs_v1/source_reader.md`, `experiments/spot_perp_inputs_v1/source_review.md`, `lab/path_response.py`, `scripts/probe_spot_perp.py`, `tests/test_confidence_models.py`, `tests/test_forward_orchestrator.py`, `tests/test_mexc_spot_wire.py`, `tests/test_paper_priority.py`, `tests/test_quote_scope_runtime.py`, `tests/test_slow_trend.py`. These are probably test fixtures or review prose. Not checked line by line.

## Top 5 (ordered by value: what breaks money, truth of results, or the lab's rules first)

1. **SS-01 (medium, but first to check):** a quoted literal assigned to `api_key` in `tests/test_fee_evidence.py:116`. If it is real, it is a leak. Confirm it is a sentinel, 0.5 h.
2. **SS-10 (high):** paper_ledger tracking decision. Live state and journal files are in git, and no owner decision has been made. Needs owner or coordinator input, 1 h.
3. **SS-07 (high):** flow72_fwd2 history growth. It is the main reason `.git` is 2.3 GB, and it will keep growing while the forward run writes to git. Fix the write path first, 3 h.
4. **SS-06 (high):** chunk tarballs in git, the largest 61.7 MB. Untrack and move out of git, 2 h.
5. **SS-05 (high):** 222 tracked logs. Ignore and untrack, 1 h.

## History rewrite: is it worth it?

Possible, not recommended now. It would rewrite the commit SHAs of every commit that touches flow72_fwd2 and chunk archives (`git filter-repo --path ... --invert-paths`, then a force push). Costs and risks:
- Every clone, fork and session worktree breaks until re-cloned. The tick commits and the forward job reference commits and tick IDs (for example the commit message `GitHub tick 44008729518`), so references may break.
- Any hash recorded in a PREREG, hashes.json or registry row (the lab writes sha256 of files, and sometimes commit IDs) would no longer resolve. That needs an owner check first.
- Force push to the shared branch needs owner approval.
- Expected saving is not measured. The 2.3 GB is packed. A dry run with `git filter-repo --analyze` is needed to give a real number.

Recommendation: untrack the growing files first (SS-05, SS-06, SS-07) so no new history grows. Consider the rewrite only after an owner decision.

## Enhancements (things not broken but worth building)

- **Pre-commit size guard** (scripts/precommit_guard.py:19 already has a SHRINK check). Add a MAX_NEW_BLOB_MB check (5 MB default) with an allowlist. This would have stopped the 61.7 MB chunk archive and the flow72 growth, see SS-08.
- **Secret scan in precommit**: a regex run over staged diffs for the same credential shapes used here, skipping `journal/` paths. Reports location only.
- **Make the `.gitignore` header list the policy**: which file kinds are results, which are caches, and which need a sha256 in a hashes file. The header comment near `.gitignore:4` already explains some of this (line numbers not re-verified); a single policy table would stop the gaps in SS-02 to SS-04.
- **Lab board line for size**: the board already reports the 50 files over 1 MB. Add the `.git` size and the top history directory to it, so the trend is visible (SS-07).
- **Count of tick commits**: 753 of 1,050 commits. A squash policy for bot ticks would cut audit noise (SS-09).
