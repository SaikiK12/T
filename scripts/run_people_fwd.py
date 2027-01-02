"""R1440, people_patient_fwd: R1439's order repeated on days that do not exist yet, at a constant age of our price and with the hedge at Lighter's own recorded best prices.

Paradex, Bitcoin and Ether, 1 January to 31 March 2027. One lot of at most 2,000 dollars at a time: an order only people can take 20 bp from the fair price, hedged 2 to 3 seconds later on
Lighter, closed by a second waiting order 2 bp from the fair price. The fair price uses Binance's last trade AGE milliseconds before the person's trade.

usage: python scripts/run_people_fwd.py fetch [SECONDS] | count | past | power | look 1|2 | then        (fetch and count print counts only; Lighter's hours are unpacked under data/lighter_best by the command of the page)
"""
from __future__ import annotations

import csv
import json
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_people_patient as g  # noqa: E402  R1439: the rule, its costs, the statistics

n, r = g.n, g.r; LANE, DATA, TICKS, LIGHTER, MINUTES = R / "experiments/people_patient_fwd", R / "data/paradex_fwd", R / "data/binance_ms_fwd", R / "data/lighter_best", R / "data/lighter_1m_fwd"
AGE, BESIDE, THIN = 300, (0, 500, 1000), 2.0                                    # ms; ms; bp worse when Lighter's best price holds under 2,000 dollars
COINS, FIRST, LAST, HALF = ("BTC", "ETH"), "2027-01-01", "2027-03-31", 45       # the first look reads the first 45 days
BARS, GOOD, FEW, FLOOR, HEARD, THEN = {1: 2.8, 2: 2.0}, 1.2, {1: 40, 2: 75}, -200.0, 0.5, 28     # t asked at each look; dollars a day; services; dollars in a day; share of the services hedged at a recorded price; days read after PAYS
U = "https://data-api.binance.vision/api/v3/aggTrades?"; lock, used = threading.Lock(), [0]


# ---- the copy of Binance's trades around every second the rule can use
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


def have(c, d, ticks): f = ticks / f"{c}_{d}.sec"; return set(np.fromfile(f, "int32").tolist()) if f.exists() else set()


def missing(job):
    """Seconds still to copy: each service at each age, each print that could open (14 bp or more at some age under 3 s), each opposite print that could close while something is held."""
    c, d, folder, ticks = job; x, b, m = n.day(c, d, folder); z = x[x.kind == "RPI"]; t, p = z.s.to_numpy(), z.price.to_numpy(); s = np.where(z.side == "SELL", 1., -1.); sec = np.floor(t).astype(int); ok = (sec >= n.OPEN) & (sec < n.SHUT)
    far = np.max([1e4 * s * (1 - p / r.fair(sec, b, m, a)) for a in (0, 1, 2)], axis=0); need = set(sec[ok & (far > 14)].tolist())
    for L in (AGE, *BESIDE):
        f = play(x, b, fair(job, x, b, m, L)); need |= set(np.floor(f.t).astype(int).tolist()); held = 0.0
        for i, e in enumerate(f.itertuples()):
            held += e.s * e.usd / e.q; end = f.t.iloc[i + 1] if i + 1 < len(f) else n.SHUT
            if abs(held) * e.q >= g.DUST: q = np.arange(np.searchsorted(t, e.t, "right"), np.searchsorted(t, end, "right")); need |= set(sec[q[(s[q] == -np.sign(held)) & (far[q] > 0.5) & ok[q]]].tolist())
    return c, d, sorted(need - have(c, d, ticks)), ticks


def ticks(jobs, limit):
    """Rounds of listing and copying until nothing is missing. Prints counts only."""
    t0 = time.time()
    while True:
        with ProcessPoolExecutor(3) as p: q = [z for z in p.map(missing, jobs, chunksize=4) if z[2]]
        print(len(q), "coin-days,", sum(len(z[2]) for z in q), "seconds of Binance to copy", flush=True)
        if not q: return True
        for c, d, k, to in q:
            if time.time() - t0 > limit: return False
            to.mkdir(parents=True, exist_ok=True); f, w = to / f"{c}_{d}.parquet", []
            for v in k:
                a, z = r.day_ms(d) + v * 1000 - 1200, r.day_ms(d) + v * 1000 + 999
                if w and a <= w[-1][1] + 1500: w[-1][1] = z
                else: w.append([a, z])
            w = [(i, min(i + 59_999, z)) for a, z in w for i in range(a, z + 1, 60_000)]
            with ThreadPoolExecutor(20) as p: o = pd.DataFrame([t for y in p.map(lambda v: span(c, *v), w) for t in y], columns=["i", "t", "p"])
            pd.concat([pd.read_parquet(f), o] if f.exists() else [o]).drop_duplicates("i").sort_values("i").to_parquet(f, index=False); np.array(sorted(have(c, d, to) | set(k)), "int32").tofile(to / f"{c}_{d}.sec")


# ---- the rule
def fair(job, x, b, m, age=AGE):
    """For each person's trade: Binance's last trade `age` ms before it (the last second closed before that where nothing was copied), times R1436's ten-minute mean of the mark over Binance."""
    c, d, _, to = job; f, t0 = to / f"{c}_{d}.parquet", r.day_ms(d); t = x[x.kind == "RPI"].s.to_numpy(); sec = np.floor(t).astype(int); at = np.rint(t * 1000).astype("int64") + t0 - age; last = (at - t0) // 1000 - 1; price = b[np.maximum(last, 0)]
    if f.exists():
        k = pd.read_parquet(f); kt, kp = k.t.to_numpy(), k.p.to_numpy(); i = np.maximum(np.searchsorted(kt, at, "right") - 1, 0); ok = (kt[i] <= at) & (kt[i] >= t0 + (last + 1) * 1000 - 1); price = np.where(ok, kp[i], price)
    return price * r.fair(sec, b, m, 1) / b[np.maximum(sec - 1, 0)]


def play(x, b, f, wait=g.WAIT, part=1.0, beyond=0.0):
    """R1439's services with the fair price given for each person's trade. `part`: share of the printed dollars we get; `beyond`: bp the print must go past our price."""
    z = x[x.kind == "RPI"]; t, p, usd = z.s.to_numpy(), z.price.to_numpy(), z.usd.to_numpy(); s = np.where(z.side == "SELL", 1.0, -1.0); sec = np.floor(t).astype(int); gap = 1e4 * s * (1 - p / f); held, free, out = 0.0, -1.0, []
    for i in np.where((sec >= n.OPEN) & (sec < n.SHUT) & (gap > g.NEAR - 1e-6))[0]:
        worth = abs(held) * f[i]; back = held * s[i] < 0 and worth >= g.DUST; q = f[i] * (1 - s[i] * (g.NEAR if back else g.FAR) / 1e4); room = abs(held) * q if back else g.LOT - (worth if held * s[i] > 0 else 0); edge = beyond / 1e4 * q
        if t[i] <= free or s[i] * (q - p[i]) <= edge or room < g.DUST: continue
        j = np.arange(i, np.searchsorted(t, t[i] + 1, "right")); got = min(room, part * usd[j[(s[j] == s[i]) & (s[i] * (q - p[j]) > edge)]].sum())
        out.append((t[i], s[i], got, q, b[min(sec[i] + wait, 86_399)])); held += s[i] * got / q; free = t[i] + 1
    return pd.DataFrame(out, columns="t s usd q h".split())


def lighter(c, d, heard=LIGHTER, minutes=MINUTES):
    """What a sale and a purchase of 2,000 dollars get at the end of each second on Lighter, and where its best prices were heard. Not heard: the close of the same minute, or of the first later one with a trade, HEDGE bp worse."""
    t0 = r.day_ms(d) // 1000; x = pd.read_parquet(minutes / f"{c}_{d}.parquet"); x = x[(x.usd > 0) & ~x.t.duplicated()].set_index("t").close.reindex(range(t0, t0 + 86_400, 60)).bfill().ffill().to_numpy().repeat(60); sell, buy, ok = x * (1 - g.HEDGE / 1e4), x * (1 + g.HEDGE / 1e4), np.zeros(86_400, bool)
    for f in sorted((heard / d).glob("*.best.csv.gz")):
        x = pd.read_csv(f); x = x[x.coin == c].set_index("s"); h = int(f.name[:2]) * 3600
        if len(x): x = x[~x.index.duplicated(keep="last")].reindex(range(3600)).ffill().bfill(); sell[h:h + 3600] = x.bid * (1 - THIN / 1e4 * (1 - x.deep_bid)); buy[h:h + 3600] = x.ask * (1 + THIN / 1e4 * (1 - x.deep_ask)); ok[h:h + 3600] = True
    return sell, buy, ok


def day(job, ages=BESIDE, minutes=MINUTES):
    """One coin and day: the word's gain, and what stands beside it."""
    c, d, folder, _ = job; x, b, m = n.day(c, d, folder); y = fair(job, x, b, m); f = play(x, b, y); plain = g.money(f, b, m)[0]; row = {"coin": c, "day": d, "people": x[x.kind == "RPI"].usd.sum(), "services": len(f), "usd": f.usd.sum(), "heard": 0, "nomark": n.holes(c, d, folder), "gain": 0.0, "hedge at Binance": plain}
    if len(f):
        sell, buy, ok = lighter(c, d, minutes=minutes); at = np.minimum(np.floor(f.t).astype(int) + g.WAIT, 86_399); coin = f.s * f.usd / f.q; left = coin.sum(); own = np.where(f.s > 0, sell[at], buy[at]); last = sell[n.SHUT] if left < 0 else buy[n.SHUT]      # left > 0: bought on Paradex, sold on Lighter, so bought back there
        tail = abs(left) * m[n.SHUT // 60]; row["heard"] = int(ok[at].sum()); row["gain"] = (coin * (own - f.q)).sum() + left * (m[n.SHUT // 60] - last) - tail * g.END / 1e4 - (f.usd.sum() + tail) * g.FEE / 1e4
    for a in ages: row[f"price {a} ms old, hedge at Binance"] = g.money(play(x, b, fair(job, x, b, m, a)), b, m)[0]
    row["half of the printed size, hedge at Binance"] = g.money(play(x, b, y, part=0.5), b, m)[0]; row["served 2 bp beyond, hedge at Binance"] = g.money(play(x, b, y, beyond=2.0), b, m)[0]; row["hedge at Binance, 5 bp each way"] = g.money(f, b, m, hedge=5.0)[0]
    return row


def book(jobs, minutes=MINUTES):
    with ProcessPoolExecutor(3) as p: return pd.DataFrame(p.map(partial(day, minutes=minutes), jobs, chunksize=4))


# ---- the words
def word(y, spot, services, heard, look):
    """y: dollars a day, both coins together; spot: the same services hedged at Binance; heard: how many had a recorded price of Lighter."""
    a, t = g.stat(y); more = "CONTINUE" if look == 1 else "UNDECIDED"
    if t <= -2 or y.min() <= FLOOR: return "LOSES"
    if services < FEW[look]: return "CONTINUE" if look == 1 else "TOO FEW"
    if t >= BARS[look] and a >= GOOD: return "PAYS" if y.sum() > y.nlargest(5).sum() and spot.mean() >= GOOD and heard >= HEARD * services else more
    return "TOO SMALL" if look == 2 and t >= BARS[2] else more


def report(q, look):
    y = q.groupby("day").gain.sum(); line = lambda name, v: f"{name}: {g.stat(v)[0]:+.2f} $ a day, t {g.stat(v)[1]:+.2f}, worst day {v.min():+.1f}, five worst {g.five(v):+.1f} on average, best {v.max():+.1f}, days won {(v > 0).mean():.0%}, days with nothing {(v == 0).mean():.0%}, skew {v.skew():+.1f}, without the five best days {(v.sum() - v.nlargest(5).sum()) / len(v):+.2f}"
    o = [line("THE RULE", y), f"  {len(y)} days, {q.services.sum()} services, {q.usd.sum() / len(y):,.0f} $ served a day; {q.heard.sum()} of them hedged at a recorded price of Lighter, the others at the close of its minute; {(q.nomark > 60).sum()} coin-days without a mark for more than an hour"]
    o += [line(f"{c} alone", v.groupby("day").gain.sum()) for c, v in q.groupby("coin")] + ["by month: " + ", ".join(f"{k} {v:+.0f}" for k, v in y.groupby(y.index.str[:7]).sum().items()), "people's trades, thousand dollars a day: " + ", ".join(f"{c} {k} {v / 1e3:,.0f}" for (c, k), v in q.groupby(["coin", q.day.str[:7]]).people.mean().items())]
    return "\n".join(o + [line(f"beside, {k}", q.groupby("day")[k].sum()) for k in q.columns if k not in ("coin", "day", "people", "services", "usd", "heard", "gain", "nomark")]) + f"\nWORD at look {look}: {word(y, q.groupby('day')['hedge at Binance'].sum(), q.services.sum(), q.heard.sum(), look)}"


def jobs(last=LAST, first=FIRST): return [(c, str(d.date()), DATA, TICKS) for d in pd.date_range(first, last) for c in COINS]


def stop():
    """The day before the first change of the venue's rule written in change.csv (date,url,quote,read_on); without one, the last day the page can read."""
    f = LANE / "change.csv"
    d = [x["date"] for x in csv.DictReader(f.open())] if f.exists() else []; return min([str((pd.Timestamp(LAST) + pd.Timedelta(days=THEN)).date())] + [str((pd.Timestamp(x) - pd.Timedelta(days=1)).date()) for x in d])


def closes(jobs, limit, to=MINUTES, step=480):
    """Lighter's own minutes: one client, 55 requests a minute."""
    t0 = last = time.time(); to.mkdir(parents=True, exist_ok=True)
    for c, d, *_ in jobs:
        f, a, o = to / f"{c}_{d}.parquet", r.day_ms(d), {}
        if f.exists(): continue
        if time.time() - t0 > limit: return False
        for k in range(0, 1440, step):
            time.sleep(max(0, last + 1.1 - time.time())); last = time.time(); u = f"https://mainnet.zklighter.elliot.ai/api/v1/candles?market_id={ {'BTC': 1, 'ETH': 0}[c]}&resolution=1m&start_timestamp={a + k * 60_000}&end_timestamp={a + (k + step) * 60_000 - 1}&count_back={step}"
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research"}), timeout=30) as h: o.update({z["t"]: (float(z["c"]), float(z.get("V", z.get("v", 0)))) for z in json.load(h)["c"]})
        pd.DataFrame([(t // 1000, *v) for t, v in sorted(o.items()) if a <= t < a + 86_400_000], columns=["t", "close", "usd"]).to_parquet(f, index=False)
    return True


def whole(j): return all((DATA / f"{j[0]}_{j[1]}{e}").exists() for e in (".trades.parquet", ".marks.parquet", ".npy")) and (MINUTES / f"{j[0]}_{j[1]}.parquet").exists()


def ends(which): return str((pd.Timestamp(FIRST) + pd.Timedelta(days=HALF - 1)).date()) if which == 1 else LAST


def fetch(limit=100.0):
    """Whole past days of the window: Paradex's trades and marks, Binance's seconds, Lighter's minutes, then Binance's trades around the seconds the rule can use. Counts only."""
    end = min(pd.Timestamp(LAST) + pd.Timedelta(days=THEN), pd.Timestamp(datetime.now(timezone.utc).date()) - pd.Timedelta(days=2)); n.DATA, n.COINS, n.DAYS = DATA, COINS, [str(d.date()) for d in pd.date_range(FIRST, end)]; t0 = time.time()
    if not n.DAYS: print("nothing yet"); return
    n.fetch(limit); closes(jobs(end), limit - (time.time() - t0)); q = [j for j in jobs(end) if whole(j)]; print(len(q), "coin-days whole; Binance complete:", ticks(q, max(limit - (time.time() - t0), 1)))


def count():
    q = [j for j in jobs(stop()) if whole(j)]; z = [len(play(*(lambda x, b, m: (x, b, fair(j, x, b, m)))(*n.day(*j[:3])))) for j in q]; print(f"{len(q)} coin-days, {sum(z)} services, {len(list(LIGHTER.glob('*/*.best.csv.gz')))} hours of Lighter")


PAST = [("BTC", d, g.AUTUMN, R / "data/binance_ms3") for d in g.FALL] + [("ETH", d, g.DATA, R / "data/binance_ms3") for d in g.FALL]


OLD = R / "data/lighter_1m"


def past(): return "== 1 October to 27 December 2026, days already read\n" + report(book(PAST, OLD), 2).rsplit("\nWORD", 1)[0]


def power(draws=4000):
    """Made-up windows drawn five past days in a row at a time (1 October to 27 December 2026), read by `word` at both looks: the gain as seen, half, a quarter, none, and a gain that stops at mid-February."""
    w = book(PAST, OLD).groupby("day").agg(g=("gain", "sum"), k=("services", "sum")); v0, k0, rng, D, o = w.g.to_numpy(), w.k.to_numpy(), np.random.default_rng(1440), 90, []
    for name, f, cut in (("as seen", 1., 1.), ("half", .5, .5), ("a quarter", .25, .25), ("nothing", 0., 0.), ("as seen, then nothing from mid-February", 1., 0.)):
        c = {}
        for _ in range(draws):
            i = np.concatenate([np.arange(j, j + 5) % len(v0) for j in rng.integers(0, len(v0), D // 5)]); y = pd.Series(v0[i] - v0.mean() * (1 - np.where(np.arange(D) < HALF, f, cut))); k1 = word(y[:HALF], y[:HALF], k0[i][:HALF].sum(), 1e9, 1); k = f"{k1} at look 1" if k1 != "CONTINUE" else word(y, y, k0[i].sum(), 1e9, 2); c[k] = c.get(k, 0) + 1 / draws
        o.append(f"{name}, {v0.mean() * (f + cut) / 2:+.2f} a day: " + ", ".join(f"{k} {x:.3f}" for k, x in sorted(c.items(), key=lambda z: -z[1])))
    return "\n".join(o)


def ready(q):
    hole = [j[:2] for j in q if not whole(j)]
    if hole: sys.exit(f"{len(hole)} coin-days missing: run fetch")
    if sum(len(z[2]) for z in map(missing, q)): sys.exit("Binance's trades incomplete: run fetch")


def due(end):
    if not (LANE / "PREREG.sha256").exists(): sys.exit("not frozen")
    if datetime.now(timezone.utc) < pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=2): sys.exit(f"not before two days after {end}")


def look(which):
    which = int(which); out, first = LANE / f"results/look{which}.txt", LANE / "results/look1.txt"; end = min(stop(), ends(which))
    if out.exists(): sys.exit("already read")
    due(end)
    if which == 2 and (not first.exists() or "WORD at look 1: CONTINUE" not in first.read_text()): sys.exit("look 2 only after CONTINUE at look 1")
    if len(pd.date_range(FIRST, end)) < HALF: sys.exit("NO WORD: the venue changed its rule before 45 days")
    q = jobs(end); ready(q); s = f"== {FIRST} to {end}\n" + report(book(q), which); out.parent.mkdir(exist_ok=True); out.write_text(s + "\n"); return s


def then():
    """After PAYS only: the 28 days that follow the look, never read before. They must still give GOOD dollars a day."""
    out = LANE / "results/then.txt"; k = [i for i in (1, 2) if (LANE / f"results/look{i}.txt").exists() and f"WORD at look {i}: PAYS" in (LANE / f"results/look{i}.txt").read_text()]
    if out.exists(): sys.exit("already read")
    if not k: sys.exit("no look said PAYS")
    a = pd.Timestamp(ends(k[0])) + pd.Timedelta(days=1); z = str((a + pd.Timedelta(days=THEN - 1)).date())
    if stop() < z: sys.exit("NO STAKE: the venue changed its rule")
    due(z); q = jobs(z, a); ready(q); b = book(q); s = f"== {a.date()} to {z}\n" + report(b, 2).rsplit("\nWORD", 1)[0] + ("\nSTILL PAYS" if b.groupby("day").gain.sum().mean() >= GOOD else "\nGONE: no stake"); out.write_text(s + "\n"); return s


if __name__ == "__main__":
    w = sys.argv[1]; s = {"fetch": lambda *a: fetch(*map(float, a)), "count": count, "past": past, "power": power, "look": look, "then": then}[w](*sys.argv[2:])
    if s: print(s)
