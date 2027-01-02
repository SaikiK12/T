"""R1433 (M655), `experiments/lighter_quoters_v1/PREREG.md`: what is a served waiting order worth a few minutes later on Lighter's rewarded markets, for everybody who leaves small orders there?
Reads the files of `claude/lighter-quoters-data` (scripts/record_lighter_quoters.py). Sums only, never an account. The weekly prize is left out: R1432 found it worth 0.3 bp of capital a day to the middle small account.

usage: python scripts/run_lighter_served.py design DIR     29 December 2026, one day: checks the units and the power, no word
       python scripts/run_lighter_served.py read DIR       30 December 2026 to 18 January 2027, once
       (DIR: git archive origin/claude/lighter-quoters-data | tar -x -C DIR)"""
import hashlib
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments/lighter_quoters_v1"
SMALL, OURS, EURO = 10_000., 2_000., 1.                                          # dollars resting on average, for "small"; dollars we would leave resting; euros a day under which it is not worth it
DAYS = {"design": ("2026-12-29", "2026-12-29"), "read": ("2026-12-30", "2027-01-18")}
MAIN = "m300"                                                                    # the middle price five minutes later decides
LEAST = 240                                                                      # whole hours heard, of 480: fewer gives no word
TIMES = ("e0", "m10", "m60", "m300", "m1800")


def load(folder, first, last):
    """Two tables, one line for an account in an hour of a market: its fills, and the dollars it had resting on average (both sides, up to 50 bp from the best price)."""
    fills, book, hours = [], [], 0
    for d in sorted(Path(folder).iterdir()):
        if d.is_dir() and first <= d.name <= last:
            for f in sorted(d.glob("*.fills.csv.gz")):
                h = f"{d.name}T{f.name[:2]}"
                fills.append(pd.read_csv(f).assign(day=d.name, hour=h))
                b = pd.read_csv(f.with_name(f.name.replace("fills", "book")))
                book.append(b.assign(usd=b.usd / b.snaps).groupby(["market", "account"], as_index=False).usd.sum().assign(day=d.name, hour=h))
                hours += 1
    return pd.concat(fills, ignore_index=True), pd.concat(book, ignore_index=True), hours


def small(book, most=SMALL):
    """Accounts whose resting dollars, all markets together, averaged over the hours in which they rested, are `most` or less."""
    r = book.groupby(["account", "hour"]).usd.sum().groupby("account").mean()
    return r[r <= most]


def worth(x, col=MAIN):
    """bp a served dollar: what the fills were worth at the later middle price, less the fee."""
    return (x[col].sum() - x.fee.sum()) / x.usd.sum() * 1e4


def draws(x, by, col=MAIN, n=4000, seed=1433):
    """The same number with accounts (or days) drawn again, each with all its fills."""
    g = x.assign(v=x[col] - x.fee).groupby(by)[["v", "usd"]].sum().to_numpy()
    r = np.random.default_rng(seed)
    s = np.concatenate([g[r.integers(0, len(g), (min(100, n - i), len(g)))].sum(1) for i in range(0, n, 100)])   # by hundreds: the whole table would not fit in memory
    return s[:, 0] / s[:, 1] * 1e4


def judge(x, rest, hours):
    """The word, on x: waiting fills of the small accounts; rest: their resting dollars by account and hour."""
    net = worth(x)
    (low, up), (dlow, dup) = (np.quantile(draws(x, by), [.05, .95]) for by in ("account", "day"))
    v = (x[MAIN] - x.fee).groupby(x.account).sum()
    without = worth(x[~x.account.isin(v.nlargest(5).index)])
    speed = x.usd.sum() / hours * 24 / (rest.usd.sum() / hours)                  # dollars served a day for each dollar resting
    euros = OURS * speed * net / 1e4
    word = "LOSES" if max(up, dup) < 0 else "PAYS" if min(low, dlow) > 0 and without > 0 and euros >= EURO else "TOO SMALL" if min(low, dlow) > 0 and without > 0 else "UNDECIDED"
    return dict(word=word, net=net, low=min(low, dlow), up=max(up, dup), without=without, speed=speed, euros=euros)


def report(folder, what):
    fills, book, hours = load(folder, *DAYS[what])
    s = small(book)
    w = fills[fills.role == "M"]
    x, rest = w[w.account.isin(s.index)], book[book.account.isin(s.index)]
    print(f"{hours} hours heard, {fills.day.nunique()} days, {fills.market.nunique()} markets; {w.account.nunique()} accounts were served while waiting, {x.account.nunique()} of them small; the small ones are {x.usd.sum() / w.usd.sum():.1%} of the {w.usd.sum():,.0f} dollars served")
    j = judge(x, rest, hours)
    if what == "read":
        j["word"] = j["word"] if hours >= LEAST else f"none, {hours} hours heard of the {LEAST} needed"
        print(f"{j['word']}: {j['net']:+.2f} bp a served dollar (bounds {j['low']:+.2f} to {j['up']:+.2f}); without the five accounts that made most {j['without']:+.2f}")
        print(f"  {j['speed']:.1f} dollars served a day for each dollar resting: {j['euros']:+.2f} a day on {OURS:,.0f}")
        for c in TIMES:
            print(f"  {c}: {worth(x, c):+.2f}")
        cross = fills[(fills.role == "T") & fills.account.isin(s.index)]
        print(f"  when the same accounts cross: {worth(cross):+.2f} bp on {cross.usd.sum() / x.usd.sum():.0%} of the dollars; the large waiting accounts {worth(w[~w.account.isin(s.index)]):+.2f}")
        for k, g in x.groupby(pd.read_csv(LANE / "markets.csv").set_index("symbol").kind.reindex(x.market.str.replace("/", "_")).to_numpy()):
            print(f"  {k}: {worth(g):+.2f} on {g.usd.sum() / x.usd.sum():.0%}")
        v = pd.Series(draws(x, "account"))
        print(f"  the middle account {((x[MAIN] - x.fee).groupby(x.account).sum() / x.usd.groupby(x.account).sum() * 1e4).median():+.2f}; seen error by account {v.std():.2f}")
    else:
        print(f"no word; error of one day by account {draws(x, 'account').std():.2f} bp a served dollar; {j['speed']:.1f} dollars served a day for each dollar resting; share of the dollars served to the five largest small accounts {x.groupby('account').usd.sum().nlargest(5).sum() / x.usd.sum():.0%}")


def read(folder, lane=LANE, now=None):
    out = Path(lane) / "results/read.txt"
    if out.exists():
        sys.exit("already read once")
    if (now or pd.Timestamp.now("UTC")).strftime("%Y-%m-%d") <= DAYS["read"][1]:
        sys.exit("not before 19 January 2027")
    if hashlib.sha256((Path(lane) / "PREREG.md").read_bytes()).hexdigest() != (Path(lane) / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page changed after its freeze")
    with redirect_stdout(StringIO()) as text:
        report(folder, "read")
    out.parent.mkdir(exist_ok=True)
    out.write_text(text.getvalue())
    print(text.getvalue(), end="")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in DAYS:
        sys.exit(__doc__)
    read(sys.argv[2]) if sys.argv[1] == "read" else report(sys.argv[2], "design")
