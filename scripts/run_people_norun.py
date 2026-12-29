"""R1438: the order only people can take on Paradex (R1436), with one repair: no order on the side the market is running to. Bitcoin and Ether, every third day from 1 October 2025 to 30 March 2026, never opened, read once.

usage: python scripts/run_people_norun.py fetch [SECONDS] | seen | power | read"""
import io
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "scripts")]
import run_assignee as a  # noqa: E402  the words, the count by day
import run_people_only as r  # noqa: E402  the fair price, the resale, the freeze

LANE, DATA, OLD = R / "experiments/people_norun_v1", R / "data/paradex_old", R / "data/paradex_btc"
COINS, K, RUN, BACK, OPEN, SHUT = ("BTC", "ETH"), 20, 20.0, 300, 600, 84_000        # an order from 00:10 to 23:20 UTC, so that each day stands alone
DAYS = [str(x.date()) for x in pd.date_range("2025-10-01", "2026-03-31", freq="3D")]


def fetch(limit=100.0):
    """Private copy, hour by hour: public trades, the mark at each minute's open, Binance's close of every second. Prints counts only."""
    t0 = time.time(); DATA.mkdir(parents=True, exist_ok=True)
    def hour(job):
        c, day, h = job; f = DATA / f"{c}_{day}_{h:02d}.part"
        if f.exists() or (DATA / f"{c}_{day}.trades.parquet").exists() or time.time() - t0 > limit: return
        o, k, t = [], None, r.day_ms(day) + h * 3_600_000
        while True:
            x = r.ask_json(r.API + "trades?" + urllib.parse.urlencode({"market": f"{c}-USD-PERP", "start_at": t, "end_at": t + 3_600_000 - 1, "page_size": 1000, **({"cursor": k} if k else {})})); o += x["results"]; k = x.get("next")
            if not k or not x["results"]: break
        pd.DataFrame([(str(z["id"]), int(z["created_at"]), z["side"], z["trade_type"], float(z["price"]), float(z["size"])) for z in o], columns="id t side kind price q".split()).to_parquet(f, index=False)
    def rest(job):
        c, day = job; f = DATA / f"{c}_{day}"; t = r.day_ms(day)
        if not Path(f"{f}.marks.parquet").exists():
            k = r.ask_json(r.API + "markets/klines?" + urllib.parse.urlencode({"symbol": f"{c}-USD-PERP", "start_at": t, "end_at": t + 86_400_000 - 1, "resolution": 1, "price_kind": "mark"}))["results"]; pd.DataFrame([(int(x[0]) // 1000, float(x[1])) for x in k], columns=["t", "mark"]).drop_duplicates("t").to_parquet(f"{f}.marks.parquet", index=False)
        if not Path(f"{f}.npy").exists():
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(f"https://data.binance.vision/data/spot/daily/klines/{c}USDT/1s/{c}USDT-1s-{day}.zip", timeout=90).read())); x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4]); s = x[0].to_numpy(); s = s // 1000 if s[0] > 1e14 else s
            b = np.full(86_400, np.nan); b[(s // 1000) % 86_400] = x[4]; np.save(f"{f}.npy", b)
    with ThreadPoolExecutor(16) as p: list(p.map(hour, [(c, d, h) for d in DAYS for c in COINS for h in range(24)]))
    for d in DAYS:
        for c in COINS:
            part = sorted(DATA.glob(f"{c}_{d}_*.part"))
            if len(part) == 24:
                pd.concat([pd.read_parquet(x) for x in part], ignore_index=True).drop_duplicates("id").to_parquet(DATA / f"{c}_{d}.trades.parquet", index=False)
                for x in part: x.unlink()
    if time.time() - t0 < limit:
        with ThreadPoolExecutor(6) as p: list(p.map(rest, [(c, d) for d in DAYS for c in COINS]))
    n = len(list(DATA.glob("*.trades.parquet"))); print(f"{n} of {len(DAYS) * len(COINS)} coin-days of trades, {len(list(DATA.glob('*.part')))} hours waiting, {len(list(DATA.glob('*.npy')))} of seconds"); return n


def day(c, d, folder=DATA):
    """One day alone: trades with seconds from midnight, the seconds of Binance and the minutes' marks, the last known kept."""
    t0 = r.day_ms(d) // 1000; b = pd.Series(np.load(Path(folder) / f"{c}_{d}.npy")).ffill().to_numpy()
    m = pd.read_parquet(Path(folder) / f"{c}_{d}.marks.parquet").set_index("t").mark; m = m[~m.index.duplicated()].reindex(range(t0, t0 + 86_400, 60)).ffill().to_numpy()
    x = pd.read_parquet(Path(folder) / f"{c}_{d}.trades.parquet"); x = x[x.kind.isin(["RPI", "FILL", "LIQUIDATION"])]
    return x.assign(s=x.t / 1000 - t0, usd=x.price * x.q).sort_values(["s", "id"], kind="stable").reset_index(drop=True), b, m


def holes(c, d, folder=DATA): return 1440 - pd.read_parquet(Path(folder) / f"{c}_{d}.marks.parquet").t.nunique()


def toward(b, sec, s, age=r.AGE, back=BACK):
    """Bp that Binance's price went toward an order of side `s` (+1 a buy, -1 a sale) in the `back` seconds that end `age` seconds before."""
    return -1e4 * s * (b[np.maximum(sec - age, 0)] / b[np.maximum(sec - age - back, 0)] - 1)


def lots(x, b, m, run=RUN, k=K, cap=r.LOT, age=r.AGE, wait=r.WAIT, worse=0.0, worst=False):
    """R1436's order at k bp, one lot a side at a time, from OPEN to SHUT. `run`: absent while the market has gone more than that toward it; None: always there."""
    o = []
    for side, s in r.SIDES.items():
        z = x[x.side == side]; sec = np.floor(z.s.to_numpy()).astype(int); f = r.fair(sec, b, m, age); t, p, u = z.s.to_numpy(), z.price.to_numpy(), z.usd.to_numpy(); rpi = (z.kind == "RPI").to_numpy(); q = f * (1 - s * k / 1e4)
        far = toward(b, sec, s, age); there = (sec >= OPEN) & (sec < SHUT) & (True if run is None else far <= run); cu, cp, free = np.r_[0, u.cumsum()], np.r_[0, (u * p).cumsum()], -1.0
        for i in np.where(rpi & there & (s * (q - p) > 0))[0]:
            if t[i] <= free: continue
            j = np.arange(i, np.searchsorted(t, t[i] + 1, "right")); got = min(cap, u[j[rpi[j] & (s * (q[i] - p[j]) > 0)]].sum()); px, free = r.resale(t, p, u, cu, cp, t[i] + wait, r.COVER * got, s, q[i], worst); o.append((t[i], side, got, 1e4 * s * (px / q[i] - 1) - r.FEE - worse, far[i]))
    return pd.DataFrame(o, columns=["s", "side", "usd", "net", "run"])


def book(jobs, folder=DATA, **k):
    """All lots of the coin-days asked for."""
    o = [lots(*day(c, d, folder), **k).assign(coin=c, day=d) for c, d in jobs]; q = pd.concat([x for x in o if len(x)] or o[:1], ignore_index=True); return q.assign(gain=q.usd * q.net / 1e4)


def count(q, days):
    y = q.groupby("day").gain.sum().reindex(days, fill_value=0.0); sd = y.std(ddof=1); return y, float(y.mean()), float(y.mean() / (sd / len(y) ** .5)) if sd > 0 else 0.0


def line(name, q, days):
    y, mean, t = count(q, days); total = q.gain.sum(); bare = min(total - q.gain.nlargest(5).sum(), total - y.max()); w = a.word(len(q), mean, t, bare, y.min())
    return f"{name}: {mean:+.2f} $ a day, t {t:+.2f}, {len(q)} lots on {q.day.nunique()} days, {q.usd.sum():,.0f} $, {total / max(q.usd.sum(), 1) * 1e4:+.1f} bp a dollar, {100 * (q.net > 0).mean():.0f}% won, worst day {y.min():+.1f}, best {y.max():+.1f}, days won {100 * (y > 0).mean():.0f}%, skew {y.skew():+.1f}, without the best five lots or the best day {bare:+.0f} $", w, y


def report(jobs, days, folder=DATA):
    q, z = book(jobs, folder), book(jobs, folder, run=None); s, w, y = line("THE RULE, no order on the side of the run", q, days); s0, w0, y0 = line("the same order, always there", z, days); gap = y - y0; t = gap.mean() / (gap.std(ddof=1) / len(gap) ** .5)
    out = [s, s0, f"THE REPAIR, day by day: {gap.mean():+.2f} $ a day, t {t:+.2f}; without its best day {(gap.sum() - gap.max()) / len(gap):+.2f}", "by month: " + ", ".join(f"{k} {v:+.0f} ({y0.groupby(y0.index.str[:7]).sum()[k]:+.0f} always there)" for k, v in y.groupby(y.index.str[:7]).sum().items()), "worst days always there, and with the repair: " + ", ".join(f"{d} {v:+.0f} / {y[d]:+.0f}" for d, v in y0.nsmallest(5).items())]
    for name, g in (("the lots taken during a run, always there", z[z.run > RUN]), ("the others", z[z.run <= RUN])): out.append(f"{name}: {len(g)} lots, {g.gain.sum() / max(g.usd.sum(), 1) * 1e4:+.1f} bp a dollar, middle lot {g.net.median() if len(g) else 0:+.1f}, {100 * (g.net > 0).mean() if len(g) else 0:.0f}% won, {g.gain.sum():+.0f} $")
    bad = {f"{c} {d}": n for c, d in jobs if (n := holes(c, d, folder)) > 5}; out.append("minutes without a mark, more than five in a day: " + (", ".join(f"{k} {v}" for k, v in bad.items()) or "none"))
    out += [line(f"{c} alone", q[q.coin == c], days)[0] for c in COINS if (q.coin == c).any()]
    for n, k in (("beside, 30 bp from the price", dict(k=30)), ("beside, 500 $ a lot", dict(cap=500.0)), ("beside, five seconds old", dict(age=5)), ("beside, sold after 60 seconds", dict(wait=60)), ("beside, every sale 5 bp worse", dict(worse=5.0)), ("beside, every lot sold at the worst of the trades that cover it", dict(worst=True))):
        out.append(line(n, book(jobs, folder, **k), days)[0])
    return out, w, "HELPS" if t >= 2 else "HARMS" if t <= -2 else "NOT SEEN", y, gap


def seen():
    """The days that gave the idea: Bitcoin alone, 1 September to 27 December 2026."""
    days = [str(x.date()) for x in pd.date_range("2026-09-01", "2026-12-27")]; return report([("BTC", d) for d in days], days, OLD)


def power(n=20_000):
    _, _, _, y, gap = seen(); g = np.random.default_rng(1438); o = []
    for name, share in (("as they were", 1.0), ("half the gain", 0.5), ("nothing", 0.0)):
        v = y.to_numpy() - y.mean() * (1 - share); k = g.choice(v, (n, len(DAYS))); t = k.mean(1) / (k.std(1, ddof=1) / len(DAYS) ** .5); w = gap.to_numpy() - gap.mean() * (1 - share); k2 = g.choice(w, (n, len(DAYS))); t2 = k2.mean(1) / (k2.std(1, ddof=1) / len(DAYS) ** .5)
        o.append(f"{name}: PAYS {np.mean((t >= 2) & (k.mean(1) >= 1.2) & (k.sum(1) > k.max(1))):.2f}, the repair HELPS {np.mean(t2 >= 2):.2f}")
    return f"{len(DAYS)} days drawn with replacement among Bitcoin's 118 seen ones (one coin; the read has two):\n" + "\n".join(o)


def read():
    r.frozen(LANE); f = LANE / "results/read.txt"
    if f.exists(): sys.exit("already read: " + str(f))
    out, w, h, _, _ = report([(c, d) for d in DAYS for c in COINS], DAYS); text = "\n".join(out) + f"\nWORD: {w}; the repair: {h}"; f.write_text(text + "\n"); print(text)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "fetch": fetch(float(sys.argv[2]) if len(sys.argv) > 2 else 100.0)
    elif what == "seen": o, w, h, _, _ = seen(); print("\n".join(o) + f"\n(would read {w}; the repair {h}: these days gave the idea)")
    elif what == "power": print(power())
    elif what == "read": read()
    else: sys.exit(__doc__)
