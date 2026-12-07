import fs from "node:fs";
import path from "node:path";
import express from "express";
import { getDashboardDatasets } from "./lib/dashboardData.js";

const REPO_ROOT = process.cwd();
const PORT = Number(process.env.PORT) || 3000;
const HOST = "0.0.0.0";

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
  res.json({
    status: "ok",
    port: PORT,
    datasets: Object.fromEntries(
      Object.entries(datasets).map(([k, v]) => [k, v.length]),
    ),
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
</body>
</html>`;
}

app.get("/", (_req, res) => {
  res.type("html").send(buildDashboardPage());
});

app.listen(PORT, HOST, () => {
  console.log(`Quant Lab Control Room running on http://${HOST}:${PORT}`);
});
