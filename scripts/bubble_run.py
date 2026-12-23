"""R890-R896 x_bubble_v1: real-time LPPLS confidence indicator (lab/lppls.py) against 30-day crashes and rebounds of
BTC, ETH and six alts (daily) and BTC, ETH (4-hour), vs volatility, run-up and R800 trend baselines; a de-risking
long book; a 2x/1x carry cap on CASCADE's book (experiments/x_bubble_v1/PREREG.md).
Reads only rows before 2026-10-01 (filters at read time). Writes experiments/x_bubble_v1/results/.
Run:  OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/bubble_run.py power            (labels only; pre-freeze)
      OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/bubble_run.py indicator 1d BTC   (resumable, cached)
      OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/bubble_run.py stats
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import lppls  # noqa: E402
from lab import prereg  # noqa: E402
from lab import registry  # noqa: E402

LANE = ROOT / "experiments" / "x_bubble_v1"
OUT = LANE / "results"
LONGHIST = Path("/projects/sandbox/wt-classics/data/e_longhist")   # R800's data (docs/provenance/e_longhist.json)
K1H = ROOT / "data" / "klines_1h"
CUT_DAY = "2026-10-01"
CUT_MS = 1790812800000                       # 2026-10-01T00:00:00Z
DAILY = {"BTC": "bitstamp_BTCUSD", "ETH": "coinbase_ETHUSD", "BNB": "binance_BNBUSDT", "XRP": "binance_XRPUSDT",
         "ADA": "binance_ADAUSDT", "DOGE": "binance_DOGEUSDT", "LINK": "binance_LINKUSDT", "LTC": "binance_LTCUSDT"}
H4 = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
WIN = {"1d": list(range(40, 361, 20)), "4h": list(range(60, 541, 30))}
START, LAST_IND, LAST_SCORED, STEP = "2019-01-01", "2026-09-29", "2026-08-31", 3
HZ, DD, RU = 30, 0.20, 0.25
C_STAR = 0.10
DESC_C = (0.05, 0.10, 0.20, 0.30)
B_BOOT, BLOCK_DAYS = 2000, 90
P_PASS = 0.025
SEED = 20261223
SPOT_COST = {1: 12e-4, 2: 24e-4, 3: 36e-4}   # one-way per unit turnover (R800 PREREG "Costs")
CASH_BP, BAR_BP = 1.13, 1.52


# ---- data ----------------------------------------------------------------------------------------------------------
def daily_close(asset):
    t = pq.read_table(LONGHIST / f"{DAILY[asset]}.parquet", columns=["day", "close"],
                      filters=[("day", "<", CUT_DAY)]).to_pandas()
    s = pd.Series(t.close.to_numpy(float), index=pd.to_datetime(t.day)).sort_index()
    s = s[~s.index.duplicated()]
    s = s[s > 0]
    return s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="D"))


def h4_close(asset):
    t = pq.read_table(K1H / f"{H4[asset]}.parquet", columns=["t", "close"], filters=[("t", "<", CUT_MS)]).to_pandas()
    s = pd.Series(t.close.to_numpy(float), index=pd.to_datetime(t.t, unit="ms")).sort_index()
    s = s[~s.index.duplicated()]
    full = s.reindex(pd.date_range(s.index.min().floor("D"), s.index.max(), freq="h"))
    blk = full.groupby(full.index.floor("4h"))
    c = blk.last().where(blk.count() == 4)          # a 4h bar needs all four hourly closes
    return c


def series(asset, freq):
    return daily_close(asset) if freq == "1d" else h4_close(asset)


def daily_from(asset, freq):
    """Daily closes used for events, baselines and books: the daily series itself, or the 4h series at 24:00."""
    if freq == "1d":
        return daily_close(asset)
    c = h4_close(asset)
    d = c[c.index.hour == 20]
    d.index = d.index.floor("D")
    return d.reindex(pd.date_range(d.index.min(), d.index.max(), freq="D"))


def dates():
    return pd.date_range(START, LAST_IND, freq=f"{STEP}D")


# ---- indicator -------------------------------------------------------------------------------------------------------
def indicator(freq, asset):
    OUT.mkdir(parents=True, exist_ok=True)
    cache = OUT / f"ind_{freq}_{asset}.csv"
    if cache.exists():
        return pd.read_csv(cache, parse_dates=["date"])
    s = series(asset, freq)
    lp = np.log(s.to_numpy())
    idx = s.index
    wins = WIN[freq]
    nmax = max(wins)
    rows, t0 = [], time.time()
    for d in dates():
        pos = int(idx.searchsorted(d + pd.Timedelta(days=1), side="left")) - 1   # last bar closing by 24:00 of d
        if pos + 1 < nmax:
            continue
        y = lp[pos - nmax + 1:pos + 1][::-1]
        if not np.isfinite(y).all():
            continue
        cp, cn, fit = lppls.confidence(y, wins)
        pos_q, neg_q = lppls.qualified(fit)
        rows.append({"date": d, "ci_pos": cp, "ci_neg": cn, "n_pos": int(pos_q.sum()), "n_neg": int(neg_q.sum()),
                     "med_d_pos": float(np.median(fit["d"][pos_q])) if pos_q.any() else np.nan,
                     "share_Bneg": float((fit["B"] < 0).mean())})
    out = pd.DataFrame(rows)
    out.to_csv(cache, index=False)
    print(f"{freq} {asset}: {len(out)} dates in {time.time() - t0:.0f}s", flush=True)
    return out


# ---- events and baselines (daily closes; past data only for scores) --------------------------------------------------
def events(c):
    """crash_t: min over s in (t, t+30] of P_s / max_{t<=u<=s} P_u <= 0.8; rebound_t: max P_s / min P_u >= 1.25."""
    p = c.to_numpy()
    n = len(p)
    crash, reb = np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n - HZ):
        w = p[i:i + HZ + 1]
        if not np.isfinite(w).all():
            continue
        crash[i] = float(np.min(w / np.maximum.accumulate(w)) <= 1 - DD)
        reb[i] = float(np.max(w / np.minimum.accumulate(w)) >= 1 + RU)
    return pd.DataFrame({"crash": crash, "rebound": reb}, index=c.index)


def baselines(c):
    lr = np.log(c).diff()
    vol = lr.rolling(30, min_periods=30).std() * np.sqrt(365)
    runup = np.log(c / c.shift(90))
    trend = sum((c / c.shift(L) - 1 > 0).astype(float).where(c.shift(L).notna()) for L in (20, 60, 120)) / 3
    return pd.DataFrame({"vol": vol, "runup": runup, "trend": trend}, index=c.index)


def panel(freq):
    assets = DAILY if freq == "1d" else H4
    parts = []
    for a in assets:
        ind = indicator(freq, a).set_index("date")
        c = daily_from(a, freq)
        ev, bl = events(c), baselines(c)
        df = ind.join(ev, how="left").join(bl, how="left")
        df["asset"] = a
        parts.append(df.reset_index().rename(columns={"index": "date"}))
    p = pd.concat(parts, ignore_index=True)
    return p[p.date <= LAST_SCORED]


# ---- inference ---------------------------------------------------------------------------------------------------
def auc(score, y):
    ok = np.isfinite(score) & np.isfinite(y)
    s, y = score[ok], y[ok]
    n1 = y.sum()
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(s)
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def block_draws(n_dates, block, rng, b=B_BOOT):
    """Circular block bootstrap over calendar positions; returns b index arrays of length n_dates."""
    nb = int(np.ceil(n_dates / block))
    starts = rng.integers(0, n_dates, size=(b, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n_dates
    return idx.reshape(b, -1)[:, :n_dates]


def boot_rows(p, rng):
    """Row index arrays for each bootstrap draw (blocks of 90 calendar days, the same blocks for every asset)."""
    ud = np.sort(p.date.unique())
    pos = np.searchsorted(ud, p.date.to_numpy())
    by = [np.flatnonzero(pos == i) for i in range(len(ud))]
    draws = block_draws(len(ud), BLOCK_DAYS // STEP, rng)
    return [np.concatenate([by[i] for i in d]) for d in draws]


def auc_test(p, ylab, scores, main, rng):
    p = p[np.isfinite(p[list(scores) + [ylab]].to_numpy(float)).all(axis=1)]   # the same rows for every score
    y = p[ylab].to_numpy()
    sc = {k: p[k].to_numpy(float) for k in scores}
    est = {k: auc(v, y) for k, v in sc.items()}
    draws = boot_rows(p, rng)
    bs = {k: np.array([auc(v[r], y[r]) for r in draws]) for k, v in sc.items()}
    others = [k for k in sc if k != main]
    best = max(others, key=lambda k: est[k])
    diff = bs[main] - np.max(np.vstack([bs[k] for k in others]), axis=0)
    pr = float(np.mean(diff <= 0))
    out = {"n": int(np.isfinite(y).sum()), "events": int(np.nansum(y)), "base_rate": float(np.nanmean(y)),
           "auc": est, "auc_ci95": {k: [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]
                                    for k, v in bs.items()},
           "best_baseline": best, "d_auc_vs_best": est[main] - est[best],
           "d_auc_ci95": [float(np.nanpercentile(diff, 2.5)), float(np.nanpercentile(diff, 97.5))],
           "p_one_sided": pr}
    return out


def warn_table(p, ylab, col, rng):
    y = p[ylab].to_numpy()
    draws = boot_rows(p, rng)
    rows = []
    for c in DESC_C:
        w = (p[col].to_numpy() >= c - 1e-12).astype(float)
        ok = np.isfinite(y)

        def pr(r):
            yy, ww = y[r], w[r]
            k = np.isfinite(yy)
            yy, ww = yy[k], ww[k]
            prec = yy[ww == 1].mean() if ww.sum() else np.nan
            rec = ww[yy == 1].mean() if yy.sum() else np.nan
            return prec, rec, yy.mean()
        est = pr(np.arange(len(y)))
        bs = np.array([pr(r) for r in draws[:500]])
        rows.append({"c": c, "warn_share": float(w[ok].mean()), "warnings": int(w[ok].sum()),
                     "precision": est[0], "recall": est[1], "base_rate": est[2],
                     "prec_lo": float(np.nanpercentile(bs[:, 0], 2.5)), "prec_hi": float(np.nanpercentile(bs[:, 0], 97.5)),
                     "rec_lo": float(np.nanpercentile(bs[:, 1], 2.5)), "rec_hi": float(np.nanpercentile(bs[:, 1], 97.5)),
                     "lift": est[0] / est[2] if est[2] else np.nan})
    return pd.DataFrame(rows)


# ---- books -------------------------------------------------------------------------------------------------------
def in_force(dates_ind, flag, days, hold=HZ):
    """1 on day t when a warning dated d (computed at the close of d) satisfies d + 2 <= t <= d + 1 + hold."""
    out = pd.Series(0.0, index=days)
    for d in dates_ind[flag]:
        out.loc[d + pd.Timedelta(days=2):d + pd.Timedelta(days=1 + hold)] = 1.0
    return out


def book(rets, weights, cost):
    """R800's portfolio arithmetic: W_i,d = w_i,d / N_d over eligible coins, turnover vs drifted weights, cash at 0."""
    R = rets.fillna(0.0)
    elig = weights.notna() & rets.notna()
    N = elig.sum(axis=1).replace(0, np.nan)
    W = weights.where(elig, 0.0).div(N, axis=0).fillna(0.0)
    gross = (W * R).sum(axis=1)
    Wp = W.shift(1).fillna(0.0)
    drift = Wp * (1 + R.shift(1).fillna(0.0))
    drift = drift.div((1 + gross.shift(1).fillna(0.0)), axis=0)
    turn = (W - drift).abs().sum(axis=1)
    return gross - cost * turn, turn


def sharpe(x):
    return float(x.mean() / x.std(ddof=1) * np.sqrt(365)) if x.std(ddof=1) > 0 else np.nan


def stats_book(freq, p, rng):
    assets = list(DAILY if freq == "1d" else H4)
    days = pd.date_range(pd.Timestamp(START) + pd.Timedelta(days=2), "2026-09-30", freq="D")
    rets, wl, wa, wt = {}, {}, {}, {}
    for a in assets:
        c = daily_close(a)                               # spot daily closes carry the position in both books
        r = c.pct_change().reindex(days)
        rets[a] = r
        q = p[p.asset == a].sort_values("date")
        q_all = indicator(freq, a).sort_values("date")
        live = in_force(pd.DatetimeIndex(q_all.date), (q_all.ci_pos >= C_STAR - 1e-12).to_numpy(), days)
        first = q_all.date.min() + pd.Timedelta(days=2)
        el = pd.Series(np.where(days >= first, 1.0, np.nan), index=days)
        wa[a] = el
        wl[a] = el * (1 - live)
        tr = baselines(c)["trend"].shift(2).reindex(days)  # R800: signal at close t, held over day t+2
        wt[a] = el * tr
    R = pd.DataFrame(rets)
    res, series_ = [], {}
    for name, w in (("always_long", wa), ("lppls_derisk", wl), ("trend_r800", wt)):
        W = pd.DataFrame(w)
        for cx, cost in SPOT_COST.items():
            net, turn = book(R, W, cost)
            net = net[W.notna().any(axis=1)]
            series_[(name, cx)] = net
            cum = (1 + net).cumprod()
            m30 = (1 + net).rolling(30).apply(np.prod, raw=True) - 1
            res.append({"freq": freq, "book": name, "cost_x": cx, "days": len(net), "mean_bp_day": net.mean() * 1e4,
                        "sharpe": sharpe(net), "maxdd": float((cum / cum.cummax() - 1).min()),
                        "worst_30d": float(m30.min()), "skew_30d": float(m30.skew()),
                        "turnover_day": float(turn.reindex(net.index).mean()),
                        "exposure": float(W.reindex(net.index).mean(axis=1).mean())})
    tests = {}
    n = len(series_[("always_long", 2)])
    draws = block_draws(n, BLOCK_DAYS, rng)
    for cmp_ in ("always_long", "trend_r800"):
        a_ = series_[("lppls_derisk", 2)].to_numpy()
        b_ = series_[(cmp_, 2)].reindex(series_[("lppls_derisk", 2)].index).to_numpy()
        est = sharpe(pd.Series(a_)) - sharpe(pd.Series(b_))
        bs = np.array([sharpe(pd.Series(a_[d])) - sharpe(pd.Series(b_[d])) for d in draws])
        tests[cmp_] = {"d_sharpe_2x": est, "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                       "p_one_sided": float(np.mean(bs <= 0)),
                       "d_mean_bp_2x": float((a_ - b_).mean() * 1e4)}
    return pd.DataFrame(res), tests


# ---- carry cap on CASCADE's book (b) -----------------------------------------------------------------------------
def carry_cap(rng):
    from scripts import cascade_run as cr
    from scripts import tail_evt_run as ter
    f = cr.outcomes()
    coin = f[f.kind == "coin"]
    long_, short = coin[coin.kr == 1], coin[coin.kr == 0]
    q = indicator("1d", "BTC")
    epoch = pd.Timestamp("1970-01-01")
    days = pd.date_range("2023-12-01", "2026-09-30", freq="D")
    flag = ((q.ci_pos >= C_STAR - 1e-12) | (q.ci_neg >= C_STAR - 1e-12)).to_numpy()
    live = in_force(pd.DatetimeIndex(q.date), flag, days)
    live.index = (live.index - epoch).days
    out = []
    for name in ("static_1", "static_2", "lppls_cap"):
        bk = []
        for c, gl in long_.groupby("coin"):
            gs = short[short.coin == c]
            if not len(gs):
                continue
            j = gl.merge(gs, on="t", suffixes=("_l", "_s")).sort_values("t")
            if not len(j):
                continue
            t = j.t.to_numpy()
            if name == "static_1":
                L = np.full(len(j), 1.0)
            elif name == "static_2":
                L = np.full(len(j), 2.0)
            else:
                L = np.where(live.reindex(t).fillna(0.0).to_numpy() > 0, 1.0, 2.0)
            bk.append(cr.book_frame(j, L, L, float(gl.mm.iloc[0]), float(gs.mm.iloc[0])))
        allr, bkk, years, carry, net, loss = ter.summarize_policy(bk, 1)
        nets = [ter.summarize_policy(bk, 1, cx)[4] for cx in (2.0, 3.0)]
        out.append({"policy": name, "pairs": len(bk), "pair_days": len(allr), "L_mean": float(allr.L_eff.mean()),
                    "share_1x": float((allr.L_eff < 1.5).mean()), "liq": int(allr.liq.sum()),
                    "carry_bp_day": carry, "net_bp_day_1x": net, "net_bp_day_2x": nets[0], "net_bp_day_3x": nets[1]})
    return pd.DataFrame(out), float(live.mean())


# ---- power (labels only, before the freeze) ----------------------------------------------------------------------
def power():
    rng = np.random.default_rng(SEED)
    out = {}
    for freq, assets in (("1d", DAILY), ("4h", H4)):
        rows = []
        for a in assets:
            c = daily_from(a, freq)
            ev = events(c)
            first = c.first_valid_index() + pd.Timedelta(days=(360 if freq == "1d" else 90))
            dd = [d for d in dates() if d >= max(first, pd.Timestamp(START)) and d <= pd.Timestamp(LAST_SCORED)]
            e = ev.reindex(dd)
            e["asset"], e["date"] = a, dd
            rows.append(e)
        p = pd.concat(rows, ignore_index=True).dropna(subset=["crash"])
        res = {}
        for lab in ("crash", "rebound"):
            y = p[lab].to_numpy()
            ep = int(sum(((g[lab].diff().fillna(g[lab]) == 1).sum()) for _, g in p.groupby("asset")))
            # null score: AR(1) phi 0.9 per asset (a persistent indicator with no information)
            sims = []
            for _ in range(200):
                z = np.concatenate([pd.Series(rng.normal(size=len(g))).ewm(alpha=0.1).mean().to_numpy()
                                    for _, g in p.groupby("asset", sort=False)])
                sims.append(auc(z, y))
            sd_null = float(np.std(sims))
            res[lab] = {"rows": int(len(y)), "events": int(y.sum()), "base_rate": float(y.mean()), "episodes": ep,
                        "sd_auc_null": sd_null, "mde_d_auc": float((1.96 + 0.84) * sd_null * np.sqrt(2))}
        out[freq] = res
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "power.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


# ---- main --------------------------------------------------------------------------------------------------------
def stats():
    sha = prereg.verify(LANE / "PREREG.md")
    rng = np.random.default_rng(SEED)
    summary = {"prereg_sha256": sha, "c_star": C_STAR}
    tables = []
    for freq in ("1d", "4h"):
        p = panel(freq)
        p.to_csv(OUT / f"panel_{freq}.csv.gz", index=False)
        sc = {"crash": ["ci_pos", "vol", "runup", "trend_neg"], "rebound": ["ci_neg", "vol", "runup_neg"]}
        p["trend_neg"], p["runup_neg"] = 1 - p.trend, -p.runup
        summary[f"H1_{freq}"] = auc_test(p, "crash", sc["crash"], "ci_pos", rng)
        summary[f"H1n_{freq}"] = auc_test(p, "rebound", sc["rebound"], "ci_neg", rng)
        wt = warn_table(p, "crash", "ci_pos", rng)
        wt["freq"], wt["event"] = freq, "crash"
        wn = warn_table(p, "rebound", "ci_neg", rng)
        wn["freq"], wn["event"] = freq, "rebound"
        tables += [wt, wn]
        bk, bt = stats_book(freq, p, rng)
        bk.to_csv(OUT / f"books_{freq}.csv", index=False)
        summary[f"H2_{freq}"] = bt
        summary[f"ind_{freq}"] = {"dates": int(len(p)), "share_ci_pos_gt0": float((p.ci_pos > 0).mean()),
                                  "share_ci_neg_gt0": float((p.ci_neg > 0).mean()),
                                  "share_warn_pos": float((p.ci_pos >= C_STAR - 1e-12).mean())}
    pd.concat(tables).to_csv(OUT / "warnings.csv", index=False)
    cc, live = carry_cap(rng)
    cc.to_csv(OUT / "carry_cap.csv", index=False)
    s = cc.set_index("policy")
    summary["H3"] = {"live_share": live, "liq": s.liq.to_dict(), "net_2x": s.net_bp_day_2x.to_dict(),
                     "pass": bool(s.loc["lppls_cap", "liq"] < s.loc["static_2", "liq"] and
                                  s.loc["lppls_cap", "net_bp_day_2x"] > max(s.loc["static_2", "net_bp_day_2x"],
                                                                          s.loc["static_1", "net_bp_day_2x"]))}
    v = {}
    for freq in ("1d", "4h"):
        h1 = summary[f"H1_{freq}"]
        h2 = summary[f"H2_{freq}"]
        a = h1["d_auc_vs_best"] > 0 and h1["p_one_sided"] < P_PASS
        b = all(h2[k]["d_sharpe_2x"] > 0 and h2[k]["p_one_sided"] < P_PASS for k in h2)
        hn = summary[f"H1n_{freq}"]
        v[freq] = {"H1": bool(a), "H2": bool(b), "H1n": bool(hn["d_auc_vs_best"] > 0 and hn["p_one_sided"] < P_PASS),
                   "derisk_verdict": "PASS0" if a and b else "NULL0"}
    v["H3"] = summary["H3"]["pass"]
    summary["verdicts"] = v
    summary["program_trials"] = registry.program_trials(ROOT / "registry" / "rounds.csv")
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
    print(json.dumps(summary, indent=1, default=float))
    print(pd.concat(tables).round(3).to_string())
    print(cc.round(3).to_string())


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "power":
        power()
    elif cmd == "indicator":
        prereg.verify(LANE / "PREREG.md")
        for a in sys.argv[3:]:
            indicator(sys.argv[2], a)
    elif cmd == "stats":
        stats()
