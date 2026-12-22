# Librarian room: repo structure proposal (2026-12-22)

Scope: tracked files of branch claude/yo-9a1k5w (6,452 files). Nothing was moved, deleted or written under the repo.
Artifacts in /tmp/claude-0/s/502728273239/scratchpad/room/: moves.sh (proposal, not run), links_docs.tsv (307 rows),
links_reviews.tsv (118 rows), rewrite_links.py (helper, not run), kiro_union.txt (296 paths), plus the inventory scripts.

## Method and caveats
- Inbound references: token search over tracked text files (5,529 scanned). Matched: full path, path suffix, basename
  when unique in the repo, module stem (`scripts.x`, `from scripts import x`). Excluded from search: experiments/*/journal/,
  data/*/reserved/, paper_ledger/ (never opened; only git index sizes were read). Generated index files (README trees,
  PANEL, EDGE_MAP, CARTE) are not counted as references. Run-time-built paths are not seen (the hygiene page found one).
- Frozen = named or hashed by experiments/*/PREREG*, DEVIATIONS*, *.sha256 or results/*hash*.json. "Hashed" uses the
  logic of scripts/frozen_inputs_check.py. A hashed path must not move. A named-only path keeps its old text in a frozen
  file, which the lab already accepts (docs/archive/README.md: "frozen files were not edited, so some still name an old path").
- Dates: the history is a bulk import on 2026-12-16 plus later commits, so `git log -1 -- path` gives 2026-12-16 for most
  files. Ages below come from the date in the file name, not from git.
- Kiro branches: 14 origin/kiro/* branches; union of changed paths = 296 (kiro_union.txt). kiro/repo-hygiene alone = 18.

## 1. docs/ root: 26 pages -> 10
| page | KB | frozen | verdict | why |
|---|---:|---|---|---|
| GATES.md | 8 | HASHED by 3 PREREG versions | KEEP | cannot move (hash) |
| QUANTPEDIA_RESEARCH_REVIEW.md | 9 | HASHED by 1 PREREG | KEEP | cannot move (hash) |
| GATES_ADDENDA.md | 3 | append-only guard | KEEP | scripts/append_only_check.py path |
| LESSONS.md | 194 | append-only guard | KEEP | CLAUDE.md step 5 |
| OWNER_LEDGER.md | 48 | append-only, named by 2 PREREG | KEEP | owner's words |
| STATUS.md | 80 | live | KEEP | rewritten in place; 39 docs links |
| METHOD_LIBRARY.md | 17 | live | KEEP | CLAUDE.md step 5 |
| QUANT_PLAYBOOK.md | 6 | live | KEEP | CLAUDE.md "how a quant works" |
| STRATEGY_BOOK.md | 17 | live | KEEP | strategy cards (owner 11-25) |
| README.md | 2 | index | KEEP | entry point |
| WEB_SEARCH.md | 4 | not frozen | MOVE -> docs/guides/ | protocol read by lab/websearch.py (docstring); 13 refs |
| DATA_SOURCES.md | 37 | not frozen | MOVE -> docs/guides/ | download index; 20 refs (scripts/handover.py) |
| PANEL.md | 15 | generated | MOVE -> docs/views/ | scripts/panel.py writes it; needs the path change |
| EDGE_MAP.md | 37 | named by 1 PREREG, generated | MOVE -> docs/views/ | scripts/edge_map.py writes it; needs the path change |
| AUDIT.md | 5 | not named | ARCHIVE | Oct audit "read from the session transcript"; superseded by reviews/repo_audit_plan_20261208.md. lab/config.py line 13 (hashed) names it: stale comment stays |
| CAPITAL_GATE_REVIEW.md | 6 | not named | ARCHIVE | Oct 19 review; GATES.md says it replaces "go_real passed" |
| CRITIQUE.md | 9 | not named | ARCHIVE | Oct 20 critics; its own table is the old state |
| FOUNDATION.md | 4 | not named | ARCHIVE | Oct 12 foundation; GATES.md and AGENTS.md supersede it |
| AUCTION_AND_FLOW.md | 24 | named by 4 PREREG | ARCHIVE | Oct 21 21-term note; lab/auction.py etc. keep their code |
| COMMENT_DIG.md | 11 | named by 3 PREREG | ARCHIVE | Oct 21 source note |
| DIRECTION.md | 68 | named by 2 PREREG | ARCHIVE | self-labelled "Historical since 2026-11-16"; STATUS is live |
| MEXC_EDGES.md | 6 | named by 5 PREREG | ARCHIVE | Oct 19 fee note; the contract snapshot is the source |
| OLD_SESSION_EDGES.md | 27 | named by 4 PREREG | ARCHIVE | Oct 20 transcript ledger |
| REELS_TRANSCRIPT.md | 70 | named by 4 PREREG | ARCHIVE | Oct reel transcripts; reels are re-watched with scripts/watch_reel.py |
| ROOM.md | 13 | named by 1 PREREG | ARCHIVE | Gemini room rules, paused since 12-08 |
| VENUE_STRUCTURE.md | 12 | named by 6 PREREG | ARCHIVE | Oct 21 venue map; its fee table is older than the contract snapshot |

Result: root = 10 (GATES, QUANTPEDIA_RESEARCH_REVIEW, GATES_ADDENDA, LESSONS, OWNER_LEDGER, STATUS, METHOD_LIBRARY,
QUANT_PLAYBOOK, STRATEGY_BOOK, README). docs/archive 67 -> 79 pages. Two new folders: docs/views/ (2 pages) and
nothing else. Links: 222 rows to rewrite in 137 files (links_docs.tsv); 84 rows stay as table-only lines because they sit in
frozen text (PREREG prose, hashed files). docs/archive/README.md "Moved paths" needs 14 rows.

Blockers and owner decisions:
- Named-only pages (9: AUCTION_AND_FLOW, COMMENT_DIG, DIRECTION, MEXC_EDGES, OLD_SESSION_EDGES, REELS_TRANSCRIPT, ROOM,
  VENUE_STRUCTURE, EDGE_MAP): the frozen PREREG prose keeps the old path. The lab's own archive README accepts this, but
  the owner said "without breaking frozen links": the owner decides.
- PANEL and EDGE_MAP are generated: REPO_HYGIENE lists generated views as "keep". Moving them changes the output path
  in scripts/panel.py and scripts/edge_map.py (neither is hashed) in the same commit.

## 2. scripts/: 634 flat files
| class | count | rule |
|---|---:|---|
| FROZEN (named or hashed by a PREREG, DEVIATIONS, sha or hash json) | 427 | never moves |
| TEST (imported by tests, also used by code or docs) | 124 | keep |
| CODE-REF (used by lab/, scripts/, research/, experiments/) | 46 | keep |
| WORKFLOW (called from .github/workflows) | 14 | keep |
| DOC-ONLY (named only in docs or registry, no code/test/workflow) | 23 | owner review |
| NOTHING (no reference at all) | 0 | none |

Prefixes: run_ 265 (238 frozen), fetch_ 69 (55), record_ 39 (25), check_ 39 (7), forward_ 33 (31), read_ 11, probe_ 10,
build_ 7, audit_ 7, no prefix 6.
Three scripts that looked unused (bls_calendar.py, fetch_hl_vaults.py, run_presence.py) are used by their tests and
bls_calendar.py by scripts/record_tradfi_calendar.py: keep. Git dates of all three are 2026-12-16.
DOC-ONLY list (none is hashed; moving them breaks the flat-folder rule of REPO_HYGIENE, so they are not moved):
dig_comments, fetch_binance_options, fetch_deepened_4venue_data, fetch_untested_26_data, pilot_lst_discount,
proof_a1_axes, run_negfundprior, check_carry_venues, check_deribit_funding_rule, check_exec_gap, check_gap_decay,
check_gap_trend, check_intraday_wicks, check_kraken_shortleg, demo_paper_entry_risk, demo_paper_session,
measure_threshold_s1, registry_haircut, scrape_leaderboards, speed_test, venue_symbols_kd, build_klines_window,
archive_recordings.sh.
Deletions: 0. Before 634, after 634.

## 3. docs/reviews: 326 files
- 20 room folders hold 250 files; 76 loose files (21 hashed or named by a frozen file; 13 with an inbound link from a hashed file).
- Rule: older than one month = file-name date before 2026-11-22.
- Eligible now (no frozen file inside, no hashed inbound link): project_execution_20261104 (4 json + loose .md),
  stepback_20261116 (7 md + loose .md), lane_scan_20261117 (2 files + loose .md). 16 files -> 3 archive files: -13.
- Eligible from 2026-12-25 (no blocker, but under a month old now): room_20261125 (label_caveats.md stays: append-only,
  in scripts/append_only_check.py), room_20261125b, room_20261125c, room_20261125d, room_20261126b, room_20261126c.
  34 files -> 6 archive files: -27 after 12-26 (room_20261125 is 9 movable files -> 1 archive, the rest 24 -> 5).
- Blocked: room_20261126 (1 frozen), room_20261130 (1), room_20261201 (2), room_20261202 (2 + 1 hashed link),
  room_20261203 (11 frozen, 4 hashed links), room_20261207 (1), room_20261208 (2 + 2), room_20261209 (12 + 13),
  room_20261210 (4), room_20261215 (5 + 1 PREREG link), proofs_20261214 (2), 21 loose files.
- december_reads (6 files) is excluded: about 30 hourly workflows write there (REPO_HYGIENE protects it).
- Archive format: one text file per room with a header per original file (greppable). Originals stay in git history.
  A tar.gz would work but cannot be searched.
- Link rewrites for reviews: 80 rewrite rows, 22 frozen-text rows (table only), 15 rows in
  room_20261215/structure_bench_*.json, which are data (paths in a benchmark's moves file): do not rewrite.
- Count: 326 -> 313 now -> 286 after 12-26.

## 4. Tracked files over 1 MB and logs
54 tracked files exceed 1 MB; all tracked files total 345 MB (git index sizes). Top 20 (MiB; readers = tracked text that names it):
| MiB | path | status | readers |
|---:|---|---|---:|
| 19.7 | experiments/atlas_tape_v1/results/grid.csv.gz | lane evidence (has PREREG) | 4 |
| 14.8 | research/datasets/unlock_market_data_v1/market-data.tar.gz | hygiene: keep (owner list) | 4 |
| 12.9 | experiments/flow72_fwd2/journal/signals.csv | journal, FROZEN (not opened) | 8 |
| 12.2 | experiments/partial_execution_v1/results/daily.csv | lane evidence | 26 |
| 11.9 | experiments/xvfac_v1/factors.parquet | HASHED | 3 |
| 9.9 | experiments/pitfac_v1/factors.parquet | HASHED | 6 |
| 8.0 | experiments/dmake_v1/results/fills_k15.csv | lane output | 1 (run_dmake.py) |
| 5.5 | experiments/slow_trend_v1/results/daily.csv | FROZEN | 29 |
| 5.3 | experiments/level_probability_v2/results/v0_oos_events.csv.gz | FROZEN | 7 |
| 5.0 | experiments/weekly_rotation_v1/results/search_returns.npz | lane evidence (hygiene keep) | 4 |
| 4.2 | experiments/equations_v2/results/forecasts.npz | lane output | 1 (.gitignore exception) |
| 3.9 | experiments/atlas_v1/results/replication_main+clock.csv | lane output | 0 by token search |
| 3.8 | experiments/copylead_data/okx_leads/2026-12-16/subpos.csv.gz | FROZEN | 3 |
| 3.6 | research/datasets/unlock_market_data_v1/capture_manifest.json | data | 2 |
| 3.5 | experiments/squeeze_v1/results/legs_priced.csv | lane output | 0 by token search |
| 3.5 | experiments/intrars_v1/results/days.csv | lane evidence | 5 |
| 3.4 | experiments/sizecarry_v1/results/daily.csv | lane evidence | 25 |
| 3.3 | experiments/risk_limits_v1/results/daily_net_1x.csv | lane output | 1 (run script) |
| 3.1 | experiments/msnr_v1/results/secondary_trades.csv | lane evidence | 3 |
| 3.1 | experiments/pitfac_v1/results/ic.csv | lane evidence | 2 |

Logs: 228 tracked .log / .log.gz files, 0.84 MB in all. Many tick.log files have 0 token readers because
dashboard_jobs.py builds the path from a pattern (the hygiene page's blind spot). No safe log deletion now. The only
removal is experiments/forward_lag/loop.log, already done on kiro/repo-hygiene.

## 5. Duplicate content (same blob sha, outside experiments/*/results)
33 groups, 152 files, 119 extra copies. Breakdown: 53 identical `[]` in experiments/adlstress_v1/raw/gate (raw record);
13 copies of docs/GATES.md named gates_at_registration.md (frozen snapshots); 6 groups of *_metadata.json.gz
across depth/funding/pair/stream lanes (lane evidence); 3 copies of pendle universe.csv (139 KB); about 10 small pairs
(journal and evidence copies). 5 groups hold a frozen member. Safe deletions: 0.

## 6. Proposal, counts before and after
| item | before | after proposal |
|---|---:|---:|
| tracked files | 6,452 | 6,452 (moves only, no deletions) |
| docs/ root pages | 26 | 10 |
| docs/archive pages | 67 | 79 (+12 pages) +3 room archives = 82 |
| docs/guides pages | n | n+2 |
| docs/views (new) | 0 | 2 |
| docs/reviews files | 326 | 313 now, 286 after 12-26 |
| scripts/ files | 634 | 634 |
| safe deletions | - | 0 |

## 7. Conflicts with origin/kiro/* (must be sequenced)
- docs/archive/README.md: the "Moved paths" table; kiro/repo-hygiene changes it. Add the 16 rows after that branch merges.
- scripts/README.md (generated; a link-rewrite target) and research/intake/README.md (rewrite target): both are in the
  kiro union. Rewrite them after the kiro branches merge, or regenerate scripts/README.md.
- docs/GATES_ADDENDA.md: kiro-touched, not moved (append-only). No conflict.
- docs/reviews/room_20261125/label_caveats.md: kiro-touched and protected. Not archived.
- None of the 16 docs moves or the 3 "now" review rooms are touched by any kiro branch.

## 8. Owner decisions (the proposal is not executed until these are answered)
1. Accept dead old paths in 9 named-only frozen PREREG lines (section 1) for the 9 named pages? (Yes = the 16 moves.)
2. Approve the generator path change for PANEL and EDGE_MAP (docs/views/), which REPO_HYGIENE lists as "keep".
3. Review archives: text concatenation (greppable) or keep the .csv/.json data files outside the archive?
4. DOC-ONLY scripts (23): archive into a subfolder (breaks the flat rule) or keep.
5. Sequencing with kiro/repo-hygiene (docs/archive/README.md, scripts/README.md).

## 9. Verification to run on the branch before any commit
- git mv only (no content edits in frozen files); python3 scripts/frozen_inputs_check.py (no hashed path changed)
- python3 scripts/append_only_check.py; python3 scripts/check_doc_links.py --max 3
- python3 scripts/repo_tree.py (root and docs counts); pytest tests/test_repo_tree.py tests/test_repo_hygiene.py
