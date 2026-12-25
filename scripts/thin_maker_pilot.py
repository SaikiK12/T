"""Register C1, pilot: what does a 50-dollar leg of the carry book cost on KuCoin and Gate when the order waits instead of crossing?

`round` records the order books of the thin legs now, with the trades and the one-minute index prices of the last hour and a quarter.
`play` puts on paper, at each round, an order to buy and an order to sell one tick inside the spread (at the best price, behind the size shown,
when there is no room), places them again at each later round until they are served or WAIT hours have gone; then they cross. Costs are in bp of
the leg, against the middle of the book when the order was decided; the other leg is hedged at the index of the exchange at the minute of the
fill, so what the market did meanwhile is counted. Public market data only; no order is sent.

usage: python scripts/thin_maker_pilot.py round FOLDER         one round, one file per table: FOLDER/<table>/<YYYYMMDDTHHMM>.parquet
       python scripts/thin_maker_pilot.py play FOLDER [WAIT]   the costs, WAIT hours at most (4)"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import measure_carry_small as m5  # noqa: E402
import record_book_costs as rb  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
SIZES = (50, 250, 1000)
BACK, PACE = 4500, 0.08                                             # seconds of trades and index asked for; pause between requests
WAIT, SIZE = 4, 50
OTHERS = {"binance": 10.0, "mexc": 5.8, "hyperliquid": 12.6}         # docs/reviews/carry_small_books.csv, 2026-12-24; Binance by hand


def contracts():
    """The KuCoin and Gate contracts held by the published books since October 2025, with the number of their legs."""
    s, b = pd.read_csv(m5.R439 / "symbols.csv").set_index("key"), pd.read_csv(m5.OUT)
    legs = pd.concat([t[["coin", v]].rename(columns={v: "venue"}).assign(book=tag) for tag in m5.BOOKS for t in [m5.trades(tag)] for t in [t[t.exit >= "2025-10-01"]] for v in ("long", "short")])
    legs = legs[legs.venue.isin(["kucoin", "gate"])]
    legs["symbol"] = [s.loc[c, v] for c, v in zip(legs.coin, legs.venue)]
    n = legs.groupby(["venue", "symbol", "book"]).size().unstack(fill_value=0).reset_index()
    return n.merge(b[["venue", "symbol"]], on=["venue", "symbol"])  # those with a book on 2026-12-24


def book_row(venue, symbol, t, bids, asks, tick, unit, taker, maker):
    if not bids or not asks or asks[0][0] <= bids[0][0]:
        return None
    mid = (bids[0][0] + asks[0][0]) / 2
    return dict(venue=venue, symbol=symbol, t=t, bid=bids[0][0], ask=asks[0][0], bid_qty=bids[0][1], ask_qty=asks[0][1], tick=tick, unit=unit, taker=taker, maker=maker,
                **{f"buy_{n}": rb.impact(asks, n, mid) for n in SIZES}, **{f"sell_{n}": rb.impact(bids, n, mid) for n in SIZES})


def kucoin(names, now):
    info = {c["symbol"]: c for c in rb.http(f"{rb.KUCOIN}/contracts/active")["data"]}
    for n in names:
        c = info.get(n)
        if not c or c.get("status") != "Open":
            continue
        m = float(c["multiplier"])
        b = rb.http(f"{rb.KUCOIN}/level2/depth20?symbol={quote(n)}")["data"]
        lv = [[(float(x[0]), float(x[1]) * m) for x in b.get(s) or []] for s in ("bids", "asks")]
        book = book_row("kucoin", n, b["ts"] / 1e9 if b["ts"] > 1e16 else b["ts"] / 1e3, *lv, float(c["tickSize"]), m, float(c["takerFeeRate"]), float(c["makerFeeRate"]))
        time.sleep(PACE)
        tr = rb.http(f"{rb.KUCOIN}/trade/history?symbol={quote(n)}")["data"]
        time.sleep(PACE)
        ix = rb.http(f"{rb.KUCOIN}/kline/query?symbol={quote(c['indexSymbol'])}&granularity=1&from={int((now - BACK) * 1000)}&to={int(now * 1000)}")["data"]
        time.sleep(PACE)
        yield book, [("kucoin", n, x["ts"] / 1e9, float(x["price"]), float(x["size"]) * m, x["side"], len(tr) >= 100) for x in tr], [("kucoin", n, x[0] / 1000, float(x[4])) for x in ix or []]


def gate(names, now):
    info = {c["name"]: c for c in rb.http(f"{GATE}/contracts")}
    for n in names:
        c = info.get(n)
        if not c or c.get("in_delisting"):
            continue
        m, q = float(c["quanto_multiplier"]), quote(n)
        b = rb.http(f"{GATE}/order_book?contract={q}&limit=20")
        lv = [[(float(x["p"]), float(x["s"]) * m) for x in b[s]] for s in ("bids", "asks")]
        book = book_row("gate", n, float(b["current"]), *lv, float(c["order_price_round"]), m, float(c["taker_fee_rate"]), float(c["maker_fee_rate"]))
        a, z = int(now - BACK), int(now)
        tr = rb.http(f"{GATE}/trades?contract={q}&from={a}&to={z}&limit=1000")
        ix = rb.http(f"{GATE}/candlesticks?contract=index_{q}&interval=1m&from={a}&to={z}")
        time.sleep(PACE)
        yield book, [("gate", n, float(x["create_time_ms"]), float(x["price"]), abs(float(x["size"])) * m, "buy" if float(x["size"]) > 0 else "sell", len(tr) >= 1000) for x in tr], [("gate", n, float(x["t"]), float(x["c"])) for x in ix]


def one_round(folder):
    now = time.time()
    want = contracts().groupby("venue").symbol.apply(list)
    parts = {"kucoin": [want["kucoin"]], "gate": [want["gate"][k::3] for k in range(3)]}
    with ThreadPoolExecutor(4) as ex:
        jobs = [ex.submit(lambda f=f, p=p: list(f(p, now))) for f, v in ((kucoin, "kucoin"), (gate, "gate")) for p in parts[v]]
        got = [x for j in jobs for x in j.result()]
    tables = {"books": pd.DataFrame([b for b, _, _ in got if b]),
              "trades": pd.DataFrame([r for _, t, _ in got for r in t], columns=["venue", "symbol", "t", "price", "qty", "side", "full"]),
              "index": pd.DataFrame([r for _, _, i in got for r in i], columns=["venue", "symbol", "t", "close"])}
    stamp = time.strftime("%Y%m%dT%H%M", time.gmtime(now))
    for name, d in tables.items():
        p = Path(folder) / name / f"{stamp}.parquet"
        p.parent.mkdir(parents=True, exist_ok=True)
        d.to_parquet(p, index=False)
    print(stamp, {k: len(v) for k, v in tables.items()}, f"{time.time() - now:.0f} s", flush=True)


def tables(folder):
    d = {k: pd.concat([pd.read_parquet(p) for p in sorted((Path(folder) / k).glob("*.parquet"))], ignore_index=True) for k in ("books", "trades", "index")}
    d["trades"] = d["trades"].drop(columns="full").drop_duplicates().sort_values("t")
    d["index"] = d["index"].drop_duplicates(["venue", "symbol", "t"], keep="last").sort_values("t")
    d["books"] = d["books"].sort_values("t")
    return d


def place(book, side):
    """Price of the waiting order and the quantity that stands before it."""
    up = side > 0
    if round((book.ask - book.bid) / book.tick) >= 2:
        return (book.bid + book.tick if up else book.ask - book.tick), 0.0
    return (book.bid, book.bid_qty) if up else (book.ask, book.ask_qty)


def served(tape, start, end, side, price, ahead, qty, tick):
    """Time at which the order is wholly served by the trades of (start, end], or None. tape: arrays t, price, qty, taker (+1 buys)."""
    t, p, q, taker = tape
    k = (t > start) & (t <= end) & (taker == -side)
    for when, at, much in zip(t[k], p[k], q[k]):
        beyond = side * (price - at)
        if beyond > tick / 2:                                        # traded past our price: all of it is ours
            return when
        if beyond > -tick / 2:
            ahead -= much
            if ahead <= -qty + 1e-12:
                return when
    return None


def level(index, when):
    """Index price at the last minute begun a minute or more before `when` (a minute's close is known at its end)."""
    k = np.searchsorted(index[0], when - 60, side="right") - 1
    return index[1][k] if k >= 0 and when - index[0][k] <= 600 else np.nan


def costs(books, tape, index, wait):
    """One row per round and side for one contract."""
    out, rows = [], list(books.itertuples())
    for i, b in enumerate(rows):
        later = [x for x in rows[i:] if x.t < b.t + wait * 3600 - 300]
        close = next((x for x in rows[i:] if x.t >= b.t + wait * 3600 - 300), None)
        if close is None or close.t > b.t + wait * 3600 + 1800 or not len(later):
            continue
        mid, base = (b.bid + b.ask) / 2, level(index, b.t)
        for side in (1, -1):
            taker = (b.buy_50 if side > 0 else b.sell_50) + 1e4 * b.taker
            when = None
            for x, end in zip(later, [y.t for y in later[1:]] + [close.t]):
                price, ahead = place(x, side)
                when = served(tape, x.t, end, side, price, ahead, SIZE / mid, x.tick)
                if when:
                    break
            if when:
                move, own, fee = level(index, when), side * (price / mid - 1) * 1e4, 1e4 * x.maker
            else:
                when, move = np.nan, level(index, close.t)
                own = side * ((close.bid + close.ask) / 2 / mid - 1) * 1e4 + (close.buy_50 if side > 0 else close.sell_50)
                fee = 1e4 * close.taker
            out.append(dict(t=b.t, side=side, taker=taker, own=own, fee=fee, hedge=side * (1 - move / base) * 1e4, hours=(when - b.t) / 3600))
    return out


def settle(folder, wait):
    d = tables(folder)
    trades, index = dict(tuple(d["trades"].groupby(["venue", "symbol"]))), dict(tuple(d["index"].groupby(["venue", "symbol"])))
    out = []
    for key, b in d["books"].groupby(["venue", "symbol"]):
        if key not in index:
            continue
        x = trades.get(key)
        tape = (x.t.to_numpy(), x.price.to_numpy(), x.qty.to_numpy(), np.where(x.side == "buy", 1, -1)) if x is not None else (np.empty(0),) * 4
        out += [dict(venue=key[0], symbol=key[1], **r) for r in costs(b, tape, (index[key].t.to_numpy(), index[key].close.to_numpy()), wait)]
    r = pd.DataFrame(out)
    r["maker"] = r.own + r.fee + r.hedge
    n = contracts()
    return r.merge(n, on=["venue", "symbol"])


def mean(r, col, book):
    """Mean cost weighted by the book's legs, one value a contract, and its error with the contracts and with the rounds drawn as groups."""
    r = r.dropna(subset=["maker", "taker"])
    r = r[r[book] > 0]
    c = r.groupby("symbol").agg(x=(col, "mean"), w=(book, "first"))
    m = np.average(c.x, weights=c.w)
    by_contract = np.sqrt((c.w ** 2 * (c.x - m) ** 2).sum()) / c.w.sum()
    e = r.assign(z=(r[col] - r.symbol.map(c.x)) * r[book] / r.groupby("symbol")[col].transform("size")).groupby("t_round").z.sum() / c.w.sum()
    return m, np.hypot(by_contract, np.sqrt((e ** 2).sum()))


def show(r, book="book5"):
    r = r.assign(t_round=(r.t // 1200).astype(int))
    rows = {}
    for v, g in r.groupby("venue"):
        k = g.dropna(subset=["maker", "taker"])
        k = k[k[book] > 0]
        if not len(k):
            continue
        (a, ea), (b, eb) = mean(g, "taker", book), mean(g, "maker", book)
        w = k[book] / k.groupby("symbol").side.transform("size")
        rows[v] = dict(contracts=k.symbol.nunique(), orders=len(k), lost=1 - len(k) / max(1, (g[book] > 0).sum()), taker=a, taker_err=ea, maker=b, maker_err=eb,
                       served=np.average(k.hours.notna(), weights=w), hours=k.hours.median(), own=np.average(k.own, weights=w), fee=np.average(k.fee, weights=w), hedge=np.average(k.hedge, weights=w))
    t = pd.DataFrame(rows).T
    print(t.round(2).to_string())
    return t


def book_cost(t, book="book5"):
    """Mean cost of a leg-side of the whole book, the thin legs waiting, the others crossing; and its error."""
    x = m5.trades(book)
    x = x[x.exit >= "2025-10-01"]
    n = pd.concat([x.long, x.short]).value_counts()
    w = n / n.sum()
    return (sum(w[v] * (t.maker[v] if v in t.index else OTHERS[v]) for v in w.index), sum(w[v] * (t.taker[v] if v in t.index else OTHERS[v]) for v in w.index),
            np.sqrt(sum((w[v] * t.maker_err[v]) ** 2 for v in t.index)))


def net(cost, book="book5"):
    d = pd.read_csv(ROOT / "experiments/carry5_v1/results/daily.csv", parse_dates=["date"])
    d = d[d.tag == book].set_index("date")
    x = d.net_1x - (d.net_1x - d.net_2x) / 7 * (cost - 7)
    return 1e4 * x.mean(), 1e4 * x["2025-10-01":].mean()


def report(folder, wait):
    r = settle(folder, wait)
    out = {}
    for book, name in (("book5", "five venues"), ("ref4", "four venues, without KuCoin")):
        print(f"\n{name}, legs of {SIZE} dollars, waiting up to {wait} h; bp of the leg")
        t = show(r, book)
        c, k, e = book_cost(t, book)
        a, b = net(c, book)
        out[book] = dict(cost=c, taker=k, err=e, net=a, net_last_year=b)
        print(f"whole book: {c:.1f} a leg-side waiting (error {e:.1f}) against {k:.1f} crossing; its published gain at that cost {a:.2f} bp a day = {a * 0.2:.2f} on 2,000, last year {b:.2f} = {b * 0.2:.2f}")
    return out


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "round":
        one_round(sys.argv[2])
    elif sys.argv[1:2] == ["play"] and len(sys.argv) in (3, 4):
        report(sys.argv[2], float(sys.argv[3]) if len(sys.argv) == 4 else WAIT)
    else:
        print(__doc__)
