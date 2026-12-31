"""Catch a push (M669): when a coin has moved 3% from the last price of the hour before, a small robot leaves one order further away; served or not on every real trade of Hyperliquid (experiments/catch_push_v1/PREREG.md).

usage: python scripts/run_catch_push.py week K OUT   (later K OUT for look 2: weeks 45 to 71, to 31 March 2027)
          week K (0 is 19 November 2025, 45 starts 30 September 2026): OUT/push_K.parquet, one line a coin, hour and side pushed; OUT/close_K.parquet, each coin's last price of each hour
       python scripts/run_catch_push.py read DIR LOOK  every week's files in DIR as one account of 2,000 euros, and the page's word
Built on scripts/scan_tape.py (frozen, R1448): same files, same hours. No price is printed."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import scan_tape as s  # noqa: E402

START, LEVELS, DELAYS = 300, (500, 800, 1200), (0, 1, 3, 10)                    # bp of move that wakes the robot; bp where the order is left; seconds before it stands in the book
LAST, FRESH = {1: pd.Timestamp("2026-12-20"), 2: pd.Timestamp("2027-03-31")}, pd.Timestamp("2026-09-30")     # last day of each look; first unread day


def pushes(y, close, first, ix):
    """y: one day's taker trades in order (coin, t, px, q). Returns one line a coin, hour and side in which a trade went START beyond the last price of the hour before.
    side 1: the price fell, the order is a purchase. t0: ms of the hour at which the robot wakes. For each level and delay: u…, dollars that takers traded strictly beyond the level after the order stood there (0 if the price was already beyond it at that moment: the order would be refused); w…, ms of the first of these trades."""
    c, h = y.coin.map(ix).to_numpy(), (y.t // 3600000 - first).to_numpy()
    k = np.lexsort((np.arange(len(y)), h, c))
    c, h, t, px, q = c[k], h[k], y.t.to_numpy()[k], y.px.to_numpy()[k], y.q.to_numpy()[k]
    cut = np.flatnonzero(np.r_[True, (c[1:] != c[:-1]) | (h[1:] != h[:-1]), True])
    close[h[cut[1:] - 1], c[cut[1:] - 1]] = px[cut[1:] - 1]
    low, high, out = np.minimum.reduceat(px, cut[:-1]), np.maximum.reduceat(px, cut[:-1]), []
    for i, (a, b) in enumerate(zip(cut[:-1], cut[1:])):
        old = close[h[a] - 1, c[a]] if h[a] > 0 else np.nan
        for side in (1, -1):
            wake = old * (1 - side * START / 1e4)
            if not (low[i] < wake if side == 1 else high[i] > wake):
                continue
            p, tt, usd = px[a:b], t[a:b] - (h[a] + first) * 3600000, np.where(np.sign(q[a:b]) == -side, px[a:b] * np.abs(q[a:b]), 0.)
            j = int(np.argmax(side * p < side * wake))
            row = {"hour": h[a] + first, "coin": c[a], "side": side, "t0": tt[j], "usd": (p * np.abs(q[a:b])).sum()}
            for lv in LEVELS:
                order = old * (1 - side * lv / 1e4)
                there = (side * p < side * order) & (usd > 0)
                for d in DELAYS:
                    z = int(np.searchsorted(tt, tt[j] + 1000 * d, side="right"))         # trades known when the order arrives
                    late = side * p[z - 1] <= side * order
                    m = np.flatnonzero(there[z:]) + z if not late else np.array([], int)
                    row[f"u{lv}_{d}"], row[f"w{lv}_{d}"] = usd[m].sum(), tt[m[0]] if len(m) else -1
            out.append(row)
    return pd.DataFrame(out)


def one_week(k, out, end):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    first, ix, days = (s.FIRST + pd.Timedelta(days=7 * k)).value // 3_600_000_000_000, {}, []
    close = np.full((168, 1000), np.nan)
    for i in range(7):
        d = s.FIRST + pd.Timedelta(days=7 * k + i)
        if d > end:
            break
        x = s.day_fills(s.get(s.BASE.format(f"{d:%Y-%m-%d}")))
        x = x[~x.maker & ~x.coin.isin(s.LEFT) & (x.t // 86400000 == d.value // 86_400_000_000_000)]
        for c in x.coin.unique():
            ix.setdefault(c, len(ix))
        days.append(pushes(x, close, first, ix))
        print(f"{d:%Y-%m-%d}: {len(x)} trades, {len(days[-1])} pushes", flush=True)
    names = {v: c for c, v in ix.items()}
    p = pd.concat(days, ignore_index=True)
    p["coin"] = p.coin.map(names)
    p.to_parquet(out / f"push_{k:02d}.parquet", compression="zstd")
    e = pd.DataFrame(close[:, :len(ix)], columns=[names[i] for i in range(len(ix))], index=first + np.arange(168)).stack().rename("close").rename_axis(["hour", "coin"]).reset_index()
    e.to_parquet(out / f"close_{k:02d}.parquet", compression="zstd")


def load(src):
    """Every week's files: the pushes, and the last price of each hour by coin (empty when nothing traded)."""
    read = lambda n: pd.concat([pd.read_parquet(f) for f in sorted(Path(src).rglob(f"{n}_*.parquet"))], ignore_index=True)      # noqa: E731
    c = read("close").pivot(index="hour", columns="coin", values="close")
    return read("push"), c.reindex(range(c.index.min(), c.index.max() + 1))


def orders(p, close, level=800, delay=3, hold=4, cost=12., need=s.NEED):
    """The orders served, in the order of time: at (ms), out (ms), coin, side, gain in bp after costs, at the coin's last price hold hours after the end of the hour."""
    last, h0 = close.ffill(limit=6).to_numpy(), close.index[0]
    x = p[p[f"u{level}_{delay}"] >= need]
    x = x[x.hour + hold <= close.index[-1]]
    h, j, side = (x.hour - h0).to_numpy(), x.coin.map({c: i for i, c in enumerate(close.columns)}).to_numpy(), x.side.to_numpy()
    entry = close.to_numpy()[h - 1, j] * (1 - side * level / 1e4)
    gain = side * 1e4 * (last[h + hold, j] / entry - 1) - cost
    return pd.DataFrame({"at": x.hour * 3600000 + x[f"w{level}_{delay}"], "out": (x.hour + hold + 1) * 3600000, "coin": x.coin, "side": side, "gain": gain}).dropna().sort_values("at", ignore_index=True)


def account(o, days, line=50., most=40):
    """One account: the first served is taken while fewer than most lines are open, one line a coin. Euros by day of the way out, over days (first, last)."""
    held, money, taken = {}, dict.fromkeys(range(days[0], days[1] + 1), 0.), 0
    for r in o.itertuples():
        held = {c: out for c, out in held.items() if out > r.at}
        if len(held) >= most or r.coin in held:
            continue
        held[r.coin] = r.out
        taken += 1
        money[min(r.out // 86400000, days[1])] += line * r.gain / 1e4
    return pd.Series(money), taken


def t(d):
    return d.mean() / d.std() * len(d) ** .5


def line(name, d, o, taken):
    m = d.groupby(pd.to_datetime(d.index, unit="D").strftime("%Y-%m")).sum().round(0).astype(int).to_dict()
    return f"{name}: {len(o)} served, {taken} taken, mean {o.gain.mean():.0f} bp, above zero {(o.gain > 0).mean():.2f}; euros a day {d.mean():+.2f}, t {t(d):.2f}, less five best days {d.sort_values().iloc[:-5].sum() / len(d):+.2f}, days up {(d > 0).mean():.2f}, worst day {d.min():.0f}, deepest fall {(d.cumsum() - d.cumsum().cummax().clip(lower=0)).min():.0f}, months {m}"


def whole(close, look):
    """The fresh days must all be there, and no other."""
    have, first = pd.to_datetime(sorted(set(close.dropna(how="all").index // 24)), unit="D"), pd.Timestamp(close.index[0], unit="h").normalize()
    if first >= FRESH and list(have) != list(pd.date_range(FRESH, LAST[look])):
        raise SystemExit(f"days missing or too many: {len(have)}")


def word(d, look):
    """Look 1 stops early only far from the middle; look 2 always ends."""
    if look == 1:
        return "PAYS" if t(d) >= 2 else "LOSES" if t(d) <= -1 else "CONTINUE"
    return "PAYS" if t(d) >= 1.75 else "LOSES" if d.mean() <= 0 else "UNDECIDED"


def read(src, look=1):
    p, close = load(src)
    days = int(close.index[0] // 24), int(close.index[-1] // 24)
    whole(close, look)
    say = []
    for name, how, book in (("THE RULE (800 bp, 3 seconds, 4 hours, 40 lines of 50)", {}, {}), ("one dollar beyond is enough", {"need": 1.}, {}), ("cost twice", {"cost": 24.}, {}), ("cost three times", {"cost": 36.}, {}), ("10 seconds", {"delay": 10}, {}), ("12 hours", {"hold": 12}, {}), ("500 bp", {"level": 500}, {}), ("1200 bp", {"level": 1200}, {}), ("10 lines of 200", {}, {"line": 200., "most": 10}), ("purchases only", {"side": 1}, {}), ("sales only", {"side": -1}, {})):
        side = how.pop("side", 0)
        o = orders(p, close, **how)
        o = o[o.side == side] if side else o
        d, taken = account(o, days, **book)
        say.append(line(name, d, o, taken))
        if len(say) == 1:
            first, best = d, o.groupby("coin").gain.sum().nlargest(5).index
            k = o[~o.coin.isin(best)].reset_index(drop=True)
            say.append(line("without its five best coins", *(lambda a: (a[0], k, a[1]))(account(k, days))))
    from lab.money import decide
    return "\n".join(say + [f"WORD, look {look}: {word(first, look)}", f"money rule, days as results, imagined worst day 10%: {decide((first / 2000).tolist(), .10)}"])


if __name__ == "__main__":
    if sys.argv[1] in ("week", "later"):
        one_week(int(sys.argv[2]), sys.argv[3], LAST[1 if sys.argv[1] == "week" else 2])
    else:
        print(read(sys.argv[2], int(sys.argv[3])))
