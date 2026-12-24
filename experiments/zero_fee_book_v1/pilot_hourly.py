"""R589: many small signals in one book that keeps learning and knows what each trade costs, at the prices of a venue without fees.
Protocol: experiments/zero_fee_book_v1/PREREG.md. Theory and first test: docs/methods/adaptive_policy.md (DYN1).

usage (pilot, not the frozen rule): python experiments/zero_fee_book_v1/pilot_hourly.py flow --cache DIR    taker flow by hour, beside learnability.py's panel (same coins, same order)
       python scripts/run_zero_fee_book.py learn --cache DIR   the learning years only (2021 to 2023); later hours are never loaded
       python scripts/run_zero_fee_book.py power --cache DIR   chances of each word, from the learning years' own days
       python scripts/run_zero_fee_book.py run --cache DIR     the read, once: 2024-01-01 to 2026-09-30

Each hour: the forecast F of a coin's total gain (price less funding) over the next H hours, from cross-section slopes that are relearned all
the time and multiplied by k, the share of past forecasts that came true. With c the cost of one side and v the variance of an H-hour gain,
the position w that maximises F w - v w^2 / 2 - c |w - w0| from the present one w0 is the nearest point of [(F - c) / v, (F + c) / v]:
nothing is traded inside the band. w is in units of capital / risk aversion; the risk aversion only sets the scale (mean gross exposure 1)."""
import argparse
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import learnability as L  # noqa: E402

LANE = ROOT / "experiments/zero_fee_book_v1"
FROM, SPLIT, END = 366 * 24, 1461 * 24, 2465 * 24           # hours since 2020-01-01: 2021-01-01 (2020 is reserved), 2024-01-01, 2026-10-01
SCORE = 731 * 24                                            # 2022-01-01: the first hour scored in the learning years
COINS, OLD = 50, 1440                                       # the most traded over 28 days, 60 days old
LIVES = (7, 30, 90, 180)                                    # half-lives of the slopes, days
HORIZON = 24                                                # hours ahead, chosen on 2022-2023
FILLS = ("close", "skip", "average")


def names():
    files = sorted((ROOT / "data/klines_1h").glob("*.parquet")) + sorted((ROOT / "data/klines_1h_fresh").glob("*.parquet"))
    return list({f.stem: f for f in files[::-1]}.values())


def flow_one(path):
    import pandas as pd
    out = np.full(END, np.nan, "float32")
    try:
        d = pd.read_parquet(path, columns=["t", "taker_buy_quote_volume"])
    except Exception:                                       # the later files hold no taker side
        return out
    h = ((d.t.to_numpy("int64") - L.T0) // 3_600_000).astype(int)
    ok = (h >= 0) & (h < END)
    out[h[ok]] = d.taker_buy_quote_volume.to_numpy(float)[ok]
    return out


def flow(cache):
    with ProcessPoolExecutor(3) as ex:
        a = np.array(list(ex.map(flow_one, names(), chunksize=16)))
    np.save(cache / "dyn_taker.npy", a)
    print(a.shape, "coins with a taker side:", int(np.isfinite(a).any(1).sum()))


def cost_line():
    """ln(cost of one side of a $1,000 order, bp) on ln(dollars traded a day on Binance): fitted on the coins the venue lists."""
    rows = [r for r in csv.DictReader(open(LANE / "costs.csv")) if r["volume_usd"]]
    x, y = (np.log([float(r[k]) for r in rows]) for k in ("volume_usd", "mean_bp"))
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0], b[1] + e.var() / 2, e.std(), len(rows)     # the mean cost at a given volume, not the middle one


def cost_of(volume_usd):
    a, b, _, _ = cost_line()
    return np.clip(np.exp(a * np.log(np.maximum(volume_usd, 1e4)) + b), .3, 100) * 1e-4


def load(cache, end):
    """Closes, volumes, funding, average prices and taker purchases from 2021 to `end`, and nothing after it."""
    return [np.array(np.load(cache / f"dyn_{k}.npy", mmap_mode="r")[:, FROM:end]) for k in ("close", "volume", "funding", "fill", "taker")]


def signals(c, v, fund, taker):
    s = L.signals(c, v, fund, 1)
    pos = lambda x, n: np.where(np.isfinite(L.roll(x, n)), L.roll(x, n), np.nan)
    for n in (1, 6, 24):
        s[f"taker side {n} h"] = pos(np.where(np.isfinite(taker), taker, np.nan), n) / np.maximum(pos(np.where(np.isfinite(taker), v, np.nan), n), 1) - .5
    return s


def ahead(price, fund, H, lag):
    """Total gain of a long over H hours from the fill of an order decided at the end of hour t, and over the first of these hours."""
    n = lambda x, k: np.concatenate([x[:, k:], np.full((len(x), k), np.nan, x.dtype)], 1) if k else x
    pay = np.cumsum(np.nan_to_num(fund), 1, dtype=float)
    out = []
    for h in (H, 1):
        out.append(np.nan_to_num(np.clip(n(price, h) / price - 1, -.9, 3)) - np.nan_to_num(n(pay, h + lag) - n(pay, lag)))
    return out


def fade(b, days, late):
    """Mean of the slopes known at each hour: the slope of hour t needs prices to t + late."""
    e = L.ewma(b, days * 24)
    return np.concatenate([np.zeros((len(b), late - 1)), e[:, :b.shape[1] - late + 1]], 1) if late > 1 else e


def track(F, C, V, w0=None):
    """The positions, hour by hour: move to the nearest edge of the band where nothing is worth trading."""
    W, w = np.zeros_like(F), np.zeros(len(F)) if w0 is None else w0
    lo, hi = (F - C) / V, (F + C) / V
    for t in range(F.shape[1]):
        w = np.minimum(np.maximum(w, lo[:, t]), hi[:, t])
        W[:, t] = w
    return W


def forecasts(cache, end, H, fill, static_to=None):
    """F (in units of gain) for the dynamic and the static slopes, with costs, variances and the next hour's gain, coins x hours."""
    import warnings
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    c, v, fund, avg, taker = load(cache, end)
    N, T = c.shape
    vol = L.roll(v, 672)
    liquid = vol.copy()
    liquid[(np.cumsum(np.isfinite(c), 1) < OLD) | ~np.isfinite(c)] = -1
    who = np.argpartition(-liquid, COINS - 1, 0)[:COINS]
    take = lambda x: np.take_along_axis(x, who, 0)
    here = take(liquid) > 0
    start = int(np.flatnonzero(here.sum(0) >= 30)[0])
    nxt = lambda x: np.concatenate([x[:, 1:], np.full((N, 1), np.nan, x.dtype)], 1)
    price, lag = {"close": (c, 0), "skip": (nxt(c), 1), "average": (nxt(avg), 1)}[fill]
    long, one = ahead(price, fund, H, lag)
    X = np.array([L.ranks(np.where(here, take(x), np.nan)) for x in signals(c, v, fund, taker).values()])
    r2 = L.roll(np.nan_to_num(np.diff(np.log(c), axis=1, prepend=np.nan)) ** 2, 168)
    y = np.where(here, take(long), 0).astype(float)
    b = L.slopes(X, y)
    b[:, :start] = 0
    late = H + lag                                          # the last price in the slope of hour t is that of hour t + H + lag
    pad = lambda f: np.hstack([np.zeros((len(f), start)), f])
    m = {"dynamic": sum(pad(fade(b[:, start:], h, late)) for h in LIVES) / len(LIVES)}
    if static_to:
        m["static"] = np.repeat(b[:, start:static_to - late].mean(1)[:, None], T, 1)
    out = {}
    for k, s in m.items():
        f = np.einsum("kit,kt->it", X, s)
        num, den = (f * y).sum(0), (f * f).sum(0)           # the share of past forecasts that came true, half-life 90 days
        e = pad(fade(np.array([num, den])[:, start:], 90, late))
        true = np.clip(np.nan_to_num(e[0] / np.maximum(e[1], 1e-30)), 0, 1)
        out[k] = L.spread(f * true * here, who, N).astype(float)
    C = cost_of(vol * 24)                                   # vol is dollars an hour
    gone = np.ones((N, T), bool)
    np.put_along_axis(gone, who, ~here, 0)
    V = np.maximum(r2 * H, (.002 ** 2) * H / 24)
    return out, np.nan_to_num(C, nan=1e-2), np.nan_to_num(V, nan=1.), one, gone, price


def daily(W, one, C, lo, hi, scale):
    """Days of gain, amount traded, cost and gross exposure, for hours lo to hi, positions divided by `scale`."""
    d = np.abs(np.diff(W, axis=1, prepend=0))
    day = lambda x: x[lo:lo + (hi - lo) // 24 * 24].reshape(-1, 24).sum(1) / scale
    return day((W * one).sum(0)), day(d.sum(0)), day((d * C).sum(0)), day(np.abs(W).sum(0)) / 24


def book(cache, end, H, fill, static_to=None, mult=1.):
    F, C, V, one, gone, _ = forecasts(cache, end, H, fill, static_to)
    res = {}
    for k, f in F.items():
        f[gone] = 0
        c = np.where(gone, 0, C * mult)                     # a coin that leaves the list is sold at once, and pays for it below
        res[k] = track(f, c, V)
    return res, C, one


def say(label, g, q, c, e, first="2022-01-01"):
    n = g - c
    t, yr = L.nw(n), (np.datetime64(first) + np.arange(len(g))).astype("datetime64[Y]").astype(int) + 1970
    return (f"{label:34s} gross {1e4 * g.mean():+7.2f} bp a day (t {L.nw(g):+.2f}), traded {q.mean():5.2f}, cost {1e4 * c.sum() / q.sum():4.2f} a side | net {1e4 * n.mean():+7.2f} "
            f"(t {t:+.2f}), at twice the cost {1e4 * (n - c).mean():+7.2f} | sd {1e4 * n.std():5.0f}, exposure {e.mean():.2f}, highest {e.max():.1f} | net by year "
            + " ".join(f"{1e4 * n[yr == a].mean():+.1f}" for a in np.unique(yr)))


def learn_one(job):
    cache, H, fill = job
    W, C, one = book(cache, SPLIT, H, fill)
    lo = SCORE - FROM
    w = W["dynamic"]
    scale = np.abs(w[:, lo:]).sum(0).mean()
    return say(f"H {H:2d} h, filled at {fill}", *daily(w, one, C, lo, w.shape[1] - H - 2, scale))


def learn(cache):
    a, b, sd, n = cost_line()
    print(f"cost of one side: ln(bp) = {b:.2f} {a:+.3f} ln($ a day), spread of the points {sd:.2f}, {n} coins; at $10m, $100m, $1bn a day: "
          + ", ".join(f"{1e4 * cost_of(x):.2f}" for x in (1e7, 1e8, 1e9)))
    jobs = [(cache, H, f) for H in (4, 8, 24, 72) for f in FILLS]
    with ProcessPoolExecutor(3) as ex:
        for line in ex.map(learn_one, jobs):
            print(line, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("do", choices=("flow", "learn", "power", "run"))
    p.add_argument("--cache", type=Path, required=True)
    a = p.parse_args()
    {"flow": flow, "learn": learn}[a.do](a.cache)
