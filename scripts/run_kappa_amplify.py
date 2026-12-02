"""kappa_amplify_v1 (R538): does dealer gamma, estimated from Deribit taker-signed option flow, change the price impact
of order flow, and does it turn the option flow itself ("net premium" in delta units) into a signal? As set out in
experiments/kappa_amplify_v1/PREREG.md. A mechanism test: no trades, no P&L.

Model (docs/reviews/feedback_number_20261202.md): in one hour, r = lambda * (F + D) / (1 - kappa) with
kappa = 100 * lambda * (-GEX per 1%). To first order the impact of any flow f is beta * f * (1 + kappa), so the
interaction of flow with the dealers' short gamma has a positive slope if dealers re-hedge as the model says.

Per coin (BTC, ETH) and hour h (hour start), from scripts/kappa_flow.py:
  r   Binance perp log return over the bar opening at h, in bp; r1 the next bar's
  qv  mean hourly quote volume over the 720 bars before h (at least 600 valid)
  f   net taker flow of the bar / qv;  fD = the dealers' hedge of the hour's option trades (D_usd) / qv
  g   -GEX per 1% at h / qv: the hedge a 1% move asks of dealers, in hours of volume (> 0: dealers short gamma)
  L   lambda (past 720 bars) * qv: the past impact of one hour's volume, a liquidity control
Trials (pooled over the two coins; controls and intercepts per coin; Driscoll-Kraay errors by hour, lag 24):
  T1  r  = a_c + b_c f + p_c f*L + gamma f*g                          (amplification of perp flow)
  T2  r  = a_c + b_c f + p_c f*L + q_c f*g + d_c fD + phi fD*g        (amplification of the option hedge flow)
  T3  r1 = a_c + b_c f + d_c fD + phi fD*g                            (the mix as a next-hour signal)
  T1m the model's own size: each coin's slope on f*g against b_c * 100 * median(L) * s, s >= 0.3
usage: python scripts/run_kappa_amplify.py --run   (or --discovery: the 2023 window only, no validation read)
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

LANE = ROOT / "experiments" / "kappa_amplify_v1"
COINS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
T_FEAT = "2022-02-01"                    # features from here (positions accumulate from the first held file, 2022-01)
DISC = ("2023-01-01", "2024-01-01")      # read before the freeze
VALID = ("2024-01-01", "2026-10-01")     # decides
QV_HOURS, QV_MIN = 720, 600
LAG = 24
BAR = 2.5
S_LOW = 0.3                              # the low end of Binance's assumed share of the market's flow (s in 0.3-1)


def ms(s):
    return int(pd.Timestamp(s, tz="UTC").value // 1_000_000)


def coin_frame(cur, sym, min_tau_h=0.0):
    fl = load_flow(cur)
    perp = K.perp_hourly(pd.read_parquet(ROOT / "data" / "klines_1h" / f"{sym}.parquet"))
    feat = K.hourly_features(fl, perp.set_index("t").S, ms(T_FEAT), ms(VALID[1]), min_tau_h=min_tau_h)
    d = K.assemble(feat, perp, K.kyle_lambda(perp)).sort_values("t").reset_index(drop=True)
    return variables(d)


def variables(d):
    d = d.copy()
    full = pd.DataFrame({"t": np.arange(d.t.iloc[0], d.t.iloc[-1] + K.H, K.H, dtype=np.int64)})
    d = full.merge(d, on="t", how="left")
    d["qv30"] = d.qv.shift(1).rolling(QV_HOURS, min_periods=QV_MIN).mean()
    d["rb"] = d.r * 1e4
    d["r1b"] = d.rb.shift(-1)
    d["f"] = d.nf / d.qv30
    d["fD"] = d.D_usd / d.qv30
    d["g"] = -d.gex1 / d.qv30
    d["g_ex"] = -d.gex1_ex / d.qv30
    d["L"] = d.lam * d.qv30
    return d


def design(frames, y, per_coin, common):
    """Stacked rows over coins: per-coin intercept and per_coin terms, common terms. Returns y, X, hour, names."""
    coins = list(frames)
    Ys, Xs, Ts = [], [], []
    names = [f"{n}_{c}" for c in coins for n in ["a"] + [p[0] for p in per_coin]] + [n for n, _ in common]
    for i, c in enumerate(coins):
        d = frames[c]
        cols = []
        for j, cc in enumerate(coins):
            on = 1.0 if j == i else 0.0
            cols.append(np.full(len(d), on))
            cols += [on * fn(d) for _, fn in per_coin]
        cols += [fn(d) for _, fn in common]
        Xs.append(np.column_stack(cols))
        Ys.append(y(d))
        Ts.append(d.t.to_numpy())
    X, Y, T = np.vstack(Xs), np.concatenate(Ys), np.concatenate(Ts)
    m = np.isfinite(Y) & np.isfinite(X).all(1)
    return Y[m], X[m], T[m], names


def dk_ols(Y, X, T, lag=LAG):
    """OLS with Driscoll-Kraay errors: moments summed within each hour, then Newey-West (Bartlett) across hours."""
    XtXi = np.linalg.inv(X.T @ X)
    beta = XtXi @ X.T @ Y
    u = Y - X @ beta
    g = pd.DataFrame(X * u[:, None]).groupby(T).sum().sort_index().to_numpy()
    S = g.T @ g
    for k in range(1, lag + 1):
        w = 1 - k / (lag + 1)
        G = g[k:].T @ g[:-k]
        S += w * (G + G.T)
    V = XtXi @ S @ XtXi
    return beta, beta / np.sqrt(np.diag(V)), len(Y)


SPECS = {
    "T1": (lambda d: d.rb, [("f", lambda d: d.f), ("fL", lambda d: d.f * d.L)], [("fg", lambda d: d.f * d.g)]),
    "T2": (lambda d: d.rb, [("f", lambda d: d.f), ("fL", lambda d: d.f * d.L), ("fg", lambda d: d.f * d.g),
                            ("fD", lambda d: d.fD)], [("fDg", lambda d: d.fD * d.g)]),
    "T3": (lambda d: d.r1b, [("f", lambda d: d.f), ("fD", lambda d: d.fD)], [("fDg", lambda d: d.fD * d.g)]),
}


def window(frames, a, b):
    return {c: d[(d.t >= ms(a)) & (d.t < ms(b))] for c, d in frames.items()}


def fit(frames, spec, gcol="g"):
    """Pooled estimate and t of the common term, plus each coin's own estimate and t (same spec, one coin)."""
    y, per, com = SPECS[spec]
    if gcol != "g":
        frames = {c: d.assign(g=d[gcol]) for c, d in frames.items()}
    Y, X, T, names = design(frames, y, per, com)
    b, t, n = dk_ols(Y, X, T)
    out = {"coef": float(b[-1]), "t": float(t[-1]), "n": int(n), "names": names,
           "all": {nm: [float(bb), float(tt)] for nm, bb, tt in zip(names, b, t)}}
    for c in frames:
        Y1, X1, T1, _ = design({c: frames[c]}, y, per, com)
        b1, t1, _ = dk_ols(Y1, X1, T1)
        out[c] = [float(b1[-1]), float(t1[-1])]
    return out


def verdict(res, pos="AMPLIFIES", neg="DAMPS"):
    """pos if the pooled t >= BAR and both coins' estimates are > 0; neg if t <= -BAR and both < 0; else NULL."""
    signs = [np.sign(res[c][0]) for c in COINS]
    if res["t"] >= BAR and all(s > 0 for s in signs):
        return pos
    if res["t"] <= -BAR and all(s < 0 for s in signs):
        return neg
    return "NULL"


def predicted_gamma(frames):
    """The model's slope on f*g at s = 1 (Binance's lambda as the whole market's): b_c * 100 * median L, per coin,
    with b_c the coin's own slope on f in T1's window."""
    out = {}
    for c, d in frames.items():
        Y, X, T, names = design({c: d}, SPECS["T1"][0], SPECS["T1"][1], SPECS["T1"][2])
        b, _, _ = dk_ols(Y, X, T)
        bf = b[names.index(f"f_{c}")] + b[names.index(f"fL_{c}")] * np.nanmedian(d.L)
        out[c] = float(bf * 100 * np.nanmedian(d.L))
    return out


def model_size(res, pred):
    """T1m: REJECTED if for both coins the upper end of the 95% interval of the coin's own slope on f*g lies below
    S_LOW times the model's slope at s = 1; CONSISTENT if for both coins the interval reaches S_LOW times it; else
    MIXED. Also each coin's ratio observed / predicted (s = 1) with its 95% interval."""
    out, flags = {}, []
    for c in COINS:
        b, t = res[c]
        se = abs(b / t) if t else np.inf
        out[c] = {"ratio": b / pred[c], "lo": (b - 1.96 * se) / pred[c], "hi": (b + 1.96 * se) / pred[c]}
        flags.append(b + 1.96 * se < S_LOW * pred[c])
    out["verdict"] = "REJECTED" if all(flags) else ("CONSISTENT" if not any(flags) else "MIXED")
    return out


def by_year(frames, spec="T1"):
    rows = []
    for yr in sorted({pd.Timestamp(t, unit="ms").year for d in frames.values() for t in d.t.iloc[[0, -1]]}):
        w = window(frames, f"{yr}-01-01", f"{yr + 1}-01-01")
        if min(len(d) for d in w.values()) < 2000:
            continue
        r = fit(w, spec)
        rows.append({"year": yr, "coef": r["coef"], "t": r["t"], "BTC": r["BTC"][0], "ETH": r["ETH"][0], "n": r["n"]})
    return pd.DataFrame(rows)


def report(frames, label):
    res = {}
    for s in SPECS:
        res[s] = fit(frames, s)
        res[s]["verdict"] = verdict(res[s], *(("CONTINUES", "REVERSES") if s == "T3" else ("AMPLIFIES", "DAMPS")))
        res[s]["no_blocks"] = {k: v for k, v in fit(frames, s, "g_ex").items() if k in ("coef", "t", "BTC", "ETH")}
        print(f"{label} {s}: coef {res[s]['coef']:+.2f} t {res[s]['t']:+.2f} | BTC {res[s]['BTC'][0]:+.2f} "
              f"(t {res[s]['BTC'][1]:+.2f}) ETH {res[s]['ETH'][0]:+.2f} (t {res[s]['ETH'][1]:+.2f}) n {res[s]['n']} "
              f"-> {res[s]['verdict']} | no blocks t {res[s]['no_blocks']['t']:+.2f}")
    res["predicted_T1_s1"] = predicted_gamma(frames)
    res["T1m"] = model_size(res["T1"], res["predicted_T1_s1"])
    print(f"{label} model slope on f*g at s = 1:", {k: round(v, 1) for k, v in res["predicted_T1_s1"].items()})
    print(f"{label} T1m: " + " ".join(f"{c} ratio {res['T1m'][c]['ratio']:+.3f} [{res['T1m'][c]['lo']:+.3f}, "
                                      f"{res['T1m'][c]['hi']:+.3f}]" for c in COINS) + f" -> {res['T1m']['verdict']}")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--discovery", action="store_true")
    a = ap.parse_args()
    if not (a.run or a.discovery):
        ap.error("use --run or --discovery")
    if a.run:
        prereg.verify(LANE / "PREREG.md")
        shas = check_inputs(LANE / "PREREG.md")
        print(f"inputs: {len(shas)} matched")
    frames = {c: coin_frame(c, s) for c, s in COINS.items()}
    out = {"discovery": report(window(frames, *DISC), "DISC")}
    if a.discovery:
        return
    out["validation"] = report(window(frames, *VALID), "VALID")
    yt = by_year(window(frames, *VALID))
    print(yt.to_string(index=False))
    out["validation_by_year_T1"] = yt.to_dict("records")
    f24 = {c: coin_frame(c, s, min_tau_h=24.0) for c, s in COINS.items()}
    out["validation_ex24h"] = {s: {k: v for k, v in fit(window(f24, *VALID), s).items() if k in ("coef", "t", "BTC", "ETH")}
                               for s in SPECS}
    print("VALID ex-24h:", {s: round(v["t"], 2) for s, v in out["validation_ex24h"].items()})
    (LANE / "results").mkdir(exist_ok=True)
    (LANE / "results" / "summary.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
