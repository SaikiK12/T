"""R542 pick_costs_v1: what a taker pays today, per leg-side, on the Gate and Hyperliquid coins that R541's picks and
R275's best book traded in 2024-2026, against the cost per leg-side that would have zeroed their net, as measured and
after R541's measured decay.

    python scripts/run_pick_costs.py coins           # writes coins.csv and entries.csv (before the freeze)
    python scripts/run_pick_costs.py fetch --pass N  # one snapshot pass (N = 1, 2, 3; 90+ minutes apart, 3 hours in all)
    python scripts/run_pick_costs.py run             # once, after the three passes

A measurement lane (0 trials): the frozen reading rule is in experiments/pick_costs_v1/PREREG.md.
Binance's futures API answers 451 from this host, so Binance legs are not measured.
"""
import argparse
import gzip
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from scripts.run_clockflow import check_inputs  # noqa: E402

LANE = ROOT / "experiments" / "pick_costs_v1"
TRADES = ROOT / "experiments" / "carry_reselect_v1" / "cache" / "engine" / "trades.csv"
BOOKS = {  # name -> [(hold year, R541 strategy label)]
    "NW_GH": [("2024", "gate+hyperliquid L3d th20% K3"), ("2025", "gate+hyperliquid L14d th20% K5")],
    "R275_BEST": [("2024", "gate+hyperliquid L14d th5% K20"), ("2025", "gate+hyperliquid L14d th5% K20"),
                  ("2026", "gate+hyperliquid L14d th5% K20")],
    "NW_2026_HL": [("2026", "binance+hyperliquid L7d th5% K3")],
}
# Frozen from R541's daily rows at 1x: the cost per leg-side that zeroes the net ("breakeven") and that leaves the
# lab's 4.13%/yr USD bill hurdle ("cash"); "shrunk" applies R541's measured decay to the gross first. NW_GH's gross
# is already out of sample for the choice, so its verdict reads "as_measured" (shrunk is a stress); R275_BEST's gross
# is in sample for R275's choice, so its verdict reads "shrunk".
THRESH = {
    "NW_GH": {"as_measured": {"breakeven_bp": 30.9, "cash_bp": 23.0}, "shrunk": {"breakeven_bp": 17.2, "cash_bp": 9.2},
              "shrink": 0.556, "primary": "as_measured"},
    "R275_BEST": {"as_measured": {"breakeven_bp": 47.9, "cash_bp": 26.2}, "shrunk": {"breakeven_bp": 23.0, "cash_bp": 1.3},
                  "shrink": 0.48, "primary": "shrunk"},
}
DECIDED = ("NW_GH", "R275_BEST")
ONE_LEG_OK = ("NW_2026_HL",)          # reported only: its Binance leg is not measured
SIZES = (250, 1000, 5000)
PRIMARY_SIZE = 250
TAKER_BP = {"gate": 7.5, "hyperliquid": 4.5}   # Gate: the contract field; Hyperliquid: tier 0
GATE_ALT_BP = 5.0                              # Gate's announcement figure, reported
UNFILLED_PENALTY_BP = 50.0                     # the remainder past the shown depth: worst shown price + 50 bp
MIN_GAP_MIN, MIN_SPAN_MIN = 90, 180
MAX_ERROR_SHARE = 0.05
MIN_PASSES = 2
MAX_DROPPED = 0.5
IMPUTE_Q = 0.9
N_BOOT, SEED = 2000, 542
UA = {"User-Agent": "lab-research/1.0", "Content-Type": "application/json"}


def hold_window(y):
    return f"{y}-01-01", (f"{int(y) + 1}-01-01" if y != "2026" else "2026-10-01")


def book_entries(trades, books=BOOKS):
    """One row per entry inside a book's hold years, with its dates and forced flag."""
    out = []
    for name, lst in books.items():
        for y, s in lst:
            a, b = hold_window(y)
            x = trades[(trades.strategy == s) & (trades.entry >= a) & (trades.entry < b)]
            for _, r in x.iterrows():
                out.append({"book": name, "year": y, "strategy": s, "coin": r.coin, "long": r.long, "short": r.short,
                            "entry": r.entry, "exit": r.exit, "forced": r.forced})
    return pd.DataFrame(out)


def walk_bp(levels, notional, mid, side, penalty_bp=UNFILLED_PENALTY_BP):
    """Cost in bp against mid of taking `notional` USD through levels [(price, base qty)], best first.
    Past the shown depth, the remainder is priced at the worst shown price plus penalty_bp. Returns (bp, filled)."""
    left, qty, spent, worst = float(notional), 0.0, 0.0, None
    for p, q in levels:
        take = min(left, p * q)
        if take <= 0:
            continue
        qty += take / p
        spent += take
        left -= take
        worst = p
        if left <= 1e-9:
            break
    if worst is None:
        return np.nan, False
    filled = left <= 1e-9
    if not filled:
        pen = worst * (1 + penalty_bp / 1e4) if side == "buy" else worst * (1 - penalty_bp / 1e4)
        qty += left / pen
        spent += left
    vwap = spent / qty
    bp = (vwap / mid - 1.0) * 1e4 if side == "buy" else (1.0 - vwap / mid) * 1e4
    return bp, filled


def leg_cost(bids, asks, size, fee_bp):
    """Mean of buy and sell walk costs plus the taker fee, bp per leg-side; (cost, filled both, half spread bp)."""
    if not bids or not asks:
        return np.nan, False, np.nan
    mid = (bids[0][0] + asks[0][0]) / 2.0
    b, fb = walk_bp(asks, size, mid, "buy")
    s, fs = walk_bp(bids, size, mid, "sell")
    return (b + s) / 2.0 + fee_bp, fb and fs, (asks[0][0] - bids[0][0]) / 2.0 / mid * 1e4


def entry_costs(entries, coin_cost, one_leg_ok=False, impute=None):
    """Per entry: the mean of its two legs' costs (an entry trades four equal leg-sides, `engine/src/spread.rs:415`).
    A leg on an unmeasured venue (Binance) drops the entry unless one_leg_ok. A missing measured leg drops the entry,
    or takes impute[venue] when given. Returns (array of entry costs, coins of those entries, n dropped)."""
    vals, coins, dropped = [], [], 0
    for _, e in entries.iterrows():
        legs, ok = [], True
        for v in (e.long, e.short):
            if v not in TAKER_BP:
                ok = ok and one_leg_ok
                continue
            x = coin_cost.get((v, e.coin), np.nan)
            if np.isnan(x):
                if impute is None:
                    ok = False
                    continue
                x = impute[v]
            legs.append(x)
        if not ok or not legs:
            dropped += 1
            continue
        vals.append(float(np.mean(legs)))
        coins.append(e.coin)
    return np.array(vals), np.array(coins), dropped


def boot_ci(vals, coins, n=N_BOOT, seed=SEED):
    """90% interval of the entry-weighted mean, resampling coins (entries of a coin move together)."""
    if len(vals) == 0:
        return [np.nan, np.nan]
    rng = np.random.default_rng(seed)
    u = np.unique(coins)
    by = {c: vals[coins == c] for c in u}
    means = []
    for _ in range(n):
        pick = rng.choice(u, len(u), replace=True)
        x = np.concatenate([by[c] for c in pick])
        means.append(x.mean())
    return [float(np.percentile(means, 5)), float(np.percentile(means, 95))]


def verdict(cost, used, dropped, th):
    if used == 0 or dropped / (used + dropped) > MAX_DROPPED:
        return "UNMEASURABLE"
    if cost < th["cash_bp"]:
        return "CLEARS_CASH"
    if cost < th["breakeven_bp"]:
        return "CLEARS_ZERO"
    return "FAILS"


# ---------------------------------------------------------------- fetch
def _get(url, data=None, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read())
        except Exception as ex:  # noqa: BLE001
            if i == tries - 1:
                return {"error": str(ex)}
            time.sleep(1 + 2 * i)


def check_timing(prev_starts, now):
    """Refuse a pass under MIN_GAP_MIN after any earlier one, or a third pass under MIN_SPAN_MIN after the first."""
    for t0 in prev_starts:
        if (now - t0).total_seconds() < MIN_GAP_MIN * 60:
            raise SystemExit(f"a pass started under {MIN_GAP_MIN} minutes ago")
    if len(prev_starts) == 2 and (now - min(prev_starts)).total_seconds() < MIN_SPAN_MIN * 60:
        raise SystemExit(f"the third pass must start {MIN_SPAN_MIN}+ minutes after the first")


def fetch(n):
    from lab import venues
    coins = pd.read_csv(LANE / "coins.csv")
    table, _ = venues.table()
    snap_dir = LANE / "snapshots"
    snap_dir.mkdir(exist_ok=True)
    out_path = snap_dir / f"pass{n}.json.gz"
    if out_path.exists():
        raise SystemExit(f"{out_path} exists: a pass is fetched once")
    now = datetime.now(timezone.utc)
    check_timing([datetime.fromisoformat(json.load(gzip.open(p))["started_utc"]) for p in snap_dir.glob("pass*.json.gz")], now)
    snap = {"pass": n, "started_utc": now.isoformat(), "gate": {}, "hyperliquid": {}, "missing": [], "errors": []}
    gc = _get("https://api.gateio.ws/api/v4/futures/usdt/contracts")
    hm = _get("https://api.hyperliquid.xyz/info", {"type": "meta"})
    if not isinstance(gc, list) or not isinstance(hm, dict) or "universe" not in hm:
        raise SystemExit("a venue's contract list failed: pass refused, nothing saved")
    gmeta = {c["name"]: c for c in gc}
    hl_live = {u["name"] for u in hm["universe"] if not u.get("isDelisted")}
    for _, r in coins.iterrows():
        src = table.get(r.coin, {})
        key = (src.get(r.venue) or (None,))[0]
        if r.venue == "gate":
            c = gmeta.get(key) if key else None
            if not c or c.get("in_delisting"):
                snap["missing"].append(["gate", r.coin, key])
                continue
            ob = _get(f"https://api.gateio.ws/api/v4/futures/usdt/order_book?contract={key}&limit=50")
            if "error" in ob or "bids" not in ob:
                snap["errors"].append(["gate", r.coin, str(ob)[:200]])
                continue
            m = float(c["quanto_multiplier"])
            snap["gate"][r.coin] = {"key": key, "t": time.time(), "mult": m,
                                    "bids": [[float(x["p"]), float(x["s"]) * m] for x in ob["bids"]],
                                    "asks": [[float(x["p"]), float(x["s"]) * m] for x in ob["asks"]]}
        else:
            if not key or key not in hl_live:
                snap["missing"].append(["hyperliquid", r.coin, key])
                continue
            ob = _get("https://api.hyperliquid.xyz/info", {"type": "l2Book", "coin": key})
            if not isinstance(ob, dict) or "levels" not in ob:
                snap["errors"].append(["hyperliquid", r.coin, str(ob)[:200]])
                continue
            snap["hyperliquid"][r.coin] = {"key": key, "t": time.time(),
                                           "bids": [[float(x["px"]), float(x["sz"])] for x in ob["levels"][0]],
                                           "asks": [[float(x["px"]), float(x["sz"])] for x in ob["levels"][1]]}
        time.sleep(0.12)
    tried = len(snap["gate"]) + len(snap["hyperliquid"]) + len(snap["errors"])
    if tried and len(snap["errors"]) / tried > MAX_ERROR_SHARE:
        raise SystemExit(f"{len(snap['errors'])} of {tried} book calls failed: pass refused, nothing saved")
    snap["finished_utc"] = datetime.now(timezone.utc).isoformat()
    with gzip.open(out_path, "wt") as f:
        json.dump(snap, f)
    print(f"pass {n} at {now:%H:%M} UTC: gate {len(snap['gate'])}, hyperliquid {len(snap['hyperliquid'])}, "
          f"missing {len(snap['missing'])}, errors {len(snap['errors'])}")


# ---------------------------------------------------------------- coins and run
def coins():
    out = LANE / "coins.csv"
    if out.exists():
        raise SystemExit(f"{out} exists")
    e = book_entries(pd.read_csv(TRADES))
    e.to_csv(LANE / "entries.csv", index=False, lineterminator="\n")
    legs = pd.concat([e[["coin", "long"]].rename(columns={"long": "venue"}),
                      e[["coin", "short"]].rename(columns={"short": "venue"})])
    legs = legs[legs.venue.isin(TAKER_BP)].drop_duplicates().sort_values(["venue", "coin"])
    legs.to_csv(out, index=False, lineterminator="\n")
    print(f"entries {len(e)}; coin-venue legs {len(legs)}")


def coin_costs(snaps, size, gate_fee=TAKER_BP["gate"]):
    """{(venue, coin): median over passes of the leg cost}, only for legs valid in MIN_PASSES passes or more."""
    rows = []
    for s in snaps:
        for v in ("gate", "hyperliquid"):
            fee = gate_fee if v == "gate" else TAKER_BP[v]
            for c, ob in s[v].items():
                cost, filled, hs = leg_cost(ob["bids"], ob["asks"], size, fee)
                mid = (ob["bids"][0][0] + ob["asks"][0][0]) / 2.0 if ob["bids"] and ob["asks"] else np.nan
                rows.append({"pass": s["pass"], "hour_utc": s["started_utc"][11:16], "venue": v, "coin": c,
                             "cost_bp": cost, "filled": filled, "half_spread_bp": hs, "mid": mid})
    t = pd.DataFrame(rows)
    g = t.dropna(subset=["cost_bp"]).groupby(["venue", "coin"]).cost_bp
    med, cnt = g.median(), g.size()
    return {k: float(x) for k, x in med.items() if cnt[k] >= MIN_PASSES}, t


def mid_mismatch(t, table, tol=0.05):
    """Coins whose Gate and Hyperliquid mids, in Binance units, differ by more than tol (a wrong contract)."""
    m = t.groupby(["coin", "venue"]).mid.median().unstack()
    out = []
    if not {"gate", "hyperliquid"} <= set(m.columns):
        return out
    for c, r in m.iterrows():
        if np.isnan(r["gate"]) or np.isnan(r["hyperliquid"]):
            continue
        g = r["gate"] * table.get(c, {}).get("gate", (None, 1))[1]
        h = r["hyperliquid"] * table.get(c, {}).get("hyperliquid", (None, 1))[1]
        if abs(g / h - 1) > tol:
            out.append({"coin": c, "gate_binance_units": g, "hl_binance_units": h})
    return out


def book_block(x, cc, name, th=None):
    """Cost, interval, counts and verdicts of one book at one size."""
    one = name in ONE_LEG_OK
    v_s, c_s, d_s = entry_costs(x, cc, one_leg_ok=one)
    by_v = {}
    for (v, _), val in cc.items():
        by_v.setdefault(v, []).append(val)
    imp = {v: float(np.quantile(vals, IMPUTE_Q)) for v, vals in by_v.items()}
    v_i, c_i, d_i = entry_costs(x, cc, one_leg_ok=one, impute=imp)
    out = {"survivors_bp": float(v_s.mean()) if len(v_s) else np.nan, "imputed_bp": float(v_i.mean()) if len(v_i) else np.nan,
           "imputed_ci90": boot_ci(v_i, c_i), "entries_used": int(len(v_s)), "entries_dropped": int(d_s),
           "impute_bp_by_venue": imp}
    if th is not None:
        for k in ("as_measured", "shrunk"):
            out[f"verdict_{k}"] = verdict(out["imputed_bp"], len(v_s), d_s, th[k])
    return out


def run():
    from lab import venues
    prereg.verify(LANE / "PREREG.md")
    shas = check_inputs(LANE / "PREREG.md")
    print(f"inputs: {len(shas)} matched")
    res_dir = LANE / "results"
    if (res_dir / "summary.json").exists():
        raise SystemExit("results/summary.json exists: run once")
    snaps = [json.load(gzip.open(p)) for p in sorted((LANE / "snapshots").glob("pass*.json.gz"))]
    if len(snaps) != 3:
        raise SystemExit(f"{len(snaps)} passes, 3 required")
    e = pd.read_csv(LANE / "entries.csv", dtype={"year": str})
    res = {"passes": [{"pass": s["pass"], "started_utc": s["started_utc"], "gate": len(s["gate"]),
                       "hyperliquid": len(s["hyperliquid"]), "missing": len(s["missing"]), "errors": len(s["errors"])}
                      for s in snaps], "books": {}}
    tables = {}
    for size in SIZES:
        cc, t = coin_costs(snaps, size)
        tables[size] = t
        cc_alt, _ = coin_costs(snaps, size, GATE_ALT_BP)
        for name in BOOKS:
            x = e[e.book == name]
            th = THRESH.get(name)
            d = res["books"].setdefault(name, {})
            d[str(size)] = book_block(x, cc, name, th)
            d[str(size)]["gate_fee_5bp"] = book_block(x, cc_alt, name, th)["imputed_bp"]
            d[str(size)]["unfilled_share_legs"] = float(1 - t.filled.mean())
            if size == PRIMARY_SIZE and name in DECIDED:
                d["by_year"] = {}
                for y, xy in x.groupby("year"):
                    d["by_year"][y] = book_block(xy, cc, name)["imputed_bp"]
    for name in DECIDED:
        b = res["books"][name]
        b["thresholds"] = THRESH[name]
        b["verdict"] = b[str(PRIMARY_SIZE)]["verdict_" + THRESH[name]["primary"]]
    t = tables[PRIMARY_SIZE]
    res["by_venue_primary"] = {v: {"median_cost_bp": float(g.groupby("coin").cost_bp.median().median()),
                                   "median_half_spread_bp": float(g.groupby("coin").half_spread_bp.median().median()),
                                   "coins": int(g.coin.nunique())} for v, g in t.groupby("venue")}
    res["pass_hours_utc"] = sorted(t.hour_utc.unique().tolist())
    res["mid_mismatch_over_5pct"] = mid_mismatch(t, venues.table()[0])
    res_dir.mkdir(exist_ok=True)
    json.dump(res, open(res_dir / "summary.json", "w"), indent=1, default=float)
    t.to_csv(res_dir / "leg_costs_primary.csv", index=False, lineterminator="\n")
    print(json.dumps(res, indent=1, default=float))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["coins", "fetch", "run"])
    ap.add_argument("--pass", dest="n", type=int)
    a = ap.parse_args(argv)
    if a.cmd == "coins":
        coins()
    elif a.cmd == "fetch":
        if a.n not in (1, 2, 3):
            raise SystemExit("--pass 1, 2 or 3")
        prereg.verify(LANE / "PREREG.md")
        check_inputs(LANE / "PREREG.md")
        fetch(a.n)
    else:
        run()


if __name__ == "__main__":
    main(sys.argv[1:])
