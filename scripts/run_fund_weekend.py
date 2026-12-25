"""R1407 (M633), `experiments/fund_weekend_v1/PREREG.md`: a contract that drifted from its own recipe over the week-end, traded against on Sunday 16:00 New York and closed at midnight.
Part A: funds that are two or three times a contract listed beside them, on MEXC (the recipe is a multiplication). Part B: trade.xyz's cousins, recipe fitted on candles to 29 September, on week-ends of 2 October to 6 November.

usage: python scripts/run_fund_weekend.py seen | fetch | read"""
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_two_clocks as r  # noqa: E402  (its reader of the exchange and its error by weeks, frozen)

ROOT = Path(__file__).resolve().parent.parent
LANE, DATA = ROOT / "experiments/fund_weekend_v1", ROOT / "data/fund_weekend"
CASH = 1.21
# Part A. Fund: (underlying, multiple). Cost of a side in bp for 1,000 dollars, taker fee included, the dearer of two books of 2026-12-25 (New York shut).
EXACT = {"MUU": ("MU", 2), "MSTU": ("MSTR", 2), "SNXX": ("SNDK", 2), "GGLL": ("GOOGL", 2), "INTW": ("INTC", 2), "RAM": ("DRAM", 2), "KORU": ("EWY", 3), "SOXL": ("SOXX", 3), "SOXS": ("SOXX", -3), "TQQQ": ("QQQ", 3), "SQQQ": ("QQQ", -3)}
SIDE_A = json.loads((LANE / "costs.json").read_text()) if (LANE / "costs.json").exists() else {}
FRIDAYS_A = pd.date_range("2026-06-12", "2026-11-06", freq="W-FRI", tz="America/New_York")
SYMBOL = {n: n + "STOCK_USDT" for n in ("MU", "MSTR", "SNDK", "GOOGL", "INTC", "QQQ")}
# Part B. Contract: recipe. Cost of a side for 1,000 dollars, 0.9 of fee included, Sundays of November and December.
COUSINS = {"SOXL": ["SMH"], "KORU": ["EWY"], "DRAM": ["MU", "SKHY", "SNDK"], "SKHY": ["MU"], "SNDK": ["WDC"], "NVDA": ["SMH"], "COIN": ["HOOD"], "SMH": ["NVDA", "TSM", "AVGO", "AMD", "ASML", "MU", "INTC", "QCOM", "AMAT", "MRVL"]}
SIDE_B = {"SOXL": 1.7, "SMH": 6.3, "KORU": 2.5, "EWY": 1.6, "DRAM": 1.5, "MU": 1.3, "SKHY": 1.4, "SNDK": 1.4, "WDC": 3.6, "NVDA": 1.3, "COIN": 2.1, "HOOD": 2.1, "TSM": 3.0, "AVGO": 3.0, "AMD": 1.7, "ASML": 3.0, "INTC": 1.7, "QCOM": 3.0, "AMAT": 3.0, "MRVL": 3.0}
FRIDAYS_B = pd.date_range("2026-10-02", "2026-11-06", freq="W-FRI", tz="America/New_York")
WAIT = "6h"                                                                   # an exit waits this long for a trade; a case still open then is counted
GAP_B, SMALL = 10.0, 60                                                       # bp of all legs that open a trade in part B; weekday candles a recipe needs


def clock(friday):
    """Friday 20:00 (the last price of the week), Sunday 16:00 (entry) and midnight (exit), New York time, in UTC."""
    return [(friday.normalize() + pd.DateOffset(days=d, hours=h)).tz_convert("UTC") for d, h in ((0, 20), (2, 16), (3, 0))]


def multiple(k, times, friday):
    """The fund's multiple of the share as seen from Friday 20:00. It is reset at the 16:00 close: after a share's move a since then, L(1 + a) / (1 + L a)."""
    close = (friday.normalize() + pd.DateOffset(hours=16)).tz_convert("UTC")
    a = before(k, clock(friday)[0]) / before(k, close) - 1
    return times * (1 + a) / (1 + times * a)


def before(k, at, wait="1h"):
    """Last trade before the instant: close of the last candle with volume that ended by then, one hour old at most."""
    x = k[(k.end <= at) & (k.end > at - pd.Timedelta(wait))]
    return x.close.iloc[-1] if len(x) else np.nan


def after(k, at, wait="1h"):
    """First price after the instant that a trade gave: close of the first candle with volume that starts at it or later, one hour at most."""
    x = k[(k.start >= at) & (k.start < at + pd.Timedelta(wait))]
    return x.close.iloc[0] if len(x) else np.nan


def one(book, name, weights, friday, side, least, reset=False):
    """One week-end of one set. `weights`: dollars of each contract of the recipe for one dollar of `name`. Gains in bp of all legs. None when a price is missing before the trade; no gain when only the exit is."""
    ref, enter, leave = clock(friday)
    if reset:
        weights = pd.Series({u: multiple(book[u], w, friday) for u, w in weights.items()})
    legs = pd.concat([pd.Series({name: 1.0}), -weights])
    p0, p1, p2, p3 = (np.array([f(book[c], at) for c in legs.index]) for f, at in ((before, ref), (before, enter), (after, enter), (lambda k, t: after(k, t, WAIT), leave)))
    if not np.isfinite(np.concatenate([p0, p1, p2, weights.to_numpy()])).all():
        return None
    size, w = legs.abs().sum(), legs.to_numpy()
    gap, back = 1e4 * w @ (p1 / p0 - 1) / size, 1e4 * w @ (p3 / p2 - 1) / size
    cost = float(sum(abs(legs[c]) * 2 * side[c] for c in legs.index) / size)
    return {"day": enter.tz_convert("America/New_York").tz_localize(None).normalize(), "set": name, "gap": gap, "gross": -np.sign(gap) * back, "cost": cost, "trade": abs(gap) >= (2 * cost if least is None else least)}


def table(book, sets, fridays, side, least, reset=False):
    x = [one(book, n, w, f, side, least, reset) for n, w in sets.items() if n in book and set(w.index) <= set(book) for f in fridays]
    b = pd.DataFrame([i for i in x if i], columns=["day", "set", "gap", "gross", "cost", "trade"])
    b["net"], b["net2"] = b.gross - b.cost, b.gross - 2 * b.cost
    return b


def recipes(close):
    """Part B: least squares without a constant, on the weekday moves of four-hour candles to 29 September."""
    d = np.log(close).diff()
    d, out = d[d.index.dayofweek < 5], {}
    for n, cs in COUSINS.items():
        x = d[[n] + cs].dropna()
        if len(x) >= SMALL:
            out[n] = pd.Series(np.linalg.lstsq(x[cs].to_numpy(), x[n].to_numpy(), rcond=None)[0], cs)
    return out


def weekends(b, col):
    """Each week-end's average over its trades."""
    return b[b.trade].groupby("day")[col].mean()


def word(b):
    """PAYS: above zero after costs at one chance in twenty, and above zero at twice the costs. RETURNS: above zero before costs only. ABSENT: under zero after costs, at the same bar. UNDECIDED otherwise."""
    g, n = r.tweek(weekends(b, "gross"))
    t, _ = r.tweek(weekends(b, "net"))
    bar = student.ppf(.95, max(n - 1, 1))
    if t >= bar and weekends(b, "net2").mean() > 0:
        return "PAYS"
    if t <= -bar:
        return "ABSENT"
    return "RETURNS" if g >= bar else "UNDECIDED"


def report(b, title, weeks):
    lost, b = int((b.trade & b.gross.isna()).sum()), b.dropna()
    if not b.trade.any():
        return [f"{title}: no trade"]
    t, x = b[b.trade], weekends(b, "net")
    share = t.gross / t.gap.abs()
    out = [f"{title}: {word(b) if len(x) > 2 else 'UNDECIDED'}; {len(t)} trades in {len(x)} of {weeks} week-ends, {lost} left without an exit; distance {t.gap.abs().mean():.1f}, cost {t.cost.mean():.1f} bp of all legs; share given back {t.gross.sum() / t.gap.abs().sum():+.2f} (middle trade {share.median():+.2f})",
           r.line_of("  before costs, a week-end", weekends(b, "gross")), r.line_of("  after costs (decides)", x), r.line_of("  after twice the costs", weekends(b, "net2"))]
    if len(x) > 5:
        out.append(r.line_of("  without the best week-end", x.drop(x.idxmax())))
    y = t.groupby("day").net.sum().sum() / (7 * weeks)
    out.append(f"  one dollar of legs in every trade, a calendar day: {y:+.2f} bp of the capital, {.2 * y:+.2f} euro on 2,000 (cash {CASH} and 0.24); most legs at once {t.groupby('day').size().max()} times the capital")
    s = b.gap.abs() > 0
    out.append(f"  every week-end, traded or not: slope of what follows on the distance {-np.polyfit(b.gap[s], (-np.sign(b.gap) * b.gross)[s], 1)[0]:+.2f} given back")
    return out + [f"    {n:5s} {len(z):2d} trades, before costs {z.gross.mean():+6.1f}, after {z.net.mean():+6.1f}" for n, z in t.groupby("set")]


def candles(k, hours):
    k = k[k.v > 0]
    start = pd.to_datetime(k.t, unit="ms", utc=True)
    return pd.DataFrame({"start": start, "end": start + pd.Timedelta(hours=hours), "open": k.o, "close": k.c}).sort_values("start")


def xyz(coins, start, end):
    """Hourly candles of trade.xyz."""
    out = {}
    for c in coins:
        k = r.ask({"type": "candleSnapshot", "req": {"coin": f"xyz:{c}", "interval": "1h", "startTime": int(start.timestamp() * 1000), "endTime": int(end.timestamp() * 1000) - 1}})
        out[c] = pd.DataFrame([{"t": x["t"], "o": float(x["o"]), "c": float(x["c"]), "v": float(x["v"])} for x in k])
    return out


def opened(k):
    """Two rows a candle: its first trade, seen as a price that starts and ends with the hour, and its last."""
    a = candles(k, 1)
    first = a.assign(close=a.open, end=a.start + pd.Timedelta("1s"))
    return pd.concat([first, a.assign(start=a.end - pd.Timedelta("1s"))]).sort_values("end").reset_index(drop=True)


def mexc(name, a, b):
    """Five-minute candles. An answer that is not a success is asked again, then stops the run: no case may vanish in silence."""
    for wait in (1, 3, 9, 20):
        try:
            got = requests.get(f"https://contract.mexc.com/api/v1/contract/kline/{SYMBOL.get(name, name + '_USDT')}", params={"interval": "Min5", "start": int(a.timestamp()), "end": int(b.timestamp()) - 1}, timeout=30).json()
            if got.get("success"):
                break
        except (requests.RequestException, ValueError):
            pass
        time.sleep(wait)
    else:
        sys.exit(f"MEXC did not answer for {name} at {a}")
    k = got.get("data") or {}
    return pd.DataFrame({"t": np.array(k.get("time", []), dtype="int64") * 1000, "o": k.get("open", []), "c": k.get("close", []), "v": k.get("vol", [])})


def fetch():
    DATA.mkdir(parents=True, exist_ok=True)
    names = sorted({*EXACT, *(u for u, _ in EXACT.values())})
    hour = pd.Timedelta("1h")
    jobs = [(n, *w) for n in names for f in FRIDAYS_A for r0, e, x in [clock(f)] for w in ((r0 - 5 * hour, r0), (e - hour, e + hour), (x, x + pd.Timedelta(WAIT)))]
    with ThreadPoolExecutor(4) as pool:
        got = list(pool.map(lambda j: mexc(*j).assign(coin=j[0]), jobs))
    k = pd.concat(got).drop_duplicates(["coin", "t"])
    k.to_csv(DATA / "mexc_5m.csv", index=False, lineterminator="\n")
    d = pd.to_datetime(k.t, unit="ms").dt.to_period("W-MON")
    print("contracts with candles, by week-end:", k.groupby(d.astype(str)).coin.nunique().to_dict())
    coins = sorted({*COUSINS, *(c for cs in COUSINS.values() for c in cs)})
    for c, k in xyz(coins, clock(FRIDAYS_B[0])[0] - pd.Timedelta("2h"), clock(FRIDAYS_B[-1])[2] + pd.Timedelta(WAIT)).items():
        k.to_csv(DATA / f"xyz_{c}.csv", index=False, lineterminator="\n")


def known():
    """Four-hour closes of trade.xyz to 29 September (already read)."""
    a = pd.read_parquet(ROOT / "data/xyz_4h/seen.parquet")
    a = a[a.v.astype(float) > 0]
    return a.assign(t=pd.to_datetime(a.t, unit="ms", utc=True)).pivot_table(index="t", columns="coin", values="c").astype(float)


def seen():
    """The rule of part B on the week-ends of the pilot, at the four-hour candles' prices: its size, its noise, its supply. Weights of the whole window, so too kind."""
    a = pd.read_parquet(ROOT / "data/xyz_4h/seen.parquet")
    book = {c: opened4(k) for c, k in a.groupby("coin")}
    b = table(book, recipes(known()), pd.date_range("2026-05-01", "2026-09-25", freq="W-FRI", tz="America/New_York"), SIDE_B, GAP_B)
    print("\n".join(report(b, "trade.xyz, pilot week-ends", 22)))
    x = weekends(b, "net")
    for share in (1, .5, 0):
        t = share * x.mean() / (x.std(ddof=1) / 6 ** .5)
        print(f"six new week-ends, {share:.1f} of the seen gain: expected t {t:.2f}, chance to pass {1 - student.cdf(student.ppf(.95, 5) - t, 5):.0%}")


def opened4(k):
    k = pd.DataFrame({"t": k.t.astype("int64"), "o": k.o.astype(float), "c": k.c.astype(float), "v": k.v.astype(float)}).query("v > 0")
    s = pd.to_datetime(k.t, unit="ms", utc=True)
    first = pd.DataFrame({"start": s, "end": s + pd.Timedelta("1s"), "close": k.o})
    last = pd.DataFrame({"start": s + pd.Timedelta("4h") - pd.Timedelta("1s"), "end": s + pd.Timedelta("4h"), "close": k.c})
    return pd.concat([first, last]).sort_values("end").reset_index(drop=True)


def load():
    a = pd.read_csv(DATA / "mexc_5m.csv")
    book_a = {c: candles(k, 1 / 12) for c, k in a.groupby("coin")}
    book_b = {f.stem[4:]: opened(pd.read_csv(f)) for f in sorted(DATA.glob("xyz_*.csv"))}
    return book_a, book_b


def read():
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")
    if (LANE / "results/read.txt").exists():
        sys.exit("already read")
    a, b = load()
    y = table(b, recipes(known()), FRIDAYS_B, SIDE_B, GAP_B)
    exact = {f: pd.Series({u: float(m)}) for f, (u, m) in EXACT.items()}
    x = table(a, exact, FRIDAYS_A, SIDE_A, None, True)
    out = report(x, "A. funds against their multiple, MEXC, 12 June to 6 November", len(FRIDAYS_A)) + ["", *report(y, "B. (description, no word that counts) cousins, trade.xyz, 2 October to 6 November", len(FRIDAYS_B)), f"  B's next step: {'forward page on recorded books' if weekends(y, 'net').mean() > 0 else 'left to R530'}"]
    (LANE / "results/read.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    {"seen": seen, "fetch": fetch, "read": read}.get(" ".join(sys.argv[1:]), lambda: print(__doc__))()
