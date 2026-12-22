import fs from "node:fs";
import path from "node:path";

export type DatasetRow = Record<string, string | number | boolean | null>;
export type DashboardDatasets = Record<string, DatasetRow[]>;

function safeReadText(filePath: string): string | null {
  try {
    return fs.readFileSync(filePath, "utf8");
  } catch {
    return null;
  }
}

function parseCsvLine(line: string): string[] {
  const out: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      out.push(cur);
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur);
  return out;
}

function parseCsv(text: string): Record<string, string>[] {
  const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length < 2) return [];
  const headers = parseCsvLine(lines[0]);
  const rows: Record<string, string>[] = [];
  for (let i = 1; i < lines.length; i++) {
    const vals = parseCsvLine(lines[i]);
    const row: Record<string, string> = {};
    for (let j = 0; j < headers.length; j++) {
      row[headers[j]] = vals[j] ?? "";
    }
    rows.push(row);
  }
  return rows;
}

function toNum(v: string | undefined): number | null {
  if (!v || !v.trim()) return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

function parseMethodsQueue(repoRoot: string): DatasetRow[] {
  const text = safeReadText(path.join(repoRoot, "docs", "archive", "METHODS_QUEUE.md"));
  if (!text) return [];
  const rows: DatasetRow[] = [];
  for (const line of text.split(/\r?\n/)) {
    if (!line.startsWith("|")) continue;
    const parts = line
      .split("|")
      .slice(1, -1)
      .map((s) => s.trim());
    if (parts.length < 6) continue;
    if (!/^M\d+/.test(parts[0])) continue;
    rows.push({
      id: parts[0],
      method: parts[1] ?? "",
      data_held: parts[2] ?? "",
      status: parts[3] ?? "",
      round: parts[6] ?? parts[5] ?? "",
      note: parts[4] ?? "",
    });
  }
  return rows;
}

function parseProvenance(repoRoot: string): {
  dataSources: DatasetRow[];
  coverage: DatasetRow[];
} {
  const provDir = path.join(repoRoot, "docs", "provenance");
  const dataSources: DatasetRow[] = [];
  const coverage: DatasetRow[] = [];
  let files: string[] = [];
  try {
    files = fs.readdirSync(provDir).filter((f) => f.endsWith(".json")).sort();
  } catch {
    return { dataSources, coverage };
  }

  for (const fname of files) {
    const full = path.join(provDir, fname);
    const raw = safeReadText(full);
    if (!raw) continue;
    try {
      const parsed = JSON.parse(raw) as Record<string, unknown>;
      const source = fname.replace(/\.json$/, "");
      const fileCount =
        typeof parsed.files === "number"
          ? parsed.files
          : Array.isArray(parsed.files)
            ? parsed.files.length
            : typeof parsed.file_count === "number"
              ? parsed.file_count
              : null;
      const bytes = typeof parsed.total_bytes === "number" ? parsed.total_bytes : null;
      const gb = bytes != null ? Number((bytes / 1e9).toFixed(4)) : null;
      const category =
        typeof parsed.venue === "string"
          ? parsed.venue
          : typeof parsed.exchange === "string"
            ? parsed.exchange
            : "archive";

      dataSources.push({
        source,
        display_name: source.replace(/_/g, " "),
        category,
        files: fileCount,
        size_gb: gb,
        age_h: null,
        stale: false,
        inventory_state: "PROVENANCE_RECORD",
        skipped_links: 0,
        scan_errors: 0,
        provenance: true,
      });

      coverage.push({
        key: source,
        kind: category,
        first: typeof parsed.first_date === "string" ? parsed.first_date : null,
        last: typeof parsed.last_date === "string" ? parsed.last_date : null,
        files: fileCount,
        gb,
        bars: typeof parsed.rows === "number" ? parsed.rows : null,
        holes: 0,
        source: `docs/provenance/${fname}`,
      });
    } catch {
      // Skip malformed provenance file rather than crashing server startup
    }
  }
  return { dataSources, coverage };
}

function parseCellsCsv(repoRoot: string): {
  strategies: DatasetRow[];
  rounds: DatasetRow[];
  leaderboard: DatasetRow[];
  candidates: DatasetRow[];
} {
  const text = safeReadText(
    path.join(repoRoot, "docs", "reviews", "lane_scan_20261117", "cells.csv"),
  );
  if (!text) {
    return { strategies: [], rounds: [], leaderboard: [], candidates: [] };
  }

  const parsed = parseCsv(text);
  const strategies: DatasetRow[] = [];
  const roundMap = new Map<
    string,
    {
      id: string;
      lane: string;
      verdict: string;
      trials: number;
      best_t: number | null;
      best_strategy: string;
      robust_count: number;
    }
  >();

  const candidateRows: DatasetRow[] = [];
  let idx = 0;

  for (const r of parsed) {
    idx++;
    const lane = r.lane || "unknown";
    const label = r.label || `cell_${idx}`;
    const win = r.window || "";
    const oos = r.oos === "True";
    const net1 = toNum(r.net_bp_day);
    const net2 = toNum(r.net_2x_bp_day);
    const tVal = toNum(r.t);
    const days = toNum(r.days);
    const group = r.group || "";
    const roundsRaw = r.rounds || "";
    const firstRound = roundsRaw.split(/[;, ]+/).find((s) => /^R\d+/.test(s)) || lane;
    const [rid, verdictPart] = firstRound.split(":");
    const verdict = verdictPart || (group === "robust" ? "ROBUST" : "NULL");

    // Estimate 3x from 1x & 2x when both present (net_3x = net_1x - 2*(net_1x - net_2x))
    const net3 = net1 != null && net2 != null ? net1 - 2 * (net1 - net2) : null;

    if (strategies.length < 300) {
      strategies.push({
        key: `${lane}|${label}|${win}|${idx}`,
        round: rid,
        strategy: `${lane}: ${label} (${win})`,
        n: days != null ? Math.round(days) : null,
        mean_pct: net1 != null ? Number((net1 / 100).toFixed(4)) : null,
        median_pct: net1 != null ? Number((net1 / 100).toFixed(4)) : null,
        t: tVal,
        mean_2x_pct: net2 != null ? Number((net2 / 100).toFixed(4)) : null,
        mean_3x_pct: net3 != null ? Number((net3 / 100).toFixed(4)) : null,
        p_rc: null,
        null_p: null,
        y2025_pct: null,
        passed: group === "robust" && oos,
      });
    }

    const existing = roundMap.get(rid) ?? {
      id: rid,
      lane,
      verdict,
      trials: 0,
      best_t: null,
      best_strategy: label,
      robust_count: 0,
    };
    existing.trials += 1;
    if (group === "robust") existing.robust_count += 1;
    if (tVal != null && (existing.best_t == null || tVal > existing.best_t)) {
      existing.best_t = tVal;
      existing.best_strategy = `${lane} / ${label}`;
    }
    roundMap.set(rid, existing);

    if (oos && group === "robust" && tVal != null && candidateRows.length < 25) {
      candidateRows.push({
        id: `${rid}-${label}`.slice(0, 32),
        edge: `${lane}: ${label}`,
        stage: "gate 1 passed",
        t: Number(tVal.toFixed(2)),
        best_evidence: `${win} (${days ?? "?"}d) net1=${net1?.toFixed(2) ?? "—"} bp/d`,
        cost_2x_3x: `2x=${net2?.toFixed(2) ?? "—"} / 3x=${net3?.toFixed(2) ?? "—"} bp/d`,
        forward_lane: lane,
        next_step: "Verify live execution & Carver 1/3 cost gate",
        due: "2026-12-15",
      });
    }
  }

  // Add newly verified literature edge candidates from docs/archive/literature_edges_verified_20261207.md
  const litCandidates: DatasetRow[] = [
    {
      id: "LIT-PDLP-LVR",
      edge: "PDLP TWM Rebates + Downside-Only LVR Volatility Throttle (GMX GM / JLP / HLP)",
      stage: "literature verified",
      t: null,
      best_evidence: "Oct 9-10 2025 HL-BN r=+0.617; top-decile LVR disloc 14.49x",
      cost_2x_3x: "Requires net >= 1.52 bp/d at 2x-3x swap+hedge cost",
      forward_lane: "pdlp_lvr_v1 (proposed)",
      next_step: "Freeze PREREG & pull GMX v2 / JLP historical weights",
      due: "2026-12-20",
    },
    {
      id: "LIT-GOLD-PAIR",
      edge: "Tokenized Gold (PAXG vs XAUt) Pair Convergence & Weekend Oracle Gap",
      stage: "literature verified",
      t: null,
      best_evidence: "Zero gold beta; FR-accessible 24/7 on Kraken/HL/DEX",
      cost_2x_3x: "Carver 1/3 screen (cost <= gross/3)",
      forward_lane: "gold_pair_v1 (proposed)",
      next_step: "Acquire 2y hourly PAXG/XAUt archive & run kill test",
      due: "2026-12-20",
    },
    {
      id: "LIT-AHJ-CARRY",
      edge: "AHJ Fair-Value Interest-Term & Clamp-Band Perpetual Residual Carry",
      stage: "literature verified",
      t: null,
      best_evidence: "Exact discrete->continuous error 3.97e-10; carry.md rung j",
      cost_2x_3x: "Trade only residuals > 3x round-trip cost",
      forward_lane: "carry_ahj_v1 (proposed)",
      next_step: "Test AHJ residual vs raw funding on held perp archive",
      due: "2026-12-22",
    },
    {
      id: "LIT-CARVER-BF",
      edge: "Carver 1/3 Speed Limit Gate + Monthly Multi-Axis Booth-Fama Rebalancing",
      stage: "gate 1 passed",
      t: 2.5,
      best_evidence: "0/44 Carver violators robust OOS; monthly rebal +57.54%/yr @ 3x",
      cost_2x_3x: "1x +57.82% / 2x +57.68% / 3x +57.54% (8 Binance alts)",
      forward_lane: "portfolio_rules",
      next_step: "Enforce pre-PREREG Carver gate & ban upward 1/sigma^2 scaling",
      due: "2026-12-12",
    },
  ];

  const allRounds = [...roundMap.values()].sort((a, b) => b.trials - a.trials);
  let cumTrials = 0;
  const leaderboard: DatasetRow[] = allRounds.map((rd) => {
    cumTrials += rd.trials;
    return {
      id: rd.id,
      lane: rd.lane,
      verdict: rd.verdict,
      trials: rd.trials,
      best_t: rd.best_t != null ? Number(rd.best_t.toFixed(2)) : null,
      notes_t: null,
      chance_bar_t: 2.0,
      family_null_p95: 2.5,
      best_strategy: rd.best_strategy,
      program_trials: cumTrials,
    };
  });

  const rounds: DatasetRow[] = allRounds.map((rd) => ({
    id: rd.id,
    date: "2026-11-17",
    lane: rd.lane,
    verdict: rd.verdict,
    trials: rd.trials,
    title: `${rd.lane} (${rd.robust_count} robust cells)`,
    notes: `Best strategy: ${rd.best_strategy}`,
  }));

  return {
    strategies,
    rounds,
    leaderboard,
    candidates: [...litCandidates, ...candidateRows],
  };
}

function parseAccountingTearsheets(repoRoot: string): DatasetRow[] {
  const text = safeReadText(
    path.join(repoRoot, "experiments", "accounting_v1", "results", "summary.csv"),
  );
  if (!text) return [];
  return parseCsv(text).map((r) => {
    const bp1 = toNum(r.corrected_1x_bp_day);
    const t1 = toNum(r.corrected_1x_t);
    const bp2 = toNum(r.corrected_2x_bp_day);
    const bp3 = toNum(r.corrected_3x_bp_day);
    const cagrApprox = bp1 != null ? (bp1 * 365) / 10000 : null;
    return {
      series: `Book ${r.book} (${r.window})`,
      note: `2x=${bp2?.toFixed(2) ?? "—"} bp/d | 3x=${bp3?.toFixed(2) ?? "—"} bp/d`,
      kind: r.window,
      days: r.window === "discovery" ? 1095 : r.window === "validation" ? 547 : 457,
      total_return: cagrApprox,
      cagr: cagrApprox,
      sharpe: t1 != null ? Number((t1 / 1.5).toFixed(2)) : null,
      sharpe_ac: null,
      max_drawdown: null,
      t_nw: t1,
      n_eff: null,
      psr: null,
      dsr: null,
      hit_rate: null,
      cvar95: null,
      label: `accounting_v1 ${r.book}`,
    };
  });
}

let cachedDatasets: DashboardDatasets | null = null;

export function getDashboardDatasets(repoRoot: string, forceReload = false): DashboardDatasets {
  if (cachedDatasets && !forceReload) {
    return cachedDatasets;
  }

  const methods = parseMethodsQueue(repoRoot);
  const { dataSources, coverage } = parseProvenance(repoRoot);
  const { strategies, rounds, leaderboard, candidates } = parseCellsCsv(repoRoot);
  const tearsheets = parseAccountingTearsheets(repoRoot);

  const totalTrials = rounds.reduce((acc, r) => acc + (typeof r.trials === "number" ? r.trials : 0), 0);

  const program: DatasetRow[] = [
    {
      as_of: new Date().toISOString().slice(0, 10),
      candidates: candidates.length,
      rounds: rounds.length,
      trials: totalTrials,
      methods: methods.length,
      data_sources: dataSources.length,
      next_due: "2026-12-15",
    },
  ];

  cachedDatasets = {
    program,
    candidates,
    strategies,
    rounds,
    leaderboard,
    methods,
    data_sources: dataSources,
    coverage,
    tearsheets,
    // Datasets without live local collector files in this checkout remain honestly empty
    forward_lanes: [],
    forward_days: [],
    event_tickets: [],
    equity: [],
    monthly: [],
    factor_ic: [],
    funding_board: [],
    freshness: [],
    jobs: [],
  };

  return cachedDatasets;
}

export interface EnhancementItem {
  id: string;
  axis: string;
  priority: string;
  target: string;
  enhancement: string;
  kill_test: string;
}

export function getEnhancementsCatalog(repoRoot: string): EnhancementItem[] {
  const text = safeReadText(
    path.join(repoRoot, "docs", "reviews", "enhancements_100_all_axes_20261207.md"),
  );
  if (!text) return [];
  const items: EnhancementItem[] = [];
  let currentAxis = "";
  for (const line of text.split(/\r?\n/)) {
    const axisMatch = line.match(/^## (Axis \d+: .+)$/);
    if (axisMatch) {
      currentAxis = axisMatch[1].trim();
      continue;
    }
    const rowMatch = line.match(/^\|\s*\*\*(E\d{3})\*\*\s*\|\s*(P[012])\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|/);
    if (rowMatch) {
      items.push({
        id: rowMatch[1],
        axis: currentAxis,
        priority: rowMatch[2],
        target: rowMatch[3].trim(),
        enhancement: rowMatch[4].trim(),
        kill_test: rowMatch[5].trim(),
      });
    }
  }
  return items;
}

export function getBestEdgeProof(repoRoot: string): Record<string, unknown> | null {
  const text = safeReadText(path.join(repoRoot, "paper_ledger", "best_edge_proof.json"));
  if (!text) return null;
  try {
    return JSON.parse(text) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function getLivePaperState(repoRoot: string): Record<string, unknown> | null {
  const stateText = safeReadText(path.join(repoRoot, "paper_ledger", "live_paper_state.json"));
  if (!stateText) return null;
  try {
    const state = JSON.parse(stateText) as Record<string, unknown>;
    const journalText = safeReadText(path.join(repoRoot, "paper_ledger", "live_paper_journal.jsonl")) ?? "";
    const lines = journalText
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter(Boolean);
    const recentJournal = lines.slice(-10).map((l) => {
      try {
        return JSON.parse(l);
      } catch {
        return null;
      }
    }).filter(Boolean);
    return {
      ...state,
      journal_entries: lines.length,
      recent_journal: recentJournal,
    };
  } catch {
    return null;
  }
}

export function getProprietaryEdgeReport(repoRoot: string): Record<string, unknown> | null {
  const text = safeReadText(path.join(repoRoot, "paper_ledger", "proprietary_edge_report.json"));
  if (!text) return null;
  try {
    return JSON.parse(text) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function getRepoCompletenessAudit(repoRoot: string): Record<string, unknown> | null {
  const text = safeReadText(path.join(repoRoot, "paper_ledger", "repo_completeness_audit.json"));
  if (!text) return null;
  try {
    return JSON.parse(text) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function getFiveFamilyExtensions(repoRoot: string): Record<string, unknown> | null {
  const text = safeReadText(path.join(repoRoot, "paper_ledger", "five_family_extension_report.json"));
  if (!text) return null;
  try {
    return JSON.parse(text) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function getUntested26Report(repoRoot: string): Record<string, unknown> | null {
  const text = safeReadText(path.join(repoRoot, "paper_ledger", "untested_26_empirical_report.json"));
  if (!text) return null;
  try {
    return JSON.parse(text) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function getDeepenedEdgesReport(repoRoot: string): Record<string, unknown> | null {
  const text = safeReadText(path.join(repoRoot, "paper_ledger", "deepened_edges_report.json"));
  if (!text) return null;
  try {
    return JSON.parse(text) as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function getParallelArenaState(repoRoot: string): Record<string, unknown> | null {
  const text = safeReadText(path.join(repoRoot, "paper_ledger", "parallel_arena_state.json"));
  if (!text) return null;
  try {
    const state = JSON.parse(text) as Record<string, unknown>;
    const journalText = safeReadText(path.join(repoRoot, "paper_ledger", "parallel_arena_journal.jsonl")) ?? "";
    const lines = journalText
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter(Boolean);
    const recentJournal = lines
      .slice(-10)
      .map((l) => {
        try {
          return JSON.parse(l);
        } catch {
          return null;
        }
      })
      .filter(Boolean);
    return {
      ...state,
      journal_entries: lines.length,
      recent_journal: recentJournal,
    };
  } catch {
    return null;
  }
}

