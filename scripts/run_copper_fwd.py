"""R1418: copper's week-end move faded on the recorded books of trade.xyz, from the week-end of 13 November 2026.

design: power on the weeks already read. count: how many trades exist (no move, no gain). look 1: the first 12 trades. look 2: the first 24, only after CONTINUE."""
import hashlib
import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_copper_weekend as r  # noqa: E402
from run_xyzwknd_fwd import taker_fee_bp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LANE, BRANCH, NY = ROOT / "experiments" / "copper_weekend_fwd", "origin/claude/xyz-books-data", "America/New_York"
FIRST, LEAST, COIN = "2026-11-13", 20.0, "xyz:COPPER"
SHUT = ("2026-12-25", "2027-01-01", "2027-03-26")       # Fridays on which New York's futures do not trade: no reference price, no trade
LOOKS = {1: (12, .02), 2: (24, .04)}
COLS = ["coin", "ts", "bid", "ask", "buy_5000_bp", "sell_5000_bp"]


def fresh():
    """Fetch the recorder's branch, or stop: an old copy would look like missing week-ends."""
    p = subprocess.run(["git", "-C", str(ROOT), "fetch", "-q", "origin", "+refs/heads/claude/xyz-books-data:refs/remotes/origin/claude/xyz-books-data"], capture_output=True, text=True)
    last = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%ci", BRANCH], capture_output=True, text=True).stdout.strip()
    if p.returncode or not last:
        raise SystemExit(f"the books could not be fetched: {p.stderr[:200]}")
    print("books recorded until", last)


def table(folder, day, cols):
    p = subprocess.run(["git", "-C", str(ROOT), "show", f"{BRANCH}:{folder}/{day:%Y-%m-%d}.csv"], capture_output=True, text=True)
    if p.returncode:
        return pd.DataFrame(columns=cols)
    t = pd.read_csv(io.StringIO(p.stdout), usecols=cols)
    return t[t.coin == COIN]


def books(day):
    return table("books", day, COLS)


def fee(day):
    m = table("markets", day, ["coin", "growthMode", "deployerFeeScale"])
    return 18.0 if m.empty else 2 * taker_fee_bp(m.growthMode.iloc[-1], m.deployerFeeScale.iloc[-1])


def at(t, when):
    """The first record in the hour that starts at `when`, or None."""
    a = when.timestamp() * 1000
    t = t[(t.ts >= a) & (t.ts < a + 3600000)].dropna().sort_values("ts")
    return None if t.empty else t.iloc[0]


def weekend(friday, get=books, charge=fee):
    """(friday, move, given back between the middles, cost of 5,000 dollars in and out with the fee), or None when a record is missing."""
    day = pd.Timedelta(days=1)
    clock = [pd.Timestamp(f"{friday + k * day:%Y-%m-%d} {h}:00", tz=NY) for k, h in ((0, 16), (2, 16), (2, 20))]
    t = pd.concat([x for x in (get(friday + k * day) for k in (0, 2, 3)) if len(x)] or [pd.DataFrame(columns=COLS)])
    a, b, c = (at(t, w) for w in clock)
    if a is None or b is None or c is None:
        return None
    mid = [(x.bid + x.ask) / 2 for x in (a, b, c)]
    move = 1e4 * np.log(mid[1] / mid[0])
    s = -np.sign(move)
    book = b.buy_5000_bp + c.sell_5000_bp if s > 0 else b.sell_5000_bp + c.buy_5000_bp
    return f"{friday:%Y-%m-%d}", move, s * 1e4 * np.log(mid[2] / mid[1]), book + charge(friday + 2 * day)


def trades(last, get=books, charge=fee):
    out, missing = [], []
    for f in pd.date_range(FIRST, last, freq="W-FRI"):
        if f"{f:%Y-%m-%d}" in SHUT:
            continue
        x = weekend(f, get, charge)
        (missing.append(f"{f:%Y-%m-%d}") if x is None else out.append(x))
    t = pd.DataFrame(out, columns=["friday", "move", "back", "cost"])
    return t[t.move.abs() >= LEAST].reset_index(drop=True), missing, len(t)


def changed():
    """First Friday touched by a change of copper's week-end (page, section 3), from change.csv (friday,url,quote), or None."""
    f = LANE / "change.csv"
    return min(pd.read_csv(f).friday) if f.exists() else None


def decide(net, k):
    n, level = LOOKS[k]
    x = np.asarray(net, float)[:n]
    if len(x) < n:
        return None, None
    p = r.p_flip(x)
    if x.mean() <= 0:
        return "STOP", p
    if p <= level and np.sort(x)[:-1].mean() > 0:
        return "PASS", p
    return ("CONTINUE" if k == 1 else "UNDECIDED"), p


def design():
    calm = r.trades(r.candles(r.utc(pd.Timestamp(r.SEEN[0]), 0), r.utc(pd.Timestamp("2026-11-09"), 4)), *r.SEEN)
    rough = r.trades(r.candles(r.utc(pd.Timestamp("2026-01-15"), 0), r.utc(pd.Timestamp("2026-04-13"), 4)), *r.UNREAD)
    sets = {"April to November (calm)": calm, "all 43 week-ends": pd.concat([rough, calm]), "January to April (rough)": rough}
    g = np.random.default_rng(18)
    for name, t in sets.items():
        x = t.back[t.traded].to_numpy() - r.COST
        print(f"{name}: {len(x)} trades on {len(t)} week-ends, net {x.mean():+.1f} bp, deviation {x.std(ddof=1):.0f}")
        for part in (1, .5, .25, 0):
            w = {"PASS at 12": 0, "PASS at 24": 0, "STOP": 0, "UNDECIDED": 0}
            for _ in range(600):
                y = part * x.mean() + (x - x.mean())[g.integers(0, len(x), 24)]
                a = decide(y, 1)[0]
                b = decide(y, 2)[0] if a == "CONTINUE" else None
                w["PASS at 12" if a == "PASS" else "STOP" if "STOP" in (a, b) else "PASS at 24" if b == "PASS" else "UNDECIDED"] += 1
            print(f"  {part:.0%} of the gain: " + ", ".join(f"{k} {v / 6:.0f}%" for k, v in w.items()))


def look(k):
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        raise SystemExit("the page is not the frozen one")
    out, before = LANE / "results" / f"look_{k}.txt", LANE / "results" / "look_1.txt"
    if out.exists():
        raise SystemExit("already read")
    if k == 2 and not (before.exists() and "word: CONTINUE" in before.read_text()):
        raise SystemExit("the first look did not say CONTINUE")
    fresh()
    t, missing, n = trades(pd.Timestamp.now(tz="UTC").tz_localize(None) - pd.Timedelta(days=4))
    need, _ = LOOKS[k]
    since = changed()
    if since:
        t = t[t.friday < since]
    if len(t) < need:
        raise SystemExit(f"{len(t)} trades{f' before the change of {since}' if since else ''}, the look needs {need}")
    t = t.iloc[:need]
    t["net"] = t.back - t.cost
    word, p = decide(t.net, k)
    x = t.net.to_numpy()
    s = (f"word: {word} (p {p:.4f})\n{need} trades from {t.friday.iloc[0]} to {t.friday.iloc[-1]}; week-ends without a record: {missing or 'none'}\n"
         f"net {x.mean():+.1f} bp a trade (deviation {x.std(ddof=1):.0f}), before costs {t.back.mean():+.1f}, cost {t.cost.mean():.1f}, twice the cost {(t.back - 2 * t.cost).mean():+.1f}, "
         f"three times {(t.back - 3 * t.cost).mean():+.1f}\nahead {np.mean(x > 0):.0%}, worst {x.min():+.0f}, best {x.max():+.0f}, without the best {np.sort(x)[:-1].mean():+.1f}\n{t.round(1).to_string(index=False)}\n")
    out.write_text(s)
    print(s)


def count():
    fresh()
    t, missing, n = trades(pd.Timestamp.now(tz="UTC").tz_localize(None) - pd.Timedelta(days=4))
    print(f"{len(t)} trades on {n} week-ends since {FIRST}; without a record: {missing or 'none'}; looks at 12 and 24 trades")


if __name__ == "__main__":
    {"design": design, "count": count}[sys.argv[1]]() if len(sys.argv) == 2 else look(int(sys.argv[2]))
