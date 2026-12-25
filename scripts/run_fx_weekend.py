"""R1401 (M629), `experiments/fx_weekend_v1/PREREG.md`: contracts on the euro and the yen that trade through the week-end drift alone while the currency market is shut.
Is the drift given back when it reopens, on week-ends nobody has read? Data: `scripts/fetch_fx_perps.py`.

usage: python scripts/run_fx_weekend.py design | read"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
DATA, LANE = ROOT / "data/fx_perps", ROOT / "experiments/fx_weekend_v1"
HOUR = 3_600_000
MOVE, ENOUGH = 10.0, 10                                                       # bp of drift that trades; week-ends needed for a word
# contract: candle length in hours, bp in and out (fee, and the book at 5,000 dollars on trade.xyz, 1,000 on Lighter, six Sundays of November and December 2026)
MAIN = {"xyz_EUR": (4, 3.9), "xyz_JPY": (4, 4.6), "lighter_EURUSD": (1, 1.9), "lighter_USDJPY": (1, 5.0)}
FRESH = pd.date_range("2025-10-31", "2026-04-10", freq="W-FRI")               # to the last week-end before R464's first
LOST = [0]
SEEN = pd.date_range("2026-04-17", "2026-09-25", freq="W-FRI")


def ms(x):
    return int(x.value // 10 ** 6)


def last(d, mark, since):
    """Close of the last candle with a trade that ends at or before `mark` and starts at `since` or later."""
    k = d[(d.v > 0) & (d.t >= since) & (d.t + d.length <= mark)]
    return k.c.iloc[-1] if len(k) else np.nan


def shut(friday, days=0):
    """17:00 in New York on that Friday, or `days` later, in ms UTC: the currency market shuts, and reopens at 2."""
    return ms((friday + pd.Timedelta(days=days, hours=17)).tz_localize("America/New_York"))


def events(d, hours, fridays, shift=0):
    """One row a week-end: drift from the shut (hourly candles; Saturday 00:00 UTC with four-hour ones) to Sunday 20:00 UTC, then the return to Monday 00:00 UTC from the last trade before and from the next one (bp).
    With hourly candles the next trade must come before the currency market reopens (Sunday 17:00 New York) and the exit after. `shift`: days earlier, for the control inside the closure."""
    d = d.assign(length=hours * HOUR)
    out = []
    for f in fridays:
        a, e = shut(f) if hours == 1 else ms(f + pd.Timedelta(days=1)), ms(f + pd.Timedelta(days=2 - shift, hours=20))
        x = e + 4 * HOUR
        reopen = shut(f, 2) if hours == 1 and not shift else None
        n = d[(d.v > 0) & (d.t >= e) & (d.t + d.length <= (reopen or x))]
        p0, p1, p2 = last(d, a, a - 4 * HOUR), last(d, e, e - 4 * HOUR), last(d, x, reopen or e)
        if len(n) and np.isfinite([p0, p1]).all() and abs(1e4 * np.log(p1 / p0)) >= MOVE and not np.isfinite(p2):
            LOST[0] += 1                                                      # a trade entered whose exit has no print
        if len(n) and np.isfinite([p0, p1, p2]).all():
            out.append((f, 1e4 * np.log(p1 / p0), 1e4 * (p2 / p1 - 1), 1e4 * (p2 / n.o.iloc[0] - 1)))
    return pd.DataFrame(out, columns=["friday", "drift", "after", "after_next"])


def book(names, fridays, shift=0, move=MOVE):
    """Every drift of `move` bp or more is traded against; bp of the amount, before costs (gross) and after (net)."""
    rows = []
    for name, (hours, cost) in names.items():
        e = events(pd.read_parquet(DATA / f"{name}.parquet"), hours, fridays, shift)
        e = e[e.drift.abs() >= move]
        side = -np.sign(e.drift)
        rows.append(pd.DataFrame({"friday": e.friday, "name": name, "drift": e.drift, "last": side * e.after, "gross": side * e.after_next, "net": side * e.after_next - cost}))
    return pd.concat(rows, ignore_index=True)


def weeks(b, col):
    return b.groupby("friday")[col].mean()


def tstat(x):
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan


def word(gross, net):
    """One-sided 5% bars of Student's law. PAYS: above zero after costs; RETURNS: above zero before costs only; ABSENT: the most the gain before costs can be is under the cost."""
    if len(gross) < ENOUGH:
        return "UNDECIDED"
    bar = student.ppf(.95, len(gross) - 1)
    if tstat(gross) >= bar:
        return "PAYS" if tstat(net) >= bar else "RETURNS"
    return "ABSENT" if tstat(net) <= -bar else "UNDECIDED"


def line(name, x):
    if len(x) < 3:
        return f"{name:58s} {len(x)} week-ends"
    return f"{name:58s} {len(x):3d} week-ends: {x.mean():+6.1f} bp (t {tstat(x):+.2f}, deviation {x.std(ddof=1):.0f}), above zero {np.mean(x > 0):.0%}, worst {x.min():+.0f}, best {x.max():+.0f}, without the best {np.sort(x)[:-1].mean():+.1f}"


def report():
    LOST[0] = 0
    b = book(MAIN, FRESH)
    lost = LOST[0]
    gross, net = weeks(b, "gross"), weeks(b, "net")
    w = word(gross, net)
    out = [f"word: {w}", line("after costs, from the next trade (decides)", net), line("before costs, from the next trade (decides)", gross), line("before costs, from the last trade", weeks(b, "last")), line("costs twice", net * 2 - gross)]
    out += [line(f"  {k} alone, before costs", b[b.name == k].set_index("friday").gross) for k in MAIN]
    out += [line(f"  drift {lab}, after costs", weeks(b[k], "net")) for lab, k in (("10 to 20 bp", b.drift.abs() < 20), ("20 bp and more", b.drift.abs() >= 20))]
    out.append(line("control: the same a day earlier, market shut, before costs", weeks(book(MAIN, FRESH, shift=1), "gross")))
    out.append(f"trades entered whose exit has no print, left out: {lost}")
    two = {k: MAIN[k] for k in MAIN if k.startswith("lighter")}
    out.append(line("Lighter's two on R464's week-ends (April to September)", weeks(book(two, SEEN), "net")))
    rest = {f"lighter_{k}": (1, 0) for k in ("GBPUSD", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "USDKRW")}
    out.append(line("Lighter's six thin pairs, all weeks, before costs", weeks(book(rest, FRESH.union(SEEN)), "gross")))
    old = book({"bitfinex_EUR": (1, 0), "bitfinex_GBP": (1, 0)}, pd.date_range("2020-09-04", "2026-09-25", freq="W-FRI"))
    out.append(line("Bitfinex, euro and pound, since September 2020, before costs", weeks(old, "gross")))
    out += [line(f"  {y}", weeks(old[old.friday.dt.year == y], "gross")) for y in range(2020, 2027)]
    out += [f"  {r.friday:%Y-%m-%d} {r['name']:15s} drift {r.drift:+6.1f}, before costs {r.gross:+6.1f}, after {r.net:+6.1f}" for _, r in b.sort_values(["friday", "name"]).iterrows()]
    return w, out


def frozen():
    want = (LANE / "PREREG.sha256").read_text().split()[0]
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != want:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")


def design():
    """R464's week-ends only for gains; on the unread ones, how many drifts reach the bar and nothing else."""
    x = {k: MAIN[k] for k in MAIN if k.startswith("xyz")}
    b = book(x, SEEN)
    net = weeks(b, "net")
    print(line("trade.xyz, R464's week-ends, after costs, next trade", net), "\n" + line("  before costs", weeks(b, "gross")), "\n" + line("  from the last trade, before costs", weeks(b, "last")), "\n" + line("  control, a day earlier, before costs", weeks(book(x, SEEN, shift=1), "gross")))
    fresh = book(MAIN, FRESH)
    n = fresh.friday.nunique()
    print(f"unread week-ends: {len(FRESH)}; with a drift of {MOVE:.0f} bp or more: {n}; events " + ", ".join(f"{k} {v}" for k, v in fresh.name.value_counts().items()))
    g, rng = weeks(b, "gross"), np.random.default_rng(1401)
    cost = (g - net).mean()
    for share in (1, .5, .25, 0):
        x = pd.Series(g.to_numpy() - (1 - share) * g.mean())
        got = pd.Series([word(x[i], x[i] - cost) for i in rng.integers(0, len(g), (4000, n))]).value_counts(normalize=True)
        print(f"{share:.0%} of the gain before costs is real: " + ", ".join(f"{k} {got.get(k, 0):.0%}" for k in ("PAYS", "RETURNS", "UNDECIDED", "ABSENT")))


if __name__ == "__main__":
    if sys.argv[1:] == ["design"]:
        design()
    elif sys.argv[1:] == ["read"]:
        frozen()
        path = LANE / "results/read.txt"
        if path.exists():
            sys.exit("already read")
        text = "\n".join(report()[1]) + "\n"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        print(text)
    else:
        print(__doc__)
