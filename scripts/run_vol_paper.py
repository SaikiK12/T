"""R593: does selling a week's insurance on four coins still pay, from October 2026 on? Paper only; every order is priced after the fact from public trades.
Protocol: experiments/vol_paper_v1/PREREG.md. The rule is R592's frozen code (scripts/run_vol_sale.py); only the weeks and the coins are new.

usage: python scripts/run_vol_paper.py power       the chance of each word, from weeks already read
       python scripts/run_vol_paper.py check       four Fridays of August 2026, already read by R592, fetched again and priced by this file: must give R592's rows
       python scripts/run_vol_paper.py look 1|2    refused before the date of the look"""
import datetime as dt
import hashlib
import io
import json
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import fetch_deribit_usdc_options as D  # noqa: E402
import run_vol_sale as M  # noqa: E402

LANE, HOUR = ROOT / "experiments/vol_paper_v1", M.HOUR
COINS = ("BTC", "ETH", "SOL", "XRP")
FIRST, LAST, DATE = "2026-10-02", {1: "2027-06-18", 2: "2028-03-17"}, {1: dt.date(2027, 7, 5), 2: dt.date(2028, 4, 5)}
YES, STOP = {1: 2.3, 2: 1.75}, -1.0
FILES = "https://data.binance.vision/data/futures/um/"


def table(path):
    import requests
    for k in range(4):
        r = requests.get(FILES + path, timeout=60)
        if r.ok:
            z = zipfile.ZipFile(io.BytesIO(r.content))
            t = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None, low_memory=False)
            return t[pd.to_numeric(t[0], errors="coerce").notna()].astype({0: float})
        if r.status_code == 404:
            return None
    raise RuntimeError(path)


def options(fridays):
    """The option trades of each Friday, 08:00 to 20:00 UTC, in the form run_vol_sale.entry wants."""
    ms = [int(d.value // 10 ** 6) for d in fridays]
    with ThreadPoolExecutor(6) as ex:
        rows = [r for x in ex.map(lambda a: D.days("USDC", a + 8 * HOUR, a + 20 * HOUR), ms) for r in x]
    t = pd.DataFrame(rows, columns=D.KEEP).drop_duplicates("trade_id")
    p = t.instrument_name.str.extract(r"^([A-Z]+)_USDC-(\d{1,2}[A-Z]{3}\d\d)-([\dd]+)-([CP])$")
    t["coin"], t["cp"], t["K"] = p[0], p[3], pd.to_numeric(p[2].str.replace("d", "."))
    t["E"] = (pd.to_datetime(p[1], format="%d%b%y") + pd.Timedelta(hours=8) - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1)
    return t


def prices(coin, a, b):
    """S[k] = last price of the perpetual at T0 + k hours, for the days from a to b; funding times (to the hour) and rates."""
    days = pd.date_range(a, b)
    with ThreadPoolExecutor(12) as ex:
        k = [x for x in ex.map(lambda d: table(f"daily/klines/{coin}USDT/1h/{coin}USDT-1h-{d:%Y-%m-%d}.zip"), days) if x is not None]
        f = list(ex.map(lambda m: table(f"monthly/fundingRate/{coin}USDT/{coin}USDT-fundingRate-{m}.zip"), sorted({f"{d:%Y-%m}" for d in days})))
    if any(x is None for x in f):
        raise RuntimeError(f"a month of funding is missing: {coin}")
    x, f = pd.concat(k), pd.concat(f)
    S = np.full((int(days[-1].value // 10 ** 6) + 25 * HOUR - M.T0) // HOUR, np.nan)
    S[((x[0].to_numpy().astype("int64") - M.T0) // HOUR + 1)] = x[4].astype(float).to_numpy()
    return S, f[0].to_numpy().astype("int64") // HOUR * HOUR, f[2].astype(float).to_numpy()


def rows(first, last, coins):
    fr = pd.date_range(first, last, freq="W-FRI")
    t, out = options(fr), []
    lost = [f"{d:%Y-%m-%d}" for d in fr if not t.timestamp.between(int(d.value // 10 ** 6), int(d.value // 10 ** 6) + 24 * HOUR).any()]
    if lost:
        raise RuntimeError(f"the server holds no option trade on {lost}")
    for c in coins:
        S, F_t, F_r = prices(c, fr[0], fr[-1] + pd.Timedelta(days=7))
        for d in fr:
            a = M.entry(t[t.coin == c], d)
            if a is None:
                print(f"no trade near the money: {c} {d:%Y-%m-%d}")
                continue
            te, E, K, iv = a
            w = M.V.straddle(S, K, iv, 0., 1, F_t, F_r, te, E, M.T0)
            if w is None:
                raise RuntimeError(f"prices missing: {c} {d:%Y-%m-%d}")
            out.append({"coin": c, "friday": f"{d:%Y-%m-%d}", "hour": te // HOUR % 24, "strike": K, "iv": iv, "gross": 1e4 * (w["net"] + w["opt_fee"] + w["hedge_fee"] + w["delivery"]) / w["S0"],
                        "cost": M.costs(w, M.SIDE[c]), "one": M.costs(w, 5.), "realised": w["rv"], "move": w["ST"] / w["S0"] - 1})
    return out


def word(g, look):
    t = M.nw(g)
    return "PAYS" if t >= YES[look] else "STOP" if look == 1 and t <= STOP else "GO ON" if look == 1 else "GONE" if g.mean() <= 0 else "UNDECIDED"


def power(n=20000):
    x = pd.read_csv(ROOT / "experiments/vol_sale_v1/results/weeks.csv").to_dict("records") + M.old()
    g = M.book(x, lambda r: r["gross"] - r["cost"], COINS)[1]
    rng, e = np.random.default_rng(593), g - g.mean()
    N = [len(pd.date_range(FIRST, LAST[k], freq="W-FRI")) for k in (1, 2)]
    print(f"the four coins, {len(g)} weeks already read: {g.mean():+.1f} bp a week, deviation {g.std():.0f}; looks after {N[0]} and {N[1]} Fridays")
    for lab, m in (("nothing", 0.), ("half of the read gain", g.mean() / 2), ("the read gain", g.mean())):
        c = dict.fromkeys(("PAYS at 1", "STOP", "PAYS at 2", "UNDECIDED", "GONE"), 0)
        for _ in range(n):
            y = e[(rng.integers(0, len(g) // 2, N[1] // 2 + 1)[:, None] * 2 + np.arange(2)).ravel()][:N[1]] + m
            a = word(y[:N[0]], 1)
            c["PAYS at 1" if a == "PAYS" else "STOP" if a == "STOP" else {"PAYS": "PAYS at 2"}.get(w := word(y, 2), w)] += 1
        print(f"  {lab:22s} ({m:+.0f}): " + ", ".join(f"{k} {v / n:.0%}" for k, v in c.items()))


def check():
    a = pd.DataFrame(rows("2026-08-07", "2026-08-28", ("SOL", "XRP"))).set_index(["coin", "friday"])
    b = pd.read_csv(ROOT / "experiments/vol_sale_v1/results/weeks.csv").set_index(["coin", "friday"]).loc[a.index]
    for k in ("strike", "iv", "gross", "cost"):
        print(f"{k:7s} {len(a)} rows, largest difference {np.abs(a[k] - b[k]).max():.4f}")


def look(k):
    if dt.datetime.now(dt.UTC).date() < DATE[k]:
        sys.exit(f"sealed until {DATE[k]}")
    h = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    for f, x in json.loads((LANE / "inputs.json").read_text()).items():
        assert h(ROOT / f) == x, f
    assert h(LANE / "PREREG.md") == (LANE / "PREREG.sha256").read_text().split()[0], "PREREG.md"
    out = LANE / f"results/weeks_{k}.csv"
    assert not out.exists(), "already read"
    if k == 2:                                                     # the first look's PAYS or STOP is final
        assert (LANE / "results/word_1.txt").read_text().strip() == "GO ON", "the first look has answered"
    r = rows(FIRST, LAST[k], COINS)
    pd.DataFrame(r).round(4).to_csv(out, index=False)
    net = lambda x: x["gross"] - x["cost"]
    d, g = M.book(r, net, COINS)
    y = np.array([a[:4] for a in d])
    M.show("four coins, a quarter each, after costs", g, y)
    print(f"ANSWER at look {k}: {word(g, k)}; {len(g)} Fridays of {len(pd.date_range(FIRST, LAST[k], freq='W-FRI'))}, {len(r)} sales of {4 * len(g)}")
    (LANE / f"results/word_{k}.txt").write_text(word(g, k) + "\n")
    M.show("the same before costs", M.book(r, lambda x: x["gross"], COINS)[1], y)
    M.show("the same, costs twice", M.book(r, lambda x: x["gross"] - 2 * x["cost"], COINS)[1], y)
    M.show("the same, hedge at 5 bp a side on one account", M.book(r, lambda x: x["gross"] - x["one"], COINS)[1], y)
    for c in COINS:
        M.show(c, M.book(r, net, (c,))[1])


if __name__ == "__main__":
    look(int(sys.argv[2])) if sys.argv[1] == "look" else {"power": power, "check": check}[sys.argv[1]]()
