"""M1203 conditional EVT on the Kraken-long / Hyperliquid-short carry legs (docs/reviews/tail_evt_20261222.md).

A risk-model study: it decides no edge and takes no round id. Every series stops at 2026-09-30 23:59 UTC (Kraken,
Hyperliquid and Binance rows from 2026-10-01 are reserved, research/discovery/radar/denylist.csv).

usage:
  python scripts/tail_evt_run.py fetch      # hourly candles + Kraken daily mark + HL meta -> data/tail_evt_20261222/
  python scripts/tail_evt_run.py run        # walk-forward backtest, leverage policy -> docs/reviews/tail_evt_20261222/
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DATA = ROOT / "data" / "tail_evt_20261222"
OUT = ROOT / "docs" / "reviews" / "tail_evt_20261222"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
PANEL = ROOT / "data" / "allvenue_funding" / "panel_bars_daily.parquet"
CUT_MS = 1790812800000            # 2026-10-01T00:00:00Z: nothing at or after it is requested, kept or read
HOURLY_FROM_MS = 1780272000000    # 2026-06-01T00:00:00Z: Hyperliquid serves only its last 5,000 candles
DAILY_FROM_S = 1640995200         # 2022-01-01
KRAKEN = "https://futures.kraken.com/api/charts/v1"
HL = "https://api.hyperliquid.xyz/info"
GAP_S = 0.6                       # <= 2 requests a second per host (UNIT_RULES section 2)


# ---- fetch -----------------------------------------------------------------------------------------------------------

def _get(url, body=None, tries=5):
    data = None if body is None else json.dumps(body).encode()
    for i in range(tries):
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json",
                                                              "User-Agent": "tail-evt-research/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (i + 1))
                continue
            return e.code, None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(2 * (i + 1))
    return -1, None


def _kraken(tick, sym, res, frm_s, to_s, log):
    rows, frm = [], frm_s
    step = 86400 if res == "1d" else 3600
    while frm <= to_s:
        code, d = _get(f"{KRAKEN}/{tick}/{sym}/{res}?from={frm}&to={to_s}")
        time.sleep(GAP_S)
        log.append({"host": "kraken", "tick": tick, "symbol": sym, "res": res, "from": frm, "status": code,
                    "n": len(d.get("candles", [])) if d else 0})
        if not d or not d.get("candles"):
            break
        rows += d["candles"]
        last = int(d["candles"][-1]["time"]) // 1000
        if not d.get("more_candles") or last + step <= frm:
            break
        frm = last + step
    if not rows:
        return None
    df = pd.DataFrame(rows).rename(columns={"time": "t"})
    df["t"] = df.t.astype("int64")
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = df[c].astype(float)
    return df[df.t < CUT_MS].drop_duplicates("t").sort_values("t").reset_index(drop=True)


def _hl(coin, log):
    code, d = _get(HL, {"type": "candleSnapshot", "req": {"coin": coin, "interval": "1h",
                                                          "startTime": HOURLY_FROM_MS, "endTime": CUT_MS - 1}})
    time.sleep(GAP_S)
    log.append({"host": "hyperliquid", "coin": coin, "status": code, "n": len(d) if d else 0})
    if not d:
        return None
    df = pd.DataFrame(d).rename(columns={"t": "t", "o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
    df = df[["t", "open", "high", "low", "close", "volume"]].copy()
    df["t"] = df.t.astype("int64")
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = df[c].astype(float)
    return df[df.t < CUT_MS].drop_duplicates("t").sort_values("t").reset_index(drop=True)


def fetch():
    sym = pd.read_csv(SYMBOLS)
    log_path = DATA / "fetch_log.json"
    log = json.loads(log_path.read_text()) if log_path.exists() else []
    for sub in ("kraken_mark_1d", "kraken_trade_1h", "hl_1h"):
        (DATA / sub).mkdir(parents=True, exist_ok=True)
    if not (DATA / "hl_meta.json").exists():
        code, meta = _get(HL, {"type": "meta"})
        log.append({"host": "hyperliquid", "type": "meta", "status": code})
        uni = [{"name": u["name"], "maxLeverage": u["maxLeverage"], "marginTableId": u.get("marginTableId")}
               for u in (meta or {}).get("universe", [])]
        (DATA / "hl_meta.json").write_text(json.dumps({"retrieved_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                       time.gmtime()), "universe": uni}, indent=1))
        time.sleep(GAP_S)
    to_s = CUT_MS // 1000 - 1
    for _, r in sym.iterrows():
        k, h = str(r.kraken), str(r.hyperliquid)
        jobs = [(DATA / "kraken_mark_1d" / f"{k}.parquet", lambda: _kraken("mark", k, "1d", DAILY_FROM_S, to_s, log)),
                (DATA / "kraken_trade_1h" / f"{k}.parquet",
                 lambda: _kraken("trade", k, "1h", HOURLY_FROM_MS // 1000, to_s, log)),
                (DATA / "hl_1h" / f"{h}.parquet", lambda: _hl(h, log))]
        for path, job in jobs:
            if path.exists():
                continue
            df = job()
            if df is not None and len(df):
                df.to_parquet(path, index=False)
        log_path.write_text(json.dumps(log, indent=0))
    print(f"fetched; log {len(log)} requests, non-200: {sum(1 for x in log if x.get('status') != 200)}")


# ---- analysis --------------------------------------------------------------------------------------------------------

import math  # noqa: E402

from lab import tail_evt as te  # noqa: E402

LEVELS = (0.975, 0.99)
HORIZONS = (1, 3, 7)
OOS_FROM = pd.Timestamp("2024-01-01")
ANCHOR = (pd.Timestamp("2023-12-31") - pd.Timestamp("1970-01-01")).days   # rebalance calendar for k > 1
MIN_TRAIN = 365
HS_WINDOW = 500
FRAC = 0.10
N_PATHS = 2000
SEED = 20261222
MM_KRAKEN = 0.05                     # Kraken EEA Class E level I (docs/archive/answers_20261124.md:8)
MM_HL_DEFAULT = 1 / 6                # Hyperliquid 3x asset when the coin is not in the meta (lab.liquidation)
LIQ_EXTRA = (0.0023 + 0.0012) / 2    # re-entry cost per liquidated notional, as the allocator (scripts/allocate.py:200)
COST = 18.0e-4 + 7.6e-4              # per unit notional traded on both legs (experiments/xfund_eea_fast/FINDINGS.md:45)
CARRY_1X_BP = 1.6867089293733606     # research/allocator/allocation.json, posterior CARRY_KHL m (bp/day at 1x)
CASH_BP, BAR_BP = 1.219, 1.52        # research/allocator/2026-12-22.md (bill), docs/reviews/yields_20261203.md:14
BUFFER = 0.05
CAP = 2.0                            # AMF: 50% initial margin off a PCCA trading platform (eea_yield_20261222.md:99-103)
STATIC = (1.0, 1.5, 2.0)
MODELS = ("evt", "fhs", "hs", "alloc")
X_GRID = np.array([0.10, 0.15, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80])
DAY_MS = 86_400_000


def load_series():
    """{(coin, venue): dict(d, c, h, l)} from the daily panel, rows before 2026-10-01 only (filter at read time)."""
    sym = pd.read_csv(SYMBOLS)
    key = {("kraken", r.kraken): r.key for r in sym.itertuples()}
    key.update({("hyperliquid", r.hyperliquid): r.key for r in sym.itertuples()})
    p = pd.read_parquet(PANEL, columns=["venue", "symbol", "day", "high", "low", "close", "guard"],
                        filters=[("venue", "in", ["kraken", "hyperliquid"]), ("day", "<", CUT_MS)])
    assert p.day.max() < CUT_MS
    p = p[[(v, s) in key for v, s in zip(p.venue, p.symbol)]].copy()
    p["coin"] = [key[(v, s)] for v, s in zip(p.venue, p.symbol)]
    out = {}
    for (coin, venue), g in p.groupby(["coin", "venue"]):
        g = g.sort_values("day")
        g = g[(g.close > 0) & (g.high > 0) & (g.low > 0)]
        d = (g.day.to_numpy() // DAY_MS).astype(int)
        br = np.where(np.diff(d) != 1)[0]
        if len(br):
            g, d = g.iloc[br[-1] + 1:], d[br[-1] + 1:]
        if len(d) < MIN_TRAIN + 31:
            continue
        out[(coin, venue)] = {"d": d, "c": g.close.to_numpy(float), "h": g.high.to_numpy(float),
                              "l": g.low.to_numpy(float)}
    return out


def basket_series(series):
    """Equal-weight basket per venue over the coins quoted on both venues that day: return = mean coin return,
    excursion = mean coin excursion (an upper bound of the account's intraday move); pseudo OHLC from them."""
    frames = {}
    for (coin, venue), s in series.items():
        r, up, dn = moves(s)
        frames[(coin, venue)] = pd.DataFrame({"r": r, "up": up, "dn": dn}, index=s["d"])
    coins = sorted({c for c, v in series if (c, "kraken") in series and (c, "hyperliquid") in series})
    out = {}
    for venue in ("kraken", "hyperliquid"):
        other = "hyperliquid" if venue == "kraken" else "kraken"
        cols = {}
        for f in ("r", "up", "dn"):
            a = pd.concat({c: frames[(c, venue)][f] for c in coins}, axis=1)
            b = pd.concat({c: frames[(c, other)][f] for c in coins}, axis=1).reindex(a.index)
            cols[f] = a.where(b.notna())
        n = cols["r"].notna().sum(axis=1)
        keep = n >= 5
        rb, ub, db = (cols[f].mean(axis=1)[keep] for f in ("r", "up", "dn"))
        d = rb.index.to_numpy()
        br = np.where(np.diff(d) != 1)[0]
        st = br[-1] + 1 if len(br) else 0
        rb, ub, db, d = rb.iloc[st:].to_numpy(), ub.iloc[st:].to_numpy(), db.iloc[st:].to_numpy(), d[st:]
        rb[0] = 0.0
        c = np.cumprod(1 + rb)
        cp = np.r_[c[0], c[:-1]]
        out[("BASKET", venue)] = {"d": d, "c": c, "h": cp * (1 + ub), "l": cp * (1 - db), "n_coins": n[keep].iloc[st:].to_numpy()}
    return out, coins


def moves(s):
    c, h, l = s["c"], s["h"], s["l"]
    return (np.r_[np.nan, c[1:] / c[:-1] - 1], np.r_[np.nan, h[1:] / c[:-1] - 1], np.r_[np.nan, 1 - l[1:] / c[:-1]])


def k_excursions(c, h, l, k):
    """Adverse excursions from the close of day o over days o+1..o+k, and the k-day close return (NaN at the end)."""
    n = len(c)
    up, dn, ret = (np.full(n, np.nan) for _ in range(3))
    if n > k:
        hh = np.lib.stride_tricks.sliding_window_view(h[1:], k).max(axis=1)
        ll = np.lib.stride_tricks.sliding_window_view(l[1:], k).min(axis=1)
        up[:n - k] = hh / c[:n - k] - 1
        dn[:n - k] = 1 - ll / c[:n - k]
        ret[:n - k] = c[k:] / c[:n - k] - 1
    return up, dn, ret


def alloc_tail():
    """The allocator's carry tail as it runs today: P(X >= x) = p0 (x/x0)^-alpha per day, p0 = 1.5 / STRESS_DAYS,
    alpha from R602 (scripts/allocate.py levbook_tail), x0 = 0.242 down / 0.209 up; k days: k p0 (union bound)."""
    from scripts import allocate as alc
    alpha, _ = alc.levbook_tail()
    p0 = 1.5 / alc.STRESS_DAYS

    def make(x0):
        def g(q, k):
            v = x0 * (k * p0 / (1 - q)) ** (1 / alpha)
            return v, v * alpha / (alpha - 1)
        return g
    return {"up": make(alc.BASKET["up"]), "down": make(alc.BASKET["down"])}, alpha, p0


def hs_at(x, idx, q, lag):
    """Historical simulation at each index: the trailing HS_WINDOW values of x ending `lag` before it."""
    v, e = np.full(len(idx), np.nan), np.full(len(idx), np.nan)
    for i, j in enumerate(idx):
        w = x[max(1, j - lag - HS_WINDOW + 1): j - lag + 1]
        w = w[np.isfinite(w)]
        if len(w) >= 100:
            v[i], e[i] = te.empirical_var_es(w, q)
    return v, e


def liq_dist(L, mm, side):
    """Adverse move that liquidates a leg at leverage L (lab.liquidation.iso_liq_move): long (1/L - mm)/(1 - mm),
    short (1/L - mm)/(1 + mm)."""
    m = 1.0 / np.asarray(L, float)
    return np.maximum(m - mm, 0.0) / (1.0 - mm * (1.0 if side == "down" else -1.0))


def walk_forward(s, mm, alloc, rng, diag=None):
    """Expanding-window walk-forward, refit on the first day of each month. Returns {k: DataFrame} of forecasts."""
    d, c, h, l = s["d"], s["c"], s["h"], s["l"]
    r, up, dn = moves(s)
    n = len(d)
    kx = {k: k_excursions(c, h, l, k) for k in HORIZONS}
    xs = {1: {"up": up, "down": dn, "ret": r}}
    for k in HORIZONS[1:]:
        xs[k] = {"up": kx[k][0], "down": kx[k][1], "ret": kx[k][2]}
    first = pd.Timestamp("1970-01-01") + pd.Timedelta(days=int(d[0]))
    months = pd.date_range(max(OOS_FROM, first.normalize().replace(day=1)), "2026-10-01", freq="MS")
    mdays = [(m - pd.Timestamp("1970-01-01")).days for m in months]
    out = {k: [] for k in HORIZONS}
    sgn = {"up": 1.0, "down": -1.0}
    prev_x, grid_sum, grid_n = None, {"up": np.zeros(len(X_GRID)), "down": np.zeros(len(X_GRID))}, 0
    for m0, m1 in zip(mdays[:-1], mdays[1:]):
        i0, i1 = int(np.searchsorted(d, m0)), int(np.searchsorted(d, m1))
        if i1 <= i0 or i0 - 1 < MIN_TRAIN:
            continue
        fit = te.fit_garch(r[1:i0], x0=prev_x)
        prev_x = fit["x"]
        par = (fit["mu"], fit["phi"], fit["omega"], fit["a"], fit["b"])
        _, _, eps_tr, _, _ = te.garch_filter(r[1:i0], par)
        mu, s2, _, mu_nx, s2_nx = te.garch_filter(r[1:i1], par, sigma2_0=float(np.var(eps_tr)))
        MU, S = np.full(i1 + 1, np.nan), np.full(i1 + 1, np.nan)
        MU[2:i1], S[2:i1], MU[i1], S[i1] = mu, np.sqrt(s2), mu_nx, math.sqrt(s2_nx)
        tr = slice(2, i0)
        z, wu, wd = (r[tr] - MU[tr]) / S[tr], (up[tr] - MU[tr]) / S[tr], (dn[tr] + MU[tr]) / S[tr]
        ok = np.isfinite(z) & np.isfinite(wu) & np.isfinite(wd)
        trip = np.column_stack([z[ok], wu[ok], wd[ok]])
        tails = {"up": te.TailModel(wu[ok], FRAC), "down": te.TailModel(wd[ok], FRAC)}
        emp = {"up": wu[ok], "down": wd[ok]}
        if diag is not None:
            diag.append({"m": m0, "par": par, "w": emp, "xi": {sd: (tails[sd].xi, tails[sd].beta) for sd in tails}})
        for k in HORIZONS:
            if k == 1:
                idx = np.arange(i0, i1)            # forecast day j, from the close of j-1
                org = idx - 1
            else:
                o = np.arange(i0 - 1, i1 - 1)
                idx = o[((d[o] - ANCHOR) % k == 0) & (o + k <= n - 1)]
                org = idx
            if not len(idx):
                continue
            for side in ("up", "down"):
                x = xs[k][side][idx]
                rec = {"t": d[idx] if k == 1 else d[idx], "side": side, "x": x, "ret": xs[k]["ret"][idx],
                       "sigma": S[org + 1], "month": m0}
                if k == 1:
                    loc, sc = sgn[side] * MU[idx], S[idx]
                    for q in LEVELS:
                        zq, eq = tails[side].var_es(q)
                        fz, fe = te.empirical_var_es(emp[side], q)
                        rec[f"evt_var_{q}"], rec[f"evt_es_{q}"] = loc + sc * zq, loc + sc * eq
                        rec[f"fhs_var_{q}"], rec[f"fhs_es_{q}"] = loc + sc * fz, loc + sc * fe
                    pl = lambda dist: tails[side].sf((dist - loc) / sc)  # noqa: E731
                    sims = None
                else:
                    sims = {}
                    for mdl, tail in (("evt", tails[side]), ("fhs", None)):
                        sim = te.fhs_excursion(par, np.repeat(r[idx], N_PATHS), np.repeat(S[idx + 1] ** 2, N_PATHS),
                                               trip, k, sgn[side], N_PATHS * len(idx), rng, tail=tail)
                        sims[mdl] = np.sort(sim.reshape(len(idx), N_PATHS), axis=1)
                        for q in LEVELS:
                            j = int(math.floor(q * N_PATHS))
                            rec[f"{mdl}_var_{q}"] = sims[mdl][:, j]
                            rec[f"{mdl}_es_{q}"] = sims[mdl][:, j:].mean(axis=1)
                    pl = lambda dist: (sims["evt"] > np.asarray(dist)[:, None]).mean(axis=1)  # noqa: E731
                for q in LEVELS:
                    rec[f"hs_var_{q}"], rec[f"hs_es_{q}"] = hs_at(xs[k][side], idx, q, k if k > 1 else 1)
                    av, ae = alloc[side](q, k)
                    rec[f"alloc_var_{q}"], rec[f"alloc_es_{q}"] = np.full(len(idx), av), np.full(len(idx), ae)
                lev = te.policy_leverage(rec["evt_es_0.99"], mm, BUFFER, CAP)
                rec["L_dyn"] = lev
                for L, name in ((1.0, "p_1"), (1.5, "p_1.5"), (2.0, "p_2"), (lev, "p_dyn")):
                    dist = liq_dist(np.broadcast_to(L, (len(idx),)), mm, side)
                    rec[name] = pl(dist)
                if k == 1:
                    for i, xg in enumerate(X_GRID):
                        grid_sum[side][i] += float(pl(np.full(len(idx), xg)).sum())
                out[k].append(pd.DataFrame(rec))
        grid_n += i1 - i0
    res = {k: (pd.concat(v, ignore_index=True) if v else pd.DataFrame()) for k, v in out.items()}
    res["grid"] = {sd: grid_sum[sd] / max(grid_n, 1) for sd in grid_sum}
    return res


def hl_mm():
    meta = json.loads((DATA / "hl_meta.json").read_text())
    return {u["name"]: liquidation_rate(u["maxLeverage"]) for u in meta["universe"]}


def liquidation_rate(max_lev):
    from lab import liquidation
    return liquidation.hl_maintenance_rate(max_lev)


def run_forecasts():
    """Walk-forward forecasts for every coin leg and both venue baskets -> data/tail_evt_20261222/derived/."""
    series = load_series()
    baskets, coins = basket_series(series)
    sym = pd.read_csv(SYMBOLS).set_index("key")
    mmh = hl_mm()
    alloc, alpha, p0 = alloc_tail()
    rng = np.random.default_rng(SEED)
    frames, diag_rows, pooled, grids = {k: [] for k in HORIZONS}, [], {}, {}
    todo = sorted(series.items()) + sorted(baskets.items())
    t0 = time.time()
    for i, ((coin, venue), s) in enumerate(todo):
        if venue == "kraken":
            mm = MM_KRAKEN
        elif coin == "BASKET":
            mm = float(np.mean([mmh.get(str(sym.loc[c, "hyperliquid"]), MM_HL_DEFAULT) for c in coins]))
        else:
            mm = mmh.get(str(sym.loc[coin, "hyperliquid"]), MM_HL_DEFAULT)
        diag = []
        res = walk_forward(s, mm, alloc, rng, diag)
        kind = "basket" if coin == "BASKET" else "coin"
        for k in HORIZONS:
            if len(res[k]):
                frames[k].append(res[k].assign(coin=coin, venue=venue, kind=kind, mm=mm))
        if coin == "BASKET":
            grids[venue] = {sd: res["grid"][sd].tolist() for sd in res["grid"]}
        for tag, dd in (("first", diag[:1]), ("last", diag[-1:])):
            for g in dd:
                for sd in ("up", "down"):
                    pooled.setdefault((kind, venue, sd, tag), []).append(g["w"][sd])
                    diag_rows.append({"coin": coin, "venue": venue, "side": sd, "refit": tag, "month": g["m"],
                                      "xi": g["xi"][sd][0], "beta": g["xi"][sd][1], "a": g["par"][3],
                                      "b": g["par"][4], "phi": g["par"][1], "n": len(g["w"][sd])})
        if i % 20 == 0:
            print(f"{i}/{len(todo)} {coin} {venue} {time.time() - t0:.0f}s", flush=True)
    der = DATA / "derived"
    der.mkdir(exist_ok=True)
    for k in HORIZONS:
        pd.concat(frames[k], ignore_index=True).to_parquet(der / f"forecasts_k{k}.parquet", index=False)
    pd.DataFrame(diag_rows).to_csv(der / "refit_params.csv", index=False)
    np.savez_compressed(der / "pooled_w.npz", **{"|".join(k): np.concatenate(v) for k, v in pooled.items()})
    (der / "meta.json").write_text(json.dumps({"alloc_alpha": alpha, "alloc_p0": p0, "basket_coins": coins,
                                               "grid_x": X_GRID.tolist(), "basket_grid_freq": grids,
                                               "n_paths": N_PATHS, "seed": SEED}, indent=1))
    print(f"done {time.time() - t0:.0f}s")



# ---- evaluation ------------------------------------------------------------------------------------------------------

LEGS = {("kraken", "down"): "kraken_long", ("hyperliquid", "up"): "hl_short",
        ("kraken", "up"): "kraken_short", ("hyperliquid", "down"): "hl_long"}


def backtest_rows(f, k):
    rows, zones = [], []
    for (kind, venue, side), g in f.groupby(["kind", "venue", "side"]):
        leg = LEGS[(venue, side)]
        for q in LEVELS:
            ok = np.isfinite(g.x) & np.all([np.isfinite(g[f"{m}_es_{q}"]) for m in MODELS], axis=0)
            gg = g[ok]
            sc = {}
            for m in MODELS:
                v, e, x = gg[f"{m}_var_{q}"].to_numpy(), gg[f"{m}_es_{q}"].to_numpy(), gg.x.to_numpy()
                hit = x > v
                n, nv = len(x), int(hit.sum())
                sc[m] = te.fz0(x, v, e, q)
                row = {"kind": kind, "leg": leg, "k": k, "q": q, "model": m, "n": n, "viol": nv,
                       "rate": nv / n if n else np.nan, "expected": 1 - q,
                       "es_ratio": float(x[hit].mean() / e[hit].mean()) if nv else np.nan,
                       "fz0": float(np.mean(sc[m])), "var_mean": float(v.mean()), "es_mean": float(e.mean())}
                lr, pk = te.kupiec(nv, n, 1 - q)
                row["kupiec_p"] = pk
                if kind == "basket":
                    row["christoffersen_p"] = te.christoffersen(hit[np.argsort(gg.t.to_numpy())])[1]
                else:
                    day = pd.DataFrame({"t": gg.t.to_numpy(), "h": hit, "c": gg.coin.to_numpy()})
                    agg = day.groupby("t").agg(h=("h", "sum"), n=("h", "size"))
                    rate = agg.h.sum() / agg.n.sum()
                    se = math.sqrt(float(((agg.h - rate * agg.n) ** 2).sum())) / agg.n.sum()
                    row["rate_lo"], row["rate_hi"] = rate - 1.96 * se, rate + 1.96 * se
                    pks, pcs = [], []
                    for _, gc in day.groupby("c"):
                        hh = gc.sort_values("t").h.to_numpy()
                        if len(hh) >= 100:
                            pks.append(te.kupiec(int(hh.sum()), len(hh), 1 - q)[1])
                            pcs.append(te.christoffersen(hh)[1])
                    row["series"] = len(pks)
                    row["kupiec_rej"] = float(np.mean(np.array(pks) < 0.05)) if pks else np.nan
                    row["christoffersen_rej"] = float(np.mean(np.array(pcs) < 0.05)) if pcs else np.nan
                rows.append(row)
            for m in ("fhs", "hs", "alloc"):
                d = pd.DataFrame({"t": gg.t.to_numpy(), "d": sc["evt"] - sc[m]}).groupby("t").d.mean()
                z = te.comparative_zone(d.to_numpy(), np.zeros(len(d)))
                zones.append({"kind": kind, "leg": leg, "k": k, "q": q, "standard": m, **z})
    return rows, zones


def interval_book(fl, fs, k, L, mm_l, mm_s, es_col="evt_es_0.99"):
    """One hedged pair (long leg = fl rows, short leg = fs rows, joined on the rebalance origin t), one policy.
    L: a number (static, both legs) or 'dyn' (lab.tail_evt.policy_leverage on es_col) or 'dyn_hs'."""
    j = fl.merge(fs, on="t", suffixes=("_l", "_s")).sort_values("t")
    if not len(j):
        return None
    if isinstance(L, str):
        col = "hs_es_0.99" if L == "dyn_hs" else es_col
        Ll = te.policy_leverage(j[col + "_l"].to_numpy(), mm_l, BUFFER, CAP)
        Ls = te.policy_leverage(j[col + "_s"].to_numpy(), mm_s, BUFFER, CAP)
        pl, ps = (j["p_dyn_l"].to_numpy(), j["p_dyn_s"].to_numpy()) if L == "dyn" else (np.nan, np.nan)
    else:
        Ll = Ls = np.full(len(j), float(L))
        key = {1.0: "p_1", 1.5: "p_1.5", 2.0: "p_2"}[float(L)]
        pl, ps = j[key + "_l"].to_numpy(), j[key + "_s"].to_numpy()
    N, Cl, Cs = te.pair_notional(1.0, Ll, Ls)
    dl, ds = liq_dist(Ll, mm_l, "down"), liq_dist(Ls, mm_s, "up")
    xl, xs = j["x_l"].to_numpy(), j["x_s"].to_numpy()
    liq_l, liq_s = xl >= dl, xs >= ds
    loss_liq = N * (liq_l * (mm_l * (1 - dl)) + liq_s * (mm_s * (1 + ds)))
    loss_extra = N * (liq_l + liq_s) * LIQ_EXTRA
    turn = np.r_[0.0, np.abs(np.diff(N))] * COST
    El = Cl + N * j["ret_l"].to_numpy()
    transfer = np.r_[np.abs(Cl[1:] - El[:-1]), np.nan]
    return pd.DataFrame({"t": j.t.to_numpy(), "L_eff": 2 * N, "Ll": Ll, "Ls": Ls, "liq": liq_l.astype(int) + liq_s,
                         "p_model": pl + ps, "loss_liq": loss_liq, "loss_extra": loss_extra, "turn": turn,
                         "transfer": transfer})


def noise_series():
    d = pd.read_csv(ROOT / "experiments/xfund_eea_v1/results/daily.csv", parse_dates=["date"])
    d = d[d.date < "2026-10-01"]     # Kraken and Hyperliquid reserved from 2026-10-01 (denylist.csv)
    x = d.net_1x.to_numpy()
    return x - x.mean()


def annual_bootstrap(daily_lev, daily_loss, noise, rng, n=20000, block=10, days=365):
    """Annual stake return: sum over 365 days of L_d (carry + noise) - loss_d. (L_d, loss_d) in 10-day blocks of the
    policy path, the carry noise (R275 book, net_1x, de-meaned) in independent 10-day blocks."""
    T, m = len(daily_lev), int(math.ceil(days / block))
    a = (rng.integers(0, T, (n, m))[:, :, None] + np.arange(block)) % T
    b = (rng.integers(0, len(noise), (n, m))[:, :, None] + np.arange(block)) % len(noise)
    a, b = a.reshape(n, -1)[:, :days], b.reshape(n, -1)[:, :days]
    ret = (daily_lev[a] * (CARRY_1X_BP * 1e-4 + noise[b])).sum(axis=1) - daily_loss[a].sum(axis=1)
    return ret


def summarize_policy(books, k, cost_x=1.0):
    """books: list of interval frames (one per pair); per-interval mean across pairs is the equal-weight book."""
    allr = pd.concat(books, ignore_index=True)
    years = sum(len(b) for b in books) * k / 365.0
    book = allr.groupby("t").mean(numeric_only=True)
    loss = (book.loss_liq + cost_x * (book.loss_extra + book.turn)).to_numpy()
    days = len(book) * k
    carry = float((book.L_eff * CARRY_1X_BP).sum() * k / days)
    net = carry - float(loss.sum()) / days * 1e4
    return allr, book, years, carry, net, loss


def policies(f, k, noise, rng, kind):
    out, paths = [], {}
    sel = f[f.kind == kind]
    long_ = sel[(sel.venue == "kraken") & (sel.side == "down")]
    short = sel[(sel.venue == "hyperliquid") & (sel.side == "up")]
    for pol in (1.0, 1.5, 2.0, "dyn", "dyn_hs"):
        books = []
        for coin, gl in long_.groupby("coin"):
            gs = short[short.coin == coin]
            if not len(gs):
                continue
            b = interval_book(gl, gs, k, pol, float(gl.mm.iloc[0]), float(gs.mm.iloc[0]))
            if b is not None and len(b):
                books.append(b)
        if not books:
            continue
        allr, book, years, carry, net, loss = summarize_policy(books, k)
        nets = [summarize_policy(books, k, cx)[4] for cx in (2.0, 3.0)]
        lev_d = np.repeat(book.L_eff.to_numpy(), k)
        loss_d = np.zeros(len(lev_d))
        loss_d[k - 1::k] = loss
        ann = annual_bootstrap(lev_d, loss_d, noise, rng)
        tr = allr.transfer.dropna()
        out.append({"kind": kind, "k": k, "policy": pol if isinstance(pol, str) else f"static_{pol:g}",
                    "pairs": len(books), "pair_years": years, "L_mean": float(allr.L_eff.mean()),
                    "L_p05": float(allr.L_eff.quantile(0.05)), "L_min": float(allr.L_eff.min()),
                    "liq": int(allr.liq.sum()), "liq_per_pair_year": float(allr.liq.sum() / years),
                    "pairs_liquidated": int(sum(b.liq.sum() > 0 for b in books)),
                    "model_liq_per_pair_year": float(allr.p_model.sum() / years) if allr.p_model.notna().all()
                    else np.nan,
                    "transfer_mean_pct": 100 * float(tr.mean()), "transfer_max_pct": 100 * float(tr.max()),
                    "topups_gt5pct_per_year": float((tr > 0.05).sum() / years),
                    "carry_bp_day": carry, "net_bp_day_1x": net, "net_bp_day_2x": nets[0], "net_bp_day_3x": nets[1],
                    "excess_cash_bp_day": net - CASH_BP, "ann_mean_pct": 100 * float(ann.mean()),
                    "loss_1in20_pct": -100 * float(np.quantile(ann, 0.05)),
                    "p_loss_gt20": float((ann <= -0.20).mean())})
        paths[out[-1]["policy"]] = book[["L_eff", "liq"]]
    return out, paths


def allocator_compare(meta):
    """CARRY_KHL annual returns in the allocator's own scenarios at 1x, 1.5x, 2x: its current basket tail against the
    hook fitted to the conditional-EVT basket frequencies (lab.tail_evt.allocator_basket). lab.allocator unchanged."""
    from lab import allocator as al
    from scripts import allocate as alc
    pop = alc.load_population()
    post = alc.posteriors(pop)
    checks = alc.load_checks(None)
    rates = json.loads(alc.RATES.read_text())
    books, shocks, crash, basket, _, _ = alc.build(pop, post, checks, rates, 2000.0)
    g = basket_grid()
    hook = te.allocator_basket(X_GRID, g["kraken"]["down"], g["hyperliquid"]["up"], alc.STRESS_DAYS)
    tails = {"current": basket, "evt_hook": {**basket, **{k: hook[k] for k in ("alpha", "down", "up")}}}
    carry = [b for b in books if b.id == "CARRY_KHL"][0]
    rows = []
    for name, bk in tails.items():
        base = al.scenario_base(books, shocks, crash, bk, S=20000, seed=alc.SEED)
        for L in STATIC:
            r = al.book_returns(carry, base, L)
            xl, xs = al.account_liq_move(L, carry.mm[0], +1), al.account_liq_move(L, carry.mm[1], -1)
            pliq = float(((base["move_down"] >= xl) | (base["move_up"] >= xs)).mean())
            rows.append({"tail": name, "alpha": bk["alpha"], "x0_down": bk["down"], "x0_up": bk["up"], "L": L,
                         "mean_pct": 100 * float(r.mean()), "loss_1in20_pct": -100 * float(np.quantile(r, 0.05)),
                         "p_liq_year": pliq})
    return rows, {**hook, "grid_freq": g}


def basket_grid():
    """Average daily exceedance frequencies of the two venue baskets on X_GRID under the walk-forward conditional
    model (k = 1, closed form; independent of the Monte Carlo seed)."""
    series = load_series()
    baskets, coins = basket_series(series)
    alloc, _, _ = alloc_tail()
    mmh, sym = hl_mm(), pd.read_csv(SYMBOLS).set_index("key")
    mm_h = float(np.mean([mmh.get(str(sym.loc[c, "hyperliquid"]), MM_HL_DEFAULT) for c in coins]))
    out = {}
    for venue, mm in (("kraken", MM_KRAKEN), ("hyperliquid", mm_h)):
        res = walk_forward(baskets[("BASKET", venue)], mm, alloc, np.random.default_rng(SEED))
        out[venue] = {sd: res["grid"][sd].tolist() for sd in res["grid"]}
    return out


def second_source():
    """Daily highs and lows of the panel against (a) hourly candles aggregated to UTC days, 2026-06-01..09-30,
    (b) Kraken's own daily mark candles: down excursions on mark vs trade, 2024-01-01..2026-09-30."""
    sym = pd.read_csv(SYMBOLS)
    p = pd.read_parquet(PANEL, columns=["venue", "symbol", "day", "high", "low", "close"],
                        filters=[("venue", "in", ["kraken", "hyperliquid"]), ("day", "<", CUT_MS)])
    rows, mark = [], []
    for venue, sub, col in (("kraken", "kraken_trade_1h", "kraken"), ("hyperliquid", "hl_1h", "hyperliquid")):
        for s in sym[col]:
            f = DATA / sub / f"{s}.parquet"
            g = p[(p.venue == venue) & (p.symbol == s)]
            if not f.exists() or not len(g):
                continue
            hh = pd.read_parquet(f)
            hh["day"] = hh.t // DAY_MS * DAY_MS
            agg = hh.groupby("day").agg(n=("t", "size"), high=("high", "max"), low=("low", "min"))
            agg = agg[agg.n == 24]
            j = g.merge(agg, left_on="day", right_index=True, suffixes=("", "_h"))
            if len(j):
                rows.append(pd.DataFrame({"venue": venue, "symbol": s, "dh": j.high_h / j.high - 1,
                                          "dl": j.low_h / j.low - 1}))
    for s in sym.kraken:
        f = DATA / "kraken_mark_1d" / f"{s}.parquet"
        g = p[(p.venue == "kraken") & (p.symbol == s)].sort_values("day")
        if not f.exists() or len(g) < 400:
            continue
        mk = pd.read_parquet(f).rename(columns={"t": "day"})
        mk = mk[(mk.day >= 1704067200000) & (mk.day < CUT_MS)]
        g = g.assign(dn=1 - g.low / g.close.shift(1))
        mk = mk.sort_values("day").assign(dn_mark=lambda x: 1 - x.low / x.close.shift(1))
        j = g.merge(mk[["day", "dn_mark"]], on="day").dropna()
        j = j[j.day >= 1704067200000]
        if len(j) >= 300:
            mark.append({"symbol": s, "n": len(j), "q99_trade": float(j.dn.quantile(0.99)),
                         "q99_mark": float(j.dn_mark.quantile(0.99)), "corr": float(j.dn.corr(j.dn_mark)),
                         "oct10_trade": float(j[j.day == 1760054400000].dn.mean()) if (j.day == 1760054400000).any() else np.nan,
                         "oct10_mark": float(j[j.day == 1760054400000].dn_mark.mean()) if (j.day == 1760054400000).any() else np.nan})
    hv = pd.concat(rows, ignore_index=True)
    summ = []
    for venue, g in hv.groupby("venue"):
        summ.append({"venue": venue, "symbols": g.symbol.nunique(), "days": len(g),
                     "high_within_0.5pct": float((g.dh.abs() <= 0.005).mean()),
                     "low_within_0.5pct": float((g.dl.abs() <= 0.005).mean()),
                     "high_med_absdiff_bp": 1e4 * float(g.dh.abs().median()),
                     "low_med_absdiff_bp": 1e4 * float(g.dl.abs().median())})
    return pd.DataFrame(summ), pd.DataFrame(mark)


def evaluate_all():
    OUT.mkdir(parents=True, exist_ok=True)
    der = DATA / "derived"
    meta = json.loads((der / "meta.json").read_text())
    rng = np.random.default_rng(SEED)
    noise = noise_series()
    bt, zs, pol = [], [], []
    for k in HORIZONS:
        f = pd.read_parquet(der / f"forecasts_k{k}.parquet")
        f = f[pd.to_datetime(f.t, unit="D") < "2026-10-01"]
        r, z = backtest_rows(f, k)
        bt += r
        zs += z
        for kind in ("basket", "coin"):
            o, _ = policies(f, k, noise, rng, kind)
            pol += o
    pd.DataFrame(bt).to_csv(OUT / "backtest.csv", index=False, float_format="%.6g")
    pd.DataFrame(zs).to_csv(OUT / "zones.csv", index=False, float_format="%.6g")
    pd.DataFrame(pol).to_csv(OUT / "policy.csv", index=False, float_format="%.6g")
    w = np.load(der / "pooled_w.npz")
    th = []
    for key in w.files:
        kind, venue, side, tag = key.split("|")
        if kind != "coin":
            continue
        for row in te.threshold_diagnostic(w[key]):
            th.append({"venue": venue, "side": side, "refit": tag, "n": len(w[key]), **row})
    pd.DataFrame(th).to_csv(OUT / "threshold.csv", index=False, float_format="%.6g")
    rp = pd.read_csv(der / "refit_params.csv")
    rp.groupby(["venue", "side", "refit"])[["xi", "a", "b", "phi"]].median().to_csv(OUT / "refit_medians.csv",
                                                                                      float_format="%.4g")
    ac, hook = allocator_compare(meta)
    pd.DataFrame(ac).to_csv(OUT / "allocator_hook.csv", index=False, float_format="%.6g")
    ss, mk = second_source()
    ss.to_csv(OUT / "second_source.csv", index=False, float_format="%.6g")
    mk.to_csv(OUT / "kraken_mark_vs_trade.csv", index=False, float_format="%.6g")
    summary = {"alloc_alpha": meta["alloc_alpha"], "hook": hook, "grid_x": X_GRID.tolist(), "basket_coins": len(meta["basket_coins"]),
               "mark_vs_trade": {"q99_trade_median": float(mk.q99_trade.median()),
                                 "q99_mark_median": float(mk.q99_mark.median()),
                                 "oct10_trade_mean": float(mk.oct10_trade.mean()),
                                 "oct10_mark_mean": float(mk.oct10_mark.mean()), "coins": len(mk)}}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print("evaluation written to", OUT)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "fetch":
        fetch()
    elif cmd == "forecast":
        run_forecasts()
    else:
        evaluate_all()
