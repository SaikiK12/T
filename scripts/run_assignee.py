"""R1434 `assignee_v1`: what one small member of Kraken's Assignment Program earns when it is present only while the mark is honest.

  python scripts/run_assignee.py fetch            liquidation rows of the coin-hours, then the trades around each lot that reaches our ask
  python scripts/run_assignee.py design           counts, sizes and the gap BEFORE each lot (a cost); nothing after a lot
  python scripts/run_assignee.py read             the single read, after the freeze; writes results/read.txt

A piece = the assignment and unwind rows of one contract and side in the same millisecond: one closed account shared out.
A lot = pieces with no hole over one second. All gaps in bp of the mark, positive when the side we must hit trades worse
than the mark.
"""
from __future__ import annotations
import hashlib, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R))
from lab import sealed  # noqa: E402
LANE = R / "experiments/assignee_v1"; DATA = R / "data/kraken_assign"; API = "https://futures.kraken.com/api"
A, B, HOURMIN = 1790812800, 1798416000, 20_000.0             # 1 October 2026 00:00 to 28 December 2026 00:00 UTC
DEEP = ["PF_XBTUSD", "PF_ETHUSD"]                               # the two contracts where a lot is resold at once
OUT = ["PF_" + c + "USD" for c in "AMD EWY EWZ INTC MRVL MU NATGAS NBIS PLTR SAMSUNG SKHY SNDK SOXL SOXS XAG XAU PAXG XAUT USDC".split()]
MINUTE, LOWEST = 20_000.0, 20.0      # minutes with this much liquidated are read; the lowest ask whose lots are followed
ASK = {True: 23.0, False: 30.0}         # our ask, in bp: BTC and ETH; every other coin
FEE, GAP, CAP, OPEN, WAIT, COVER, HORIZON, NOSALE, RUIN = 10.0, 25.0, 2000.0, 4000.0, 5, 3.0, 900, 500.0, -400.0
COLS = "coin t maker taker side q price mark usd".split()


def ask_json(url):
    for k in range(5):
        try: return json.load(urllib.request.urlopen(url, timeout=60))
        except Exception:
            if k == 4: raise
            time.sleep(2 + 3 * k)


def trades(sym, a, b):
    """Every execution of sym in [a, b) milliseconds."""
    out, tok = [], None
    while True:
        d = ask_json(f"{API}/history/v3/market/{sym}/executions?since={a}&before={b}&count=1000&sort=asc" + (f"&continuationToken={tok}" if tok else ""))
        for e in d["elements"]:
            r = e["event"]["Execution"]["execution"]; m, t = r["makerOrder"], r["takerOrder"]
            out.append((sym, r["timestamp"], m["orderType"], t["orderType"], m["direction"], float(r["quantity"]), float(r["price"]), float(r["markPrice"]), float(r["usdValue"])))
        tok = d.get("continuationToken")
        if not tok or not d["elements"]: return pd.DataFrame(out, columns=COLS)


def lots(d):
    """Rows of one member's queue, with a lot number: a hole of more than one second starts a new lot."""
    z = d[d.maker.isin(["Assignment", "Unwind"])].sort_values(["coin", "side", "t"], kind="stable").copy()
    z["edge"] = 1e4 * (1 - z.price / z.mark) * z.side.map({"Buy": 1, "Sell": -1})
    z["lot"] = (z.t - z.groupby(["coin", "side"]).t.shift()).fillna(1e12).gt(1000).cumsum()
    return z


def left(x, ask):
    """Dollars of a piece that the members who ask less than `ask` did not take, those nobody took included. When even the
    cheapest row is dearer than us, its price may be what the closed account could give, paid to members who ask less than
    we do: every row within 1.5 bp of the cheapest is then left to them."""
    a = x[x.maker == "Assignment"]; u = x[x.maker == "Unwind"].usd.sum()
    if not len(a): return float(u)
    low = a.edge.min(); floor = ask + 0.5 if low <= ask + 0.5 else low + 1.5
    return float(a[a.edge > floor].usd.sum() + u)


def gap_before(y, t, side):
    """Dollar-weighted gap of the last five book trades on the side we must hit, from 62 to 2 seconds before the lot."""
    s = 1 if side == "Buy" else -1
    k = y[(y.t >= t - 62000) & (y.t < t - 2000) & ~y.maker.isin(["Assignment", "Unwind"]) & (y.side == side)].sort_values("t", kind="stable").tail(5)
    return float(np.average(1e4 * s * (1 - k.price / k.mark), weights=k.usd)) if len(k) else np.nan


def gap_after(y, t, side, mark, need, wait=WAIT):
    """Gap to our mark at which `need` dollars are sold in book trades from `wait` seconds after our last piece, and the
    time of the sale's end. When the trades of 15 minutes do not cover it, the worst of them; when there is none, NOSALE."""
    s = 1 if side == "Buy" else -1
    k = y[(y.t >= t + wait * 1000) & (y.t < t + HORIZON * 1000) & ~y.maker.isin(["Assignment", "Unwind"]) & (y.side == side)].sort_values("t", kind="stable")
    end = t + HORIZON * 1000
    if not len(k): return NOSALE, end
    g = 1e4 * s * (1 - k.price / mark)
    if k.usd.sum() < need: return float(g.max()), end
    use = (k.usd.cumsum() - k.usd) < need
    return float(np.average(g[use], weights=k.usd[use])), int(k.t[use].iloc[-1])


def queue(rows, ask=None, cap=CAP, unwinds=True):
    """One line a lot: dollars left at our ask, and our part, taken from the first pieces on until `cap` is reached. `mark` is
    the mark we buy against and `t1` the time of our own last piece: a member knows both."""
    o = []
    for _, x in lots(rows if unwinds else rows[rows.maker != "Unwind"]).groupby("lot"):
        total = part = cost = 0.0; a = ASK[x.coin.iloc[0] in DEEP] if ask is None else ask; t1 = int(x.t.iloc[0])
        for t, p in x.groupby("t"):
            l = left(p, a); total += l; mine = min(l, cap - part)
            if mine > 0: part += mine; cost += mine * float(p.mark.iloc[0]); t1 = int(t)
        o.append((x.coin.iloc[0], x.side.iloc[0], int(x.t.iloc[0]), t1, cost / part if part else np.nan, x.usd.sum(), total, part, a))
    return pd.DataFrame(o, columns="coin side t0 t1 mark usd left part ask".split())


def cap_open(q, limit=OPEN):
    """Never more than `limit` dollars held at once: a lot is cut while the earlier ones are not sold (`end`)."""
    q = q.sort_values("t0", kind="stable").reset_index(drop=True); keep = []
    for e in q.itertuples():
        held = sum(p for p, t in keep if t > e.t0); keep.append((max(0.0, min(e.part, limit - held)), e.end))
    q = q.assign(part=[p for p, _ in keep]); return q[q.part > 0].reset_index(drop=True)


def money(q):
    """Dollars of each lot, fees of both sides paid."""
    return q.part * (q.ask - FEE - q.after) / 1e4


def score(day, dollars, first, last):
    d = pd.Series(np.asarray(dollars, float), index=list(day)).groupby(level=0).sum().reindex(pd.date_range(first, last).strftime("%Y-%m-%d"), fill_value=0.0)
    return d, float(d.mean()), float(d.mean() / (d.std(ddof=1) / len(d) ** .5)) if d.std(ddof=1) > 0 else 0.0


def word(n, mean, t, without, worst=0.0):
    """`without`: the smaller of the two totals, without the five best lots and without the best day. `worst`: the worst day."""
    if worst <= RUIN or (n >= 20 and t <= -2): return "LOSES"
    if n < 20: return "TOO FEW"
    if t >= 2 and without > 0: return "PAYS" if mean >= 1.2 else "TOO SMALL"
    return "UNDECIDED"


def hours():
    """Coin-hours of the window with HOURMIN dollars liquidated or more, valued at the last price known before October."""
    h = pd.read_parquet(DATA / "hours.parquet"); names = set(sealed.open_only("kraken", sorted(h.coin.unique()))) - set(OUT)
    return h[(h.usd >= HOURMIN) & (h.t >= A) & (h.t < B) & h.coin.isin(names)].sort_values(["t", "coin"])


def rows():
    f = [DATA / "rows" / f"{c}_{t}.parquet" for c, t in zip(hours().coin, hours().t)]; miss = [p.name for p in f if not p.exists()]
    if miss: sys.exit(f"{len(miss)} of {len(f)} coin-hours are missing: run fetch")
    return pd.concat([x for x in map(pd.read_parquet, f) if len(x)])          # equal shares print equal rows: none is a double


def around(e): return DATA / "around" / f"{e.coin}_{e.side}_{e.t0}.parquet"


def fetch(limit):
    t0 = time.time(); (DATA / "rows").mkdir(parents=True, exist_ok=True); (DATA / "around").mkdir(exist_ok=True); h = hours()
    px = pd.read_parquet(DATA / "hours.parquet"); px = (px.usd / px.q).groupby(px.coin).last()
    def one(x):
        c, t = x; f = DATA / "rows" / f"{c}_{t}.parquet"
        if f.exists() or time.time() - t0 > limit: return
        v = ask_json(f"{API}/charts/v1/analytics/{c}/liquidation-volume?since={t}&to={t + 3540}&interval=60")["result"]
        o = [trades(c, m * 1000, (m + 60) * 1000) for m, q in zip(v["timestamp"], v["data"]) if float(q) * px[c] >= MINUTE and t <= m < t + 3600]
        z = pd.concat(o) if o else pd.DataFrame(columns=COLS); z[z.maker.isin(["Assignment", "Unwind"])].to_parquet(f, index=False)
    with ThreadPoolExecutor(10) as p: list(p.map(one, list(zip(h.coin, h.t))))
    n = sum((DATA / "rows" / f"{c}_{t}.parquet").exists() for c, t in zip(h.coin, h.t)); print(f"rows: {n} of {len(h)} coin-hours", flush=True)
    if n < len(h): return
    q = queue(rows(), LOWEST); q = q[q.left > 0]
    def two(i):
        e = q.iloc[i]
        if around(e).exists() or time.time() - t0 > limit: return
        y = trades(e.coin, e.t0 - 62000, e.t1 + 240000)                        # four minutes are enough when the sale is covered
        k = y[(y.t >= e.t1 + 120000) & (y.side == e.side) & ~y.maker.isin(["Assignment", "Unwind"])]
        if k.usd.sum() < COVER * 5 * CAP: y = pd.concat([y, trades(e.coin, e.t1 + 240000, e.t1 + HORIZON * 1000)])
        y.to_parquet(around(e), index=False)
    with ThreadPoolExecutor(10) as p: list(p.map(two, range(len(q))))
    print("trades around:", sum(around(e).exists() for e in q.itertuples()), "of", len(q), f"lots with dollars left at {LOWEST:.0f} bp")


def table(after, ask=None, unwinds=True):
    q = queue(rows(), ask, unwinds=unwinds); n = len(q); q = q[q.left > 0].reset_index(drop=True); Y = [pd.read_parquet(around(e)) for e in q.itertuples()]
    q["before"] = [gap_before(y, e.t0, e.side) for y, e in zip(Y, q.itertuples())]
    if after:
        for w in (1, WAIT, 30, 120): q[[f"after{w}", f"end{w}"]] = [gap_after(y, e.t1, e.side, e.mark, COVER * e.part, w) for y, e in zip(Y, q.itertuples())]
    q["day"] = pd.to_datetime(q.t0, unit="ms").dt.strftime("%Y-%m-%d"); return n, q


def design():
    """Counts, sizes and the gap before each lot. "margin" is part x (ask - fees), what the lots would leave if they were sold
    at the mark: how much there is to earn, not what is earned."""
    h = hours(); say = [f"{len(h)} coin-hours of {HOURMIN:,.0f} $ liquidated or more, {h.coin.nunique()} contracts, {queue(rows()).shape[0]} lots"]
    for deep, name in ((True, "BTC, ETH"), (False, "other coins")):
        for ask in ((20.0, 23.0, 30.0) if deep else (20.0, 30.0, 40.0, 50.0, 60.0, 70.0)):
            _, q = table(False, ask); q = q[q.coin.isin(DEEP) == deep]; k = q[q.before <= GAP]
            say.append(f"{name}, ask {ask:.0f}: {len(q)} lots with dollars left; {len(k)} with a gap of {GAP:.0f} bp or less just before, on {k.day.nunique()} days; our part {k.part.sum():,.0f} $, margin {k.part.sum() * (ask - FEE) / 1e4:,.0f} $; by month, lots and margin {[(len(m), round(m.part.sum() * (ask - FEE) / 1e4)) for _, m in k.groupby(k.day.str[:7])]}")
    return "\n".join(say)


def report(n, q, bare):
    """`bare`: the same table without the pieces nobody took."""
    first, last = pd.Timestamp(A, unit="s").normalize(), pd.Timestamp(B - 1, unit="s").normalize(); o = []
    def line(name, k, w):
        x = cap_open(k.assign(after=k[f"after{w}"], end=k[f"end{w}"]))
        if not len(x): o.append(f"{name}: no lot"); return None
        m = money(x); d, mean, t = score(x.day, m, first, last); wo = min(m.sum() - m.nlargest(5).sum(), d.sum() - d.max())
        o.append(f"{name}; sold {w} s after: {len(x)} lots on {x.day.nunique()} days, {x.part.sum():,.0f} $ taken; gap after, by lot {x.after.mean():+.1f} bp, by dollar {np.average(x.after, weights=x.part):+.1f}; won {(m > 0).mean():.0%}; {mean:+.2f} $ a day (t {t:+.2f}); worst lot {m.min():+.2f}, worst day {d.min():+.2f}, best day {d.max():+.2f}; without the five best lots {(m.sum() - m.nlargest(5).sum()) / len(d):+.2f} a day, without the best day {(d.sum() - d.max()) / len(d):+.2f}")
        return x, m, d, mean, t, wo
    p = q[q.before <= GAP]; r = line(f"PRIMARY, present while the gap is {GAP:.0f} bp or less", p, WAIT)
    if r:
        x, m, d, mean, t, wo = r; c = m.groupby(x.coin).sum().sort_values()
        o += ["WORD: " + word(len(x), mean, t, wo, d.min()), "by month: " + " ".join(f"{a} {b:+.1f}" for a, b in d.groupby(d.index.str[:7]).sum().items()),
              f"by contract, dollars, {len(c)} contracts; worst: {c.head(3).round(1).to_dict()}; best: {c.tail(3).round(1).to_dict()}",
              f"fees twice: {score(x.day, m - x.part * FEE / 1e4, first, last)[1]:+.2f} $ a day; every sale 20 bp worse: {score(x.day, m - x.part * 20 / 1e4, first, last)[1]:+.2f}"]
    for w in (1, 30, 120): line("the same", p, w)
    line("present up to 50 bp", q[q.before <= 50], WAIT); line("always present", q, WAIT); line("PRIMARY without the pieces nobody took", bare[bare.before <= GAP], WAIT)
    return "\n".join(o)


def read():
    sha = hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest(); out = LANE / "results/read.txt"
    if not (LANE / "PREREG.sha256").exists() or sha not in (LANE / "PREREG.sha256").read_text(): sys.exit("the page is not frozen")
    if out.exists(): sys.exit("already read, once")
    n, q = table(True); q.to_csv(DATA / "lots.csv", index=False); s = f"page {sha[:12]}\n" + report(n, q, table(True, unwinds=False)[1]); out.write_text(s + "\n"); return s


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "fetch": fetch(float(sys.argv[2]) if len(sys.argv) > 2 else 90)
    elif c == "design": print(design())
    elif c == "read": print(read())
    else: sys.exit(__doc__)
