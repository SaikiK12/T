"""R564 idx_residual_v1: does NQ's 5-minute residual on ES and ZN revert in the next 5 minutes, net of both legs?

The rule is the one shown in reel 27 (ThatOneQuant, TikTok, posted 2026-12-16; watched 2026-12-17, frames and speech):
every 5 minutes, regress the last 663 NQ 5-minute log returns on ES's and ZN's (no intercept); the gap is NQ's latest
return minus the fit; trade when |gap| is at or above the 90th percentile of the window's own |residuals|: buy NQ when
it is below the fit (sell when above), hedged with b_es ES; hold 5 minutes.

Choices the reel does not fix (after the pre-freeze critic, 2026-12-18): the primary fits on regular-hours returns
only (5-minute returns ending 09:35-16:00 ET), so the fit, the threshold and the trades share one volatility regime;
decisions just after the 08:30, 10:00 and 14:00 releases (and FOMC afternoons) are not traded; the t is clustered by
ISO week; a three-leg check (ZN hedged with b_zn) must keep a gross t of at least 1 for a PASS, so that a pass is the
residual's and not an unhedged ZN bet.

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
sys.path.insert(0, str(ROOT))
from lab.sessions import FOMC  # noqa: E402  (scheduled statement days, federalreserve.gov)

BP = 1e4
STEP = pd.Timedelta(minutes=5)
WINDOW = 663                     # returns in the regression window (the reel's number)
PCT = 0.90                       # the gap threshold: this quantile of the window's |residuals|
STALE = pd.Timedelta(minutes=5)  # a price older than this at T is missing
TZ = "America/New_York"
RTH = ("09:35", "15:50")         # decision times traded in the primary (exit by 15:56 at the latest)
FIT = ("09:35", "16:00")         # 5-minute returns ending in this span (ET, weekdays) are the primary fit's rows
EXCL = [("08:35", "08:45"), ("10:05", "10:15"), ("14:05", "14:15")]   # decisions just after the releases: skipped
EXCL_FOMC = ("14:05", "15:00")   # FOMC statement days: the statement (14:00) and the press conference (14:30)
# Costs of one taker round trip, in index points (PREREG "Costs"): the NQ spread measured on its trades in R558
# (experiments/nq_absorb_v1/PREREG.md:84-86; R559 found 0.71 on nine 2026 weeks), the ES spread one tick (assumed),
# and IBKR fees for micros (MNQ and MES: 2 x (0.25 + 0.353) USD) and E-minis (2 x (0.85 + 1.386) USD), divided by the
# multipliers (MNQ 2, MES 5, NQ 20, ES 50 USD a point). ZN, in the three-leg check only: one tick (1/64) and
# 2 x (0.85 + 1.00) USD on 1,000 USD a point (both assumed; there is no micro ZN).
SPREAD_PT = {"NQ": 0.745, "ES": 0.25, "ZN": 1 / 64}
FEE_PT = {"micro": {"NQ": 1.206 / 2, "ES": 1.206 / 5, "ZN": 3.7 / 1000},
          "emini": {"NQ": 2 * (0.85 + 1.386) / 20, "ES": 2 * (0.85 + 1.386) / 50, "ZN": 3.7 / 1000}}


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


def fit_rows(R, span=FIT):
    """R with every row outside the span (ET clock, weekdays) set to NaN: the primary fits on regular-hours returns."""
    loc = R.index.tz_convert(TZ)
    hm = loc.strftime("%H:%M")
    keep = (hm >= span[0]) & (hm <= span[1]) & (loc.dayofweek < 5)
    out = R.copy()
    out.loc[~keep] = np.nan
    return out


def excluded(idx):
    """True for decision times just after a scheduled release (EXCL every weekday, EXCL_FOMC on FOMC days)."""
    loc = idx.tz_convert(TZ)
    hm = loc.strftime("%H:%M")
    bad = np.zeros(len(idx), dtype=bool)
    for a, b in EXCL:
        bad |= (hm >= a) & (hm <= b)
    fomc = np.isin(loc.strftime("%Y-%m-%d"), FOMC)
    bad |= fomc & (hm >= EXCL_FOMC[0]) & (hm <= EXCL_FOMC[1])
    return bad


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
    """Hedged trades on the signals S at or above the threshold, release minutes excluded. Entry `lag` minutes after
    T, exit `hold` minutes later, at the 1-minute prices P (columns NQ_, ES_, ZN_ close and iid on a 1-minute grid).
    Position: d = -sign(gap) NQ and -d x b_es ES (bp of NQ notional). The three-leg check adds -d x b_zn ZN.
    One row per trade: gross and net at 1x/2x/3x, gross3 and net1_3 for three legs, day, week and month (ET)."""
    sig = S[S.gap.abs() >= S.q].copy()
    sig = sig[~excluded(sig.index)]
    if rth:
        loc = sig.index.tz_convert(TZ)
        hm = loc.strftime("%H:%M")
        sig = sig[(hm >= RTH[0]) & (hm <= RTH[1]) & (loc.dayofweek < 5)]
    t0 = sig.index + pd.Timedelta(minutes=lag)
    t1 = t0 + pd.Timedelta(minutes=hold)
    a, b = P.reindex(t0), P.reindex(t1)
    ok = np.ones(len(sig), dtype=bool)
    r = {}
    for leg in ("NQ", "ES", "ZN"):
        ok &= a[f"{leg}_iid"].values == b[f"{leg}_iid"].values
        ok &= np.isfinite(a[f"{leg}_close"].values) & np.isfinite(b[f"{leg}_close"].values)
        r[leg] = BP * np.log(b[f"{leg}_close"].values / a[f"{leg}_close"].values)
    d = -np.sign(sig.gap.values)
    gross = d * (r["NQ"] - sig.b_es.values * r["ES"])
    gross3 = gross - d * sig.b_zn.values * r["ZN"]
    out = pd.DataFrame({"T": sig.index, "gap": sig.gap.values, "q": sig.q.values, "b_es": sig.b_es.values,
                        "b_zn": sig.b_zn.values, "d": d, "r_nq": r["NQ"], "r_es": r["ES"], "r_zn": r["ZN"],
                        "gross": gross, "gross3": gross3, "ok": ok})
    pn, pe, pz = a.NQ_close.values, a.ES_close.values, a.ZN_close.values
    for k in (1, 2, 3):
        c = leg_cost_bp(pn, "NQ", tier, k) + np.abs(sig.b_es.values) * leg_cost_bp(pe, "ES", tier, k)
        out[f"net{k}"] = gross - c
        if k == 1:
            out["net1_3"] = gross3 - c - np.abs(sig.b_zn.values) * leg_cost_bp(pz, "ZN", tier, 1)
    out = out[out.ok].drop(columns="ok")
    loc = pd.DatetimeIndex(out["T"]).tz_convert(TZ)
    out["day"] = loc.date
    out["week"] = loc.strftime("%G-W%V")
    out["month"] = loc.strftime("%Y-%m")
    return out.reset_index(drop=True)


def cluster_t(x, group):
    """Mean of x, its cluster-robust SE and t (sums by group; small-sample factor G / (G - 1)), and the groups G."""
    d = pd.DataFrame({"x": np.asarray(x, float), "g": list(group)})
    n, m = len(d), d.x.mean()
    s = d.groupby("g").x.agg(["sum", "size"])
    G = len(s)
    if G < 2:
        return m, np.nan, np.nan, G
    se = np.sqrt(((s["sum"] - m * s["size"]) ** 2).sum()) / n * np.sqrt(G / (G - 1))
    return m, se, (m / se if se > 0 else np.inf * np.sign(m)), G


def month_flip_p(x, month, cap=16, draws=20000):
    """Two-sided exact sign-flip p of the mean of monthly means (all 2^J flips for J <= cap months, else `draws`
    random flips, seed 564). Valid under any dependence inside a month, if months are independent and symmetric."""
    m = pd.Series(np.asarray(x, float)).groupby(np.asarray(list(month))).mean().values
    J = len(m)
    if J == 0:
        return 1.0
    if J <= cap:
        signs = 1 - 2 * ((np.arange(2 ** J)[:, None] >> np.arange(J)) & 1)
    else:
        signs = np.random.default_rng(564).choice([-1, 1], (draws, J))
    stat = (signs * m).mean(axis=1)
    return float(np.mean(np.abs(stat) >= abs(m.mean()) - 1e-12))


def decide(T, t_bar=2.0, p_bar=0.05):
    """The frozen decision on the primary trades T (PREREG "Decision"); t clustered by ISO week. The gross-only
    verdicts also need the month sign-flip p <= p_bar (power_sim: week clustering alone gave 21% under monthly shocks)."""
    if len(T) == 0:
        return "NO-DATA"
    _, _, tg, _ = cluster_t(T.gross, T.week)
    m1, _, t1, _ = cluster_t(T.net1, T.week)
    _, _, t3, _ = cluster_t(T.gross3, T.week)
    m2 = T.net2.mean()
    by_m = T.groupby("month").net1.sum()
    pos = (by_m > 0).sum()
    best = by_m.max() / by_m.sum() if by_m.sum() > 0 else np.inf
    if m1 > 0 and t1 >= t_bar and m2 > 0 and pos >= int(np.ceil(0.6 * len(by_m))) and best < 0.4 and t3 >= 1.0:
        return "PASS"
    if m1 > 0 and t1 >= t_bar:
        return "FRAGILE"                 # net significant, but 2x, the months, one month or the ZN check fail
    if abs(tg) < t_bar or month_flip_p(T.gross, T.month) > p_bar:
        return "NULL"
    if tg >= t_bar and m1 > 0:
        return "LEAN"                    # gross significant, net positive but not significant
    if tg >= t_bar:
        return "COST-DEAD"               # gross significant, net at or below 0 (a maker rung could flip it)
    return "CONTINUATION"                # the gap widens: the reverse trade grosses -gross before its cost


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
    S = signals(fit_rows(R))
    S_all = signals(R)
    grid1 = pd.date_range(start, end, freq="1min")
    P = pd.concat({leg: price_at(bars[leg], grid1) for leg in ("NQ", "ES", "ZN")}, axis=1)
    P.columns = [f"{leg}_{c}" for leg, c in P.columns]
    out = Path(a.out)
    out.mkdir(exist_ok=True)
    lines = [f"R564 run: grid {start} .. {end}; {int(fit_rows(R).notna().all(axis=1).sum())} complete RTH 5-min rows "
             f"({int(R.notna().all(axis=1).sum())} all hours); {len(S)} signal times; median b_es "
             f"{S.b_es.median():.3f}, b_zn {S.b_zn.median():.3f}, q {S.q.median():.2f} bp"]
    cells = [("primary", "primary (RTH fit, entry T+1, micro)", S, dict(lag=1, tier="micro", rth=True)),
             ("lag0", "entry at T (optimistic: bounce and asynchronous closes)", S, dict(lag=0, rth=True)),
             ("lag2", "entry T+2 (decay)", S, dict(lag=2, rth=True)),
             ("lag5", "entry T+5 (decay)", S, dict(lag=5, rth=True)),
             ("emini", "entry T+1, E-mini fees", S, dict(lag=1, tier="emini", rth=True)),
             ("allhours", "all-hours fit and decisions, entry T+1, micro", S_all, dict(lag=1, rth=False))]
    prim = None
    for key, name, sig, kw in cells:
        T = trades(sig, P, **kw)
        T.to_csv(out / f"trades_{key}.csv", index=False)
        mg, sg, tg, G = cluster_t(T.gross, T.week)
        tgd = cluster_t(T.gross, T.day)[2]
        m1, _, t1, _ = cluster_t(T.net1, T.week)
        m3, _, t3, _ = cluster_t(T.gross3, T.week)
        mes, _, tes, _ = cluster_t(T.d * T.r_es, T.week)
        lines.append(f"{name}: n {len(T)} over {G} weeks; gross {mg:+.3f} bp (week SE {sg:.3f}, t {tg:+.2f}; "
                     f"day t {tgd:+.2f}); net 1x {m1:+.3f} (t {t1:+.2f}), 2x {T.net2.mean():+.3f}, 3x "
                     f"{T.net3.mean():+.3f}; three legs gross {m3:+.3f} (t {t3:+.2f}), net 1x {T.net1_3.mean():+.3f}; "
                     f"ES move in the trade's direction {mes:+.3f} (t {tes:+.2f}); hit {(T.net1 > 0).mean():.3f}; "
                     f"mean |gap| {T.gap.abs().mean():.2f} bp; verdict {decide(T)}")
        if key == "primary":
            prim = T
    by_m = prim.groupby("month").agg(n=("net1", "size"), gross=("gross", "mean"), net1=("net1", "mean"),
                                     net1_sum=("net1", "sum"))
    lines.append("primary by month:\n" + by_m.round(3).to_string())
    days = prim.groupby("day").net1.sum()
    weeks = prim.groupby("week").net1.sum()
    lines.append(f"primary: best month share of the net sum {by_m.net1_sum.max() / by_m.net1_sum.sum():.2f} "
                 f"(undefined when the sum is <= 0); largest day's share of the summed |daily net| "
                 f"{days.abs().max() / days.abs().sum():.3f}; largest week's {weeks.abs().max() / weeks.abs().sum():.3f}")
    lines.append(f"primary: mean gross / mean |gap| {prim.gross.mean() / prim.gap.abs().mean():+.3f} (closure)")
    lines.append(f"VERDICT (primary): {decide(prim)}")
    txt = "\n".join(lines)
    (out / "run_output.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    sys.exit(main())
