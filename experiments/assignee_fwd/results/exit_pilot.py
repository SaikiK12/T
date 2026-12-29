"""Pilot of 29 December 2026 on lots already read (R1434 and its older hours), nothing frozen, nothing chosen. Two questions: does "hedge at once and leave by waiting" (R1439) help Kraken's lots, and does the price come back after every forced sale handed over?

usage: python experiments/assignee_fwd/results/exit_pilot.py fetch [SECONDS] | exits | rebound"""
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_assignee as a                                                            # noqa: E402

DATA = R / "data/kraken_patient"
ASK, TAKER, MAKER, HEDGE, FIRST, WAIT, NEAR, LAST = 23.0, 5.0, 2.0, 1.0, 5, 2, 2.0, 1800      # bp under the mark; bp; bp; bp each way on the hedge; seconds before our first order; seconds before the hedge; bp from the fair price; seconds given to the waiting order
SPOT = {"PF_XBTUSD": "BTCUSDT", "PF_ETHUSD": "ETHUSDT"}


def seconds(coin, t0, t1):
    """Binance spot's close of every second, from t0 to t1 (whole seconds), carried over seconds without a trade."""
    o = {}
    for k in range(t0, t1 + 1, 1000):
        for x in a.ask_json(f"https://data-api.binance.vision/api/v3/klines?symbol={SPOT[coin]}&interval=1s&startTime={k * 1000}&endTime={min(k + 999, t1) * 1000 + 999}&limit=1000"): o[x[0] // 1000] = float(x[4])
    return pd.Series(o, dtype=float).reindex(range(t0, t1 + 1)).ffill().bfill()


def path(e, kind): return DATA / kind / f"{e.coin}_{e.side}_{e.t0}.parquet"


def fetch(q, limit):
    t0 = time.time(); (DATA / "trades").mkdir(parents=True, exist_ok=True); (DATA / "spot").mkdir(exist_ok=True)
    def one(e):
        if time.time() - t0 > limit: return
        if not path(e, "spot").exists(): seconds(e.coin, int(e.t0 // 1000) - 660, int(e.t1 // 1000) + LAST + 10).rename("p").to_frame().to_parquet(path(e, "spot"))
        if not path(e, "trades").exists(): a.trades(e.coin, int(e.t0) - 600_000, int(e.t1) + (LAST + 5) * 1000).to_parquet(path(e, "trades"), index=False)
    with ThreadPoolExecutor(8) as p: list(p.map(one, q.itertuples()))
    print(sum(path(e, "trades").exists() for e in q.itertuples()), "of", len(q), "lots")


def basis(y, b, t0):
    """Kraken's mark over Binance's price in the ten minutes that end two seconds before the lot: the middle of the ratio at each trade."""
    k = y[(y.t >= t0 - 600_000) & (y.t < t0 - 2000)]; s = (k.t // 1000 - 1).to_numpy()
    return float(np.median(k.mark.to_numpy() / b.reindex(s).to_numpy())) if len(k) else np.nan


def patient(e, y, b, near=NEAR, wait=WAIT, last=LAST, age=1):
    """bp of the lot, before the entry's fee and discount: what leaving by a waiting order brings, hedge included and all costs of the way out paid; the seconds held; the part that had to be sold in a hurry at the end."""
    s = 1 if e.side == "Buy" else -1; r = basis(y, b, e.t0); at = lambda t: float(b.get(int(t // 1000) + wait, np.nan))
    h0 = at(e.t1); need, coin, cash, hedge = e.part, e.part / e.mark, 0.0, 0.0; left = coin
    k = y[(y.t >= e.t1 + FIRST * 1000) & (y.t < e.t1 + last * 1000) & ~y.maker.isin(["Assignment", "Unwind"])].sort_values("t", kind="stable"); end = e.t1 + last * 1000
    fair = r * b.reindex((k.t // 1000 - age).to_numpy()).to_numpy(); price = fair * (1 + s * near / 1e4)
    for t, p, q, w, usd in zip(k.t.to_numpy(), k.price.to_numpy(), price, k.side.to_numpy(), k.usd.to_numpy()):
        if w == e.side or s * (p - q) <= 0: continue                               # `side` is the order that waited: it must stand where ours does, and the trade print strictly beyond our price
        got = min(left, usd / p); left -= got; cash += s * got * q * (1 - s * MAKER / 1e4); hedge += s * got * (h0 - at(t)); end = t
        if left * e.mark < 1: left = 0.0; break
    if left > 0:
        z = k[k.side == e.side]; p = float(z.price.iloc[-1]) if len(z) else e.mark * (1 - s * a.NOSALE / 1e4); end = e.t1 + last * 1000
        cash += s * left * p * (1 - s * TAKER / 1e4); hedge += s * left * (h0 - at(end))
    return 1e4 * (cash - s * need + hedge) / need - 2 * HEDGE, (end - e.t1) / 1000, left * e.mark / need


def table(q, **how):
    o = []
    for e in q.itertuples():
        y, b = pd.read_parquet(path(e, "trades")), pd.read_parquet(path(e, "spot")).p; g, held, rest = patient(e, y, b, **how); w, _ = a.gap_after(y, e.t1, e.side, e.mark, a.COVER * e.part); o.append((ASK - TAKER + g, held, rest, ASK - 2 * TAKER - w))
    return q.assign(**dict(zip(("wait", "held", "rest", "rush"), np.array(o, float).T)))


def seen_lots():
    q = pd.read_csv(a.DATA / "lots.csv"); return q[q.coin.isin(a.DEEP)].reset_index(drop=True)


def say(n, k, g, end):
    x = a.cap_open(k.assign(g=g, end=end).dropna(subset=["g"])); v = x.part * x.g / 1e4; d, m, t = a.score(x.day, v, "2026-10-01", "2026-12-27")
    print(f"  {n:62} {len(x):4} lots {np.average(x.g, weights=x.part):+6.1f} bp a dollar, {m:+.2f} $/day, t {t:+.2f}, worst day {d.min():+.1f}, won {(v > 0).mean():.0%}")


def exits():
    q = seen_lots(); n = len(q); q = q[[path(e, "trades").exists() for e in q.itertuples()]]; print(f"BTC and ETH, autumn 2026: {len(q)} of {n} lots copied")
    z = table(q); say("sold in a hurry 5 s after, no hedge (as R1434 read)", z, z.rush, z.end5)
    for near in (0., 2., 5., 10.): z = table(q, near=near); say(f"hedged after 2 s, waiting order {near:.0f} bp from the fair price", z, z.wait, z.t1 + 1000 * z.held)


def events(d, least=5000.):
    """Every forced sale handed over, one a minute, coin and side."""
    f = [x for c in a.DEEP for x in sorted((R / "data" / d / "rows").glob(c + "*"))]; z = a.lots(pd.concat([x for x in map(pd.read_parquet, f) if len(x)]))
    q = z.groupby("lot").agg(coin=("coin", "first"), side=("side", "first"), t0=("t", "min"), t1=("t", "max"), usd=("usd", "sum")); q = q[(q.usd >= least) & (q.t1 < 1798416000000)].sort_values("t0"); keep, last = [], {}
    for i, e in q.iterrows():
        if e.t0 - last.get((e.coin, e.side), -1e18) > 60000: keep.append(i); last[(e.coin, e.side)] = e.t1
    q = q.loc[keep].reset_index(drop=True); return q.assign(day=pd.to_datetime(q.t0, unit="ms").dt.strftime("%Y-%m-%d"))


def rebound(K=(-60, 5, 10, 20, 30, 60, 120, 300, 600, 1800)):
    for d, n in (("kraken_assign_crash", "80 worst hours, October 2025 to August 2026"), ("kraken_assign_sept", "27 August to 30 September 2026"), ("kraken_assign", "autumn 2026")):
        q = events(d); g = DATA / "after"; g.mkdir(parents=True, exist_ok=True)
        def spot(e):
            f = g / f"{e.coin}_{e.t1}.parquet"
            if not f.exists(): seconds(e.coin, int(e.t1 // 1000) - 660, int(e.t1 // 1000) + 1810).rename("p").to_frame().to_parquet(f)
            return pd.read_parquet(f).p
        with ThreadPoolExecutor(10) as x: B = list(x.map(spot, q.itertuples()))
        o = pd.DataFrame([[1e4 * (1 if e.side == "Buy" else -1) * (b.get(int(e.t1 // 1000) + k, np.nan) / b[int(e.t1 // 1000) + 2] - 1) for k in K] for e, b in zip(q.itertuples(), B)], columns=K); v = o.groupby(q.day).mean(); N = len(v)
        print(f"{n}: {len(q)} forced sales, {N} days; Binance's move for whoever takes the other side 2 s after, bp")
        for name, h in (("a sale", lambda k: o[k].mean()), ("middle sale", lambda k: o[k].median()), ("a day", lambda k: v[k].mean()), ("t by day", lambda k: v[k].mean() / v[k].std() * N ** .5)): print(f"  {name:12}", " ".join(f"{k}s {h(k):+.1f}" for k in K))


if __name__ == "__main__":
    w = sys.argv[1]; fetch(seen_lots(), float(sys.argv[2]) if len(sys.argv) > 2 else 100.0) if w == "fetch" else {"exits": exits, "rebound": rebound}[w]()
