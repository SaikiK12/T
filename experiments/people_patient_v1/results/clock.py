"""After the read, on days now spent: the same frozen rule at a CONSTANT age of the price, in milliseconds, and whether the two venues' clocks agree. No price is printed.
usage: python experiments/people_patient_v1/results/clock.py copy winter|ether|autumn [SECONDS] | age winter|ether|autumn | clock
copy: Binance's trades around every second the rule can use (public data API), private, in rounds until nothing is missing; age: Binance's last trade exactly L ms before each print, or the last second closed before that where nothing was copied; clock: which shift of Binance best explains Paradex's prints."""
import json, sys, threading, time, types, urllib.error, urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np, pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_people_patient as g                                                       # noqa: E402
r, n, M, LS = g.r, g.n, R / "data/binance_ms3", (0, 100, 200, 300, 400, 500, 700, 1000)
JOBS = {"winter": g.FRESH, "ether": g.ETHER, "autumn": [j for j in g.SEEN["autumn, Bitcoin"] if j[1] >= "2026-10-01"]}; U = "https://data-api.binance.vision/api/v3/aggTrades?"; lock, used = threading.Lock(), [0]


def have(c, d):
    f = M / f"{c}_{d}.sec"; return set(np.fromfile(f, "int32").tolist()) if f.exists() else set()


def seconds(j):
    """Seconds still to copy: every service of the rule at each age, each print that could open (14 bp or more at some age under 3 s), and each opposite print that could close while something is held."""
    c, d, fo = j; x, b, m = n.day(c, d, fo); z = x[x.kind == "RPI"]; t, p = z.s.to_numpy(), z.price.to_numpy(); s = np.where(z.side == "SELL", 1., -1.); sec = np.floor(t).astype(int); ok = (sec >= n.OPEN) & (sec < n.SHUT)
    G = np.max([1e4 * s * (1 - p / r.fair(sec, b, m, a)) for a in (0, 1, 2)], axis=0); need = set(sec[ok & (G > 14)].tolist())
    for L, f in runs(j, x, b, m):
        need |= set(np.floor(f.t).astype(int).tolist()); held = 0.0
        for i, e in enumerate(f.itertuples()):
            held += e.s * e.usd / e.q; end = f.t.iloc[i + 1] if i + 1 < len(f) else n.SHUT
            if abs(held) * e.q >= g.DUST: q = np.arange(np.searchsorted(t, e.t, "right"), np.searchsorted(t, end, "right")); need |= set(sec[q[(s[q] == -np.sign(held)) & (G[q] > 0.5) & ok[q]]].tolist())
    return c, d, sorted(need - have(c, d))


def get(q):
    for i in range(6):
        with lock:
            if used[0] > 4800: time.sleep(max(0, 61 - time.time() % 60)); used[0] = 0
        try:
            with urllib.request.urlopen(U + q, timeout=30) as h: used[0] = int(h.headers.get("x-mbx-used-weight-1m", 0)); return json.load(h)
        except urllib.error.HTTPError as e:
            if e.code not in (418, 429): raise
            time.sleep(int(e.headers.get("Retry-After", 30)) + 1)
        except OSError: time.sleep(1 + i)
    raise RuntimeError(q)


def span(c, a, z):
    o, q = [], f"symbol={c}USDT&startTime={a}&endTime={z}&limit=1000"
    while True:
        x = get(q); o += [(t["a"], t["T"], float(t["p"])) for t in x if t["T"] <= z]
        if len(x) < 1000 or x[-1]["T"] > z: return o
        q = f"symbol={c}USDT&fromId={x[-1]['a'] + 1}&limit=1000"


def copy(w, limit):
    """Rounds of listing and copying until nothing is missing."""
    M.mkdir(exist_ok=True); t0 = time.time()
    while True:
        with ProcessPoolExecutor(3) as p: q = [z for z in p.map(seconds, JOBS[w], chunksize=4) if z[2]]
        print(w, "coin-days", len(q), "seconds to copy", sum(len(z[2]) for z in q), flush=True)
        if not q or time.time() - t0 > limit: return
        for c, d, k in q:
            if time.time() - t0 > limit: return
            f = M / f"{c}_{d}.parquet"; W = []
            for v in k:
                a, z = r.day_ms(d) + v * 1000 - 1200, r.day_ms(d) + v * 1000 + 999
                if W and a <= W[-1][1] + 1500: W[-1][1] = z
                else: W.append([a, z])
            W = [(i, min(i + 59_999, z)) for a, z in W for i in range(a, z + 1, 60_000)]
            with ThreadPoolExecutor(20) as p: o = pd.DataFrame([t for x in p.map(lambda v: span(c, *v), W) for t in x], columns=["i", "t", "p"])
            if f.exists() and "i" in (y := pd.read_parquet(f)): o = pd.concat([y, o])
            o.drop_duplicates("i").sort_values("i").to_parquet(f, index=False); np.array(sorted(have(c, d) | set(k)), "int32").tofile(M / f"{c}_{d}.sec")


old = "fair = r.fair(sec, b, m, age)"; src = Path(g.__file__).read_text(); assert src.count(old) == 1
h = types.ModuleType("h"); h.__file__ = g.__file__; exec(compile(src.replace(old, "fair = age"), "h", "exec"), h.__dict__)


def runs(j, x, b, m):
    """The rule's services at each age: Binance's last trade L ms before the print, or, where nothing was copied, the last second closed before that."""
    c, d, _ = j; f = M / f"{c}_{d}.parquet"; T0 = r.day_ms(d); t = x[x.kind == "RPI"].s.to_numpy(); sec = np.floor(t).astype(int); T = np.rint(t * 1000).astype("int64") + T0; ratio = r.fair(sec, b, m, 1) / b[np.maximum(sec - 1, 0)]
    k = pd.read_parquet(f) if f.exists() else pd.DataFrame(dict(t=[0], p=[np.nan])); kt, kp = k.t.to_numpy(), k.p.to_numpy()
    for L in LS:
        i = np.maximum(np.searchsorted(kt, T - L, "right") - 1, 0); last = (T - L - T0) // 1000 - 1; fresh = (kt[i] <= T - L) & (kt[i] >= T0 + (last + 1) * 1000 - 1)
        yield L, h.play(x, b, m, age=np.where(fresh & np.isfinite(kp[i]), kp[i], b[np.maximum(last, 0)]) * ratio)


def aged(j):
    c, d, fo = j; x, b, m = n.day(c, d, fo); has = have(c, d); return [(d, L, g.money(q, b, m)[0], len(q), sum(int(v) not in has for v in q.t)) for L, q in runs(j, x, b, m)]


def age(w):
    with ProcessPoolExecutor(3) as p: q = pd.DataFrame([z for o in p.map(aged, JOBS[w], chunksize=8) for z in o], columns="d L g n miss".split())
    y = q.pivot_table(index="d", columns="L", values="g", aggfunc="sum"); print({"winter": "READ, winter, both coins", "ether": "READ, Ether 2026", "autumn": "SEEN, Bitcoin, October to December 2026"}[w], len(y), "days")
    for L in LS: v = y[L]; o = v[~v.index.str.startswith("2025-10")]; print(f"  price {L:4} ms old: {v.mean():+.2f} a day, t {v.mean() / v.std() * len(v) ** .5:+.2f}, worst {v.min():+.0f}, five worst {v.nsmallest(5).mean():+.1f}, without the five best {(v.sum() - v.nlargest(5).sum()) / len(v):+.2f}, without the ten best {(v.sum() - v.nlargest(10).sum()) / len(v):+.2f}, without October 2025 {o.mean():+.2f}, days won {(v > 0).mean():.0%}, days with nothing {(v == 0).mean():.0%}, services {q[q.L == L].n.sum()}, {q[q.L == L].miss.sum()} without a copy")


def shift(j, D=np.arange(-600, 801, 50)):
    c, d, fo = j; f = M / f"{c}_{d}.parquet"; o = []
    if not f.exists(): return None
    x, b, m = n.day(c, d, fo); T0 = r.day_ms(d); k = pd.read_parquet(f).sort_values("t", kind="stable"); kt, kp = k.t.to_numpy(), k.p.to_numpy()
    for kind in ("FILL", "RPI"):
        z = x[x.kind == kind]; T = np.rint(z.s.to_numpy() * 1000).astype("int64") + T0; sec = np.floor(z.s.to_numpy()).astype(int); a, e = (np.maximum(np.searchsorted(kt, v, "right") - 1, 0) for v in (T - 800, T + 600))
        w = (sec >= 700) & (sec < 86300) & (np.abs(T - 800 - kt[a]) < 300) & (np.abs(T + 600 - kt[e]) < 300)      # the copy covers the whole span
        if w.any(): z, T, sec = z[w], T[w], sec[w]; P = np.array([kp[np.maximum(np.searchsorted(kt, T - L, "right") - 1, 0)] for L in D]); o.append(pd.DataFrame((1e4 * (z.price.to_numpy() * b[sec - 1] / r.fair(sec, b, m, 1) / P - 1)).T, columns=D).assign(kind=kind, move=1e4 * np.abs(P[-1] / P[0] - 1)))
    return pd.concat(o) if o else None


def clock():
    with ProcessPoolExecutor(3) as p: q = pd.concat([z for z in p.map(shift, g.FRESH, chunksize=8) if z is not None], ignore_index=True)
    for kind, s in (("FILL", "ordinary prints"), ("RPI", "prints only people can take")): z = q[(q.kind == kind) & (q.move > 5)]; print(f"{s} while Binance moves over 5 bp in 1.4 s: {len(z)}; median distance to Binance, bp, by how much earlier Binance is read (ms):\n  " + " ".join(f"{L}:{(z[L] - z[L].median()).abs().median():.2f}" for L in range(-600, 801, 50)))


if __name__ == "__main__": a = sys.argv[1:]; clock() if a[0] == "clock" else age(a[1]) if a[0] == "age" else copy(a[1], float(a[2]) if len(a) > 2 else 100.0)
