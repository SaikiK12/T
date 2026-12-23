"""R870 x_cascade_v1: Hawkes endogeneity (G1, G1c) and Kraken leverage gauges (G2, G3) against the days that bring a
2x carry leg near liquidation, beyond TAILEVT's EVT forecast, and a dynamic 2x/1x cap (experiments/x_cascade_v1/PREREG.md).

Reads only rows before 2026-10-01 (filters at read time). Writes experiments/x_cascade_v1/results/.
Run: OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/cascade_run.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import hawkes as hk  # noqa: E402
from lab import prereg  # noqa: E402
from lab import registry  # noqa: E402
from lab import tail_evt as te  # noqa: E402
from scripts import tail_evt_run as ter  # noqa: E402

LANE = ROOT / "experiments" / "x_cascade_v1"
OUT = LANE / "results"
KLINES = ROOT / "data" / "klines_1m"
KA = ROOT / "data" / "kraken_analytics_20261222" / "daily"
FORECASTS = ROOT / "data" / "tail_evt_20261222" / "derived" / "forecasts_k1.parquet"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
CUT_MS = 1790812800000            # 2026-10-01T00:00:00Z: nothing at or after it is read
CUT_S = CUT_MS // 1000
START_MS = 1698796800000          # 2023-11-01T00:00:00Z
DAY_MS = 86_400_000
SEED = 20261223
Q_EXT, THR_DAYS, FIT_DAYS, MIN_EVENTS = 99.5, 30, 7, 20
Z_DAYS, Z_MIN = 90, 60
DYN_DAYS, DYN_MIN, DYN_Q = 365, 180, 0.90
T_PASS = 2.24                      # one-sided 0.0125 (Bonferroni over four gauges)
GAUGES = ("g1", "g1c", "g2", "g3")
OUTCOMES = ("near", "liq", "viol")


# ---- gauges ------------------------------------------------------------------------------------------------------------

def load_minutes(sym):
    tab = pq.read_table(KLINES / f"{sym}.parquet", columns=["t", "close"],
                        filters=[("t", ">=", START_MS), ("t", "<", CUT_MS)])
    df = tab.to_pandas().sort_values("t")
    assert df.t.max() < CUT_MS
    t, c = df.t.to_numpy(np.int64), df.close.to_numpy(float)
    a = np.abs(np.diff(np.log(c)))
    a[np.diff(t) != 60_000] = np.nan
    tt = t[1:]
    return tt, a, tt // DAY_MS


def market_gauges():
    """G1 (exp-kernel ML n) and G1c (count n) for each forecast day t = D + 1, from minutes of days D-6..D."""
    data = {s: load_minutes(s) for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT")}
    rng = np.random.default_rng(SEED)
    d_first = START_MS // DAY_MS + THR_DAYS - 1
    d_last = CUT_MS // DAY_MS - 2                     # D = 2026-09-29 -> forecast day 2026-09-30
    rows = []
    for D in range(d_first, d_last + 1):
        t0 = (D - FIT_DAYS + 1) * DAY_MS
        times = []
        for s, (tt, a, day) in data.items():
            i0, i1 = np.searchsorted(day, D - THR_DAYS + 1), np.searchsorted(day, D + 1)
            w = a[i0:i1]
            w = w[np.isfinite(w)]
            if len(w) < 1000:
                continue
            thr = np.percentile(w, Q_EXT)
            j0 = np.searchsorted(day, D - FIT_DAYS + 1)
            sel = np.where(a[j0:i1] > thr)[0] + j0
            times.append((tt[sel] - t0) / 60_000.0 + rng.uniform(size=len(sel)))
        ev = np.sort(np.concatenate(times)) if times else np.array([])
        T = FIT_DAYS * 1440.0
        f = hk.fit_exp(ev, T, beta_max=1.0, min_events=MIN_EVENTS)
        cnt = np.bincount(np.floor(ev / 60.0).astype(int), minlength=FIT_DAYS * 24)[:FIT_DAYS * 24]
        rows.append({"t": D + 1, "N": len(ev), "g1": f["n"] if len(ev) >= MIN_EVENTS else np.nan, "se_n": f["se_n"],
                     "mu": f["mu"], "beta": f["beta"], "g1c": hk.count_branching(cnt)})
    return pd.DataFrame(rows)


def _ka(typ, sym):
    p = KA / typ / f"{sym}.json"
    if not p.exists():
        return None
    j = json.loads(p.read_text())
    ts = np.asarray(j["timestamp"], np.int64)
    keep = ts + 86400 <= CUT_S                          # bucket must end by the cut (filtered at read time)
    data = [x for x, k in zip(j["data"], keep) if k]
    ts = ts[keep]
    if typ == "open-interest":
        v = np.array([float(x[3]) for x in data])      # close of the day's OI candle
    else:
        v = np.array([float(x) for x in data])
    return pd.Series(v, index=ts // 86400)


def _rolling_z(s):
    m = s.rolling(Z_DAYS, min_periods=Z_MIN).mean()
    sd = s.rolling(Z_DAYS, min_periods=Z_MIN).std()
    return (s - m) / sd


def coin_gauges():
    sym = pd.read_csv(SYMBOLS)
    out = []
    for r in sym.itertuples():
        oi, vol, liq = (_ka(t, r.kraken) for t in ("open-interest", "trade-volume", "liquidation-volume"))
        if oi is None or vol is None or liq is None:
            continue
        idx = np.arange(min(oi.index.min(), vol.index.min()), max(oi.index.max(), vol.index.max()) + 1)
        oi, vol, liq = (x[~x.index.duplicated()].reindex(idx) for x in (oi, vol, liq))
        vol_pos = vol.where(vol > 0)
        g2 = np.log(oi.where(oi > 0) / vol_pos.rolling(7, min_periods=7).mean())
        g3 = np.log(1e-4 + liq / vol_pos)
        out.append(pd.DataFrame({"coin": r.key, "t": idx + 1, "g2": _rolling_z(g2).to_numpy(),
                                 "g3": _rolling_z(g3).to_numpy()}))
    return pd.concat(out, ignore_index=True)


# ---- outcomes, tests, books --------------------------------------------------------------------------------------------

def outcomes():
    f = pd.read_parquet(FORECASTS, columns=["t", "side", "x", "venue", "kind", "mm", "coin", "evt_es_0.99",
                                            "evt_var_0.99", "p_1", "p_2", "ret"])
    f = f[((f.venue == "kraken") & (f.side == "down")) | ((f.venue == "hyperliquid") & (f.side == "up"))].copy()
    f = f[np.isfinite(f.x) & np.isfinite(f["evt_es_0.99"])]
    f["d2"] = [float(ter.liq_dist(2.0, m, s)) for m, s in zip(f.mm, f.side)]
    f["y"] = f.x / f.d2
    f["near"], f["liq"] = (f.y >= 0.8).astype(float), (f.y >= 1.0).astype(float)
    f["viol"] = (f.x > f["evt_var_0.99"]).astype(float)
    f["kr"] = (f.venue == "kraken").astype(float)
    return f


def logits(f):
    rows = []
    for g in GAUGES:
        d = f[np.isfinite(f[g])]
        z = d[g].to_numpy() / d[g].std()
        X = np.column_stack([np.ones(len(d)), d.kr.to_numpy(), np.log(d["evt_es_0.99"].to_numpy()), z])
        for o in OUTCOMES:
            r = hk.logit_cluster(d[o].to_numpy(), X, d.t.to_numpy())
            base = hk.logit_cluster(d[o].to_numpy(), X[:, :3], d.t.to_numpy())
            rows.append({"gauge": g, "outcome": o, "rows": len(d), "dropped": int(len(f) - len(d)),
                         "events": int(d[o].sum()), "days": r["G"], "coef": r["b"][3], "se": r["se"][3],
                         "t": r["b"][3] / r["se"][3], "se_naive": r["se_naive"][3], "or_per_sd": math.exp(r["b"][3]),
                         "es_coef": r["b"][2], "es_t": r["b"][2] / r["se"][2], "lr_gain": 2 * (r["ll"] - base["ll"])})
    return pd.DataFrame(rows)


def book_frame(j, Ll, Ls, mm_l, mm_s):
    """TAILEVT's interval_book (scripts/tail_evt_run.py:454-480) with leverage arrays per origin."""
    N, Cl, Cs = te.pair_notional(1.0, Ll, Ls)
    dl, ds = ter.liq_dist(Ll, mm_l, "down"), ter.liq_dist(Ls, mm_s, "up")
    xl, xs = j["x_l"].to_numpy(), j["x_s"].to_numpy()
    liq_l, liq_s = xl >= dl, xs >= ds
    return pd.DataFrame({"t": j.t.to_numpy(), "L_eff": 2 * N, "liq": liq_l.astype(int) + liq_s,
                         "loss_liq": N * (liq_l * (mm_l * (1 - dl)) + liq_s * (mm_s * (1 + ds))),
                         "loss_extra": N * (liq_l + liq_s) * ter.LIQ_EXTRA,
                         "turn": np.r_[0.0, np.abs(np.diff(N))] * ter.COST,
                         "worst": np.maximum(xl / dl, xs / ds)})


def dyn_lev(series_t, series_g, t):
    """L = 1 when G_t > the 90th percentile of the same series over the 365 days ending t-1 (>= 180 values), else 2."""
    s = pd.Series(series_g, index=series_t).sort_index()
    s = s[~s.index.duplicated()]
    full = s.reindex(np.arange(s.index.min(), s.index.max() + 1))
    thr = full.shift(1).rolling(DYN_DAYS, min_periods=DYN_MIN).quantile(DYN_Q)
    g, th = full.reindex(t).to_numpy(), thr.reindex(t).to_numpy()
    return np.where(np.isfinite(g) & np.isfinite(th) & (g > th), 1.0, 2.0)


def books(f, mk, cg):
    coin = f[f.kind == "coin"]
    long_, short = coin[coin.kr == 1], coin[coin.kr == 0]
    pairs = []
    for c, gl in long_.groupby("coin"):
        gs = short[short.coin == c]
        if not len(gs):
            continue
        j = gl.merge(gs, on="t", suffixes=("_l", "_s")).sort_values("t")
        if len(j):
            pairs.append((c, j, float(gl.mm.iloc[0]), float(gs.mm.iloc[0])))
    parity = {}
    for L in (1.0, 2.0):
        ref = [ter.interval_book(gl_, gs_, 1, L, ml, ms) for gl_, gs_, ml, ms in
               ((long_[long_.coin == c], short[short.coin == c], ml, ms) for c, _, ml, ms in pairs)]
        mine = [book_frame(j, np.full(len(j), L), np.full(len(j), L), ml, ms) for _, j, ml, ms in pairs]
        ok = all(np.allclose(a.loss_liq, b.loss_liq) and np.array_equal(a.liq, b.liq) for a, b in zip(ref, mine))
        parity[f"static_{L:g}"] = {"liq": int(sum(b.liq.sum() for b in mine)), "matches_interval_book": bool(ok)}
    rows, mkt = [], mk.set_index("t")
    policies = {"static_1": None, "static_2": None, **{f"dyn_{g}": g for g in GAUGES}}
    for name, g in policies.items():
        bk = []
        for c, j, ml, ms in pairs:
            t = j.t.to_numpy()
            if g is None:
                L = np.full(len(j), 1.0 if name == "static_1" else 2.0)
            elif g in ("g1", "g1c"):
                L = dyn_lev(mkt.index.to_numpy(), mkt[g].to_numpy(), t)
            else:
                cc = cg[cg.coin == c]
                L = dyn_lev(cc.t.to_numpy(), cc[g].to_numpy(), t) if len(cc) else np.full(len(j), 2.0)
            bk.append(book_frame(j, L, L, ml, ms))
        allr, book, years, carry, net, loss = ter.summarize_policy(bk, 1)
        nets = [ter.summarize_policy(bk, 1, cx)[4] for cx in (2.0, 3.0)]
        rows.append({"policy": name, "pairs": len(bk), "pair_days": len(allr), "pair_years": years,
                     "L_mean": float(allr.L_eff.mean()), "share_1x": float((allr.L_eff < 1.5).mean()),
                     "liq": int(allr.liq.sum()), "liq_per_pair_year": float(allr.liq.sum() / years),
                     "worst_y": float(allr.worst.max()), "carry_bp_day": carry, "net_bp_day_1x": net,
                     "net_bp_day_2x": nets[0], "net_bp_day_3x": nets[1], "excess_cash_bp_day_2x": nets[0] - ter.CASH_BP})
    return pd.DataFrame(rows), parity


def pct_rank(series, t):
    s = series.dropna()
    hist = s[(s.index < t) & (s.index >= t - DYN_DAYS)]
    return float((hist < s.get(t, np.nan)).mean()) if len(hist) and t in s.index else np.nan


def basket_desc(f, mk, cg):
    b = f[f.kind == "basket"].sort_values("y", ascending=False).head(5)
    med = cg.groupby("t")[["g2", "g3"]].median()
    mkt = mk.set_index("t")
    rows = []
    for _, r in b.iterrows():
        row = {"day": str(pd.Timestamp(int(r.t), unit="D").date()), "leg": "kraken_long" if r.kr else "hl_short",
               "y": r.y, "x": r.x, "evt_es_0.99": r["evt_es_0.99"]}
        for g in ("g1", "g1c"):
            row[g], row[g + "_pct365"] = mkt[g].get(r.t, np.nan), pct_rank(mkt[g], r.t)
        for g in ("g2", "g3"):
            row[g + "_median"], row[g + "_pct365"] = med[g].get(r.t, np.nan), pct_rank(med[g], r.t)
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    sha = prereg.verify(LANE / "PREREG.md")
    OUT.mkdir(parents=True, exist_ok=True)
    mk = market_gauges()
    mk.to_csv(OUT / "gauges_market.csv", index=False)
    cg = coin_gauges()
    cg.to_csv(OUT / "gauges_coin.csv.gz", index=False)
    f = outcomes()
    f = f.merge(mk[["t", "g1", "g1c"]], on="t", how="left").merge(cg, on=["coin", "t"], how="left")
    coin = f[f.kind == "coin"]
    lg = logits(coin)
    lg.to_csv(OUT / "logit.csv", index=False)
    bk, parity = books(f, mk, cg)
    bk.to_csv(OUT / "books.csv", index=False)
    bd = basket_desc(f, mk, cg)
    bd.to_csv(OUT / "basket.csv", index=False)
    s2, s1 = bk.set_index("policy").loc["static_2"], bk.set_index("policy").loc["static_1"]
    verdicts = {}
    for g in GAUGES:
        p = lg[(lg.gauge == g) & (lg.outcome == "near")].iloc[0]
        d = bk.set_index("policy").loc[f"dyn_{g}"]
        a = bool(p.coef > 0 and p.t >= T_PASS)
        b_ = bool(d.liq < s2.liq and d.net_bp_day_2x > max(s2.net_bp_day_2x, s1.net_bp_day_2x))
        verdicts[g] = {"a_logit": a, "b_book": b_, "verdict": "PASS0" if a and b_ else "NULL0"}
    summary = {"prereg_sha256": sha, "parity": parity, "verdicts": verdicts,
               "g1_days": int(mk.g1.notna().sum()), "g1_events_median": float(mk.N.median()),
               "program_trials": registry.program_trials(ROOT / "registry" / "rounds.csv")}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
    pd.set_option("display.width", 250)
    print(json.dumps(summary, indent=1, default=float))
    print(lg.round(4).to_string())
    print(bk.round(4).to_string())
    print(bd.round(4).to_string())
    print(mk.describe().round(4).to_string())


if __name__ == "__main__":
    main()
