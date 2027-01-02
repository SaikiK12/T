"""R1447 (M667), experiments/far_still_v1/PREREG.md: on three week-ends nobody here has read, were those who waited far from the fair price still paid? Real trades of trade.xyz, read in the free copy by Hydromancer.

usage: python scripts/run_far_still.py past     the same measure on 49 closures already read, and what three closures can tell
       python scripts/run_far_still.py fetch    the three closures' trades (counts printed, no price)
       python scripts/run_far_still.py read     the answer, once"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import fetch_xyz_fills as far                                                    # noqa: E402

LANE, NEW, OLD = ROOT / "experiments/far_still_v1", ROOT / "data/xyz_fills_new", ROOT / "data/xyz_fills"
CLOSURES = ("2026-11-14", "2026-11-21", "2026-11-28")                             # Saturdays
AWAY, COST, BAR, MINUTE = 200., 7.85, 4 * 3600 * 1000, 60 * 1000                  # bp from the fair price; bp for the way in and out; ms
KEEP, UP, SMALL = 75., 2, (300., 20000.)                                          # bp; closures of three above zero; dollars waited far by a small account


def ms(day):
    return int(pd.Timestamp(day).value // 10 ** 6)


def closure(x, start, end, eve=None):
    """x: every trade (two rows, one a side) from before `start` to after `end` (ms). `eve`: last price before the start, by contract; else read in x.
    Returns the fills of those who waited, with their distance to the fair price and what they earned to `end`, in bp, and each account's own closure."""
    if eve is None:
        w = x[x.taker & (x.t >= start - BAR) & (x.t < start)]
        eve = w.groupby("coin", observed=True).price.last()
    x = x[(x.t >= start) & (x.t < end) & x.coin.isin(eve.index)]
    names = sorted(eve.index)
    i = x.coin.astype(str).map({n: k for k, n in enumerate(names)}).to_numpy()
    first = eve.reindex(names).to_numpy(float)
    r = 1e4 * np.log(x.price.to_numpy() / first[i])
    minute, taker = ((x.t.to_numpy() - start) // MINUTE).astype(int), x.taker.to_numpy()
    grid = np.full(((end - start) // MINUTE, len(names)), np.nan)
    grid[minute[taker], i[taker]] = r[taker]                                     # the last trade of each minute
    grid = pd.DataFrame(grid).ffill().fillna(0.).to_numpy()
    fair = np.r_[0., np.median(grid, axis=1)][minute]                            # the middle contract's move, one minute earlier
    g = np.where(x.buy, 1., -1.)
    y = pd.DataFrame({"coin": x.coin.astype(str).to_numpy(), "buy": x.buy.to_numpy(), "taker": taker, "bar": (x.t.to_numpy() - start) // BAR, "who": x.who.to_numpy(), "usd": (x.price * x["size"]).to_numpy(),
                      "away": g * (fair - r), "gain": g * (grid[-1][i] - r), "won": g * x["size"].to_numpy() * (first[i] * np.exp(grid[-1][i] / 1e4) - x.price.to_numpy()) - x.fee.to_numpy()})
    wait = y[~y.taker & (y.away >= AWAY) & (y.bar < (end - start) // BAR - 1)]     # orders are taken away at Monday 00:00 UTC, as in R1425
    y["far"] = np.where(~y.taker & (y.away >= 150.), y.usd, 0.)
    return wait, y.groupby("who")[["usd", "far", "won"]].sum()


def mean(wait):
    """One fill a contract and side: the first four hours in which it was reached, its dollars averaged. bp after costs."""
    if not len(wait):
        return np.nan, 0
    w = wait.assign(gu=wait.gain * wait.usd).groupby(["coin", "buy", "bar"], observed=True)[["gu", "usd"]].sum().reset_index().sort_values("bar", kind="stable").drop_duplicates(["coin", "buy"])
    return float((w.gu / w.usd).mean() - COST), len(w)


def small(accounts):
    """Accounts that waited far with 300 to 20,000 dollars, their way out included: mean bp of those dollars, share above zero, how many."""
    a = accounts[accounts.far.between(*SMALL) & (accounts.far >= .45 * accounts.usd)]
    b = 1e4 * a.won / a.far
    return (float(b.mean()), float((b > 0).mean()), len(b)) if len(b) else (np.nan, np.nan, 0)


def word(three):
    v = np.nan_to_num(np.asarray(three, float))                                   # a closure without any such fill gives 0
    return "GONE" if v.mean() <= 0 else "STILL PAID" if v.mean() >= KEEP and (v > 0).sum() >= UP else "LESS"


def load(folder, days):
    return pd.concat([pd.read_parquet(folder / f"{d:%Y-%m-%d}.parquet").astype({"coin": str, "how": str}) for d in days], ignore_index=True)


def past():
    import run_resting_fwd as fwd
    p = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / "data/xyz_4h").glob("*.parquet"))]).drop_duplicates(["coin", "t"]).query("n > 0")
    rows = []
    for start, bars in fwd.closures(far.SPENT[0], "2026-11-06"):
        s = ms(start)
        q = p[(p.t == s - BAR) & p.coin.isin(pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin)].set_index("coin").c
        wait, acc = closure(load(OLD, [start + pd.Timedelta(days=k) for k in range(bars // 6 + 1)]), s, s + (bars + 1) * BAR, q)
        rows.append((pd.Timestamp(start), *mean(wait), *small(acc)))
    a = pd.DataFrame(rows, columns="start bp fills small up accounts".split()).set_index("start")
    v, n = a.bp.fillna(0), len(a)
    text = [f"{n} closures already read: {v.mean():+.0f} bp a fill after costs (deviation {v.std():.0f}, t {v.mean() / v.std() * n ** .5:.1f}), {np.mean(v > 0):.0%} above zero, {a.fills.mean():.0f} fills a closure",
            f"runs of three: lowest {v.rolling(3).mean().min():+.0f}, middle {v.rolling(3).mean().median():+.0f}; small accounts {a.small.mean():+.0f} bp, {(a.up * a.accounts).sum() / a.accounts.sum():.0%} of {a.accounts.sum()} above zero"]
    text += [f"  {q}: {len(z)} closures {z.bp.mean():+.0f} bp, small accounts {z.small.mean():+.0f}" for q, z in a.groupby(a.index.to_period("Q"))]
    b, r = v[v.index >= "2026-04-01"].to_numpy(), np.random.default_rng(7)
    for keep in (1, .5, .25, 0):
        w = [word(x) for x in r.choice(b, (20000, 3)) - b.mean() * (1 - keep)]
        text.append(f"  if {keep:.0%} of the gain since April is left: " + ", ".join(f"{k} {w.count(k) / 20000:.0%}" for k in ("STILL PAID", "LESS", "GONE")))
    text = "\n".join(text)
    (LANE / "results/past.txt").write_text(text + "\n")
    print(text)


def fetch():
    import pyarrow as pa
    names = pa.array(["xyz:" + c for c in pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin])
    NEW.mkdir(parents=True, exist_ok=True)
    for s in CLOSURES:
        for k in range(-1, 3):
            d = f"{pd.Timestamp(s) + pd.Timedelta(days=k):%Y-%m-%d}"
            f = NEW / f"{d}.parquet"
            if not f.exists():
                x = far.day(d, names)
                x = x[x.t < ms(s) + 13 * BAR]                                    # nothing after Monday 04:00 UTC
                x.to_parquet(f.with_suffix(".part"), compression="zstd", index=False)
                f.with_suffix(".part").rename(f)
            print(d, len(pd.read_parquet(f, columns=["t"])), "rows")


def read(folder=None, lane=LANE):
    if hashlib.sha256((lane / "PREREG.md").read_bytes()).hexdigest() != (lane / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page changed after its freeze")
    out, rows = lane / "results/read.txt", []
    if out.exists():
        sys.exit("already read")
    for s in CLOSURES:
        x = load(folder or NEW, [pd.Timestamp(s) + pd.Timedelta(days=k) for k in range(-1, 3)])
        hours = (x.t[x.t >= ms(s)] - ms(s)) // (BAR // 4)
        if hours[hours < 52].nunique() < 52:
            sys.exit(f"{s}: an hour without any trade; nothing written")
        wait, acc = closure(x, ms(s), ms(s) + 13 * BAR)
        rows.append((s, *mean(wait), *small(acc)))
    a = pd.DataFrame(rows, columns="start bp fills small up accounts".split())
    v = a.bp.fillna(0)
    text = [f"word: {word(v)}", f"three closures: {v.mean():+.0f} bp a fill after costs, {(v > 0).sum()} of 3 above zero, {a.fills.sum()} fills",
            f"small accounts that waited far (no word): {a.small.mean():+.0f} bp of the dollars they waited with, {(a.up * a.accounts).sum() / max(a.accounts.sum(), 1):.0%} of {a.accounts.sum()} above zero"]
    text += [f"  {r.start}: {r.bp:+.0f} bp, {r.fills} fills; small accounts {r.small:+.0f} bp, {r.up:.0%} of {r.accounts}" for r in a.itertuples()]
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    {"past": past, "fetch": fetch, "read": read}[sys.argv[1]]() if len(sys.argv) == 2 else sys.exit(__doc__)
