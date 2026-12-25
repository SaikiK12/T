"""R1419 (M641), `experiments/late_hours_v1/PREREG.md`: the week-end return on the ten trade.xyz share contracts that R462's list left out, one read.
The platform moved the return of their outside price to Monday 04:00 New York on 25 October 2026, so the list of 11 November left them out; their old hour is assumed to be the others' (results/hours.txt, results/clock.txt).

usage: python scripts/run_late_hours.py cost      what their books cost, from the recorder (no price kept)
       python scripts/run_late_hours.py design    the same rule on R462's list, weeks already read: size and power
       python scripts/run_late_hours.py fetch     late.parquet (the ten) and autumn.parquet (R462's list from 15 September), if absent
       python scripts/run_late_hours.py read      the ten contracts, once"""
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
LANE, DATA = ROOT / "experiments/late_hours_v1", ROOT / "data/xyz_4h"
NAMES = "BB BIRD BOT BX DKNG EBAY NCLD SHAZ URNM ZM".split()
FIRST, LAST, MOVE, ENOUGH = "2026-05-01", "2026-10-16", 50., 12            # Fridays; bp of relative move that trades; traded week-ends a word needs
FEE, HEDGE, DEAR = 1.8, 4., 40.                                            # bp: two taker fees; the index contract that hedges, in and out; books dearer than this are not traded
BAR, HOUR = 4 * 3600 * 1000, 3600 * 1000


def fridays():
    import run_xyzwinter as x
    return x.days(FIRST, LAST)


def moves(p, days):
    """One row a week-end and contract, bp: `move` from Friday 20:00 New York (Saturday 00:00 UTC) to Sunday 20:00, then `after`, from the next trade to four hours later.
    A contract counts from seven days after its first candle, with a trade in each of the three bars used."""
    px, out = {c: g.set_index("t") for c, g in p.groupby("coin")}, []
    for f in days:
        s = int(pd.Timestamp(f).value // 10 ** 6) + 24 * HOUR              # Saturday 00:00 UTC
        m = s + 48 * HOUR
        for c, g in px.items():
            if g.index.min() > s - 7 * 24 * HOUR or not all(t in g.index and g.n[t] > 0 for t in (s - BAR, m - BAR, m)):
                continue
            a, b, i = (g.loc[t] for t in (s - BAR, m - BAR, m))
            out.append((pd.Timestamp(f), c, 1e4 * np.log(b.c / a.c), 1e4 * np.log(i.c / i.o)))
    return pd.DataFrame(out, columns=["friday", "coin", "move", "after"])


def table(d, common):
    """Each contract against the middle contract of R462's list, over the same hours."""
    m = common.groupby("friday")[["move", "after"]].median()
    d = d[d.friday.isin(m.index)]
    r = d[["move", "after"]].to_numpy() - m.loc[d.friday].to_numpy()
    return d[["friday", "coin"]].assign(rel=r[:, 0], after=r[:, 1])


def trades(d):
    k = d[d.rel.abs() >= MOVE]
    return k.assign(after=-np.sign(k.rel) * k.after)


def tstat(x):
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std(ddof=1) > 0 else 0.


def word(w):
    """w: one number a week-end."""
    if len(w) < ENOUGH:
        return "UNDECIDED"
    if w.mean() <= 0:
        return "ABSENT"
    return "THERE" if tstat(w) >= student.ppf(.95, len(w) - 1) else "UNDECIDED"


def weeks(k, col="after"):
    return k.groupby("friday")[col].mean()


def line(name, x):
    return (f"{name:58s} {len(x):3d} week-ends: {x.mean():+6.1f} bp (t {tstat(x):+.2f}, deviation {x.std(ddof=1):.0f}), above zero {np.mean(x > 0):.0%}, "
            f"worst {x.min():+.0f}, best {x.max():+.0f}, without the best {x.drop(x.idxmax()).mean():+.1f}")


def slope(d):
    """What follows on the relative move, every contract every week-end; error by week-end (sandwich)."""
    x, y = d.rel.clip(-500, 500).to_numpy(), d.after.to_numpy()
    b = (x @ y) / (x @ x)
    e = pd.Series(x * (y - b * x)).groupby(d.friday.to_numpy()).sum()
    return b, np.sqrt((e ** 2).sum()) / (x @ x)


def report(d, cost):
    k = trades(d)
    w, cheap = weeks(k), k[k.coin.map(cost) <= DEAR]
    net = weeks(cheap.assign(after=cheap.after - cheap.coin.map(cost) - HEDGE))
    b, e = slope(d)
    out = [f"word before costs (decides): {word(w)}; word after costs, contracts that cost {DEAR:.0f} bp or less: {word(net).replace('THERE', 'PAYS')}",
           f"{len(d)} contract-week-ends, {len(k)} trades", line("before costs", w), line("after costs and hedge, the cheap contracts", net) if len(net) > 2 else "after costs: under three week-ends",
           f"slope of what follows on the relative move, all contracts: {b:+.2f} (error {e:.2f}); -1 gives everything back"]
    big = k.groupby("coin").after.sum().idxmax()
    out.append(line(f"  before costs, without {big}, the largest sum", weeks(k[k.coin != big])))
    out.append("  by contract, trades and bp before costs: " + ", ".join(f"{c} {len(g)} {g.after.mean():+.0f}" for c, g in k.groupby("coin")))
    out += [f"  {f:%Y-%m-%d} {g.after.mean():+7.1f}: " + ", ".join(f"{c} {r:+.0f} gave {a:+.0f}" for c, r, a in zip(g.coin, g.rel, g.after)) for f, g in k.groupby("friday")]
    return out


def fetch():
    import time

    import run_xyzwinter as x
    at = lambda s: int(pd.Timestamp(s).value // 10 ** 6)  # noqa: E731
    old = list(pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin)
    for name, coins, since in (("late", NAMES, "2025-10-01"), ("autumn", old, "2026-09-15")):
        if (DATA / f"{name}.parquet").exists():
            continue
        rows = []
        for c in coins:
            rows += x.candles(c, at(since), at("2026-11-09 04:00") - 1)
            time.sleep(.3)
        pd.DataFrame(rows, columns="coin t o h l c v n".split()).to_parquet(DATA / f"{name}.parquet", index=False)


def listed():
    """R462's 76 on weeks already read."""
    a, b = pd.read_parquet(DATA / "seen.parquet"), pd.read_parquet(DATA / "autumn.parquet")
    edge = b.t.min()
    return pd.concat([a[a.t < edge], b]).reset_index(drop=True)


def costs():
    """Median round trip of 1,000 dollars at Sunday 20:00 and Monday 00:00 New York, 15 November to 21 December 2026, plus the fee. Only widths are read."""
    o = []
    for day in pd.date_range("2026-11-15", "2026-12-21", freq="D"):
        if day.dayofweek not in (0, 6):
            continue
        r = subprocess.run(["git", "show", f"origin/claude/xyz-books-data:books/{day:%Y-%m-%d}.csv"], capture_output=True, text=True, cwd=ROOT)
        if r.returncode:
            continue
        t = pd.read_csv(io.StringIO(r.stdout), usecols=["coin", "ts", "buy_1000_bp", "sell_1000_bp"])
        n = pd.to_numeric(t.ts, errors="coerce")
        h = (pd.to_datetime(n, unit="s" if n.max() < 1e11 else "ms", utc=True) if n.notna().all() else pd.to_datetime(t.ts, utc=True)).dt.tz_convert("America/New_York")
        o.append(t.assign(coin=t.coin.str.split(":").str[-1])[((h.dt.dayofweek == 6) & (h.dt.hour == 20)) | ((h.dt.dayofweek == 0) & (h.dt.hour == 0))])
    t = pd.concat(o, ignore_index=True)
    t = t[t.coin.isin(NAMES)]
    return (t.buy_1000_bp + t.sell_1000_bp).groupby(t.coin).median() + FEE


def design():
    d = moves(listed(), fridays())
    print(f"R462's list, {d.friday.nunique()} week-ends; the rule on all of them, each against the middle one:")
    full = table(d, d)
    print("\n".join(report(full, {c: 7.85 for c in full.coin.unique()})[:5]))
    start, rng, out = {"BB": "2026-06-05", "BOT": "2026-07-10", "SHAZ": "2026-07-17", "NCLD": "2026-08-14"}, np.random.default_rng(1419), {1: [], .5: [], .25: [], 0: [], "sign": []}
    names = np.array(sorted(d.coin.unique()))
    whole = -slope(full)[0]
    for _ in range(1000):
        pick = rng.choice(names, len(NAMES), replace=False)
        g = pd.concat([full[(full.coin == c) & (full.friday >= start.get(n, FIRST))] for c, n in zip(pick, NAMES)])
        for part in (1, .5, .25, 0):
            h = g.assign(after=g.after + (1 - part) * whole * g.rel)                # part of the return kept
            w = weeks(trades(h))
            out[part].append((word(w), tstat(w), w.mean()))
        w = weeks(trades(g))
        w = w * rng.choice((-1, 1), len(w))
        out["sign"].append((word(w), tstat(w), w.mean()))
    print("ten contracts drawn from that list, with the start dates of the ten unread ones (1,000 draws):")
    for part, r in out.items():
        r = pd.DataFrame(r, columns=["word", "t", "mean"])
        print(f"  {'the sign of each week-end drawn at random (no effect)' if part == 'sign' else f'{part:.0%} of the seen slope'}: " + ", ".join(f"{v} {np.mean(r.word == v):.0%}" for v in ("THERE", "UNDECIDED", "ABSENT")) + f"; middle t {r.t.median():+.1f}, mean {r['mean'].mean():+.0f} bp")


def read():
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    out = LANE / "results/read.txt"
    if out.exists():
        sys.exit("already read")
    days = fridays()
    text = "\n".join(report(table(moves(pd.read_parquet(DATA / "late.parquet"), days), moves(listed(), days)), json.loads((LANE / "costs.json").read_text()))) + "\n"
    out.write_text(text)
    print(text)


if __name__ == "__main__":
    if sys.argv[1:] == ["cost"]:
        (LANE / "costs.json").write_text(json.dumps(costs().round(1).to_dict(), indent=1) + "\n")
        print((LANE / "costs.json").read_text())
    elif sys.argv[1:] == ["design"]:
        design()
    elif sys.argv[1:] == ["fetch"]:
        fetch()
    elif sys.argv[1:] == ["read"]:
        read()
    else:
        print(__doc__)
