"""R568 carry_habits_v1: two plain habits and the number of slots, on coins no such rule has read.

Habits: the gap's exponential mean (weight 0.3 a day), enter from 7 bp a day, leave when the held side is at or under -3.
Fixed: R275's rule (flat 14-day mean, enter at 5% a year, leave at half). Same engine, days, costs and guards as R565.
PREREG: experiments/carry_habits_v1/PREREG.md.

usage: python scripts/run_carry_habits.py dev      (R565's coins, already read: the numbers quoted in the PREREG)
       python scripts/run_carry_habits.py run      (the fresh coins, once)"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import run_carry_band as rb  # noqa: E402

v1, v2 = rb.v1, rb.v2
LANE = ROOT / "experiments/carry_habits_v1"
LAM, ENTER, LEAVE = 0.3, 7.0, -3.0
PAIRS = [("binance", "gate"), ("binance", "kucoin"), ("gate", "kucoin")]
VENUES = {"binance": ("klines_1h_fresh", "fresh_funding/fundingRate", "volume", 1),
          "gate": ("gate_hist/open/candlesticks_1h", "gate_hist/open/funding_applies", "vol_contracts", 1),
          "kucoin": ("kucoin_hist/open/candles_1d", "kucoin_hist/open/funding", "volume", 24)}
DEV = {"binance": ("klines_1h", "fundingRate", "volume", 1), "gate": VENUES["gate"], "kucoin": VENUES["kucoin"]}
BOOKS = ("fixed20", "fixed5", "habits20", "habits5", "late20")


class Habits(rb.BandBook):
    """R565's band book with constant parameters: nothing is fitted."""

    def __init__(self, u, vset, y, slots=20, late=0):
        super().__init__(u, vset, y, slots, late=late)
        self.p, m = {"a": LEAVE, "b": ENTER}, rb.cb.filtered(y, LAM)
        self.m = np.vstack([np.full((late, m.shape[1]), np.nan), m[:len(m) - late]])

    def refit(self, u, d):
        pass


def spec(dev):
    src = DEV if dev else VENUES
    return {"start": "2021-01-01", "end": "2026-09-30", "corr_days": 30, "corr_min": 0.9, "corr_obs": 20,
            "symbols": rb.SYMBOLS if dev else "experiments/carry_habits_v1/symbols.csv",
            "venues": [{"name": n, "prices": p, "funding": f, "vol": v, "bar_h": h} for n, (p, f, v, h) in src.items()]}


def books(u, vset):
    """{book: (daily rows, trades, slots)} of one pair, all from the same first day."""
    y, d0 = rb.gaps(u, vset), v2.window_start(u, vset, 14)
    made = {"fixed20": (v2.Book(vset, 14, 0.05, 20), 20), "fixed5": (v2.Book(vset, 14, 0.05, 5), 5),
            "habits20": (Habits(u, vset, y), 20), "habits5": (Habits(u, vset, y, 5), 5),
            "late20": (Habits(u, vset, y, late=1), 20)}
    return {k: (*v2.replay(u, b, d0), n) for k, (b, n) in made.items()}


def load(a, b, dev=False):
    return rb.loader.load(spec(dev), v2, {a, b})


def pair(a, b, dev=False, u=None):
    """(daily table, trades) of one pair; net columns are fractions of the capital, both legs posted at 1x."""
    u = u or load(a, b, dev)
    cols, trades = {}, []
    for name, (rows, tr, n) in books(u, [u.names.index(a), u.names.index(b)]).items():
        rows = rows.set_index("day")
        for c, cost in zip((1, 2, 3), rb.COSTS):
            cols[f"{name}_{c}x"] = pd.Series(np.asarray(v2.net(rows.reset_index(), n, cost)), index=rows.index)
        cols[f"{name}_funding"], cols[f"{name}_price"] = rows.funding / (2 * n), (rows.gross - rows.funding) / (2 * n)
        cols[f"{name}_legs"], cols[f"{name}_held"] = rows.legs, rows.held
        trades.append(pd.DataFrame(tr).assign(book=name))
    t = pd.DataFrame(cols)
    t.insert(0, "date", pd.to_datetime(u.t0 + t.index.to_numpy() * v1.DAY, unit="ms"))
    return t.reset_index(), pd.concat(trades, ignore_index=True)


def diff(tables, x, y):
    """Equal-weight mean over pairs of column x minus column y, by date."""
    return pd.concat({k: t.set_index("date")[x] - t.set_index("date")[y] for k, t in tables.items()}, axis=1).mean(axis=1)


def decide(tables):
    """T1: habits minus fixed, 20 slots, 2x costs. T2: 5 minus 20 slots of the habits, 3x costs. Months clustered."""
    if len(tables) < 3:
        return {"T1": "INCOMPLETE", "T2": "INCOMPLETE"}
    a, b = rb.read(diff(tables, "habits20_2x", "fixed20_2x")), rb.read(diff(tables, "habits5_3x", "habits20_3x"))
    up = sum(float((t.habits5_3x - t.habits20_3x).mean()) > 0 for t in tables.values())
    return {"T1": "PASS" if a["t"] >= a["crit"] else "HARM" if a["t"] <= -a["crit"] else "NULL",
            "T2": "COUNTS" if b["t"] >= b["crit"] and up >= 2 else "NO", "T1_read": a, "T2_read": b, "T2_pairs_up": up}


def report(tables, trades):
    out = decide(tables)
    for name in BOOKS:
        for c in "123":
            out[f"{name}_{c}x"] = rb.shape(pd.concat([t.set_index("date")[f"{name}_{c}x"] for t in tables.values()], axis=1).mean(axis=1))
        for k in ("funding", "price", "legs", "held"):
            out[f"{name}_{k}"] = float(np.mean([t[f"{name}_{k}"].mean() for t in tables.values()])) * (1e4 if k in ("funding", "price") else 1)
    for x, y in (("habits20", "fixed20"), ("fixed5", "fixed20"), ("habits5", "fixed20"), ("habits5", "habits20"), ("late20", "fixed20")):
        for c in "123":
            d = diff(tables, f"{x}_{c}x", f"{y}_{c}x")
            m = d.groupby([d.index.year, d.index.month]).sum()
            out[f"{x}-{y}_{c}x"] = {**rb.read(d), "by_year": {int(k): float(v.mean() * 1e4) for k, v in d.groupby(d.index.year)},
                                    "by_pair": {k: float((t[f"{x}_{c}x"] - t[f"{y}_{c}x"]).mean() * 1e4) for k, t in tables.items()},
                                    "best_month_share": float(m.max() / m.sum()), "months_up": float((m > 0).mean())}
    x = pd.concat([t.assign(pair=k, days=len(tables[k])) for k, t in trades.items()])
    x["bp"] = (x.price_pnl + x.funding_pnl - 4 * rb.COSTS[1]) * 1e4 / x.book.map(lambda b: 2 * (5 if b.endswith("5") and b != "late20" else 20)) / x.days / len(tables)
    p = x.pivot_table(index="coin", columns="book", values="bp", aggfunc="sum", fill_value=0.0)
    g = (p.habits20 - p.fixed20).sort_values(ascending=False)
    out["coins_habits20-fixed20_2x"] = {"sum": g.sum(), "top": g.head(3).to_dict(), "bottom": g.tail(3).to_dict(),
                                        "without_top3": g.iloc[3:].sum()}
    out["reasons"] = {b: v.reason.value_counts().to_dict() for b, v in x.groupby("book")}
    return out


def inputs():
    """Every price and funding file named by the coin list: present, rows, last time, sha256."""
    s, rows = pd.read_csv(LANE / "symbols.csv", dtype=str).fillna(""), []
    for v, (p, f, *_) in VENUES.items():
        for kind, folder in (("prices", p), ("funding", f)):
            for k in sorted(set(s[v]) - {""}):
                q = ROOT / "data" / folder / f"{k}.parquet"
                t = pd.read_parquet(q, columns=["t"]).t if q.exists() else []
                rows.append({"venue": v, "kind": kind, "symbol": k, "rows": len(t), "last_t": int(t.max()) if len(t) else 0,
                             "sha256": hashlib.sha256(q.read_bytes()).hexdigest() if q.exists() else ""})
    return pd.DataFrame(rows)


def run():
    files, out = inputs(), LANE / "results"
    if (files.last_t >= rb.END_MS).any():
        sys.exit("an input file holds rows at or after 2026-10-01 00:00 UTC")
    ready = {p: load(*p) for p in PAIRS}                         # every file is parsed before the one run is spent
    both = {p: sum(s[u.names.index(p[0])] is not None and s[u.names.index(p[1])] is not None for s in u.series) for p, u in ready.items()}
    print("coins with both venues:", both)
    if min(both.values()) < 400:
        sys.exit("inputs incomplete, nothing read")
    out.mkdir(exist_ok=True)
    try:
        (out / ".read_started").touch(exist_ok=False)
    except FileExistsError:
        sys.exit("already started once: this lane is read one time")
    files.to_csv(out / "inputs.csv", index=False, lineterminator="\n")
    got = {f"{a}+{b}": pair(a, b, u=ready[a, b]) for a, b in PAIRS}
    for i, name in enumerate(("daily", "trades")):
        pd.concat([v[i].assign(pair=k) for k, v in got.items()]).to_csv(
            out / f"{name}.csv.gz", index=False, float_format="%.7g", lineterminator="\n", compression={"method": "gzip", "mtime": 0})
    res = report({k: v[0] for k, v in got.items()}, {k: v[1] for k, v in got.items()})
    (out / "decision.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    if sys.argv[1:] == ["dev"]:
        g = {f"{a}+{b}": pair(a, b, True) for a, b in PAIRS}
        print(json.dumps(report({k: v[0] for k, v in g.items()}, {k: v[1] for k, v in g.items()}), indent=1, default=float))
    elif sys.argv[1:] == ["run"]:
        run()
