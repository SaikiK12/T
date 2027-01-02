"""In-sample only: R1434 autumn (1 October to 27 December 2026), already read. Never opens 28 December 2026 or later.

Rebuilds BTC and ETH assignment rows from Kraken's public record of that spent window, then:
- how often the 2,000-dollar hold cap binds against R1434's 4,000-dollar cut;
- how often a held lot meets a weekend resting-order window already opened by R1422 or R1447.

usage: python scripts/assignee_fwd_1x_insample.py fetch [seconds]
       python scripts/assignee_fwd_1x_insample.py report
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(R), str(R / "scripts")]
from lab.prereg import verify  # noqa: E402
from lab import sealed  # noqa: E402
import run_assignee as a  # noqa: E402
import run_assignee_fwd as f  # noqa: E402
import run_assignee_fwd_1x as x  # noqa: E402

DATA = R / "data/kraken_assign_1x_insample"
A, B = 1790812800, 1798416000                                 # 1 October 2026 00:00 to 28 December 2026 00:00 UTC
SEALED_FROM = 1798416000                                     # 28 December 2026 00:00 UTC: nothing from here on
# R1422 autumn Fridays whose weekends overlap R1434, and R1447 Saturdays. December weekends of R1434 were not opened by those pages.
R1422_FRIDAYS = ("2026-10-02", "2026-10-09", "2026-10-16", "2026-10-23", "2026-10-30", "2026-11-06")
R1447_SATURDAYS = ("2026-11-14", "2026-11-21", "2026-11-28")
CASH = 0.24


def guard():
    verify(R / "experiments/assignee_fwd_1x/PREREG.md")
    if B > SEALED_FROM or A >= SEALED_FROM:
        sys.exit("refusing a window that meets the sealed dates")
    names = sealed.open_only("kraken", list(a.DEEP))
    if set(names) != set(a.DEEP):
        sys.exit("BTC or ETH is reserved")


def hours_btc_eth():
    DATA.mkdir(parents=True, exist_ok=True)
    path = DATA / "hours.parquet"
    if path.exists():
        return pd.read_parquet(path)
    o = []
    for c in a.DEEP:
        t = A
        while t < B:
            to = min(t + 7 * 86400, B) - 3600
            v = a.ask_json(f"{a.API}/charts/v1/analytics/{c}/liquidation-volume?since={t}&to={to}&interval=3600")["result"]
            o += [(c, int(s), float(q), float(q) * f.PX[c]) for s, q in zip(v["timestamp"], v["data"]) if A <= s < B]
            t += 7 * 86400
    h = pd.DataFrame(o, columns=["coin", "t", "q", "usd"]).drop_duplicates(["coin", "t"])
    if (h.t >= SEALED_FROM).any() or (h.t < A).any():
        sys.exit("hours outside the spent window")
    h.to_parquet(path, index=False)
    return h


def fetch(limit):
    guard()
    hours_btc_eth()
    a.DATA, a.A, a.B = DATA, A, B
    a.fetch(limit)


def prepared():
    guard()
    a.DATA, a.A, a.B = DATA, A, B
    n, q = a.table(True)
    q = q[q.coin.isin(a.DEEP) & (q.before <= a.GAP)].reset_index(drop=True)
    if len(q) and ((q.t0 < A * 1000) | (q.t0 >= B * 1000)).any():
        sys.exit("a lot sits outside the spent window")
    return n, q


def weekend_windows():
    out = []
    for friday in R1422_FRIDAYS:
        start = pd.Timestamp(friday) + pd.Timedelta(days=1)          # Saturday 00:00 UTC
        end = start + pd.Timedelta(days=2, hours=4)                  # Monday 04:00 UTC
        out.append(("R1422", friday, int(start.value // 10**6), int(end.value // 10**6)))
    for saturday in R1447_SATURDAYS:
        start = pd.Timestamp(saturday)
        end = start + pd.Timedelta(days=2, hours=4)
        out.append(("R1447", saturday, int(start.value // 10**6), int(end.value // 10**6)))
    return out


def overlaps(t0, end, windows):
    return any(t0 < w1 and end > w0 for _, _, w0, w1 in windows)


def report():
    n, q = prepared()
    sold = q.assign(after=q.after5, end=q.end5)
    frozen = a.cap_open(sold, 4000.0)
    cut2 = a.cap_open(sold, 2000.0)
    skip2 = x.skip_hold(sold, 2000.0)
    # bind: a lot the 4,000 cut keeps whose dollars are reduced or dropped by the 2,000 skip
    frozen_ids = set(zip(frozen.coin, frozen.side, frozen.t0))
    skip_ids = set(zip(skip2.coin, skip2.side, skip2.t0))
    bound = [k for k in frozen_ids if k not in skip_ids]
    concurrent = 0
    held = []
    for e in frozen.sort_values("t0").itertuples():
        live = sum(p for p, t in held if t > e.t0)
        if live > 0:
            concurrent += 1
        held.append((e.part, e.end))
    first, last = pd.Timestamp(A, unit="s").normalize(), pd.Timestamp(B - 1, unit="s").normalize()
    m_skip = a.money(skip2)
    d_skip, mean_skip, t_skip = a.score(skip2.day, m_skip, first, last)
    m_fr = a.money(frozen)
    _, mean_fr, t_fr = a.score(frozen.day, m_fr, first, last)
    windows = weekend_windows()
    lot_overlap = sum(overlaps(int(e.t0), int(e.end), windows) for e in skip2.itertuples()) if len(skip2) else 0
    # weekend book: 15% of 2,000 EUR a fill, first 19, from published R1422 weekend bp; R1447 has no 2,000-euro account
    r1422 = {
        "2026-10-02": 54, "2026-10-09": 43, "2026-10-16": 966, "2026-10-23": 552,
        "2026-10-30": 10, "2026-11-06": 452,
    }
    # combined FCFS on one 2,000 EUR account: weekend fills occupy the account from Saturday 00:00 to Monday 04:00
    # if that weekend had fills (all six R1422 weekends did). Assignee lots in those windows are skipped.
    if len(skip2):
        weekend_busy = skip2.apply(lambda e: overlaps(int(e.t0), int(e.end), windows), axis=1)
        kept = skip2[~weekend_busy]
    else:
        kept = skip2
    m_kept = a.money(kept) if len(kept) else pd.Series(dtype=float)
    _, mean_kept, _ = a.score(kept.day, m_kept, first, last) if len(kept) else (None, 0.0, 0.0)
    days = (B - A) / 86400
    weekend_eur = 0.0
    for friday, bp in r1422.items():
        weekend_eur += 2000.0 * bp / 1e4
    # R1447 published bp a fill, not an account; counted as overlap windows only
    lines = [
        "IN-SAMPLE, R1434 autumn already read, BTC and ETH, present lots. Not a read of R1435.",
        f"lots with dollars left after presence: {len(q)} of {n} queued; window {first.date()} to {last.date()}",
        f"frozen 4,000 cut: {len(frozen)} lots, {mean_fr:+.2f} $ a day (t {t_fr:+.2f})",
        f"2,000 cut (frozen rule, smaller cap): {len(cut2)} lots, {a.score(cut2.day, a.money(cut2), first, last)[1]:+.2f} $ a day",
        f"2,000 skip (this page): {len(skip2)} lots, {mean_skip:+.2f} $ a day (t {t_skip:+.2f})",
        f"overlap frequency, cap bound: {len(bound)} of {len(frozen)} lots kept by the 4,000 cut are skipped at 2,000 ({(len(bound) / len(frozen) if len(frozen) else 0):.1%})",
        f"concurrent hold: {concurrent} of {len(frozen)} lots of the 4,000 cut started while another lot was still unsold ({(concurrent / len(frozen) if len(frozen) else 0):.1%})",
        f"weekend windows opened and overlapping R1434: {len(windows)} (R1422 {len(R1422_FRIDAYS)}, R1447 {len(R1447_SATURDAYS)})",
        "December weekends of R1434 (5, 12, 19, 26 December 2026) have no opened R1422/R1447 fill: those date ranges do not overlap an opened weekend read.",
        f"R1434 lots of the 2,000 skip book held during an opened weekend window: {lot_overlap} of {len(skip2)} ({(lot_overlap / len(skip2) if len(skip2) else 0):.1%})",
        "Fill timestamps of those weekends are not in the committed read files; overlap uses the weekend hold window Saturday 00:00 to Monday 04:00 UTC.",
        f"assignee 1x skip book alone: {mean_skip:+.2f} EUR a day (1 $ = 1 EUR, assumed) beside cash {CASH:.2f}",
        f"weekend R1422 published account on the six overlapping weekends: {weekend_eur / days:+.2f} EUR a day over the 88-day autumn, in-sample, from read.txt bp",
        f"combined FCFS, assignee lots skipped while a weekend window is open: assignee {mean_kept:+.2f} EUR a day + weekend {weekend_eur / days:+.2f} = {mean_kept + weekend_eur / days:+.2f} EUR a day",
        "R1447 published a mean a fill, not a 2,000 euro account, so its euros are not added.",
    ]
    text = "\n".join(lines)
    out = R / "experiments/assignee_fwd_1x/results/insample_overlap.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n")
    return text


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "fetch":
        fetch(float(sys.argv[2]) if len(sys.argv) > 2 else 120)
    elif what == "report":
        print(report())
    else:
        sys.exit(__doc__)
