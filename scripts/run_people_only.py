"""R1436: on Paradex an order marked RPI can only be taken by people. One small order each side of the Bitcoin contract, k bp from the fair price, k chosen every Monday. What does it keep, sold back in the real trades that follow?

usage: python scripts/run_people_only.py fetch FIRST LAST [COIN] | rehearsal | read"""
import hashlib
import io
import json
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
import run_assignee as a  # noqa: E402  the same words and the same count by day

LANE, DATA, API = R / "experiments/people_only_v1", R / "data/paradex_btc", "https://api.prod.paradex.trade/v1/"
ASKS, FEE, LOT, AGE, WAIT, COVER, LIMIT, NONE, BACK, GOOD = (6, 10, 15, 20, 30, 50), 0.5, 2000.0, 2, 5, 3, 1800, 500.0, 28, 1.2
SEEN, WINDOW, TAIL = ("2026-09-07", "2026-09-30"), ("2026-10-01", "2026-12-27"), "2026-12-28"
SIDES = {"SELL": 1.0, "BUY": -1.0}                                                 # Paradex writes the taker's side: he sells, our order buys


def ask_json(url):
    for i in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=60))
        except Exception:
            if i == 5: raise
            time.sleep(1.5 * (i + 1))


def day_ms(day): return int(pd.Timestamp(day, tz="UTC").timestamp()) * 1000


def fetch(first, last, coin="BTC"):
    """Private copy: every public trade, the mark at each minute's open, Binance's close of every second."""
    DATA.mkdir(parents=True, exist_ok=True); m = f"{coin}-USD-PERP"
    def one(day):
        f, t = DATA / f"{coin}_{day}", day_ms(day)
        if not f.with_suffix(".trades.parquet").exists():
            o, c = [], None
            while True:
                x = ask_json(API + "trades?" + urllib.parse.urlencode({"market": m, "start_at": t, "end_at": t + 86_400_000 - 1, "page_size": 1000, **({"cursor": c} if c else {})})); o += x["results"]; c = x.get("next")
                if not c or not x["results"]: break
            d = pd.DataFrame(o); pd.DataFrame(dict(id=d.id.astype(str), t=d.created_at.astype("int64"), side=d.side, kind=d.trade_type, price=d.price.astype(float), q=d["size"].astype(float))).drop_duplicates("id").to_parquet(f.with_suffix(".trades.parquet"), index=False)
        if not f.with_suffix(".marks.parquet").exists():
            k = ask_json(API + "markets/klines?" + urllib.parse.urlencode({"symbol": m, "start_at": t, "end_at": t + 86_400_000 - 1, "resolution": 1, "price_kind": "mark"}))["results"]; pd.DataFrame([(int(x[0]) // 1000, float(x[1])) for x in k], columns=["t", "mark"]).drop_duplicates("t").to_parquet(f.with_suffix(".marks.parquet"), index=False)
        if not f.with_suffix(".npy").exists():
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(f"https://data.binance.vision/data/spot/daily/klines/{coin}USDT/1s/{coin}USDT-1s-{day}.zip", timeout=90).read())); x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4]); s = x[0].to_numpy(); s = s // 1000 if s[0] > 1e14 else s
            b = np.full(86_400, np.nan); b[(s // 1000) % 86_400] = x[4]; np.save(f.with_suffix(".npy"), b)
    with ThreadPoolExecutor(6) as p: list(p.map(one, pd.date_range(first, last).strftime("%Y-%m-%d")))
    print(f"{coin}: {len(list(DATA.glob(coin + '_*.trades.parquet')))} days of trades, {len(list(DATA.glob(coin + '_*.npy')))} of seconds")


def load(first, last, coin="BTC", folder=DATA, tail=None):
    """Trades with seconds counted from `first`, the seconds of Binance (last known price kept) and the marks of the minutes' opens. `tail`: the day after `last`, whose trades serve the resales only."""
    days = list(pd.date_range(first, last).strftime("%Y-%m-%d")); t0 = day_ms(first) // 1000
    b = pd.Series(np.concatenate([np.load(Path(folder) / f"{coin}_{d}.npy") for d in days])).ffill().to_numpy()
    m = pd.concat([pd.read_parquet(Path(folder) / f"{coin}_{d}.marks.parquet") for d in days]).set_index("t").mark; m = m[~m.index.duplicated()].reindex(range(t0, t0 + len(b), 60)).ffill().to_numpy()
    d = pd.concat([pd.read_parquet(Path(folder) / f"{coin}_{d}.trades.parquet") for d in days + ([tail] if tail else [])], ignore_index=True); d = d[d.kind.isin(["RPI", "FILL", "LIQUIDATION"])]
    return d.assign(s=d.t / 1000 - t0, usd=d.price * d.q).sort_values(["s", "id"], kind="stable").reset_index(drop=True), b, m


def fair(sec, b, m, age=AGE):
    """Binance's close of the second `age` before, times the mean over the last ten minutes' opens of mark / Binance's close one second before each. After the last day: none."""
    r = pd.Series(m / b[np.maximum(np.arange(len(m)) * 60 - 1, 0)]).rolling(10, min_periods=3).mean().to_numpy(); ok = sec < len(b); i = np.where(ok, sec, 0); return np.where(ok, b[np.maximum(i - age, 0)] * r[i // 60], np.nan)


def resale(t, p, u, cu, cp, at, need, s, q, worst=False):
    """Average price (`worst`: the worst one) of the later trades of the same side from second `at` until `need` dollars are covered, and when. Not covered in LIMIT: the worst of them; none: NONE bp lost."""
    i, end = np.searchsorted(t, at), at + LIMIT; hi = np.searchsorted(t, end); e = np.searchsorted(cu, cu[i] + need - 1e-9)
    low = np.min if s > 0 else np.max
    if i < e <= hi: return low(p[i:e]) if worst else (cp[e] - cp[i]) / (cu[e] - cu[i]), t[e - 1]
    if hi > i: return low(p[i:hi]), end
    return q * (1 - s * NONE / 1e4), end


def lots(d, b, m, k, cap=LOT, age=AGE, wait=WAIT, worse=0.0, worst=False):
    """What an order k bp from the fair price is served and what it keeps. One lot a side at a time: the next one waits until the last is sold."""
    o = []
    for side, s in SIDES.items():
        x = d[d.side == side]; sec = np.floor(x.s.to_numpy()).astype(int); f = fair(sec, b, m, age); t, p, u = x.s.to_numpy(), x.price.to_numpy(), x.usd.to_numpy(); rpi = (x.kind == "RPI").to_numpy(); q = f * (1 - s * k / 1e4); cu, cp, free = np.r_[0, u.cumsum()], np.r_[0, (u * p).cumsum()], -1.0
        for i in np.where(rpi & (s * (q - p) > 0))[0]:
            if t[i] <= free: continue
            j = np.arange(i, np.searchsorted(t, t[i] + 1, "right")); got = min(cap, u[j[rpi[j] & (s * (q[i] - p[j]) > 0)]].sum()); px, free = resale(t, p, u, cu, cp, t[i] + wait, COVER * got, s, q[i], worst); o.append((t[i], side, k, got, 1e4 * s * (px / q[i] - 1) - FEE - worse, free))
    return pd.DataFrame(o, columns=["s", "side", "k", "usd", "net", "free"]).sort_values("s", kind="stable").reset_index(drop=True)


def choose(book, s, back=BACK):
    """At second s: the distance whose lots of the 28 days before, already sold back, kept the most dollars; the farthest one when none kept anything, the smallest when equal."""
    v = {k: (x.usd * x.net)[(x.s >= s - back * 86_400) & (x.free <= s)].sum() for k, x in book.items()}; return max(ASKS, key=lambda k: (v[k], -k)) if max(v.values()) > 0 else ASKS[-1]


def follow(book, first, start, last):
    """The lots of the distance chosen each Monday, days counted from `first` (the first day loaded), kept from `start` to `last`. A lot still open at a change of distance stays; the new distance starts beside it."""
    o, w = [], {}; n = (pd.Timestamp(last) - pd.Timestamp(first)).days + 1
    for day in range((pd.Timestamp(start) - pd.Timestamp(first)).days, n):
        date = pd.Timestamp(first) + pd.Timedelta(days=day); mon = (date - pd.Timedelta(days=date.weekday())); k = w.setdefault(str(mon.date()), choose(book, (mon - pd.Timestamp(first)).days * 86_400)); x = book[k]; o.append(x[(x.s >= day * 86_400) & (x.s < (day + 1) * 86_400)].assign(day=str(date.date())))
    return pd.concat(o, ignore_index=True), w


def verdict(n, y, mean, t, bare):
    """The words of R1434, and one more: STOPPED when it paid over the window but less than 1.2 dollars a day over its last 28 days."""
    w = a.word(n, mean, t, bare, y.min()); return "STOPPED" if w == "PAYS" and y.iloc[-BACK:].mean() < GOOD else w


def answer(q, start, last):
    q = q.assign(gain=q.usd * q.net / 1e4); y, mean, t = a.score(q.day, q.gain, start, last); total = q.gain.sum(); bare = min(total - q.gain.nlargest(5).sum(), total - y.max()); return y, mean, t, bare, verdict(len(q), y, mean, t, bare), q


def report(first, start, last, coin="BTC", tail=None):
    d, b, m = load(first, last, coin, tail=tail); out = []
    def line(name, book=None, fixed=None, **k):
        book = book or {x: lots(d, b, m, x, **k) for x in ASKS}; q, w = follow(book, first, start, last) if fixed is None else follow({x: book[fixed] for x in ASKS}, first, start, last); y, mean, t, bare, word, q = answer(q, start, last)
        out.append(f"{name}: {mean:+.2f} $ a day, t {t:+.2f}, {len(q)} lots, {q.usd.sum():,.0f} $, {q.gain.sum() / max(q.usd.sum(), 1) * 1e4:+.1f} bp a dollar, {100 * (q.net > 0).mean():.0f}% won, worst day {y.min():+.1f}, best {y.max():+.1f}, days won {100 * (y > 0).mean():.0f}%, without the best five lots or the best day {bare:+.0f} $"); return book, w, y, word, q
    book, w, y, word, q = line("THE RULE"); out.append("distance by week: " + ", ".join(f"{k} {v}" for k, v in w.items())); out.append("by month: " + ", ".join(f"{k} {v:+.0f}" for k, v in y.groupby(y.index.str[:7]).sum().items()) + f"; last 28 days {y.iloc[-BACK:].mean():+.2f} a day; skew {y.skew():+.1f}; largest hours: " + ", ".join(f"{k} {v:+.0f}" for k, v in q.gain.groupby((pd.Timestamp(first) + pd.to_timedelta(q.s, unit="s")).dt.strftime("%m-%d %Hh")).sum().sort_values(key=abs, ascending=False).head(3).items()))
    for f in (10, 20, 30): line(f"beside, always {f} bp", book, f)
    line("beside, 500 $ a lot", cap=500.0); line("beside, fair price one second old", age=1); line("beside, five seconds old", age=5); line("beside, sold after 60 seconds", wait=60); line("beside, every sale 5 bp worse", worse=5.0); line("beside, every lot sold at the worst of the trades that cover it", worst=True); return "\n".join(out), word


def frozen(lane=LANE):
    """Stops when the page or a file it was frozen with has changed."""
    bad = [] if hashlib.sha256((lane / "PREREG.md").read_bytes()).hexdigest() == (lane / "PREREG.sha256").read_text().split()[0] else ["PREREG.md"]
    bad += [n for n, h in json.loads((lane / "inputs.json").read_text()).items() if hashlib.sha256((R / n).read_bytes()).hexdigest() != h]
    if bad: sys.exit("changed since the freeze: " + ", ".join(bad))


def read():
    frozen(); f = LANE / "results/read.txt"
    if f.exists(): sys.exit("already read: " + str(f))
    text, word = report("2026-09-01", *WINDOW, tail=TAIL); text += f"\nWORD: {word}"; f.write_text(text + "\n"); print(text)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "fetch": fetch(sys.argv[2], sys.argv[3], *sys.argv[4:5])
    elif what == "rehearsal": print(report("2026-09-01", *SEEN)[0])
    elif what == "read": read()
    else: sys.exit(__doc__)
