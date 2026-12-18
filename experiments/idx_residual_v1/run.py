"""R564 idx_residual_v1: does NQ's 5-minute residual on ES and ZN revert in the next 5 minutes, net of both legs?

The rule is the one shown in reel 27 (ThatOneQuant, TikTok, posted 2026-12-16; watched 2026-12-17, frames and speech):
every 5 minutes, regress the last 663 NQ 5-minute log returns on ES's and ZN's (no intercept); the gap is NQ's latest
return minus the fit; trade when |gap| is at or above the 90th percentile of the window's own |residuals|: buy NQ when
it is below the fit (sell when above), hedged with b_es ES; hold 5 minutes.

Data: Databento GLBX.MDP3 ohlcv-1m for ES.v.0, NQ.v.0 and ZN.v.0 (data/databento/idx_1m), bars stamped at the start
of their minute; the price at a time T is the close of the last 1-minute bar ending at or before T, at most 5 minutes
stale.

usage: python run.py [--data DIR] [--out DIR]      (refuses unless PREREG.sha256 matches PREREG.md)
"""
import argparse
import hashlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BP = 1e4
STEP = pd.Timedelta(minutes=5)
WINDOW = 663                     # returns in the regression window (the reel's number)
PCT = 0.90                       # the gap threshold: this quantile of the window's |residuals|
STALE = pd.Timedelta(minutes=5)  # a price older than this at T is missing
TZ = "America/New_York"
RTH = ("09:35", "15:50")         # decision times traded in the primary (exit by 15:56 at the latest)
# Costs of one taker round trip, in index points (PREREG "Costs"): the NQ spread measured on its trades in R558, the
# ES spread one tick (assumed), and IBKR fees for micros (MNQ and MES: 2 x (0.25 + 0.353) USD) and E-minis
# (2 x (0.85 + 1.386) USD), divided by the multipliers (MNQ 2, MES 5, NQ 20, ES 50 USD a point).
SPREAD_PT = {"NQ": 0.745, "ES": 0.25}
FEE_PT = {"micro": {"NQ": 1.206 / 2, "ES": 1.206 / 5},
          "emini": {"NQ": 2 * (0.85 + 1.386) / 20, "ES": 2 * (0.85 + 1.386) / 50}}


def read_bars(path):
    """One Databento ohlcv-1m CSV (zstd or plain) -> DataFrame indexed by bar start (UTC): close, instrument_id."""
    raw = Path(path).read_bytes()
    if Path(path).suffix == ".zst":
        import zstandard
        raw = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw)).read()
    d = pd.read_csv(io.BytesIO(raw), usecols=["ts_event", "instrument_id", "close", "volume"])
    d["ts"] = pd.to_datetime(d.ts_event, utc=True)
    return d.set_index("ts")[["close", "instrument_id", "volume"]].sort_index()


def price_at(bars, grid):
    """Close of the last bar that ends at or before each grid time (bar start + 1 min <= T), within STALE, and that
    bar's instrument_id. A bar starting at T - 1 min closes at T, so it is the price 'at T'."""
    s = pd.DataFrame({"end": bars.index + pd.Timedelta(minutes=1), "close": bars.close.values,
                      "iid": bars.instrument_id.values.astype(float)})
    g = pd.DataFrame({"T": grid})
    m = pd.merge_asof(g, s, left_on="T", right_on="end", direction="backward")
    bad = (m["T"] - m["end"]) > STALE
    m.loc[bad, ["close", "iid"]] = np.nan
    return m.set_index("T")[["close", "iid"]]


def five_min_returns(px):
    """bp log return over (T - 5 min, T]; NaN across a roll (instrument change) or a missing price."""
    r = BP * np.log(px.close / px.close.shift(1))
    r[px.iid != px.iid.shift(1)] = np.nan
    return r


def signals(R, window=WINDOW, pct=PCT):
    """For each grid time T with a full window of complete returns before it: the OLS (no intercept) of NQ on ES and
    ZN over the previous `window` complete rows, the gap at T, and the window's |residual| quantile. R has columns
    NQ, ES, ZN (bp returns on the 5-minute grid)."""
    ok = R[["NQ", "ES", "ZN"]].notna().all(axis=1).values
    X = R[["ES", "ZN"]].values
    y = R["NQ"].values
    idx = np.flatnonzero(ok)
    out = []
    for k in range(window, len(idx)):
        w = idx[k - window:k]                         # the previous `window` complete rows, strictly before T
        t = idx[k]
        Xw, yw = X[w], y[w]
        b, *_ = np.linalg.lstsq(Xw, yw, rcond=None)
        res = np.abs(yw - Xw @ b)
        q = np.quantile(res, pct, method="linear")    # rank 1 + pct x (n - 1), the reel's rank
        gap = y[t] - X[t] @ b
        out.append((R.index[t], b[0], b[1], gap, q))
    return pd.DataFrame(out, columns=["T", "b_es", "b_zn", "gap", "q"]).set_index("T")


def leg_cost_bp(price, leg, tier, k=1.0):
    """k times one taker round trip of one leg, in bp of that leg's price (spread and fee both scaled)."""
    return k * (SPREAD_PT[leg] + FEE_PT[tier][leg]) / price * BP


def trades(S, P, lag=1, hold=5, tier="micro", rth=True):
    """Hedged trades on the signals S at or above the threshold. Entry `lag` minutes after T, exit `hold` minutes
    later, at the 1-minute prices P (columns NQ_close, NQ_iid, ES_close, ES_iid on a 1-minute grid). Position:
    d = -sign(gap) NQ and -d x b_es ES (bp of NQ notional). One row per trade, gross and net at 1x/2x/3x."""
    sig = S[S.gap.abs() >= S.q].copy()
    if rth:
        loc = sig.index.tz_convert(TZ)
        hm = loc.strftime("%H:%M")
        sig = sig[(hm >= RTH[0]) & (hm <= RTH[1]) & (loc.dayofweek < 5)]
    t0 = sig.index + pd.Timedelta(minutes=lag)
    t1 = t0 + pd.Timedelta(minutes=hold)
    a, b = P.reindex(t0), P.reindex(t1)
    ok = (a.NQ_iid.values == b.NQ_iid.values) & (a.ES_iid.values == b.ES_iid.values)
    ok &= np.isfinite(a.NQ_close.values) & np.isfinite(b.NQ_close.values)
    ok &= np.isfinite(a.ES_close.values) & np.isfinite(b.ES_close.values)
    d = -np.sign(sig.gap.values)
    rn = BP * np.log(b.NQ_close.values / a.NQ_close.values)
    re = BP * np.log(b.ES_close.values / a.ES_close.values)
    gross = d * (rn - sig.b_es.values * re)
    out = pd.DataFrame({"T": sig.index, "gap": sig.gap.values, "q": sig.q.values, "b_es": sig.b_es.values,
                        "d": d, "r_nq": rn, "r_es": re, "gross": gross, "ok": ok})
    for k in (1, 2, 3):
        c = leg_cost_bp(a.NQ_close.values, "NQ", tier, k) + np.abs(sig.b_es.values) * leg_cost_bp(
            a.ES_close.values, "ES", tier, k)
        out[f"net{k}"] = gross - c
    out = out[out.ok].drop(columns="ok")
    loc = pd.DatetimeIndex(out["T"]).tz_convert(TZ)
    out["day"] = loc.date
    out["month"] = loc.strftime("%Y-%m")
    return out.reset_index(drop=True)


def day_t(x, day):
    """Mean of x, its day-clustered SE and t (sums by day; df = days - 1), and the number of days."""
    d = pd.DataFrame({"x": np.asarray(x, float), "g": list(day)})
    n, m = len(d), d.x.mean()
    s = d.groupby("g").x.agg(["sum", "size"])
    G = len(s)
    if G < 2:
        return m, np.nan, np.nan, G
    se = np.sqrt(((s["sum"] - m * s["size"]) ** 2).sum()) / n * np.sqrt(G / (G - 1))
    return m, se, (m / se if se > 0 else np.inf * np.sign(m)), G


def decide(T, t_bar=2.0):
    """The frozen decision on the primary trades T (PREREG "Decision")."""
    if len(T) == 0:
        return "NO-DATA"
    _, _, tg, _ = day_t(T.gross, T.day)
    m1, _, t1, _ = day_t(T.net1, T.day)
    m2 = T.net2.mean()
    by_m = T.groupby("month").net1.sum()
    pos = (by_m > 0).sum()
    best = by_m.max() / by_m.sum() if by_m.sum() > 0 else np.inf
    if m1 > 0 and t1 >= t_bar and m2 > 0 and pos >= int(np.ceil(0.6 * len(by_m))) and best < 0.4:
        return "PASS"
    if m1 > 0 and t1 >= t_bar:
        return "FRAGILE"                 # net significant, but 2x, the months or one month fail
    if tg >= t_bar and m1 > 0:
        return "LEAN"                    # gross significant, net positive but not significant
    if tg >= t_bar:
        return "COST-DEAD"               # gross significant, net at or below 0 (a maker rung could flip it)
    if tg <= -t_bar:
        return "CONTINUATION"            # the gap widens: the reverse trade grosses -gross before its cost
    return "NULL"


def check_frozen():
    side = HERE / "PREREG.sha256"
    if not side.exists():
        raise SystemExit("R564 is not frozen")
    if hashlib.sha256((HERE / "PREREG.md").read_bytes()).hexdigest() != side.read_text().split()[0]:
        raise SystemExit("PREREG changed after the freeze")


def load(data_dir):
    """The three instruments' 1-minute bars, concatenated over files."""
    out = {}
    for leg in ("ES", "NQ", "ZN"):
        files = sorted(Path(data_dir).glob(f"*_{leg}.v.0_ohlcv-1m_*.csv*"))
        if not files:
            raise SystemExit(f"no {leg} files in {data_dir}")
        b = pd.concat([read_bars(f) for f in files])
        out[leg] = b[~b.index.duplicated(keep="last")]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "databento" / "idx_1m"))
    ap.add_argument("--out", default=str(HERE / "results"))
    a = ap.parse_args()
    check_frozen()
    bars = load(a.data)
    start = max(b.index.min() for b in bars.values()).ceil("5min")
    end = min(b.index.max() for b in bars.values()).floor("5min")
    grid5 = pd.date_range(start, end, freq=STEP)
    R = pd.DataFrame({leg: five_min_returns(price_at(bars[leg], grid5)) for leg in ("ES", "NQ", "ZN")})
    S = signals(R)
    grid1 = pd.date_range(start, end, freq="1min")
    P = pd.concat({leg: price_at(bars[leg], grid1) for leg in ("NQ", "ES")}, axis=1)
    P.columns = [f"{leg}_{c}" for leg, c in P.columns]
    out = Path(a.out)
    out.mkdir(exist_ok=True)
    lines = [f"R564 run: grid {start} .. {end}; {int(R.notna().all(axis=1).sum())} complete 5-min rows; {len(S)} "
             f"signal times; median b_es {S.b_es.median():.3f}, b_zn {S.b_zn.median():.3f}, q {S.q.median():.2f} bp"]
    cells = [("primary", "primary (RTH, entry T+1, micro)", dict(lag=1, tier="micro", rth=True)),
             ("lag0", "RTH, entry at T (optimistic)", dict(lag=0, tier="micro", rth=True)),
             ("emini", "RTH, entry T+1, E-mini fees", dict(lag=1, tier="emini", rth=True)),
             ("allhours", "all hours, entry T+1, micro", dict(lag=1, tier="micro", rth=False))]
    prim = None
    for key, name, kw in cells:
        T = trades(S, P, **kw)
        T.to_csv(out / f"trades_{key}.csv", index=False)
        mg, sg, tg, G = day_t(T.gross, T.day)
        m1, _, t1, _ = day_t(T.net1, T.day)
        lines.append(f"{name}: n {len(T)} over {G} days; gross {mg:+.3f} bp (SE {sg:.3f}, t {tg:+.2f}); net 1x "
                     f"{m1:+.3f} (t {t1:+.2f}), 2x {T.net2.mean():+.3f}, 3x {T.net3.mean():+.3f}; hit "
                     f"{(T.net1 > 0).mean():.3f}; mean |gap| {T.gap.abs().mean():.2f} bp; verdict {decide(T)}")
        if key == "primary":
            prim = T
    by_m = prim.groupby("month").agg(n=("net1", "size"), gross=("gross", "mean"), net1=("net1", "mean"),
                                     net1_sum=("net1", "sum"))
    lines.append("primary by month:\n" + by_m.round(3).to_string())
    days = prim.groupby("day").net1.sum()
    lines.append(f"primary: best month share of the net sum {by_m.net1_sum.max() / by_m.net1_sum.sum():.2f} "
                 f"(undefined when the sum is <= 0); largest day's share of the summed |daily net| "
                 f"{days.abs().max() / days.abs().sum():.3f}")
    lines.append(f"primary: mean gross / mean |gap| {prim.gross.mean() / prim.gap.abs().mean():+.3f} (closure)")
    lines.append(f"VERDICT (primary): {decide(prim)}")
    txt = "\n".join(lines)
    (out / "run_output.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    sys.exit(main())
