"""After the read, on days now spent. usage: python experiments/people_patient_v1/results/after.py minutes | lighter | delay
minutes: private copy of Lighter's one-minute closes (one client, 55 requests a minute); lighter: the hedge at those closes, 60 to 120 s after each service; delay: the same rule with a price at least A seconds old."""
import json, sys, time, types, urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np, pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_people_patient as g                                                       # noqa: E402
r, n, L, ID, AS = g.r, g.n, R / "data/lighter_1m", {"BTC": 1, "ETH": 0}, (0., .1, .25, .5, .75, 1.)
ALL = {"READ, winter, both coins": g.FRESH, "READ, Ether 2026": g.ETHER, **g.SEEN}


def minutes(step=480):
    L.mkdir(exist_ok=True); last = 0
    for c, d in sorted({(c, d) for v in ALL.values() for c, d, _ in v}):
        f = L / f"{c}_{d}.parquet"; a = r.day_ms(d); o = {}
        if f.exists(): continue
        for k in range(0, 1440, step):
            time.sleep(max(0, last + 1.1 - time.time())); last = time.time()
            u = f"https://mainnet.zklighter.elliot.ai/api/v1/candles?market_id={ID[c]}&resolution=1m&start_timestamp={a + k * 60000}&end_timestamp={a + (k + step) * 60000 - 1}&count_back={step}"
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research"}), timeout=30) as h: o.update({z["t"]: (float(z["c"]), float(z.get("V", z.get("v", 0)))) for z in json.load(h)["c"]})
        pd.DataFrame([(t // 1000, *v) for t, v in sorted(o.items()) if a <= t < a + 86_400_000], columns=["t", "close", "usd"]).to_parquet(f, index=False)


def hedge(j):
    c, d, fo = j; x, b, m = n.day(c, d, fo); f = g.play(x, b, m); t0 = r.day_ms(d) // 1000; q = pd.read_parquet(L / f"{c}_{d}.parquet"); q = q[~q.t.duplicated()].set_index("t"); raw = q.close.reindex(range(t0, t0 + 86400, 60)); l = raw.ffill().bfill().to_numpy()
    k = np.minimum(f.t.astype(int) // 60 + 1, 1439); sec = np.minimum((k + 1) * 60 - 1, 86399); coin = f.s * f.usd / f.q; left = coin.sum(); tail = abs(left) * m[n.SHUT // 60]; end = n.SHUT // 60 - 1; gap = 1e4 * (l / b[np.arange(1440) * 60 + 59] - 1)
    def acc(h, last): return (coin * (h - f.q)).sum() + left * (m[n.SHUT // 60] - last) - tail * g.END / 1e4 - (f.usd.sum() + tail) * (g.FEE + g.HEDGE) / 1e4 if len(f) else 0.
    return d, g.money(f, b, m)[0], acc(b[sec], b[end * 60 + 59]), acc(l[k], l[end]), int(raw.isna().sum() + (q.usd == 0).sum()), np.nanmax(np.abs(gap - np.nanmedian(gap)))


def lighter():
    for w, J in ALL.items():
        with ProcessPoolExecutor(2) as p: q = pd.DataFrame(p.map(hedge, J, chunksize=8), columns="day page bin lit miss far".split())
        y = q.groupby("day")[["page", "bin", "lit"]].sum(); N = len(y); print(f"{w}: {N} days; minutes without a trade on Lighter {q.miss.sum()} of {1440 * len(q)}; farthest Lighter went from its usual gap to Binance, middle day {q.far.median():.1f} bp, worst {q.far.max():.0f} ({q.loc[q.far.idxmax(), 'day']})")
        for k, t in (("page", "the page's hedge, 2 to 3 s after"), ("bin", "Binance, 60 to 120 s after"), ("lit", "Lighter's own price, 60 to 120 s after")): v = y[k]; print(f"  {t:40} {v.mean():+.2f} a day, t {v.mean() / v.std() * N ** .5:+.2f}, worst {v.min():+.1f} ({v.idxmin()}), five worst {v.nsmallest(5).mean():+.1f}")


src = Path(g.__file__).read_text(); old = "fair = r.fair(sec, b, m, age)"; assert src.count(old) == 1
late = types.ModuleType("late"); late.__file__ = g.__file__; exec(compile(src.replace(old, "fair = r.fair(sec, b, m, 1 + ((t - sec) < age).astype(int) if age < 1 else int(age) + 1)"), "late", "exec"), late.__dict__)


def aged(j):
    w, (c, d, fo) = j; x, b, m = n.day(c, d, fo); return [(w, d, A, g.money(late.play(x, b, m, age=A), b, m)[0]) for A in AS]


def delay():
    with ProcessPoolExecutor(2) as p: q = pd.DataFrame([z for o in p.map(aged, [(w, j) for w, v in ALL.items() for j in v], chunksize=8) for z in o], columns="w d A g".split())
    for w, z in q.groupby("w", sort=False):
        y = z.pivot_table(index="d", columns="A", values="g", aggfunc="sum"); print(w, len(y), "days | " + " | ".join(f"{A:.2f} to {A + 1:.2f} s old {y[A].mean():+.2f} t {y[A].mean() / y[A].std() * len(y) ** .5:+.1f} worst {y[A].min():+.0f}" for A in AS))


if __name__ == "__main__": {"minutes": minutes, "lighter": lighter, "delay": delay}[sys.argv[1]]()
