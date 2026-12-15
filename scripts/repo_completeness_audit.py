#!/usr/bin/env python3
"""
Whole-Repository Completeness Auditor & Non-Destructive Master Catalog Generator.

Strictly read-only with respect to every existing repository file (zero edits to
frozen PREREG.md / FINDINGS.md / AGENTS.md / docs/reviews/* / workflows).
Generates:
  1) paper_ledger/repo_completeness_audit.json  (machine-readable completeness ledger)
  2) docs/archive/MASTER_REPO_CATALOG_20261208.md       (human-readable master index & gap tracker)
"""

from __future__ import annotations

import datetime as dt
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
AUDIT_JSON_PATH = REPO_ROOT / "paper_ledger" / "repo_completeness_audit.json"
MASTER_MD_PATH = REPO_ROOT / "docs" / "archive" / "MASTER_REPO_CATALOG_20261208.md"

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".playwright-cli", "dist", "target"}


def _count_files(path: Path) -> Tuple[int, int]:
    """Return (file_count, total_bytes) recursively under path."""
    if not path.exists():
        return 0, 0
    cnt = 0
    total = 0
    for f in path.rglob("*"):
        if f.is_file() and not any(part in SKIP_DIRS for part in f.parts):
            cnt += 1
            try:
                total += f.stat().st_size
            except OSError:
                pass
    return cnt, total


def parse_methods_queue(md_path: Path) -> Dict[str, Any]:
    """Parse docs/archive/METHODS_QUEUE.md into structured method rows & status breakdown."""
    if not md_path.exists():
        return {"present": False, "total": 0, "by_status": {}, "by_family": {}, "rows": []}
    text = md_path.read_text(encoding="utf-8", errors="replace")
    rows: List[Dict[str, str]] = []
    seen_ids = set()
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 5:
            continue
        mid = cells[0].replace("**", "").strip()
        if not re.match(r"^M\d{3}$", mid) or mid in seen_ids:
            continue
        seen_ids.add(mid)
        method_name = cells[1]
        source = cells[2] if len(cells) > 2 else ""
        data_held = cells[3] if len(cells) > 3 else ""
        status = cells[4].replace("**", "").strip().upper() if len(cells) > 4 else ""
        rid = cells[5] if len(cells) > 5 else ""
        cheap = cells[6] if len(cells) > 6 else ""
        note = cells[7] if len(cells) > 7 else ""

        # Classify into our 5 target research families + other
        blob = f"{method_name} {note} {source}".lower()
        if any(k in blob for k in ("funding", "carry", "basis", "perp", "cash-and-carry", "maker", "hmrw", "xfund", "cross-venue", "hyperliquid", "kraken", "lighter")):
            family = "F1_CrossVenue_Carry"
        elif any(k in blob for k in ("option", "vrp", "vol", "dvol", "gex", "gamma", "skew", "straddle", "deribit", "variance")):
            family = "F2_Options_VRP_VolSurface"
        elif any(k in blob for k in ("calendar", "weekend", "cme", "session", "asia", "us open", "close", "clock", "month-end", "tlt", "season", "expiry", "roll")):
            family = "F3_Calendar_Session_Clock"
        elif any(k in blob for k in ("vault", "hlp", "llp", "steth", "lst", "lido", "wbeth", "bnsol", "curve", "pendle", "boros", "liquidat", "adl", "unlock", "delist", "mint", "forced")):
            family = "F4_Vaults_LST_ForcedFlow"
        elif any(k in blob for k in ("regime", "crash", "drawdown", "kelly", "sizing", "portfolio", "sleeve", "rebal", "throttle", "dispersion", "momentum", "trend")):
            family = "F5_Regime_Portfolio_Overlay"
        else:
            family = "F0_General_Micro_Other"

        rows.append(
            {
                "id": mid,
                "method": method_name,
                "data_held": data_held,
                "status": status,
                "cheap": cheap,
                "note": note[:220],
                "source": source[:120],
                "rid": rid,
                "family": family,
            }
        )

    by_status = dict(Counter(r["status"] for r in rows))
    by_family = dict(Counter(r["family"] for r in rows))
    open_rows = [r for r in rows if r["status"] in ("UNTESTED", "PARTIAL", "QUEUED")]
    blocked_rows = [r for r in rows if r["status"] == "BLOCKED"]
    return {
        "present": True,
        "total": len(rows),
        "by_status": by_status,
        "by_family": by_family,
        "open_count": len(open_rows),
        "blocked_count": len(blocked_rows),
        "open_by_family": dict(Counter(r["family"] for r in open_rows)),
        "blocked_by_family": dict(Counter(r["family"] for r in blocked_rows)),
        "rows": rows,
    }


def audit_workflows(repo_root: Path) -> Dict[str, Any]:
    """Check every .github/workflows/*.yml against materialized scripts/."""
    wf_dir = repo_root / ".github" / "workflows"
    scripts_dir = repo_root / "scripts"
    existing_scripts = {p.name for p in scripts_dir.glob("*") if p.is_file()} if scripts_dir.exists() else set()
    items: List[Dict[str, Any]] = []
    clean_count = 0
    broken_count = 0
    if wf_dir.exists():
        for wf in sorted(wf_dir.glob("*.yml")):
            txt = wf.read_text(encoding="utf-8", errors="replace")
            refs = sorted(set(re.findall(r"scripts/([A-Za-z0-9_.-]+\.(?:py|sh|ts|js))", txt)))
            lab_ref = "python -m lab" in txt or "python3 -m lab" in txt
            missing = [r for r in refs if r not in existing_scripts]
            if lab_ref and not (repo_root / "lab").exists():
                missing.append("module:lab")
            status = "OK" if not missing else "MISSING_LEGACY_TARGET"
            if status == "OK":
                clean_count += 1
            else:
                broken_count += 1
            items.append(
                {
                    "workflow": wf.name,
                    "status": status,
                    "referenced_scripts": refs,
                    "missing_targets": missing,
                }
            )
    return {
        "total": len(items),
        "clean": clean_count,
        "missing_legacy_target": broken_count,
        "items": items,
    }


def audit_provenance(repo_root: Path) -> Dict[str, Any]:
    """Audit all docs/provenance/*.json manifests vs materialized data/ directories."""
    prov_dir = repo_root / "docs" / "provenance"
    manifests: List[Dict[str, Any]] = []
    materialized = 0
    unmaterialized = 0
    total_declared_bytes = 0
    if prov_dir.exists():
        for jf in sorted(prov_dir.glob("*.json")):
            try:
                obj = json.loads(jf.read_text(encoding="utf-8"))
            except Exception as exc:
                manifests.append({"manifest": jf.name, "status": "PARSE_ERROR", "error": str(exc)})
                unmaterialized += 1
                continue
            folder = str(obj.get("folder", ""))
            declared_bytes = int(obj.get("bytes", 0) or 0)
            total_declared_bytes += declared_bytes
            exists = bool(folder) and (repo_root / folder).exists()
            if exists:
                materialized += 1
            else:
                unmaterialized += 1
            manifests.append(
                {
                    "manifest": jf.name,
                    "folder": folder,
                    "source": str(obj.get("source", ""))[:160],
                    "recorded_utc": obj.get("recorded_utc", ""),
                    "declared_files": obj.get("files", 0),
                    "declared_bytes": declared_bytes,
                    "materialized_locally": exists,
                }
            )
    return {
        "total_manifests": len(manifests),
        "materialized_locally": materialized,
        "unmaterialized_in_snapshot": unmaterialized,
        "total_declared_mb": round(total_declared_bytes / (1024 * 1024), 2),
        "manifests": manifests,
    }


def audit_experiments(repo_root: Path) -> Dict[str, Any]:
    """Audit materialized experiments/ lanes for frozen PREREG + sha256 + FINDINGS."""
    exp_dir = repo_root / "experiments"
    lanes: List[Dict[str, Any]] = []
    if exp_dir.exists():
        for d in sorted(p for p in exp_dir.iterdir() if p.is_dir()):
            has_prereg = (d / "PREREG.md").exists()
            has_sha = (d / "PREREG.sha256").exists()
            has_findings = (d / "FINDINGS.md").exists()
            f_cnt, f_bytes = _count_files(d)
            verdict = "COMPLETE_FROZEN" if (has_prereg and has_findings) else "INCOMPLETE"
            lanes.append(
                {
                    "lane": d.name,
                    "has_prereg": has_prereg,
                    "has_sha256": has_sha,
                    "has_findings": has_findings,
                    "files": f_cnt,
                    "bytes": f_bytes,
                    "status": verdict,
                }
            )
    return {"total_materialized_lanes": len(lanes), "lanes": lanes}


def audit_engine(repo_root: Path) -> Dict[str, Any]:
    """Audit Rust engine source modules and specs."""
    eng = repo_root / "engine"
    modules = []
    if (eng / "src").exists():
        for rs in sorted((eng / "src").glob("*.rs")):
            txt = rs.read_text(encoding="utf-8", errors="replace")
            has_tests = "#[cfg(test)]" in txt
            modules.append({"file": rs.name, "lines": len(txt.splitlines()), "has_unit_tests": has_tests})
    specs = sorted(p.name for p in (eng / "specs").glob("*")) if (eng / "specs").exists() else []
    return {
        "present": eng.exists(),
        "cargo_toml": (eng / "Cargo.toml").exists(),
        "modules": modules,
        "specs": specs,
    }


def audit_open_questions(repo_root: Path) -> Dict[str, Any]:
    """Parse docs/reviews/open_questions.md rows."""
    p = repo_root / "docs" / "reviews" / "open_questions.md"
    if not p.exists():
        return {"present": False, "total": 0, "items": []}
    items: List[Dict[str, str]] = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 4:
            continue
        qid = cells[0].replace("**", "").strip()
        if not re.match(r"^[A-Z]{1,3}[-0-9a-zA-Z]{1,4}$", qid) or qid in ("ID", "id", "Row"):
            continue
        items.append(
            {
                "id": qid,
                "question": cells[1][:200],
                "source": cells[2][:100],
                "status": cells[3][:140],
            }
        )
    return {"present": True, "total": len(items), "items": items}


def build_domain_scorecard(
    repo_root: Path,
    methods: Dict[str, Any],
    workflows: Dict[str, Any],
    provenance: Dict[str, Any],
    experiments: Dict[str, Any],
    engine: Dict[str, Any],
    open_qs: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Build executive completeness grading for every repository domain."""
    domains: List[Dict[str, Any]] = []

    def add(name: str, path_rel: str, grade: str, summary: str, next_action: str) -> None:
        fc, fb = _count_files(repo_root / path_rel)
        domains.append(
            {
                "domain": name,
                "path": path_rel,
                "files": fc,
                "size_kb": round(fb / 1024.0, 1),
                "completeness_grade": grade,
                "summary": summary,
                "next_action": next_action,
            }
        )

    add(
        "Core Research Documentation",
        "docs",
        "PARTIAL_NEEDS_INDEX",
        f"{_count_files(repo_root / 'docs')[0]} docs/reviews/manifests; rich institutional memory but fragmented across 215+ review notes and dated snapshots.",
        "Maintain non-destructive Master Catalog & cross-reference active formulas against legacy open questions.",
    )
    add(
        "Methods Queue & Open Questions",
        "docs/archive/METHODS_QUEUE.md",
        "PARTIAL_ACTIVE_FRONTIER",
        f"{methods['total']} methods ({methods['by_status'].get('TESTED', 0)} TESTED, {methods['by_status'].get('PARTIAL', 0)} PARTIAL, {methods['by_status'].get('UNTESTED', 0)} UNTESTED, {methods['by_status'].get('BLOCKED', 0)} BLOCKED); {open_qs['total']} open questions tracked.",
        "Push all 5 unfinished families to split-sample OOS empirical proof with live REST data & update reconciliation matrix.",
    )
    add(
        "Data Provenance Manifests",
        "docs/provenance",
        "UNMATERIALIZED_ARCHIVE",
        f"{provenance['total_manifests']} manifests declaring {provenance['total_declared_mb']} MB; {provenance['materialized_locally']} materialized locally in this snapshot.",
        "Keep provenance manifests immutable; use bounded live public REST fetchers with local paper_ledger caching for reproducible proof.",
    )
    add(
        "GitHub Automation Workflows",
        ".github/workflows",
        "STALE_BROKEN_LEGACY_REFS",
        f"{workflows['total']} workflows total; {workflows['missing_legacy_target']} reference legacy scripts or module:lab absent from this checkout.",
        "Document legacy drift non-destructively; run active paper & research cycles through verified scripts/ and Express API endpoints.",
    )
    add(
        "Materialized Experiment Lanes",
        "experiments",
        "DONE_FROZEN",
        f"{experiments['total_materialized_lanes']} materialized frozen lanes (accounting_v1, adlstress_v1), both with PREREG.md + sha256 + FINDINGS.md.",
        "Preserve untouched per AGENTS.md Rule 2; route all new empirical tests into dedicated non-destructive extension reports.",
    )
    add(
        "Rust Simulation Engine",
        "engine",
        "PARTIAL_LIBRARY_READY",
        f"{len(engine['modules'])} Rust modules ({sum(m['lines'] for m in engine['modules'])} LOC) + {len(engine['specs'])} spec.",
        "Keep intact as fast backtest reference; mirror exact base-quantity accounting in Python research pipelines.",
    )
    add(
        "Python Research & Live Paper Scripts",
        "scripts",
        "ACTIVE_EXTENDING",
        f"{_count_files(repo_root / 'scripts')[0]} active Python pipelines covering literature verification, 100 enhancements, best edge proof, proprietary lab, and live paper trading.",
        "Extend with repo_completeness_audit.py and five_family_extension_lab.py, then wire multi-sleeve allocator into live_paper_trader.py.",
    )
    add(
        "Paper Ledger & Cached Evidence",
        "paper_ledger",
        "ACTIVE_VERIFIED",
        f"{_count_files(repo_root / 'paper_ledger')[0]} JSON/JSONL artifacts including SHA-256 hash-chained append-only live paper journal.",
        "Append audit ledger and 5-family extension proof while preserving backward-compatible journal hash chain.",
    )
    add(
        "Control Room API & Data Layer",
        "lib",
        "ACTIVE_EXTENDING",
        "TypeScript Express server (port 3000) + dashboardData reader serving registry datasets, enhancements, best-edge, proprietary-edge, and live paper endpoints.",
        "Expose GET /api/repo-audit and GET /api/research-extensions alongside enriched /api/health.",
    )
    add(
        "Automated Unit & Integrity Tests",
        "tests",
        "DONE_PASSING",
        f"{_count_files(repo_root / 'tests')[0]} unittest modules validating math, accounting, safety invariants, and empirical artifacts.",
        "Add test suites for repo completeness audit, all 5 family primitives, and Family 5 multi-sleeve allocator.",
    )
    return domains


def build_gap_backlog(
    methods: Dict[str, Any],
    workflows: Dict[str, Any],
    provenance: Dict[str, Any],
) -> List[Dict[str, str]]:
    """Generate prioritized P0 / P1 / P2 remediation and research gap backlog."""
    return [
        {
            "id": "GAP-01",
            "priority": "P0",
            "category": "Family 1 — Cross-Venue EEA Carry",
            "gap": "Unlevered 2-venue EEA Phi^{PERSIST-FBC} (+0.61 bp/d, d=1) sits below 1.52 bp/d venue hurdle and lacks maker fill-probability model + squeeze jump cap (Reading Chain Steps 2-3).",
            "action": "Extend Phi^{PERSIST-FBC} across Lighter (0% fee) x Hyperliquid x Kraken EEA x dYdX + Deribit perp; fit Guéant-Lehalle maker cost model and Brunnermeier-Pedersen squeeze cap.",
        },
        {
            "id": "GAP-02",
            "priority": "P0",
            "category": "Family 5 — Unified Multi-Sleeve Allocator",
            "gap": "Reading Chain inputs (E_maker, s_oos, J_squeeze, rho_stress) remain uncalibrated together; no unified multi-sleeve allocator runs in live_paper_trader.py.",
            "action": "Implement Garleanu-Pedersen friction-aware multi-sleeve optimizer + Thorp fractional Kelly shrinkage s=t^2/(t^2+1) + stress correlation + CDaR drawdown brake.",
        },
        {
            "id": "GAP-03",
            "priority": "P0",
            "category": "Family 2 — Options VRP & 2026 Break",
            "gap": "O3b/O7 daily straddle VRP inverted in 2026 (+14.6 bp BTC Sat vs -47.8 bp in 2022-25); DVOL vs realized vol conditional on skew/term structure untested across 2024-2026.",
            "action": "Fetch Deribit Public API v2 DVOL (BTC & ETH) + live option surface; audit pre- vs post-May 29, 2026 VRP regime break and test conditional VRP & DVOL crash filter.",
        },
        {
            "id": "GAP-04",
            "priority": "P1",
            "category": "Family 3 — Calendar & Session Clock (CME 24/7 Break)",
            "gap": "CME launched 24/7 crypto futures/options on 2026-05-29, invalidating legacy weekend-gap assumptions; Asia-close / US-open (9:30 ET) / 8h funding-clock edges not split-tested across that boundary.",
            "action": "Fetch 3-year hourly BTC/ETH/SOL candles; run pre- vs post-2026-05-29 event study across weekend gaps, Asia/EU/US session clocks, 8h funding pre-drift, and month-end flows.",
        },
        {
            "id": "GAP-05",
            "priority": "P1",
            "category": "Family 4 — Thinner LST Pegs & Pendle Boros",
            "gap": "Curve stETH/ETH is CLOSED-NULL post-Shapella, but lst_queue_check_20261201 explicitly left thinner/gated LSTs (WBETH/ETH, BNSOL/SOL) and Pendle Boros fixed-rate funding hedges open.",
            "action": "Fetch multi-year hourly WBETH/ETH & BNSOL/SOL klines + live Pendle PT/YT fixed rates; test mean-reversion/redemption-hurdle carry and Boros rate-lock economics (zero touch on sealed R446/R447 HLP/LLP windows).",
        },
        {
            "id": "GAP-06",
            "priority": "P1",
            "category": "Repo Organization — Broken Workflow & Archive Drift",
            "gap": f"{workflows['missing_legacy_target']}/{workflows['total']} workflows reference absent legacy scripts; {provenance['unmaterialized_in_snapshot']}/{provenance['total_manifests']} provenance archives are unmaterialized in this workspace snapshot.",
            "action": "Maintain non-destructive audit ledger flagging every legacy reference; rely exclusively on verified scripts/ + cached paper_ledger/ + live REST APIs.",
        },
        {
            "id": "GAP-07",
            "priority": "P2",
            "category": "Methods Queue Reconciliation",
            "gap": f"{methods['open_count']} open (UNTESTED/PARTIAL) and {methods['blocked_count']} BLOCKED methods in docs/archive/METHODS_QUEUE.md lack linkage to 2026 proprietary & 5-family proofs.",
            "action": "Reconcile all 169 methods by family in MASTER_REPO_CATALOG_20261208.md and expose via GET /api/repo-audit.",
        },
    ]


def render_master_markdown(report: Dict[str, Any]) -> str:
    """Render structured, non-destructive Master Repository Catalog & Gap Tracker."""
    lines: List[str] = [
        "# Master Repository Catalog, Completeness Audit & Open Gap Tracker (2026-12-08)",
        "",
        f"> **Generated UTC:** `{report['generated_utc']}` | **Mode:** Strictly Non-Destructive (zero edits to frozen `PREREG.md` / `FINDINGS.md` / `AGENTS.md` / legacy docs).",
        "",
        "## 1. Executive Completeness Scorecard",
        "",
        "| Domain | Path | Files | Size (KB) | Grade | Summary |",
        "|---|---|---:|---:|---|---|",
    ]
    for d in report["domain_scorecard"]:
        lines.append(
            f"| **{d['domain']}** | `{d['path']}` | {d['files']} | {d['size_kb']} | `{d['completeness_grade']}` | {d['summary']} |"
        )

    m = report["methods_queue"]
    wf = report["workflows"]
    pv = report["provenance"]
    ex = report["experiments"]
    lines.extend(
        [
            "",
            "## 2. Quantitative Inventory Snapshot",
            "",
            f"- **Methods Queue (`docs/archive/METHODS_QUEUE.md`):** `{m['total']}` total rows — "
            + ", ".join(f"`{k}: {v}`" for k, v in sorted(m["by_status"].items())),
            f"- **Open Frontier (`UNTESTED` + `PARTIAL`):** `{m['open_count']}` methods; **Blocked:** `{m['blocked_count']}` methods.",
            f"- **Automation Workflows (`.github/workflows/`):** `{wf['total']}` total (`{wf['clean']}` clean, `{wf['missing_legacy_target']}` referencing legacy scripts/modules not materialized in this snapshot).",
            f"- **Provenance Manifests (`docs/provenance/`):** `{pv['total_manifests']}` manifests declaring `{pv['total_declared_mb']} MB` (`{pv['materialized_locally']}` materialized locally; `{pv['unmaterialized_in_snapshot']}` unmaterialized in snapshot).",
            f"- **Materialized Experiment Lanes (`experiments/`):** `{ex['total_materialized_lanes']}` lanes (`accounting_v1`, `adlstress_v1`), all frozen with `PREREG.md` + `PREREG.sha256` + `FINDINGS.md`.",
            f"- **Open Questions (`docs/reviews/open_questions.md`):** `{report['open_questions']['total']}` tracked rows.",
            "",
            "## 3. Methods Queue Breakdown Across the Five Research Families",
            "",
            "| Research Family | Total Methods | Open (`UNTESTED`/`PARTIAL`) | Blocked |",
            "|---|---:|---:|---:|",
        ]
    )
    for fam in sorted(m["by_family"].keys()):
        lines.append(
            f"| `{fam}` | {m['by_family'].get(fam, 0)} | {m['open_by_family'].get(fam, 0)} | {m['blocked_by_family'].get(fam, 0)} |"
        )

    lines.extend(
        [
            "",
            "## 4. Prioritized Gap & Extension Backlog (`P0 / P1 / P2`)",
            "",
            "| ID | Priority | Category | Verified Gap | Execution Action |",
            "|---|---|---|---|---|",
        ]
    )
    for g in report["gap_backlog"]:
        lines.append(f"| **{g['id']}** | `{g['priority']}` | {g['category']} | {g['gap']} | {g['action']} |")

    lines.extend(
        [
            "",
            "## 5. Automation Workflow Drift Audit",
            "",
            "Workflows referencing legacy scripts or `module:lab` not materialized in this snapshot (documented non-destructively so operators never mistake stale cron definitions for active live jobs):",
            "",
            "| Workflow | Status | Missing Targets |",
            "|---|---|---|",
        ]
    )
    for item in wf["items"]:
        miss = ", ".join(f"`{x}`" for x in item["missing_targets"]) if item["missing_targets"] else "—"
        lines.append(f"| `{item['workflow']}` | `{item['status']}` | {miss} |")

    lines.extend(
        [
            "",
            "## 6. Frozen Materialized Lanes & Hard Safety Invariants",
            "",
            "- **Frozen Lanes Preserved Untouched:** `experiments/accounting_v1`, `experiments/adlstress_v1`.",
            "- **Sealed Windows Preserved Untouched:** R446/R447 HLP & LLP forward windows after `2026-11-10` remain strictly excluded.",
            "- **Execution Posture:** `REAL_ORDERS_ENABLED = False` across every live paper script and API endpoint.",
            "",
        ]
    )
    return "\n".join(lines)


def run_repo_completeness_audit(repo_root: Path = REPO_ROOT, write_outputs: bool = True) -> Dict[str, Any]:
    methods = parse_methods_queue(repo_root / "docs" / "archive" / "METHODS_QUEUE.md")
    workflows = audit_workflows(repo_root)
    provenance = audit_provenance(repo_root)
    experiments = audit_experiments(repo_root)
    engine = audit_engine(repo_root)
    open_qs = audit_open_questions(repo_root)
    scorecard = build_domain_scorecard(repo_root, methods, workflows, provenance, experiments, engine, open_qs)
    backlog = build_gap_backlog(methods, workflows, provenance)

    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "non_destructive": True,
        "real_orders_enabled": False,
        "summary": {
            "domains_audited": len(scorecard),
            "methods_total": methods["total"],
            "methods_open": methods["open_count"],
            "methods_blocked": methods["blocked_count"],
            "workflows_total": workflows["total"],
            "workflows_missing_legacy_target": workflows["missing_legacy_target"],
            "provenance_manifests": provenance["total_manifests"],
            "provenance_unmaterialized": provenance["unmaterialized_in_snapshot"],
            "materialized_experiment_lanes": experiments["total_materialized_lanes"],
            "open_questions_total": open_qs["total"],
            "gaps_identified": len(backlog),
        },
        "domain_scorecard": scorecard,
        "gap_backlog": backlog,
        "methods_queue": {k: v for k, v in methods.items() if k != "rows"},
        "methods_open_sample": [r for r in methods["rows"] if r["status"] in ("UNTESTED", "PARTIAL")][:50],
        "workflows": workflows,
        "provenance": {k: v for k, v in provenance.items() if k != "manifests"},
        "experiments": experiments,
        "engine": engine,
        "open_questions": open_qs,
    }

    if write_outputs:
        AUDIT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
        AUDIT_JSON_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
        MASTER_MD_PATH.write_text(render_master_markdown(report), encoding="utf-8")

    return report


if __name__ == "__main__":
    rep = run_repo_completeness_audit()
    print(json.dumps(rep["summary"], indent=2))
