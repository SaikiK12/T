"""x_sizing_v1 (R871-R873): sizing of the real two-direction Kraken/Hyperliquid carry book (R275's rule, R508's
committed book). Verifies the frozen PREREG first. Every venue-derived row is read before 2026-10-01 only, filtered at
read time: the CSV files are streamed and stop at the first row past the cut (a later row is never parsed), parquet
reads use pyarrow filters on t (research/discovery/radar/denylist.csv).

    OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/run_x_sizing.py   # -> experiments/x_sizing_v1/results/

Step 0 (description): decomposition by direction and mechanism, mixed-account paths from hourly closes, per-side
conditional EVT (lab.tail_evt), REBALANCE's band rule on the mixed accounts. T1 CPPI (M930), T2 G3 pre-positioning,
T3 exact Kelly (M938). The barbell (R874, M934) runs in scripts/allocate.py run --barbell.
"""
import csv
import datetime as dt
import gzip
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lab import carry_sizing as cs  # noqa: E402
from lab import prereg, tail_evt  # noqa: E402
from lab import rebalance as rb  # noqa: E402

LANE = ROOT / "experiments" / "x_sizing_v1"
RES = LANE / "results"
XF = ROOT / "experiments" / "xfund_eea_v1"
TEVT = ROOT / "data" / "tail_evt_20261222"
GAUGES = ROOT / "experiments" / "x_cascade_v1" / "results" / "gauges_coin.csv.gz"
TRANSFERS = ROOT / "research" / "allocator" / "transfer_costs.json"
CUT = "2026-10-01"
CUT_MS = 1790812800000                     # 2026-10-01T00:00:00Z
CUT_DAY = (dt.date(2026, 10, 1) - dt.date(1970, 1, 1)).days
DAY_MS, HOUR_MS = 86_400_000, 3_600_000
MM_K, MM_H = 0.05, 0.1667                  # research/allocator/population.csv CARRY_KHL mm_long / mm_short
LIQ_EXTRA = 0.00175                        # lab.allocator Book.liq_extra default (re-entry per liquidated notional)
I_HL = 3e-4                                # Hyperliquid interest term 0.01%/8 h = 3 bp/day per unit leg notional
COSTS = {"1x": 7e-4, "2x": 14e-4, "3x": 21e-4}
SLOTS = 20
SEED = 20261223
POST_BP = 1.69                             # research/allocator/2026-12-23.md: posterior 1.69 +- 0.70 bp/day
EURUSD = 1.0706638097763062                # research/allocator/external_rates.json eurusd.last_close
FEE_USD = 1.0
STAKE_EUR = 10000.0
N_YEARS = 20000


def read_daily():
    rows = []
    with open(XF / "results" / "daily.csv", newline="") as fh:
        r = csv.reader(fh)
        h = next(r)
        ix = {k: h.index(k) for k in ("day", "date", "gross", "funding", "legs", "held")}
        for row in r:
            if row[ix["date"]] >= CUT:
                break                               # sorted by date: nothing past the cut is parsed
            rows.append({"day": int(row[ix["day"]]), "date": row[ix["date"]], "gross": float(row[ix["gross"]]),
                         "funding": float(row[ix["funding"]]), "legs": float(row[ix["legs"]]),
                         "held": int(row[ix["held"]])})
    assert rows and rows[-1]["date"] < CUT
    return rows


def read_trades(day2date):
    """Trades entered before the cut. gross/funding are parsed only for trades that exit before the cut."""
    out = []
    with open(XF / "results" / "trades.csv", newline="") as fh:
        for row in csv.DictReader(fh):
            e = int(row["entry_day"])
            if e not in day2date:
                continue
            x = int(float(row["exit_day"])) if row["exit_day"] not in ("", "None", "nan") else None
            closed = x is not None and x in day2date
            t = {"coin": row["coin"], "long": row["long"], "short": row["short"], "entry_day": e,
                 "exit_day": x if closed else None, "closed": closed}
            if closed:
                t.update(gross=float(row["gross"]), funding=float(row["funding"]), forced=row["forced"] == "True")
            out.append(t)
    return out


def decompose(trades, ndays, cost):
    """Per direction: price, design, level and cost parts of the closed trades, bp/day of book capital."""
    out = {}
    for name, longv in (("hl_long_kraken_short", "hyperliquid"), ("kraken_long_hl_short", "kraken")):
        ts = [t for t in trades if t["closed"] and t["long"] == longv]
        s_h = +1.0 if longv == "kraken" else -1.0            # +1: HL is the short leg (we receive its interest term)
        days = sum(t["exit_day"] - t["entry_day"] for t in ts)
        fund = sum(t["funding"] for t in ts)
        price = sum(t["gross"] - t["funding"] for t in ts)
        design = s_h * I_HL * days
        k = 1e4 / (2 * SLOTS * ndays)
        out[name] = {"trades": len(ts), "pair_days": days, "price_bp_day": price * k, "funding_bp_day": fund * k,
                     "design_bp_day": design * k, "level_bp_day": (fund - design) * k,
                     "cost_bp_day": -cost * 4 * len(ts) * k,       # 4 leg-sides a trade (2 legs in, 2 out)
                     "net_bp_day": (price + fund - cost * 4 * len(ts)) * k,
                     "win_rate": float(np.mean([t["gross"] > 0 for t in ts])) if ts else None}
    return out


def symbols():
    with open(XF / "symbols.csv", newline="") as fh:
        return {r["key"]: (r["kraken"], r["hyperliquid"]) for r in csv.DictReader(fh)}


def hourly(path, t0):
    t = pq.read_table(path, columns=["t", "close"], filters=[("t", ">=", t0), ("t", "<", CUT_MS)]).to_pandas()
    assert t.empty or t.t.max() < CUT_MS
    return t[t.close > 0].drop_duplicates("t").set_index("t").close


def account_paths(daily, trades, sym, one_direction=False):
    """Daily (R, X) of the Kraken and Hyperliquid accounts per unit of each account's gross notional (1/20 a slot),
    from hourly closes relative to the previous 24:00 UTC close; X = max(0, -min over the day's 24 hourly closes)."""
    d0 = dt.datetime.fromisoformat(daily[0]["date"]).replace(tzinfo=dt.timezone.utc)
    t0 = int(d0.timestamp() * 1000) - HOUR_MS
    grid = np.arange(t0, CUT_MS, HOUR_MS)
    coins = sorted({t["coin"] for t in trades})
    K, H, proxy = {}, {}, []
    for c in coins:
        kr, hl = sym[c]
        k = hourly(TEVT / "kraken_trade_1h" / f"{kr}.parquet", t0).reindex(grid).ffill().bfill().to_numpy()
        hf = TEVT / "hl_1h" / f"{hl}.parquet"
        if hf.exists():
            h = hourly(hf, t0).reindex(grid).ffill().bfill().to_numpy()
        else:
            h, _ = k.copy(), proxy.append(c)
        K[c], H[c] = k, h
    out = {"R_k": [], "X_k": [], "R_h": [], "X_h": [], "n_long_k": [], "n_open": [], "price_pair": []}
    for i, row in enumerate(daily):
        d = row["day"]
        held = [(t["coin"], +1 if (one_direction or t["long"] == "kraken") else -1) for t in trades
                if t["entry_day"] <= d and (t["exit_day"] is None or d < t["exit_day"])]
        base = i * 24                                    # grid[base] = close at 00:00 of the row's date
        vk = np.zeros(24)
        vh = np.zeros(24)
        for c, s in held:
            vk += s * (K[c][base + 1: base + 25] / K[c][base] - 1.0) / SLOTS
            vh += -s * (H[c][base + 1: base + 25] / H[c][base] - 1.0) / SLOTS
        out["R_k"].append(vk[-1]), out["R_h"].append(vh[-1])
        out["X_k"].append(max(0.0, -vk.min())), out["X_h"].append(max(0.0, -vh.min()))
        out["n_long_k"].append(sum(1 for _, s in held if s > 0)), out["n_open"].append(len(held))
        out["price_pair"].append(vk[-1] + vh[-1])
    out = {k: np.array(v, float) for k, v in out.items()}
    out["hl_proxy_coins"] = proxy
    return out


def cond_tail(R, X):
    """AR(1)-GARCH(1,1) on the account's daily return, GPD on the standardized adverse excursion
    w = (X + mu_t) / sigma_t (TailModel frac 0.10). Returns p(x) = mean_t P(X_t >= x) and the fit."""
    try:
        g = tail_evt.fit_garch(R)
        mu, s2, _, _, _ = tail_evt.garch_filter(R, (g["mu"], g["phi"], g["omega"], g["a"], g["b"]))
        sig = np.sqrt(np.maximum(s2, 1e-16))
        w = (X[1:] + mu) / sig
        ok = bool(g["ok"]) and np.isfinite(w).all()
    except Exception:  # noqa: BLE001  (the PREREG fallback)
        ok = False
    if not ok:
        tm = tail_evt.TailModel(X, frac=0.10)
        return (lambda x: float(tm.sf(np.array([x]))[0])), {"kind": "unconditional", "xi": tm.xi, "beta": tm.beta,
                                                             "u": tm.u}
    tm = tail_evt.TailModel(w, frac=0.10)
    p = lambda x: float(np.mean(tm.sf((x + mu) / sig)))  # noqa: E731
    return p, {"kind": "conditional", "garch": {k: g[k] for k in ("mu", "phi", "omega", "a", "b", "ok")},
               "xi": tm.xi, "beta": tm.beta, "u": tm.u, "k": tm.k, "n": tm.n}


def transfer_bp_fn(stake=STAKE_EUR):
    rows = sorted((r["leverage"], r["bp_day"]) for r in json.loads(TRANSFERS.read_text())["rows"]
                  if r["stake_eur"] == stake)
    xs = [0.0] + [x for x, _ in rows]
    ys = [0.0] + [y for _, y in rows]

    slope = (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])

    def f(lv):
        lv = np.asarray(lv, float)
        out = np.where(lv <= xs[-1], np.interp(lv, xs, ys), ys[-1] + slope * (lv - xs[-1]))
        return float(out) if out.ndim == 0 else out
    return f


def liq_dist(f):
    e_k, e_h = rb.centre_split(1.0, f / 2.0, MM_K, MM_H)
    return rb.distance(e_k, f / 2.0, MM_K, -1), rb.distance(e_h, f / 2.0, MM_H, -1)


LGRID = np.round(np.arange(0.0, 3.0001, 0.01), 2)


def jump_tables(p_k, p_h):
    """Per-day liquidation probability and loss of each account on the leverage grid LGRID (0.01 steps)."""
    T = np.zeros((4, len(LGRID)))
    for i, v in enumerate(LGRID):
        if v > 0:
            dk, dh = liq_dist(v)
            T[:, i] = (p_k(dk), p_h(dh), cs.liq_loss(v, MM_K, dk), cs.liq_loss(v, MM_H, dh))
    return T


def policy_years(R, rule, tbp, tables, rng, cost=cs.COST_PER_NOTIONAL):
    """Run a leverage rule on (n, T) bootstrap years with per-day liquidation jumps; return annual simple returns,
    P(any floor breach) and liquidations per year. rule: ('cppi', m, l_max) or ('const', L)."""
    n, T = R.shape
    nav, peak, prev = np.ones(n), np.ones(n), np.zeros(n)
    breach = np.zeros(n, bool)
    liqs = np.zeros(n)
    PK, PH, LK, LH = tables
    for t in range(T):
        floor = 0.9 * peak
        if rule[0] == "cppi":
            lv = np.minimum(np.maximum(rule[1] * (nav - floor), 0.0), rule[2] * nav) / nav
        else:
            lv = np.full(n, float(rule[1]))
        i = np.clip(np.rint(lv * 100).astype(int), 0, len(LGRID) - 1)
        hk, hh = rng.random(n) < PK[i], rng.random(n) < PH[i]
        jump = hk * LK[i] + hh * LH[i]
        liqs += hk.astype(float) + hh
        g = (1.0 - 0.5 * cost * np.abs(lv - prev)) * (1.0 + lv * R[:, t] - tbp(lv) * 1e-4 - jump)
        nav = nav * np.maximum(g, 1e-12)
        breach |= nav < floor
        prev = lv
        peak = np.maximum(peak, nav)
    return nav - 1.0, float(breach.mean()), float(liqs.mean())


def calibrate_m(r, target, tbp, lo=0.5, hi=200.0):
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lv = cs.run_policy(r, cs.cppi_lev(mid, 3.0), transfer_bp=tbp)["lev"].mean()
        lo, hi = (mid, hi) if lv < target else (lo, mid)
    return 0.5 * (lo + hi)


def load_rebalance():
    spec = importlib.util.spec_from_file_location("rebalance_run", ROOT / "scripts" / "rebalance_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def g3_series():
    """{day: {coin: g3}} for t < 2026-10-01 (streamed; the file is sorted by coin, so every row's t is checked
    before its value is parsed)."""
    out = {}
    with gzip.open(GAUGES, "rt", newline="") as fh:
        r = csv.reader(fh)
        h = next(r)
        ic, it, ig = h.index("coin"), h.index("t"), h.index("g3")
        for row in r:
            t = int(float(row[it]))
            if t >= CUT_DAY or row[ig] == "":
                continue
            out.setdefault(t, {})[row[ic]] = float(row[ig])
    return out


def triggers(days, held_coins, g3):
    """True on day t when the median G3 of held_coins(t) is above the trailing 365-day 90th percentile of the all-coin
    median (at least 60 prior values)."""
    mkt = {t: float(np.median(list(v.values()))) for t, v in g3.items() if v}
    keys = sorted(mkt)
    out = []
    for t in days:
        prior = [mkt[k] for k in keys if t - 365 <= k < t]
        cs_ = [g3.get(t, {}).get(c) for c in held_coins(t)]
        cs_ = [x for x in cs_ if x is not None]
        out.append(len(prior) >= 60 and bool(cs_) and float(np.median(cs_)) > float(np.quantile(prior, 0.9)))
    return np.array(out)


def main():
    prereg.verify(LANE / "PREREG.md")
    RES.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    daily = read_daily()
    day2date = {r["day"]: r["date"] for r in daily}
    trades = read_trades(day2date)
    n = len(daily)
    assert all(b["day"] - a["day"] == 1 for a, b in zip(daily, daily[1:])), "daily rows must be consecutive"
    gross = np.array([r["gross"] for r in daily])
    fund = np.array([r["funding"] for r in daily])
    legs = np.array([r["legs"] for r in daily])
    months = np.array([r["date"][:7] for r in daily])
    summ = {"window": [daily[0]["date"], daily[-1]["date"]], "days": n, "trades_entered": len(trades),
            "trades_closed": sum(t["closed"] for t in trades),
            "direction_counts": {v: sum(t["long"] == v for t in trades) for v in ("hyperliquid", "kraken")}}

    # ---- Step 0: decomposition ----
    r1 = {k: cs.book_return(gross, legs, 1.0, c) for k, c in COSTS.items()}
    summ["book_bp_day"] = {k: 1e4 * float(v.mean()) for k, v in r1.items()}
    summ["book_price_bp_day"] = 1e4 * float(((gross - fund) / (2 * SLOTS)).mean())
    summ["book_funding_bp_day"] = 1e4 * float((fund / (2 * SLOTS)).mean())
    summ["decomposition_closed_trades_2x"] = decompose(trades, n, COSTS["2x"])

    # ---- Step 0: mixed accounts and their tails ----
    sym = symbols()
    acc = account_paths(daily, trades, sym)
    one = account_paths(daily, trades, sym, one_direction=True)
    pp = (gross - fund) / SLOTS
    summ["data_check_price_part_corr"] = float(np.corrcoef(acc["price_pair"], pp)[0, 1])
    summ["data_check_price_part_mean_bp"] = [1e4 * float(acc["price_pair"].mean()), 1e4 * float(pp.mean())]
    summ["hl_proxy_coins"] = acc["hl_proxy_coins"]
    summ["kraken_long_share_mean"] = float(np.mean(acc["n_long_k"] / np.maximum(acc["n_open"], 1)))
    tails = {}
    for name, a in (("mixed", acc), ("one_direction", one)):
        p_k, fk = cond_tail(a["R_k"], a["X_k"])
        p_h, fh = cond_tail(a["R_h"], a["X_h"])
        tails[name] = {"p": (p_k, p_h), "fit": {"kraken": fk, "hl": fh},
                       "x99": {"kraken": float(np.quantile(a["X_k"], 0.99)), "hl": float(np.quantile(a["X_h"], 0.99))},
                       "xmax": {"kraken": float(a["X_k"].max()), "hl": float(a["X_h"].max())},
                       "sd_R": {"kraken": float(a["R_k"].std()), "hl": float(a["R_h"].std())}}
        tails[name]["p_liq_per_year"] = {str(f): {"kraken": 365 * p_k(liq_dist(f)[0]), "hl": 365 * p_h(liq_dist(f)[1])}
                                         for f in (1.0, 1.5, 2.0, 3.0)}
    summ["tails"] = {k: {kk: vv for kk, vv in v.items() if kk != "p"} for k, v in tails.items()}
    summ["liq_distance"] = {str(f): liq_dist(f) for f in (1.0, 1.5, 2.0, 3.0)}
    fixed = FEE_USD / (STAKE_EUR * EURUSD)
    band = []
    for name, a in (("mixed", acc), ("one_direction", one)):
        for L in (1.0, 1.5, 2.0, 3.0):
            sk = -1 if name == "mixed" else +1
            o = cs.replay_mixed(a["R_k"], a["X_k"], a["R_h"], a["X_h"], L, MM_K, MM_H, fixed=fixed, side_k=sk)
            band.append({"book": name, "L": L, "transfers_per_year": 365 * o["transfers"] / n, "liq": o["liq"],
                         "near_days": o["near"], "closest": o["closest"], "fee_bp_day": 1e4 * o["cost"] / n})
    summ["band_rule_real_book"] = band

    # ---- T1: CPPI ----
    tbp = transfer_bp_fn()
    p_k, p_h = tails["mixed"]["p"]
    tables = jump_tables(p_k, p_h)
    t1 = {"policies": [], "tests": []}
    boot = cs.block_bootstrap_years(r1["2x"], np.random.default_rng(SEED), N_YEARS)

    def evaluate(label, lev_fn, rule, r):
        path = cs.run_policy(r, lev_fn, transfer_bp=tbp)
        st = cs.path_stats(path["log"], months)
        yr, pbreach, liqy = policy_years(boot if r is r1["2x"] else cs.block_bootstrap_years(
            r, np.random.default_rng(SEED), N_YEARS), rule, tbp, tables, np.random.default_rng(SEED + 1))
        st.update(policy=label, mean_lev=float(path["lev"].mean()), breaches=len(path["breaches"]),
                  q99_loss_1y=float(np.quantile(-yr, 0.99)), q95_loss_1y=float(np.quantile(-yr, 0.95)),
                  p_breach_1y=pbreach, liq_per_year=liqy, switch_cost_bp_day=1e4 * float(np.mean(
                      0.5 * cs.COST_PER_NOTIONAL * np.abs(np.diff(np.concatenate([[0.0], path["lev"]]))))))
        return st, path

    for cost in ("1x", "2x", "3x"):
        r = r1[cost]
        pv = {}
        for m in (3, 4):
            st, path = evaluate(f"cppi_m{m}", cs.cppi_lev(m, 3.0), ("cppi", m, 3.0), r)
            Lm = float(path["lev"].mean())
            sc, pc = evaluate(f"const_matched_m{m}", cs.const_lev(Lm), ("const", Lm), r)
            d = path["log"] - pc["log"]
            se = tail_evt.newey_west_se(d, lags=10)
            tt = float(d.mean() / se) if se > 0 else 0.0
            pv[m] = 1 - __import__("scipy").stats.norm.cdf(tt)
            t1["policies"] += [{**st, "cost": cost}, {**sc, "cost": cost}]
            t1["tests"].append({"cost": cost, "m": m, "mean_lev": Lm, "diff_elog_bp_day": 1e4 * float(d.mean()),
                                "nw_t": tt, "p_one_sided": float(pv[m]), "q99_cppi": st["q99_loss_1y"],
                                "q99_const": sc["q99_loss_1y"]})
        # Holm over m 3, 4: adjusted p(1) = 2 p(1), p(2) = max(adjusted p(1), p(2))
        lo, hi = sorted(pv, key=pv.get)
        adj = {lo: min(1.0, 2 * pv[lo])}
        adj[hi] = min(1.0, max(adj[lo], pv[hi]))
        for tst in t1["tests"]:
            if tst["cost"] == cost:
                tst["p_holm"] = float(adj[tst["m"]])
        for L in (1.0, 1.25, 1.5, 2.0):
            st, _ = evaluate(f"const_{L:g}", cs.const_lev(L), ("const", L), r)
            t1["policies"].append({**st, "cost": cost})
            if cost == "2x":
                m_L = calibrate_m(r, L, tbp)
                sc, _ = evaluate(f"cppi_matched_L{L:g}_m{m_L:.1f}", cs.cppi_lev(m_L, 3.0), ("cppi", m_L, 3.0), r)
                t1["policies"].append({**sc, "cost": cost, "m_calibrated": m_L})
    prim = [x for x in t1["tests"] if x["cost"] == "2x"]
    t1["verdict"] = "PASS0" if any(x["p_holm"] <= 0.05 and x["q99_cppi"] <= x["q99_const"] for x in prim) else "NULL0"

    # ---- T2: G3 pre-positioning ----
    g3 = g3_series()
    ddays = [(dt.date.fromisoformat(r["date"]) - dt.date(1970, 1, 1)).days for r in daily]
    held = {r["day"]: [t["coin"] for t in trades if t["entry_day"] <= r["day"] and
                       (t["exit_day"] is None or r["day"] < t["exit_day"])] for r in daily}
    dd2day = dict(zip(ddays, [r["day"] for r in daily]))
    trig_real = triggers(ddays, lambda t: held[dd2day[t]], g3)
    t2 = {"real_trigger_days": int(trig_real.sum()), "rows": []}
    for L in (1.5, 2.0, 3.0):
        for pol, trig in (("band", None), ("band+G3", trig_real)):
            o = cs.replay_mixed(acc["R_k"], acc["X_k"], acc["R_h"], acc["X_h"], L, MM_K, MM_H, fixed=fixed,
                                trigger=trig)
            t2["rows"].append({"book": "real_mixed", "L": L, "policy": pol, "near_days": o["near"], "liq": o["liq"],
                               "transfers_per_year": 365 * o["transfers"] / n, "pre": o["pre"],
                               "closest": o["closest"]})
    rbm = load_rebalance()
    marks = rbm.load_kraken_mark()
    mmh = rbm.hl_mm()
    coins, bdays, bars, mm_s = rbm.basket(marks, mmh)
    bd = (np.asarray(bdays) // DAY_MS).astype(int)
    sel = bd >= (dt.date(2024, 1, 1) - dt.date(1970, 1, 1)).days
    bd, bars = bd[sel], bars[sel]
    # bar t is the daily mark candle opened at 00:00 of day bd[t] (close vs the previous candle's close); the gauge
    # known at its start (24:00 of bd - 1) is CASCADE's row t = bd
    start_day = bd
    trig_b = triggers(list(start_day), lambda t: coins, g3)
    t2["basket"] = {"coins": coins, "days": int(len(bd)), "mm_hl": mm_s, "trigger_days": int(trig_b.sum()),
                    "window": [str(dt.date(1970, 1, 1) + dt.timedelta(days=int(start_day[0]))),
                               str(dt.date(1970, 1, 1) + dt.timedelta(days=int(start_day[-1])))]}
    for L in (1.5, 2.0, 3.0):
        for pol, trig in (("band", None), ("band+G3", trig_b)):
            o = cs.replay_mixed(bars[:, 0], bars[:, 1], -bars[:, 2], bars[:, 3], L, MM_K, mm_s, fixed=fixed,
                                trigger=trig, side_k=+1, side_h=-1)
            t2["rows"].append({"book": "one_direction_basket", "L": L, "policy": pol, "near_days": o["near"],
                               "liq": o["liq"], "transfers_per_year": 365 * o["transfers"] / len(bd), "pre": o["pre"],
                               "closest": o["closest"]})

    def cut(book):
        b = {x["policy"]: x for x in t2["rows"] if x["book"] == book and x["L"] == 2.0}
        nb, ng = b["band"]["near_days"], b["band+G3"]["near_days"]
        return {"near_band": nb, "near_g3": ng, "cut": (1 - ng / nb) if nb else None,
                "liq_ok": b["band+G3"]["liq"] <= b["band"]["liq"],
                "extra_transfers": b["band+G3"]["transfers_per_year"] - b["band"]["transfers_per_year"]}
    cr, cb = cut("real_mixed"), cut("one_direction_basket")
    ok_b = cb["cut"] is not None and cb["cut"] >= 0.25 and cb["liq_ok"] and cb["extra_transfers"] < 12
    ok_r = cr["near_band"] < 5 or (cr["cut"] is not None and cr["cut"] >= 0.25 and cr["liq_ok"]
                                   and cr["extra_transfers"] < 12)
    t2.update(test_real=cr, test_basket=cb, real_is_monitor=cr["near_band"] < 5,
              verdict="PASS0" if ok_b and ok_r else "NULL0")

    # ---- T3: exact Kelly ----
    f_grid = np.round(np.arange(0.0, 3.0001, 0.01), 2)
    t3 = {}
    for label, x in (("posterior", r1["2x"] - r1["2x"].mean() + POST_BP * 1e-4), ("in_sample", r1["2x"])):
        tm = tail_evt.TailModel(-x, frac=0.10)
        g = np.random.default_rng(SEED)
        draws = -tm.smooth(-x[g.integers(0, len(x), 200_000)], g)
        uk, uh = g.random(len(draws)), g.random(len(draws))

        def jumps(f, uk=uk, uh=uh):
            if f <= 0:
                return 0.0
            dk, dh = liq_dist(f)
            return (uk < p_k(dk)) * cs.liq_loss(f, MM_K, dk) + (uh < p_h(dh)) * cs.liq_loss(f, MM_H, dh)
        fs, gs = cs.kelly_exact(draws, f_grid, jumps=jumps)
        f0, g0 = cs.kelly_exact(x, f_grid)
        boot_x = x[np.random.default_rng(SEED).integers(0, len(x), 200_000)]
        fj, _ = cs.kelly_exact(boot_x, f_grid, jumps=jumps)          # post hoc: jumps without the GPD splice
        curve = cs.kelly_curve(draws, f_grid, jumps=jumps)
        t3[label] = {"mean_bp_day": 1e4 * float(x.mean()), "sd_bp_day": 1e4 * float(x.std()),
                     "f_star": fs, "half_kelly": fs / 2, "growth_bp_day_at_f_star": 1e4 * gs,
                     "f_star_empirical_only": f0, "f_star_jumps_no_gpd_posthoc": fj,
                     "mu_over_var": cs.mu_over_var(x), "min_draw": float(draws.min()),
                     "growth_bp_day_at": {str(f): 1e4 * float(curve[int(round(f * 100))]) for f in (1.0, 1.5, 2.0, 3.0)},
                     "gpd_left": {"xi": tm.xi, "beta": tm.beta, "u": tm.u}, "allocator_leverage": 2.0}
    t3["verdict"] = "CAP" if t3["posterior"]["half_kelly"] < 2.0 else "SUPPORT"

    summ.update(T1=t1, T2=t2, T3=t3)
    (RES / "summary.json").write_text(json.dumps(summ, indent=1, default=float) + "\n")
    with open(RES / "accounts_daily.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["date", "R_kraken", "X_kraken", "R_hl", "X_hl", "kraken_longs", "open", "R1_kraken", "X1_kraken",
                    "R1_hl", "X1_hl", "g3_trigger"])
        for i, r in enumerate(daily):
            w.writerow([r["date"]] + [f"{v:.8g}" for v in (acc["R_k"][i], acc["X_k"][i], acc["R_h"][i], acc["X_h"][i])]
                       + [int(acc["n_long_k"][i]), int(acc["n_open"][i])]
                       + [f"{v:.8g}" for v in (one["R_k"][i], one["X_k"][i], one["R_h"][i], one["X_h"][i])]
                       + [int(trig_real[i])])
    print(json.dumps({"T1": t1["tests"], "T1_verdict": t1["verdict"], "T2": t2["rows"], "T2_verdict": t2["verdict"],
                      "T3": t3, "tails": summ["tails"], "decomp": summ["decomposition_closed_trades_2x"],
                      "check": [summ["data_check_price_part_corr"], summ["data_check_price_part_mean_bp"]]},
                     indent=1, default=float))


if __name__ == "__main__":
    main()
