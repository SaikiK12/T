"""CEQ3: a capped funding rate is a constant plus a call minus a put on the venue's premium. Does that option value,
read from the trailing premium, forecast the next 14 days' funding better than trailing funding alone?

    F = P + clamp(r - P, -c, +c) = r + (P - r - c)+ - (r - c - P)+          (an identity, per 8 hours)
    E[F] for P ~ N(m, s^2) = r + s psi((m - r - c)/s) - s psi((r - c - m)/s),   psi(x) = x Phi(x) + phi(x)

Hyperliquid: r = 0.01%, c = 0.05% since 2023-12-11 22:00 UTC (0.03% before), paid hourly at one eighth. `check` compares
the formula with every recorded hour. `test` is the registered read (docs/reviews/open_questions.md, CEQ3): walk-forward
by month from 2024-07 on coin-days, target the mean funding of the next 14 days in bp a day, features known at the end
of the day; model A = (14-day mean, EWMA 0.35), model B = A + the option value, whose spread s is the one of a grid that
fits best on past data only. A target window that ends after a month's first day never trains that month.

usage: python scripts/measure_capped_funding.py {check|test}
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data/hyperliquid/funding"
R, C, SWITCH, END = 1e-4, 5e-4, 1702332000000 + 3_600_000, 1790812800000   # 2023-12-11 23:00 and 2026-10-01 UTC
H, GRID = 14, (1e-4, 2e-4, 3e-4, 5e-4, 8e-4, 1.2e-3, 2e-3)


def rate(p, r=R, c=C):
    return (p + np.clip(r - p, -c, c)) / 8


def option_value(m, s, r=R, c=C):
    """Expected 8-hour funding when the premium is N(m, s^2)."""
    def psi(x):
        return x * norm.cdf(x) + norm.pdf(x)
    return r + s * psi((m - r - c) / s) - s * psi((r - c - m) / s)


def coins():
    for f in sorted(DATA.glob("*.parquet")):
        d = pd.read_parquet(f)
        yield f.stem, d[d.t < END]


def check():
    rows = []
    for c, d in coins():
        d = d[d.t >= SWITCH]
        e = np.abs(d.rate - rate(d.premium.astype(float))) < 2e-9
        dead = (d.rate == 0) & (d.premium == 0)
        rows.append((c, len(d), e.sum(), dead.sum(), (e | dead).mean(), (np.abs(R - d.premium) <= C).mean()))
    x = pd.DataFrame(rows, columns=["coin", "hours", "exact", "dead", "explained", "pinned"])
    print(x.sort_values("explained").head(12).round(4).to_string(index=False))
    print(f"{len(x)} coins, {x.hours.sum()} hours: exact {x.exact.sum() / x.hours.sum():.5f}, dead contract "
          f"{x.dead.sum() / x.hours.sum():.5f}, neither {(x.hours * (1 - x.explained)).sum():.0f} hours; "
          f"median share pinned {x.pinned.median():.2f}")


def panel():
    out = []
    for c, d in coins():
        d = d[(d.t >= SWITCH) & ~((d.rate == 0) & (d.premium == 0))]
        g = d.assign(day=d.t // 86_400_000).groupby("day").agg(f=("rate", "sum"), p=("premium", "mean"), n=("rate", "size"))
        g = g[g.n >= 20].reindex(range(int(g.index.min()), int(g.index.max()) + 1)) if len(g) else g
        if len(g) < 60:
            continue
        f = g.f * 1e4
        out.append(pd.DataFrame({"coin": c, "day": g.index, "m14": f.rolling(H, min_periods=12).mean(),
                                 "ew": f.ewm(alpha=0.35, min_periods=12).mean(), "p": g.p.rolling(H, min_periods=12).mean(),
                                 "y": f.rolling(H, min_periods=12).mean().shift(-H)}))
    return pd.concat(out).dropna()


def fit(x, y):
    A = np.column_stack([np.ones(len(x)), x])
    return np.linalg.lstsq(A, y, rcond=None)[0]


def pred(b, x):
    return np.column_stack([np.ones(len(x)), x]) @ b


def test():
    z = panel()
    z["month"] = pd.to_datetime(z.day, unit="D").dt.to_period("M")
    res = []
    for mo in pd.period_range("2024-07", "2026-09", freq="M"):
        d0 = mo.start_time.value // 86_400_000_000_000
        tr, te = z[z.day + H < d0], z[z.month == mo]
        if len(te) == 0:
            continue
        a = ["m14", "ew"]
        ba = fit(tr[a].to_numpy(), tr.y.to_numpy())
        best = None
        for s in GRID:
            X = np.column_stack([tr[a], 3e4 * option_value(tr.p.to_numpy(), s)])
            b = fit(X, tr.y.to_numpy())
            sse = ((tr.y - pred(b, X)) ** 2).sum()
            if best is None or sse < best[0]:
                best = (sse, s, b)
        _, s, bb = best
        Xt = np.column_stack([te[a], 3e4 * option_value(te.p.to_numpy(), s)])
        res.append(te.assign(a=pred(ba, te[a].to_numpy()), b=pred(bb, Xt), s=s, mu=tr.y.mean()))
    r = pd.concat(res)
    ea, eb, e0 = (r.y - r.a) ** 2, (r.y - r.b) ** 2, (r.y - r.mu) ** 2
    print(f"{len(r)} coin-days, {r.coin.nunique()} coins, {r.day.nunique()} days; out-of-sample R2: A "
          f"{1 - ea.sum() / e0.sum():.4f}, B {1 - eb.sum() / e0.sum():.4f}, gain {(ea.sum() - eb.sum()) / e0.sum():.4f}")
    blk = r.assign(ea=ea, eb=eb, e0=e0, k=r.day // 28).groupby("k")[["ea", "eb", "e0"]].sum().to_numpy()
    rng = np.random.default_rng(565)
    g = [(lambda q: (q[:, 0].sum() - q[:, 1].sum()) / q[:, 2].sum())(blk[rng.integers(0, len(blk), len(blk))]) for _ in range(4000)]
    print(f"28-day blocks ({len(blk)}): 95% interval of the gain {np.quantile(g, .025):.4f} to {np.quantile(g, .975):.4f}")
    by = r.assign(ea=ea, eb=eb, e0=e0, year=r.month.dt.year).groupby("year")[["ea", "eb", "e0"]].sum()
    print("by year", {int(y): round((v.ea - v.eb) / v.e0, 4) for y, v in by.iterrows()})
    top = r.assign(d=ea - eb).groupby("coin").d.sum().sort_values()
    out = ~r.coin.isin([top.index[-1]])
    print(f"largest coin {top.index[-1]}; gain without it {(ea[out].sum() - eb[out].sum()) / e0[out].sum():.4f}")
    pin = r[(r.m14 - 3).abs() < 0.3]          # 0.01% x 3 a day = 3 bp: pinned nearly all of the 14 days
    q = pd.qcut(pin.p, 5, labels=False, duplicates="drop")
    print("pinned coin-days", len(pin)); print(pin.groupby(q).agg(p_bp=("p", lambda v: v.mean() * 1e4), next14=("y", "mean"),
                                               over6=("y", lambda v: (v > 6).mean()), n=("y", "size")).round(3).to_string())


if __name__ == "__main__":
    {"check": check, "test": test}[sys.argv[1]]()
