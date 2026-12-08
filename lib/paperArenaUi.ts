/**
 * Modular, conflict-free UI injection for the Parallel 12-Lane Live Paper Trading Arena.
 * Rendered natively inside Quant Lab Control Room without modifying upstream dashboard/index.html.
 * Uses strict DOM node creation (textContent only — zero untrusted HTML injection).
 */

export function getPaperArenaStyles(): string {
  return `
    .qx-tabs { gap: 0.15rem; }
    .qx-tab { padding: 0.5rem 0.68rem; font-size: 0.86rem; }
    .arena-wrap { display: flex; flex-direction: column; gap: 1rem; }
    .arena-banner {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.9rem;
      background: var(--color-panel); border: 1px solid var(--color-border-line);
      border-radius: var(--cds-radius); padding: 0.9rem 1.15rem;
    }
    .arena-banner-main { flex: 1 1 28rem; min-width: 0; }
    .arena-banner-title { font-family: var(--font-anthropic-serif); font-size: 1.2rem; margin: 0; font-weight: 400; }
    .arena-banner-sub { font-size: 0.82rem; color: var(--color-fg-muted); margin: 0.2rem 0 0; }
    .arena-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; flex-shrink: 0; }
    .arena-btn {
      font: inherit; font-size: 0.84rem; font-weight: 500;
      padding: 0.52rem 1rem; border-radius: var(--cds-radius); cursor: pointer;
      border: 1px solid #18181b; background: #18181b; color: #ffffff;
      transition: opacity 150ms ease, background-color 150ms ease;
    }
    .arena-btn:hover:not(:disabled) { background: #27272a; }
    .arena-btn:disabled { opacity: 0.55; cursor: wait; }
    .arena-btn-ghost {
      font: inherit; font-size: 0.78rem; padding: 0.28rem 0.6rem; border-radius: 6px;
      border: 1px solid var(--color-border-line); background: var(--color-bg); color: var(--color-fg);
      cursor: pointer;
    }
    .arena-btn-ghost:hover { border-color: #71717a; background: #ffffff; }
    .arena-btn-ghost[aria-expanded="true"] { border-color: #18181b; background: #18181b; color: #ffffff; }
    .arena-kpis {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 12.5rem), 1fr));
      gap: 0.85rem;
    }
    .arena-kpi {
      background: var(--color-panel); border: 1px solid var(--color-border-line);
      border-radius: var(--cds-radius); padding: 0.85rem 1rem; min-width: 0; overflow: hidden;
    }
    .arena-kpi .k-lab { font-size: 0.74rem; color: var(--color-fg-muted); text-transform: uppercase; letter-spacing: 0.03em; }
    .arena-kpi .k-val {
      font-family: var(--font-anthropic-serif); font-size: 1.32rem; line-height: 1.22;
      font-variant-numeric: tabular-nums; margin: 0.28rem 0 0.18rem; color: var(--color-fg);
      overflow-wrap: anywhere;
    }
    .arena-kpi .k-sub { font-size: 0.78rem; color: var(--color-fg-muted); }
    .arena-pos { color: var(--color-ok); font-weight: 500; }
    .arena-neg { color: var(--color-bad); font-weight: 500; }
    .arena-warn { color: var(--color-warn); font-weight: 500; }
    .arena-rank { font-weight: 600; font-variant-numeric: tabular-nums; }
    .arena-cat {
      font-size: 0.74rem; color: var(--color-fg-muted); text-transform: uppercase; letter-spacing: 0.03em;
    }
    .arena-detail {
      background: var(--color-panel); border: 1px solid #18181b;
      border-radius: var(--cds-radius); padding: 1rem 1.15rem;
    }
    .arena-detail-head {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 0.5rem;
      border-bottom: 1px solid var(--color-border-line); padding-bottom: 0.6rem; margin-bottom: 0.75rem;
    }
    .arena-detail-grid {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 11rem), 1fr));
      gap: 0.65rem; margin-bottom: 0.85rem;
    }
    .arena-stat-box {
      background: var(--color-bg); border: 1px solid var(--color-border-line);
      border-radius: 6px; padding: 0.55rem 0.7rem;
    }
    .arena-stat-box .s-lab { font-size: 0.74rem; color: var(--color-fg-muted); }
    .arena-stat-box .s-val { font-size: 0.95rem; font-weight: 600; font-variant-numeric: tabular-nums; margin-top: 0.15rem; }
    .arena-status-line { font-size: 0.8rem; color: var(--color-fg-muted); }
    .arena-table-wrap { overflow-x: auto; }
    .arena-split { display: grid; grid-template-columns: 1fr; gap: 1rem; }
  `;
}

export function getPaperArenaClientScript(defaultToArena = true): string {
  return `
  <script>
  (() => {
    const DEFAULT_TO_ARENA = ${defaultToArena ? "true" : "false"};
    let arenaData = null;
    let selectedLaneId = null;
    let currentCategory = "all";
    let currentSort = "rank";
    let currentSearch = "";
    let isTicking = false;

    const el = (tag, cls, text) => {
      const node = document.createElement(tag);
      if (cls) node.className = cls;
      if (text !== undefined && text !== null) node.textContent = String(text);
      return node;
    };

    const fmtSigned = (n, digits = 2, suffix = "") => {
      if (typeof n !== "number" || !Number.isFinite(n)) return "—";
      const s = n >= 0 ? "+" : "";
      return s + n.toFixed(digits) + suffix;
    };

    const fmtEur = (n) => {
      if (typeof n !== "number" || !Number.isFinite(n)) return "—";
      return "€" + n.toFixed(2);
    };

    const categoryLabel = (cat) => {
      switch (cat) {
        case "proven_core": return "Proven Core";
        case "deepened_carry": return "Deepened Carry";
        case "defi_vaults": return "DeFi / Vaults";
        case "benchmark": return "Benchmark";
        default: return cat || "Other";
      }
    };

    const filterAndSort = (lanes) => {
      const q = currentSearch.trim().toLowerCase();
      const filtered = lanes.filter((lane) => {
        if (currentCategory !== "all" && lane.category !== currentCategory) return false;
        if (q) {
          const hay = (lane.id + " " + lane.name + " " + lane.description).toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });
      filtered.sort((a, b) => {
        if (currentSort === "net_2x") return (b.live_run_rate?.net_2x_bp_day ?? 0) - (a.live_run_rate?.net_2x_bp_day ?? 0);
        if (currentSort === "dsr") return (b.historical_dsr_m92 ?? -1) - (a.historical_dsr_m92 ?? -1);
        if (currentSort === "mdd") return (a.historical_mdd_pct ?? 999) - (b.historical_mdd_pct ?? 999);
        return (a.rank ?? 999) - (b.rank ?? 999);
      });
      return filtered;
    };

    const renderLaneDetail = (container) => {
      container.textContent = "";
      if (!arenaData || !selectedLaneId) return;
      const lane = (arenaData.leaderboard || []).find((l) => l.id === selectedLaneId);
      if (!lane) return;

      const box = el("div", "arena-detail");
      box.setAttribute("data-testid", "arena-lane-detail");

      const head = el("div", "arena-detail-head");
      const titleWrap = el("div");
      const h3 = el("h3", "", "#" + lane.rank + " " + lane.name + " (" + lane.id + ")");
      h3.style.margin = "0";
      h3.style.fontSize = "1rem";
      titleWrap.appendChild(h3);
      titleWrap.appendChild(el("p", "arena-banner-sub", lane.description));
      head.appendChild(titleWrap);

      const closeBtn = el("button", "arena-btn-ghost", "Close details");
      closeBtn.type = "button";
      closeBtn.addEventListener("click", () => {
        selectedLaneId = null;
        renderArena();
      });
      head.appendChild(closeBtn);
      box.appendChild(head);

      const grid = el("div", "arena-detail-grid");
      const stats = [
        ["NAV 1x / 2x / 3x", fmtEur(lane.nav_1x_eur) + " / " + fmtEur(lane.nav_2x_eur) + " / " + fmtEur(lane.nav_3x_eur)],
        ["Live Run-Rate (1x/2x/3x)", fmtSigned(lane.live_run_rate?.net_1x_bp_day) + " / " + fmtSigned(lane.live_run_rate?.net_2x_bp_day) + " / " + fmtSigned(lane.live_run_rate?.net_3x_bp_day) + " bp/d"],
        ["Accrued Yield / MTM", fmtEur(lane.accrued_gross_yield_eur) + " / " + fmtSigned(lane.mtm_pnl_eur, 4, "€")],
        ["1x Costs / Rebalances", fmtEur(lane.cumulative_cost_1x_eur) + " / " + String(lane.turnover_events_total ?? 0) + " events"],
        ["CDaR Brake / Kill Switch", String(lane.cdar_throttle ?? 1.0) + "x / " + String(lane.kill_switch_status || "OK")],
        ["Go-Real Gate (Fast 30d)", String(lane.go_real_gate?.unique_utc_days_scored ?? 0) + " / 30d (Paper Only)"],
      ];
      for (const [label, val] of stats) {
        const sbox = el("div", "arena-stat-box");
        sbox.appendChild(el("div", "s-lab", label));
        sbox.appendChild(el("div", "s-val", val));
        grid.appendChild(sbox);
      }
      box.appendChild(grid);

      const posWrap = el("div", "arena-table-wrap");
      const ptbl = el("table", "qx-t");
      const pthead = el("thead");
      const phr = el("tr");
      for (const col of ["Position ID", "Live Instrument", "Allocated (€)", "Live Yield APR", "MTM PnL (€)"]) {
        phr.appendChild(el("th", col.includes("€") || col.includes("APR") ? "n" : "", col));
      }
      pthead.appendChild(phr);
      ptbl.appendChild(pthead);
      const ptbody = el("tbody");
      for (const p of (lane.positions || [])) {
        const tr = el("tr");
        tr.appendChild(el("td", "", p.id));
        tr.appendChild(el("td", "w", p.instrument));
        tr.appendChild(el("td", "n", fmtEur(p.capital_eur)));
        tr.appendChild(el("td", "n", fmtSigned(p.live_yield_apr_pct, 2, "%")));
        tr.appendChild(el("td", "n", fmtSigned(p.mtm_eur, 4)));
        ptbody.appendChild(tr);
      }
      ptbl.appendChild(ptbody);
      posWrap.appendChild(ptbl);
      box.appendChild(posWrap);
      container.appendChild(box);
    };

    const renderArena = () => {
      const root = document.getElementById("arena-root");
      if (!root) return;
      root.textContent = "";

      if (!arenaData) {
        root.appendChild(el("div", "qx-card", "Loading parallel live paper arena…"));
        return;
      }

      const summary = arenaData.summary || {};
      const allLanes = Array.isArray(arenaData.leaderboard) ? arenaData.leaderboard : [];
      const visibleLanes = filterAndSort(allLanes);

      // 1. Top Control Banner
      const banner = el("div", "arena-banner");
      const bLeft = el("div", "arena-banner-main");
      bLeft.appendChild(el("h2", "arena-banner-title", "Parallel Multi-Lane Live Paper Trading Arena (" + allLanes.length + " Concurrent Lanes)"));
      const lastTickShort = arenaData.last_tick_utc ? String(arenaData.last_tick_utc).replace("T", " ").slice(0, 19) + " UTC" : "—";
      const subTxt =
        "PAPER ONLY (real_orders = false) · Shared live tick across HL, KF, LT, DefiLlama & Pendle V2 · Auto-ticks every " +
        String(arenaData.scheduler_interval_min ?? 15) + "m · Last tick: " + lastTickShort;
      bLeft.appendChild(el("p", "arena-banner-sub", subTxt));
      banner.appendChild(bLeft);

      const bRight = el("div", "arena-actions");
      const tickBtn = el("button", "arena-btn", isTicking ? "Fetching Live Markets…" : "Run Live Parallel Tick");
      tickBtn.type = "button";
      tickBtn.disabled = isTicking;
      tickBtn.addEventListener("click", triggerLiveTick);
      bRight.appendChild(tickBtn);
      banner.appendChild(bRight);
      root.appendChild(banner);

      // 2. KPI Strip
      const kpis = el("div", "arena-kpis");
      const leaderLane = allLanes[0] || null;
      const fmtRegime = (r) => String(r || "—").toLowerCase().replace(/_/g, " ").replace(/\\b\\w/g, (c) => c.toUpperCase());
      const kpiSpecs = [
        [
          "Current #1 Live Leader",
          leaderLane ? fmtSigned(leaderLane.live_run_rate?.net_2x_bp_day, 2, " bp/d") : "—",
          leaderLane ? (leaderLane.name + " (" + fmtSigned(leaderLane.live_run_rate?.gross_apr_pct, 1, "% APR") + ")") : "No lanes",
        ],
        [
          "Beating Venue Bar (1.52)",
          String(summary.lanes_beating_venue_bar_2x ?? 0) + " / " + String(allLanes.length),
          String(summary.lanes_beating_cash_2x ?? 0) + " beating 1.13 bp/d cash bar @ 2x",
        ],
        [
          "Parallel Paper Ticks",
          String(arenaData.tick_count ?? 0),
          String(summary.unique_utc_days_scored ?? 0) + " UTC day(s) · R526 venues: HL, KF, LT (DX rejected)",
        ],
        [
          "Omega DSV Regime",
          fmtRegime(summary.dsv_regime),
          "Target majors exposure: " + String(Math.round((summary.dsv_target_exposure ?? 0) * 100)) + "%",
        ],
        [
          "Hash-Chained Journal",
          arenaData.journal_integrity?.valid ? "Verified" : "Unverified",
          String(arenaData.journal_integrity?.entries ?? 0) + " immutable entries · head " + String(arenaData.last_journal_hash || "—"),
        ],
      ];
      for (const [lab, val, sub] of kpiSpecs) {
        const card = el("div", "arena-kpi");
        card.appendChild(el("div", "k-lab", lab));
        card.appendChild(el("div", "k-val", val));
        card.appendChild(el("div", "k-sub", sub));
        kpis.appendChild(card);
      }
      root.appendChild(kpis);

      // 3. Ranked Parallel Leaderboard Card
      const boardCard = el("div", "qx-card wide");
      boardCard.appendChild(el("h2", "", "Head-to-Head Parallel Lane Leaderboard (Live Net 1x / 2x / 3x Costs)"));
      boardCard.appendChild(el("p", "qx-note", "All 12 lanes start with identical €2,000 paper capital and score on the same live tick. Click Inspect on any lane to view its live open legs, MTM PnL, and Go-Real progress."));

      const tools = el("div", "qx-tools");
      const catSel = el("select", "qx-select");
      catSel.setAttribute("aria-label", "Filter lanes by category");
      for (const [val, label] of [
        ["all", "All 12 Lanes"],
        ["proven_core", "Proven Core"],
        ["deepened_carry", "Deepened Carry (12C)"],
        ["defi_vaults", "DeFi / Vaults / LST / PT"],
        ["benchmark", "Benchmarks"],
      ]) {
        const opt = el("option", "", label);
        opt.value = val;
        if (val === currentCategory) opt.selected = true;
        catSel.appendChild(opt);
      }
      catSel.addEventListener("change", () => {
        currentCategory = catSel.value;
        renderArena();
      });
      tools.appendChild(catSel);

      const sortSel = el("select", "qx-select");
      sortSel.setAttribute("aria-label", "Sort lanes");
      for (const [val, label] of [
        ["rank", "Sort: Live Arena Rank"],
        ["net_2x", "Sort: Live Net 2x (bp/d)"],
        ["dsr", "Sort: Historical DSR (M=92)"],
        ["mdd", "Sort: Lowest Hist. Max DD"],
      ]) {
        const opt = el("option", "", label);
        opt.value = val;
        if (val === currentSort) opt.selected = true;
        sortSel.appendChild(opt);
      }
      sortSel.addEventListener("change", () => {
        currentSort = sortSel.value;
        renderArena();
      });
      tools.appendChild(sortSel);

      const searchInput = el("input", "qx-search");
      searchInput.type = "search";
      searchInput.placeholder = "Filter lane name or strategy…";
      searchInput.setAttribute("aria-label", "Search parallel lanes");
      searchInput.value = currentSearch;
      searchInput.addEventListener("input", () => {
        currentSearch = searchInput.value;
        renderArena();
      });
      tools.appendChild(searchInput);

      tools.appendChild(el("span", "arena-status-line", "Showing " + visibleLanes.length + " of " + allLanes.length + " lanes"));
      boardCard.appendChild(tools);

      const tblWrap = el("div", "arena-table-wrap");
      const tbl = el("table", "qx-t");
      tbl.setAttribute("data-testid", "arena-leaderboard-table");
      const thead = el("thead");
      const hr = el("tr");
      const cols = [
        ["#", "n"],
        ["Lane & Proven Strategy", "w"],
        ["Family", ""],
        ["Live Net 1x (bp/d)", "n"],
        ["Live Net 2x (bp/d)", "n"],
        ["Live Net 3x (bp/d)", "n"],
        ["Live Gross APR", "n"],
        ["NAV 2x (€)", "n"],
        ["vs 1.52 Bar", "n"],
        ["Hist. DSR(92)", "n"],
        ["Hist. MDD", "n"],
        ["Details", ""],
      ];
      for (const [label, cls] of cols) {
        const th = el("th", cls, label);
        th.style.padding = "0.4rem 0.55rem";
        hr.appendChild(th);
      }
      thead.appendChild(hr);
      tbl.appendChild(thead);

      const tbody = el("tbody");
      for (const lane of visibleLanes) {
        const rr = lane.live_run_rate || {};
        const tr = el("tr");
        tr.appendChild(el("td", "n arena-rank", "#" + lane.rank));

        const nameTd = el("td", "w");
        const strong = el("div", "", lane.name);
        strong.style.fontWeight = "500";
        nameTd.appendChild(strong);
        const idSub = el("div", "arena-cat", lane.id + " · " + lane.leverage.toFixed(1) + "x · " + lane.historical_verdict);
        nameTd.appendChild(idSub);
        tr.appendChild(nameTd);

        tr.appendChild(el("td", "arena-cat", categoryLabel(lane.category)));

        const c1 = el("td", "n " + ((rr.net_1x_bp_day ?? 0) >= 1.52 ? "arena-pos" : ""), fmtSigned(rr.net_1x_bp_day));
        const c2 = el("td", "n " + ((rr.net_2x_bp_day ?? 0) >= 1.52 ? "arena-pos" : (rr.net_2x_bp_day ?? 0) < 0 ? "arena-neg" : ""), fmtSigned(rr.net_2x_bp_day));
        const c3 = el("td", "n " + ((rr.net_3x_bp_day ?? 0) >= 1.52 ? "arena-pos" : (rr.net_3x_bp_day ?? 0) < 0 ? "arena-neg" : ""), fmtSigned(rr.net_3x_bp_day));
        tr.appendChild(c1);
        tr.appendChild(c2);
        tr.appendChild(c3);

        tr.appendChild(el("td", "n", fmtSigned(rr.gross_apr_pct, 2, "%")));
        tr.appendChild(el("td", "n", fmtEur(lane.nav_2x_eur)));

        const exVenue = lane.excess_over_venue_bar_2x_bp_day ?? ((rr.net_2x_bp_day ?? 0) - 1.52);
        tr.appendChild(el("td", "n " + (exVenue >= 0 ? "arena-pos" : "arena-neg"), fmtSigned(exVenue)));

        tr.appendChild(el("td", "n", lane.historical_dsr_m92 != null ? lane.historical_dsr_m92.toFixed(4) : "—"));
        tr.appendChild(el("td", "n", lane.historical_mdd_pct != null ? lane.historical_mdd_pct.toFixed(2) + "%" : "—"));

        const actTd = el("td");
        const isOpen = selectedLaneId === lane.id;
        const btn = el("button", "arena-btn-ghost", isOpen ? "Hide" : "Inspect");
        btn.type = "button";
        btn.setAttribute("aria-label", (isOpen ? "Hide " : "Inspect ") + lane.id);
        btn.setAttribute("aria-expanded", isOpen ? "true" : "false");
        btn.addEventListener("click", () => {
          selectedLaneId = isOpen ? null : lane.id;
          renderArena();
        });
        actTd.appendChild(btn);
        tr.appendChild(actTd);
        tbody.appendChild(tr);
      }
      tbl.appendChild(tbody);
      tblWrap.appendChild(tbl);
      boardCard.appendChild(tblWrap);
      root.appendChild(boardCard);

      // 4. Optional Selected Lane Drill-Down
      const detailHost = el("div");
      renderLaneDetail(detailHost);
      if (detailHost.childNodes.length > 0) root.appendChild(detailHost);

      // 5. Live 12-Coin R526 EEA Spread Board
      const spreadCard = el("div", "qx-card wide");
      spreadCard.appendChild(el("h2", "", "Live R526-Verified 12-Coin EEA Funding Spread Board (HL / KF / LT — dYdX v4 Rejected)"));
      spreadCard.appendChild(el("p", "qx-note", "Real-time annualized carry spreads feeding L01–L05 parallel carry lanes. Only pairs passing R526 price alignment (<= 200 bp) and Carver 1/3 switching hysteresis are eligible."));
      const sWrap = el("div", "arena-table-wrap");
      const stbl = el("table", "qx-t");
      const sthead = el("thead");
      const shr = el("tr");
      for (const [label, cls] of [
        ["Coin", ""], ["Short Venue", ""], ["Long Venue", ""],
        ["Spread APR", "n"], ["Spread (bp/d)", "n"], ["RT Fee (bp)", "n"], ["R526 Gap (bp)", "n"], ["Gate", ""]
      ]) {
        const th = el("th", cls, label);
        th.style.padding = "0.35rem 0.55rem";
        shr.appendChild(th);
      }
      sthead.appendChild(shr);
      stbl.appendChild(sthead);
      const stbody = el("tbody");
      for (const s of (arenaData.live_spread_board_top8 || [])) {
        const tr = el("tr");
        tr.appendChild(el("td", "arena-rank", s.symbol));
        tr.appendChild(el("td", "", s.short_venue + " (" + fmtSigned(s.short_apr_pct, 1, "%") + ")"));
        tr.appendChild(el("td", "", s.long_venue + " (" + fmtSigned(s.long_apr_pct, 1, "%") + ")"));
        tr.appendChild(el("td", "n arena-pos", fmtSigned(s.spread_apr_pct, 2, "%")));
        tr.appendChild(el("td", "n", fmtSigned(s.spread_bp_day, 3)));
        tr.appendChild(el("td", "n", Number(s.rt_fee_bp).toFixed(1)));
        tr.appendChild(el("td", "n", Number(s.r526_px_gap_bp).toFixed(2)));
        const eligible = s.r526_ok && s.spread_bp_day >= 1.50;
        tr.appendChild(el("td", eligible ? "arena-pos" : "arena-cat", eligible ? "ELIGIBLE" : "WAIT"));
        stbody.appendChild(tr);
      }
      stbl.appendChild(stbody);
      sWrap.appendChild(stbl);
      spreadCard.appendChild(sWrap);
      root.appendChild(spreadCard);
    };

    const loadArena = async () => {
      try {
        const res = await fetch("/api/paper-arena", { cache: "no-store" });
        if (!res.ok) throw new Error("HTTP " + res.status);
        arenaData = await res.json();
        renderArena();
      } catch (err) {
        const root = document.getElementById("arena-root");
        if (root) {
          root.textContent = "";
          root.appendChild(el("div", "qx-card", "Parallel Arena unavailable: " + String(err)));
        }
      }
    };

    const triggerLiveTick = async () => {
      if (isTicking) return;
      isTicking = true;
      renderArena();
      try {
        const res = await fetch("/api/paper-arena/tick", { method: "POST" });
        if (!res.ok) throw new Error("HTTP " + res.status);
        arenaData = await res.json();
      } catch (err) {
        console.error("Parallel Arena tick failed:", err);
      } finally {
        isTicking = false;
        renderArena();
      }
    };

    const mountArenaTab = () => {
      const qx = document.getElementById("qx");
      const tabs = qx ? qx.querySelector(".qx-tabs") : null;
      if (!qx || !tabs) return;

      // Inject new primary tab button "Paper Arena (12)"
      const tabBtn = el("button", "qx-tab", "Paper Arena (12)");
      tabBtn.type = "button";
      tabBtn.setAttribute("role", "tab");
      tabBtn.setAttribute("data-tab", "arena");
      tabBtn.setAttribute("aria-selected", "false");
      tabs.insertBefore(tabBtn, tabs.firstChild);

      // Inject section right after tabs
      const section = el("section", "qx-page");
      section.id = "arena";
      section.hidden = true;
      const root = el("div", "arena-wrap");
      root.id = "arena-root";
      section.appendChild(root);
      tabs.insertAdjacentElement("afterend", section);

      const activateTab = (tabId) => {
        for (const b of qx.querySelectorAll(".qx-tab")) {
          const isMatch = b.getAttribute("data-tab") === tabId;
          b.setAttribute("aria-selected", isMatch ? "true" : "false");
        }
        for (const p of qx.querySelectorAll(".qx-page")) {
          p.hidden = p.id !== tabId;
        }
      };

      tabBtn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        activateTab("arena");
        if (!arenaData) loadArena();
      });

      // Keep all existing tabs cleanly hiding #arena when clicked
      for (const b of qx.querySelectorAll(".qx-tab")) {
        if (b !== tabBtn) {
          b.addEventListener("click", () => {
            tabBtn.setAttribute("aria-selected", "false");
            section.hidden = true;
          });
        }
      }

      if (DEFAULT_TO_ARENA || window.location.pathname === "/arena" || window.location.hash === "#arena") {
        activateTab("arena");
      }
      loadArena();
      // Poll server state every 60s so background scheduled ticks appear automatically
      window.setInterval(() => { if (!isTicking) loadArena(); }, 60000);
    };

    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", mountArenaTab);
    } else {
      mountArenaTab();
    }
  })();
  </script>`;
}
