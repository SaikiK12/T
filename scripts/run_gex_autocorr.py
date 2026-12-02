"""gex_autocorr_v1 (R540): does the dealers' gamma change the autocorrelation of 5-minute BTC and ETH returns, as
Barbon and Buraschi found on US equities, and at what share of the size that mechanical hedging predicts?
Rung e of docs/methods/gex.md. As set out in experiments/gex_autocorr_v1/PREREG.md.

Barbon and Buraschi, "Gamma Fragility" (2021), eq. (5) and Table VI (read 2026-12-02): the daily autocorrelation of
h-minute returns on the previous day's dealer gamma imbalance (hedgers' gamma x S / 21-day average daily volume, in
percent) has slope -1.814 (t -4.83) at 5 minutes: momentum when dealers are short gamma, reversal when long.

Per coin and UTC day d (Binance USD-M perp, data/klines_5m; dealer positions from Deribit taker flow, R538's builder):
  ac_h(d)  lag-1 sample autocorrelation of h-minute log returns whose both bars open on day d (h = 5, 15, 30)
  gib(d)   gex1 at 00:00 UTC of d (USD the dealers trade per 1% move; > 0 dealers long gamma) / ADV(d) * 100, with
           ADV(d) the mean daily quote volume over the 21 days ending d-1 (at least 18 present)
  mech_h(d) the square-root model's predicted shift of ac_h: a typical h-minute move m forces a hedge of |gib| * m
           of ADV; its impact is Y * sigma * sqrt(|gib| * m) (Toth et al. 2011; Y = 0.9 on Bitcoin, Donier-Bonart
           2015), so the hedge adds Y * sigma * sqrt(|gib| / m) of the move, in its direction when dealers are short:
           mech_h(d) = -sign(gib) * Y * sigma(d-1) * sqrt(|gib(d)| / m_h(d-1)),
           sigma(d-1) the 5-minute realized volatility of d-1 and m_h(d-1) the mean |h-minute return| of d-1
  controls log quote volume of d, log realized volatility of d (the bid-ask bounce makes ac rise with volatility),
           and sigma(d-1); per coin
Pooled: ac_h on mech_h with per-coin intercepts and controls and a common slope b; Driscoll-Kraay errors (moments
summed per day, Newey-West lag 5). b = 1 is the mechanical model; b = 0 no effect.
usage: python scripts/run_gex_autocorr.py --run
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from scripts import kappa_flow as K  # noqa: E402
from scripts.run_clockflow import check_inputs  # noqa: E402
from scripts.run_dealerflow import load_flow  # noqa: E402

LANE = ROOT / "experiments" / "gex_autocorr_v1"
COINS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
T_FEAT = "2022-02-01"                      # positions accumulate from the first held flow file (2022-01), as R538
DISC = ("2023-01-01", "2024-01-01")        # read before the freeze
VALID = ("2024-01-01", "2026-10-01")       # decides
HS = (5, 15, 30)
Y_IMPACT = 0.9
LAG = 5
T_MECH = 2.24                              # two decided slopes (T1, T1x): Bonferroni of t 2.0 over two
SIZE_BOUND = 0.3
N_PLACEBO = 500
DAY = pd.Timedelta(days=1)


def ms(s):
    return int(pd.Timestamp(s, tz="UTC").value // 1_000_000)


def autocorr_by_day(close, h):
    """Lag-1 autocorrelation of h-minute log returns, per UTC day, over return pairs whose bars both open that day.
    `close`: Series of 5-minute closes indexed by bar open time (naive UTC). Also the mean |return| per day."""
    c = close if h == 5 else close.resample(f"{h}min", label="left", closed="left").last()
    r = np.log(c).diff()
    df = pd.DataFrame({"r": r, "r0": r.shift(1)})
    day = df.index.floor("D")
    df = df[(day == (df.index - pd.Timedelta(minutes=h)).floor("D"))].dropna()
    g = df.groupby(df.index.floor("D"))
    ac = g.apply(lambda x: np.corrcoef(x.r, x.r0)[0, 1] if len(x) > 2 else np.nan)
    m = r.abs().groupby(r.index.floor("D")).mean()
    return ac, m


def daily_frame(k, gex):
    """One row per UTC day from 5-minute klines `k` (t, close, quote_volume) and `gex` (Series of gex1 at each hour
    start, index t in ms). Columns: ac_h, m_h, qv, rv, adv, gib, mech_h and the controls."""
    k = k.assign(ts=pd.to_datetime(k.t, unit="ms")).set_index("ts").sort_index()
    d = pd.DataFrame(index=pd.DatetimeIndex(sorted(set(k.index.floor("D")))))
    for h in HS:
        ac, m = autocorr_by_day(k.close, h)
        d[f"ac{h}"], d[f"m{h}"] = ac, m
    d["qv"] = k.quote_volume.groupby(k.index.floor("D")).sum()
    r5 = np.log(k.close).diff()
    d["rv"] = np.sqrt((r5 ** 2).groupby(r5.index.floor("D")).sum())
    d["adv"] = d.qv.shift(1).rolling(21, min_periods=18).mean()
    start = pd.Series(gex.to_numpy(), index=pd.to_datetime(gex.index, unit="ms"))
    d["gex"] = start.reindex(d.index)                       # the hour that opens at 00:00 of d
    d["gib"] = d.gex / d.adv * 100
    d["rv_prev"] = d.rv.shift(1)
    d["lqv"] = np.log(d.qv)
    d["lrv"] = np.log(d.rv)
    for h in HS:
        d[f"mech{h}"] = mech(d.gib, d.rv_prev, d[f"m{h}"].shift(1))
    return d


def mech(gib, sigma_prev, m_prev, y=Y_IMPACT):
    """The square-root model's predicted shift of the autocorrelation (positive when dealers are short gamma)."""
    return -np.sign(gib) * y * sigma_prev * np.sqrt(np.abs(gib) / m_prev)


def dk_ols(Y, X, T, lag=LAG):
    """OLS with Driscoll-Kraay errors: moments summed within each day, then Newey-West (Bartlett) across days."""
    XtXi = np.linalg.inv(X.T @ X)
    beta = XtXi @ X.T @ Y
    u = Y - X @ beta
    g = pd.DataFrame(X * u[:, None]).groupby(T).sum().sort_index().to_numpy()
    S = g.T @ g
    for k in range(1, lag + 1):
        G = g[k:].T @ g[:-k]
        S += (1 - k / (lag + 1)) * (G + G.T)
    V = XtXi @ S @ XtXi
    return beta, np.sqrt(np.diag(V))


def fit(frames, h, x="mech"):
    """Common slope of ac_h on x_h (or on the column x itself) with per-coin intercepts and controls.
    Returns the pooled slope, se, t, n and each coin's own slope, se, t."""
    xcol = f"{x}{h}" if x == "mech" else x
    cols = [f"ac{h}", xcol, "lqv", "lrv", "rv_prev"]
    ys, xs, ts, coin_rows = [], [], [], {}
    coins = list(frames)
    for i, c in enumerate(coins):
        d = frames[c].dropna(subset=cols)
        n = len(d)
        Xc = np.zeros((n, 4 * len(coins)))
        Xc[:, 4 * i] = 1.0
        Xc[:, 4 * i + 1:4 * i + 4] = d[["lqv", "lrv", "rv_prev"]].to_numpy()
        ys.append(d[f"ac{h}"].to_numpy())
        xs.append(np.column_stack([d[xcol].to_numpy(), Xc]))
        ts.append(d.index.to_numpy())
        Xo = np.column_stack([d[xcol].to_numpy(), np.ones(n), d[["lqv", "lrv", "rv_prev"]].to_numpy()])
        b, se = dk_ols(d[f"ac{h}"].to_numpy(), Xo, d.index.to_numpy())
        coin_rows[c] = {"slope": float(b[0]), "se": float(se[0]), "t": float(b[0] / se[0]), "n": int(n)}
    Y, X, T = np.concatenate(ys), np.vstack(xs), np.concatenate(ts)
    b, se = dk_ols(Y, X, T)
    return {"slope": float(b[0]), "se": float(se[0]), "t": float(b[0] / se[0]), "n": int(len(Y)), **coin_rows}


def placebo(frames, h, n=N_PLACEBO, seed=540):
    """Pooled slopes with gib shuffled across days within each coin (mech rebuilt from the shuffled gib)."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        sh = {}
        for c, d in frames.items():
            d = d.copy()
            ok = d.gib.notna().to_numpy()
            g = d.gib.to_numpy().copy()
            g[ok] = rng.permutation(g[ok])
            d[f"mech{h}"] = mech(pd.Series(g, index=d.index), d.rv_prev, d[f"m{h}"].shift(1))
            sh[c] = d
        out.append(fit(sh, h)["slope"])
    return np.array(out)


def window(frames, a, b):
    return {c: d[(d.index >= pd.Timestamp(a)) & (d.index < pd.Timestamp(b))] for c, d in frames.items()}


def sign_verdict(r):
    """CONFIRMED: pooled t >= T_MECH and both coins' slopes > 0; REVERSED: pooled t <= -T_MECH; else NULL."""
    if r["t"] >= T_MECH and all(r[c]["slope"] > 0 for c in COINS):
        return "CONFIRMED"
    if r["t"] <= -T_MECH:
        return "REVERSED"
    return "NULL"


def decide(r, r_ex):
    """T1 on the pooled 5-minute slope (all positions), T1x on the same without block trades, T1m on T1's 95%
    interval against SIZE_BOUND."""
    lo, hi = r["slope"] - 1.96 * r["se"], r["slope"] + 1.96 * r["se"]
    t1m = "REJECTED" if hi < SIZE_BOUND else ("HOLDS" if lo > SIZE_BOUND else "UNDECIDED")
    return {"T1": sign_verdict(r), "T1x": sign_verdict(r_ex), "T1m": t1m, "ci": [lo, hi]}


def coin_frame(cur, sym, ex_blocks=False):
    fl = load_flow(cur)
    perp = K.perp_hourly(pd.read_parquet(ROOT / "data" / "klines_1h" / f"{sym}.parquet"))
    feat = K.hourly_features(fl, perp.set_index("t").S, ms(T_FEAT), ms(VALID[1]))
    gex = feat.set_index("t")["gex1_ex" if ex_blocks else "gex1"]
    k = pd.read_parquet(ROOT / "data" / "klines_5m" / f"{sym}.parquet", columns=["t", "close", "quote_volume"])
    d = daily_frame(k, gex)
    if not ex_blocks:
        dx = daily_frame(k, feat.set_index("t").gex1_ex)
        for h in HS:
            d[f"mech_ex{h}"] = dx[f"mech{h}"]
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if not a.run:
        ap.error("use --run")
    prereg.verify(LANE / "PREREG.md")
    shas = check_inputs(LANE / "PREREG.md")
    print(f"inputs: {len(shas)} matched")
    res = LANE / "results"
    if (res / "summary.json").exists():
        raise SystemExit("results exist: this lane is read once")
    frames = {c: coin_frame(c, s) for c, s in COINS.items()}
    out = {}
    for name, (a0, a1) in (("discovery", DISC), ("validation", VALID)):
        w = window(frames, a0, a1)
        out[name] = {f"h{h}": fit(w, h) for h in HS}
        out[name]["gib_linear_h5"] = fit(w, 5, x="gib")
        ex = {c: d.drop(columns=["mech5"]).rename(columns={"mech_ex5": "mech5"}) for c, d in w.items()}
        out[name]["ex_blocks_h5"] = fit(ex, 5)
        out[name]["gib_stats"] = {c: {"median": float(d.gib.median()), "sd": float(d.gib.std()),
                                      "share_short": float((d.gib < 0).mean()), "days": int(d.ac5.notna().sum()),
                                      "mech5_median": float(d.mech5.median()), "ac5_mean": float(d.ac5.mean())}
                                  for c, d in w.items()}
    v = window(frames, *VALID)
    out["verdict"] = decide(out["validation"]["h5"], out["validation"]["ex_blocks_h5"])
    pl = placebo(v, 5)
    out["placebo_h5"] = {"pct_below": float(np.mean(pl < out["validation"]["h5"]["slope"])),
                         "p95": float(np.quantile(pl, 0.95)), "p05": float(np.quantile(pl, 0.05)), "n": int(len(pl))}
    out["by_year_h5"] = {}
    for y in (2024, 2025, 2026):
        out["by_year_h5"][y] = fit(window(frames, f"{y}-01-01", f"{y + 1}-01-01" if y < 2026 else VALID[1]), 5)
    res.mkdir(parents=True, exist_ok=True)
    for c, d in frames.items():
        d.to_csv(res / f"days_{c}.csv")
    (res / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    for name in ("discovery", "validation"):
        for key, r in out[name].items():
            if key == "gib_stats":
                print(f"{name} gib:", {c: {k: round(x, 4) for k, x in s.items()} for c, s in r.items()})
                continue
            print(f"{name} {key}: pooled {r['slope']:+.4f} (se {r['se']:.4f}, t {r['t']:+.2f}, n {r['n']}) | "
                  + " | ".join(f"{c} {r[c]['slope']:+.4f} (t {r[c]['t']:+.2f})" for c in COINS))
    print("by year h5:", {y: (round(r["slope"], 4), round(r["t"], 2)) for y, r in out["by_year_h5"].items()})
    print("placebo h5:", out["placebo_h5"])
    print("verdict:", out["verdict"])


if __name__ == "__main__":
    main()
