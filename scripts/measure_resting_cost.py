"""What a waiting order of R1422 pays, against the 7.85 bp a fill that page charged.
Reads names, times, cost columns and fee settings only: no price, no direction.
Week-ends from 15 November 2026 on are sealed for prices (R1416); their widths may be read.

A fill of R1422 waits, so the entry is a maker fee and pays no half-spread. The exit on Monday 04:00 UTC
crosses: half of the recorded buy-plus-sell walk of 1,000 dollars, plus the taker fee.

usage: python scripts/measure_resting_cost.py
"""
import io
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BRANCH = "origin/claude/xyz-books-data"
TAKER_G, MAKER_G = 0.90, 0.30                                                 # bp, growth mode, tier 0 (docs.trade.xyz fees, read 2026-12-28)
TAKER_S, MAKER_S = 9.00, 3.00                                                 # bp, standard HIP-3, tier 0; GOLD, MSTR and the wrappers
CHARGED = 7.85                                                                # bp a fill, R1422
FIRST, LAST = "2026-11-13", "2026-12-25"


def show(path):
    r = subprocess.run(["git", "-C", str(ROOT), "show", f"{BRANCH}:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def fees(day):
    text = show(f"markets/{day:%Y-%m-%d}.csv")
    if not text:
        return {}
    t = pd.read_csv(io.StringIO(text))
    t["name"] = t.coin.str.split(":").str[-1]
    return {n: (g == "enabled") for n, g in zip(t.name, t.growthMode.fillna(""))}


def books(day):
    frames = []
    for d in (day, day + pd.Timedelta(days=1), day + pd.Timedelta(days=2)):
        text = show(f"books/{d:%Y-%m-%d}.csv")
        if text:
            frames.append(pd.read_csv(io.StringIO(text), usecols=["coin", "ts", "buy_1000_bp", "sell_1000_bp"]))
    if not frames:
        return None
    t = pd.concat(frames, ignore_index=True)
    t["name"] = t.coin.str.split(":").str[-1]
    t["when"] = pd.to_datetime(t.ts, unit="ms", utc=True)
    return t


def nearest(t, when, names):
    u = t.loc[t.name.isin(names)].copy()
    u["far"] = (u.when - when).abs()
    u = u[u.far <= pd.Timedelta(minutes=45)].sort_values("far").drop_duplicates("name")
    return u.set_index("name")[["buy_1000_bp", "sell_1000_bp"]]


def weekend_hours(friday):
    sat = pd.Timestamp(friday, tz="UTC") + pd.Timedelta(days=1)
    return pd.date_range(sat, sat + pd.Timedelta(hours=48), freq="h", inclusive="left")


def one_weekend(friday, names):
    fee = fees(pd.Timestamp(friday) + pd.Timedelta(days=1))
    t = books(pd.Timestamp(friday) + pd.Timedelta(days=1))
    if t is None or not fee:
        return None
    rows = []
    for h in weekend_hours(friday):
        n = nearest(t, h, names)
        if n.empty:
            continue
        half = 0.5 * (n.buy_1000_bp + n.sell_1000_bp)
        for name, hs in half.dropna().items():
            growth = fee.get(name, True)
            maker, taker = (MAKER_G, TAKER_G) if growth else (MAKER_S, TAKER_S)
            rows.append((name, hs, maker + hs + taker, 2 * taker + 2 * hs))
    mon = pd.Timestamp(friday, tz="UTC") + pd.Timedelta(days=3, hours=4)
    exit_ = nearest(t, mon, names)
    return pd.DataFrame(rows, columns=["name", "half", "maker_taker", "taker_both"]), exit_, fee


def summarise(label, frames):
    if not frames:
        return [f"{label}: no book"]
    t = pd.concat(frames, ignore_index=True)
    return [
        f"{label}: {t.name.nunique()} names, {len(t)} name-hours",
        f"  half-spread of 1,000 dollars, bp: median {t.half.median():.2f}, mean {t.half.mean():.2f}",
        f"  maker in, taker out, bp a fill: median {t.maker_taker.median():.2f}, mean {t.maker_taker.mean():.2f}",
        f"  taker both sides, bp a fill: median {t.taker_both.median():.2f}, mean {t.taker_both.mean():.2f}",
        f"  charged by R1422: {CHARGED:.2f}",
        f"  saving against 7.85, median: {CHARGED - t.maker_taker.median():+.2f} bp a fill",
    ]


def main():
    names = set(pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin)
    before, after, exits = [], [], []
    lines = [
        "cost of a waiting order, trade.xyz, 1,000 dollars, fee of the day included",
        "growth-mode tier 0: maker 0.30 bp, taker 0.90 bp; standard: maker 3.00, taker 9.00",
        "source: books/ and markets/ of claude/xyz-books-data; prices not read",
        "",
    ]
    for friday in pd.date_range(FIRST, LAST, freq="W-FRI"):
        got = one_weekend(friday, names)
        if got is None:
            lines.append(f"{friday:%Y-%m-%d}: books missing")
            continue
        hours, exit_, fee = got
        n_std = sum(1 for n in names if n in fee and not fee[n])
        lines.append(f"{friday:%Y-%m-%d}: {hours.name.nunique()} names, {n_std} of the 76 on the standard fee, median maker-taker {hours.maker_taker.median():.2f} bp")
        (after if friday >= pd.Timestamp("2026-12-11") else before).append(hours)
        if not exit_.empty:
            half = 0.5 * (exit_.buy_1000_bp + exit_.sell_1000_bp)
            exits.append(half.median())
    lines += [""] + summarise("before Bruce ATS, week-ends of 14 November to 5 December", before)
    lines += [""] + summarise("from 11 December, costs only", after)
    if exits:
        lines += ["", f"Monday 04:00 UTC exit, median half-spread of 1,000 dollars, bp: {pd.Series(exits).median():.2f} over {len(exits)} Mondays"]
    text = "\n".join(lines) + "\n"
    out = ROOT / "docs/reviews/better_bp_resting_20261228"
    out.mkdir(parents=True, exist_ok=True)
    (out / "cost.txt").write_text(text)
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
