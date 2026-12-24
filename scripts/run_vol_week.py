"""R595: a volatility index has a week (it falls from Thursday to Saturday and rises from Saturday to Monday). Does a perpetual contract on that index leave the week to whoever takes it?
Protocol: experiments/vol_week_v1/PREREG.md. Data: python scripts/fetch_bitfinex_vol_perps.py.

usage: python scripts/run_vol_week.py design     counts, spreads, how fresh the quotes are, and power from Deribit's index (already read); no move of the contracts
       python scripts/run_vol_week.py run        once, after the freeze"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_vol_sale as M  # noqa: E402

LANE, DATA = ROOT / "experiments/vol_week_v1", ROOT / "data/vol_perps"
HOUR, SIDE, WAIT = 9, 55e-4, pd.Timedelta(minutes=10)               # UTC; cost of a side; how old a quote may be
FIRST, LAST, RECENT = pd.Timestamp("2024-04-04"), pd.Timestamp("2026-09-24"), pd.Timestamp("2026-01-01")   # Thursdays
D = pd.Timedelta(days=1)


def load(name):
    d = pd.read_parquet(DATA / f"{name}_status.parquet")
    d.index = pd.to_datetime(d.pop("t"), unit="ms")
    return d.sort_index()


def at(d, times):
    """The first row of each time or after it, ten minutes at most; missing otherwise."""
    times = pd.DatetimeIndex(times)
    k = d.index.searchsorted(times)
    ok = k < len(d)
    ok[ok] = d.index[k[ok]] - times[ok] <= WAIT
    out = pd.DataFrame(np.nan, index=times, columns=d.columns, dtype=float)
    out.loc[ok] = d.iloc[k[ok]].to_numpy(float)
    return out


def charged(d, shown="ended"):
    """What a long pays a short at each payment (00, 08 and 16 UTC): the rate of the eight hours that end there, which the venue shows during the next eight. `earlier` instead: the rate shown just before the payment."""
    events = pd.date_range(d.index[0].ceil("8h"), d.index[-1].floor("8h"), freq="8h")
    until = events + pd.Timedelta(hours=8 if shown == "ended" else 0)
    k = d.index.searchsorted(until) - 1
    r = d.paid.to_numpy(float)[k]
    r[(until - d.index[k]) > pd.Timedelta(hours=8)] = np.nan
    return pd.Series(np.nan_to_num(r), index=events)


def weeks(d, column="mid", hour=HOUR, pay="ended"):
    """One row a Thursday: gain before costs of the short (Thursday to Saturday) and of the long (Saturday to Monday), share of the amount at each entry, payments included."""
    t = pd.date_range(FIRST, LAST, freq="7D") + pd.Timedelta(hours=hour)
    a, b, c = (at(d, t + k * D)[column].to_numpy() for k in (0, 2, 4))
    f = charged(d, pay) if pay else pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    paid = lambda i, j: np.array([f[(f.index > x + i * D) & (f.index <= x + j * D)].sum() for x in t])
    return pd.DataFrame({"short": 1 - b / a + paid(0, 2), "long": c / b - 1 - paid(2, 4)}, index=t.normalize())


def pair(tables):
    """Half on each contract; a week lacking a quote on one of them is left out of that one."""
    return pd.concat([x.dropna().sum(axis=1) for x in tables], axis=1).mean(axis=1)


def word(net):
    t = M.nw(net.to_numpy())
    return "PAYS" if t >= 2 and net[RECENT:].mean() > 0 else "ABSENT" if net.mean() <= 0 else "UNDECIDED"


def left(gross):
    return "LEFT" if M.nw(gross.to_numpy()) >= 2 else "NOT SEEN"


def deribit(coin):
    v = pd.read_parquet(ROOT / f"data/vol_index/{coin}_1h.parquet")
    return pd.DataFrame({"mid": v.close.to_numpy(float)}, index=pd.to_datetime(v.t, unit="ms") + pd.Timedelta(hours=1))


def design():
    for n in ("BVIV", "EVIV"):
        d, h = load(n), pd.read_parquet(DATA / f"{n}_1h.parquet")
        q = at(d, pd.date_range(FIRST, LAST + 4 * D, freq="h")).mid
        gap = d.index.to_series().diff().dt.total_seconds() / 60
        t = pd.DatetimeIndex(pd.to_datetime(h.t, unit="ms") + pd.Timedelta(hours=1))
        far = pd.Series((h.close.to_numpy() / at(d, t).mid.to_numpy() - 1), index=t).abs()
        half = lambda x: x.groupby([x.index.year, (x.index.month > 6) + 1])
        print(f"{n}: {len(d)} rows, {d.index[0]:%Y-%m-%d} to {d.index[-1]:%Y-%m-%d}, middle time apart {gap.median():.1f} minutes, longest hole {gap.max() / 60:.0f} hours; weeks with the three quotes {weeks(d, pay=None).dropna().shape[0]} of {len(pd.date_range(FIRST, LAST, freq='7D'))}")
        print("  hours whose middle price is the one of the hour before, by half-year: " + ", ".join(f"{k[0]}-{k[1]} {v:.0%}" for k, v in half(q.diff().eq(0)).mean().items()))
        print("  last trade of an hour against the middle at its end, bp, middle case: " + ", ".join(f"{k[0]}-{k[1]} {1e4 * v:.0f}" for k, v in half(far).median().items()))
        s, e = d.paid.dropna(), pd.date_range(FIRST, LAST + 4 * D, freq="8h")
        k = np.flatnonzero(d.next_event.diff().gt(0))
        a = d.accrued.to_numpy()[k - 1]
        rule = np.sign(a) * (np.abs(a) - d.clamp_min.to_numpy()[k]).clip(0, d.clamp_max.to_numpy()[k])
        print(f"  payments without a rate shown (counted as zero): {int((d.index.searchsorted(e) == d.index.searchsorted(e + pd.Timedelta(hours=8))).sum())} of {len(e)}; the rate shown after a payment is the average distance of the eight hours that ended, less 5 bp, 25 at most: {np.mean(np.abs(d.paid.to_numpy()[k] - rule) < 5e-5):.0%} of {len(k)}; "
              f"same sign as the contract's price less the mark: {np.mean(np.sign(d.accrued) == np.sign((d.mid / d.mark - 1).groupby(d.next_event).expanding().mean().to_numpy())):.0%} of the rows")
        print(f"  payment shown: largest {s.abs().max():.4%}, exactly zero {np.mean(s == 0):.0%} of the rows")
    x = pair([weeks(deribit(c), pay=None) for c in ("BTC", "ETH")])
    print(f"Deribit's index, already read, same weeks: {len(x)}, {1e4 * x.mean():+.0f} bp a week before costs, deviation {1e4 * x.std():.0f}; a side at {1e4 * SIDE:.0f} bp, four sides a week")
    rng = np.random.default_rng(595)
    for share in (0., .25, .5, .75, 1.):
        g = [pd.Series(rng.choice((x - x.mean()).to_numpy(), len(x)), index=x.index) + share * x.mean() for _ in range(4000)]
        w, s = [word(y - 4 * SIDE) for y in g], [left(y) for y in g]
        print(f"  a contract that leaves {share:.0%} of the index's week in its price: " + ", ".join(f"{k} {w.count(k) / len(w):.0%}" for k in ("PAYS", "UNDECIDED", "ABSENT")) + f"; LEFT {s.count('LEFT') / len(s):.0%}")


def show(lab, x):
    x = x.dropna()
    k = x.groupby(x.index.to_period("M")).sum()
    print(f"{lab:52s} {len(x):3d} weeks {1e4 * x.mean():+6.0f} bp a week (t {M.nw(x.to_numpy()):+.2f}) = {1e4 * x.mean() / 7:+.1f} a day; weeks above zero {np.mean(x > 0):.0%}, worst {1e4 * x.min():+.0f}, best {1e4 * x.max():+.0f}; months above zero {np.mean(k > 0):.0%}, worst {1e4 * k.min():+.0f}, best {1e4 * k.max():+.0f}")


def run():
    h = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    for f, x in json.loads((LANE / "inputs.json").read_text()).items():
        assert h(ROOT / f) == x, f
    assert h(LANE / "PREREG.md") == (LANE / "PREREG.sha256").read_text().split()[0], "PREREG.md"
    out = LANE / "results/weeks.csv"
    assert not out.exists(), "already read"
    d = {n: load(n) for n in ("BVIV", "EVIV")}
    w = {n: weeks(x) for n, x in d.items()}
    gross = pair(w.values())
    net = gross - 4 * SIDE
    show("both contracts, after costs", net)
    print(f"ANSWER: {word(net)}; the week in the contract's price: {left(gross)}")
    print("  weeks on one contract only: " + str(int((pd.concat([x.dropna().sum(axis=1) for x in w.values()], axis=1).isna().sum(axis=1) == 1).sum())))
    show("  before costs", gross)
    show("  costs twice", gross - 8 * SIDE)
    show("  2026", net[RECENT:])
    show("  before 2026", net[:RECENT - D])
    for n in w:
        show(f"  {n}, after costs", w[n].sum(axis=1, min_count=2) - 4 * SIDE)
        show("    short Thursday to Saturday, before costs", w[n].short)
        show("    long Saturday to Monday, before costs", w[n].long)
    show("  payments read eight hours earlier, before costs", pair([weeks(x, pay="earlier") for x in d.values()]))
    show("  without the payments, before costs", pair([weeks(x, pay=None) for x in d.values()]))
    show("  the index behind the contracts, before costs", pair([weeks(x, "index", pay=None) for x in d.values()]))
    show("  Deribit's index, before costs", pair([weeks(deribit(c), pay=None) for c in ("BTC", "ETH")]))
    print("  every starting hour (UTC), after costs, bp a week: " + ", ".join(f"{k:02d}h {1e4 * (pair([weeks(x, hour=k) for x in d.values()]) - 4 * SIDE).mean():+.0f}" for k in range(24)))
    pd.concat(w, axis=1).round(6).to_csv(out, index_label="thursday")


if __name__ == "__main__":
    {"design": design, "run": run}[sys.argv[1]]()
