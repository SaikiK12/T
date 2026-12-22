"""R571 squeeze_up_v1: buy a coin that rose more than 20% in 30 days while its shorts are the ones paying; hold 72 hours,
against an equal-weight short of every liquid coin. Rule, costs, reads and verdict words: experiments/squeeze_up_v1/PREREG.md.

usage: python scripts/run_squeeze_up.py --dev    203 coins before 2025, the sample where the rule was seen (power, no verdict)
       python scripts/run_squeeze_up.py          the frozen read, once
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "experiments/squeeze_up_v1"
H = 3_600_000
HOLD, UP, FUND, ADV, LEG = 72, 0.20, -5e-4, 2e6, 14e-4
SEEN = 125.5                            # bp a trade net at 2x on the sample where the rule was seen (--dev)
OLD = (ROOT / "data/klines_1h", ROOT / "data/fundingRate")
FRESH = (ROOT / "data/klines_1h_fresh", ROOT / "data/fresh_funding/fundingRate")
STABLE = {"USDCUSDT", "FDUSDUSDT", "TUSDUSDT", "BUSDUSDT", "USDPUSDT", "USD1USDT", "XUSDUSDT", "USDEUSDT"}
NOT_CRYPTO = set(json.loads((ROOT / "experiments/venue_gap_v1/results/tradfi_symbols.json").read_text()))   # Binance's own contract type, saved 2026-12-16


def ms(day):
    return int(pd.Timestamp(day, tz="UTC").timestamp() * 1000)


def load(folders, start, end):
    """Hourly grids over [start, end): close, quote volume (0 when absent), funding summed on the hour it settles."""
    grid = np.arange(ms(start), ms(end), H)
    c, v, f, old = {}, {}, {}, OLD[0]
    for kd, fd in folders:
        for p in sorted(kd.glob("*.parquet")):
            s = p.stem
            if s in STABLE or s in NOT_CRYPTO or s in c:
                continue
            k = pd.read_parquet(p, columns=["t", "close", "volume", "quote_volume"], filters=[("t", ">=", int(grid[0])), ("t", "<", ms(end))])
            if len(k) < 744 or not (fd / p.name).exists():
                continue
            k = k.drop_duplicates("t").set_index("t").reindex(grid)
            r = pd.read_parquet(fd / p.name, columns=["t", "rate"])
            r = r.assign(h=(r.t // H) * H).groupby("h").rate.sum().reindex(grid).fillna(0)
            c[s] = k.close.where(k.volume > 0).to_numpy(float)
            v[s] = k.quote_volume.where(k.volume > 0).fillna(0).to_numpy(float)
            f[s] = r.to_numpy(float)
    names = list(c)
    is_old = np.array([(old / f"{s}.parquet").exists() for s in names])
    return grid, names, is_old, *(np.column_stack([d[s] for s in names]) for d in (c, v, f))


def roll(x, n):
    """Sum over the last n rows, this one included; NaN before n rows exist."""
    a = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(x, 0)])
    out = np.full(x.shape, np.nan)
    out[n - 1:] = a[n:] - a[:-n]
    return out


def eligible(c, v):
    live = np.isfinite(c).astype(float)
    with np.errstate(invalid="ignore"):
        return (roll(v, 168) / 168 * 24 > ADV) & (roll(live, 168) > 0.98 * 168) & (roll(live, 744) > 720)


def masks(c, v, f):
    ok = eligible(c, v)
    lp = np.log(pd.DataFrame(c).ffill().to_numpy())
    r30 = np.full(c.shape, np.nan)
    r30[720:] = lp[720:] - lp[:-720]
    f24 = roll(f, 24)
    with np.errstate(invalid="ignore"):
        up, pay = r30 > UP, f24 < FUND
        return ok, {"rule": ok & up & pay, "up, longs pay": ok & up & (f24 >= 0), "not up, shorts pay": ok & ~up & pay}


def events(mask, first, last):
    """(coin, i): signal at the close of bar i; the next signal of a coin counts from i + HOLD + 1."""
    out = []
    for j in range(mask.shape[1]):
        nxt = first
        for i in np.flatnonzero(mask[first:last, j]) + first:
            if i >= nxt:
                out.append((j, i))
                nxt = i + HOLD + 1
    return out


def trades(ev, c, f, ok, delay=1):
    """In at the close of bar i + delay, out HOLD hours later or at the last traded close before. Funding strictly in between."""
    px = pd.DataFrame(c).ffill().to_numpy()
    cf = np.cumsum(f, 0)
    rows, skipped = [], 0
    for j, i in sorted(ev, key=lambda e: e[1]):
        a, b = i + delay, i + delay + HOLD
        if not np.isfinite(c[a, j]):
            skipped += 1
            continue
        w = np.flatnonzero(ok[i])
        w = w[w != j]
        gross = px[b, j] / px[a, j] - 1
        fund = -(cf[b, j] - cf[a + 1, j])
        rows.append((j, i, gross, fund, np.nanmean(px[b, w] / px[a, w] - 1), np.mean(cf[b, w] - cf[a + 1, w]), len(w),
                     not np.isfinite(c[b:, j]).any(), not f[a + 2:b + 1, j].any()))
    t = pd.DataFrame(rows, columns=["j", "i", "price", "fund", "basket", "basket_fund", "n_basket", "dead", "no_funding"])
    t["gross"] = t.price + t.fund - t.basket + t.basket_fund
    assert len(t) and np.isfinite(t.gross).all() and t.n_basket.min() >= 1, "a trade without a price or a basket"
    return t, skipped


def tstat(y, week):
    """Mean, t with trades clustered by calendar week, one-sided 2.5% critical value, weeks."""
    y, m = np.asarray(y, float), float(np.mean(y))
    u = pd.Series(y - m).groupby(np.asarray(week)).sum()
    g = len(u)
    se = np.sqrt((u**2).sum() * g / (g - 1)) / len(y)
    return m, m / se, float(student.ppf(0.975, g - 1)), g


def read(t, grid, names, mult=2):
    y = t.gross - 2 * LEG * mult
    when = pd.to_datetime(grid[t.i.to_numpy()], unit="ms")
    week = grid[t.i.to_numpy()] // (7 * 24 * H)
    m, s, crit, g = tstat(y, week)
    by = y.groupby(t.j).sum().sort_values(ascending=False)
    days = (t.i.max() - t.i.min()) / 24 + 3
    slots, held = [], 0.0
    for i, r in zip(t.i, y):                    # ten slots, first come first served; half the capital on each leg
        slots = [q for q in slots if q > i]
        if len(slots) < 10:
            slots.append(i + HOLD + 1)
            held += r / 20
    return {"trades": len(t), "weeks": g, "mean_bp": 1e4 * m, "t": s, "crit": crit, "t_two_weeks": tstat(y, week // 2)[1],
            "median_bp": 1e4 * float(y.median()), "up": float((y > 0).mean()), "skew": float(y.skew()),
            "worst_bp": 1e4 * float(y.min()), "best_bp": 1e4 * float(y.max()),
            "by_year_bp": {int(k): [int(len(z)), 1e4 * float(z.mean())] for k, z in y.groupby(when.year)},
            "best_coins": {names[j]: float(v / y.sum()) for j, v in by.head(3).items()},
            "without_best_coin_bp": 1e4 * float(y[t.j != by.index[0]].mean()),
            "without_three_best_bp": 1e4 * float(y[~t.j.isin(by.index[:3])].mean()),
            "parts_bp": {k: 1e4 * float(t[k].mean()) for k in ("price", "fund", "basket", "basket_fund", "gross")},
            "one_x_bp": 1e4 * float((t.gross - 2 * LEG).mean()), "three_x_bp": 1e4 * float((t.gross - 6 * LEG).mean()),
            "dead_exits": int(t.dead.sum()), "dead_at_half_bp": 1e4 * float((y - np.where(t.dead, t.price + 0.5, 0)).mean()),
            "trades_without_funding": int(t.no_funding.sum()), "smallest_basket": int(t.n_basket.min()),
            "long_only_2x_bp": 1e4 * float((t.price + t.fund - 2 * LEG).mean()),
            "book_bp_day": 1e4 * held / days}


def period(folders, start, first, end, fresh_only=False):
    grid, names, is_old, c, v, f = load(folders, start, end)
    ok, m = masks(c, v, f)
    a, b = int(np.searchsorted(grid, ms(first))), len(grid) - HOLD - 1
    pick = np.arange(len(names)) if not fresh_only else np.flatnonzero(~is_old)
    keep = np.isin(np.arange(len(names)), pick)
    out, book = {"coins": len(names), "coins_traded": int(keep.sum())}, None
    for tag, x in m.items():
        t, skipped = trades(events(x & keep, a, b), c, f, ok)
        out[tag] = {**read(t, grid, names), "skipped": skipped}
        if tag == "rule":
            book = t.assign(coin=[names[j] for j in t.j], old=is_old[t.j], time=grid[t.i])
            late, _ = trades(events(x & keep, a, b - 24), c, f, ok, delay=25)
            out["rule, a day late"] = read(late, grid, names)
            for lab, z in (("rule, old coins", book[book.old]), ("rule, fresh coins", book[~book.old])):
                if len(z) > 20:
                    out[lab] = read(z.reset_index(drop=True), grid, names)
    return out, book


def verdict(r, recent):
    """PASS: above zero, and above zero since 2025. KILLED: below the size seen before 2025. Otherwise OPEN."""
    se = r["mean_bp"] / r["t"]
    if r["t"] >= r["crit"] and recent["mean_bp"] > 0:
        return "PASS"
    return "KILLED" if (SEEN - r["mean_bp"]) / se >= r["crit"] else "OPEN"


def main():
    if "--dev" in sys.argv:
        out, _ = period([OLD], "2020-01-01", "2020-02-01", "2025-01-01")
        print(json.dumps(out, indent=1))
        return
    sys.path.insert(0, str(ROOT))
    from lab.prereg import verify
    verify(EXP / "PREREG.md")
    spec = (EXP / "PREREG.md").read_text()
    for q in (Path(__file__), ROOT / "tests/test_squeeze_up.py", ROOT / "experiments/venue_gap_v1/results/tradfi_symbols.json"):
        assert hashlib.sha256(q.read_bytes()).hexdigest() in spec, f"{q} changed since the freeze"
    res = EXP / "results"
    res.mkdir(exist_ok=True)
    (res / ".read_started").touch(exist_ok=False)
    t1, b1 = period([OLD, FRESH], "2024-11-15", "2025-01-01", "2026-10-01")
    t2, b2 = period([OLD, FRESH], "2020-12-01", "2021-01-01", "2025-01-01", fresh_only=True)
    both = pd.concat([b2, b1], ignore_index=True)
    y, week = both.gross - 4 * LEG, both.time // (7 * 24 * H)
    m, s, crit, g = tstat(y, week)
    pool = {"trades": len(y), "weeks": g, "mean_bp": 1e4 * m, "t": s, "crit": crit, "se_bp": 1e4 * m / s,
            "t_against_seen": (1e4 * m - SEEN) / (1e4 * m / s)}
    out = {"verdict": verdict(pool, t1["rule"]), "pooled": pool, "since_2025_all_coins": t1, "2021_24_fresh_coins": t2}
    (res / "decision.json").write_text(json.dumps(out, indent=1))
    pd.concat([b1.assign(read="since 2025"), b2.assign(read="2021-24 fresh")]).drop(columns=["j", "i"]).to_csv(res / "trades.csv.gz", index=False)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
