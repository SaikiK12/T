"""R1441, people_coins_v1: R1440's order, unchanged, on six other coins of Paradex, 1 October to 27 December 2026, days never opened for them.

usage: python scripts/run_people_coins.py fetch [SECONDS] | pilot | power | read        (fetch prints counts only)
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import run_people_fwd as w  # R1440: the rule and its clock

g, n, r, R = w.g, w.n, w.r, w.R; LANE, DATA, TICKS, MINUTES = R / "experiments/people_coins_v1", R / "data/paradex_coins", R / "data/binance_ms_coins", R / "data/lighter_1m_coins"
COINS = {"SOL": 2, "HYPE": 24, "ZEC": 90, "BNB": 25, "XRP": 7, "PAXG": 48}      # their number on Lighter
HEDGE, GOOD, BAR, FEW, FLOOR = 2.0, 1.2, 2.0, 75, -200.0                        # bp each way on Lighter; dollars a day; t; services; dollars in a day
SEPT, DAYS = g.span("2026-09-01", "2026-09-30"), g.FALL
whole = lambda c, d: all((DATA / f"{c}_{d}{e}").exists() for e in (".trades.parquet", ".marks.parquet", ".npy"))
jobs = lambda days: [(c, d, DATA, TICKS) for d in days for c in COINS]


def closes(q, limit):
    """Lighter's own minutes: one client, 55 requests a minute."""
    t0 = last = time.time(); MINUTES.mkdir(parents=True, exist_ok=True)
    for c, d, *_ in q:
        f, a, o = MINUTES / f"{c}_{d}.parquet", r.day_ms(d), {}
        if f.exists(): continue
        if time.time() - t0 > limit: return False
        for k in range(0, 1440, 480):
            time.sleep(max(0, last + 1.1 - time.time())); last = time.time(); u = f"https://mainnet.zklighter.elliot.ai/api/v1/candles?market_id={COINS[c]}&resolution=1m&start_timestamp={a + k * 60_000}&end_timestamp={a + (k + 480) * 60_000 - 1}&count_back=480"
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research"}), timeout=30) as h: o.update({z["t"]: (float(z["c"]), float(z.get("V", z.get("v", 0)))) for z in json.load(h)["c"]})
        pd.DataFrame([(t // 1000, *v) for t, v in sorted(o.items()) if a <= t < a + 86_400_000], columns=["t", "close", "usd"]).to_parquet(f, index=False)
    return True


def fetch(limit=100.0):
    n.DATA, n.COINS, n.DAYS = DATA, tuple(COINS), DAYS; t0 = time.time(); n.fetch(limit); q = [j for j in jobs(DAYS) if whole(*j[:2])]
    print(len(q), "coin-days whole; Binance complete:", w.ticks(q, max(limit - (time.time() - t0), 1)), "; Lighter complete:", closes(jobs(DAYS), max(limit - (time.time() - t0), 1)))


def held(f):
    """Times and dollars of what is held after each service, at our own prices."""
    return list(zip(f.t, ((f.s * f.usd / f.q).cumsum() * f.q).abs())) if len(f) else []


def day(job):
    """One coin and day: the word's gain (hedge at Binance's second S+2, HEDGE bp worse each way), and what stands beside it."""
    c, d, folder, _ = job; x, b, m = n.day(c, d, folder); y = w.fair(job, x, b, m); f = w.play(x, b, y); row = {"coin": c, "day": d, "people": x[x.kind == "RPI"].usd.sum(), "services": len(f), "usd": f.usd.sum(), "held": held(f), "nomark": n.holes(c, d, folder), "gain": g.money(f, b, m, hedge=HEDGE)[0]}
    for a in (0, 500, 1000): row[f"price {a} ms old"] = g.money(w.play(x, b, w.fair(job, x, b, m, a)), b, m, hedge=HEDGE)[0]
    row["hedge at 5 bp each way"] = g.money(f, b, m, hedge=5.0)[0]; row["hedge 10 s after"] = g.money(w.play(x, b, y, wait=10), b, m, hedge=HEDGE)[0]; row["half of the printed size"] = g.money(w.play(x, b, y, part=0.5), b, m, hedge=HEDGE)[0]; row["served 2 bp beyond"] = g.money(w.play(x, b, y, beyond=2.0), b, m, hedge=HEDGE)[0]
    if (MINUTES / f"{c}_{d}.parquet").exists():
        row["hedge at the close of Lighter's minute"] = 0.0
        if len(f):
            sell, buy, _ = w.lighter(c, d, MINUTES / "none", MINUTES); at = np.minimum(np.floor(f.t).astype(int) + g.WAIT, 86_399); coin = f.s * f.usd / f.q; left = coin.sum(); own = np.where(f.s > 0, sell[at], buy[at]); out = sell[n.SHUT] if left < 0 else buy[n.SHUT]; tail = abs(left) * m[n.SHUT // 60]
            row["hedge at the close of Lighter's minute"] = (coin * (own - f.q)).sum() + left * (m[n.SHUT // 60] - out) - tail * g.END / 1e4 - (f.usd.sum() + tail) * (g.FEE + HEDGE - g.HEDGE) / 1e4      # w.lighter already takes g.HEDGE
    return row


def book(q):
    with ProcessPoolExecutor(3) as p: return pd.DataFrame(p.map(day, q, chunksize=4))


def word(z, services):
    """z: dollars, one row a day, one column a coin."""
    y = z.sum(axis=1); a, t = g.stat(y)
    if t <= -2 or y.min() <= FLOOR: return "LOSES"
    if services < FEW: return "TOO FEW"
    if t < BAR: return "UNDECIDED"
    if a < GOOD: return "TOO SMALL"
    return "PAYS" if y.sum() > y.nlargest(5).sum() and y.sum() > z.sum().max() else "UNDECIDED"


def report(q):
    z = q.pivot(index="day", columns="coin", values="gain").fillna(0); y = z.sum(axis=1); line = lambda name, v: f"{name}: {g.stat(v)[0]:+.2f} $ a day, t {g.stat(v)[1]:+.2f}, worst day {v.min():+.1f}, five worst {g.five(v):+.1f} on average, best {v.max():+.1f}, days won {(v > 0).mean():.0%}, days with nothing {(v == 0).mean():.0%}, skew {v.skew():+.1f}, without the five best days {(v.sum() - v.nlargest(5).sum()) / len(v):+.2f}"
    o, top = [line("THE RULE, all coins", y), f"  {len(y)} days, {q.services.sum()} services, {q.usd.sum() / len(y):,.0f} $ served a day; {(q.nomark > 60).sum()} coin-days without a mark for more than an hour"], 0.0
    for d, v in q.groupby("day"):
        now = {}
        for t, c, u in sorted((t, c, u) for c, h in zip(v.coin, v.held) for t, u in h): now[c] = u; top = max(top, sum(now.values()))
    o += [line(f"{c} alone ({v.services.sum()} services, people {v.people.mean() / 1e3:,.0f} thousand $ a day)", v.groupby("day").gain.sum()) for c, v in q.groupby("coin")] + [line(f"without {z.sum().idxmax()}, the best coin", y - z[z.sum().idxmax()]), "by month: " + ", ".join(f"{k} {v:+.0f}" for k, v in y.groupby(y.index.str[:7]).sum().items()), f"largest sum held at once: {top:,.0f} $"]
    return "\n".join(o + [line(f"beside, {k}", q.groupby("day")[k].sum()) for k in q.columns if k not in ("coin", "day", "people", "services", "usd", "held", "gain", "nomark")]) + f"\nWORD: {word(z, q.services.sum())}"


def pilot(): return "== September 2026, the month that gave the idea (spent)\n" + report(book([j for j in jobs(SEPT) if whole(*j[:2]) and len(pd.read_parquet(DATA / f"{j[0]}_{j[1]}.trades.parquet"))])).rsplit("\nWORD", 1)[0]


def power(draws=4000):
    """Windows of 88 days drawn from September five days in a row at a time, each coin's gain multiplied by its share kept, read by `word`."""
    q = book([j for j in jobs(SEPT) if whole(*j[:2]) and len(pd.read_parquet(DATA / f"{j[0]}_{j[1]}.trades.parquet"))]); z = q.pivot(index="day", columns="coin", values="gain").fillna(0).reindex(SEPT).fillna(0); k = q.groupby("day").services.sum().reindex(SEPT).fillna(0).to_numpy(); rng, o = np.random.default_rng(1441), []
    for name, f in (("as in September", 1.0), ("six tenths, the fall of the dollars traded", 0.6), ("a third", 1 / 3), ("nothing", 0.0)):
        c, v = {}, z - z.mean() * (1 - f)
        for _ in range(draws): i = np.concatenate([np.arange(j, j + 5) % 30 for j in rng.integers(0, 30, 18)])[:88]; a = word(v.iloc[i].reset_index(drop=True), k[i].sum() * max(f, 0.5)); c[a] = c.get(a, 0) + 1 / draws
        o.append(f"{name}, {v.sum(axis=1).mean():+.2f} a day: " + ", ".join(f"{a} {x:.3f}" for a, x in sorted(c.items(), key=lambda t: -t[1])))
    return "\n".join(o)


def read():
    out = LANE / "results/read.txt"
    if out.exists(): sys.exit("already read")
    if not (LANE / "PREREG.sha256").exists(): sys.exit("not frozen")
    q = jobs(DAYS); hole = [j[:2] for j in q if not whole(*j[:2]) or not (MINUTES / f"{j[0]}_{j[1]}.parquet").exists()]
    if hole: sys.exit(f"{len(hole)} coin-days missing: run fetch")
    if sum(len(z[2]) for z in map(w.missing, q)): sys.exit("Binance's trades incomplete: run fetch")
    s = "== 1 October to 27 December 2026, six coins never opened on these days\n" + report(book(q)); out.parent.mkdir(exist_ok=True); out.write_text(s + "\n"); return s


if __name__ == "__main__":
    k = sys.argv[1]; s = {"fetch": lambda *a: fetch(*map(float, a)), "pilot": pilot, "power": power, "read": read}[k](*sys.argv[2:])
    if s: print(s)
