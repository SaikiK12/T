# Documentation coherence, bloat and broken links audit, 2026-12-08

## Scope and what I checked / did not check
- Checked: all 1,155 git-tracked `*.md` files excluding `experiments/*/journal/` (list in scratchpad `mdlist.txt`). Relative markdown links resolved with `os.path` after percent-decoding. Overlap table: `git log -1 --format=%ad --date=short`, `wc`, and inbound grep counts for `docs/`, `*.md`. `docs/reviews/*.md` count: 68 in `docs/reviews/` top level, 84 entries in the folder including subfolders.
- Checked, with the coordinator's restriction: the four Gemini-agent documents and their round ids. Performance numbers from them are NOT quoted here. I used only claim words, cited round ids, and whether those ids exist in `registry/rounds.csv`. I did not open `paper_ledger/` contents; I only confirmed file presence by name.
- Checked the existence of cited scripts (`scripts/live_paper_trader.py:43` `REAL_ORDERS_ENABLED = False` confirmed in code).
- Not checked: the body of `experiments/*` beyond names, `data/`, `docs/LESSONS.md` contents, semantic accuracy of the lab's own numbers in `docs/STATUS.md`, the test suite (not run per room rules).
- Note on method: a first link scan of 21 "broken" links included 12 false positives caused by percent-encoded spaces (`%20`). After decoding, 9 true broken links remain, all in `README.md` and `docs/methods/README.md`.

## Overlap of status, map, handoff, catalog and index documents

| Document | Job | Last commit | Bytes / lines | Inbound refs (files) |
|---|---|---|---|---|
| `docs/STATUS.md` | current state | 2026-12-08 | 56,451 / 643 | 26 |
| `docs/archive/MAP.md` | lab map | 2026-11-17 | 67,395 / 793 | 23 |
| `docs/DIRECTION.md` | direction | 2026-11-21 | 67,895 / 911 | 19 |
| `docs/EDGE_MAP.md` | edge map | 2026-11-17 | 35,440 / 486 | 8 |
| `docs/archive/EDGE_SCOREBOARD.md` | edge scoreboard | 2026-11-17 | 65,078 / 329 | 18 |
| `docs/guides/HANDOVER.md` | handoff | 2026-11-25 | 24,882 / 251 | 13 |
| `docs/archive/RESEARCH_HANDOFF.md` | handoff | 2026-11-17 | 6,488 / 65 | 3 |
| `docs/archive/RESEARCH_FRONTIER.md` | frontier | 2026-11-17 | 13,152 / 67 | 6 |
| `docs/archive/RESEARCH_COVERAGE_LEDGER.md` | coverage | 2026-11-17 | 11,211 / 91 | 5 |
| `docs/archive/MASTER_REPO_CATALOG_20261208.md` | repo catalog (Gemini) | 2026-12-08 | 10,330 / 95 | 1 |
| `docs/archive/GITHUB_SYNC_AND_CONFLICT_REPORT_20261208.md` | git sync report | 2026-12-08 | 3,942 / 64 | 0 |
| `docs/guides/CARTE.fr.md` | French lab map | 2026-12-08 | 64,949 / 491 | 6 |
| `docs/guides/carte_du_lab.html` | HTML lab map | 2026-12-03 | 32,706 / 286 | 4 |
| `docs/README.md` | docs index | 2026-11-17 | 1,579 / 37 | 45 (plus root README 45) |
| `README.md` | repo index | 2026-12-07 | 22,185 / 304 | 45 |

Proposed canonical per job:
- **Status (what is true now):** `docs/STATUS.md`. It is the only page with the most inbound links and the newest state. Its header is wrong (finding DC05).
- **Map:** `docs/guides/CARTE.fr.md` for the owner (French, newest). Retire `docs/archive/MAP.md` and `docs/EDGE_MAP.md` into the archive. Keep `carte_du_lab.html` only if it is generated from the same source; its date (2026-12-03) predates CARTE.
- **Handoff:** `docs/guides/HANDOVER.md`. Merge `docs/archive/RESEARCH_HANDOFF.md` (65 lines, 3 inbound) into it, then archive.
- **Direction:** `docs/DIRECTION.md` is 67 KB and 3 weeks old. Either merge its live parts into STATUS or archive it.
- **Repo catalog:** one per topic. `MASTER_REPO_CATALOG_20261208.md` has 1 inbound link and a Gemini-agent origin. Keep it under `docs/reviews/` as a dated snapshot, not as an authority.
- **Index:** `docs/README.md` (the index of docs) plus a dated `docs/ARCHIVE_INDEX.md`, which the root README already expects but which does not exist (DC01).

## Findings (table: id | sev | path:line | quote | problem | fix | hours)

| id | sev | path:line | quote | problem | fix | hours |
|---|---|---|---|---|---|---|
| DC01 | high | README.md:122 | ``"[`ARCHIVE_INDEX.md`](docs/ARCHIVE_INDEX.md) **live**: strict boundary"`` | Link target `docs/ARCHIVE_INDEX.md` does not exist. The README advertises a "live" authority that is absent. Also README.md:25 has the same broken target. | Create `docs/ARCHIVE_INDEX.md` (see structure below) or repoint both links to `docs/README.md`. | 1.5 |
| DC02 | high | README.md:224 | "Multi-axis edge audit, engine fixes & structure review, 2026-12-07" | Link target `docs/reviews/axes_and_structure_audit_20261207.md` does not exist (also README.md:25). The review named as the current structure audit is missing. | Restore the file from git history if it was lost, or remove the two links and cite the surviving audit `docs/reviews/room_20261208/` instead. | 0.5 |
| DC03 | high | docs/methods/README.md:23 | ``"[vaults.md](vaults.md)"`` | Five dossier links (`vaults.md`, `flow.md`, `calendar_weekend.md`, `forced_flows.md`, `xsec_micro.md`; lines 23-29) point to files absent from `docs/methods/`. Only `carry.md` and `gex.md` exist. README.md:123 says the dossiers "cover all 13 research families". That claim is false on disk, and CLAUDE.md rule 16 depends on those dossiers. | Write the dossiers (climbing rule 16) or mark each row "dossier not yet written" with an honest count. Fix README:123 to match. | 6 (dossiers) / 0.5 (honest labels) |
| DC04 | high | docs/STATUS.md:3 | "Last rewrite: 2026-11-18 by Claude; the summary's head updated 2026-11-23." | The header says the page was last rewritten on 11-18, yet line 12 carries 07-12-2026 content and the paragraph is revised 30-11. The page's own freshness rule (line 4: "more than two weeks old, trust registry") cannot be applied by a reader. | Stamp each section with its own date, and make the header the date of the last edit of the file (or generate it). | 0.5 |
| DC05 | high | docs/STATUS.md:16 | "R548 enregistre la paire avant sa lecture du 08-02-2027." | Cites R548 as already registered. `registry/rounds.csv` has no R548 row (last row is R547, 2026-12-07). R548 appears in `docs/reviews/room_20261207/r548_withdrawn_draft.md` and `critic_r548_prereg.md`, i.e. withdrawn drafts. The owner-facing summary claims a pre-registration that the registry does not hold. | Remove or reword as "R548 drafted, withdrawn, not registered" until a row exists. Add a check to `scripts/lab_board.py` that every "enregistre/registered" claim in STATUS has a registry row. | 1 |
| DC06 | high | docs/archive/best_edge_proved_and_live_paper_20261207.md:1 | "# Best Edge Proved & Live Paper-Trading Deployment (2026-12-07)" | Title says "Proved". Its tables label a "PROVEN CORE" sleeve (line 35). The cited round ids are R446, R447, R508, R509, R526, R530. R446, R447, R508, R509, R526, R530 exist in the registry, but none is a "best edge proof" row, and no registry row names `prove_best_edge` or the sleeve names. Verdict words are not backed by a registry verdict. | Rename "Proved" to "Candidate, not proved" until a registry row with a PASS verdict and a PREREG hash covers the sleeves. Cross-link the round ids to their verdicts. | 1 |
| DC07 | high | docs/archive/deepened_edges_master_proof_20261208.md:1 | "# Deepened Edges Master Empirical Proof (2026-12-08)" | Title says "Proof". The only round id cited is R526 (exists). `registry/rounds.csv` has zero rows with "deepened" or "D5b". Its "Master Production Portfolio" (line 17) and its "CONDITIONAL_EDGE" labels have no registry row. Its own line 3 is a valid safety invariant. | Same fix as DC06. Also state that the document is an analysis, not a registry-backed result, in its header. | 1 |
| DC08 | medium | docs/archive/proprietary_edge_discovery_20261207.md:23 | "/paper_ledger/proprietary_3y_cache.json" | Cited cache file `paper_ledger/proprietary_3y_cache.json` is absent from `paper_ledger/` (presence check by name only; contents not opened). Its dataset section cites it as the first data source; I did not check which sections depend on it. | Either commit the cache or state in the document that it is regenerable and git-ignored, with the fetch command. | 1 |
| DC09 | medium | docs/archive/MASTER_REPO_CATALOG_20261208.md:16 | "`ACTIVE_VERIFIED`" | Catalog labels the `paper_ledger` folder "ACTIVE_VERIFIED", and GAP-06 (line 49) says "64/64 provenance archives are unmaterialized" in the same workspace. A status word ("verified") without a check the page names (CLAUDE.md "numbers before narrative"). | Replace status words with the test that produced them, or downgrade to "present". Have the critic read it before reuse. | 1 |
| DC10 | medium | docs/archive/GITHUB_SYNC_AND_CONFLICT_REPORT_20261208.md:1 | (whole file) | Zero inbound links from any doc. The conflict report is an orphan dated the same day as the catalog. Its lessons do not reach any index. | Link it from `docs/README.md` under a dated "snapshots" section, or move it into `docs/reviews/room_20261208/`. | 0.5 |
| DC11 | medium | docs/README.md:31 | "`handover/`: operational handoffs;" | `docs/handover/` is a directory (one file, `SCHEDULED_CHECKS.md`, 180 lines) while `docs/guides/HANDOVER.md` is a file in the same folder. The names differ only by case: on a case-insensitive filesystem (macOS default) the two collide. | Rename the directory to `docs/handover_ops/` or merge into `HANDOVER.md`. | 0.5 |
| DC12 | medium | README.md:13 | ``"[HANDOVER](HANDOVER.md)"`` (in docs/README.md) | Handoff has at least three candidates: `docs/guides/HANDOVER.md`, `docs/archive/RESEARCH_HANDOFF.md`, and `docs/handover/`. The index links only one. | One handoff page per job (see structure). | 1 |
| DC13 | medium | docs/guides/CARTE.fr.md:1 | (whole file: 64,949 bytes, 491 lines) | Map is about 65 KB in one page, and STATUS, MAP (67 KB) and EDGE_MAP (35 KB) overlap it. Bloat. | Keep CARTE as the single owner map; move MAP and EDGE_MAP to the archive with a pointer. | 2 |
| DC14 | medium | docs/LESSONS.md:1 | (1,728 lines) | Largest single doc in `docs/`. Its newest ten lessons are what the open step reads (CLAUDE.md step 1), so the rest is cold weight. | Split into `docs/lessons/<year-month>.md` with an index; keep the newest ten in `LESSONS.md`. | 2 |
| DC15 | low | docs/methods/README.md:1 | (whole file) | The methods index says "ladder dossiers covering all 13 families" (README.md:123), while `docs/methods/` holds two files. Same root as DC03; recorded separately because the index is the one a reader trusts. | Generate the index from the dossier folder so it cannot claim absent files. | 1 |
| DC16 | low | AGENTS.md:6 | "`PREREG.md` is frozen with `lab.prereg.freeze()`" | Not broken: `PREREG.md` and `ledger.csv` are per-lane artifacts (AGENTS.md:30 points to `templates/lane/PREREG.md`; I did not open the lane folders). Recorded so a future audit does not count them as missing. | None; add one line "per-lane, not at root" to AGENTS.md. | 0.1 |

## Top 5 (ordered by value: what breaks money, truth of results, or the lab's rules first)
1. **DC05 (STATUS.md:16).** The owner-facing summary states a pre-registration (R548) that is not in the registry. A reader who trusts the status page is misled about what is frozen.
2. **DC06 and DC07 (best_edge_proved..., deepened_edges_master_proof...).** Titles and tiers say "Proved" and "Proof" with no registry verdict row for the sleeves. The rule in CLAUDE.md ("A status word ... follows only the observation the page names") is broken by the titles themselves. Fix the words before any reader acts on them.
3. **DC04 (STATUS.md:3).** The freshness header is false, so the two-week freshness rule the page itself sets cannot work.
4. **DC01 and DC02 (README.md:25, 122, 224).** The root README points to a "live" archive index and a structure audit that do not exist. The first thing a new reader sees is broken.
5. **DC03 (docs/methods/README.md:23-29).** Five dossiers are advertised and absent. CLAUDE.md rule 16 requires the dossier before a method's next test, so this breaks the lab's own method rule.

## Enhancements (things not broken but worth building), each with path evidence
- **E1. Status generator.** Generate `docs/STATUS.md` header and a "registry check" column from `registry/rounds.csv` (evidence: DC05, DC04). Effort 3 h.
- **E2. Link and claim linter in CI.** Extend `scripts/verify_citations.py` to fail on (a) broken relative links (9 today, after decoding), (b) "R\d+" in STATUS not present in registry, (c) "proved|proof|PROVEN" in `docs/reviews/*` without a registry verdict row (evidence: DC05-DC07). Effort 3 h.
- **E3. Proposed structure.**
  - `docs/STATUS.md`: the one status page, dated per section.
  - `docs/guides/CARTE.fr.md`: the one owner map (French).
  - `docs/guides/HANDOVER.md`: the one handoff page.
  - `docs/methods/`: one dossier per family, with `docs/methods/README.md` generated from the folder.
  - `docs/reviews/`: dated reviews only; add `docs/reviews/INDEX.md`.
  - `docs/archive/`: MAP.md, EDGE_MAP.md, EDGE_SCOREBOARD.md, DIRECTION.md, RESEARCH_HANDOFF.md, RESEARCH_FRONTIER.md, RESEARCH_COVERAGE_LEDGER.md, OLD_SESSION_EDGES.md, MEXC_EDGES.md, LEADS.md, with `docs/archive/INDEX.md` (this is the `ARCHIVE_INDEX` the README already names, DC01).
  - `docs/README.md`: the only index, under 60 lines.
- **E4. Concrete moves (each with a git mv, not delete):**
  1. `docs/archive/MAP.md`, `docs/EDGE_MAP.md` to `docs/archive/`, pointer in `docs/README.md` to `docs/guides/CARTE.fr.md`.
  2. `docs/archive/RESEARCH_HANDOFF.md` merged into `docs/guides/HANDOVER.md`, then archived.
  3. `docs/handover/` renamed to `docs/handover_ops/` (DC11).
  4. `docs/archive/GITHUB_SYNC_AND_CONFLICT_REPORT_20261208.md` linked from `docs/README.md` (DC10).
  5. `docs/LESSONS.md` split by month (DC14).
- **E5. Snapshot labelling.** Gemini-agent documents (`MASTER_REPO_CATALOG`, the three `*_20261207/08` reviews) get a header line "Status: candidate analysis, not registry-backed" until the registry row exists (DC06, DC07, DC09).
- **E6. Size budget.** Total docs is about 41,200 lines (excluding journals). Set a budget per page (e.g. 800 lines) enforced by the linter; LESSONS (1,728), DIRECTION (911), MAP (793), `docs/archive/LOOP_STATE.md` (644) breach it.
- **E7. Staleness.** Several living pages were last committed 2026-11-17 (MAP, EDGE_MAP, EDGE_SCOREBOARD, LEADS, RESEARCH_FRONTIER). Add a `last_reviewed:` field and let `lab_board.py` warn after 14 days, as STATUS itself asks.
