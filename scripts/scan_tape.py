"""Every fill of Hyperliquid's own crypto contracts, week by week, on GitHub's machines (R1448, experiments/whole_tape_v1/PREREG.md).

usage: python scripts/scan_tape.py week K OUT         week K (0 to 44) from 2025-11-19: OUT/hours_K.parquet (each coin's hours) and OUT/who_K.parquet (each account's week by coin)
       python scripts/scan_tape.py tables IN OUT      every week's files in IN: the page's two tables, in OUT/read.txt
Source: Hydromancer's free copy (Hugging Face, CC BY 4.0), read from afar, nothing kept but sums. An account is a number made from a hash. No price is printed."""
import hashlib
import io
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

BASE = "https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir/resolve/main/fills_perp/hyperliquid/fills_perp_hyperliquid_{}.parquet"
FIRST, WEEKS, HALF = pd.Timestamp("2025-11-19"), 45, 23                         # Wednesdays; the last day is 2026-09-29; weeks 0 to 22 choose, 23 to 44 answer
LAST, LEFT = pd.Timestamp("2026-09-29"), ("CRO", "CSPR", "MNT", "ZIG", "USDT", "TREAD")          # names that another protocol of the lab keeps unread on Kraken
WANT = "coin price size side timestamp fee address crossed start_position is_liquidation twap_id builder".split()
FAR, HOLD, NEED = (100, 200, 300, 500, 800), (1, 4), 700.                       # bp from the last price of the hour before, hours held after the hour, dollars that must trade beyond a waiting order
WAYS = (("g", "waits", 12.), ("r", "waits, hedged", 22.), ("f", "follows", 25.), ("d", "follows, hedged", 35.))      # bp for all the legs
SMALL, MIDDLE = 2_000., 20_000.                                                 # largest position of the week, dollars


def get(url, tries=7):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            pass
        time.sleep(4 * 2 ** k)
    raise OSError(url)


def number(address):
    return int.from_bytes(hashlib.blake2b(address.encode(), digest_size=8).digest(), "little") >> 1


def day_fills(raw):
    """One day's fills as plain columns, in the order of the file: coin, t (ms), px, q (signed: bought above zero), fee, who, maker, start (signed position before), forced, twap, app."""
    f, out = pq.ParquetFile(io.BytesIO(raw) if isinstance(raw, bytes) else raw), []
    have = [c for c in WANT if c in f.schema_arrow.names]
    for g in range(f.num_row_groups):
        t = f.read_row_group(g, columns=have)
        real = lambda c: pc.cast(t[c], pa.float64()).to_numpy()                  # noqa: B023, E731
        ad = pc.dictionary_encode(t["address"]).combine_chunks()
        ad = ad if isinstance(ad, pa.DictionaryArray) else ad.chunk(0)
        ids = np.array([number(a) for a in ad.dictionary.to_pylist()], dtype=np.int64)
        side = np.char.lower(np.asarray(t["side"].to_pylist(), dtype=str))
        out.append(pd.DataFrame({"coin": pd.Categorical(t["coin"].to_pandas()), "t": pc.cast(t["timestamp"], pa.int64()).to_numpy(), "px": real("price"), "q": real("size") * np.where(np.char.startswith(side, "b"), 1., -1.),
                                 "fee": real("fee"), "who": ids[ad.indices.to_numpy(zero_copy_only=False)], "maker": ~t["crossed"].to_numpy(zero_copy_only=False).astype(bool), "start": real("start_position"),
                                 "forced": pc.fill_null(t["is_liquidation"], False).to_numpy(zero_copy_only=False).astype(bool), "twap": pc.is_valid(t["twap_id"]).to_numpy(zero_copy_only=False), "app": pc.is_valid(t["builder"]).to_numpy(zero_copy_only=False)}))
    x = pd.concat(out, ignore_index=True)
    x["coin"] = x.coin.astype(str)
    return x.sort_values("t", kind="stable", ignore_index=True)


def far_dollars(x, close, first, ix):
    """One day of takers' trades against the price at which each hour opened. close: hours by coins, last trade of each hour, filled here for the day; ix: coin to column.
    Returns one line a coin and hour: last price, dollars traded, and for each distance the dollars that takers sold under a purchase left there (b…) or bought above a sale (s…), and the first price at which they did (pb…, ps…)."""
    y = x[~x.maker]
    j, h, px, q = y.coin.map(ix).to_numpy(), (y.t // 3600000 - first).to_numpy(), y.px.to_numpy(), y.q.to_numpy()
    close[h, j] = px                                                             # trades are in order: the last one of the hour stays
    old = np.where(h > 0, close[np.maximum(h - 1, 0), j], np.nan)                # the last trade of the hour before; none in that hour, no order
    out = {"hour": h + first, "coin": y.coin.to_numpy(), "usd": np.abs(px * q)}
    with np.errstate(invalid="ignore"):
        for a in FAR:
            for key, there in (("b", (q < 0) & (px < old * (1 - a / 1e4))), ("s", (q > 0) & (px > old * (1 + a / 1e4)))):
                out[f"{key}{a}"], out[f"p{key}{a}"] = np.where(there, out["usd"], 0.), np.where(there, px, np.nan)
    o = pd.DataFrame(out).groupby(["hour", "coin"], sort=True).agg({"usd": "sum"} | {f"{k}{a}": "sum" for k in "bs" for a in FAR} | {f"p{k}{a}": "first" for k in "bs" for a in FAR}).reset_index()
    o["close"] = close[(o.hour - first).to_numpy(), o.coin.map(ix).to_numpy()]
    return o


def accounts(x):
    """Each account's day on each coin: position before and after, cash, fees, how it traded."""
    usd = x.px * x.q.abs()
    after = (x.start + x.q).abs() * x.px
    close = x[~x.maker].groupby("coin").px.last()
    x = x.assign(usd=usd, mk=np.where(x.maker, usd, 0.), cash=-x.q * x.px - x.fee, big=np.maximum(after, x.start.abs() * x.px), f=np.where(x.forced, usd, 0.), tw=np.where(x.twap, usd, 0.), ap=np.where(x.app, usd, 0.), hour=x.t // 3600000)
    g = x.groupby(["who", "coin"], sort=False)
    a = g.agg(start=("start", "first"), q=("q", "sum"), cash=("cash", "sum"), usd=("usd", "sum"), mk=("mk", "sum"), big=("big", "max"), n=("q", "size"), hours=("hour", "nunique"), forced=("f", "sum"), twap=("tw", "sum"), app=("ap", "sum")).reset_index()
    p = a.coin.map(close).to_numpy()
    a["night"], a["same"] = ((a.start + a.q) * p).abs(), a.cash + a.q * p         # position kept at midnight; the day's trades valued at the day's last price
    return a


def one_week(k, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    hours, who, ix = [], [], {}
    first = (FIRST + pd.Timedelta(days=7 * k)).value // 3_600_000_000_000
    close, opens = np.full((168, 1000), np.nan), {}
    for i in range(7):
        d = FIRST + pd.Timedelta(days=7 * k + i)
        if d > LAST:
            break
        x = day_fills(get(BASE.format(f"{d:%Y-%m-%d}")))
        assert len(x) > 100_000 and abs(x.q.sum()) / x.q.abs().sum() < .01, (d, len(x))        # both sides are there: they cancel
        x = x[~x.coin.isin(LEFT) & (x.t // 86400000 == d.value // 86_400_000_000_000)]
        for c in x.coin.unique():
            ix.setdefault(c, len(ix))
        for c, v in x.groupby("coin").px.first().items():
            opens.setdefault(c, v)
        hours.append(far_dollars(x, close, first, ix))
        who.append(accounts(x))
        print(f"{d:%Y-%m-%d}: {len(x)} fills, {x.who.nunique()} accounts, {x.coin.nunique()} coins", flush=True)
    h = pd.concat(hours, ignore_index=True)
    h.to_parquet(out / f"hours_{k:02d}.parquet", compression="zstd")
    g = pd.concat(who, ignore_index=True).groupby(["who", "coin"], sort=False)
    w = g.agg(start=("start", "first"), q=("q", "sum"), cash=("cash", "sum"), usd=("usd", "sum"), mk=("mk", "sum"), big=("big", "max"), n=("n", "sum"), days=("n", "size"), hours=("hours", "sum"), forced=("forced", "sum"), twap=("twap", "sum"), app=("app", "sum"), night=("night", "sum"), same=("same", "sum")).reset_index()
    w["end"] = w.start + w.q
    w["pnl"] = w.cash + w.end * w.coin.map(h.groupby("coin").close.last()) - w.start * w.coin.map(opens)      # the week of that coin from its first to its last price, fees paid, funding left out
    w.drop(columns=["q", "cash"]).to_parquet(out / f"who_{k:02d}.parquet", compression="zstd")
    pd.Series(opens, name="first").rename_axis("coin").reset_index().to_parquet(out / f"opens_{k:02d}.parquet")


# ---- the tables
def waiting(b):
    """Table A. Every hour, on every coin, a level on each side at each distance from the last price of the hour before.
    Whoever waits there has an order for that hour, served when NEED dollars of real trades went beyond it. Whoever follows trades with the push, at the first price beyond. Both leave at the last price z hours after that hour's end.
    Returns one line a level crossed: hour, coin, side (1: the price fell to a purchase), distance, group (dollars of the seven days before: 0 most, 2 least), served, and gains before costs in bp: waiting (g), following (f), and each less Bitcoin's move from the end of that hour (r, d)."""
    t0, names = int(b.hour.min()), sorted(b.coin.unique())
    ix, H = {c: i for i, c in enumerate(names)}, int(b.hour.max() - t0 + 1)
    j, h = b.coin.map(ix).to_numpy(), (b.hour - t0).to_numpy()
    close, usd = np.full((H, len(names)), np.nan), np.zeros((H, len(names)))
    close[h, j], usd[h, j] = b.close, b.usd
    shut = pd.DataFrame(close).ffill(limit=6).to_numpy()
    past = pd.DataFrame(usd).rolling(168, min_periods=168).sum().shift().to_numpy()
    rank = pd.DataFrame(np.where(past > 0, past, np.nan)).rank(axis=1, ascending=False).to_numpy()
    group = np.select([rank <= 10, rank <= 60, rank > 60], [0, 1, 2], -1)
    opening = np.vstack([np.full(len(names), np.nan), close[:-1]])
    btc, out = ix["BTC"], []
    for side, key in ((1, "b"), (-1, "s")):
        for a in FAR:
            m, p = np.zeros((H, len(names))), np.full((H, len(names)), np.nan)
            m[h, j], p[h, j] = b[f"{key}{a}"], b[f"p{key}{a}"]
            hh, jj = np.nonzero((m > 0) & (group >= 0) & ~np.isnan(opening))
            line = {"hour": hh + t0, "coin": jj, "side": side, "far": a, "group": group[hh, jj], "served": m[hh, jj] >= NEED}
            for z in HOLD:
                e, live = np.minimum(hh + z, H - 1), hh + z < H
                gain = side * 1e4 * (shut[e, jj] / (opening[hh, jj] * (1 - side * a / 1e4)) - 1)
                push, move = -side * 1e4 * (shut[e, jj] / p[hh, jj] - 1), side * 1e4 * (shut[e, btc] / shut[hh, btc] - 1)      # the hedge is taken at the end of the hour: the order may have been served at any moment of it
                for col, v in (("g", gain), ("r", gain - move), ("f", push), ("d", push + move)):
                    line[f"{col}{z}"] = np.where(live, v, np.nan)
            out.append(pd.DataFrame(line))
    return pd.concat(out, ignore_index=True)


def by_day(x, col):
    """Mean of a cell: orders of one hour make one value, hours of one day another; the error comes from the days."""
    y = x.dropna(subset=[col])
    d = y.groupby(["day", "hour"])[col].mean().groupby("day").mean()
    return (d.mean(), d.mean() / d.std() * len(d) ** .5 if len(d) > 2 and d.std() > 0 else np.nan, len(d), len(y))


def euros(x, col, z, cost):
    """Euros a day on 2,000: lines of 200, at most ten open at once, each held up to z + 1 hours; when more orders are served in an hour, the mean of them all."""
    k = x.dropna(subset=[col]).groupby("hour")[col].agg(["mean", "size"])
    s = np.minimum(k["size"], 10 / (z + 1)) * 200 * (k["mean"] - cost) / 1e4
    return s.groupby(k.index // 24).sum()


def table_a(o):
    """The rule of the page: a cell chosen on the first half (t 3 or more after costs) is read on the second (t 2 or more)."""
    o = o.assign(day=o.hour // 24)
    end, off = (FIRST + pd.Timedelta(days=7 * HALF)).value // 86_400_000_000_000, (o.day + 4) % 7       # 1 January 1970 was a Thursday: 0 is Sunday
    first, second = o.day < end, o.day >= end
    rows = []
    for when, mask in (("all", o.day > 0), ("week-end", off.isin([0, 6]))):
        for g in (0, 1, 2):
            for a in FAR:
                c = o[mask & (o.group == g) & (o.far == a)]
                for z in HOLD:
                    for col, how, cost in WAYS:
                        col, k = f"{col}{z}", c if how.startswith("follows") else c[c.served]
                        u, v = k[first.reindex(k.index)], k[second.reindex(k.index)]
                        rows.append((when, g, a, z, how, cost, *by_day(u, col), *by_day(v, col), euros(u, col, z, cost).sum() / (7 * HALF), euros(v, col, z, cost).sum() / (7 * (WEEKS - HALF)), euros(v, col, z, cost).min(), euros(v, col, z, cost).sort_values().iloc[:-5].sum() / (7 * (WEEKS - HALF))))
    t = pd.DataFrame(rows, columns="when group far hold how cost m1 t1 days1 n1 m2 t2 days2 n2 eur1 eur2 worst2 less5".split())
    t["t1net"], t["t2net"] = t.t1 * (t.m1 - t.cost) / t.m1, t.t2 * (t.m2 - t.cost) / t.m2
    t["chosen"] = (t.t1net >= 3) & (t.m1 > t.cost) & (t.days1 >= 20)
    t["held"] = t.chosen & (t.t2net >= 2) & (t.m2 > t.cost)
    return t


def whole(who, prices):
    """Adds the weeks in which an account kept a position without trading that coin. who: one line an account, coin and week; prices: first and last price of each coin's week."""
    w = who.sort_values(["who", "coin", "week"], ignore_index=True)
    same = (w.who.shift(-1) == w.who) & (w.coin.shift(-1) == w.coin)
    until = np.where(same, w.week.shift(-1), WEEKS).astype(int)
    held = w[(w.end * 1.0).abs() > 0].assign(until=until[(w.end * 1.0).abs() > 0])
    add = []
    for d in range(1, WEEKS):
        z = held[held.week + d < held.until]
        if z.empty:
            break
        add.append(pd.DataFrame({"who": z.who, "coin": z.coin, "week": z.week + d, "pos": z.end}))
    if add:
        a = pd.concat(add, ignore_index=True).merge(prices, on=["coin", "week"])
        a["pnl"], a["big"] = a.pos * (a["last"] - a["first"]), a.pos.abs() * a["last"]
        a = a[a.big >= 1]
        w = pd.concat([w, a[["who", "coin", "week", "pnl", "big"]]], ignore_index=True)
    return w


def styles(first):
    """How each account traded in the first half: patient or not, how long it holds, how large. first: one line an account and week."""
    s = first.groupby("who").agg(usd=("usd", "sum"), mk=("mk", "sum"), night=("night", "sum"), days=("days", "sum"), big=("big", "mean"), weeks=("usd", lambda v: (v > 0).sum()), pnl=("pnl", "sum"), sd=("pnl", "std"), mean=("pnl", "mean"), n=("pnl", "size"))
    s = s[(s.weeks >= 4) & (s.usd >= 1000)]
    m, k = s.mk / s.usd, s.night / s.usd
    s["wait"] = np.select([m < .2, m < .8], ["takes", "both"], "waits")
    s["keep"] = np.select([k < .05, k < .5], ["same day", "some days"], "long")
    s["size"] = np.select([s.big < SMALL, s.big < MIDDLE], ["small", "middle"], "large")
    with np.errstate(all="ignore"):
        s["t"] = s["mean"] / s.sd * s.n ** .5
    s["past"] = np.select([s.t >= 2, s.pnl > 0], ["t 2 or more", "above zero"], "below zero")
    return s


def table_b(second, s):
    """What each way of trading, chosen on the first half, made in the second: euros a week for 1,000 dollars of the account's usual largest position, the middle account, the share above zero."""
    x = second.merge(s[["big"]].rename(columns={"big": "usual"}), left_on="who", right_index=True)
    x["raw"] = 1000 * x.pnl / np.maximum(x.usual, 100)
    x["r"] = x.raw.clip(-1000, 1000)
    total, rows, weeks = x.groupby("who").pnl.sum().reindex(s.index, fill_value=0.), [], WEEKS - HALF      # an account that stopped stays in, at zero
    for by in (["size"], ["size", "past"], ["size", "wait"], ["size", "wait", "keep"], ["size", "wait", "keep", "past"]):
        for key, c in s.groupby(by):
            if len(c) < 50:
                continue
            y = x[x.who.isin(c.index)]
            w = y.groupby("week").r.sum().reindex(range(HALF, WEEKS), fill_value=0.) / len(c)
            p = total[c.index]
            rows.append((", ".join(key), len(by), len(p), w.mean(), w.mean() / w.std() * weeks ** .5, y.raw.sum() / len(c) / weeks, (p > 0).mean(), p.sum() / 1e6))
    return pd.DataFrame(rows, columns="way depth accounts week t uncut above millions".split())


def tables(src, out):
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    load = lambda name: pd.concat([pd.read_parquet(p).assign(week=int(p.stem[-2:])) for p in sorted(src.rglob(f"{name}_*.parquet"))], ignore_index=True)      # noqa: E731
    h, opens = load("hours"), load("opens")
    assert sorted(h.week.unique()) == list(range(WEEKS)), "a week is missing"
    a = table_a(waiting(h))
    a.to_csv(out / "orders.csv", index=False, float_format="%.3f", lineterminator="\n")
    say = [f"A. A level one hour away from the price, to wait there or to follow the push, {h.coin.nunique()} coins; bp before costs. group 0: ten most traded, 1: next fifty, 2: the rest; eur: a day on 2,000", a[a.chosen | a.held].round(2).to_string(index=False), f"WORD A: {'HELD' if a.held.any() else 'NONE'} ({len(a)} cells, {int(a.chosen.sum())} chosen, {int(a.held.sum())} held)", ""]
    prices = h.groupby(["coin", "week"]).close.last().rename("last").reset_index().merge(opens, on=["coin", "week"])
    who = load("who")
    acc = whole(who, prices).groupby(["who", "week"]).agg(pnl=("pnl", "sum"), usd=("usd", "sum"), mk=("mk", "sum"), night=("night", "sum"), days=("days", "max"), big=("big", "sum")).reset_index()
    s = styles(acc[acc.week < HALF])
    r = table_b(acc[acc.week >= HALF], s)
    r.to_csv(out / "ways.csv", index=False, float_format="%.4f", lineterminator="\n")
    good = r[(r.depth >= 2) & (r.t >= 3.5) & (r.above > .5) & r.way.str.startswith("small")]
    say += [f"B. {len(s)} accounts with four weeks or more in the first half, of {acc.who.nunique()}; all accounts, second half: {acc[acc.week >= HALF].pnl.sum() / 1e6:.1f} M$, fees paid, funding left out", r[r.depth <= 3].round(3).to_string(index=False),
            f"WORD B: {'A WAY' if len(good) else 'NO WAY'} ({int(((r.depth >= 2) & r.way.str.startswith('small')).sum())} ways of small accounts asked)", good.round(3).to_string(index=False)]
    (out / "read.txt").write_text("\n".join(say) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "week":
        one_week(int(sys.argv[2]), sys.argv[3])
    else:
        tables(sys.argv[2], sys.argv[3])
