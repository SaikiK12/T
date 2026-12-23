"""Does a strategy that keeps learning beat one learned once? (DYN1, M600, 2026-12-22; read in docs/methods/adaptive_policy.md)

usage: python scripts/learnability.py certify            the formula and the estimator on made-up edges of known life
       python scripts/learnability.py panel --cache DIR  one file of closes, volumes and funding from data/ (about a minute)
       python scripts/learnability.py days --cache DIR   static against dynamic on the 100 most traded coins, 2022-01 to 2026-09
       python scripts/learnability.py hours --cache DIR  the same every hour on the 50 most traded coins
       python scripts/learnability.py fees --cache DIR   written after the read: the hourly rule filled at the next hour's average price,
                                                         slowed 1 to 72 hours, funding paid, net at fees of 0.5 to 5 bp
       python scripts/learnability.py out --data DIR     the price of being out, checked on R576's 201 strategies after its read (2026-12-23)
       (add --placebo SEED to deal each day's or hour's returns to the coins at random: every rule must then earn nothing)

Formula. An edge m moves: mean mbar, standard deviation tau, half-life H days, dm = -k (m - mbar) dt + tau sqrt(2k) dW with
k = ln 2 / H. It is only seen through B results a day of standard deviation s. The best linear tracker (Kalman-Bucy) then knows,
at best, the share  c(L) = 1 - (sqrt(1 + 2L) - 1) / L  of tau^2, with one number without unit,  L = B H (tau / s)^2 / ln 2.
L small: learning follows noise, only mbar pays (understanding who pays). L large: the tracker knows the edge of the day.

Model on the coins: each day, next return on the ranks of K signals (Fama and MacBeth; Lewellen 2015); the K slopes are the edges.
Static: the mean slope of the days before 2022, never changed. Dynamic: exponentially weighted means of all past slopes, half-lives
30, 90, 180 and 365 days (hours: 7, 30, 90 and 180 days), averaged, so no choice and no hindsight. Same signals, coins, book and cost."""
import argparse
import io
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DAY = 86_400_000
T0 = 1_577_836_800_000                                          # 2020-01-01
N_DAYS = 2465                                                   # to 2026-09-30 included
CUT = 731                                                       # 2022-01-01
LIVES = (30, 90, 180, 365)
FEE = 5e-4                                                      # taker, one side, share of the amount traded


def captured(L):
    return 1 - (np.sqrt(1 + 2 * L) - 1) / L


def fit_edge(b, lives=(5, 10, 20, 40, 80, 160, 320, 640), ratio=np.geomspace(.01, 1, 21)):
    """Likelihood of b = m + noise on a grid of half-life and tau/s (sd of b fixed at its own, mean at its own). Rows: series.
    Returns the summed log-likelihood grid, whose maximum gives the pooled half-life and tau/s."""
    b = np.atleast_2d(b)
    z = (b - b.mean(1, keepdims=True)) / b.std(1, keepdims=True)
    phi = 2.0 ** (-1 / np.array(lives, float))[:, None]
    q = ratio[None, :] ** 2
    tau2, s2 = q / (1 + q), 1 / (1 + q)
    ll = np.zeros((len(lives), len(ratio)))
    for y in z:
        m, P = np.zeros_like(ll), np.broadcast_to(tau2, ll.shape).copy()
        for v in y:
            F = P + s2
            e = v - m
            ll -= .5 * (np.log(F) + e * e / F)
            K = P / F
            m, P = phi * (m + K * e), phi ** 2 * P * (1 - K) + (1 - phi ** 2) * tau2
    i, j = np.unravel_index(ll.argmax(), ll.shape)
    flat = (z.size * -.5)                                       # the same likelihood with no moving edge
    return lives[i], ratio[j], ll[i, j] - flat, ll


def out_gain(S, q, rho, N, wild=1.0):
    """Yearly Sharpe gained by a rule that is out a share q of the time (cash counts for zero), before its trades. S: yearly Sharpe held; rho:
    correlation between being in (1 or 0) and the gain of the same period; N: periods a year; wild: volatility of the periods out / of the
    periods in. Exact when the mean of one period is small beside its deviation. With wild = 1 it is sqrt(N) rho sqrt(q) - S (1 - sqrt(1 - q))."""
    return np.sqrt(1 - q + q * wild ** 2) * (np.sqrt(N) * rho * np.sqrt(q) + S * np.sqrt(1 - q)) - S


def out_needed(S, q, N):
    """The correlation at which such a rule gains nothing when the periods out are as wild as the others."""
    return S * (1 - np.sqrt(1 - q)) / np.sqrt(N * q)


def wild_needed(q):
    """How much wilder the periods out must be for a rule that knows nothing of the mean (rho = 0) to gain nothing."""
    return np.sqrt((2 - q) / (1 - q))


def parts(on, r, N):
    """Share out, rho, wildness, Sharpe held, gain measured; then the gain cut in three: price of being out, what the rule knows, calm."""
    on = np.asarray(on, float)
    q, S, x = 1 - on.mean(), r.mean() / r.std() * np.sqrt(N), on * r
    rho, wild = np.corrcoef(on, r)[0, 1], r[on == 0].std() / r[on > 0].std()
    price, flat = -S * (1 - np.sqrt(1 - q)), out_gain(S, q, rho, N)
    return q, rho, wild, S, x.mean() / x.std() * np.sqrt(N) - S, price, flat - price, out_gain(S, q, rho, N, wild) - flat


def out_table(folder, stocks):
    """Formula against measure, before charges: the sixteen in-or-out rules of R576 (months, strategies) and the 200-day rule of R577 (days)."""
    import run_market_rule as market
    from run_rulebook import FIRST, MIN_LIVE, RULES, load as published, net, prepare
    head = "share out, wildness out / in | price of being out, what the rule knows (rho), calm | formula, measured"
    strats, every = prepare(published(folder)), []
    rules = [(k, f) for d in ("hold", "stop", "retire") for k, f in RULES[d].items() if k.startswith(("past", "mean", "sum", "fall", "month", "live", "pen", "cus"))]
    for label, (lo, hi) in {"live months to 2012": FIRST, "2013-2025": (2013 * 12, 2026 * 12)}.items():
        print(f"{label}, strategies in at least 12 months and out at least 12: number | {head}, after charges")
        for name, rule in rules:
            rows = []
            for s in strats:
                k = (np.arange(len(s["r"])) >= s["n0"]) & (s["m"] >= lo) & (s["m"] < hi)
                w = np.asarray(rule(s), float)
                if k.sum() < MIN_LIVE or min(w[k].sum(), (1 - w[k]).sum()) < 12:
                    continue
                a, b = net(s, w)[k[s["n0"]:]], net(s, np.ones(len(w)))[k[s["n0"]:]]                     # net() starts at the first live month
                rows.append((*parts(w[k], s["r"][k], 12), (a.mean() / a.std() - b.mean() / b.std()) * np.sqrt(12)))
            if len(rows) < 20:
                continue
            every += rows
            q, rho, wild, S, real, price, knows, calm, paid = np.mean(rows, 0)
            print(f"  {name:8s} {len(rows):3d} | {q:4.0%} {wild:.2f} | {price:+.3f} {knows:+.3f} ({rho:+.3f}) {calm:+.3f} | {price + knows + calm:+.3f} {real:+.3f}, {paid:+.3f}")
    a = np.array(every)
    print(f"  one strategy, one rule, one window at a time ({len(a)}): correlation of formula and measure {np.corrcoef(a[:, 5:8].sum(1), a[:, 4])[0, 1]:.3f}, mean distance {np.abs(a[:, 5:8].sum(1) - a[:, 4]).mean():.4f}")
    print(f"the 200-day rule on the stock market, by day: {head}; share of the gain kept, share of the squared moves borne")
    for name in market.FILES:
        d, e, f = market.load(stocks, name)
        w = market.exposure("average200", e, f, d)
        for label, lo, hi in (("all the read", 20000101 if name == "United States" else 19910701, 99999999), ("2013-2026", 20130101, 99999999)):
            k = (d >= lo) & (d < hi)
            q, rho, wild, S, real, price, knows, calm = parts(w[k], e[k], 252)
            print(f"  {name:13s} {label:12s} | {q:4.0%} {wild:.2f} | {price:+.3f} {knows:+.3f} ({rho:+.3f}) {calm:+.3f} | {price + knows + calm:+.3f} {real:+.3f}; {(w[k] * e[k]).sum() / e[k].sum():.0%}, {(w[k] * e[k] ** 2).sum() / (e[k] ** 2).sum():.0%}")
    print("rho needed to gain nothing when the periods out are as wild as the others, by yearly Sharpe held (0.2, 0.5, 1, 3), out a quarter / a half of the time")
    for N, word in ((12, "a month"), (252, "a day")):
        print(f"  {word}: " + "; ".join(f"{S:g}: {out_needed(S, .25, N):.3f} / {out_needed(S, .5, N):.3f}" for S in (.2, .5, 1, 3)))
    print("wildness needed when the rule knows nothing of the mean: " + ", ".join(f"out {q:.0%} {wild_needed(q):.2f}" for q in (.05, .1, .25, .5)))


def certify():
    rng = np.random.default_rng(1)
    print("share of the moving edge a tracker knows: formula, then simulation (exact filter, 200,000 days)")
    for H, r in ((20, .05), (90, .05), (90, .2), (365, .2), (365, .6)):
        phi, n = 2 ** (-1 / H), 200_000
        e, z = rng.normal(size=n) * r * np.sqrt(1 - phi ** 2), rng.normal(size=n)
        m, P, x, num, den = 0., r * r, 0., 0., 0.
        for t in range(n):
            x = phi * x + e[t]
            m, P = phi * m, phi ** 2 * P + (1 - phi ** 2) * r * r
            num += (x - m) ** 2
            den += x * x
            K = P / (P + 1)
            m, P = m + K * (x + z[t] - m), P * (1 - K)
        L = H * r * r / np.log(2)
        print(f"  half-life {H:3d} days, tau/s {r:.2f}, L {L:6.2f}:  {captured(L):.2f}  {1 - num / den:.2f}")
    print("estimator on 14 made-up series of 1,734 days: true half-life and tau/s, then found (gain in log-likelihood)")
    for H, r in ((80, .2), (20, .1), (320, .1), (80, 0.)):
        phi = 2 ** (-1 / H)
        x = np.zeros((14, 1734))
        x[:, 0] = r * rng.normal(size=14)
        for t in range(1, 1734):
            x[:, t] = phi * x[:, t - 1] + r * np.sqrt(1 - phi ** 2) * rng.normal(size=14)
        h, q, g, _ = fit_edge(x + rng.normal(size=x.shape))
        print(f"  {H:3d} {r:.2f}  ->  {h:3d} {q:.2f} ({g:.1f})")


def funding_rows(name):
    """(settlement time in ms, rate) of one coin, from the lab's table or from Binance's monthly files; None if neither is held."""
    import pandas as pd
    f = ROOT / "data/fundingRate" / f"{name}.parquet"
    if f.exists():
        g = pd.read_parquet(f)
        return g.t.to_numpy("int64"), g.rate.to_numpy(float)
    files = sorted((ROOT / "data/fresh_funding/raw/data/futures/um/monthly/fundingRate" / name).glob("*.zip"))
    if not files:
        return None
    g = pd.concat([pd.read_csv(io.BytesIO(zipfile.ZipFile(z).read(zipfile.ZipFile(z).namelist()[0]))) for z in files])
    return g.calc_time.to_numpy("int64"), g.last_funding_rate.to_numpy(float)


def one(path):
    """Hourly closes and dollar volumes, and the funding paid in each hour (a settlement at 08:00 belongs to the hour that ends then)."""
    import pandas as pd
    d = pd.read_parquet(path, columns=["t", "close", "volume", "quote_volume"])
    h = ((d.t.to_numpy("int64") - T0) // 3_600_000).astype(int)
    ok = (h >= 0) & (h < N_DAYS * 24)
    c, v, fund = np.full(N_DAYS * 24, np.nan), np.zeros(N_DAYS * 24), np.full(N_DAYS * 24, np.nan)
    c[h[ok]], v[h[ok]] = d.close.to_numpy(float)[ok], d.quote_volume.to_numpy(float)[ok]
    fill = np.full(N_DAYS * 24, np.nan)
    q = d.volume.to_numpy(float)
    fill[h[ok]] = np.where(q > 0, d.quote_volume.to_numpy(float) / np.where(q > 0, q, 1), np.nan)[ok]
    g = funding_rows(Path(path).stem)
    if g is not None:
        k = (g[0] + 60_000 - T0) // 3_600_000 - 1
        use = (k >= 0) & (k < N_DAYS * 24)
        fund = np.bincount(k[use].astype(int), g[1][use], N_DAYS * 24)
    return Path(path).stem, c.astype("float32"), v.astype("float32"), fund.astype("float32"), fill.astype("float32")


def panel(cache):
    files = sorted((ROOT / "data/klines_1h").glob("*.parquet")) + sorted((ROOT / "data/klines_1h_fresh").glob("*.parquet"))
    files = list({f.stem: f for f in files[::-1]}.values())
    with ProcessPoolExecutor(4) as ex:
        out = list(ex.map(one, map(str, files), chunksize=8))
    for i, k in enumerate(("close", "volume", "funding", "fill"), 1):
        np.save(cache / f"dyn_{k}.npy", np.array([o[i] for o in out]))
    print(len(out), "coins;", sum(np.isfinite(o[3]).any() for o in out), "with funding")


def load(cache, step):
    """Closes, volumes and funding by hour (step 1) or by day (step 24: the last hour traded, sums)."""
    c, v, f = (np.load(cache / f"dyn_{k}.npy") for k in ("close", "volume", "funding"))
    if step == 1:
        return c, v, f
    c, v, f = (x.reshape(len(x), -1, step) for x in (c, v, f))
    last = np.where(np.isfinite(c), np.arange(step), -1).max(2)
    close = np.where(last >= 0, np.take_along_axis(c, np.maximum(last, 0)[..., None], 2)[..., 0], np.nan)
    return close.astype(float), v.sum(2).astype(float), f.sum(2).astype(float)


def back(x, n):
    y = np.full_like(x, np.nan)
    y[:, n:] = x[:, :-n]
    return y


def roll(x, n):
    """Mean of the last n values, missing ones left out."""
    ok = np.isfinite(x)
    s, k = (np.cumsum(np.pad(z, ((0, 0), (1, 0))), 1, dtype=float) for z in (np.where(ok, x, 0), ok))
    y = np.full(x.shape, np.nan, "float32")
    d = k[:, n:] - k[:, :-n]
    y[:, n - 1:] = np.where(d > 0, (s[:, n:] - s[:, :-n]) / np.maximum(d, 1), np.nan)
    return y


def top(x, n):
    y = np.full_like(x, np.nan)
    y[:, n - 1:] = np.nanmax(np.lib.stride_tricks.sliding_window_view(x, n, axis=1), -1)
    return y


def signals(c, v, fund, step):
    p = np.log(c)
    r = p - back(p, 1)
    if step == 1:
        s = {f"past {n} h": p - back(p, n) for n in (1, 2, 6, 24, 72)}
        s["volatility 24 h"] = np.sqrt(roll(r * r, 24))
        s["volume 1 h / 24 h"] = np.log(v + 1) - np.log(roll(v, 24) + 1)
        s["funding 24 h"] = roll(fund, 24)
        return s
    s = {f"past {n} d": p - back(p, n) for n in (1, 3, 7, 14, 28, 56)}
    m, q = roll(r, 28), roll(r * r, 28)
    sd = np.sqrt(np.maximum(q - m * m, 1e-12))
    s["volatility 28 d"] = sd
    s["best day of 7"] = top(r, 7)
    s["fall from 28 d high"] = p - top(p, 28)
    s["volume 3 d / 28 d"] = np.log(roll(v, 3) + 1) - np.log(roll(v, 28) + 1)
    s["size (volume)"] = np.log(roll(v, 28) + 1)
    s["skew 28 d"] = (roll(r ** 3, 28) - 3 * m * q + 2 * m ** 3) / sd ** 3
    s["funding 7 d"] = roll(fund, 7)
    s["funding 7 d / 28 d"] = roll(fund, 7) - roll(fund, 28)
    return s


def ranks(x):
    """Centred ranks (-0.5 to 0.5) down each column; a missing value sits at 0."""
    ok = np.isfinite(x)
    n = ok.sum(0)
    o = np.where(ok, x, np.inf).argsort(0).argsort(0)
    return np.where(ok, (o + .5) / np.maximum(n, 1) - .5, 0.).astype("float32")


def ewma(b, life):
    """Mean of the slopes known before each step: the slope of step t needs the return of step t + 1, so step t uses slopes to t - 1."""
    k, out, num, den = .5 ** (1 / life), np.zeros_like(b), np.zeros(b.shape[0]), 0.
    for t in range(1, b.shape[1]):
        num, den = k * num + b[:, t - 1], k * den + 1
        out[:, t] = num / den
    return out


def nw(x, lag=10):
    e, n = x - x.mean(), x.size
    s = e @ e / n + 2 * sum((1 - j / (lag + 1)) * (e[j:] @ e[:-j]) / n for j in range(1, lag + 1))
    return x.mean() / np.sqrt(s / n)


def book(X, m):
    """Forecast of each coin from the slopes m, as centred ranks: half long, half short, one of capital in all."""
    w = ranks(np.einsum("kit,kt->it", X, m))
    return w / np.maximum(np.abs(w).sum(0), 1e-12)


def spread(w, who, n):
    """The same book by coin, so that its trades can be counted."""
    z = np.zeros((n, w.shape[1]), "float32")
    np.put_along_axis(z, who, w, 0)
    return z


def slopes(X, y):
    """One regression across the coins at each step: returns, trimmed at 1% and 99%, on the signals' ranks, with a slight ridge."""
    K, M, T = X.shape
    lo, hi = np.quantile(y, (.01, .99), axis=0)
    z = np.clip(y, lo, hi)
    z = z - z.mean(0)
    A = np.einsum("kit,lit->tkl", X, X) + 1e-3 * M * np.eye(K)
    return np.linalg.solve(A, np.einsum("kit,it->tk", X, z)[..., None])[..., 0].T.astype(float)


def study(cache, step, placebo):
    import warnings
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    per, M, slow = 24 // step, {24: 100, 1: 50}[step], {24: 7, 1: 24}[step]
    lives = {24: LIVES, 1: tuple(24 * h for h in (7, 30, 90, 180))}[step]
    c, v, fund = load(cache, step)
    N, T = c.shape
    liquid = roll(v, 28 * per)
    liquid[(np.cumsum(np.isfinite(c), 1) < 60 * per) | ~np.isfinite(c)] = -1
    who = np.argpartition(-liquid, M - 1, 0)[:M]                                 # the M most traded, 60 days old, trading now
    take = lambda x: np.take_along_axis(x, who, 0)
    start = int(np.flatnonzero((take(liquid) > 0).sum(0) >= 30)[0])                 # from the first step with 30 of them
    here = take(liquid) > 0
    cut, end = CUT * per, T - 1
    ret = np.nan_to_num(np.clip(np.roll(c, -1, 1) / c - 1, -.9, 3))                # a coin that stops trading keeps its last price
    pay = np.nan_to_num(np.roll(fund, -1, 1))
    X = np.array([ranks(np.where(here, take(x), np.nan)) for x in signals(c, v, fund, step).values()])
    held = take(np.isfinite(fund)) & here
    years = (np.datetime64("2020-01-01") + np.arange(T) // per).astype("datetime64[Y]").astype(int) + 1970
    out = {}
    for name, y, ok in (("next return", take(ret), here), ("next funding", take(pay), held), ("next return less funding", take(ret - pay), here))[:1 if step == 1 else 3]:
        y = np.where(ok, y, 0).astype(float)
        if placebo:
            o = np.random.default_rng(placebo).random(y.shape).argsort(0)
            y = np.take_along_axis(y, o, 0)
        Z = np.where(ok, X, 0)
        b = slopes(Z, y)
        b[:, :start] = 0
        pad = lambda f: np.hstack([np.zeros((len(b), start)), f])
        rules = {"static": np.repeat(b[:, start:cut - 1].mean(1)[:, None], T, 1), "all the past": pad(ewma(b[:, start:], 1e12))}
        fast = [pad(ewma(b[:, start:], h)) for h in lives]
        rules |= {f"half-life {h // per} d": f for h, f in zip(lives, fast)} | {"dynamic": sum(fast) / len(fast)}
        print(f"\n{name}, every {step} h: {M} coins, learned from {np.datetime64('2020-01-01') + start // per}, read {years[cut]} to {years[end]}")
        for lab, z in (("before 2022", b[:, start:cut - 1]), ("after", b[:, cut:end])):
            z = z[:, :z.shape[1] // per * per].reshape(len(z), -1, per).mean(2)             # the edges of a day
            h, q, g, _ = fit_edge(z)
            print(f"  slopes {lab}: half-life {h} d, tau/s of a day {q:.2f}, L {h * q * q / np.log(2):.2f}, share known at best {captured(h * q * q / np.log(2)):.0%} (gain in likelihood {g:.1f})")
        a, e = b[:, start:cut - 1].mean(1), b[:, cut:end].mean(1)
        print(f"  slopes with the same sign before and after: {(np.sign(a) == np.sign(e)).sum()} of {len(b)}, correlation {np.corrcoef(a, e)[0, 1]:+.2f}")
        day = lambda x: x[cut:cut + (end - cut) // per * per].reshape(-1, per).sum(1)
        yr = years[cut:cut + (end - cut) // per * per:per]
        for k, m in rules.items():
            w = spread(book(Z, m), who, N)
            w7 = np.nan_to_num(roll(w, slow))
            full = np.zeros((N, T))
            np.put_along_axis(full, who, y, 0)
            if not placebo:
                full = {"next return": ret, "next funding": pay}.get(name, ret - pay)                   # a slow book also holds coins that left the list
            res = []
            for z in (w, w7):
                gross, turn = (z * full).sum(0), np.r_[0, np.abs(np.diff(z, axis=1)).sum(0)]
                res += [day(gross), day(gross - FEE * turn), day(turn)]
            out[name, k] = res
            g, n, u, g7, n7, u7 = res
            print(f"  {k:15s} gross {1e4 * g.mean():+7.2f} bp a day (t {nw(g):+.2f}), traded {u.mean():.2f}, net {1e4 * n.mean():+8.2f} | slow book gross {1e4 * g7.mean():+6.2f} "
                  f"({nw(g7):+.2f}), traded {u7.mean():.2f}, net {1e4 * n7.mean():+7.2f} ({nw(n7):+.2f}) | gross by year", " ".join(f"{1e4 * g[yr == a].mean():+.1f}" for a in range(2022, 2027)))
        w = book(Z, rules["static"])
        x = (w * y).sum(0)[start:start + (cut - 1 - start) // per * per].reshape(-1, per).sum(1)
        print(f"  static on the days it was learned on: {1e4 * x.mean():+.2f} bp a day (t {nw(x):+.2f})")
        for j, lab in ((0, "gross"), (4, "slow book, net")):
            z = out[name, "dynamic"][j] - out[name, "static"][j]
            print(f"  dynamic minus static, {lab}: {1e4 * z.mean():+.2f} bp a day (t {nw(z):+.2f}); without its best year {1e4 * min(z[yr != a].mean() for a in range(2022, 2027)):+.2f}")


def fees(cache, fill, total):
    """Diagnosis after the read. The order leaves at the end of hour t and fills at the average price of hour t + 1; it is judged from that
    price to the average price of the hour after. Slopes learn on the same returns, so a slope is known two hours later."""
    import warnings
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    c, v, fund = load(cache, 1)
    f = np.load(cache / "dyn_fill.npy")
    odd = np.nanmedian(np.abs(f / c - 1), 1)
    print(f"average price against the close, median gap by coin: middle {np.median(odd):.4f}, largest {odd.max():.4f}")
    N, T = c.shape
    liquid = roll(v, 672)
    liquid[(np.cumsum(np.isfinite(c), 1) < 1440) | ~np.isfinite(c)] = -1
    who = np.argpartition(-liquid, 49, 0)[:50]
    here = np.take_along_axis(liquid, who, 0) > 0
    start = int(np.flatnonzero(here.sum(0) >= 30)[0])
    X = np.array([ranks(np.where(here, np.take_along_axis(x, who, 0), np.nan)) for x in signals(c, v, fund, 1).values()])
    cut, days = CUT * 24, (T - 3 - CUT * 24) // 24
    pay = np.nan_to_num(np.roll(fund, -2 if fill == "skip" else -1, 1))            # the settlement crossed: end of hour t + 1, or of t + 2 when the order waits for the next close
    price = {"close": c, "skip": np.roll(c, -1, 1), "average": np.roll(f, -1, 1)}[fill]
    lag = 0 if fill == "close" else 1
    for lab, y in ((fill, np.roll(price, -1, 1) / price),):
        full = np.nan_to_num(np.clip(y - 1, -.9, 3))
        z = np.where(here, np.take_along_axis(full - pay * total, who, 0), 0).astype(float)
        b = slopes(X, z)
        b[:, :start] = 0
        pad = lambda e: np.hstack([np.zeros((len(b), start + lag)), e[:, :T - start - lag]])
        m = {"static": np.repeat(b[:, start:cut - 1 - lag].mean(1)[:, None], T, 1), "dynamic": sum(pad(ewma(b[:, start:], h * 24)) for h in (7, 30, 90, 180)) / 4}
        print(f"\nfilled at {lab}, slopes learned on {"price less funding" if total else "price"}: price gain (t), funding received (both bp a day), traded a day, the fee a side that eats both | net at 0.5, 1, 1.5, 2, 5 bp a side")
        names = list(signals(c[:1], v[:1], fund[:1], 1))
        print("  slopes before and after 2022, bp an hour from the lowest to the highest rank:", "; ".join(
            f"{n} {1e4 * x:+.1f} {1e4 * z:+.1f}" for n, x, z in zip(names, b[:, start:cut - 1 - lag].mean(1), b[:, cut:T - 3].mean(1))))
        kept = {}
        for k in m:
            w = spread(book(X, m[k]), who, N)
            for n in (1, 4, 8, 24, 72):
                u = np.nan_to_num(roll(w, n)) if n > 1 else w
                g = (u * full).sum(0)[cut:cut + days * 24].reshape(-1, 24).sum(1)
                q = np.r_[0, np.abs(np.diff(u, axis=1)).sum(0)][cut:cut + days * 24].reshape(-1, 24).sum(1)
                e = -(u * pay).sum(0)[cut:cut + days * 24].reshape(-1, 24).sum(1)
                a0, g = g, g + e
                kept[k, n] = a0, g, g - 2e-4 * q
                yr = (np.datetime64("2022-01-01") + np.arange(days)).astype("datetime64[Y]").astype(int) + 1970
                print(f"  {k:8s} slowed {n:2d} h  {1e4 * a0.mean():+6.2f} ({nw(a0):+5.2f})  {1e4 * e.mean():+6.2f}  {q.mean():5.2f}  {1e4 * g.mean() / q.mean():+5.2f} | "
                      + " ".join(f"{1e4 * (g - a * 1e-4 * q).mean():+7.2f}" for a in (.5, 1, 1.5, 2, 5)) + " | price gain by year "
                      + " ".join(f"{1e4 * a0[yr == a].mean():+.1f}" for a in range(2022, 2027)))
        for n in (1, 4, 8, 24, 72):
            print(f"  dynamic minus static, slowed {n:2d} h, bp a day (t):", "; ".join(f"{lab} {1e4 * z.mean():+.2f} ({nw(z):+.2f})" for lab, z in zip(
                ("price", "price and funding", "the same net of 2 bp a side"), (a - b for a, b in zip(kept["dynamic", n], kept["static", n])))))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("do", choices=("certify", "panel", "days", "hours", "fees", "out"))
    a.add_argument("--data", type=Path, default=ROOT / "data/osap_202610")
    a.add_argument("--stocks", type=Path, default=ROOT / "data/french_202610")
    a.add_argument("--cache", type=Path)
    a.add_argument("--placebo", type=int, default=0, help="a seed; 0 reads the true returns")
    a.add_argument("--fill", choices=("close", "skip", "average"), default="average", help="fees: at the close, at the next close, at the next hour's average")
    a.add_argument("--total", action="store_true", help="fees: slopes learned on the price gain less the funding paid")
    a = a.parse_args()
    if a.do == "certify":
        certify()
    elif a.do == "out":
        out_table(a.data, a.stocks)
    elif a.do == "panel":
        panel(a.cache)
    elif a.do == "fees":
        fees(a.cache, a.fill, a.total)
    else:
        study(a.cache, 24 if a.do == "days" else 1, a.placebo)
