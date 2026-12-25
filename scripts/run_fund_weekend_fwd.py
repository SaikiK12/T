"""R1408 (M633), `experiments/fund_weekend_fwd/PREREG.md`: a fund worth a fixed multiple of a contract listed beside it, when New York is shut, at the books a robot records every hour (branch claude/xyz-books-data).
Two platforms open to a French resident: trade.xyz on Hyperliquid, and Lighter (no fee). Eight pairs.

usage: python scripts/run_fund_weekend_fwd.py check | power | look 1|2|3"""
import hashlib
import io
import json
import subprocess
import sys
from datetime import UTC, datetime
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_fwd as q  # noqa: E402  (R1404's readers of trade.xyz's records, frozen)

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments/fund_weekend_fwd"
PAIRS = [("xyz", "MUU", "MU", 2), ("xyz", "SNXX", "SNDK", 2), ("xyz", "KORU", "EWY", 3), ("xyz", "SOXS", "SOXL", -1), ("xyz", "TQQQ", "XYZ100", 3),
         ("lighter", "KORU", "EWY", 3), ("lighter", "SOXS", "SOXL", -1), ("lighter", "TQQQ", "QQQ", 3)]
SHUT = pd.to_datetime(["2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05"])
EARLY = pd.to_datetime(["2026-11-27", "2026-12-24"])                         # New York closed at 13:00
BAR, WAIT, FIRST = 2, 120, "2026-11-16"                                       # times the cost; hours an exit may wait; first reopening read
LOOKS = {1: ("2027-02-08", "2027-02-09", .01), 2: ("2027-05-10", "2027-05-11", .02), 3: ("2027-08-09", "2027-08-10", .025)}   # last reopening, day from which it may be read, one-sided level
ENOUGH, CASH = 10, 1.21


def closures(last, first=FIRST):
    """Every stretch of more than one night between two sessions of New York: the last session, the next one."""
    days = [d for d in pd.bdate_range("2026-11-02", last) if d not in SHUT]
    return [(p, d) for p, d in zip(days, days[1:]) if d >= pd.Timestamp(first) and d - p > pd.Timedelta("1D")]


@cache
def lighter(d):
    r = subprocess.run(["git", "show", f"{q.BRANCH}:lighter/books/{d}.csv"], capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        return None
    x = pd.read_csv(io.StringIO(r.stdout))
    return x.assign(hour=pd.to_datetime(x.ts, unit="ms").dt.floor("h"))


def quote(venue, coin, hour, big=False):
    """The book in that UTC hour: middle, and the cost in bp of buying and of selling 1,000 dollars (`big`: 5,000 on trade.xyz, 10,000 on Lighter). A missing cost is not a number; None without a record."""
    if venue == "xyz":
        r, size = q.seen(coin, hour), ("buy_5000_bp", "sell_5000_bp") if big else ("buy_1000_bp", "sell_1000_bp")
    else:
        x = lighter(f"{hour:%Y-%m-%d}")
        x = None if x is None else x[(x.symbol == coin) & (x.hour == hour)]
        r, size = x.iloc[0] if x is not None and len(x) else None, ("buy_10k_bp", "sell_10k_bp") if big else ("buy_1k_bp", "sell_1k_bp")
    return None if r is None or not np.isfinite(r.bid + r.ask) else {"mid": (r.bid + r.ask) / 2, "buy": r[size[0]], "sell": r[size[1]]}


def fee(venue, coin, hour):
    return q.fee(coin, hour) if venue == "xyz" else 0.


def paid(venue, coin, hours):
    """What a purchase pays over those hours, bp. Lighter's payments are not in the records: zero."""
    return q.funding(coin, hours) if venue == "xyz" else 0.


def trade(pair, last, opens, early=0):
    """One pair, one closure. None without the four records it needs before the trade. bp of one dollar over both legs. `early`: hours between the decision and the entry."""
    venue, fund, share, times = pair
    close, night = q.utc(last + pd.Timedelta(hours=13 if last in EARLY else 16)), q.utc(last + pd.Timedelta(hours=20))
    enter, leave = q.utc(opens - pd.Timedelta(hours=8)), q.utc(opens)
    c0, r = quote(venue, share, close, True), [quote(venue, c, night, b) for c, b in ((fund, False), (share, True))]
    e, s = ([quote(venue, c, h, b) for c, b in ((fund, False), (share, True))] for h in (enter, enter - pd.Timedelta(hours=early)))
    fees = [fee(venue, c, enter) for c in (fund, share)]
    if None in (c0, *r, *e, *s, *fees):
        return None
    a = r[1]["mid"] / c0["mid"] - 1
    m = times * (1 + a) / (1 + times * a)                                     # the multiple seen from 20:00: the fund is reset at the close
    w = np.array([1., -m]) / (1 + abs(m))
    drift = 1e4 * float(w @ [y["mid"] / x["mid"] - 1 for x, y in zip(r, s)])
    side = -np.sign(drift) * np.sign(w)
    cost = sum(abs(k) * (2 * f + i["buy"] + i["sell"]) for k, f, i in zip(w, fees, e))
    row = {"day": opens, "pair": f"{venue} {fund}/{share}", "drift": drift, "cost": cost, "traded": bool(abs(drift) >= BAR * cost)}   # a cost that is not a number never trades
    if not row["traded"]:
        return row
    for late in range(WAIT):
        o = [quote(venue, c, leave + pd.Timedelta(hours=late), b) for c, b in ((fund, False), (share, True))]
        if None not in o and np.isfinite([x["sell" if d > 0 else "buy"] for x, d in zip(o, side)]).all():
            break
    else:
        return row | {"price": np.nan, "net": np.nan}
    hours, price, net = pd.date_range(enter, leave + pd.Timedelta(hours=late - 1), freq="h"), 0., 0.
    for c, k, d, f, i, x in zip((fund, share), np.abs(w), side, fees, e, o):
        got, back = i["mid"] * (1 + d * i["buy" if d > 0 else "sell"] / 1e4), x["mid"] * (1 - d * x["sell" if d > 0 else "buy"] / 1e4)
        price += k * d * 1e4 * (x["mid"] / i["mid"] - 1)
        net += k * (d * 1e4 * (back / got - 1) - 2 * f - d * paid(venue, c, hours))
    return row | {"price": price, "net": net, "late": late}


def table(last, **how):
    r = [trade(p, a, b, **how) for a, b in closures(last) for p in PAIRS]
    return pd.DataFrame([x for x in r if x], columns=["day", "pair", "drift", "cost", "traded", "price", "net", "late"])


def nights(b, col="net"):
    """A closure's number: the plain mean of its trades."""
    return b[b.traded & b.net.notna()].groupby("day")[col].mean()


def word(x, look):
    """R1406's words. PAYS: above zero after everything, by the look's own bar. FADED: from the second look, a mean at or under zero. CONTINUE, or UNDECIDED at the last look, otherwise."""
    if len(x) >= ENOUGH:
        if q.tstat(x) >= student.ppf(1 - LOOKS[look][2], len(x) - 1):
            return "PAYS"
        if look > 1 and x.mean() <= 0:
            return "FADED"
    return "CONTINUE" if look < 3 else "UNDECIDED"


def line(name, x):
    return f"{name:44s} {len(x):3d} closures" + (f": {x.mean():+6.1f} bp (t {q.tstat(x):+.2f}), middle {x.median():+.1f}, above zero {np.mean(x > 0):.0%}, best {x.max():+.0f}, worst {x.min():+.0f}, skew {x.skew():+.1f}" if len(x) > 3 else "")


def check():
    """Presence of the records and costs, no price: closures to today."""
    last = f"{datetime.now(UTC):%Y-%m-%d}"
    for v, f, s, _ in PAIRS:
        n, c = [0, 0, 0], []
        for a, b in closures(last):
            hs = (q.utc(a + pd.Timedelta(hours=20)), q.utc(b - pd.Timedelta(hours=8)), q.utc(b))
            got = [[quote(v, k, h, g) for k, g in ((f, False), (s, True))] for h in hs]
            n = [i + (None not in g) for i, g in zip(n, got)]
            if None not in got[1]:
                c.append((sum(k * (g["buy"] + g["sell"] + 2 * (fee(v, x, hs[1]) or 0)) for k, g, x in zip((1, abs(_)), got[1], (f, s)))) / (1 + abs(_)))
        print(f"{v:8s}{f}/{s}: of {len(closures(last))} closures, both books at the reference {n[0]}, the entry {n[1]}, the exit {n[2]}; cost there and back, middle {np.nanmedian(c) if c else np.nan:.1f} bp, dearest {np.nanmax(c) if c else np.nan:.1f}")


def power(runs=4000):
    """Chance of each word when a closure's gain before costs is a share of what MEXC gave from August to November 2026 (its closures drawn at random), at the costs seen here."""
    import run_fund_weekend as f
    a, _ = f.load()
    b = f.table(a, {k: pd.Series({u: float(m)}) for k, (u, m) in f.EXACT.items()}, f.FRIDAYS_A, f.SIDE_A, None, True)
    g = f.weekends(b, "gross")
    g = g[g.index >= "2026-08-01"]
    n = [len(closures(LOOKS[k][0])) for k in LOOKS]
    print(f"closures at each look {n}; MEXC since August: {len(g)} week-ends, {g.mean():+.1f} bp before costs, spread {g.std():.1f}")
    rng = np.random.default_rng(1408)
    for cost in (4., 6.):
        for share in (1, .5, 0):
            end = []
            for _ in range(runs):
                x = pd.Series(g.to_numpy()[rng.integers(len(g), size=n[-1])] - g.mean() + share * g.mean() - cost + rng.normal(0, 5, n[-1]))
                for k in (1, 2, 3):
                    w = word(x[:n[k - 1]], k)
                    if w != "CONTINUE":
                        break
                end.append((w, k))
            e = pd.DataFrame(end, columns=["w", "k"])
            print(f"cost {cost:.0f}, share of MEXC's gain {share}: true gain {share * g.mean() - cost:+.1f}: PAYS by look 1, 2, 3 " + ", ".join(f"{((e.w == 'PAYS') & (e.k <= k)).mean():.0%}" for k in (1, 2, 3)) + f"; FADED {(e.w == 'FADED').mean():.0%}; UNDECIDED {(e.w == 'UNDECIDED').mean():.0%}")


def look(n):
    last, since, _ = LOOKS[n]
    if f"{datetime.now(UTC):%Y-%m-%d}" < since:
        sys.exit(f"look {n} opens on {since}")
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")
    path, before = LANE / f"results/look{n}.txt", LANE / f"results/look{n - 1}.txt"
    if path.exists():
        sys.exit("already read")
    if n > 1 and (not before.exists() or before.read_text().splitlines()[0].endswith("FADED")):
        sys.exit(f"look {n - 1} is missing or said FADED")
    if q.day("books", last) is None or lighter(last) is None:
        sys.exit("the last reopening is not here: git fetch origin claude/xyz-books-data")
    b, x = table(last), None
    t, x, every = b[b.traded], nights(b), closures(last)
    span = (every[-1][1] - every[0][0]).days
    out = [f"look {n}, reopenings to {last}: {word(x, n)}", line("after everything (decides)", x), line("the middles alone, before costs", nights(b, "price")),
           f"{len(t)} trades in {len(x)} of {len(every)} closures, {int(t.net.isna().sum())} without an exit; drift {t.drift.abs().mean():.1f}, cost {t.cost.mean():.1f}; one dollar of legs in every trade, a calendar day: {t.net.sum() / span:+.2f} bp of the capital, {.2 * t.net.sum() / span:+.2f} euro on 2,000 (cash {CASH} and 0.24); most legs at once {t.groupby('day').size().max() if len(t) else 0}"]
    if len(x) > 4:
        out.append(line("without the best closure", x.drop(x.idxmax())))
    out += [line(k, nights(b[y])) for k, y in (("trade.xyz", b.pair.str.startswith("xyz")), ("Lighter", b.pair.str.startswith("lighter")), ("holiday closures (HOLI1)", b.day.isin([d for p, d in every if (d - p).days != 3])))]
    out.append(line("decided one hour earlier (control)", nights(table(last, early=1))))
    out += [f"  {d:%Y-%m-%d} {p:22s} drift {g:+7.1f}, cost {c:5.1f}, middles {m:+7.1f}, after everything {z:+7.1f}" for d, p, g, c, m, z in t[["day", "pair", "drift", "cost", "price", "net"]].itertuples(index=False)]
    path.write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    if sys.argv[1:] in (["check"], ["power"]):
        globals()[sys.argv[1]]()
    elif len(sys.argv) == 3 and sys.argv[1] == "look" and sys.argv[2] in "123":
        look(int(sys.argv[2]))
    else:
        print(__doc__)
