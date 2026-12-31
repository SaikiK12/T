import { execFile } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import express from "express";
import {
  getBestEdgeProof,
  getDashboardDatasets,
  getDeepenedEdgesReport,
  getEnhancementsCatalog,
  getFiveFamilyExtensions,
  getLivePaperState,
  getParallelArenaState,
  getProprietaryEdgeReport,
  getRepoCompletenessAudit,
  getUntested26Report,
} from "./lib/dashboardData.js";
import { getPaperArenaClientScript, getPaperArenaStyles } from "./lib/paperArenaUi.js";

const REPO_ROOT = path.resolve(import.meta.dirname, "..");
const PORT = Number(process.env.PORT) || 3000;
// Local only unless HOST says otherwise: the POST routes below start the paper traders and have no auth. A hosted
// container (Cloud Run sets K_SERVICE) must listen on every interface, so it keeps 0.0.0.0 there.
const HOST = process.env.HOST || (process.env.K_SERVICE ? "0.0.0.0" : "127.0.0.1");
const ARENA_INTERVAL_MIN = Math.max(5, Number(process.env.PAPER_ARENA_INTERVAL_MIN) || 15);
let arenaTickInFlight = false;
let liveTickInFlight = false;
let lastSchedulerError: string | null = null;

function executeArenaTick(callback?: (err: Error | null, state: Record<string, unknown> | null) => void): void {
  if (arenaTickInFlight) {
    callback?.(null, getParallelArenaState(REPO_ROOT));
    return;
  }
  arenaTickInFlight = true;
  execFile(
    "python3",
    [path.join(REPO_ROOT, "scripts", "parallel_paper_arena.py"), "--tick"],
    { cwd: REPO_ROOT, timeout: 60000 },
    (err, _stdout, stderr) => {
      arenaTickInFlight = false;
      if (err) {
        lastSchedulerError = stderr || err.message;
        callback?.(new Error(lastSchedulerError), null);
        return;
      }
      lastSchedulerError = null;
      callback?.(null, getParallelArenaState(REPO_ROOT));
    },
  );
}

const app = express();
app.disable("x-powered-by");

// Serve pinned vendored D3 asset locally without external CDN calls
app.use(
  "/vendor",
  express.static(path.join(REPO_ROOT, "dashboard", "vendor"), {
    maxAge: "1d",
  }),
);

app.get("/api/health", (_req, res) => {
  const datasets = getDashboardDatasets(REPO_ROOT);
  const enhancements = getEnhancementsCatalog(REPO_ROOT);
  const proof = getBestEdgeProof(REPO_ROOT);
  const paper = getLivePaperState(REPO_ROOT);
  const prop = getProprietaryEdgeReport(REPO_ROOT);
  const audit = getRepoCompletenessAudit(REPO_ROOT);
  const ext = getFiveFamilyExtensions(REPO_ROOT);
  const u26 = getUntested26Report(REPO_ROOT);
  const deep = getDeepenedEdgesReport(REPO_ROOT);
  const arena = getParallelArenaState(REPO_ROOT);
  const arenaSummary = arena?.summary as Record<string, unknown> | undefined;
  const verdicts = prop?.verdicts as Record<string, Record<string, unknown>> | undefined;
  const crown = verdicts?.crown_jewel_proprietary_formula as Record<string, unknown> | undefined;
  const auditSummary = audit?.summary as Record<string, unknown> | undefined;
  const extBoard = Array.isArray(ext?.verdict_board)
    ? (ext.verdict_board as Array<Record<string, unknown>>)
    : [];
  const deepBoard = Array.isArray(deep?.verdict_board)
    ? (deep.verdict_board as Array<Record<string, unknown>>)
    : [];
  const deepLift = deep?.deepening_lift_summary as Record<string, unknown> | undefined;
  res.json({
    status: "ok",
    port: PORT,
    enhancements: enhancements.length,
    best_edge_eval_days: typeof proof?.eval_days === "number" ? proof.eval_days : 0,
    live_paper_ticks: typeof paper?.tick_count === "number" ? paper.tick_count : 0,
    proprietary_edge_trials: typeof prop?.total_trials_M === "number" ? prop.total_trials_M : 0,
    proprietary_crown_jewel: typeof crown?.id === "string" ? crown.id : null,
    audit_methods_total: typeof auditSummary?.methods_total === "number" ? auditSummary.methods_total : 0,
    audit_open_gaps: typeof auditSummary?.gaps_identified === "number" ? auditSummary.gaps_identified : 0,
    extension_cumulative_trials_M:
      typeof ext?.cumulative_trials_M === "number" ? ext.cumulative_trials_M : 0,
    extension_proven_count: extBoard.filter((r) => r.verdict === "PROVEN_OOS").length,
    untested_26_completed: typeof u26?.methods_tested_count === "number" ? u26.methods_tested_count : 0,
    untested_26_cumulative_trials_M:
      typeof u26?.cumulative_trials_M === "number" ? u26.cumulative_trials_M : 0,
    untested_26_verdicts: u26?.verdict_counts ?? null,
    deepened_cumulative_trials_M:
      typeof deep?.cumulative_trials_M === "number" ? deep.cumulative_trials_M : 0,
    deepened_crown_jewel:
      typeof deepLift?.crown_jewel_id === "string" ? deepLift.crown_jewel_id : null,
    deepened_master_portfolio:
      typeof deepLift?.master_portfolio_id === "string" ? deepLift.master_portfolio_id : null,
    deepened_proven_count: deepBoard.filter((r) => r.verdict === "PROVEN_OOS").length,
    deepened_m031_safe_cap_J:
      typeof deep?.m031_safe_leverage_cap_J === "number" ? deep.m031_safe_leverage_cap_J : null,
    parallel_arena_lanes:
      typeof arenaSummary?.lanes_total === "number" ? arenaSummary.lanes_total : 0,
    parallel_arena_ticks:
      typeof arena?.tick_count === "number" ? arena.tick_count : 0,
    parallel_arena_leader:
      typeof arenaSummary?.current_leader_id === "string" ? arenaSummary.current_leader_id : null,
    parallel_arena_scheduler_interval_min: ARENA_INTERVAL_MIN,
    parallel_arena_last_error: lastSchedulerError,
    real_orders_enabled: false,
    datasets: Object.fromEntries(
      Object.entries(datasets).map(([k, v]) => [k, v.length]),
    ),
  });
});

app.get("/api/enhancements", (_req, res) => {
  const items = getEnhancementsCatalog(REPO_ROOT);
  res.json({ total: items.length, items });
});

app.get("/api/best-edge", (_req, res) => {
  const proof = getBestEdgeProof(REPO_ROOT);
  if (!proof) {
    res.status(404).json({ error: "best_edge_proof_not_found" });
    return;
  }
  res.json(proof);
});

app.get("/api/proprietary-edge", (_req, res) => {
  const report = getProprietaryEdgeReport(REPO_ROOT);
  if (!report) {
    res.status(404).json({ error: "proprietary_edge_report_not_found" });
    return;
  }
  res.json(report);
});

app.get("/api/repo-audit", (_req, res) => {
  const audit = getRepoCompletenessAudit(REPO_ROOT);
  if (!audit) {
    res.status(404).json({ error: "repo_completeness_audit_not_found" });
    return;
  }
  res.json(audit);
});

app.get("/api/research-extensions", (_req, res) => {
  const ext = getFiveFamilyExtensions(REPO_ROOT);
  if (!ext) {
    res.status(404).json({ error: "five_family_extension_report_not_found" });
    return;
  }
  res.json(ext);
});

app.get("/api/untested-26", (_req, res) => {
  const report = getUntested26Report(REPO_ROOT);
  if (!report) {
    res.status(404).json({ error: "untested_26_empirical_report_not_found" });
    return;
  }
  res.json(report);
});

app.get("/api/deepened-edges", (_req, res) => {
  const report = getDeepenedEdgesReport(REPO_ROOT);
  if (!report) {
    res.status(404).json({ error: "deepened_edges_report_not_found" });
    return;
  }
  res.json(report);
});

app.get("/api/paper-live", (_req, res) => {
  const state = getLivePaperState(REPO_ROOT);
  if (!state) {
    res.status(404).json({ error: "live_paper_state_not_found" });
    return;
  }
  res.json(state);
});

app.post("/api/paper-live/tick", (_req, res) => {
  if (liveTickInFlight) {
    res.status(409).json({ error: "paper_tick_in_flight" });
    return;
  }
  liveTickInFlight = true;
  execFile(
    "python3",
    [path.join(REPO_ROOT, "scripts", "live_paper_trader.py"), "--tick"],
    { cwd: REPO_ROOT, timeout: 60000 },
    (err, _stdout, stderr) => {
      liveTickInFlight = false;
      if (err) {
        res.status(500).json({ error: "paper_tick_failed", detail: stderr || err.message });
        return;
      }
      const state = getLivePaperState(REPO_ROOT);
      res.json(state ?? { status: "ok" });
    },
  );
});

app.get("/api/paper-arena", (_req, res) => {
  const state = getParallelArenaState(REPO_ROOT);
  if (!state) {
    res.status(404).json({ error: "parallel_arena_state_not_found" });
    return;
  }
  res.json({
    ...state,
    scheduler_interval_min: ARENA_INTERVAL_MIN,
    tick_in_flight: arenaTickInFlight,
  });
});

app.post("/api/paper-arena/tick", (_req, res) => {
  executeArenaTick((err, state) => {
    if (err) {
      res.status(500).json({ error: "parallel_arena_tick_failed", detail: err.message });
      return;
    }
    res.json({
      ...(state ?? { status: "ok" }),
      scheduler_interval_min: ARENA_INTERVAL_MIN,
      tick_in_flight: arenaTickInFlight,
    });
  });
});

app.get("/api/datasets", (req, res) => {
  const reload = req.query.reload === "1";
  res.json(getDashboardDatasets(REPO_ROOT, reload));
});

app.get("/api/datasets/:id", (req, res) => {
  const id = req.params.id;
  const datasets = getDashboardDatasets(REPO_ROOT);
  if (!Object.prototype.hasOwnProperty.call(datasets, id)) {
    res.status(404).json({ error: "dataset_not_found", id });
    return;
  }
  res.json(datasets[id]);
});

function buildDashboardPage(): string {
  const fragmentPath = path.join(REPO_ROOT, "dashboard", "index.html");
  const fragment = fs.readFileSync(fragmentPath, "utf8");

  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Quant Lab Control Room</title>
  <meta name="description" content="Repository-backed control room for the quant research registry, registered experiments, provenance records, and verified literature edges." />
  <meta property="og:title" content="Quant Lab Control Room" />
  <meta property="og:description" content="Repository-backed control room for the quant research registry, registered experiments, provenance records, and verified literature edges." />
  <style>
    :root {
      --font-anthropic-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif;
      --font-anthropic-serif: Georgia, "Iowan Old Style", "Times New Roman", serif;
      --color-bg: #f8f7f4;
      --color-panel: #ffffff;
      --color-fg: #18181b;
      --color-fg-muted: #52525b;
      --color-border-line: #e4e4e7;
      --color-ok: #0b887c;
      --color-warn: #a95f0b;
      --color-bad: #b91c1c;
      --cds-border: #d4d4d8;
      --cds-surface-popover: #ffffff;
      --cds-text-secondary: #52525b;
      --cds-shadow-popover: 0 8px 24px rgba(0, 0, 0, 0.08);
      --cds-chart-axis: #a1a1aa;
      --cds-chart-grid: #ececef;
      --cds-chart-muted: #9ca3af;
      --cds-chart-reference: #71717a;
      --cds-dur-slow: 220ms;
      --cds-font-size-title: 1.65rem;
      --cds-font-size-heading: 1.05rem;
      --cds-font-size-body: 0.925rem;
      --cds-font-size-caption: 0.8rem;
      --cds-font-weight-medium: 500;
      --cds-gap-xs: 0.35rem;
      --cds-gap-sm: 0.65rem;
      --cds-gap-md: 1rem;
      --cds-pad-xs: 0.35rem;
      --cds-pad-sm: 0.6rem;
      --cds-pad-md: 0.95rem;
      --cds-pad-lg: 1.2rem;
      --cds-radius: 8px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 1.5rem clamp(1rem, 3vw, 2.5rem) 3rem;
      background: var(--color-bg);
      color: var(--color-fg);
      font-family: var(--font-anthropic-sans);
      line-height: 1.45;
    }
    .qx { max-width: 1360px; margin: 0 auto; }
    ${getPaperArenaStyles()}
  </style>
  <script src="/vendor/d3.v7.9.0.min.js"></script>
  <script>
    (() => {
      const raw = new Map();
      const calcs = new Map();
      const cache = new Map();
      const listeners = new Set();

      const notify = () => {
        for (const fn of listeners) {
          try { fn(); } catch (err) { console.error("Dashboard render error:", err); }
        }
      };

      const evaluate = (id, visiting = new Set()) => {
        if (raw.has(id)) return raw.get(id);
        if (cache.has(id)) return cache.get(id);
        if (!calcs.has(id)) return { status: "loading" };
        if (visiting.has(id)) return { status: "error", error: "dependency_cycle" };
        const next = new Set(visiting);
        next.add(id);
        const calc = calcs.get(id);
        const inputs = calc.inputs.map((dep) => evaluate(dep, next));
        let state;
        if (inputs.some((x) => x.status === "error" || x.status === "missing")) {
          state = { status: "error", error: "dependency_failed" };
        } else if (inputs.some((x) => x.status === "loading")) {
          state = { status: "loading" };
        } else {
          try {
            state = { status: "ok", data: calc.fn(...inputs.map((x) => x.data)) };
          } catch (err) {
            state = { status: "error", error: String(err) };
          }
        }
        cache.set(id, state);
        return state;
      };

      window.dash = Object.freeze({
        colors: Object.freeze(["#2864ba", "#0b887c", "#a95f0b", "#8054ad", "#b44f6b", "#56737e"]),
        calc(id, spec) {
          calcs.set(id, spec);
          cache.clear();
        },
        data: (id) => evaluate(id),
        onData(fn) {
          listeners.add(fn);
          queueMicrotask(() => { if (listeners.has(fn)) notify(); });
          return () => listeners.delete(fn);
        },
      });

      fetch("/api/datasets", { cache: "no-store" })
        .then((res) => {
          if (!res.ok) throw new Error("HTTP " + res.status);
          return res.json();
        })
        .then((payload) => {
          for (const [id, rows] of Object.entries(payload)) {
            raw.set(id, { status: "ok", data: Array.isArray(rows) ? rows : [] });
          }
          cache.clear();
          notify();
        })
        .catch((err) => {
          console.error("Failed to load datasets:", err);
        });
    })();
  </script>
</head>
<body>
${fragment}
${getPaperArenaClientScript(true)}
</body>
</html>`;
}

app.get("/", (_req, res) => {
  res.type("html").send(buildDashboardPage());
});

app.get("/arena", (_req, res) => {
  res.type("html").send(buildDashboardPage());
});

app.listen(PORT, HOST, () => {
  console.log(`Quant Lab Control Room running on http://${HOST}:${PORT}`);
  // Continuous non-overlapping background paper arena scheduler (PAPER ONLY — real_orders_enabled = false)
  setInterval(() => {
    executeArenaTick();
  }, ARENA_INTERVAL_MIN * 60 * 1000).unref();
});
