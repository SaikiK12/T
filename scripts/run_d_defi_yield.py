"""R752 d_defi_yield_v1: does holding blue-chip USD stablecoin lending (Aave v3, Compound v3, Sky/Spark savings,
Morpho vaults, Fluid on Ethereum, Arbitrum and Base), passively or by a weekly trailing-yield rotation, beat the
3-month T-bill and the lab's 1.52 bp/day bar after gas, swap and peg costs and a smart-contract loss haircut (M1052)?

The rule (experiments/d_defi_yield_v1/PREREG.md):
- universe: the pools of data/defi_yields/pools.csv with role 'selected' or 'selected+reference' (the rule in
  scripts/fetch_defi_yields.py); a pool is eligible on day d if its DefiLlama row dated d-1 has tvlUsd >= 50e6 and a
  non-null rate field, and its first row is at least 90 days before d;
- daily return of a pool on d = rate(d-1) / 100 / 365 (rate = apyBase in the primary, apy in the secondary; the last
  non-null value of d-1..d-8 if the d-1 row lacks one, else 0) + the USD price change of its underlying
  (P(d) / P(d-1) - 1, prices forward-filled);
- cash on d = DGS3MO(d-1) / 100 / 365, forward-filled over days without a print;
- T1: equal weight over the eligible pools, set on the window's first day and on the first day of each month;
  T2: on the first day and every Monday, the single eligible pool with the highest mean rate over d-7..d-1 (at least 5
  values; ties to the lower pool id);
- cost of each move, in USD on a 2,000 USD stake (2,000 EUR at the lab's parity convention): gas = 4 x the chain's
  growthepie median transaction cost that day per transaction (open a pool 2 tx, close 1, resize 1; a bridge 1 tx
  on each chain whose weight changes; a swap 1 tx at the Ethereum price) + 3 bp of the amount moved between
  underlyings; the stake starts and ends in USDC; 2x and 3x scale all of it;
- smart-contract haircut 0.5%/yr (0.137 bp/day) subtracted every day (reported without it too);
- verdict per trial on 2025-12-01..2026-11-30 (decide()).

usage: python scripts/run_d_defi_yield.py run      (once; refuses if results/.read_started exists)
"""
import csv
import hashlib
import json
import math
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments" / "d_defi_yield_v1"
DATA = ROOT / "data" / "defi_yields"

VERDICT = (date(2025, 12, 1), date(2026, 11, 30))
DISCOVERY = (date(2023, 1, 1), date(2025, 11, 30))
TVL_MIN = 50e6
MIN_HISTORY = 90                       # days between a pool's first row and d
STALE_MAX = 7                          # a missing d-1 rate may use a value up to 7 days older (d-8)
LOOKBACK, MIN_LOOKBACK_OBS = 7, 5      # T2's trailing mean
STAKE_USD = 2000.0                     # 2,000 EUR at parity (docs/reviews/yields_20261203.md:8-9)
GAS_MULT = 4.0                         # a lending transaction ~ 4 median transactions (assumed, PREREG)
SWAP_BP = 3.0
HAIRCUT_YR = 0.005
HAIRCUT = HAIRCUT_YR / 365             # 0.137 bp/day
COSTS = (1, 2, 3)
NW_LAG = 10
T_PASS, BAND_BP, BAR_BP = 2.0, 0.2, 1.52
CASH_REF_BP = 1.13
CHAIN = {"Ethereum": "ethereum", "Arbitrum": "arbitrum", "Base": "base"}
SUSDE_POOL = "66985a81-9c51-46ca-9977-42b4fe7bc6df"
EPS = 1e-12
TX_OPEN, TX_CLOSE, TX_RESIZE = 2, 1, 1


# ---- data -----------------------------------------------------------------------------------------------------------

class Pool:
    """One pool's history: rows {date: (tvlUsd, apyBase, apy)} and metadata."""

    def __init__(self, pid, chain, under, project="", symbol="", rows=None):
        self.id, self.chain, self.under, self.project, self.symbol = pid, chain, under, project, symbol
        self.rows = dict(rows or {})
        self.first = min(self.rows) if self.rows else None

    def value(self, d, field):
        r = self.rows.get(d)
        if r is None:
            return None
        v = r[1] if field == "apyBase" else r[2]
        return None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v)


def eligible(pool, d, field="apyBase"):
    """Point in time: the row dated d-1 has tvlUsd >= 50e6 and a rate, and the first row is >= 90 days before d."""
    prev = d - timedelta(days=1)
    r = pool.rows.get(prev)
    if r is None or pool.first is None or (d - pool.first).days < MIN_HISTORY:
        return False
    return r[0] is not None and float(r[0]) >= TVL_MIN and pool.value(prev, field) is not None


def rate(pool, d, field="apyBase"):
    """Rate (% a year) that accrues on d: the value dated d-1, else the latest of d-2..d-8; None if none."""
    for k in range(1, STALE_MAX + 2):
        v = pool.value(d - timedelta(days=k), field)
        if v is not None:
            return v
    return None


def accrual(rate_pct):
    """Daily simple accrual of a rate in % a year."""
    return 0.0 if rate_pct is None else rate_pct / 100.0 / 365.0


def trailing_mean(pool, d, field="apyBase"):
    vals = [pool.value(d - timedelta(days=k), field) for k in range(1, LOOKBACK + 1)]
    vals = [v for v in vals if v is not None]
    return float(np.mean(vals)) if len(vals) >= MIN_LOOKBACK_OBS else None


def ffill_daily(points, first, last):
    """{date: value} for every day first..last, each the latest point on or before it (None before the first)."""
    keys = sorted(points)
    out, i, cur = {}, 0, None
    d = first
    while d <= last:
        while i < len(keys) and keys[i] <= d:
            cur = points[keys[i]]
            i += 1
        out[d] = cur
        d += timedelta(days=1)
    return out


def peg(prices, d):
    """USD price change of a stablecoin on d from forward-filled daily prices {date: price}."""
    p0, p1 = prices.get(d - timedelta(days=1)), prices.get(d)
    if not p0 or not p1:
        return 0.0
    return p1 / p0 - 1.0


def cash(dgs, d):
    """T-bill accrual on d: DGS3MO of d-1 (forward-filled: a weekend or holiday uses the last print) / 100 / 365."""
    v = dgs.get(d - timedelta(days=1))
    return 0.0 if v is None else v / 100.0 / 365.0


def susde_daily(apy_pct):
    """M481: DefiLlama annualises sUSDe's latest payment with weekly compounding; the inverse, as a daily rate."""
    return 52.0 * ((1.0 + apy_pct / 100.0) ** (1.0 / 52.0) - 1.0) / 365.0


# ---- costs ----------------------------------------------------------------------------------------------------------

def tx_usd(gas, chain, d):
    """USD of one lending transaction on a chain on d: GAS_MULT x growthepie's median transaction cost."""
    v = gas[CHAIN[chain]].get(d)
    if v is None:
        raise SystemExit(f"no gas cost for {chain} on {d}")
    return GAS_MULT * v


def _by(weights, pools, key):
    out = {}
    for p, w in weights.items():
        k = getattr(pools[p], key)
        out[k] = out.get(k, 0.0) + w
    return out


def transition(old, new, pools, gas, d):
    """Cost of moving from weights old to new on d. {} is the wallet (USDC, on whichever chain is needed).
    Returns {usd, gas_usd, swap_usd, tx}."""
    if old == new:
        return {"usd": 0.0, "gas_usd": 0.0, "swap_usd": 0.0, "tx": 0}
    g, tx = 0.0, 0
    for p in sorted(set(old) | set(new)):
        o, n = old.get(p, 0.0), new.get(p, 0.0)
        k = TX_OPEN if (o <= EPS < n) else TX_CLOSE if (n <= EPS < o) else TX_RESIZE if abs(n - o) > EPS else 0
        if k:
            g += k * tx_usd(gas, pools[p].chain, d)
            tx += k
    if old and new:                                     # money moves between chains only between two positions
        oc, nc = _by(old, pools, "chain"), _by(new, pools, "chain")
        for c in sorted(set(oc) | set(nc)):
            if abs(oc.get(c, 0.0) - nc.get(c, 0.0)) > EPS:
                g += tx_usd(gas, c, d)
                tx += 1
    ou = _by(old, pools, "under")
    nu = _by(new, pools, "under")
    ou["USDC"] = ou.get("USDC", 0.0) + max(0.0, 1.0 - sum(old.values()))
    nu["USDC"] = nu.get("USDC", 0.0) + max(0.0, 1.0 - sum(new.values()))
    turnover = 0.5 * sum(abs(ou.get(u, 0.0) - nu.get(u, 0.0)) for u in set(ou) | set(nu))
    swap = SWAP_BP / 1e4 * turnover * STAKE_USD
    for u in sorted(ou):
        if nu.get(u, 0.0) < ou[u] - EPS:
            g += tx_usd(gas, "Ethereum", d)
            tx += 1
    return {"usd": g + swap, "gas_usd": g, "swap_usd": swap, "tx": tx}


# ---- trials ---------------------------------------------------------------------------------------------------------

def t1_weights(pools, d, field, exclude=()):
    el = sorted(p for p in pools if p not in exclude and eligible(pools[p], d, field))
    return {p: 1.0 / len(el) for p in el}


def t2_weights(pools, d, field, exclude=()):
    best, score = None, None
    for p in sorted(pools):
        if p in exclude or not eligible(pools[p], d, field):
            continue
        m = trailing_mean(pools[p], d, field)
        if m is not None and (score is None or m > score):
            best, score = p, m
    return {best: 1.0} if best else {}


def rebalance_day(trial, d, start):
    if d == start:
        return True
    return d.day == 1 if trial == "T1" else d.weekday() == 0


def simulate(trial, start, end, pools, prices, dgs, gas, field="apyBase", exclude=()):
    """Daily rows: date, weights, gross (accrual + peg), cost_usd, cash, switch, tx, stale (held pools with no rate)."""
    pick = t1_weights if trial == "T1" else t2_weights
    w, out = {}, []
    d = start
    while d <= end:
        c = {"usd": 0.0, "gas_usd": 0.0, "swap_usd": 0.0, "tx": 0}
        switched = False
        if rebalance_day(trial, d, start):
            new = pick(pools, d, field, exclude)
            c = transition(w, new, pools, gas, d)
            switched = new != w
            w = new
        gross, stale = 0.0, 0
        for p, x in w.items():
            r = rate(pools[p], d, field)
            stale += r is None
            gross += x * (accrual(r) + peg(prices[pools[p].under], d))
        gross += max(0.0, 1.0 - sum(w.values())) * peg(prices["USDC"], d)
        if d == end:                                      # leave to the wallet in USDC
            e = transition(w, {}, pools, gas, d)
            c = {k: c[k] + e[k] for k in c}
        out.append({"date": d, "weights": dict(w), "gross": gross, "cost_usd": c["usd"], "gas_usd": c["gas_usd"],
                    "swap_usd": c["swap_usd"], "tx": c["tx"], "switch": switched, "cash": cash(dgs, d),
                    "stale": stale})
        d += timedelta(days=1)
    return out


def series(rows, m, haircut=True):
    """(net, excess) daily arrays at cost multiple m."""
    net = np.array([r["gross"] - (HAIRCUT if haircut else 0.0) - m * r["cost_usd"] / STAKE_USD for r in rows])
    return net, net - np.array([r["cash"] for r in rows])


# ---- statistics and verdict -----------------------------------------------------------------------------------------

def nw_t(x, lag=NW_LAG):
    from lab.stats import newey_west_t
    return newey_west_t(np.asarray(x, dtype=float), lag)[2]


def decide(ex2_bp, t2, net2_bp, ex1_bp, t1):
    """Frozen verdict. ex2/net2 at 2x with the haircut, ex1 at 1x with the haircut, all in bp/day; t's Newey-West."""
    def ok(t):
        return t is not None and not math.isnan(t)
    if ex2_bp > 0 and ok(t2) and t2 >= T_PASS and net2_bp >= BAR_BP:
        return "PASS"
    if ex1_bp < 0 and ok(t1) and t1 <= -T_PASS:
        return "FAIL"
    if abs(ex2_bp) <= BAND_BP or not ok(t2) or t2 < T_PASS:
        return "CASH-LIKE"
    return "ABOVE-CASH"


REGISTRY_LABEL = {"PASS": "PASS", "FAIL": "FAIL", "CASH-LIKE": "NULL", "ABOVE-CASH": "PARTIAL"}


def max_drawdown(r):
    eq = np.cumprod(1.0 + np.asarray(r, dtype=float))
    return float((eq / np.maximum.accumulate(eq) - 1.0).min()) if len(eq) else float("nan")


def _r(x, n=4):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), n)


def block(rows, haircut=True):
    """Statistics of one simulated path at 1x, 2x, 3x (bp/day, %/yr, NW t)."""
    out = {"days": len(rows)}
    for m in COSTS:
        net, ex = series(rows, m, haircut)
        out[f"{m}x"] = {"net_bp_day": _r(net.mean() * 1e4), "net_pct_yr": _r(net.mean() * 365 * 100, 3),
                        "excess_bp_day": _r(ex.mean() * 1e4), "excess_pct_yr": _r(ex.mean() * 365 * 100, 3),
                        "excess_t": _r(nw_t(ex), 3), "net_t": _r(nw_t(net), 3)}
    out["cash_bp_day"] = _r(np.mean([r["cash"] for r in rows]) * 1e4)
    out["gross_bp_day"] = _r(np.mean([r["gross"] for r in rows]) * 1e4)
    return out


def summarize(rows, pools, label_rule=True):
    s = {"haircut": block(rows, True), "no_haircut": block(rows, False)}
    years = sorted({r["date"].year for r in rows})
    s["by_year"] = {str(y): block([r for r in rows if r["date"].year == y], True) for y in years}
    net1, ex1 = series(rows, 1, True)
    s["switches"] = int(sum(r["switch"] for r in rows))
    s["tx"] = int(sum(r["tx"] for r in rows))
    s["cost_usd_1x"] = _r(sum(r["cost_usd"] for r in rows), 2)
    s["gas_usd_1x"] = _r(sum(r["gas_usd"] for r in rows), 2)
    s["swap_usd_1x"] = _r(sum(r["swap_usd"] for r in rows), 2)
    s["cost_bp_day_1x"] = _r(sum(r["cost_usd"] for r in rows) / STAKE_USD / len(rows) * 1e4)
    s["stale_pool_days"] = int(sum(r["stale"] for r in rows))
    s["max_drawdown_net1"] = _r(max_drawdown(net1), 6)
    s["max_drawdown_excess1_cum_bp"] = _r((np.cumsum(ex1) - np.maximum.accumulate(np.cumsum(ex1))).min() * 1e4, 2)
    k = int(np.argmin(net1))
    s["worst_day_net1"] = {"date": str(rows[k]["date"]), "bp": _r(net1[k] * 1e4, 2)}
    s["days_net1_negative"] = int((net1 < 0).sum())
    held = {}
    for r in rows:
        for p in r["weights"]:
            held[p] = held.get(p, 0) + 1
    s["pool_days_held"] = dict(sorted(held.items(), key=lambda kv: -kv[1]))
    s["pools_by_month"] = {}
    for r in rows:
        if r["date"].day == 1 or r is rows[0]:
            s["pools_by_month"][str(r["date"])] = len(r["weights"])
    if label_rule:
        h = s["haircut"]
        s["verdict"] = decide(h["2x"]["excess_bp_day"], h["2x"]["excess_t"], h["2x"]["net_bp_day"],
                              h["1x"]["excess_bp_day"], h["1x"]["excess_t"])
    return s


def pool_contributions(rows, pools, prices, field="apyBase"):
    """{pool: sum over days of weight x (accrual + peg)}: each pool's share of the gross."""
    out = {}
    for r in rows:
        for p, x in r["weights"].items():
            v = x * (accrual(rate(pools[p], r["date"], field)) + peg(prices[pools[p].under], r["date"]))
            out[p] = out.get(p, 0.0) + v
    return out


def peg_events(prices, start, end, lo=0.995, jump_bp=50.0):
    """Days in [start, end] with a stablecoin price below lo or a daily change beyond jump_bp."""
    ev = []
    for u, px in sorted(prices.items()):
        d = start
        while d <= end:
            p = px.get(d)
            ch = peg(px, d) * 1e4
            if p is not None and (p < lo or abs(ch) > jump_bp):
                ev.append({"symbol": u, "date": str(d), "price": _r(p, 5), "change_bp": _r(ch, 2)})
            d += timedelta(days=1)
    return ev


# ---- inputs ---------------------------------------------------------------------------------------------------------

def check_hashes(prereg):
    pairs = re.findall(r"\|\s*`([^`]+)`\s*\|\s*([0-9a-f]{64})\s*\|", Path(prereg).read_text(encoding="utf-8"))
    if not pairs:
        raise SystemExit("no input hashes in the PREREG")
    for path, digest in pairs:
        got = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"{path} changed since the freeze: {got} != {digest}")
    return pairs


def check_data(folder, provenance):
    p = json.loads(Path(provenance).read_text())
    want = {f["path"]: f["sha256"] for f in p["file_hashes"]}
    have = {str(x.relative_to(folder)): hashlib.sha256(x.read_bytes()).hexdigest()
            for x in sorted(Path(folder).rglob("*")) if x.is_file()}
    if have != want:
        raise SystemExit(f"{folder} differs from {provenance}: {sorted(set(have.items()) ^ set(want.items()))[:4]}")


def load(data=DATA, gas_csv=ROOT / "data" / "gas_costs" / "gas.csv", last=date(2026, 12, 21)):
    """(pools, susde, prices, dgs, gas): the universe, the sUSDe reference pool, forward-filled daily prices by
    symbol, forward-filled DGS3MO, gas by chain."""
    import pandas as pd
    sys.path.insert(0, str(ROOT))
    from scripts.fetch_defi_yields import NATIVE
    meta = pd.read_csv(data / "pools.csv")
    pn = pd.read_parquet(data / "panel.parquet")
    rows = {}
    for t in pn.itertuples(index=False):
        rows.setdefault(t.pool, {})[t.date.date()] = (
            None if pd.isna(t.tvlUsd) else float(t.tvlUsd),
            None if pd.isna(t.apyBase) else float(t.apyBase),
            None if pd.isna(t.apy) else float(t.apy))
    pools, susde = {}, None
    for m in meta.itertuples(index=False):
        if m.pool == SUSDE_POOL:
            susde = Pool(m.pool, m.chain, "USDe", m.project, m.symbol, rows.get(m.pool))
            continue
        if m.role not in ("selected", "selected+reference"):
            continue
        under = json.loads(m.underlyingTokens)
        if len(under) != 1 or under[0].lower() not in NATIVE[m.chain]:
            raise SystemExit(f"pool {m.pool}: underlying {under} is not one native stablecoin")
        pools[m.pool] = Pool(m.pool, m.chain, NATIVE[m.chain][under[0].lower()], m.project, m.symbol,
                             rows.get(m.pool))
    pr = pd.read_parquet(data / "prices.parquet")
    first = date(2020, 1, 1)
    prices = {s: ffill_daily({d.date(): float(p) for d, p in zip(g["date"], g["price"])}, first, last)
              for s, g in pr.groupby("symbol")}
    tb = pd.read_csv(data / "dgs3mo.csv").dropna()
    dgs = ffill_daily({date.fromisoformat(d): float(v) for d, v in zip(tb["date"], tb["dgs3mo"])}, first, last)
    g = pd.read_csv(gas_csv)
    gas = {c: ffill_daily({date.fromisoformat(d): float(v) for d, v in zip(x["date"], x["median_usd"])}, first, last)
           for c, x in g.groupby("chain")}
    return pools, susde, prices, dgs, gas


def susde_rows(susde, prices, dgs, start, end):
    out = []
    d = start
    while d <= end:
        r = rate(susde, d)
        out.append({"date": d, "weights": {}, "gross": (susde_daily(r) if r is not None else 0.0)
                    + peg(prices["USDe"], d), "cost_usd": 0.0, "gas_usd": 0.0, "swap_usd": 0.0, "tx": 0,
                    "switch": False, "cash": cash(dgs, d), "stale": int(r is None)})
        d += timedelta(days=1)
    return out


def trial_report(trial, window, pools, prices, dgs, gas):
    rows = simulate(trial, *window, pools, prices, dgs, gas)
    s = summarize(rows, pools)
    s["registry_label"] = REGISTRY_LABEL[s["verdict"]]
    contrib = pool_contributions(rows, pools, prices)
    tot = sum(contrib.values())
    if contrib:
        top = max(contrib, key=contrib.get)
        s["largest_pool"] = {"pool": top, "project": pools[top].project, "chain": pools[top].chain,
                             "symbol": pools[top].symbol, "share_of_gross": _r(contrib[top] / tot if tot else None)}
        rest = simulate(trial, *window, pools, prices, dgs, gas, exclude=(top,))
        s["without_largest_pool"] = summarize(rest, pools)
        del s["without_largest_pool"]["by_year"]
    rew = simulate(trial, *window, pools, prices, dgs, gas, field="apy")
    s["with_rewards"] = summarize(rew, pools)
    del s["with_rewards"]["by_year"]
    s["no_peg_excess_bp_day_2x"] = _r((series(rows, 2)[1].mean()
                                      - np.mean([sum(x * peg(prices[pools[p].under], r["date"])
                                                     for p, x in r["weights"].items())
                                                 + max(0.0, 1 - sum(r["weights"].values())) * peg(prices["USDC"],
                                                                                                    r["date"])
                                                 for r in rows])) * 1e4)
    return rows, s


def write_daily(path, rows_by_window, pools):
    cols = ["window", "date", "holding", "n_pools", "gross_bp", "cost_usd_1x", "tx", "switch", "cash_bp", "stale"] + \
           [f"net{m}_bp" for m in COSTS] + [f"excess{m}_bp" for m in COSTS]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        for name, rows in rows_by_window.items():
            nets = {m: series(rows, m) for m in COSTS}
            for i, r in enumerate(rows):
                hold = (next(iter(r["weights"])) if len(r["weights"]) == 1 else
                        "basket" if r["weights"] else "wallet")
                row = {"window": name, "date": str(r["date"]), "holding": hold, "n_pools": len(r["weights"]),
                       "gross_bp": _r(r["gross"] * 1e4), "cost_usd_1x": _r(r["cost_usd"], 4), "tx": r["tx"],
                       "switch": int(r["switch"]), "cash_bp": _r(r["cash"] * 1e4), "stale": r["stale"]}
                for m in COSTS:
                    row[f"net{m}_bp"] = _r(nets[m][0][i] * 1e4)
                    row[f"excess{m}_bp"] = _r(nets[m][1][i] * 1e4)
                w.writerow(row)


PROV = (("defi_yields", "defi_yields"), ("gas_costs", "gas_costs"))


def run():
    from lab.prereg import verify
    prereg = LANE / "PREREG.md"
    sha = verify(prereg)
    check_hashes(prereg)
    for d, p in PROV:
        check_data(ROOT / "data" / d, ROOT / "docs" / "provenance" / f"{p}.json")
    res = LANE / "results"
    res.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(res / ".read_started", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit("results/.read_started exists: this lane runs once")
    pools, susde, prices, dgs, gas = load()
    doc = {"prereg_sha256": sha, "verdict_window": [str(x) for x in VERDICT],
           "discovery_window": [str(x) for x in DISCOVERY], "universe": len(pools), "stake_usd": STAKE_USD,
           "gas_mult": GAS_MULT, "swap_bp": SWAP_BP, "haircut_bp_day": _r(HAIRCUT * 1e4), "bar_bp_day": BAR_BP,
           "cash_ref_bp_day": CASH_REF_BP, "trials": {}, "susde_reference": {}}
    for t in ("T1", "T2"):
        byw = {}
        doc["trials"][t] = {}
        for name, win in (("verdict", VERDICT), ("discovery", DISCOVERY)):
            rows, s = trial_report(t, win, pools, prices, dgs, gas)
            byw[name] = rows
            doc["trials"][t][name] = s
        write_daily(res / f"daily_{t}.csv", byw, pools)
    for name, win in (("verdict", VERDICT), ("discovery", DISCOVERY)):
        start = max(win[0], susde.first + timedelta(days=1))
        rows = susde_rows(susde, prices, dgs, start, win[1])
        s = summarize(rows, pools, label_rule=False)
        s["window"] = [str(start), str(win[1])]
        doc["susde_reference"][name] = s
    doc["peg_events"] = {n: peg_events(prices, *w) for n, w in (("verdict", VERDICT), ("discovery", DISCOVERY))}
    doc["verdict"] = {t: doc["trials"][t]["verdict"]["verdict"] for t in ("T1", "T2")}
    doc["registry_label"] = {t: REGISTRY_LABEL[v] for t, v in doc["verdict"].items()}
    for d, p in PROV:
        check_data(ROOT / "data" / d, ROOT / "docs" / "provenance" / f"{p}.json")
    (res / "summary.json").write_text(json.dumps(doc, indent=1, default=str) + "\n")
    lines = report(doc)
    for s in lines:
        print(s)
    (res / "run.log").write_text("\n".join(lines) + "\n")


def report(doc):
    lines = [f"universe {doc['universe']} pools; verdict {doc['verdict_window']}, discovery {doc['discovery_window']}"]
    for t in ("T1", "T2"):
        for name in ("verdict", "discovery"):
            s = doc["trials"][t][name]
            h = s["haircut"]
            lines.append(f"{t} {name}: " + "; ".join(
                f"{m}x net {h[f'{m}x']['net_bp_day']} bp/day ({h[f'{m}x']['net_pct_yr']}%/yr) excess "
                f"{h[f'{m}x']['excess_bp_day']} (t {h[f'{m}x']['excess_t']})" for m in COSTS)
                + f"; cash {h['cash_bp_day']}; switches {s['switches']}, cost 1x {s['cost_usd_1x']} USD; rule "
                  f"{s['verdict']}")
    for name in ("verdict", "discovery"):
        s = doc["susde_reference"][name]["haircut"]["1x"]
        lines.append(f"sUSDe reference {name}: net {s['net_bp_day']} bp/day, excess {s['excess_bp_day']} "
                     f"(t {s['excess_t']})")
    lines.append(f"VERDICT T1 {doc['verdict']['T1']} T2 {doc['verdict']['T2']} (registry {doc['registry_label']})")
    return lines


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    if len(sys.argv) == 2 and sys.argv[1] == "run":
        run()
    else:
        sys.exit(__doc__)
