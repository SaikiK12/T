"""R602 a_levbook_v1: capacity, per-venue isolated leverage and shrunk-Kelly sizing of R600's and R601's frozen carry
books on 2026-12-21 walk-the-book costs, decided once on the sealed window 2026-09-01..2026-11-30
(experiments/a_levbook_v1/PREREG.md).

Input books, chosen by the rule frozen before R600 and R601 ran (read from their results/report.json):
- B1: R600's lead cell (perp-perp, all venues), rebuilt with scripts/run_a_wfcarry.run_book;
- B2: R601 book A's lead cell (long spot, short perp), rebuilt with run_a_wfcarry.run_book on run_a_cashbasis legs;
- B3: R601 book B's lead cell (dated against perp), rebuilt with run_a_cashbasis.run_b.

(a) Capacity, no trial: stake per leg S in {$10k, $50k, $250k, $1M}; cost per leg-side = taker + median over the four
    snapshots of the mean of the buy and sell walk at S ($1M = 2 x the $250k impact); a leg thinner than S in every
    snapshot is untradeable; the frozen rule re-run with S costs in the score and the accounting.
(b) Leverage L in {1, 2, 3, 5} per perp or dated leg, isolated margin per leg (`iso_daily`: equity reset to the
    leg's current notional / L at 00:00 UTC, decided; `iso_hold`: 1 / L of entry notional never topped up, reported).
    Spot legs are fully paid and never liquidated. A leg is liquidated over day d -> d + 1 when its equity minus the
    funding it pays that day minus its adverse move (long: to the day's low, short: to the day's high, from the close
    at d; lab.levcarry.adverse on panel_bars_daily or dated kline high/low) is at or below 1% of its notional. It loses
    its equity and earns no funding; the other leg closes at the next instant and pays its exit cost. ROE per day =
    book P&L / (K x equity per pair), 2 / L per perp-perp or dated-perp pair and 1 + 1 / L per spot-perp pair.
(c) Sizing (M476): each Monday L_t = lab.sizing.size(r, adverse, shrink 0.5, fraction 0.5, alpha 0.8, beta 0.05,
    maintenance 0.01)["leverage"] on the 1x book's 2x-cost daily ROE over the 365 rows before D (>= 180 rows, else 1)
    and the 99th percentile of its leveraged legs' daily adverse moves over the same rows; clipped to [1, 5]; L changes
    only when |L_new - L_cur| / L_cur > 0.25.
Gate per variant (book x L in {2, 3, 5}, book x sizing; 12 trials), sealed window, 2x cost, iso_daily: sealed ROE >
the book's 1x ROE; mean daily ROE - T-bill > 0 with one-sided stationary block bootstrap p <= 0.05 / 12 (block 10,
10,000 replicas, seed 602); zero sealed liquidations. LEVER_ADDS if any variant counts, else LEVER_NONE.

Writes experiments/a_levbook_v1/results/{capacity.csv, leverage.csv, sizing.csv, liquidations.csv, daily.csv,
report.json}; results/.read_started is created before any statistic.

usage: python scripts/run_a_levbook.py [--dry] [--rerun-after-crash]
"""
import argparse
import datetime as dt
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import levcarry, prereg, sizing  # noqa: E402
from scripts import run_a_cashbasis as C  # noqa: E402
from scripts import run_a_wfcarry as R  # noqa: E402

LANE = ROOT / "experiments" / "a_levbook_v1"
PREREG = LANE / "PREREG.md"
OUT = LANE / "results"
R600_REPORT = ROOT / "experiments" / "a_wfcarry_v1" / "results" / "report.json"
R601_REPORT = ROOT / "experiments" / "a_cashbasis_v1" / "results" / "report.json"

LEVERAGES = (1, 2, 3, 5)
VARIANT_LEV = (2, 3, 5)
POLICIES = ("iso_daily", "iso_hold")
DECIDE_POLICY = "iso_daily"
MM = 0.01
SIZE_KW = dict(shrink=0.5, fraction=0.5, alpha=0.8, beta=0.05, maintenance=0.01)
SIZE_ROWS, SIZE_MIN_ROWS, SIZE_Q = 365, 180, 0.99
LEV_MIN, LEV_MAX, BAND = 1.0, 5.0, 0.25
N_TRIALS = 12
SEED = 602
DAY = R.DAY


# ---------------------------------------------------------------- margin

class Margin:
    """Liquidation hook for run_a_cashbasis.replay: every leveraged leg on its own isolated margin.

    lev: a number, or a function day -> leverage (sizing). policy: iso_daily or iso_hold. ranges: (high, low) arrays
    [leg, day] of the bars ending in each day. spot: boolean mask of legs that are fully paid (never liquidated).
    Records each liquidated leg in `events`, and the adverse moves of the leveraged legs held per day in `moves`."""

    def __init__(self, legs, hi, lo, lev, policy="iso_daily", spot=None, mm=MM):
        if policy not in POLICIES:
            raise ValueError(policy)
        self.legs, self.hi, self.lo, self.policy, self.mm = legs, hi, lo, policy, mm
        self.lev = lev if callable(lev) else (lambda d, x=float(lev): x)
        self.spot = np.zeros(len(legs), bool) if spot is None else np.asarray(spot, bool)
        self.eq0, self.cum = {}, {}
        self.events, self.moves, self.unknown, self.exposed = [], {}, 0, 0

    def _equity(self, p, leg, cur, L):
        if self.policy == "iso_daily":
            return cur / L
        if (p.coin, leg) not in self.eq0:
            self.eq0[(p.coin, leg)] = 1.0 / L           # entry units: 1 / L of the leg's entry notional
            self.cum[(p.coin, leg)] = 0.0
        return self.eq0[(p.coin, leg)] + self.cum[(p.coin, leg)]

    def start(self, d, open_):
        L = float(self.lev(d))
        out, mv = {}, []
        for p, m in open_:
            lost = []
            for leg, idx, side, q in (("lo", p.lo, 1, 1.0 / p.pl_e), ("hi", p.hi, -1, 1.0 / p.ph_e)):
                if self.spot[idx]:
                    continue
                s = self.legs.series[idx]
                w, known = levcarry.adverse(s, (self.hi[idx], self.lo[idx]), side, d)
                self.exposed += 1
                self.unknown += not known
                mv.append(w)
                f = s.fund_on(d + 1)
                f = f if math.isfinite(f) else 0.0
                paid = max(0.0, f) if side > 0 else max(0.0, -f)
                cur = q * s.val[d] if math.isfinite(s.val[d]) else 1.0
                eq = self._equity(p, leg, cur, L)
                if eq - (paid + w) * cur <= self.mm * cur:
                    lost.append((leg, eq))
                    self.events.append({"day": d + 1, "date": str(R.date_of(d + 1)), "asset": m["asset"],
                                        "leg": self.legs.names[idx], "side": "long" if side > 0 else "short",
                                        "adverse": w, "funding_paid": paid, "equity_frac": eq / cur, "lev": L,
                                        "policy": self.policy})
            if len(lost) == 1:
                out[id(p)] = (lost[0][0], -lost[0][1])
            elif len(lost) == 2:
                # both legs lost: replay adds the 'hi' leg's day P&L to the 'lo' loss, so remove it here
                hi_day = self._survivor_pnl(p, d)
                out[id(p)] = ("lo", -lost[0][1] - lost[1][1] - hi_day)
        self.moves[d] = mv
        return out

    def _survivor_pnl(self, p, d):
        """The 'hi' leg's day P&L exactly as replay books a surviving 'hi' leg."""
        h = self.legs.series[p.hi]
        a = self.legs.series[p.lo]
        qh = 1.0 / p.ph_e
        px = -qh * (h.val[d + 1] - h.val[d])
        f = qh * h.val[d] * h.fund_on(d + 1)
        px = px if math.isfinite(px) else 0.0
        f = f if math.isfinite(f) else 0.0
        if not (a.fresh[d + 1] and h.fresh[d + 1]):
            px = min(px, 0.0)
        return px + f

    def after(self, d, p, lo_pnl, hi_pnl):
        if self.policy == "iso_hold":
            for leg, x in (("lo", lo_pnl), ("hi", hi_pnl)):
                if (p.coin, leg) in self.cum:
                    self.cum[(p.coin, leg)] += x


def equity_per_pair(kind, lev):
    """Margin plus paid spot per pair, in units of one leg's notional."""
    lev = np.asarray(lev, float)
    return 1.0 + 1.0 / lev if kind == "spot_perp" else 2.0 / lev


def roe(daily, k_cost, slots, kind, lev):
    """Daily ROE: (gross - k x cost) / (K x equity per pair); lev a number or an array per row."""
    return (daily.gross.to_numpy() - k_cost * daily.cost1.to_numpy()) / (slots * equity_per_pair(kind, lev))


def max_drawdown(x):
    c = np.cumsum(np.asarray(x, float))
    if not len(c):
        return math.nan
    peak = np.maximum.accumulate(np.concatenate([[0.0], c]))[1:]
    return float(np.max(peak - c))


# ---------------------------------------------------------------- sizing

def band(cur, new, width=BAND):
    """The no-trade band: the new leverage only when it moves more than `width` of the current one."""
    return new if abs(new - cur) / cur > width else cur


def target_leverage(r, adverse_moves):
    """lab.sizing.size on the trailing rows, clipped to [1, 5]; 1 with fewer than 180 rows or no leveraged leg held."""
    r = np.asarray(r, float)
    mv = np.asarray(adverse_moves, float)
    if len(r) < SIZE_MIN_ROWS or not len(mv):
        return LEV_MIN, None
    adv = float(np.quantile(mv, SIZE_Q))
    out = sizing.size(r, adv, **SIZE_KW)
    return float(np.clip(out["leverage"], LEV_MIN, LEV_MAX)), out


def schedule(days, mondays, r_by_day, moves_by_day):
    """{Monday: leverage in force from it} from the 1x book's 2x-cost daily ROE and its legs' adverse moves."""
    days = np.asarray(days)
    r = np.asarray(r_by_day, float)
    cur, out, rows = LEV_MIN, {}, []
    for D in mondays:
        sel = np.flatnonzero(days < D)[-SIZE_ROWS:]
        mv = [w for d in days[sel] for w in moves_by_day.get(int(d), [])]
        tgt, info = target_leverage(r[sel], mv)
        cur = band(cur, tgt)
        out[D] = cur
        rows.append({"day": D, "date": str(R.date_of(D)), "rows": len(sel), "target": tgt, "lev": cur,
                     "rck": None if info is None else info["rck_leverage"],
                     "cap": None if info is None else info["liquidation_cap"],
                     "binding": None if info is None else info["binding"]})
    return out, pd.DataFrame(rows)


def lev_fn(sched):
    keys = np.array(sorted(sched))
    vals = np.array([sched[k] for k in keys])

    def f(d):
        i = np.searchsorted(keys, d, side="right") - 1
        return float(vals[i]) if i >= 0 else LEV_MIN
    return f


# ---------------------------------------------------------------- data

def perp_ranges(legs, t0=R.T0, end=R.END):
    """(high, low) arrays [leg, day] for the funded perp legs from panel_bars_daily (NaN elsewhere)."""
    import pyarrow.parquet as pq
    nd = R.n_days(t0, end)
    hi, lo = np.full((len(legs), nd), np.nan), np.full((len(legs), nd), np.nan)
    b = pq.read_table(R.PANEL / "panel_bars_daily.parquet", columns=["venue", "symbol", "day", "high", "low", "kind"],
                      read_dictionary=["venue", "symbol", "kind"], filters=[("kind", "=", "perp")]).to_pandas()
    idx = {n: i for i, n in enumerate(legs.names[: legs.n_funded])}
    for (v, s), g in b.groupby([b.venue.astype(str), b.symbol.astype(str)], sort=False):
        i = idx.get(f"{v}|{s}")
        if i is None:
            continue
        hi[i], lo[i] = levcarry.daily_range(g.day.to_numpy(np.float64), g.high.to_numpy(np.float64),
                                            g.low.to_numpy(np.float64), DAY, t0, nd)
    return hi, lo


def dated_ranges(db, contracts, hi, lo, t0=R.T0, end=R.END):
    nd = R.n_days(t0, end)
    for j, c in enumerate(contracts.itertuples(index=False)):
        k = pd.read_parquet(c.path, columns=["t", "high", "low"])
        hi[db.di[j]], lo[db.di[j]] = levcarry.daily_range(k.t.to_numpy(np.float64), k.high.to_numpy(np.float64),
                                                          k.low.to_numpy(np.float64), DAY, t0, nd)


def perp_pairs(legs):
    """R600's cross-venue perp pairs, restricted to the funded perp legs of merged legs."""
    pi, pj = R.all_pairs(legs)
    m = (pi < legs.n_funded) & (pj < legs.n_funded)
    return pi[m], pj[m]


def lead_cells():
    r600 = json.loads(R600_REPORT.read_text())
    r601 = json.loads(R601_REPORT.read_text())

    def parse(s):
        a, b = s.split()
        return int(a[1:]), int(b[1:])
    return {"B1": parse(r600["lead_cell"]), "B2": parse(r601["books"]["A"]["lead_cell"]),
            "B3": parse(r601["books"]["B"]["lead_cell"])}


class Books:
    """The three frozen books on one cost vector: build tables and replay with or without a margin hook."""

    def __init__(self, legs, db, cost, days, leads, cache):
        self.legs, self.db, self.cost, self.days, self.leads, self.cache = legs, db, cost, days, leads, cache
        self.pi, self.pj = perp_pairs(legs)
        self.si, self.sj = C.pairs_a(legs, "all")
        self.bidx = db.subset(C.B_VENUES)
        l1, l2 = leads["B1"][0], leads["B2"][0]
        self.tables = {"B1": R.build_tables(legs, cost, self.pi, self.pj, l1, days),
                       "B2": C.tables_a(legs, cost, self.si, self.sj, l2, days)}

    kind = {"B1": "perp_perp", "B2": "spot_perp", "B3": "dated_perp"}

    def frozen(self, book):
        l, k = self.leads[book]
        if book == "B3":
            return C.run_b(self.db, self.cost, self.bidx, self.days, l, k, cache=self.cache)
        return R.run_book(self.legs, self.cost, self.tables[book], l, k, guard_cache=self.cache)

    def levered(self, book, risk):
        l, k = self.leads[book]
        if book == "B3":
            return C.run_b(self.db, self.cost, self.bidx, self.days, l, k, cache=self.cache, risk=risk)
        hooks = C.r600_hooks(self.legs, self.tables[book], l, cache=self.cache)
        return C.replay(self.legs, self.cost, self.days, k, *hooks, risk=risk)

    def untradeable_share(self, book):
        c = self.cost
        if book == "B1":
            return float(np.mean(~(np.isfinite(c[self.pi]) & np.isfinite(c[self.pj]))))
        if book == "B2":
            return float(np.mean(~(np.isfinite(c[self.si]) & np.isfinite(c[self.sj]))))
        return float(np.mean(~np.isfinite(c[self.db.di[self.bidx]])))


# ---------------------------------------------------------------- main

def window_rows(daily, days):
    return daily.set_index("day").reindex(days).fillna({"gross": 0.0, "cost1": 0.0, "held": 0, "liquidated": 0})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--rerun-after-crash", action="store_true")
    a = ap.parse_args(argv)
    t_start = time.time()
    starts, digest, n_inputs = [], None, 0
    if not a.dry:
        digest = prereg.verify(PREREG)
        n_inputs = R.verify_inputs(PREREG)
        marker = OUT / ".read_started"
        if marker.exists():
            if not a.rerun_after_crash:
                raise SystemExit(f"{marker} exists: the sealed window was already read once")
            starts = json.loads(marker.read_text() or "[]")
        OUT.mkdir(parents=True, exist_ok=True)
        starts.append(dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
        marker.write_text(json.dumps(starts))
    leads = lead_cells()
    legs, db, contracts = C.build_all(C.B_VENUES)
    books = C.load_books()
    days = R.rebalance_days(legs.nd)
    hi, lo = perp_ranges(legs)
    dated_ranges(db, contracts, hi, lo)
    spot = np.isin(legs.venue, C.SPOT_VENUES)
    print(f"leads {leads}; legs {len(legs)}; load {time.time() - t_start:.0f}s", flush=True)
    if a.dry:
        return 0
    cache = {}
    tb_cache = {}

    def tb_for(wd):
        key = tuple(wd[:1] + wd[-1:]) + (len(wd),)
        if key not in tb_cache:
            tb_cache[key] = R.tbill_daily(R.TBILL, wd)
        return tb_cache[key]

    # (a) capacity
    cap_rows, by_stake = [], {}
    for S in C.STAKES:
        cost, _ = C.all_costs(legs, db, books, S)
        bk = Books(legs, db, cost, days, leads, cache)
        if S == "10k":
            by_stake[S] = bk
        for name in ("B1", "B2", "B3"):
            daily, tr, cb = bk.frozen(name)
            k = leads[name][1]
            hist, seal = R.windows(daily)
            for wname, wd in (("history", hist), ("sealed", seal)):
                s = R.window_stats(daily, cb, k, wd, tb_for(wd), R.DECIDE_COST)
                n_tr = int(((tr.entry_day >= wd[0]) & (tr.entry_day <= wd[-1])).sum()) if len(tr) else 0
                cap_rows.append({"book": name, "stake": S, "window": wname, "trades": n_tr,
                                 "net2x_pct_yr": s["net_pct_yr"], "excess2x_pct_yr": s["excess_pct_yr"],
                                 "excess2x_bp_day": s["excess_bp_day"], "held_mean": s["held_mean"],
                                 "untradeable_share": bk.untradeable_share(name)})
        print(f"capacity {S} done {time.time() - t_start:.0f}s", flush=True)
    cap = pd.DataFrame(cap_rows)
    cap.to_csv(OUT / "capacity.csv", index=False)
    s_star = {}
    for name in ("B1", "B2", "B3"):
        x = cap[(cap.book == name) & (cap.window == "sealed") & (cap.excess2x_bp_day > 0)]
        s_star[name] = x.stake.iloc[-1] if len(x) else None

    # (b) leverage and (c) sizing at $10k
    bk = by_stake["10k"]
    lev_rows, daily_rows, liq_rows, size_rows, decided = [], [], [], [], {}
    for name in ("B1", "B2", "B3"):
        k = leads[name][1]
        kind = bk.kind[name]
        runs = {}
        for policy in POLICIES:
            for L in LEVERAGES:
                m = Margin(legs, hi, lo, L, policy, spot)
                daily, tr, cb = bk.levered(name, m)
                runs[(policy, str(L))] = (daily, m, np.full(len(daily), float(L)))
        base_daily, base_m, _ = runs[(DECIDE_POLICY, "1")]
        r1 = roe(base_daily, R.DECIDE_COST, k, kind, 1.0)
        sched, srows = schedule(base_daily.day.to_numpy(), days, r1, base_m.moves)
        size_rows.append(srows.assign(book=name))
        f = lev_fn(sched)
        for policy in POLICIES:
            m = Margin(legs, hi, lo, f, policy, spot)
            daily, tr, cb = bk.levered(name, m)
            runs[(policy, "sized")] = (daily, m, np.array([f(d) for d in daily.day]))
        hist, seal = R.windows(base_daily)
        ref = {}
        for (policy, var), (daily, m, levs) in runs.items():
            ev = pd.DataFrame(m.events)
            if len(ev):
                liq_rows.append(ev.assign(book=name, variant=var))
            dd = daily.assign(lev=levs)
            for wname, wd in (("history", hist), ("sealed", seal)):
                w = window_rows(dd, wd)
                tb = tb_for(wd)
                lv = w.lev.fillna(1.0).to_numpy()
                n_liq = int(w.liquidated.sum())
                for kc in R.COSTS:
                    x = roe(w.reset_index(), kc, k, kind, lv)
                    row = {"book": name, "variant": var, "policy": policy, "window": wname, "cost_x": kc,
                           "days": len(wd), "roe_pct_yr": float(x.mean() * 365 * 100),
                           "excess_pct_yr": float((x - tb).mean() * 365 * 100),
                           "excess_bp_day": float((x - tb).mean() * 1e4), "liquidations": n_liq,
                           "worst_drawdown_pct": max_drawdown(x) * 100, "lev_mean": float(lv.mean()),
                           "held_mean": float(w.held.mean()),
                           "unknown_range_share": m.unknown / m.exposed if m.exposed else None}
                    if kc == R.DECIDE_COST:
                        row["boot_p"] = R.boot_p(x - tb, seed=SEED) if wname == "sealed" else None
                    lev_rows.append(row)
                if policy == DECIDE_POLICY and wname == "sealed":
                    ref[var] = lev_rows[-2]          # the 2x row
            out = dd[["day", "gross", "funding", "cost1", "held", "liquidated", "lev"]].assign(
                book=name, variant=var, policy=policy)
            out["roe2x"] = roe(dd, 2, k, kind, dd.lev.to_numpy())
            daily_rows.append(out)
        base = ref["1"]
        for var in [str(L) for L in VARIANT_LEV] + ["sized"]:
            v = ref[var]
            c1 = v["roe_pct_yr"] > base["roe_pct_yr"]
            c2 = v["excess_bp_day"] > 0 and v["boot_p"] is not None and v["boot_p"] <= 0.05 / N_TRIALS
            c3 = v["liquidations"] == 0
            decided[f"{name} {'L' + var if var != 'sized' else 'sized'}"] = {
                "beats_1x": bool(c1), "beats_tbill": bool(c2), "no_liquidation": bool(c3),
                "counts": bool(c1 and c2 and c3), "sealed_roe2x_pct_yr": v["roe_pct_yr"],
                "sealed_excess2x_pct_yr": v["excess_pct_yr"], "boot_p": v["boot_p"],
                "sealed_liquidations": v["liquidations"], "book_1x_sealed_roe2x_pct_yr": base["roe_pct_yr"]}
        print(f"leverage {name} done {time.time() - t_start:.0f}s", flush=True)
    levdf = pd.DataFrame(lev_rows)
    levdf.to_csv(OUT / "leverage.csv", index=False)
    pd.concat(size_rows, ignore_index=True).to_csv(OUT / "sizing.csv", index=False)
    (pd.concat(liq_rows, ignore_index=True) if liq_rows else pd.DataFrame()).to_csv(OUT / "liquidations.csv",
                                                                                    index=False)
    da = pd.concat(daily_rows, ignore_index=True)
    da["date"] = [str(R.date_of(d)) for d in da.day]
    da.to_csv(OUT / "daily.csv", index=False)
    counting = [v for v, x in decided.items() if x["counts"]]
    word = "LEVER_ADDS" if counting else "LEVER_NONE"

    # consistency: B1 at $10k against R600's published lead cell
    r600 = pd.read_csv(ROOT / "experiments" / "a_wfcarry_v1" / "results" / "cells.csv")
    r600 = r600[(r600.universe == "all") & (r600.cell == R.cell_name(*leads["B1"])) & (r600.cost_x == 2)]
    r601 = pd.read_csv(ROOT / "experiments" / "a_cashbasis_v1" / "results" / "cells.csv")
    check = {}
    for name, ref_df in (("B1", r600), ("B2", r601[(r601.book == "A") & (r601.universe == "all")
                                                 & (r601.cell == R.cell_name(*leads["B2"])) & (r601.cost_x == 2)]),
                         ("B3", r601[(r601.book == "B") & (r601.universe == "all")
                                     & (r601.cell == R.cell_name(*leads["B3"])) & (r601.cost_x == 2)])):
        mine = cap[(cap.book == name) & (cap.stake == "10k")].set_index("window").net2x_pct_yr
        theirs = ref_df.set_index("window").net_pct_yr
        check[name] = {w: {"rebuilt": float(mine[w]), "published": float(theirs[w])} for w in ("history", "sealed")}

    from lab import registry
    report = {
        "round": "R602", "lane": "a_levbook_v1", "prereg_sha256": digest, "script_sha256": R.sha(Path(__file__)),
        "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
        "starts": starts, "inputs_verified": n_inputs,
        "run_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "seconds": round(time.time() - t_start, 1),
        "input_books": {k: R.cell_name(*v) for k, v in leads.items()},
        "rebuild_check_net2x_pct_yr": check, "capacity_s_star": s_star,
        "decided_policy": DECIDE_POLICY, "alpha_per_trial": 0.05 / N_TRIALS, "trials": N_TRIALS,
        "decided": decided, "counting_variants": counting, "verdict": word,
        "program_trials_at_run": registry.program_trials(ROOT / "registry" / "rounds.csv"),
    }
    (OUT / "report.json").write_text(json.dumps(R.clean(report), indent=2) + "\n")
    print(f"verdict {word} {counting}; {time.time() - t_start:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
