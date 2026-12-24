"""R594: does the slope of the price of volatility pay the side that receives it? A contract on 30-day implied volatility that pays the fair slope each day, held on the side that is paid.
Protocol: experiments/vol_slope_v1/PREREG.md.

usage: python scripts/run_vol_slope.py fetch      Deribit's volatility index since 2021 and one hour a day of option trades (to 2026-09-30) into data/vol_index
       python scripts/run_vol_slope.py design     slopes, switches and power; nothing that sets a position beside the index's next move
       python scripts/run_vol_slope.py run        once, after the freeze"""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import fetch_deribit_usdc_options as D  # noqa: E402
import run_vol_sale as M  # noqa: E402

LANE, DATA = ROOT / "experiments/vol_slope_v1", ROOT / "data/vol_index"
H, SIDE, MEAN = 3_600_000, 65e-4, 5                                # cost of a side traded, share of the amount; days averaged before the side is chosen
REAL, END = pd.Timestamp("2024-12-01"), pd.Timestamp("2026-09-30")
KNOWN = ["m5", "m20", "m60", "m250", "r1", "r7", "r30"]


def fetch():
    import requests
    DATA.mkdir(parents=True, exist_ok=True)
    end = int(END.value // 10 ** 6) + 23 * H

    def index(a):
        c, t = a
        r = requests.get("https://www.deribit.com/api/v2/public/get_volatility_index_data", params=dict(currency=c, start_timestamp=t, end_timestamp=min(t + 899 * H, end), resolution=3600), timeout=60)
        r.raise_for_status()
        return r.json()["result"]["data"]

    def hour(a):
        c, d = a
        t = int(d.value // 10 ** 6)
        x = pd.DataFrame(D.days(c, t + 8 * H, t + 9 * H), columns=D.KEEP)
        p = x.instrument_name.str.extract(r"-(\d{1,2}[A-Z]{3}\d\d)-(\d+)-([CP])$")
        e = (pd.to_datetime(p[0], format="%d%b%y") + pd.Timedelta(hours=8) - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1)
        return x.assign(coin=c, day=d, days=(e - x.timestamp) / H / 24, K=p[1].astype(float), cp=p[2])[["coin", "day", "days", "K", "cp", "iv", "index_price", "amount", "timestamp"]]
    with ThreadPoolExecutor(6) as ex:
        for c in ("BTC", "ETH"):
            r = [y for x in ex.map(index, [(c, t) for t in range(int(pd.Timestamp("2021-03-24").value // 10 ** 6), end, 900 * H)]) for y in x]
            pd.DataFrame(r, columns=["t", "open", "high", "low", "close"]).drop_duplicates("t").sort_values("t").to_parquet(DATA / f"{c}_1h.parquet", index=False)
        pd.concat(ex.map(hour, [(c, d) for c in ("BTC", "ETH") for d in pd.date_range(REAL, END)])).to_parquet(DATA / "options_0800.parquet", index=False)


def curve(days, iv):
    """Fair move a day of the 30-day volatility: ln(volatility of the 30 days that start in a week / of the next 30 days) / 7, from the volatilities of the listed ends, total variance joined by straight lines."""
    o = np.argsort(days)
    d, w = np.asarray(days, float)[o], (np.asarray(iv, float)[o] / 100) ** 2 * np.asarray(days, float)[o]
    if len(d) < 4 or d[0] > 9 or d[-1] < 37:
        return np.nan
    f = lambda t: np.interp(t, np.r_[0, d], np.r_[0, w])
    a, b = f(30.), f(37.) - f(7.)
    return np.log(b / a) / 2 / 7 if b > 0 else np.nan


def slopes(coin):
    """One a day from the trades of 08:00 to 09:00 UTC, strikes within half a usual move; at least two trades an end."""
    t = pd.read_parquet(DATA / "options_0800.parquet")
    t = t[(t.coin == coin) & (t.days > .5) & t.iv.between(5, 400)]
    t = t[(np.log(t.K / t.index_price) / (t.iv / 100 * np.sqrt(t.days / 365))).abs() <= .5]
    g = t.groupby(["day", t.days.round(1)]).iv.agg(["median", "size"]).reset_index()
    g = g[g["size"] >= 2]
    return g.groupby("day").apply(lambda x: curve(x.days, x["median"]), include_groups=False).reindex(pd.date_range(REAL, END))


def nine(s):
    s = s[s.index.hour == 9]
    s.index = s.index.normalize()
    return s


def known(coin):
    """What was known at 09:00 since 2021: the index against its own past means, the coin's realised volatility against the index. And the index."""
    v, p = pd.read_parquet(DATA / f"{coin}_1h.parquet"), pd.read_parquet(ROOT / f"data/klines_1h/{coin}USDT.parquet", columns=["t", "close"])
    at = lambda t: pd.to_datetime(t, unit="ms") + pd.Timedelta(hours=1)
    i = nine(pd.Series(v.close.to_numpy(float), index=at(v.t)))[:END + pd.Timedelta(days=1)]
    r2 = np.log(pd.Series(p.close.to_numpy(float), index=at(p.t))).diff() ** 2
    x = pd.DataFrame({f"m{n}": np.log(i) - np.log(i).rolling(n).mean() for n in (5, 20, 60, 250)})
    for n in (1, 7, 30):
        x[f"r{n}"] = np.log(100 * np.sqrt(nine(r2.rolling(24 * n).mean() * 8760)).reindex(i.index)) - np.log(i)
    return x, i


def payment(coin):
    """What a long pays a short each day, share of the amount: the slope of the options from December 2024; before, the slope a line fitted on those later days gives from what was known."""
    x, i = known(coin)
    real = slopes(coin)
    lo, hi = real.quantile([.01, .99])
    g = x.join(real.clip(lo, hi).rename("y")).dropna()
    b = np.linalg.lstsq(np.c_[np.ones(len(g)), g[KNOWN]], g.y, rcond=None)[0]
    old = x.loc[:REAL - pd.Timedelta(days=1), KNOWN].dropna()
    return pd.concat([pd.Series(np.c_[np.ones(len(old)), old] @ b, index=old.index), real.clip(lo, hi).ffill(limit=5).fillna(0)]), i


def book(pay, move, side=SIDE):
    """The side that is paid by the mean of the last five days' payments, one unit held at all times. Gains a day: the side times (the index's move less the payment), before and after costs."""
    s = -np.sign(pay.rolling(MEAN).mean()).replace(0, np.nan).ffill()
    s = s.fillna(0)
    traded = (s - s.shift(1, fill_value=0)).abs() + s.abs() * move.shift(1).abs().fillna(0)     # turns, and the daily return to one unit
    gross = s * (move - pay)
    return s, gross, gross - side * traded


def word(net, gross):
    t = M.nw(net.to_numpy(), 5)
    return "PAYS" if t >= 2 and net[REAL:].mean() > 0 else "ABSENT" if gross.mean() <= 0 else "UNDECIDED"


def series(coin):
    pay, i = payment(coin)
    move = (i.shift(-1) / i - 1).reindex(pay.index)
    return pay, move


def design():
    rng = np.random.default_rng(594)
    for c in ("BTC", "ETH"):
        pay, move = series(c)
        s = book(pay, move * 0)[0]
        turns = (s.diff().abs() > 1)
        for lab, k in (("rebuilt", pay.index < REAL), ("from options", pay.index >= REAL)):
            print(f"{c} {lab}: {k.sum()} days from {pay.index[k][0]:%Y-%m-%d}; payment in bp a day: 5% {1e4 * pay[k].quantile(.05):+.0f}, middle {1e4 * pay[k].median():+.0f}, 95% {1e4 * pay[k].quantile(.95):+.0f}; short {np.mean(s[k] < 0):.0%} of the days; "
                  f"turned {turns[k].sum()} times; received {1e4 * (-s * pay)[k].mean():+.0f} bp a day; the index's daily move: deviation {move[k].std():.2%}, largest {move[k].max():+.0%}")
        x = known(c)[0].join(slopes(c).rename("y")).dropna()
        x["y"] = x.y.clip(*x.y.quantile([.01, .99]))
        half = x.index < "2025-11-01"
        for lab, a, b in (("the second half from the first", half, ~half), ("the first from the second", ~half, half)):
            f = np.c_[np.ones(len(x)), x[KNOWN]]
            h, y = f[b] @ np.linalg.lstsq(f[a], x.y[a], rcond=None)[0], x.y[b]
            print(f"{c} slope rebuilt, {lab}: link {np.corrcoef(h, y)[0, 1]:.2f}, same sign {np.mean(np.sign(h) == np.sign(y)):.0%}")
    pay, move = series("BTC")
    m = move.dropna().to_numpy()
    print(f"power on BTC: the index's moves, mean kept ({1e4 * m.mean():+.0f} bp a day), slid by at least 60 days against the payments, then moved by a share of the slope's distance to its own mean")
    for share in (0., .25, .5, 1.):
        w = []
        for _ in range(1500):
            y = np.roll(np.r_[m, m[-1:]][:len(pay)], int(rng.integers(60, len(m) - 60)))
            _, g, n = book(pay, pd.Series(y + share * (pay - pay.mean()).to_numpy(), index=pay.index))
            w.append(word(n, g))
        print(f"  the index does {share:.0%} of what the slope says: " + ", ".join(f"{k} {w.count(k) / len(w):.0%}" for k in ("PAYS", "UNDECIDED", "ABSENT")))


def show(lab, x):
    x = x.dropna()
    k = x.groupby(x.index.to_period("M")).sum() * 1e4
    print(f"{lab:46s} {len(x)} days: {1e4 * x.mean():+6.1f} bp a day (t {M.nw(x.to_numpy(), 5):+.2f}), deviation {1e4 * x.std():.0f}, skew {x.skew():+.1f}, worst day {x.min():+.0%}, best {x.max():+.0%}; months: above zero {np.mean(k > 0):.0%}, worst {k.min():+.0f}, best {k.max():+.0f}")


def frozen():
    h = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    for f, x in json.loads((LANE / "inputs.json").read_text()).items():
        assert h(ROOT / f) == x, f
    assert h(LANE / "PREREG.md") == (LANE / "PREREG.sha256").read_text().split()[0], "PREREG.md"


def run():
    frozen()
    out = LANE / "results/days.csv"
    assert not out.exists(), "already read"
    keep = []
    for c in ("BTC", "ETH"):
        pay, move = series(c)
        k = move.notna()
        pay, move = pay[k], move[k]
        s, g, n = book(pay, move)
        keep.append(pd.DataFrame({"coin": c, "payment": pay, "side": s, "move": move, "gross": g, "net": n}))
        show(f"{c}, the side that is paid, after costs", n)
        if c == "BTC":
            print(f"ANSWER: {word(n, g)}")
        show("  before costs", g)
        show("  costs twice", book(pay, move, 2 * SIDE)[2])
        show("  slope from the options, December 2024 on", n[REAL:])
        show("  slope rebuilt, before", n[:REAL - pd.Timedelta(days=1)])
        for y, x in n.groupby(n.index.year):
            show(f"  {y}", x)
        show("  days short", n[s < 0])
        show("  days long", n[s > 0])
        short = -(move - pay) - SIDE * move.shift(1).abs().fillna(0)
        show("  always short", short)
        show("  the rule less always short", (n - short)[MEAN - 1:])
        x = np.c_[np.ones(len(pay)), pay]
        for lab, q in (("all", pay.index >= pay.index[0]), ("options", pay.index >= REAL)):
            a = np.linalg.inv(x[q].T @ x[q])
            b = a @ x[q].T @ move[q].to_numpy()
            u = x[q] * (move[q].to_numpy() - x[q] @ b)[:, None]
            v = sum((1 - j / 6) * (u[j:].T @ u[:len(u) - j] + (u[:len(u) - j].T @ u[j:] if j else 0)) for j in range(6))
            print(f"  the index's next move for 1 of slope ({lab}): {b[1]:+.2f} (error {np.sqrt((a @ v @ a)[1, 1]):.2f}); 1 if the slope tells the truth, 0 if it is all premium")
    pd.concat(keep).round(6).to_csv(out, index_label="day")


if __name__ == "__main__":
    {"fetch": fetch, "design": design, "run": run}[sys.argv[1]]()
