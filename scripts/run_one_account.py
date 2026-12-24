"""R598: two perpetual contracts on the same thing, held against each other in one margin account: does the gap written in the two payment formulas reach the holder?
Protocol: experiments/one_account_v1/PREREG.md. Data: Hyperliquid's public info interface, 4-hour candles and hourly payments.

usage: python scripts/run_one_account.py design    sizes without sign: how far the two prices part, how much the payments move, power
       python scripts/run_one_account.py look 1    once, after the freeze: gold, 2026-01-05 to 2026-09-30
       python scripts/run_one_account.py look 2    once, from 2027-01-20: gold, 2026-10-01 to 2027-01-20 alone, then with the months of look 1
       python scripts/run_one_account.py look 3    once, from 2027-04-05: six shares, 2026-11-21 to 2027-04-05
       python scripts/run_one_account.py fetch     the inputs of look 1"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

LANE, DATA = ROOT / "experiments/one_account_v1", ROOT / "data/one_account"
CASH = 1.21                                                  # bp a day, 13-week bill of 2026-12-18
# sold contract, bought contract, dollars of each leg per dollar of capital, bp to cross both books once (fees and depth), maintenance margin of the two legs
GOLD = ("PAXG", "xyz_GOLD", 2.0, 17.5, 0.05 + 0.02)
SHARES = [(f"xyz_{c}", f"io_{c}", 4 / 6, 10.0, m) for c, m in
          (("AAPL", 1 / 40 + 1 / 50), ("DRAM", 1 / 40 + 1 / 50), ("GOOGL", 1 / 40 + 1 / 50), ("MU", 1 / 20 + 1 / 30), ("NVDA", 1 / 20 + 1 / 50), ("SKHX", 1 / 20 + 1 / 30))]
LOOKS = {1: ("2026-01-05", "2026-10-01", "2026-12-24"), 2: ("2026-10-01", "2027-01-20", "2027-01-20"), 3: ("2026-11-21", "2027-04-05", "2027-04-05")}
DAY = pd.Timedelta(days=1)


def load(name, data=DATA):
    """Payments by hour (paid by the buyer to the seller, share of the amount) and candles by closing time."""
    f = pd.read_parquet(data / f"funding/{name}.parquet")
    f.index = pd.to_datetime(f.time, unit="ms").dt.round("h")
    k = pd.read_parquet(data / f"candles_4h/{name}.parquet").astype(float)
    k.index = pd.to_datetime(k.open_ms, unit="ms") + pd.Timedelta(hours=4)
    return f.fundingRate.astype(float)[~f.index.duplicated()].sort_index(), k[~k.index.duplicated()].sort_index()


def hold(sold, bought, start, end):
    """One dollar of `sold` against one dollar of `bought`, from the first close both have at `start` or after it to the last one by `end`, numbers of contracts fixed.
    One row a candle: gain on prices since the start, the same at the worst instant (sold at its high, bought at its low), payments received and paid since the start."""
    (fs, ks), (fb, kb) = sold, bought
    t = ks.index.intersection(kb.index)
    t = t[(t >= pd.Timestamp(start)) & (t <= pd.Timestamp(end))]
    s, b = ks.loc[t], kb.loc[t]
    s0, b0 = s.close.iloc[0], b.close.iloc[0]
    out = pd.DataFrame({"price": b.close / b0 - s.close / s0, "worst": b.low / b0 - s.high / s0, "grown": s.high / s0}, index=t)
    for key, f, k, p0 in (("got", fs, s, s0), ("gave", fb, b, b0)):
        f = f[(f.index > t[0]) & (f.index <= t[-1])]
        amount = k.close.reindex(f.index, method="ffill").to_numpy() / p0          # size of the leg when the payment falls
        out[key] = (f * amount).groupby(t[np.searchsorted(t, f.index)]).sum().reindex(t).fillna(0).cumsum()
    out["ratio"] = np.log(s.close / b.close)
    out.iloc[0, out.columns.get_loc("worst")] = 0.0
    return out


def by_day(h):
    """Payments received less paid, by day of the calendar; the one of midnight belongs to the day it ends."""
    x = h.got - h.gave
    return x.set_axis(x.index - pd.Timedelta(seconds=1)).resample("D").last().ffill().diff().dropna()


def newey(x, lags):
    x = np.asarray(x, float) - np.mean(x)
    n = len(x)
    v = x @ x / n + 2 * sum((1 - k / (lags + 1)) * (x[k:] @ x[:-k]) / n for k in range(1, min(lags, n - 1) + 1))
    return np.sqrt(max(v, 0) / n)


def read(pairs, load_=load, start=None, end=None):
    """The book: every pair's row and the whole, bp of capital."""
    rows, paths, gaps, apart = [], [], 0.0, []
    for sold, bought, size, cross, keep in pairs:
        h = hold(load_(sold), load_(bought), start, end)
        days = (h.index[-1] - h.index[0]) / DAY
        daily = by_day(h)
        here = size * (h.worst + h.got - h.gave - keep * h.grown)                 # the margin to keep grows with the price
        rows.append(dict(pair=f"{sold}/{bought}", days=days, size=size, got=1e4 * size * h.got.iloc[-1], gave=1e4 * size * h.gave.iloc[-1], price=1e4 * size * h.price.iloc[-1],
                         cost=2 * size * cross, worst=1e4 * here.min(),
                         sd=1e4 * h.ratio.std(), pay_sd=1e4 * daily.std()))
        paths.append(here)
        gaps = (size * daily).add(gaps, fill_value=0) if len(rows) > 1 else size * daily
        apart.append(size * (h.ratio - h.ratio.mean()))
    r = pd.DataFrame(rows)
    r["net"] = r.got - r.gave + r.price - r.cost
    days = r.days.max()
    noise = 2 * (1e4 * pd.concat(apart, axis=1).fillna(0).sum(axis=1).std()) ** 2     # the pairs may part together
    err = np.sqrt(noise + (1e4 * newey(gaps, 14) * days) ** 2)
    twice = r.net.sum() - r.cost.sum()
    path = pd.concat(paths, axis=1).ffill().fillna(0).sum(axis=1)                # a pair that has closed keeps its last value
    left = 1e4 + 1e4 * path.min() - r.cost.sum() / 2                             # capital above the maintenance margin at the worst instant
    return r, dict(days=days, net=r.net.sum() / days, twice=twice / days, over_cash=r.net.sum() / days - CASH, error=err / days, left=left, gaps=gaps)


def word(x):
    if x["over_cash"] <= 0 or x["left"] <= 0:
        return "NOT"
    return "PAYS" if x["net"] / x["error"] >= 2.4 and x["twice"] > CASH else "UNDECIDED"


def show(title, pairs, start, end, load_=load):
    r, x = read(pairs, load_, start, end)
    print(f"\n{title}, {start} to {end}: {x['days']:.0f} days. bp of capital over the whole time")
    print(r.drop(columns=["pay_sd"]).round(1).to_string(index=False))
    print(f"a day: {x['net']:+.2f} bp after costs = {x['net'] * 0.2:+.2f} EUR on 2,000 EUR; costs twice {x['twice']:+.2f}; above cash {x['over_cash']:+.2f}; error {x['error']:.2f}, t {x['net'] / x['error']:.2f}")
    print(f"capital left above the maintenance margin at the worst instant: {x['left'] / 100:.0f}%")
    m = 1e4 * x["gaps"].resample("MS").sum()
    print("payments received less paid, by month, bp of capital:", {k.strftime("%Y-%m"): round(v, 1) for k, v in m.items()}, f"| largest month {m.max() / m.sum():.0%} of the total" if m.sum() > 0 else "")
    w = word(x)
    print("word:", w)
    return dict(x, word=w, gaps=None, rows=r.round(3).to_dict("records"))


def design():
    start, end, _ = LOOKS[1]
    h = hold(load(GOLD[0]), load(GOLD[1]), start, end)
    daily = by_day(h)
    n, size = (h.index[-1] - h.index[0]) / DAY, GOLD[2]
    err = np.sqrt(2 * (size * 1e4 * h.ratio.std()) ** 2 + (size * 1e4 * newey(daily, 14) * n) ** 2) / n
    steps = h.ratio.diff().abs()
    print(f"gold, sizes only: {n:.0f} days, {len(h)} candles; the two prices part by {1e4 * h.ratio.std():.0f} bp (standard deviation of their ratio), largest step of 4 hours {1e4 * steps.max():.0f} bp;")
    print(f"the daily payment difference moves by {1e4 * daily.std():.1f} bp; error of the net a day, on capital: {err:.2f} bp")
    from math import erf
    prices, payments = 2 ** 0.5 * size * 1e4 * h.ratio.std(), size * 1e4 * newey(daily, 14)
    for gap, n in ((0.0, n), (2.0, n), (3.65, n), (5.475, n), (8.0, n), (5.475, 111), (5.475, 380)):
        err = np.hypot(prices / n, payments * (269 / n) ** 0.5)
        net = size * (gap * 100 / 365) - 2 * size * GOLD[3] / n
        need = max(2.4 * err, CASH, CASH + 2 * size * GOLD[3] / n)                # net a day that gives PAYS: the t, and cash still beaten at twice the costs
        print(f"  {n:.0f} days, true gap {gap:5.2f}% a year -> net {net:+.2f} bp a day, t expected {net / err:+.1f}, chance of PAYS {0.5 * (1 + erf((net - need) / err / 2 ** 0.5)):.0%}, of NOT {0.5 * (1 + erf((CASH - net) / err / 2 ** 0.5)):.0%}")


def fetch(names, start, end, out):
    import fetch_hip3stock as fs
    a, b = fs.ms(start), fs.ms(end) - 1
    for sub in ("funding", "candles_4h"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    for name in names:
        for sub, f in (("funding", fs.funding), ("candles_4h", fs.candles)):
            p = out / sub / f"{name}.parquet"
            if not p.exists():
                f(name.replace("_", ":", 1), a, b).to_parquet(p)
                time.sleep(2)
    return out


def look(k):
    from lab.prereg import verify
    print("PREREG", verify(LANE / "PREREG.md"))
    start, end, day = LOOKS[k]
    if dt.datetime.now(dt.UTC).date() < dt.date.fromisoformat(day):
        sys.exit(f"look {k} is read from {day}")
    out = LANE / "results" / f"look{k}.json"
    if out.exists():
        sys.exit(f"{out} exists: this look is spent")
    if k == 1:
        import hashlib
        for f, h in json.loads((LANE / "inputs.json").read_text()).items():
            if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h:
                sys.exit(f"{f} is not the frozen file")
        res = {"gold": show("Gold", [GOLD], start, end)}
    elif k == 2:
        d = fetch(GOLD[:2], LOOKS[1][0], end, DATA / "look2")
        get = lambda n: load(n, d)
        new, whole = show("Gold, new months alone", [GOLD], start, end, get), show("Gold, all months", [GOLD], LOOKS[1][0], end, get)
        w = whole["word"] if new["over_cash"] > 0 else "NOT" if whole["word"] == "NOT" else "UNDECIDED"
        print("\nword of look 2:", w)
        res = {"new": new, "whole": whole, "word": w}
    else:
        d = fetch([n for p in SHARES for n in p[:2]], start, end, DATA / "look3")
        res = {"shares": show("Six shares", SHARES, start, end, lambda n: load(n, d))}
    out.write_text(json.dumps(res, indent=1, default=float) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["design"]:
        design()
    elif sys.argv[1:] == ["fetch"]:
        fetch(GOLD[:2], "2025-10-01", "2026-10-01", DATA)
    elif len(sys.argv) == 3 and sys.argv[1] == "look" and sys.argv[2] in ("1", "2", "3"):
        look(int(sys.argv[2]))
    else:
        sys.exit(__doc__)
