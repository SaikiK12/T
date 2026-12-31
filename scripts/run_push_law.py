"""R1451: R1449's robot, unchanged, on another venue and other years, and one question: is a push paid when other coins fall (or rise) with it, or when the coin is alone?
Every USDT perpetual of Binance's public archive (data.binance.vision), delisted ones included, January 2021 to October 2025.

usage: python scripts/run_push_law.py month K OUT    K = 0 is January 2021, 57 October 2025: OUT/push_K.parquet, OUT/close_K.parquet, OUT/lost_K.txt (files missing)
       python scripts/run_push_law.py week K OUT     the same orders on Hyperliquid's own trades (weeks of scripts/scan_tape.py, 0 to 56: days already read)
       python scripts/run_push_law.py read DIR       the page's words
       python scripts/run_push_law.py beside DIR     Hyperliquid, both arms, no word
No price is printed."""
import io
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.csv as pv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import run_catch_push as r  # noqa: E402

LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/klines/"
BASE = "https://data.binance.vision/data/futures/um/"
MONTHS, START, LEVEL, WAIT, OTHERS, COST = pd.period_range("2021-01", "2025-10", freq="M"), 300, 800, 3000, 2, 22.     # START, LEVEL, WAIT (ms): R1449's; OTHERS: how many other coins went beyond their own order first; COST: bp in and out, the mean R1450 measured in Hyperliquid's books
NOT = set(r.s.LEFT) | {"USDC", "BTCDOM", "DEFI", "BUSD", "TUSD", "FDUSD", "USDP", "EUR", "GBP"}      # names the lab keeps unread, indices, currencies


def get(url, tries=6):
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as h:
                return h.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except OSError:
            pass
        time.sleep(2 ** k)
    raise OSError(url)


def names():
    out, mark = [], ""
    while True:
        x = get(LIST + (f"&marker={mark}" if mark else "")).decode()
        got = re.findall(r"<Prefix>data/futures/um/monthly/klines/([^/<]+)/</Prefix>", x)
        out += got
        if "<IsTruncated>true" not in x:
            return sorted(s for s in set(out) if re.fullmatch(r"[A-Z0-9]+USDT", s) and s[:-4] not in NOT)
        mark = f"data/futures/um/monthly/klines/{got[-1]}/"


def table(raw, columns):
    """A zipped csv of the archive, with or without its line of titles, as a frame of the columns named (None: skipped)."""
    z = zipfile.ZipFile(io.BytesIO(raw))
    b = z.read(z.namelist()[0])
    t = pv.read_csv(io.BytesIO(b), read_options=pv.ReadOptions(autogenerate_column_names=True, skip_rows=0 if b[:1].isdigit() else 1))
    return t.select([i for i, c in enumerate(columns) if c]).rename_columns([c for c in columns if c]).to_pandas()


def hours(raw, first, n):
    """Close, low and high by hour of the month; an hour without a trade has no price."""
    k = table(raw, ["t", None, "high", "low", "close", None, None, None, "count"])
    k = k[k["count"] > 0]
    h, out = (k.t // 3600000 - first).to_numpy(), np.full((3, n), np.nan)
    ok = (h >= 0) & (h < n)
    out[:, h[ok]] = k[["close", "low", "high"]].to_numpy(float)[ok].T
    return out


def reached(x):
    """Hours in which a trade went beyond the order's price, on either side."""
    old = np.r_[np.nan, x[0, :-1]]
    return np.flatnonzero((x[1] < old * (1 - LEVEL / 1e4)) | (x[2] > old * (1 + LEVEL / 1e4)))


def trades(raw, keep):
    """Taker trades of the hours kept: t, px, q (above zero when the taker buys)."""
    y = table(raw, [None, "px", "q", None, None, "t", "maker"])
    y = y[(y.t // 3600000).isin(keep)]
    y["q"] = y.q * np.where(y.maker.astype(str).str.lower() == "true", -1., 1.)
    return y[["t", "px", "q"]]


def follow(t, px, q, old):
    """One coin, one hour, its trades in order (t: ms of the hour), old: the last price of the hour before. For each side pushed beyond the order's price: wake t0, touch (first trade beyond), and from the touch on the times, whether the price stands beyond, and the dollars takers traded there."""
    for side in (1, -1):
        wake, order = old * (1 - side * START / 1e4), old * (1 - side * LEVEL / 1e4)
        beyond = side * px < side * order
        if beyond.any():
            a = int(np.argmax(beyond))
            usd = np.where(beyond & (np.sign(q) == -side), px * np.abs(q), 0.)[a:].astype(np.float32)
            yield {"side": side, "t0": int(t[np.argmax(side * px < side * wake)]), "touch": int(t[a]), "tt": t[a:].astype(np.int32), "in": side * px[a:] <= side * order, "usd": usd}


def served(x, stand):
    """Dollars beyond the order after it stood there, and the ms of the first of these trades; nothing when the price was already beyond it."""
    z = int(np.searchsorted(x["tt"], stand, side="right"))
    if z and x["in"][z - 1]:
        return 0., -1
    m = np.flatnonzero(x["usd"][z:]) + z
    return (float(x["usd"][m].sum(dtype=float)), int(x["tt"][m[0]])) if len(m) else (0., -1)


def arms(rows):
    """u800_3, w800_3: R1449's order. ck, cw: the same order left only once OTHERS other coins went beyond their own order this hour, on the same side. n: how many had when R1449's order was reached; others: how many ever did in the hour (hindsight, for the comparison only)."""
    out = []
    for (h, side), g in pd.DataFrame({"hour": [x["hour"] for x in rows], "side": [x["side"] for x in rows], "i": range(len(rows))}).groupby(["hour", "side"]):
        touch = np.sort([rows[i]["touch"] for i in g.i])
        for i in g.i:
            x = rows[i]
            rest = np.delete(touch, np.searchsorted(touch, x["touch"]))
            u, w = served(x, x["t0"] + WAIT)
            ck, cw = served(x, max(x["t0"], rest[OTHERS - 1]) + WAIT) if len(rest) >= OTHERS else (0., -1)
            out.append({"hour": h, "coin": x["coin"], "side": side, "t0": x["t0"], "touch": x["touch"], "u800_3": u, "w800_3": w, "ck": ck, "cw": cw, "n": int((rest < w).sum()) if w >= 0 else -1, "others": len(rest)})
    return pd.DataFrame(out)


def save(out, k, rows, close, coins, first, lost=()):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    p = arms(rows)
    p.to_parquet(out / f"push_{k:02d}.parquet", compression="zstd")
    e = pd.DataFrame(close, columns=coins, index=first + np.arange(len(close))).stack().rename("close").rename_axis(["hour", "coin"]).reset_index()
    e.to_parquet(out / f"close_{k:02d}.parquet", compression="zstd")
    (out / f"lost_{k:02d}.txt").write_text("".join(f"{x}\n" for x in lost))
    return p


def by_hour(y, close, first, j, coin):
    """Every push of one coin in the trades given."""
    h, t, px, q, rows = (y.t // 3600000 - first).to_numpy(), y.t.to_numpy(), y.px.to_numpy(float), y.q.to_numpy(float), []
    for k in np.unique(h):
        old, m = close[k - 1, j] if k > 0 else np.nan, h == k
        rows += [dict(x, hour=int(k + first), coin=coin) for x in follow(t[m] - (k + first) * 3600000, px[m], q[m], old)]
    return rows


def one_month(k, out):
    m = MONTHS[k]
    first, n, coins = m.start_time.value // 3_600_000_000_000, m.days_in_month * 24, names()
    with ThreadPoolExecutor(12) as pool:
        got = list(pool.map(lambda c: get(f"{BASE}monthly/klines/{c}/1h/{c}-1h-{m}.zip"), coins))
    have = [(c, hours(raw, first, n)) for c, raw in zip(coins, got) if raw]
    close, want = np.array([x[0] for _, x in have]).T, []
    for j, (c, x) in enumerate(have):
        h = reached(x) + first
        want += [(j, c, d, h[h // 24 == d]) for d in np.unique(h // 24)]

    def day(w):
        j, c, d, keep = w
        raw = get(f"{BASE}daily/aggTrades/{c}/{c}-aggTrades-{pd.Timestamp(d, unit='D'):%Y-%m-%d}.zip")
        return None if raw is None else by_hour(trades(raw, keep), close, first, j, c)
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(day, want))
    lost = [f"{c} {pd.Timestamp(d, unit='D'):%Y-%m-%d}" for (_, c, d, _), x in zip(want, rows) if x is None]
    p = save(out, k, [x for y in rows if y for x in y], close, [c for c, _ in have], first, lost)
    print(f"{m}: {len(have)} contracts, {len(want)} coin-days asked, {len(lost)} missing, {len(p)} pushes", flush=True)


def one_week(k, out):
    """Hyperliquid, the same week and the same trades as R1449's frozen program."""
    first, ix, close, rows = (r.s.FIRST + pd.Timedelta(days=7 * k)).value // 3_600_000_000_000, {}, np.full((168, 1000), np.nan), []
    for i in range(7):
        d = r.s.FIRST + pd.Timedelta(days=7 * k + i)
        if d > r.LAST[1]:
            break
        x = r.s.day_fills(r.s.get(r.s.BASE.format(f"{d:%Y-%m-%d}")))
        x = x[~x.maker & ~x.coin.isin(r.s.LEFT) & (x.t // 86400000 == d.value // 86_400_000_000_000)].sort_values("t", kind="stable")
        for c, y in x.groupby("coin"):
            j, h = ix.setdefault(c, len(ix)), (y.t // 3600000 - first).to_numpy()
            last = np.flatnonzero(np.r_[h[1:] != h[:-1], True])
            close[h[last], j] = y.px.to_numpy()[last]
            rows += by_hour(y, close, first, j, c)
    p = save(out, k, rows, close[:, :len(ix)], list(ix), first)
    print(f"week {k}: {len(ix)} coins, {len(p)} pushes", flush=True)


def word(d):
    half = len(d) // 2
    return "LOSES" if d.mean() <= 0 else "PAYS" if r.t(d) >= 2 and d.iloc[:half].mean() > 0 and d.iloc[half:].mean() > 0 else "UNDECIDED"


def gap(a, b):
    """Mean gain of a's orders less b's, bp, and its t when all the orders of one day count as one draw."""
    s = lambda x, sign: (sign * (x.gain - x.gain.mean()) / len(x)).groupby(x.out // 86400000).sum()      # noqa: E731
    e = s(a, 1).add(s(b, -1), fill_value=0)
    g = a.gain.mean() - b.gain.mean()
    return g, g / (e ** 2).sum() ** .5


def two(p, close, **how):
    """R1449's orders, those in company, those that were alone."""
    o = r.orders(p, close, cost=COST, **how)
    o = o.assign(hour=o["at"] // 3600000).merge(p[["hour", "coin", "side", "n", "others"]], on=["hour", "coin", "side"])
    return o, r.orders(p.assign(u800_3=p.ck, w800_3=p.cw), close, cost=COST, **how), o[o.n < OTHERS].reset_index(drop=True)


def tell(p, close, spans):
    say, keep = [], []
    o, c, a = two(p, close)
    for title, x in (("R1449's RULE", o), ("IN COMPANY", c), ("alone", a)):
        for name, lo, hi in spans:
            z, days = x[(x.out >= lo * 86400000) & (x.out < (hi + 1) * 86400000)].reset_index(drop=True), (lo, hi)
            d, taken = r.account(z, days)
            keep.append(d)
            say.append(r.line(f"{title}, {name}", d, z, taken).split(", months")[0])
            m = d.groupby(pd.to_datetime(d.index, unit="D").to_period("M")).sum()
            top = z.groupby("coin").gain.sum().nlargest(5).index
            for what, w, how in (("costs 12", z.assign(gain=z.gain + COST - 12), {}), ("costs 36", z.assign(gain=z.gain + COST - 36), {}), ("without its five best coins", z[~z.coin.isin(top)], {}), ("purchases", z[z.side == 1], {}), ("sales", z[z.side == -1], {}), ("10 lines of 200", z, {"line": 200., "most": 10})):
                e, _ = r.account(w.reset_index(drop=True), days, **how)
                say.append(f"      {what}: {len(w)} orders, mean {w.gain.mean():.0f} bp, euros a day {e.mean():+.2f}, t {r.t(e):.2f}, worst day {e.min():.0f}")
            y = pd.to_datetime(d.index, unit="D").year
            say.append("      by year, euros a day: " + ", ".join(f"{k} {v.mean():+.2f}" for k, v in d.groupby(y)) + f"; bp an order: " + ", ".join(f"{k} {v.mean():.0f} ({len(v)})" for k, v in z.gain.groupby(pd.to_datetime(z.out, unit="ms").dt.year)))
            say.append(f"      months above zero {(m > 0).mean():.2f}, worst month {m.min():.0f}; last 365 days {d.iloc[-365:].mean():+.2f}")
    (g, t), (h, u) = gap(c, a), gap(c, a[a.others < OTHERS])
    say.append(f"in company less alone: {g:+.0f} bp an order, t {t:.2f}; less those whose hour never had company ({(a.others < OTHERS).sum()} orders, {a.gain[a.others < OTHERS].mean():.0f} bp): {h:+.0f}, t {u:.2f}; the first of a crowd: {(a.others >= OTHERS).sum()} orders, {a.gain[a.others >= OTHERS].mean():.0f} bp")
    return say, keep, min(t, u) if t > 0 else max(t, u)


def holes(close):
    """Contract-months without a price between a contract's first and last month, and all contract-months."""
    has = close.notna().groupby(pd.to_datetime(close.index, unit="h").to_period("M")).any()
    alive = has.cummax() & has[::-1].cummax()[::-1]
    return int((alive & ~has).to_numpy().sum()), int(alive.to_numpy().sum())


def read(src):
    p, close = r.load(src)
    lost = sum(len(f.read_text().splitlines()) for f in Path(src).rglob("lost_*.txt"))
    asked = lost + p.assign(d=p.hour // 24).drop_duplicates(["coin", "d"]).shape[0]
    months = pd.to_datetime(sorted(set(close.index // 24)), unit="D").to_period("M").unique()
    gone, alive = holes(close)
    if list(months) != list(MONTHS) or lost > .02 * asked or gone > .02 * alive:
        raise SystemExit(f"not whole: {len(months)} months, {lost} coin-days missing of {asked}, {gone} contract-months of {alive}")
    say, (rule, company, _), t = tell(p, close, [("58 months", int(close.index[0] // 24), int(close.index[-1] // 24))])
    better = "BETTER" if t >= 2 else "WORSE" if t <= -2 else "NOT SHOWN"
    last = company.iloc[-365:].mean()
    sister = word(company) == "PAYS" and better == "BETTER" and last > 0
    return "\n".join([f"{close.shape[1]} contracts, {lost} coin-days missing of {asked}, {gone} contract-months of {alive}"] + say + [f"WORDS: the rule {word(rule)}; in company {word(company)}; company {better}; its last 365 days {last:+.2f}; {'A SISTER PAGE' if sister else 'NO SISTER PAGE'}"])


def beside(src):
    p, close = r.load(src)
    a, z, f = int(close.index[0] // 24), int(close.index[-1] // 24), int(r.FRESH.value // 86_400_000_000_000)
    return "\n".join(tell(p, close, [("year that chose R1449's rule", a, f - 1), ("82 days", f, z)])[0])


if __name__ == "__main__":
    how, at = sys.argv[1], sys.argv[2]
    one_month(int(at), sys.argv[3]) if how == "month" else one_week(int(at), sys.argv[3]) if how == "week" else print(read(at) if how == "read" else beside(at))
