"""R589: many small signals, minute by minute, in one book that relearns every day and knows what each trade costs, at the prices of a venue
without fees (Lighter). Protocol: experiments/zero_fee_book_v1/PREREG.md.

usage: python scripts/run_zero_fee_book.py panel --cache DIR    arrays from the monthly one-minute files of data/klines_1m (Binance's archive)
       python scripts/run_zero_fee_book.py learn --cache DIR    the learning years only (2021 to 2023): no later minute is loaded
       python scripts/run_zero_fee_book.py power --cache DIR    the chance of each word, from the learning years' own days
       python scripts/run_zero_fee_book.py run --cache DIR      the read, once: 2024-01-01 to 2026-09-30

At the end of minute t the forecast is F = k * s * (x . b): x the 21 signals known at t, b their slopes relearned each day from days up to
two days before, s the coin's daily deviation scaled to H minutes, k the share of past forecasts that came true. A coin is held long or short
one fifth of the capital: entered when |F| exceeds M round trips, left when F changes sign. The order is filled one full minute later."""
import argparse
import csv
import io
import warnings
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments/zero_fee_book_v1"
COINS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT")
FIELDS = ("open", "close", "quote_volume", "taker_buy_quote_volume")
DAY0, T0 = np.datetime64("2021-01-01"), 1609459200000
SPLIT, END = 1095, 2099                                     # days since 2021-01-01: 2024-01-01 and 2026-10-01
BURN, LIVES = 180, (30, 90, 365)                            # the first scored day; half-lives of the slopes, days
H, M, LATE = 5, 2.0, 2                                      # minutes ahead; round trips to enter; filled at the open of minute t + LATE
CASH = 1.21e-4                                              # a day, the 3-month bill of 2026-12-18
warnings.simplefilter("ignore")
np.seterr(all="ignore")


def cost():
    """One side of a $1,000 market order, as a share of the price: the mean of 166 hourly books, 11 to 17 November 2026."""
    c = {r["binance"]: float(r["mean_bp"]) for r in csv.DictReader((LANE / "costs.csv").read_text().splitlines())}
    return np.array([c[s] for s in COINS]) * 1e-4


def panel_one(s):
    import pandas as pd
    a = np.full((len(FIELDS), END * 1440), np.nan)
    names = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "count", "taker_buy_volume", "taker_buy_quote_volume", "ignore"]
    for m in np.arange(DAY0.astype("datetime64[M]"), np.datetime64("2026-10")):
        z = zipfile.ZipFile(ROOT / f"data/klines_1m/{s}-1m-{m}.zip")
        b = z.read(z.namelist()[0])
        d = pd.read_csv(io.BytesIO(b), header=0 if b[:9] == b"open_time" else None, names=None if b[:9] == b"open_time" else names)
        a[:, ((d.open_time.to_numpy("int64") - T0) // 60000).astype(int)] = d[list(FIELDS)].to_numpy(float).T
    return a


def panel(cache):
    with ProcessPoolExecutor(3) as ex:
        x = np.array(list(ex.map(panel_one, COINS)))
    for j, k in enumerate(FIELDS):
        np.save(cache / f"min_{k}.npy", x[:, j])
    print(x.shape, "missing minutes by coin", np.isnan(x[:, 1]).sum(1))


def load(cache, days):
    """Prices and volumes from 2021-01-01 to `days` later; nothing after that is read."""
    return [np.array(np.load(cache / f"min_{k}.npy", mmap_mode="r")[:, :days * 1440]) for k in FIELDS]


def last(x, n):
    """Sum over the last n minutes, the present one included."""
    s = np.cumsum(np.pad(np.nan_to_num(x), ((0, 0), (1, 0))), 1)
    y = np.zeros_like(x)
    y[:, n - 1:] = s[:, n:] - s[:, :-n]
    return y


def signals(c, v, taker):
    """The 21 signals at the end of each minute, each in units of its own usual size, and the usual one-minute deviation of a coin."""
    r = np.diff(np.log(c), axis=1, prepend=np.log(c[:, :1]))
    v = np.nan_to_num(v)
    f = 2 * np.nan_to_num(taker) - v                        # bought less sold by those who cross the spread
    sd, usual = np.sqrt(last(r * r, 1440) / 1440) + 1e-5, last(v, 1440) / 1440 + 1
    past = {n: np.clip(last(r, n) / (sd * np.sqrt(n)), -6, 6) for n in (1, 5, 15, 60, 240)}
    flow = {n: np.clip(last(f, n) / (usual * np.sqrt(n)), -6, 6) for n in (1, 5, 15, 60)}
    beyond = lambda x: np.sign(x) * np.maximum(np.abs(x) - 2, 0)
    x = {f"past {n}": a for n, a in past.items()} | {f"flow {n}": a for n, a in flow.items()}
    x |= {f"past {n} beyond 2": beyond(past[n]) for n in (1, 5, 15)} | {f"flow {n} beyond 2": beyond(flow[n]) for n in (5, 15)}
    x |= {f"bitcoin {n}": np.where(np.arange(len(c))[:, None] > 0, past[n][:1], 0) for n in (1, 5, 15)}
    x |= {f"all five {n}": np.broadcast_to(past[n].mean(0), c.shape) for n in (1, 5, 15)}
    x["past 5 x volume"] = past[5] * np.minimum(last(v, 5) / 5 / usual, 5) / 5
    return list(x), np.array(list(x.values()), "float32"), sd, flow[5]


def known(a, life):
    """Weighted sums that day d may use: days up to d - 2, half-life `life` days."""
    out, s, k = np.zeros_like(a), np.zeros(a.shape[1:]), .5 ** (1 / life)
    for d in range(2, len(a)):
        s = k * s + a[d - 2]
        out[d] = s
    return out


@njit
def hold(F, C, m):
    """+1, -1 or 0 at the end of each minute."""
    W = np.zeros(F.shape, np.float32)
    for i in range(len(F)):
        w = 0.
        for t in range(F.shape[1]):
            x, e = F[i, t], 2 * m * C[i]
            if w * x < 0:
                w = 0.
            if w == 0. and abs(x) > e:
                w = 1. if x > 0 else -1.
            W[i, t] = w
    return W


def fade(flow5, days):
    """The lab's one-signal rule (R349): against the extreme 0.5% of 5-minute flows of the past week, for 5 minutes. The limit is set once a day."""
    a = np.abs(flow5).reshape(len(flow5), days, 1440)
    lim = np.full((len(a), days), np.inf)
    for d in range(7, days):
        lim[:, d] = np.quantile(a[:, d - 7:d].reshape(len(a), -1), .995, axis=1)
    hit = np.where(np.abs(flow5) >= np.repeat(lim, 1440, 1), -np.sign(flow5), 0)
    return hold5(hit)


@njit
def hold5(hit):
    W = np.zeros(hit.shape, np.float32)
    for i in range(len(hit)):
        w, left = 0., 0
        for t in range(hit.shape[1]):
            left -= 1
            if left <= 0:
                w = 0.
                if hit[i, t] != 0:
                    w, left = hit[i, t], 5
            W[i, t] = w
    return W


def books(cache, days, late=LATE):
    """Positions of the three books, coins x minutes, and the gain of one minute from the fill price."""
    o, c, v, taker = load(cache, days)
    n, T = c.shape
    for i in range(n):                                      # a missing minute keeps the last price
        c[i] = c[i][np.maximum.accumulate(np.where(np.isfinite(c[i]), np.arange(T), 0))]
    o = np.where(np.isfinite(o), o, c)
    name, X, sd, flow5 = signals(c, v, taker)
    ahead = lambda x, k: np.concatenate([x[:, k:], np.repeat(x[:, -1:], k, 1)], 1)
    p = np.log(ahead(o, late))                              # the price of an order decided at the end of minute t
    one, unit = np.expm1(ahead(p, 1) - p), sd * np.sqrt(H)
    y = np.clip((ahead(p, H) - p) / unit, -5, 5).astype("float32")
    K, cut = len(X), lambda x, d: x[..., d * 1440:(d + 1) * 1440]
    A, b = np.zeros((days, K, K)), np.zeros((days, K))
    for d in range(1, days):
        x = cut(X, d).reshape(K, -1).astype(float)
        A[d], b[d] = x @ x.T, x @ cut(y, d).ravel()
    solve = lambda a, z: np.linalg.solve(a + 1e-2 * np.trace(a) / K * np.eye(K), z)
    slope = np.zeros((days, K))
    for a, z in ((known(A, h), known(b, h)) for h in LIVES):
        for d in range(30, days):
            slope[d] += solve(a[d], z[d]) / len(LIVES)
    fixed = np.repeat(solve(A[1:SPLIT - 1].sum(0), b[1:SPLIT - 1].sum(0))[None], days, 0)
    out = {}
    for k, s in (("relearned", slope), ("fixed", fixed)):
        f = np.concatenate([np.einsum("kit,k->it", cut(X, d), s[d]) for d in range(days)], 1).astype("float32")
        true = np.array([[(cut(f, d) * cut(y, d)).sum(), (cut(f, d) ** 2).sum()] for d in range(days)])
        e = known(true, 90) if k == "relearned" else np.repeat(true[1:SPLIT - 1].sum(0)[None], days, 0)
        k90 = np.clip(np.nan_to_num(e[:, 0] / e[:, 1]), 0, 1)
        F = f * np.repeat(k90, 1440) * unit
        F[:, :BURN * 1440] = 0
        out[k] = hold(F.astype(float), cost(), M)
    out["one signal"] = fade(flow5, days)
    return out, one, dict(zip(name, slope[-1])), slope


def daily(W, one, days, first):
    """By day and coin, as shares of a capital of one unit per coin: gain, amount traded; and the share of time a coin is held."""
    day = lambda x: x.reshape(len(x), days, 1440).sum(2)[:, first:] / len(x)
    return day(W * one), day(np.abs(np.diff(W, axis=1, prepend=0))), np.abs(W[:, first * 1440:]).mean()


def nw(x, lag=5):
    """t of a daily mean, Newey-West."""
    e, n = x - x.mean(), len(x)
    return x.mean() / np.sqrt((e @ e / n + 2 * sum((1 - j / (lag + 1)) * (e[j:] @ e[:-j]) / n for j in range(1, lag + 1))) / n)


def word(n1, n2):
    """The answer, from the daily net at one and two times the cost, over the whole window."""
    e, t = n1 - CASH, nw(n1 - CASH)
    late = e[-457:].mean()                                  # 2025-07-01 to 2026-09-30
    if t >= 2 and late <= 0:
        return "FADED"
    if t >= 2.8 and (n2 - CASH).mean() > 0:
        return "PAYS"
    return "LOSES" if t <= -2 else "UNDECIDED"


def report(books_, one, days, first):
    kept = {}
    for k, W in books_.items():
        g, q, share = daily(W, one, days, first)
        c = q * cost()[:, None]
        G, Q, C = g.sum(0), q.sum(0), c.sum(0)
        n = G - C
        kept[k] = n, n - C
        when = DAY0 + first + np.arange(len(n))
        yr, best = when.astype("datetime64[Y]").astype(int) + 1970, np.sort(n)[::-1]
        mo = np.array([n[when.astype("datetime64[M]") == a].sum() for a in np.unique(when.astype("datetime64[M]"))])
        print(f"{k:11s} per unit traded: gain {1e4 * G.sum() / Q.sum():+.2f} bp, cost {1e4 * C.sum() / Q.sum():.2f} | traded {Q.mean():.2f} x capital a day, coins held {share:.0%} of the time\n"
              f"            net {1e4 * n.mean():+.2f} bp a day (error {1e4 * n.mean() / nw(n):.2f}, t {nw(n):+.2f}; above cash t {nw(n - CASH):+.2f}), before costs {1e4 * G.mean():+.2f}, at twice the cost {1e4 * (n - C).mean():+.2f}, three times {1e4 * (n - 2 * C).mean():+.2f}\n"
              f"            by year " + " ".join(f"{a} {1e4 * n[yr == a].mean():+.2f}" for a in np.unique(yr)) + f" | days above zero {np.mean(n > 0):.0%}, skew {np.mean((n - n.mean()) ** 3) / n.std() ** 3:+.1f}, worst month {1e2 * mo.min():+.1f}%, best month {1e2 * mo.max():+.1f}%, without the 10 best days {1e4 * best[10:].sum() / len(n):+.2f}\n"
              f"            by coin " + " ".join(f"{s[:-4]} {1e4 * a:+.2f}" for s, a in zip(COINS, (g - c).mean(1))))
    return kept


def learn(cache):
    b, one, last_slopes, _ = books(cache, SPLIT)
    report(b, one, SPLIT, BURN)
    print("slopes on the last learning day: " + ", ".join(f"{a} {x:+.4f}" for a, x in last_slopes.items()))


def power(cache, n=4000):
    """Weeks of the learning years drawn at random, their mean set to the assumed gain; the decision code is `word`."""
    b, one, *_ = books(cache, SPLIT)
    g, q, _ = daily(b["relearned"], one, SPLIT, BURN)
    G, C = g.sum(0), (q * cost()[:, None]).sum(0)
    rng, N, k = np.random.default_rng(589), END - SPLIT, len(G) // 7
    print(f"learning years: net {1e4 * (G - C).mean():+.2f} bp a day, deviation {1e4 * (G - C).std():.0f}")
    for label, a, z in (("nothing before costs", 0, 0), ("the learning years' gain", 1, 1), ("half of it", .5, .5), ("half, then nothing from July 2025", .5, 0), ("a quarter", .25, .25)):
        w = []
        for _ in range(n):
            i = (rng.integers(0, k, N // 7 + 1)[:, None] * 7 + np.arange(7)).ravel()[:N]
            x = G[i] - G.mean() * np.where(np.arange(N) < N - 457, 1 - a, 1 - z)
            w.append(word(x - C[i], x - 2 * C[i]))
        print(f"  {label:36s}" + ", ".join(f"{s} {np.mean(np.array(w) == s):.0%}" for s in ("PAYS", "FADED", "UNDECIDED", "LOSES")))


def run(cache):
    b, one, last_slopes, _ = books(cache, END)
    kept = report(b, one, END, SPLIT)
    print("ANSWER:", word(*kept["relearned"]))
    a = np.arange(END - SPLIT) >= END - SPLIT - 457
    for k, (n, _) in kept.items():
        print(f"{k}: before July 2025 {1e4 * n[~a].mean():+.2f} (t {nw(n[~a]):+.2f}), from July 2025 {1e4 * n[a].mean():+.2f} (t {nw(n[a]):+.2f})")
    for k in ("fixed", "one signal"):
        d = kept["relearned"][0] - kept[k][0]
        print(f"relearned less {k}: {1e4 * d.mean():+.2f} bp a day (t {nw(d):+.2f})")
    print("slopes on the last day: " + ", ".join(f"{s} {x:+.4f}" for s, x in last_slopes.items()))
    np.savetxt(LANE / "results/daily.csv", np.c_[(DAY0 + SPLIT + np.arange(END - SPLIT)).astype(str), np.char.mod("%.8f", np.array([kept[k][0] for k in kept]).T)],
               "%s", ",", header="day," + ",".join(kept), comments="")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("do", choices=("panel", "learn", "power", "run"))
    p.add_argument("--cache", type=Path, required=True)
    a = p.parse_args()
    {"panel": panel, "learn": learn, "power": power, "run": run}[a.do](a.cache)
