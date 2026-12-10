# Gemini paper-trading and data-fetch audit, 2026-12-08

Scope: commits f61fafd80 and 8d539fca8 (author SaikiK12). Read-only review. No script was run, no journal, reserved or paper_ledger JSON content was opened, and no sealed-window figure is quoted.

## Scope and what I checked / did not check

Checked:
- Auth and order grep (`apiKey|api_key|secret|signature|hmac|/order|private|Authorization|X-MBX|ccxt|create_order|password|token`) over all listed files. Zero hits for keys, signing or order routes. The only hit is a URL at `scripts/live_paper_trader.py:274`, which is a public orderbook GET.
- All URLs, date ranges and write paths in the five Python scripts (grep plus line reads).
- `journal|reserved|rounds.csv|registry` grep over all listed files. No `reserved` access. No `experiments/*/journal` access. No round registration in any script.
- `live_paper_trader.py` read in full (lines 1-980).
- `fetch_untested_26_data.py` and `fetch_deepened_4venue_data.py` read in full.
- `prove_best_edge.py` read in the fetch section (296-350), the docstring, and the selection logic (500-630, 857-858).
- `server.ts` read at the bind, exec and route sections (lines 20-58, 123-233, 387-401).
- `package.json` read in full.
- `parallel_paper_arena.py`: grep and targeted lines (9, 39-40, 42-44, 385, 492, 885, 923-927, 1070-1072) only. NOT read in full.
- `paperArenaUi.ts`: lines 466-484 and grep only. `paperArenaLogic.ts`: grep only. `dashboardData.ts`: journal-reading lines 474-490 and 551-569 plus grep only. None read in full.
- `.gitignore` diff of f61fafd80: read in full.

Not checked:
- Contents of any paper_ledger file (coordinator rule). Sizes and line counts only.
- Full read of `parallel_paper_arena.py`, `paperArenaUi.ts`, `paperArenaLogic.ts`, `dashboardData.ts`.
- Whether `.gitignore` covers `.env`.
- Whether `scripts/proprietary_edge_lab.py`, `five_family_extension_lab.py` and `deepened_edges_lab.py` (imported by the tick) read journal or reserved paths. This is the next check, since a tick executes them.

### paper_ledger (tracked state)
- `git ls-files paper_ledger | wc -l` = 10 tracked files. `du -sh paper_ledger` = 636K.
- Sizes and line counts: `best_edge_proof.json` 16997 B / 607 lines; `deepened_edges_report.json` 28980 B / 1078; `five_family_extension_report.json` 109966 B / 3593; `live_paper_journal.jsonl` 4726 B / 8; `live_paper_state.json` 17566 B / 598; `parallel_arena_journal.jsonl` 3954 B / 3; `parallel_arena_state.json` 93352 B / 3012; `proprietary_edge_report.json` 169058 B / 5767; `repo_completeness_audit.json` 61413 B / 1515; `untested_26_empirical_report.json` 121580 B / 4328.
- Git-ignored cache files named by the fetchers (`untested_26_cache.json`, `deepened_4venue_cache.json`, `proof_data_cache.json`) are matched by `.gitignore:61` (`paper_ledger/*_cache.json`). They are not tracked.
- Whether any tracked file holds sealed-window values: NOT CHECKED (coordinator rule). The lead should check this with a script that reports dates only.

## Per-fetcher venue and date-range table (code lines only)

| Script | Venue | Range requested, end date | Sealed-window status |
|---|---|---|---|
| fetch_untested_26_data.py | Binance Futures funding (`fundingRate`) | 2024-01-01 to END_MS = 2026-12-08 12:00 UTC (line 55, used at 234 and 119-122) | BREACH: funding past 2026-11-18 |
| fetch_untested_26_data.py | Binance klines, positioning, OI | to 2026-12-08 12:00; positioning (line 154) has no end, so "latest" | Price and OI, not funding. Rule text covers funding only; positioning past 11-18 flagged for owner check |
| fetch_untested_26_data.py | Binance copy-trade bapi (line 177) | live "now" | not on sealed list |
| fetch_deepened_4venue_data.py | Hyperliquid funding (`fundingHistory`) | to END_MS = 2026-12-08 16:00 UTC (line 49, used at 109) | BREACH: funding past 2026-11-18 |
| fetch_deepened_4venue_data.py | Kraken funding (line 134, full history) | returns whole history; kept rows filtered to END_S = 2026-12-08 16:00 (line 142) | BREACH: funding past 2026-11-18 kept |
| fetch_deepened_4venue_data.py | Hyperliquid candles (line 92-95) | to END_MS | prices only |
| fetch_deepened_4venue_data.py | Lighter candles and funding (lines 174, 192-193) | to END_S | Lighter is not on the funding-sealed list; Lighter funding past 11-18 flagged for owner check. LLP vault rule does not cover it |
| fetch_deepened_4venue_data.py | dYdX funding (line 220) | from END_UTC backwards | dYdX not on sealed list |
| prove_best_edge.py | Hyperliquid funding (loop line 297-298, `if cur >= now_ms:`) | until now | BREACH when run |
| prove_best_edge.py | Kraken historical funding (line 325), cutoff `days + 5` only | until now | BREACH when run |
| prove_best_edge.py | Binance funding (line 344, `limit=600`, no endTime) | latest | BREACH when run |
| live_paper_trader.py | HL, KF and BN live funding per tick (lines 293, 304, 321) | live | Live forward paper. Rule text is literal; see GT-06 (NEEDS OWNER DECISION) |
| parallel_paper_arena.py | imports `live_paper_trader` (line 39), so inherits its live funding; Lighter live funding (line 385) | live | as above |

HLP and LLP vault data: no vault endpoint is called in any audited file. DefiLlama pool ids at `live_paper_trader.py:334-341` contain no HLP or LLP pool. Rule respected (SAFE). The `xyz` hits are only the domain `api.hyperliquid.xyz`, not xyz-dex data.

## Findings (table: id | sev | path:line | quote | problem | fix | hours)

| id | sev | path:line | quote | problem | fix | hours |
|---|---|---|---|---|---|---|
| GT-01 | critical | scripts/fetch_untested_26_data.py:55 | `END_MS = int(dt.datetime(2026, 12, 8, 12, 0` | Binance funding is fetched to 2026-12-08 (line 122 `endTime={end_ms}`). This breaches the sealed funding window after 2026-11-18 and writes the rows to a cache. | Cap funding at 2026-11-18 00:00 UTC, or drop funding after that date. Register a round before any use. Owner to decide whether the existing cache is quarantined. | 2 |
| GT-02 | critical | scripts/fetch_deepened_4venue_data.py:109 | `"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": END_MS` | Hyperliquid funding fetched to 2026-12-08 16:00 (END_MS at line 53). Sealed-window breach. | Same cap as GT-01 for HL. | 2 |
| GT-03 | critical | scripts/fetch_deepened_4venue_data.py:134 | `fr_resp = _http_json(f"https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol={kf_sym}")` | Kraken returns full history. The filter at line 142 (`if START_S <= ts_s < END_S:`) keeps post-2026-11-18 rows. Sealed-window breach. | Filter to the sealed cut-off, not END_S. Add an assert that no row is later than the cut-off. | 1.5 |
| GT-04 | critical | scripts/prove_best_edge.py:298 | `if cur >= now_ms:` | The Hyperliquid loop runs to now. Running the proof pulls sealed funding. | Cap at the sealed date. Refuse to run if the window reaches it. | 2 |
| GT-05 | critical | scripts/prove_best_edge.py:344 | `fapi.binance.com/fapi/v1/fundingRate?symbol={bn_symbol}&limit=600` | No endTime, so the call returns the latest funding. Sealed Binance breach. The Kraken call at line 325 is also unbounded above. | Bound both by the cut-off. | 2 |
| GT-06 | high | scripts/live_paper_trader.py:293 | `hl_raw = _http_json("https://api.hyperliquid.xyz/info", {"type": "metaAndAssetCtxs"})` | Live Hyperliquid, Kraken and Binance funding is journaled every tick. Literal reading of the sealed rule says no funding after 2026-11-18. Live forward paper may be the purpose of the window, so this is an owner decision, not a verdict. | Owner to rule. If live is allowed, write it into AGENTS.md; if not, switch the tick to non-sealed venues. | 1 (owner) |
| GT-07 | high | scripts/live_paper_trader.py:523 | `gains_apy = pools.get("gains_gUSDC", {}).get("apy", 10.5)` | When DefiLlama omits a pool, the tick silently accrues a hard-coded APY (10.5, 9.2, 7.6, 5.0, 5.5 at lines 523-525, 582-583, 703-713). The journal shows invented yield as live. | Fail the tick, or write `source_missing` into the state and exclude the sleeve from NAV. | 1.5 |
| GT-08 | high | scripts/live_paper_trader.py:331 | `"vol": 1e8}` | Binance volume is a placeholder. The liquidity gate at line 404 only checks HL and KF, so Binance passes with no real volume. | Fetch real Binance 24h quote volume, and apply the gate to all venues. | 1 |
| GT-09 | high | scripts/live_paper_trader.py:746 | `state["nav_1x_eur"] = round(cap0 + total_accrued + total_basis_pnl - 1.0 * entry_c1, 4)` | NAV charges entry cost only. Exit cost never enters NAV, so NAV overstates paper return. The 30-day amortized cost at line 753 is a separate, smaller figure. | Charge exit cost at each close, or deduct the round-trip cost in NAV. | 2 |
| GT-10 | high | scripts/live_paper_trader.py:229 | `unique_days = len(set(state.get("scored_utc_dates", [])))` | The gate docstring (line 224) says "on-time paper days". The code counts any calendar date with a tick, so a few sparse ticks can make a gate read eligible (line 246, verdict `ELIGIBLE_FOR_OWNER_CALIBRATION_STAKE`). | Count days with at least N ticks spaced within the tick interval. | 1.5 |
| GT-11 | high | server.ts:21 | `const HOST = "0.0.0.0";` | The server binds all interfaces. It has unauthenticated POST routes that spawn `python3` (lines 191-192, 220-221). Anyone on the network can start ticks and make live calls. | Bind 127.0.0.1 by default, or add a shared-secret header for the POST routes. | 1 |
| GT-12 | medium | server.ts:191 | `app.post("/api/paper-live/tick", (_req, res) => {` | No in-flight guard, unlike the arena route (`arenaTickInFlight`, line 220). Two concurrent ticks read the same state and append to the hash chain. The chain check at `scripts/live_paper_trader.py:457-469` reads then appends with no lock. | Add an in-flight flag and a file lock on both journals. | 1.5 |
| GT-13 | medium | scripts/live_paper_trader.py:457 | `if JOURNAL_PATH.exists():` | Read-then-append on the hash-chained journal with no lock. Two processes that read the same last line both append, so the file holds two entries that claim the same `prev_hash`. `verify_journal_chain` (line 936) then reports the chain broken, or the badge is stale. Same race as GT-12, from the Python side. | `fcntl.flock` around read and append. | 1 |
| GT-14 | high | scripts/prove_best_edge.py:3 | `Empirical Best-Edge Proof Engine (2026-12-07).` | AGENTS.md "Hard rules" item 1, "Register before measuring". No script among the audited files references `rounds.csv` or `registry` (grep: zero hits). The proof is run and written (lines 857-858) with no round id. | Register a round row before running. Add a `round_id` field to the report. | 1 |
| GT-15 | high | scripts/prove_best_edge.py:828 | `PROVEN CORE BEST EDGE: 50% House Vaults C + 50% Hedged SOL LST B` | "PROVEN" is applied to a backtest that uses DefiLlama pool APY (a quoted rate, not realized), fixed venue fees, and author-chosen parameters (lookback 14, switch threshold). Not registered (GT-14). | Rename to "BACKTEST CANDIDATE". Label the APY source and the parameter selection. | 0.5 |
| GT-16 | medium | scripts/live_paper_trader.py:849 | `v_marks["LT"] = v_marks.get("HL", v_marks.get("KF", 0.0))` | Lighter's mark is borrowed from HL or KF. The R526 price-agreement check at line 862 therefore tests the wrong price for LT. | Fetch the Lighter mark, or mark LT as `r526_ok = None`. | 1.5 |
| GT-17 | medium | scripts/live_paper_trader.py:818 | `"m031_calibrated": True,` | Hard-coded status claim. Not computed, and reported as fact in the journal and state. | Compute it from the calibration file, or remove. | 0.5 |
| GT-18 | medium | scripts/live_paper_trader.py:735 | `accrual_eur = p["capital_eur"] * (p["live_yield_apr_pct"] / 100.0) * elapsed_years` | The rate observed at the end of the tick is applied to the elapsed interval since the last tick. This is hindsight, not a realized rate. | Accrue with the rate stored at the start of the interval. | 1 |
| GT-19 | medium | scripts/live_paper_trader.py:126 | `if not bids or not asks:` | An empty or failed book falls back to a 50 bp cost with no flag (lines 127, 132). A venue outage silently changes cost. | Mark the leg `book_missing` and exclude the candidate. | 1 |
| GT-20 | medium | scripts/live_paper_trader.py:404 | `if hl[sym]["vol"] < 1_000_000 or kf[sym]["vol"] < 500_000:` | Volume gate ignores Binance (see GT-08). | Apply to all venues once GT-08 is real. | 0.5 |
| GT-21 | low | scripts/live_paper_trader.py:476 | `assert not REAL_ORDERS_ENABLED, "Safety invariant violated` | A constant `False` checked with assert. Stripped under `python -O`. The real protection is that no order code exists (verified by grep). | Keep the no-order invariant as a test, and state that it is a convention. | 0.5 |
| GT-22 | low | scripts/fetch_untested_26_data.py:177 | `url = "https://www.binance.com/bapi/futures/v1/friendly/future/copy-trade/home-page/query-list"` | Undocumented web endpoint, scraped by POST. Public, but terms and stability are unknown. | Note the terms check in the docstring, or drop M025. | 1 |
| GT-23 | low | scripts/fetch_deepened_4venue_data.py:71 | `"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0` | Browser user-agent spoofing. Use the lab's own identifier, as the untested fetcher does. | Use `QuantLabResearch/1.0`. | 0.25 |
| GT-24 | high | docs/reviews (commit f61fafd80, `docs/LESSONS.md \| 98 -`) and 8d539fca8 (`docs/OWNER_LEDGER.md \| 32 -`) | `docs/LESSONS.md \| 98 -` | Commits delete the lab's lessons and owner ledger. AGENTS.md rule 5 says "no deleted data". These are memory files the lab relies on after compression (CLAUDE.md, rule 15). | Restore both files from the parent commit, then re-apply only true duplicates. Owner to approve any removal. | 1 |

Notes on the ledger items: GT-06 is an owner decision, so it is not a violation until the owner rules. GT-01 through GT-05 are violations of the sealed-window rule as stated by the lead.

## Verdict per file

| file | verdict | lines |
|---|---|---|
| scripts/live_paper_trader.py | NEEDS FIX (no order code, no credentials: SAFE on rule 5; GT-06 owner decision) | 293, 331, 523, 746, 818, 849 |
| scripts/parallel_paper_arena.py | NEEDS FIX (partial read: inherits live funding via import at 39, and GT-07/08 patterns are the same) | 9, 39, 385, 885 |
| scripts/prove_best_edge.py | VIOLATES RULE (sealed funding pulled to now; no round registered) | 298, 325, 344, 3, 828 |
| scripts/fetch_untested_26_data.py | VIOLATES RULE (Binance funding to 2026-12-08) | 55, 122, 234 |
| scripts/fetch_deepened_4venue_data.py | VIOLATES RULE (HL and Kraken funding past the cut-off) | 109, 134, 142 |
| server.ts | NEEDS FIX (0.0.0.0 bind, unauthenticated spawn routes) | 21, 191, 220 |
| dashboard/lib/paperArenaUi.ts | NEEDS FIX (browser button POSTs an unauthenticated tick; read in part only) | 484 |
| dashboard/lib/paperArenaLogic.ts | SAFE (grep only: no writes, exec, fetch or secrets) | - |
| dashboard/lib/dashboardData.ts | SAFE for reads (journal parsing only; read in part) | 474, 551 |
| package.json | SAFE (express, tsx, typescript, types; no SDK with keys) | - |
| .gitignore (f61fafd80) | SAFE (node_modules, dist, caches ignored; `.env` not checked) | 57-63 |

## Top 5 (ordered by value: what breaks money, truth of results, or the lab's rules first)

1. **GT-11 (server bind).** Unauthenticated POST routes on 0.0.0.0 start live network calls and journal writes. The only protection is the network perimeter.
2. **GT-01, GT-02, GT-03, GT-04, GT-05 (sealed funding breaches).** Four fetch or proof paths pull funding past the cut-off for Binance, Hyperliquid and Kraken. Each one reads a sealed window and writes it to disk.
3. **GT-07 (silent invented yields).** When a source is missing, the paper NAV accrues a made-up APY. The truth of the paper record is compromised.
4. **GT-09 and GT-10 (NAV without exit cost; gate counts sparse days).** The NAV overstates return, and the gate can call a result "eligible" without on-time evidence.
5. **GT-14 and GT-15 (no round registered; "PROVEN" on a backtest).** The lab's rule 1 is not met, and the label overstates the evidence.

GT-24 (deleted memory files) is also high and is listed in the table. It is outside the listed files, so I rank it after the five above.

## Enhancements (things not broken but worth building)

- Put a single cut-off constant in one module (`SEALED_FUNDING_CUTOFF_UTC`) and import it in every fetcher, so a breach is one line to audit. Evidence: the three fetchers each hard-code their own END.
- Add a `scripts/check_sealed_windows.py` that greps the fetch URLs and their end parameters, and fails on any reach past the cut-off. Evidence: GT-01 to GT-05 were all missed by review.
- Give the live tick a file lock and in-flight guard shared with the arena (GT-12). Evidence: `server.ts:191` vs `server.ts:220`.
- Record each NAV step's inputs (yield source, mark source, book depth) in the journal, so a reviewer can see when a fallback fired. Evidence: GT-07, GT-16, GT-19.
- Add a `paper_ledger/` README that says which files are tracked and which are regenerable. Evidence: 10 tracked files, 636K, including live state that changes each tick.
- Split tracked state from regenerable caches (already partly done in `.gitignore:61`). Consider moving the journals out of git after the owner decides GT-24.
