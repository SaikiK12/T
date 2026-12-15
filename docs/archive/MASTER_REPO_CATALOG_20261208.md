# Master Repository Catalog, Completeness Audit & Open Gap Tracker (2026-12-08)

> **Generated UTC:** `2026-12-08T13:12:52.204078+00:00` | **Mode:** Strictly Non-Destructive (zero edits to frozen `PREREG.md` / `FINDINGS.md` / `AGENTS.md` / legacy docs).

## 1. Executive Completeness Scorecard

| Domain | Path | Files | Size (KB) | Grade | Summary |
|---|---|---:|---:|---|---|
| **Core Research Documentation** | `docs` | 363 | 8574.9 | `PARTIAL_NEEDS_INDEX` | 363 docs/reviews/manifests; rich institutional memory but fragmented across 215+ review notes and dated snapshots. |
| **Methods Queue & Open Questions** | `docs/archive/METHODS_QUEUE.md` | 0 | 0.0 | `PARTIAL_ACTIVE_FRONTIER` | 169 methods (49 TESTED, 24 PARTIAL, 26 UNTESTED, 59 BLOCKED); 48 open questions tracked. |
| **Data Provenance Manifests** | `docs/provenance` | 64 | 4054.5 | `UNMATERIALIZED_ARCHIVE` | 64 manifests declaring 7064.25 MB; 0 materialized locally in this snapshot. |
| **GitHub Automation Workflows** | `.github/workflows` | 32 | 123.0 | `STALE_BROKEN_LEGACY_REFS` | 32 workflows total; 29 reference legacy scripts or module:lab absent from this checkout. |
| **Materialized Experiment Lanes** | `experiments` | 590 | 1864.6 | `DONE_FROZEN` | 2 materialized frozen lanes (accounting_v1, adlstress_v1), both with PREREG.md + sha256 + FINDINGS.md. |
| **Rust Simulation Engine** | `engine` | 11 | 121.4 | `PARTIAL_LIBRARY_READY` | 7 Rust modules (2757 LOC) + 1 spec. |
| **Python Research & Live Paper Scripts** | `scripts` | 11 | 551.7 | `ACTIVE_EXTENDING` | 11 active Python pipelines covering literature verification, 100 enhancements, best edge proof, proprietary lab, and live paper trading. |
| **Paper Ledger & Cached Evidence** | `paper_ledger` | 14 | 47790.9 | `ACTIVE_VERIFIED` | 14 JSON/JSONL artifacts including SHA-256 hash-chained append-only live paper journal. |
| **Control Room API & Data Layer** | `lib` | 1 | 16.3 | `ACTIVE_EXTENDING` | TypeScript Express server (port 3000) + dashboardData reader serving registry datasets, enhancements, best-edge, proprietary-edge, and live paper endpoints. |
| **Automated Unit & Integrity Tests** | `tests` | 8 | 41.4 | `DONE_PASSING` | 8 unittest modules validating math, accounting, safety invariants, and empirical artifacts. |

## 2. Quantitative Inventory Snapshot

- **Methods Queue (`docs/archive/METHODS_QUEUE.md`):** `169` total rows — `BLOCKED: 59`, `N/A: 11`, `PARTIAL: 24`, `TESTED: 49`, `UNTESTED: 26`
- **Open Frontier (`UNTESTED` + `PARTIAL`):** `50` methods; **Blocked:** `59` methods.
- **Automation Workflows (`.github/workflows/`):** `32` total (`3` clean, `29` referencing legacy scripts/modules not materialized in this snapshot).
- **Provenance Manifests (`docs/provenance/`):** `64` manifests declaring `7064.25 MB` (`0` materialized locally; `64` unmaterialized in snapshot).
- **Materialized Experiment Lanes (`experiments/`):** `2` lanes (`accounting_v1`, `adlstress_v1`), all frozen with `PREREG.md` + `PREREG.sha256` + `FINDINGS.md`.
- **Open Questions (`docs/reviews/open_questions.md`):** `48` tracked rows.

## 3. Methods Queue Breakdown Across the Five Research Families

| Research Family | Total Methods | Open (`UNTESTED`/`PARTIAL`) | Blocked |
|---|---:|---:|---:|
| `F0_General_Micro_Other` | 85 | 26 | 30 |
| `F1_CrossVenue_Carry` | 28 | 6 | 12 |
| `F2_Options_VRP_VolSurface` | 21 | 8 | 5 |
| `F3_Calendar_Session_Clock` | 12 | 5 | 3 |
| `F4_Vaults_LST_ForcedFlow` | 5 | 0 | 4 |
| `F5_Regime_Portfolio_Overlay` | 18 | 5 | 5 |

## 4. Prioritized Gap & Extension Backlog (`P0 / P1 / P2`)

| ID | Priority | Category | Verified Gap | Execution Action |
|---|---|---|---|---|
| **GAP-01** | `P0` | Family 1 — Cross-Venue EEA Carry | Unlevered 2-venue EEA Phi^{PERSIST-FBC} (+0.61 bp/d, d=1) sits below 1.52 bp/d venue hurdle and lacks maker fill-probability model + squeeze jump cap (Reading Chain Steps 2-3). | Extend Phi^{PERSIST-FBC} across Lighter (0% fee) x Hyperliquid x Kraken EEA x dYdX + Deribit perp; fit Guéant-Lehalle maker cost model and Brunnermeier-Pedersen squeeze cap. |
| **GAP-02** | `P0` | Family 5 — Unified Multi-Sleeve Allocator | Reading Chain inputs (E_maker, s_oos, J_squeeze, rho_stress) remain uncalibrated together; no unified multi-sleeve allocator runs in live_paper_trader.py. | Implement Garleanu-Pedersen friction-aware multi-sleeve optimizer + Thorp fractional Kelly shrinkage s=t^2/(t^2+1) + stress correlation + CDaR drawdown brake. |
| **GAP-03** | `P0` | Family 2 — Options VRP & 2026 Break | O3b/O7 daily straddle VRP inverted in 2026 (+14.6 bp BTC Sat vs -47.8 bp in 2022-25); DVOL vs realized vol conditional on skew/term structure untested across 2024-2026. | Fetch Deribit Public API v2 DVOL (BTC & ETH) + live option surface; audit pre- vs post-May 29, 2026 VRP regime break and test conditional VRP & DVOL crash filter. |
| **GAP-04** | `P1` | Family 3 — Calendar & Session Clock (CME 24/7 Break) | CME launched 24/7 crypto futures/options on 2026-05-29, invalidating legacy weekend-gap assumptions; Asia-close / US-open (9:30 ET) / 8h funding-clock edges not split-tested across that boundary. | Fetch 3-year hourly BTC/ETH/SOL candles; run pre- vs post-2026-05-29 event study across weekend gaps, Asia/EU/US session clocks, 8h funding pre-drift, and month-end flows. |
| **GAP-05** | `P1` | Family 4 — Thinner LST Pegs & Pendle Boros | Curve stETH/ETH is CLOSED-NULL post-Shapella, but lst_queue_check_20261201 explicitly left thinner/gated LSTs (WBETH/ETH, BNSOL/SOL) and Pendle Boros fixed-rate funding hedges open. | Fetch multi-year hourly WBETH/ETH & BNSOL/SOL klines + live Pendle PT/YT fixed rates; test mean-reversion/redemption-hurdle carry and Boros rate-lock economics (zero touch on sealed R446/R447 HLP/LLP windows). |
| **GAP-06** | `P1` | Repo Organization — Broken Workflow & Archive Drift | 29/32 workflows reference absent legacy scripts; 64/64 provenance archives are unmaterialized in this workspace snapshot. | Maintain non-destructive audit ledger flagging every legacy reference; rely exclusively on verified scripts/ + cached paper_ledger/ + live REST APIs. |
| **GAP-07** | `P2` | Methods Queue Reconciliation | 50 open (UNTESTED/PARTIAL) and 59 BLOCKED methods in docs/archive/METHODS_QUEUE.md lack linkage to 2026 proprietary & 5-family proofs. | Reconcile all 169 methods by family in MASTER_REPO_CATALOG_20261208.md and expose via GET /api/repo-audit. |

## 5. Automation Workflow Drift Audit

Workflows referencing legacy scripts or `module:lab` not materialized in this snapshot (documented non-destructively so operators never mistake stale cron definitions for active live jobs):

| Workflow | Status | Missing Targets |
|---|---|---|
| `checks.yml` | `MISSING_LEGACY_TARGET` | `catalog.py`, `module:lab` |
| `claude-asiaclose-c.yml` | `MISSING_LEGACY_TARGET` | `run_asiaclose_c.py` |
| `claude-book-costs-recorder.yml` | `MISSING_LEGACY_TARGET` | `record_book_costs.py`, `record_digest.py` |
| `claude-carry-paper.yml` | `MISSING_LEGACY_TARGET` | `forward_paperacct.py`, `forward_passive_kraken.py`, `forward_xbook.py`, `forward_xfund.py`, `forward_xfund5.py`, `forward_xfund_bfx.py`, `forward_xfund_bg.py`, `forward_xfund_dhl.py`, `forward_xfund_eea.py`, `forward_xfund_eea3.py`, `forward_xfund_kc.py`, `forward_xfund_lt.py`, `prefetch_carry_data.py` |
| `claude-cboe-recorder.yml` | `MISSING_LEGACY_TARGET` | `record_cboe_chain.py` |
| `claude-clock.yml` | `OK` | — |
| `claude-cuho-recorder.yml` | `MISSING_LEGACY_TARGET` | `record_cuho.py` |
| `claude-flow-paper.yml` | `MISSING_LEGACY_TARGET` | `forward_carry.py`, `forward_delayed.py`, `forward_mexc.py`, `forward_mexc_sq.py`, `forward_seq.py`, `forward_tick.py`, `forward_vt.py`, `run_flow_hl.py`, `run_flow_hlstock.py`, `run_jlphedge.py`, `run_paced_mexc.py` |
| `claude-futroll-recorder.yml` | `MISSING_LEGACY_TARGET` | `record_futroll.py` |
| `claude-futroll.yml` | `MISSING_LEGACY_TARGET` | `run_futroll.py` |
| `claude-gatefill.yml` | `MISSING_LEGACY_TARGET` | `forward_gatefill.py` |
| `claude-hip3carry.yml` | `MISSING_LEGACY_TARGET` | `run_hip3carry.py` |
| `claude-hlvaults-recorder.yml` | `MISSING_LEGACY_TARGET` | `record_hl_vaults.py` |
| `claude-ltwknd-tick.yml` | `MISSING_LEGACY_TARGET` | `run_ltwknd_fwd.py` |
| `claude-ltwknd.yml` | `MISSING_LEGACY_TARGET` | `run_ltwknd_fwd.py` |
| `claude-oilwknd.yml` | `MISSING_LEGACY_TARGET` | `run_oilwknd.py` |
| `claude-okx-recorder.yml` | `MISSING_LEGACY_TARGET` | `record_dex_vaults.py`, `record_hl_daily.py`, `record_hl_spot.py`, `record_lit_hedge.py`, `record_okx_xperp.py` |
| `claude-tltcarry.yml` | `MISSING_LEGACY_TARGET` | `run_tltcarry.py` |
| `claude-usopen-dex.yml` | `MISSING_LEGACY_TARGET` | `run_usopen_dex.py` |
| `claude-usopen.yml` | `MISSING_LEGACY_TARGET` | `forward_usopen.py` |
| `claude-venue-probe.yml` | `OK` | — |
| `claude-xperp-reads.yml` | `MISSING_LEGACY_TARGET` | `run_dexvault.py`, `run_flow_hl_mc.py`, `run_flow_hlstock_mc.py`, `run_hlpinv.py`, `run_hlspot_carry.py`, `run_hlspot_pm.py`, `run_invcost.py`, `run_llpinv.py`, `run_llpstake.py`, `run_xperp_carry.py`, `run_xperp_hl.py`, `run_xperp_stock_carry.py` |
| `claude-xvroll.yml` | `MISSING_LEGACY_TARGET` | `run_xvroll.py` |
| `claude-xyz-books.yml` | `MISSING_LEGACY_TARGET` | `record_hlp_positions.py`, `record_lighter_costs.py`, `record_llp_positions.py`, `record_variational.py`, `record_xyz_books.py` |
| `claude-xyzbal.yml` | `MISSING_LEGACY_TARGET` | `run_xyzbal_fwd.py` |
| `claude-xyzwknd-tick.yml` | `MISSING_LEGACY_TARGET` | `run_xyzwknd_fwd.py` |
| `claude-xyzwknd.yml` | `MISSING_LEGACY_TARGET` | `run_xyzwknd_fwd.py` |
| `free-ai-agent.yml` | `OK` | — |
| `quant-paper-priority.yml` | `MISSING_LEGACY_TARGET` | `quant_runtime_v2.py` |
| `quant-participant-runtime.yml` | `MISSING_LEGACY_TARGET` | `quant_runtime_v3.py` |
| `quant-quote-runtime.yml` | `MISSING_LEGACY_TARGET` | `quant_runtime_v4.py` |
| `quant-runtime.yml` | `MISSING_LEGACY_TARGET` | `quant_runtime.py` |

## 6. Frozen Materialized Lanes & Hard Safety Invariants

- **Frozen Lanes Preserved Untouched:** `experiments/accounting_v1`, `experiments/adlstress_v1`.
- **Sealed Windows Preserved Untouched:** R446/R447 HLP & LLP forward windows after `2026-11-10` remain strictly excluded.
- **Execution Posture:** `REAL_ORDERS_ENABLED = False` across every live paper script and API endpoint.
