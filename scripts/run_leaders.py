"""R590: the day's strongest and weakest coins after the New York open (R300's rule, M318), on names it never read, at a fee-free venue's cost.
Protocol: experiments/leaders_fresh_v1/PREREG.md.

usage: python scripts/run_leaders.py seen --cache DIR     the 50 most traded names only, already read by R300: reproduction and re-pricing
       python scripts/run_leaders.py power --cache DIR    the chance of each word, from the seen names' own days
       python scripts/run_leaders.py run --cache DIR      the read, once: names ranked 51 to 100 and 101 to 150

At 10:00 New York on each day the NYSE is open: long the 3 names that rose most since 00:00 UTC, short the 3 that fell most, one unit a side,
closed at 24:00 UTC. Prices are Binance hourly closes (the arrays of scripts/learnability.py panel, 2020-01-01 on, hourly)."""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
LANE, COSTS = ROOT / "experiments/leaders_fresh_v1", ROOT / "experiments/zero_fee_book_v1/costs.csv"
DAY0, FIRST, END = np.datetime64("2020-01-01"), 366, 2465   # 2021-01-01 (2020 is reserved) and 2026-10-01, in days
GROUPS = {"1-50": (0, 50), "51-100": (50, 100), "101-150": (100, 150)}
N, LEAST, CASH = 3, 30, 1.21e-4


def ny_hours():
    """Hours from 00:00 UTC to 10:00 New York; 0 when the NYSE is closed."""
    import pandas as pd
    from lab import sessions
    d = pd.date_range("2020-01-01", periods=END, tz="America/New_York") + pd.Timedelta(hours=10)
    k = (d.tz_convert("UTC").tz_localize(None).to_numpy() - (DAY0 + np.arange(END)).astype("datetime64[ns]")) // np.timedelta64(1, "h")
    return np.where(sessions._nyse_open_day(d)[0], k, 0).astype(int)


def cost_line():
    """ln(cost of one side of a $1,000 order, bp) on ln(dollars a day on Binance), over the names Lighter lists."""
    r = [r for r in csv.DictReader(COSTS.read_text().splitlines()) if r["volume_usd"]]
    x, y = (np.log([float(a[k]) for a in r]) for k in ("volume_usd", "mean_bp"))
    b = np.polyfit(x, y, 1)
    return b[0], b[1] + (y - np.polyval(b, x)).var() / 2


def cost_of(usd):
    a, b = cost_line()
    return np.clip(np.exp(a * np.log(np.maximum(usd, 1e4)) + b), .3, 100) * 1e-4


def load(cache):
    return [np.load(cache / f"dyn_{k}.npy", mmap_mode="r") for k in ("close", "volume", "funding")]


def books(cache, groups, fill=0):
    """One row a day and group: day, gain before costs (funding counted), cost at Lighter's line, long leg, short leg, the group's mean move, names, spread, picks."""
    c, v, fund = load(cache)
    out, ks = {g: [] for g in groups}, ny_hours()
    rng = np.random.default_rng(590)
    for d in np.flatnonzero(ks[:END] > 0):
        if d < FIRST + 1:
            continue
        a, e, z = d * 24 - 1, d * 24 + ks[d] - 1, d * 24 + 23                  # last bars before 00:00, before 10:00 New York, before 24:00 UTC
        vol = np.nan_to_num(np.array(v[:, max(FIRST * 24, e - 719):e + 1], float))
        live = np.isfinite(c[:, e]) & (vol[:, -1] > 0)
        size = np.where(live, vol.sum(1) / vol.shape[1], -1)
        order = np.argsort(-size, kind="stable")[:int(live.sum())]
        path, pay = np.array(c[:, e:z + 1], float), np.nan_to_num(np.array(fund[:, e + 1:z + 1], float)).sum(1)
        traded = np.isfinite(path) & (np.array(v[:, e:z + 1]) > 0)
        end = path[np.arange(len(path)), path.shape[1] - 1 - np.argmax(traded[:, ::-1], 1)]
        enter = path[:, fill] if fill else path[:, 0]
        for g in groups:
            lo, hi = GROUPS[g]
            i = order[lo:hi]
            i = i[np.isfinite(c[i, a]) & (np.array(v[i, a]) > 0) & np.isfinite(enter[i])]
            if len(i) < LEAST:
                continue
            move = np.array(c[i, e], float) / np.array(c[i, a], float) - 1 + rng.random(len(i)) * 1e-12
            s, r = np.argsort(move), end[i] / enter[i] - 1 - pay[i]
            top, bot, k = s[-N:], s[:N], cost_of(size[i] * 24)
            out[g].append((d, r[top].mean() - r[bot].mean(), 2 * (k[top].mean() + k[bot].mean()), r[top].mean(), -r[bot].mean(), r.mean(), len(i), move[top].mean() - move[bot].mean(), tuple(i[top]), tuple(i[bot]), tuple(r[top]) + tuple(-r[bot])))
    return out


def nw(x, lag=5):
    e, n = x - x.mean(), len(x)
    return x.mean() / np.sqrt((e @ e / n + 2 * sum((1 - j / (lag + 1)) * (e[j:] @ e[:-j]) / n for j in range(1, lag + 1))) / n)


def say(label, rows):
    d, g, k = (np.array([r[j] for r in rows], float) for j in (0, 1, 2))
    y, best = (DAY0 + d.astype(int)).astype("datetime64[Y]").astype(int) + 1970, np.sort(g - k)[::-1]
    b = lambda x: f"{1e4 * x.mean():+.1f}"
    print(f"{label:9s} {len(g)} days: before costs {b(g)} bp a day (t {nw(g):+.2f}), cost {b(k)}, net {b(g - k)} (t {nw(g - k):+.2f}), at twice the cost {b(g - 2 * k)} | deviation {1e4 * g.std():.0f}, middle day {1e4 * np.median(g - k):+.1f}, "
          f"days above zero {np.mean(g > k):.0%}, skew {np.mean((g - g.mean()) ** 3) / g.std() ** 3:+.1f}, without the 10 best days {1e4 * best[10:].sum() / len(g):+.1f}, best {1e2 * best[0]:+.0f}%, worst {1e2 * best[-1]:+.0f}%\n"
          f"          long leg {b(np.array([r[3] for r in rows]))}, short leg {b(np.array([r[4] for r in rows]))}, all names {b(np.array([r[5] for r in rows]))} | before costs, by year " + " ".join(f"{a} {b(g[y == a])}" for a in np.unique(y)) + " | net " + " ".join(f"{b((g - k)[y == a])}" for a in np.unique(y)))


def word(g, k):
    """The answer, from the daily gain before costs and the daily cost of the book held on the fresh names."""
    se = abs(g.mean() / nw(g))
    if nw(g - k - CASH) >= 2.8 and (g - 2 * k).mean() > 0:
        return "PAYS"
    if nw(g) >= 2.8:
        return "REAL"
    if nw(g) <= -2.8:
        return "REVERSED"
    return "ABSENT" if g.mean() + 1.96 * se < 36e-4 else "UNDECIDED"


def together(a, b):
    """The money split in two halves between the groups that have a book that day."""
    a, b = ({x[0]: x for x in y} for y in (a, b))
    mix = lambda x: (x[0][0],) + tuple(np.mean([[y[j] for j in (1, 2, 3, 4, 5)] for y in x], 0)) + (sum(y[6] for y in x), np.mean([y[7] for y in x]))
    return [mix([y[d] for y in (a, b) if d in y]) for d in sorted(set(a) | set(b))]


def thirds(rows):
    """Days cut by the distance between the strongest and the weakest, against the distances of the 250 days before."""
    s, out = np.array([r[7] for r in rows]), {"small": [], "middle": [], "large": []}
    for i in range(250, len(rows)):
        lo, hi = np.quantile(s[i - 250:i], [1 / 3, 2 / 3])
        out["small" if s[i] <= lo else "large" if s[i] > hi else "middle"].append(rows[i])
    return out


def seen(cache):
    import pandas as pd
    r = books(cache, ["1-50"])["1-50"]
    old = pd.read_csv(ROOT / "experiments/intrars_v1/results/days.csv").query("strategy == 'us10 n3 follow'")
    d, g = np.array([x[0] for x in r]) - FIRST, np.array([x[1] for x in r])
    m = old.set_index("day").gross.reindex(d).to_numpy()
    ok = np.isfinite(m)
    print(f"R300's file: {len(old)} days, mean {1e4 * old.gross.mean():+.1f}; here {len(g)}; days in common {ok.sum()}, same gain within 1 bp on {np.mean(np.abs(m[ok] - g[ok]) < 1e-4):.1%}, correlation {np.corrcoef(m[ok], g[ok])[0, 1]:.4f}, means {1e4 * m[ok].mean():+.1f} and {1e4 * g[ok].mean():+.1f}")
    say("1-50", r)
    for k, x in thirds(r).items():
        say(k, x)
    say("1 h late", books(cache, ["1-50"], 1)["1-50"])


def power(cache, n=4000):
    """Weeks (5 days) of the seen book drawn at random, twice, to make two groups whose correlation is set; `word` decides."""
    r = books(cache, ["1-50"])["1-50"]
    g, rng = np.array([x[1] for x in r]), np.random.default_rng(590)
    T, e, k = len(g) // 5 * 5, g - g.mean(), 30e-4
    draw = lambda: e[(rng.integers(0, len(g) // 5, T // 5)[:, None] * 5 + np.arange(5)).ravel()]
    for c in (.3, .7):
        for lab, mean in (("nothing", 0), ("half of the seen gain", 36e-4), ("two thirds", 48e-4), ("the seen gain", 72e-4)):
            w = []
            for _ in range(n):
                a, b, z = draw(), draw(), draw()
                x = (c ** .5 * z + (1 - c) ** .5 * (a + b) / 2) + mean
                w.append(word(x, np.full(T, k)))
            print(f"correlation {c}, {lab:22s}" + ", ".join(f"{s} {np.mean(np.array(w) == s):.0%}" for s in ("PAYS", "REAL", "UNDECIDED", "ABSENT", "REVERSED")))


def big_ones(b):
    """What the largest single positions and the largest name make of the whole, and the gain without positions that moved by half or more."""
    p = [(x / N / 2, i) for g in ("51-100", "101-150") for r in b[g] for x, i in zip(r[10], r[8] + r[9])]
    x, i = np.array([a for a, _ in p]), np.array([a for _, a in p])
    days, by = sum(len(b[g]) for g in ("51-100", "101-150")) / 2, np.bincount(i, x)
    far = np.abs(x) * N * 2 >= .5
    top = np.argsort(-np.abs(by))[:3]
    print(f"positions: {len(x)}, of which {far.sum()} moved by half or more and make {1e4 * x[far].sum() / days:+.1f} bp a day; without them {1e4 * x[~far].sum() / days:+.1f}; the three largest names (by size): "
          + ", ".join(f"number {k} {1e4 * by[k] / days:+.1f}" for k in top) + " bp a day (each group counted as half, every day)")


def sealed(cache):
    """The page, the program and the arrays are those of the freeze, and the read has not been made."""
    import hashlib
    import json
    h = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    want = json.loads((LANE / "inputs.json").read_text())
    for k, v in want.items():
        assert h(cache / k[6:] if k.startswith("cache/") else ROOT / k) == v, k
    assert h(LANE / "PREREG.md") == (LANE / "PREREG.sha256").read_text().split()[0], "PREREG.md"
    assert not (LANE / "results/daily.csv").exists(), "already read"


def run(cache):
    sealed(cache)
    b = books(cache, list(GROUPS))
    r = together(b["51-100"], b["101-150"])
    say("51-150", r)
    print("ANSWER:", word(*(np.array([x[j] for x in r]) for j in (1, 2))))
    for g in ("51-100", "101-150"):
        say(g, b[g])
    for lab, w in (("to 2023", lambda d: d < 1461), ("from 2024", lambda d: d >= 1461), ("from 7/25", lambda d: d >= 2008)):
        say(lab, [x for x in r if w(x[0])])
    for k, x in thirds(r).items():
        say(k, x)
    big_ones(b)
    late = books(cache, ["51-100", "101-150"], 1)
    say("1 h late", together(late["51-100"], late["101-150"]))
    s = {x[0]: x[1] for x in b["1-50"]}
    x, y = np.array([s[a[0]] for a in r if a[0] in s]), np.array([a[1] for a in r if a[0] in s])
    beta = np.cov(x, y)[0, 1] / x.var(ddof=1)
    print(f"beside the 1-50 book on the same days: correlation {np.corrcoef(x, y)[0, 1]:.2f}, slope {beta:.2f}, gain not explained by it {1e4 * (y - beta * x).mean():+.1f} bp a day (t {nw(y - beta * x):+.2f})")
    with open(LANE / "results/daily.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["day", "group", "gain", "cost", "names", "spread"])
        w.writerows([str(DAY0 + int(x[0])), g, f"{x[1]:.8f}", f"{x[2]:.8f}", x[6], f"{x[7]:.6f}"] for g in GROUPS for x in b[g])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("do", choices=("seen", "power", "run"))
    p.add_argument("--cache", type=Path, required=True)
    a = p.parse_args()
    globals()[a.do](a.cache)
