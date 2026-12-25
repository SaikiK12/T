"""R1400: does the balanced week-end return of trade.xyz's stock contracts (R530's rule) exist on the week-ends before those that showed it, December 2025 to April 2026?
Protocol: experiments/xyzwinter_v1/PREREG.md. Four-hour candles only, so three fixed instants: Saturday 00:00, Monday 00:00 and Monday 04:00 UTC.

usage: python scripts/run_xyzwinter.py design    the same instants on the week-ends R462 already read, and the power
       python scripts/run_xyzwinter.py fetch     the winter's candles, once the page is frozen
       python scripts/run_xyzwinter.py read      the answer, once"""
import hashlib
import json
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from xyzwknd_rule import fridays  # noqa: E402

LANE, DATA = ROOT / "experiments/xyzwinter_v1", ROOT / "data/xyz_4h"
FIRST, LAST = "2025-12-05", "2026-04-24"                            # Fridays: the first with ten contracts a week old, the last before R462's
BAR, DAY = 4 * 3_600_000, 86_400_000
MOVE, LEAST, COST = 50.0, 5, 7.85                                   # bp of relative move that trades; contracts needed; bp a round trip (R530's page: 1.8 of fees, 6.05 of book)
OLD_COST = 24.05                                                    # the same with the full fee of 9 bp a side
SIZE, SHARE = 33.7, 2.9                                             # net bp a week-end of the same names on the seen week-ends; gross amount per euro of capital
ENOUGH = 12                                                         # traded week-ends under which no word but UNDECIDED


LOST = [0]


def candles(coin, start, end):
    ask = {"type": "candleSnapshot", "req": {"coin": f"xyz:{coin}", "interval": "4h", "startTime": start, "endTime": end}}
    for k in range(6):
        try:
            r = urllib.request.urlopen(urllib.request.Request("https://api.hyperliquid.xyz/info", json.dumps(ask).encode(), {"Content-Type": "application/json"}), timeout=25)
            return [(coin, x["t"], float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x["v"]), int(x["n"])) for x in json.load(r)]
        except OSError as e:
            err = e
            time.sleep(3 * (k + 1))
    raise err


def moves(p, days):
    """One row a week-end and contract: the week-end's move (bp), then the move from Monday 00:00 to 04:00 UTC from the last trade before it and from the next one.
    A contract counts from seven days after its first candle, with a trade in each of the candles that end at the three instants.
    LOST counts those that had the first two and not the third: known only after the entry."""
    px, out = {c: g.set_index("t") for c, g in p.groupby("coin")}, []
    for f in days:
        s = int(pd.Timestamp(f).value // 10 ** 6)                   # Friday 00:00 UTC
        for c, g in px.items():
            if g.index.min() > s - 6 * DAY:                         # Friday 20:00 New York is Saturday 00:00 or 01:00 UTC
                continue
            ends = [s + d - BAR for d in (DAY, 3 * DAY, 3 * DAY + BAR)]
            ok = [t in g.index and g.n[t] > 0 for t in ends]
            LOST[0] += ok == [True, True, False]
            if not all(ok):
                continue
            a, b, x = (g.loc[t] for t in ends)
            out.append((pd.Timestamp(f), c, 1e4 * np.log(b.c / a.c), 1e4 * (x.c / b.c - 1), 1e4 * (x.c / x.o - 1)))
    return pd.DataFrame(out, columns=["friday", "coin", "move", "after", "after_next"])


def book(d, col="after"):
    """Buy what fell 50 bp or more against the week-end's median move, sell what rose as much, the same amount on each side. Bp of the gross amount, before costs."""
    out = []
    for f, g in d.groupby("friday"):
        rel = g.move - g.move.median()
        up, down = g[col][rel <= -MOVE], -g[col][rel >= MOVE]
        if len(g) >= LEAST and len(up) and len(down):
            out.append((f, len(g), len(up) + len(down), (up.mean() + down.mean()) / 2))
    return pd.DataFrame(out, columns=["friday", "contracts", "trades", "gross"]).set_index("friday")


def tstat(x):
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x))


def word(net, following):
    """net: bp a week-end after costs from the last trade before the hour; following: the same from the next trade."""
    if len(net) < ENOUGH:
        return "UNDECIDED"
    if net.mean() <= 0:
        return "ABSENT"
    if tstat(net) >= student.ppf(.95, len(net) - 1) and following.mean() > 0:
        return "HOLDS"
    return "UNDECIDED"


def line(name, x):
    k = SHARE * 45 / 365
    t, best = (tstat(x), np.sort(x)[:-1].mean()) if len(x) > 2 else (np.nan, np.nan)
    return (f"{name:52s} {len(x):2d} week-ends: {x.mean():+6.1f} bp (t {t:+.2f}, deviation {x.std(ddof=1) if len(x) > 1 else np.nan:.0f}), above zero {np.mean(x > 0):.0%}, worst {x.min():+.0f}, best {x.max():+.0f}, "
            f"without the best {best:+.1f}; {x.mean() * k:+.1f} bp of capital a day, {0.2 * x.mean() * k:+.2f} euros on 2,000")


def report(d):
    b, n = book(d), book(d, "after_next")
    net, following = b.gross.to_numpy() - COST, n.gross.to_numpy() - COST
    w = word(net, following)
    out = [f"word: {w}", line("after costs of 7.85 bp (decides)", net), line("from the next trade", following), line("before costs", net + COST), line("costs twice", net - COST), line("with the old fee of 9 bp a side", net + COST - OLD_COST)]
    winter = b.index < pd.Timestamp("2026-03-06")
    for lab, k in (("entry at 19:00 New York (to 27 February)", winter), ("entry at 20:00 New York (from 6 March)", ~winter), ("week-ends nobody read on any venue (to 20 February)", b.index < pd.Timestamp("2026-02-27")), ("week-ends R465 read on Lighter (from 27 February)", b.index >= pd.Timestamp("2026-02-27"))):
        if k.any():
            out.append(line(lab, net[k]))
    x = d[~d.coin.isin(["MSTR", "COIN", "HOOD", "CRCL", "BMNR", "STRC", "IREN"])]
    out.append(line("without the crypto companies", book(x).gross.to_numpy() - COST))
    part = pd.Series({c: net.mean() - (book(d[d.coin != c]).gross.mean() - COST) for c in d.coin.unique()}).sort_values(ascending=False, key=abs)
    out.append("without one contract, the mean after costs becomes: " + ", ".join(f"{c} {net.mean() - v:+.1f}" for c, v in part.head(5).items()))
    out.append("all contracts, no median taken: the move after against the week-end's move, slope " + f"{np.polyfit(d.move, d.after, 1)[0]:+.3f}")
    out += [f"  {f:%Y-%m-%d} {r.contracts:.0f} contracts, {r.trades:.0f} trades, {r.gross - COST:+.1f}" for f, r in b.iterrows()]
    return w, out


def frozen():
    want = (LANE / "PREREG.sha256").read_text().split()[0]
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != want:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")


def fetch():
    frozen()
    ms = lambda s: int(pd.Timestamp(s).value // 10 ** 6)
    rows = []
    for c in pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin:
        rows += candles(c, ms("2025-10-01"), ms("2026-04-27 04:00") - 1)
        time.sleep(.3)
    p = pd.DataFrame(rows, columns="coin t o h l c v n".split())
    DATA.mkdir(parents=True, exist_ok=True)
    p.to_parquet(DATA / "winter.parquet", index=False)
    print(len(p), "candles,", p.coin.nunique(), "contracts, to", pd.Timestamp(p.t.max(), unit="ms"))


def read(p, folder):
    """Everything is computed before the first line is written; a second call is refused."""
    out = Path(folder) / "read.txt"
    if out.exists():
        sys.exit("already read")
    LOST[0] = 0
    w, text = report(moves(p, days(FIRST, LAST)))
    text.append(f"contracts left out for want of a trade in the last candle, a thing known only after the entry: {LOST[0]}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))
    return w


def days(a, z):
    """The plain week-ends of R462: Friday and Monday are full days in New York."""
    return [w["F"] for w in fridays(date.fromisoformat(a), date.fromisoformat(z))]


def design():
    seen, f = pd.read_parquet(DATA / "seen.parquet"), days("2026-05-01", "2026-09-25")
    from check_wknd_power import balanced_weekends
    e = pd.read_csv(ROOT / "experiments/xyzwknd_v1/results/events.csv")
    g = pd.concat([balanced_weekends(e, k, COST) for k in "AB"])
    for lab, x in (("R530's own hours, R462's 24 week-ends", g), ("  to September", g[g.index < "2026-10-01"]), ("  October and November", g[g.index >= "2026-10-01"])):
        print(line(lab, x.net.to_numpy()), f"; before costs {x.gross.mean():+.1f}")
    print(f"{len(days(FIRST, LAST))} week-ends to read:", " ".join(days(FIRST, LAST)))
    old = "NVDA TSLA PLTR GOOGL AMZN MSFT META AAPL COIN HOOD MSTR INTC AMD ORCL NFLX CRCL MU SNDK RIVN BABA USAR CRWV TSM EWY EWJ".split()
    for lab, p in (("all contracts, week-ends R462 read", seen), ("last winter's 25 contracts", seen[seen.coin.isin(old)])):
        d = moves(p, f)
        for c, k in (("the last trade before", "after"), ("the next trade", "after_next")):
            print(line(f"{lab}, {c}", book(d, k).gross.to_numpy() - COST))
    x = book(moves(seen[seen.coin.isin(old)], f)).gross.to_numpy() - COST
    y = book(moves(seen[seen.coin.isin(old)], f), "after_next").gross.to_numpy() - COST
    rng, n = np.random.default_rng(1400), len(days(FIRST, LAST))
    for share in (1, .5, .25, 0):
        off = (1 - share) * (x.mean() + COST)
        got = pd.Series([word(x[i] - off, y[i] - off) for i in rng.integers(0, len(x), (4000, n))]).value_counts(normalize=True)
        print(f"{share:.0%} of the gain before costs is real: " + ", ".join(f"{k} {got.get(k, 0):.0%}" for k in ("HOLDS", "UNDECIDED", "ABSENT")))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["design"]:
        design()
    elif a == ["fetch"]:
        fetch()
    elif a == ["read"]:
        frozen()
        read(pd.read_parquet(DATA / "winter.parquet"), LANE / "results")
    else:
        print(__doc__)
