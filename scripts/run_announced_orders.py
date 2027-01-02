"""R1445 (M665), `experiments/announced_v1/PREREG.md`: follow the large sliced orders that Hyperliquid's traders announce, at Lighter's prices.

usage: python scripts/run_announced_orders.py count          orders by month, no price
       python scripts/run_announced_orders.py fetch [SEC]    Lighter's minutes around the orders of the read; only counts are printed
       python scripts/run_announced_orders.py read           the word, once"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LANE, DATA = ROOT / "experiments/announced_v1", ROOT / "data/hl_twap"
FIRST, LAST = "2026-07-01", "2026-09-30"                                         # days read, by the start of the order; an order that would end after the last day is left out
M, DAY = 60000, 86400000                                                         # ms
SIZE, SHORT, LONG = .03, 15, 240                                                 # of Binance's flow the day before, a minute; planned minutes
LOT, OPEN, FLOOR, WAIT = 1000., 4, 2., 5                                         # dollars an order; at most at once, one a coin; least round trip, bp; minutes we wait for a first trade
API = "https://mainnet.zklighter.elliot.ai/api/v1/candles?market_id={}&resolution=1m&start_timestamp={}&end_timestamp={}&count_back=500"


def share(o, daily):
    """Dollars asked a minute over the dollars Binance's contract traded a minute the day before (UTC)."""
    d = daily.set_index(["sym", "t"])
    key = pd.MultiIndex.from_arrays([o.sym, (o.start // DAY - 1) * DAY])
    return (o["size"].to_numpy() * d.close.reindex(key).to_numpy() / o.minutes.to_numpy()) / (d.usd.reindex(key).to_numpy() / 1440)


def pick(o, daily, listed, first=FIRST, last=LAST):
    """The announced orders the rule looks at, oldest first; `n` first full minute after the announcement, `e` first full minute after its end."""
    a, b = (int(pd.Timestamp(x).value // 10 ** 6) for x in (first, pd.Timestamp(last) + pd.Timedelta(days=1)))
    o = o[(o.start >= a) & (o.start + o.minutes * M < b) & o.minutes.between(SHORT, LONG) & o.sym.isin(listed)].copy()
    o = o[share(o, daily) >= SIZE]
    o["n"] = (o.start // M + 1) * M
    o["e"] = (np.fmin(o.start + o.minutes * M, o.end.fillna(np.inf)).astype("int64") // M + 1) * M
    return o[o.e > o.n].sort_values(["start", "who", "id"])


def first_trade(c, t, wait=WAIT):
    """Average price of the first minute with trades from t on, or None."""
    for i in range(wait):
        x = c.get(t + i * M)
        if x and x[1] > 0:
            return x[0] / x[1]
    return None


def play(o, minutes, cost):
    """minutes(row) -> {minute: (dollars, units)}. One line an order followed: day, coin, who, bp net."""
    held, rows, missed = {}, [], 0
    for z in o.itertuples():
        held = {c: e for c, e in held.items() if e > z.n}
        if z.sym in held or len(held) >= OPEN:
            continue
        c = minutes(z)
        p = first_trade(c, z.n)
        if p is None:
            missed += 1
            continue
        q = first_trade(c, z.e, 60)
        held[z.sym] = z.e
        g = -1. if q is None else (1 if z.buy else -1) * (q / p - 1)              # a line that finds no buyer for an hour is counted lost whole
        rows.append((pd.Timestamp(z.start, unit="ms").strftime("%Y-%m-%d"), z.coin, z.who, 1e4 * g - max(cost[z.sym], FLOOR), (z.e - z.n) / M))
    return pd.DataFrame(rows, columns="day coin who bp held".split()), missed


def daily_gain(r, first=FIRST, last=LAST):
    """Dollars a day, days without an order included."""
    return (r.bp / 1e4 * LOT).groupby(r.day).sum().reindex(pd.date_range(first, last).strftime("%Y-%m-%d"), fill_value=0.)


def t(x):
    return float(x.mean() / x.std() * len(x) ** .5) if len(x) > 1 and x.std() > 0 else 0.


def word(g):
    """PAYS: the whole window two errors above zero, and its last thirty days above zero (the learning months were fading)."""
    if g.mean() <= 0:
        return "LOSES" if t(g) <= -2 else "GONE"
    return "PAYS" if t(g) >= 2 and g.iloc[-30:].mean() > 0 else "UNDECIDED"


def load():
    """Announced orders (no address), Binance's days, Lighter's market numbers and costs."""
    o, daily = pd.read_parquet(DATA / "orders.parquet"), pd.read_parquet(DATA / "daily.parquet")
    c = pd.read_csv(DATA / "costs.csv").dropna(subset=["id", "bp"])
    return o, daily, dict(zip(c.sym, c.id.astype(int))), dict(zip(c.sym, c.bp))


CACHE = {}


def candles(z):
    """{minute: (dollars, units)} of the coin, from the windows on disk."""
    if z.sym not in CACHE:
        CACHE[z.sym] = {int(a): (float(b), float(c)) for f in sorted((DATA / "lighter").glob(f"{z.sym}_*.json")) for a, b, c in json.loads(f.read_text())}
    return CACHE[z.sym]


def windows(p):
    """The fewest stretches of 500 minutes, coin by coin, that hold every order's entry (six minutes and five later) and the hour after its end."""
    out = []
    for sym, g in p.groupby("sym"):
        need = sorted({int(m) for n, e in zip(g.n, g.e) for m in (*range(n, n + 11 * M, M), *range(e, e + 60 * M, M))})
        end = -1
        for m in need:
            if m >= end:
                out.append((sym, m))
                end = m + 500 * M
    return out


def absent(todo):
    return [w for w in todo if not (DATA / "lighter" / f"{w[0]}_{w[1]}.json").exists()]


def get(url):
    for i in range(8):
        try:
            x = json.load(urllib.request.urlopen(url, timeout=20))
            if x.get("code") == 200 and "c" in x:
                return x["c"] or []
            time.sleep(8)
        except urllib.error.HTTPError as e:
            time.sleep(8 if e.code == 429 else 3)
        except (OSError, ValueError):
            time.sleep(3)
    raise SystemExit("Lighter does not answer; run fetch again")


def fetch(seconds=100.):
    """Dollars and units traded minute by minute. No price is printed."""
    o, daily, ids, _ = load()
    p, end = pick(o, daily, ids), time.time() + float(seconds)
    (DATA / "lighter").mkdir(exist_ok=True)
    todo = windows(p)
    left = absent(todo)
    while left and time.time() < end:
        sym, a = left.pop(0)
        began = time.time()
        rows = [(x["t"], x["V"], x["v"]) for x in get(API.format(ids[sym], a, a + 499 * M))]
        (DATA / "lighter" / f"{sym}_{a}.json").write_text(json.dumps(rows))
        time.sleep(max(0, 1.05 - time.time() + began))
    return f"{len(p)} orders, {len(todo)} windows, {len(left)} still to fetch"


def count():
    o, daily, ids, _ = load()
    p = pick(o, daily, ids, "2025-10-01", LAST)
    g = p.groupby(pd.to_datetime(p.start, unit="ms").dt.strftime("%Y-%m"))
    return pd.DataFrame({"orders": g.size(), "accounts": g.who.nunique(), "share of the largest": g.who.agg(lambda x: round(x.value_counts(normalize=True).iloc[0], 2))}).to_string()


def show(name, r, missed=0):
    g = daily_gain(r)
    return (f"{name}: {len(r)} orders, {r.bp.mean():+.1f} bp each, {(r.bp > 0).mean():.0%} above zero, held {r.held.mean():.0f} min; {g.mean():+.2f} $ a day, t {t(g):+.2f}, days above zero {(g > 0).mean():.0%}, "
            f"worst day {g.min():+.0f}, best {g.max():+.0f}, skew {g.skew():+.1f}; last 30 days {g.iloc[-30:].mean():+.2f}; without the ten best days {g.sort_values().iloc[:-10].sum() / len(g):+.2f}" + (f"; {missed} orders without a trade to enter" if missed else ""))


def report():
    o, daily, ids, cost = load()
    p = pick(o, daily, ids)
    r, missed = play(p, candles, cost)
    g = daily_gain(r)
    big = r.who.value_counts().index[0]
    late = p.assign(n=p.n + 5 * M)
    out = [f"WORD: {word(g)}", show("THE RULE", r, missed), "  by month, $ a day: " + ", ".join(f"{m} {v:+.2f}" for m, v in g.groupby(g.index.str[:7]).mean().items())]
    out += [show("  costs twice", play(p, candles, {k: 2 * max(v, FLOOR) for k, v in cost.items()})[0]), show("  ten bp more a round trip", play(p, candles, {k: max(v, FLOOR) + 10 for k, v in cost.items()})[0]),
            show("  entry five minutes later", play(late[late.e > late.n], candles, cost)[0]), show("  without the account that sent the most", r[r.who != big]),
            show("  the other side (a mirror, not a rule)", play(p.assign(buy=~p.buy.astype(bool)), candles, cost)[0])]
    for name, x in (("Bitcoin, Ether, Solana, HYPE", r.coin.isin(["BTC", "ETH", "SOL", "HYPE"])), ("other coins", ~r.coin.isin(["BTC", "ETH", "SOL", "HYPE"]))):
        out.append(show(f"  {name}", r[x]))
    return "\n".join(out), r


def read():
    import freeze_lane
    if (LANE / "results/read.txt").exists():
        sys.exit("already read")
    if not (LANE / "PREREG.sha256").exists() or (LANE / "PREREG.sha256").read_text().split()[0] != freeze_lane.sha(LANE / "PREREG.md"):
        sys.exit("not frozen")
    for f, h in json.loads((LANE / "inputs.json").read_text()).items():
        if freeze_lane.sha(ROOT / f) != h:
            sys.exit(f"{f} changed since the freeze")
    o, daily, ids, _ = load()
    todo = windows(pick(o, daily, ids))
    if absent(todo):
        sys.exit(f"{len(absent(todo))} windows of prices still to fetch")
    text, r = report()
    text += f"\n{sum((DATA / 'lighter' / f'{s}_{a}.json').stat().st_size < 3 for s, a in todo)} of {len(todo)} windows of prices without a trade"
    (LANE / "results/read.txt").write_text(text + "\n")
    r.drop(columns="who").to_csv(LANE / "results/orders.csv", index=False)
    return text


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "scripts"))
    print({"count": count, "fetch": fetch, "read": read}[sys.argv[1]](*sys.argv[2:]))
