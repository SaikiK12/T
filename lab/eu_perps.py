"""Public funding histories of the EU-regulated perpetual venues, and the daily table of a two-venue position.

One Trading: https://docs.onetrading.com (funding-rate/history), settled every 4 hours with the mark.
Bitstamp: https://www.bitstamp.net/api/ (funding_rate_history, ohlc), settled every 8 hours."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

API = "https://api.onetrading.com/fast/v1"
STAMP = "https://www.bitstamp.net/api/v2"
DAY = 86_400_000


def get(path, base=API, **q):
    url = f"{base}/{path}?{urllib.parse.urlencode(q)}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=40) as r:
        return json.loads(r.read())


def stamp_history(coin, end, first=None, pause=0.35):
    """Bitstamp's settled rates before `end` (back to `first`), paged backwards, with the daily close of the same contract."""
    sym, out, to = f"{coin.lower()}usd-perp", [], int(end.timestamp()) - 1
    while first is None or to >= first.timestamp():
        try:
            d = get(f"funding_rate_history/{sym}/", STAMP, limit=100, until_timestamp=to)["funding_rate_history"]
        except urllib.error.HTTPError as e:
            if e.code != 400:                                       # 400 before a contract's first rate
                raise
            break
        rows = [(int(x["timestamp"]) * 1000, float(x["funding_rate"])) for x in d]
        rows = [r for r in rows if r[0] <= to * 1000]
        time.sleep(pause)
        if not rows:
            break
        out += rows
        to = min(rows)[0] // 1000 - 1
    f = pd.DataFrame(out, columns=["t", "rate"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    k = get(f"ohlc/{sym}/", STAMP, step=86400, limit=1000, end=int(end.timestamp()) - 1)["data"]["ohlc"]
    c = pd.DataFrame([(int(x["timestamp"]) * 1000, float(x["close"]), float(x["volume"])) for x in k],
                     columns=["t", "close", "volume"])
    return f, c[c.t < end.timestamp() * 1000].reset_index(drop=True)


def history(code, end, first="2024-01-01", pause=0.35):
    """All settled funding rows of one contract before `end`: t (ms), rate, mark."""
    out, a = [], pd.Timestamp(first, tz="UTC")
    while a < end:
        b, cur = min(a + pd.Timedelta(days=360), end), None
        while True:
            q = {"instrument_code": code, "from": a.strftime("%Y-%m-%dT%H:%M:%SZ"), "to": b.strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "limit": 100, "order": "ASC"} | ({"cursor": cur} if cur else {})
            d = get("funding-rate/history", **q)
            out += [(int(pd.Timestamp(x["timestamp"]).timestamp() * 1000), float(x["funding_rate"]), float(x["mark_price"]))
                    for x in d["funding_rates"]]
            cur = d.get("cursor")
            time.sleep(pause)
            if not cur:
                break
        a = b
    d = pd.DataFrame(out, columns=["t", "rate", "mark"]).drop_duplicates("t").sort_values("t")
    return d[d.t < end.timestamp() * 1000].reset_index(drop=True)


def by_day(t, rate, slack=600_000):
    """(sum of the rates, number of settlements) by UTC day; a settlement at 00:00 (up to `slack` late) closes the day
    before it."""
    d = pd.DataFrame({"day": (np.asarray(t, "int64") - slack - 1) // DAY, "r": np.asarray(rate, float)})
    g = d.groupby("day").r
    x = pd.DataFrame({"rate": g.sum(), "n": g.size()})
    x.index = pd.to_datetime(x.index * DAY, unit="ms")
    return x


def midnight(ot):
    """One Trading's mark at each midnight settlement, dated by the day it closes."""
    d = ot[(ot.t % DAY) < 600_000]
    return pd.Series(d.mark.to_numpy(float), index=pd.to_datetime(d.t // DAY * DAY, unit="ms") - pd.Timedelta(days=1))


def coin_days(long, price, oth, need, close, full=6):
    """Daily table of one coin, bp of one leg's notional: gap (short's receipt minus long's payment), price leg."""
    a = by_day(long.t, long.rate)
    x = pd.DataFrame({"ot": a.rate[a.n >= full] * 1e4, "sh": oth.rate[oth.n >= need] * 1e4}).dropna()
    x["gap"] = x.sh - x.ot
    basis = (np.log(price) - np.log(close)).dropna() * 1e4         # its changes add up, also across a missing midnight
    x["price"] = basis.diff().reindex(x.index)
    x["basis"] = basis.reindex(x.index)
    return x
