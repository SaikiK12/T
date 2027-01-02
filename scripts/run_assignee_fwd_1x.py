"""R1459, forward companion of R1435: the same volunteer, never more than 2,000 dollars held.

R1435's program is imported unchanged. The only change is the hold: 2,000 dollars, first come first served,
a lot skipped when it would take the dollars still unsold over the cap. At a hold of 4,000 with the frozen
cut, the wrapper matches R1435.

usage: python scripts/run_assignee_fwd_1x.py count     lots and dollars by week, never a price after a lot
                                          look      once, from 2 April 2027
                                          same      made-up lots: hold 4,000 with the frozen cut equals R1434's cap_open
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(R), str(R / "scripts")]
from lab.prereg import verify  # noqa: E402
import run_assignee as a  # noqa: E402
import run_assignee_fwd as f  # noqa: E402

LANE = R / "experiments/assignee_fwd_1x"
HOLD, FROZEN_HOLD = 2000.0, 4000.0
CASH_EUR = 0.24
USD_PER_EUR = 1.0585                                             # ECB euro reference rate, 31 December 2026
FX_SOURCE = "ECB euro reference rate, 31 December 2026, 1.0585 USD per EUR"
FEE_SIDE_23 = 46.0                                               # 23 bp a side, in and out
DAY = 86400


def skip_hold(q, limit=HOLD):
    """First come first served. A lot whose dollars would take held dollars over `limit` is skipped."""
    if q is None or not len(q):
        return q.iloc[0:0].copy() if q is not None else q
    q = q.sort_values("t0", kind="stable").reset_index(drop=True)
    keep = []
    for e in q.itertuples():
        held = sum(p for p, t in keep if t > e.t0)
        take = float(e.part) if e.part > 0 and held + float(e.part) <= limit + 1e-9 else 0.0
        keep.append((take, e.end))
    q = q.assign(part=[p for p, _ in keep])
    return q[q.part > 0].reset_index(drop=True)


def frozen_hold(q, limit=FROZEN_HOLD):
    """R1434's cut, imported unchanged."""
    return a.cap_open(q, limit)


def hold(q, limit=HOLD, policy="skip"):
    return frozen_hold(q, limit) if policy == "cut" else skip_hold(q, limit)


def money_at(q, fee):
    return q.part * (q.ask - fee - q.after) / 1e4


def frozen_page(lane=LANE):
    sha = verify(lane / "PREREG.md")
    seal = {"PREREG.md": (lane / "PREREG.sha256").read_text().split()[0]}
    bad = [n for n, h in seal.items() if hashlib.sha256((lane / n).read_bytes()).hexdigest() != h]
    inputs = lane / "inputs.json"
    if inputs.exists():
        bad += [n for n, h in json.loads(inputs.read_text()).items() if hashlib.sha256((R / n).read_bytes()).hexdigest() != h]
    if bad:
        sys.exit("changed since the freeze: " + ", ".join(bad))
    return sha


def with_hold(limit, policy, fn):
    old = a.cap_open
    a.cap_open = lambda x, limit=limit, policy=policy: hold(x, limit, policy)
    try:
        return fn()
    finally:
        a.cap_open = old


def report_lines(every, bare, first, last, fee=a.FEE):
    x = a.cap_open(every.assign(after=every[f"after{a.WAIT}"], end=every[f"end{a.WAIT}"]))
    if not len(x):
        return ["no lot"], None
    m = money_at(x, fee)
    d, mean, t = a.score(x.day, m, pd.Timestamp(first), pd.Timestamp(last))
    wo = min(m.sum() - m.nlargest(5).sum(), d.sum() - d.max())
    lines = [
        f"PRIMARY, hold applied; sold {a.WAIT} s after: {len(x)} lots on {x.day.nunique()} days, {x.part.sum():,.0f} $ taken; "
        f"{mean:+.2f} $ a day (t {t:+.2f}); worst day {d.min():+.2f}, best day {d.max():+.2f}; "
        f"without the five best lots {(m.sum() - m.nlargest(5).sum()) / len(d):+.2f} a day, "
        f"without the best day {(d.sum() - d.max()) / len(d):+.2f}",
        "WORD: " + a.word(len(x), mean, t, wo, d.min()),
        "by month: " + " ".join(f"{k} {v:+.1f}" for k, v in d.groupby(d.index.str[:7]).sum().items()),
    ]
    return lines, (x, m, d, mean, t, wo)


def side_costs(x, d, first, last):
    out = []
    for name, fee in (("costs x1 (10 bp)", 10.0), ("costs x2 (20 bp)", 20.0), ("costs x3 (30 bp)", 30.0),
                      ("23 bp a side (46 bp in and out)", FEE_SIDE_23)):
        m = money_at(x, fee)
        _, mean, t = a.score(x.day, m, pd.Timestamp(first), pd.Timestamp(last))
        eur = mean / USD_PER_EUR
        out.append(f"{name}: {mean:+.2f} USD a day (t {t:+.2f}); {eur:+.2f} EUR a day beside cash {CASH_EUR:.2f} EUR ({FX_SOURCE})")
    return out


def answer(folders, first, last, limit=HOLD, policy="skip"):
    def run():
        rows, trades = f.store(folders)
        a.A, a.B = first, last
        start, stop = (pd.Timestamp(t, unit="s").strftime("%Y-%m-%d") for t in (first, last - 1))
        q = f.lots(rows, trades, a.CAP)
        every, asks = f.follow(q, start, stop, 1e9)
        every = f.sell(every, trades)
        bare = f.sell(f.follow(f.lots(rows, trades, a.CAP, False), start, stop, 1e9)[0], trades)
        lines, packed = report_lines(every, bare, start, stop)
        extra = []
        if packed:
            x, m, d, mean, t, wo = packed
            extra = side_costs(x, d, start, stop)
            extra.append(f"beside cash: {mean:+.2f} USD a day, {mean / USD_PER_EUR:+.2f} EUR a day against {CASH_EUR:.2f} EUR ({FX_SOURCE})")
        head = (f"== hold {limit:,.0f} dollars, {policy}, up to {a.CAP:,.0f} dollars a lot\n"
                f"asks: " + " ".join(f"{w[5:]}:{k:.0f}" for w, k in asks.items()))
        return head + "\n" + "\n".join(lines + extra)
    return with_hold(limit, policy, run)


def count():
    frozen_page()
    rows, trades = f.store([(f.DATA, f.WARM, f.END)])
    q = f.lots(rows, trades)
    start, stop = (pd.Timestamp(t, unit="s").strftime("%Y-%m-%d") for t in (f.START, f.END - 1))
    x, asks = f.follow(q, start, stop)
    now = pd.Timestamp(pd.read_parquet(f.DATA / "hours.parquet").t.max(), unit="s").strftime("%Y-%m-%d")
    return "\n".join(
        f"{w}: ask {k:.0f}, {int((x.day.map(f.monday) == w).sum())} lots, {x.part[x.day.map(f.monday) == w].sum():,.0f} $"
        for w, k in asks.items() if w <= now
    )


def look():
    if dt.datetime.now(dt.timezone.utc).timestamp() < f.END + DAY:
        sys.exit("not before 2 April 2027")
    sha, out = frozen_page(), LANE / "results/look.txt"
    if out.exists():
        sys.exit("already read: " + out.read_text())
    h = pd.read_parquet(f.DATA / "hours.parquet")
    absent = 2 * (f.END - f.WARM) // 3600 - len(h)
    if h.t.max() < f.END - 3600:
        sys.exit("the last hours are missing: run R1435 fetch")
    text = (f"page {sha[:12]}; hours absent from Kraken's record: {absent} of {2 * (f.END - f.WARM) // 3600}\n"
            + answer([(f.DATA, f.WARM, f.END)], f.START, f.last_day()))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n")
    return text


def same():
    """Made-up overlapping lots: hold 4,000 with the frozen cut equals cap_open."""
    q = pd.DataFrame(dict(t0=[0, 1000, 2000, 3000, 9001], end=[9000, 9001, 9001, 9001, 9999],
                          part=[1500.0, 1500.0, 1500.0, 1500.0, 1500.0],
                          ask=[23.0] * 5, after=[0.0] * 5, day=["2026-10-01"] * 5))
    got, want = hold(q, FROZEN_HOLD, "cut"), a.cap_open(q, FROZEN_HOLD)
    cols = ["t0", "end", "part"]
    if list(got[cols].itertuples(index=False, name=None)) != list(want[cols].itertuples(index=False, name=None)):
        sys.exit("hold 4,000 with the frozen cut differs from cap_open")
    return "same: hold 4,000 with the frozen cut equals cap_open"


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "count":
        print(count())
    elif what == "look":
        print(look())
    elif what == "same":
        print(same())
    else:
        sys.exit(__doc__)
