"""One account of 2,000 dollars, three payers with their own place and margin, on days already read (a description, not a proof):
W the week-end orders of R1425 at trade.xyz (30% a line, isolated at 8x instead of 5x), P the people-only order of R1440 at Paradex
(lots of 1,000 instead of 2,000, our price 300 ms old, hedge 1 bp), K R1435's volunteer at Kraken; beside, V the volatility contract bought from Saturday
to Monday (R597's book). usage: python -W ignore experiments/companion_v1/results/desk.py"""
import contextlib, io, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts"), str(R / "experiments/vol_week_v1/results")]
A, Z = "2025-12-08", "2026-11-09"


def people(j):
    import run_people_fwd as w
    g, n = w.g, w.n; g.LOT = 1000.0; c, d, f, _ = j
    if len(w.missing(j)[2]): return d, c, None
    x, b, m = n.day(c, d, f); return d, c, g.money(w.play(x, b, w.fair(j, x, b, m)), b, m)[0]


def paradex():
    import run_people_fwd as w
    g = w.g; J = []
    for c in ("BTC", "ETH"):
        for d in g.span(A, "2026-12-27"):
            f = next((k for k in (g.DATA, g.OLD, g.AUTUMN) if (k / f"{c}_{d}.trades.parquet").exists()), None)
            if f: J.append((c, d, f, R / "data/binance_ms3"))
    with ProcessPoolExecutor(3) as p: q = pd.DataFrame(p.map(people, J, chunksize=10), columns=["day", "coin", "gain"])
    q = q.pivot(index="day", columns="coin", values="gain").dropna(); q.index = pd.to_datetime(q.index); return q.sum(axis=1)


def weekend(lev, knock):
    import run_busy_weekend as busy, run_resting_fwd as F
    P = pd.concat([busy.panel("ask")[0], busy.panel("learn")[0]]).drop_duplicates(["coin", "t"]); D = sorted(set(pd.to_datetime(list(busy.panel("ask")[1]) + list(busy.panel("learn")[1]))))
    F.LEVERAGE, F.KNOCK = lev, knock; a, q = F.account(P, [(f + pd.Timedelta(days=1), 12) if f.dayofweek == 4 else (f, 12) for f in D])
    a.index = [d + pd.Timedelta(days=2) for d in a.index]; return a * .2, q.groupby("friday").size().max() * F.SHARE * 2000 / lev


def kraken():
    import run_assignee_fwd as f
    a = f.a; rows, trades = f.store([(f.SPENT[0], 1787814000, 1790812800), (f.SPENT[1], 1790812800, 1798416000)])
    q = f.sell(f.follow(f.lots(rows, trades), "2026-09-28", "2026-12-27")[0], trades); x = a.cap_open(q.assign(after=q.after5, end=q.end5)); x["m"] = a.money(x); s = x.groupby("day").m.sum(); s.index = pd.to_datetime(s.index); return s.reindex(pd.date_range("2026-09-28", "2026-12-27"), fill_value=0.0)


def say(n, y):
    w, m, c = y.resample("W-MON").sum(), y.resample("ME").sum(), y.cumsum()
    print(f"{n:52s} {y.mean():+.2f} $ a day (t {y.mean() / y.std() * len(y) ** .5:+.1f}); worst day {y.min():+.0f}, week {w.min():+.0f}, month {m.min():+.0f}; weeks above zero {(w > 0).mean():.0%}; deepest fall {(c.cummax().clip(lower=0) - c).max():.0f}; best month {m.max() / m.sum():.0%}; skew of weeks {w.skew():+.1f}")


if __name__ == "__main__":
    with contextlib.redirect_stdout(io.StringIO()): P, (W5, _), (W, m), K = paradex(), weekend(5, 1500.), weekend(8, 750.), kraken()
    pd.DataFrame({"W5": W5, "W8": W, "P": P, "K": K}).round(2).to_csv(Path(__file__).with_name("desk_days.csv"), index_label="day")
    with contextlib.redirect_stdout(io.StringIO()):
        import mix_carry as M
    V = M.X["vol"]; V = pd.Series({d + pd.Timedelta(days=2 - d.dayofweek + 5): v for d, v in V[V != 0].items()}) * 2000
    ix = pd.date_range(A, Z); T = pd.DataFrame({"W": W, "P": P, "K": K, "V": V}).reindex(ix); print(f"{len(ix)} days, {A} to {Z}; {T.P.isna().sum()} days without Paradex's copy count zero; margin of W at most {m:.0f} $"); full = T.P.notna(); T = T.fillna(0.0)
    say("W, the frozen rule (5x, whole account)", W5.reindex(ix).fillna(0)); say("W at 8x", T.W); say("P, days held only", T.P[full]); say("W + P", T.W + T.P)
    say("W + P, half of each gain", T.W + T.P - (T.W + T.P).mean() / 2); say("W + P, W cut by the queue (126 of 196 bp)", T.W - T.W.mean() * (1 - 126 / 195.6) + T.P)
    say("W + P, W cut by the queue, then half of all", T.W + T.P - T.W.mean() * (1 - 126 / 195.6) - (T.W.mean() * 126 / 195.6 + T.P.mean()) / 2)
    s = T[:"2026-09-26"]; say("to 26 September: W + P", s.W + s.P); say("to 26 September: W + P + V on 400 dollars", s.W + s.P + .2 * s.V)
    y = pd.DataFrame({"P": P, "K": K}).loc["2026-09-28":"2026-12-27"].dropna(); print(f"28 September to 27 December, {len(y)} days with both:"); say("K", y.K); say("P", y.P); say("K + P", y.sum(axis=1))
    wk = T.resample("W-MON").sum(); print("links of weeks, W and P", round(wk.W.corr(wk.P), 2), "; days, K and P", round(y.K.corr(y.P), 2)); b = wk.nsmallest(6, "W"); print("six worst weeks of W:", b.W.round(0).tolist(), "P then", b.P.round(0).tolist(), "V bought for 2,000 then", b.V.round(0).tolist())
