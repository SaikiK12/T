"""R1457, `experiments/resting_1x_v1/PREREG.md`: R1425's served weekend book with gross notional capped at 2,000 EUR.

The frozen per-fill size is left unchanged. Fills are taken in time order; a fill that would push gross above 2,000 EUR is skipped.
This read is in-sample, already-opened data, not a test. Sealed weekends are refused.

usage: python scripts/run_resting_1x.py fetch       candles and spent fills of the 49 weekends, if absent
       python scripts/run_resting_1x.py insample    the capped recompute, once the page is frozen
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from lab.prereg import verify                                                     # noqa: E402
import check_resting_served as C                                                 # noqa: E402
import run_resting_fwd as F                                                      # noqa: E402
import run_resting_holiday as hol                                                # noqa: E402
import run_resting_weekend as rest                                               # noqa: E402
import run_xyzwinter as winter                                                   # noqa: E402

LANE = ROOT / "experiments/resting_1x_v1"
CANDLES, FILLS = ROOT / "data/xyz_4h", ROOT / "data/xyz_fills"
FIRST, LAST, STOP = "2025-12-05", "2026-11-06", "2026-11-09"                     # opened weekends only; nothing after the Monday of the last one
CAPITAL, SERVED = 2000., 700.                                                     # EUR; dollars beyond the price, as served.txt
SHARE, COST = F.SHARE, F.COST                                                    # frozen R1425 size and cost, unchanged
YEAR = rest.YEAR


def euros(a):
    """EUR a day on 2,000 EUR, same annualisation as the frozen weekend line."""
    return float(a.mean() * YEAR / 365 * 0.2)


def line(name, a):
    return f"{name}: {rest.line('', a).strip()} | in-sample, already-opened data, not a test"


def opened_days():
    days = F.closures(FIRST, LAST)
    if any(pd.Timestamp(s) >= pd.Timestamp("2026-12-05") for s, _ in days):
        sys.exit("sealed weekend in the opened list")
    return days


def load_candles():
    files = sorted(CANDLES.glob("*.parquet"))
    if not files:
        sys.exit("no candles: python scripts/run_resting_1x.py fetch")
    p = pd.concat([pd.read_parquet(f) for f in files]).drop_duplicates(["coin", "t"])
    names = set(pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin)
    p = p[p.coin.isin(names) & (p.n > 0)].copy()
    last = int(pd.Timestamp(STOP + " 23:59").value // 10 ** 6)
    if (p.t > last).any():
        sys.exit("candle after the opened window")
    return p


def served_rows(p, days):
    """R1425 fills of the opened weekends, with dollars traded beyond and the minute 700 dollars were reached."""
    rows = []
    for start, bars in days:
        orders = C.orders(p, start, bars)
        if not orders:
            continue
        parts = []
        for k in range(bars // 6):
            day = f"{pd.Timestamp(start) + pd.Timedelta(days=k):%Y-%m-%d}"
            if day > STOP:
                sys.exit(f"sealed fill day {day}")
            path = FILLS / f"{day}.parquet"
            if not path.exists():
                sys.exit(f"missing fills {path.name}: python scripts/run_resting_1x.py fetch")
            parts.append(pd.read_parquet(path, columns="t coin price size buy taker forced".split()))
        trades = pd.concat(parts)
        trades = trades[trades.taker]
        s = int(pd.Timestamp(start).value // 10 ** 6)
        for n, side, k, bare, price in orders:
            lo = s + (k - 1) * F.BAR
            z = trades[(trades.coin == n) & (trades.t >= lo) & (trades.t < lo + F.BAR) & (trades.buy == (side < 0))]
            usd = z.price * z["size"]
            past = side * (z.price / price - 1)
            far = past < -1e-9
            mid = usd[far]
            t = z.t[far]
            cum = mid.cumsum()
            minute = (t[cum >= SERVED].iloc[0] - lo) / 6e4 if (cum >= SERVED).any() else np.nan
            rows.append((pd.Timestamp(start), n, side, k, bare, price, float(mid.sum()), minute))
    return pd.DataFrame(rows, columns="start coin side bar bare price beyond minute".split())


def knock_bar(panel, name, side, bar, price_bp):
    """First bar at or after the fill where the frozen 15% knock is reached; else None (held to the exit)."""
    names, c, h, lo, m = panel
    i, end = names.index(name), c.shape[1] - 1
    for k in range(bar, end + 1):
        worst = (price_bp - lo[i, k]) if side > 0 else (h[i, k] - price_bp)
        if worst >= F.KNOCK:
            return k
    return None


def walk(fills, panels, share=SHARE, cap=CAPITAL, enforce=True):
    """Take fills in time order. Skip a fill that would push gross notional above `cap`. Never rank by gain."""
    notional = share * cap
    taken = []
    for start, g in fills.groupby("start", sort=True):
        g = g.sort_values(["minute", "bar", "coin", "side"], kind="mergesort")
        held = []                                                                # (release_bar, notional)
        panel = panels[pd.Timestamp(start)]
        names, c, h, lo, m = panel
        for r in g.itertuples(index=False):
            held = [x for x in held if x[0] is None or x[0] > r.bar]
            gross = sum(x[1] for x in held)
            if enforce and gross + notional > cap + 1e-9:
                continue
            i = names.index(r.coin)
            gap = max(side_gap(c[i, r.bar - 1], m[r.bar - 1], r.side), 0.)
            at = c[i, r.bar - 1] - r.side * gap
            release = knock_bar(panel, r.coin, r.side, r.bar, at)
            held.append((release, notional))
            taken.append(r)
    return pd.DataFrame(taken, columns=fills.columns) if taken else fills.iloc[0:0]


def side_gap(last, mid, side):
    return max(side * (last - mid) + F.AWAY, 0.)


def account(fills, days, cost=COST, share=SHARE):
    idx = pd.DatetimeIndex([pd.Timestamp(s) for s, _ in days])
    if not len(fills):
        return pd.Series(0., index=idx)
    return (share * (fills.bare - cost)).groupby(fills.start).sum().reindex(idx, fill_value=0.)


def panels_of(p, days):
    out = {}
    for start, bars in days:
        out[pd.Timestamp(start)] = hol.panel(p, start, bars)
    return out


def report(p, days):
    raw = served_rows(p, days)
    served = raw[raw.beyond >= SERVED].copy()
    panels = panels_of(p, days)
    uncapped = account(served, days)
    capped_fills = walk(served, panels, enforce=True)
    capped = account(capped_fills, days)
    best = capped.nlargest(5).index
    without_best = capped.drop(best)
    if len(capped_fills):
        contrib = (SHARE * (capped_fills.bare - COST)).groupby(capped_fills.coin).sum()
        top = contrib.max()
        largest = sorted(contrib[contrib == top].index)[0]
    else:
        largest = ""
    without_coin = account(walk(served[served.coin != largest], panels, enforce=True), days) if largest else capped
    text = [
        "in-sample, already-opened data, not a test",
        f"opened weekends: {len(days)}, {days[0][0].date()} to {days[-1][0].date()}",
        f"frozen size: SHARE {SHARE:.2f} of capital a fill (scripts/run_resting_fwd.py:25); notional {SHARE * CAPITAL:.0f} EUR; gross cap {CAPITAL:.0f} EUR",
        f"700 $ served {len(served)} of {len(raw)} {len(served) / max(len(raw), 1):.0%} {rest.line('', uncapped).strip()}",
        f"served fills: {len(served)} of {len(raw)}; taken under the cap: {len(capped_fills)}",
        line("no cap, 700 $ served (must match served.txt:4)", uncapped),
        line("gross cap 2,000 EUR, first come first served", capped),
        f"capped beside 4.32: {euros(capped):+.2f} EUR a day against {euros(uncapped):+.2f} with no cap | in-sample, already-opened data, not a test",
        line("  without the five best weekends", without_best),
        line(f"  without the largest coin ({largest})", without_coin),
        line("  costs x1", account(capped_fills, days, cost=COST)),
        line("  costs x2", account(capped_fills, days, cost=2 * COST)),
        line("  costs x3", account(capped_fills, days, cost=3 * COST)),
        f"cash: 0.24 EUR a day on 2,000 | capped {euros(capped):+.2f} | no cap {euros(uncapped):+.2f}",
        f"peak fills taken on one weekend: {int(capped_fills.groupby('start').size().max()) if len(capped_fills) else 0}",
    ]
    return "\n".join(text), uncapped, capped


def fetch():
    verify(LANE / "PREREG.md")
    CANDLES.mkdir(parents=True, exist_ok=True)
    path = CANDLES / "opened_1x.parquet"
    if not path.exists():
        ms = lambda s: int(pd.Timestamp(s).value // 10 ** 6)
        rows = []
        for c in pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin:
            rows += winter.candles(c, ms("2025-10-01"), ms(STOP + " 04:00") - 1)
        p = pd.DataFrame(rows, columns="coin t o h l c v n".split())
        if p.t.max() > ms(STOP + " 23:59"):
            sys.exit("fetched candle after the opened window")
        p.to_parquet(path, index=False)
        print(len(p), "candles", p.coin.nunique(), "contracts")
    import fetch_xyz_fills as far
    far.DATA.mkdir(parents=True, exist_ok=True)
    names = __import__("pyarrow").array(["xyz:" + c for c in pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin])
    for d in far.days():
        if d > STOP:
            sys.exit(f"sealed fill day {d}")
        f = far.DATA / f"{d}.parquet"
        if f.exists():
            continue
        x = far.day(d, names)
        x.to_parquet(f, compression="zstd", index=False)
        print(d, len(x), flush=True)


def insample():
    verify(LANE / "PREREG.md")
    text, _, _ = report(load_candles(), opened_days())
    out = LANE / "results"
    out.mkdir(exist_ok=True)
    (out / "insample.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    {"fetch": fetch, "insample": insample}[sys.argv[1]]()
