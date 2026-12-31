"""Who takes the orders that wait far from the fair price, and who waits: every account of trade.xyz's 76 share contracts on the 49 closures already read (R1447's page). Descriptive: these closures chose the rule.

usage: python experiments/far_still_v1/results/who.py > who.txt     (about 80 s, two processes; needs data/xyz_fills, scripts/fetch_xyz_fills.py)"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_fwd as F                                                      # noqa: E402
import run_resting_holiday as hol                                                # noqa: E402

U = set(pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin)
P = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / "data/xyz_4h").glob("*.parquet"))]).drop_duplicates(["coin", "t"])
P = P[P.coin.isin(U) & (P.n > 0)]


def one(job):
    """One closure: its trades 200 bp and more from the fair price (both accounts), and each account's own closure, marked at Monday 04:00 UTC after its real fees."""
    start, b = job
    names, c, *_ = hol.panel(P, start, b)
    s, ix = int(pd.Timestamp(start).value // 10 ** 6), {n: i for i, n in enumerate(names)}
    base = P[P.t == s - F.BAR].set_index("coin").c.reindex(names).to_numpy()
    last, days = base * np.exp(np.asarray(c)[:, -1] / 1e4), []
    for k in range(b // 6):
        x = pd.read_parquet(ROOT / f"data/xyz_fills/{pd.Timestamp(start) + pd.Timedelta(days=k):%Y-%m-%d}.parquet", columns="t coin price size buy taker forced who fee trade how".split())
        j = np.array([ix.get(a, -1) for a in x.coin.cat.categories])[x.coin.cat.codes.to_numpy()]
        x = x[j >= 0].drop(columns="coin").astype({"how": str})
        x["i"] = j[j >= 0]
        days.append(x)
    x = pd.concat(days, ignore_index=True)
    i, maker = x.i.to_numpy(), ~x.taker.to_numpy()
    r, minute = 1e4 * np.log(x.price.to_numpy() / base[i]), ((x.t.to_numpy() - s) // 60000).astype(int)
    grid = np.full((b * 240, len(names)), np.nan)
    grid[minute[~maker], i[~maker]] = r[~maker]
    fair = np.r_[0., np.median(pd.DataFrame(grid).ffill().fillna(0.).to_numpy(), axis=1)][minute]
    g = np.where(x.buy, 1., -1.)
    x["usd"], x["away"], x["gain"] = x.price * x["size"], g * (fair - r), g * (1e4 * np.log(last[i] / base[i]) - r)
    x["pnl"], x["held"] = g * x["size"] * (last[i] - x.price) - x.fee, g * x["size"] * last[i]
    x["mk"], x["far"] = np.where(maker, x.usd, 0), np.where(maker & (x.away >= 150), x.usd, 0)
    x["farpnl"] = np.where(x.far > 0, x.pnl, 0)
    a = x.groupby(["who", "i"])[["usd", "pnl", "held", "mk", "far", "farpnl"]].sum().reset_index()
    a["held"] = a.held.abs()
    acc = a.groupby("who").agg(coins=("i", "size"), **{k: (k, "sum") for k in "usd pnl held mk far farpnl".split()}).reset_index()
    y = x[maker & (x.away >= 200)].merge(x[~maker][["trade", "who", "how", "forced"]], on="trade", suffixes=("", "_t"))
    y["bar"], y["start"], acc["start"] = (y.t - s) // F.BAR, pd.Timestamp(start), pd.Timestamp(start)
    return y[["start", "bar", "i", "buy", "usd", "gain", "who", "who_t", "how_t", "forced_t"]], acc


def show(y, by):
    """One value a contract, side and four hours (weighted by dollars); then a mean a closure."""
    g = y.assign(gu=y.gain * y.usd).groupby([by, "start", "i", "buy", "bar"], observed=True)[["gu", "usd"]].sum().reset_index()
    w = g.assign(g=g.gu / g.usd).groupby([by, "start"], observed=True).g.mean()
    for k, m in w.groupby(level=0, observed=True):
        print(f"  {k!s:22s} {len(m):2d} closures, {y.usd[y[by] == k].sum() / 1e6:6.0f} M$: {m.mean():+4.0f} bp left to the one who waited (t {m.mean() / m.std() * len(m) ** .5:.1f})")


def group(z, base="usd"):
    w = z.groupby("start").pnl.sum()
    return f"{len(z):6d} account-closures, {z[base].sum() / 1e6:7.0f} M$: {z.pnl.sum() / 1e6:+.2f} M$, {1e4 * z.pnl.sum() / z[base].sum():+.0f} bp; {np.mean(z.pnl > 0):.0%} of them above zero, {np.mean(w > 0):.0%} of closures, t {w.mean() / w.std() * len(w) ** .5:.1f}"


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as p:
        got = list(p.map(one, F.closures("2025-12-05", "2026-11-06")))
    Y, W = (pd.concat(z, ignore_index=True) for z in zip(*got))
    print(f"{len(Y)} trades 200 bp and more from the fair price, {Y.who_t.nunique()} takers. By what the taker was doing:")
    Y["did"] = np.where(Y.forced_t, "forced", Y.how_t)
    show(Y, "did")
    print("By the taker's dollars on that contract in the closure:")
    Y["size"] = pd.cut(Y.groupby(["start", "who_t", "i"]).usd.transform("sum"), [0, 1e3, 1e4, 1e5, 1e12], labels=["under 1,000", "to 10,000", "to 100,000", "above"])
    show(Y, "size")
    a = Y.assign(gu=Y.gain * Y.usd).groupby(["who_t", "start"])[["gu", "usd"]].sum().reset_index().sort_values(["who_t", "start"])
    a["g"] = a.gu / a.usd
    a["past"] = a.groupby("who_t").g.transform(lambda s: s.expanding().mean().shift())
    link = [z.past.corr(z.g, method="spearman") for _, z in a.dropna().groupby("start") if len(z) >= 30]
    print(f"Does a taker's past tell what the next closure leaves? Rank link {np.mean(link):+.3f} (t {np.mean(link) / np.std(link, ddof=1) * len(link) ** .5:.1f}, {len(link)} closures)")
    V = W[W.usd >= 500]
    ms, held = V.mk / V.usd, V.held / V.usd
    print("Accounts with 500 dollars or more in a closure, their trades of the closure marked at its end:")
    for name, z in (("waited, and held a quarter or more", V[(ms >= .5) & (held >= .25)]), ("waited, went out", V[(ms >= .5) & (held < .25)]), ("took, and held half or more", V[(ms < .5) & (held >= .5)]), ("took, went out", V[(ms < .5) & (held < .5)])):
        print(f"  {name:36s}", group(z))
    big = V[(ms >= .5) & (held >= .25)].groupby("who").pnl.agg(["sum", "size"]).nlargest(5, "sum")
    print("  the five largest gains of one account among those who waited and held, M$:", (big["sum"] / 1e6).round(2).tolist(), "in", big["size"].tolist(), "closures")
    n = V.groupby("who").pnl.agg(["size", "mean", "std"]).join(V[V.start < sorted(V.start.unique())[24]].groupby("who").pnl.agg(["size", "mean", "std"]), rsuffix="1").join(V[V.start >= sorted(V.start.unique())[24]].groupby("who").pnl.agg(["size", "sum"]), rsuffix="2")
    best = n[(n.size1 >= 6) & (n.mean1 / n.std1 * n.size1 ** .5 >= 2) & (n.size2 >= 3)]
    print(f"  accounts at t 2 or more over the first 24 closures (6 or more): {len(best)} seen again, {np.mean(best['sum'] > 0):.0%} above zero afterwards; all accounts with 6 or more: {np.mean(n[(n.size1 >= 6) & (n.size2 >= 3)]['sum'] > 0):.0%}")
    S = W[W.far.between(300, 20000) & (W.far >= .45 * W.usd)]
    print("Small accounts that waited far (150 bp or more, 300 to 20,000 dollars, 45% or more of all they traded), their own way out and their fees included:")
    e = (1e4 * S.pnl / S.far).groupby(S.start).mean()
    print(f"  {S.who.nunique()} people, {group(S, 'far')}; equal weights {e.mean():+.0f} bp (t {e.mean() / e.std() * len(e) ** .5:.1f}); one in twenty lost {-(1e4 * S.pnl / S.far).quantile(.05):.0f} bp or more")
    print(f"  the same fills held to Monday: {1e4 * S.farpnl.sum() / S.far.sum():+.0f} bp")
    for q, z in S.groupby(S.start.dt.to_period("Q")):
        print(f"    {q}: {len(z):4d}, {1e4 * z.pnl.sum() / z.far.sum():+.0f} bp, {np.mean(z.pnl > 0):.0%} above zero")
