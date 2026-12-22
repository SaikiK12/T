"""R565 carry_band_v1: the carry book with its signal speed, slot price and entry/exit thresholds computed from the
pair's own past (lab/carry_band.py), against R275's fixed rule (14-day mean, enter 5%/yr, leave 2.5%/yr), on the lab's
v2 engine, R525's universe and costs. Specification: experiments/carry_band_v1/PREREG.md.

- Signal of coin c on day d: m = EWMA (gain lam) of the daily funding difference in bp, past and present days only.
- Refit on the first day with MIN_DAYS of history and then on the first day of every calendar month, from the trailing
  WINDOW days of the coins eligible on that day (fresh on both venues, identity guard passed): lam, h, a, b.
- Enter when |m| >= b (long the venue that pays less, widest first, free slots only); leave when the held side's
  m <= a; dead legs and blowouts leave as in the base book.
- Both books start on the first fit day, so both pay their first entries.

usage: python scripts/run_carry_band.py dev  A B [end]   (development: days before 2026-05-01 only)
       python scripts/run_carry_band.py run              (after the freeze; once)
"""
import hashlib
import json
import math
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import carry_band as cb  # noqa: E402
from lab import xfund as v1  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from lab.events import clustered_t  # noqa: E402
from scripts import run_carry_v2_audit as loader  # noqa: E402

LANE = ROOT / "experiments" / "carry_band_v1"
SPEC = ROOT / "experiments" / "gap_breadth_v1" / "spec.toml"
SYMBOLS = "experiments/carry_band_v1/symbols.csv"      # R525's keys that Kraken, Bitfinex or Deribit also lists
SLOTS, WINDOW, MIN_DAYS, MIN_COINS = 20, 180, 60, 5
GAMMA = 28.0                     # bp to open or to close one pair at 2x costs: two legs at 14 bp
COSTS = (0.0007, 0.0014, 0.0021)
DEV_END = "2026-04-30"
END_MS = 1790812800000                # 2026-10-01 00:00 UTC: no input row at or after it
KRAKEN = [("kraken", b) for b in ("binance", "gate", "hyperliquid", "kucoin")]
GENERAL = [("deribit", b) for b in ("binance", "gate", "hyperliquid", "kucoin")] + [
    ("binance", "gate"), ("binance", "hyperliquid"), ("binance", "kucoin"), ("gate", "hyperliquid"),
    ("gate", "kucoin"), ("hyperliquid", "kucoin")]


def gaps(u, vset):
    """days x coins: funding of vset[1] minus vset[0], bp a day; NaN when either venue did not settle that day."""
    y = np.full((u.nd, len(u.keys)), np.nan)
    for c in range(len(u.keys)):
        p, q = u.series[c][vset[0]], u.series[c][vset[1]]
        if p is None or q is None:
            continue
        for d in range(1, u.nd):
            if p.cumn[d] > p.cumn[d - 1] and q.cumn[d] > q.cumn[d - 1]:
                y[d, c] = (q.fund_on(d) - p.fund_on(d)) * 1e4
    return y


def month_start(u, d):
    return pd.Timestamp(u.t0 + d * v1.DAY, unit="ms").day == 1


class BandBook(v2.Book):
    """R275's book with the fitted signal and thresholds. `fits` keeps the parameters by day."""

    def __init__(self, u, vset, y, slots=SLOTS, gamma=GAMMA, late=0):
        super().__init__(vset, 14, 0.0, slots)
        self.y, self.gamma, self.late, self.p, self.m, self.fits = y, gamma, late, None, None, []

    def refit(self, u, d):
        if self.p is not None and not month_start(u, d):
            return
        cols = [c for c in range(len(u.keys)) if u.candidate(c, self.vset, d, 14) is not None]
        if len(cols) < MIN_COINS:
            return
        w = self.y[max(d + 1 - WINDOW, 0): d + 1][:, cols]
        if int(np.isfinite(w).any(axis=1).sum()) < MIN_DAYS:
            return
        p = cb.fit(w, self.gamma, self.slots)
        if p is None:
            return
        m = cb.filtered(self.y, p["lam"])
        if self.late:                                   # the order goes in `late` days after the signal
            m = np.vstack([np.full((self.late, m.shape[1]), np.nan), m[:-self.late]])
        self.p, self.m = p, m
        self.fits.append({"day": d, "coins": len(cols), **p})

    def exits(self, u, d, forced_fn=None):
        self.refit(u, d)
        out, keep = [], []
        for p in self.open:
            a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
            why = None
            if a.last_fresh < d or h.last_fresh < d:
                why = "dead"
            elif v2.ratio_move(a, h, p, d) > math.log1p(self.blowout):
                why = "blowout"
            elif a.fresh[d] and h.fresh[d]:
                m = self.m[d, p.coin] * (1.0 if p.hi == self.vset[1] else -1.0)
                if not m > self.p["a"]:
                    why = "spread"
            (out.append((p, why)) if why else keep.append(p))
        self.open = keep
        return out

    def entries(self, u, d):
        if self.p is None or len(self.open) >= self.slots:
            return []
        held, cs = {p.coin for p in self.open}, []
        for c in np.flatnonzero(np.abs(self.m[d]) >= self.p["b"]):
            if c in held or u.candidate(int(c), self.vset, d, 14) is None:
                continue
            lo, hi = (self.vset[0], self.vset[1]) if self.m[d, c] > 0 else (self.vset[1], self.vset[0])
            a, h = u.series[c][lo], u.series[c][hi]
            if a.val[d] > 0 and h.val[d] > 0:
                cs.append((-abs(self.m[d, c]), int(c), lo, hi))
        new = [v2.Position(c, lo, hi, d, -z * 365 / 1e4, pl_e=float(u.series[c][lo].val[d]),
                           ph_e=float(u.series[c][hi].val[d])) for z, c, lo, hi in sorted(cs)[:self.slots - len(self.open)]]
        self.open.extend(new)
        return new


def first_fit_day(u, vset, y):
    """First day on which the band book can be fitted (the start of both books), or None."""
    b = BandBook(u, vset, y)
    for d in range(v2.window_start(u, vset, 14), u.nd - 1):
        if int(np.isfinite(y[max(d + 1 - WINDOW, 0): d + 1]).any(axis=1).sum()) < MIN_DAYS:
            continue
        b.refit(u, d)
        if b.p is not None:
            return d
    return None


def pair(a, b, end=None):
    """Daily table of the two books of one pair: day, and for each book gross, funding, legs, held; trades; fits."""
    spec = tomllib.loads(SPEC.read_text())
    spec["symbols"] = SYMBOLS
    if end:
        spec["end"] = end
    u = loader.load(spec, v2, {a, b})
    vset = [u.names.index(a), u.names.index(b)]
    y = gaps(u, vset)
    d0 = first_fit_day(u, vset, y)
    if d0 is None:
        return None
    band = BandBook(u, vset, y)
    late = BandBook(u, vset, y, late=1)
    out, trades = [], []
    for name, book in (("fixed", v2.Book(vset, 14, 0.05, SLOTS)), ("band", band),
                       ("late", late)):
        rows, tr = v2.replay(u, book, d0)
        for k, c in zip(("1x", "2x", "3x"), COSTS):
            rows[f"net_{k}"] = v2.net(rows, SLOTS, c)
        out.append(rows.set_index("day").add_prefix(f"{name}_"))
        trades += [{"pair": f"{a}+{b}", "book": name, **t} for t in tr]
    t = pd.concat(out, axis=1)
    t.insert(0, "date", pd.to_datetime(u.t0 + t.index.to_numpy() * v1.DAY, unit="ms"))
    cols = ["pair", "book", "coin", "long", "short", "entry_day", "exit_day", "spread_in", "reason", "price_pnl",
            "funding_pnl", "unobserved"]
    fits = pd.concat([pd.DataFrame(x.fits).assign(book=n) for n, x in (("band", band), ("late", late))])
    return t.reset_index(), pd.DataFrame(trades, columns=cols), fits


def show(name, t, trades, fits):
    n = len(t)
    print(f"{name}: {n} days from {t.date.min().date()} to {t.date.max().date()}")
    for k in ("fixed", "band", "late"):
        x = trades[trades.book == k]
        print(f"  {k:6} net 1x/2x/3x " + " ".join(f"{t[f'{k}_net_{c}'].mean() * 1e4:6.2f}" for c in ("1x", "2x", "3x"))
              + f" bp/day | funding {x.funding_pnl.sum() / n / 2 / SLOTS * 1e4:6.2f} price "
              f"{x.price_pnl.sum() / n / 2 / SLOTS * 1e4:6.2f} | trades {len(x)} held {t[f'{k}_held'].mean():.1f}")
    print(fits[fits.book == "band"].tail(4).round(2).to_string(index=False))


def contrast(tables, names, cost="2x", book="band", start=None):
    """Equal-weight mean over pairs of (book minus fixed) net a day at a cost level, a Series by date."""
    d = pd.concat({n: tables[n].set_index("date")[f"{book}_net_{cost}"] - tables[n].set_index("date")[f"fixed_net_{cost}"]
                   for n in names if n in tables}, axis=1).mean(axis=1, skipna=True).dropna()
    return d if start is None else d[d.index > pd.Timestamp(start)]


def read(d):
    """{days, months, bp a day, t with standard errors clustered by calendar month, its 97.5% critical value}."""
    mon = (d.index.year * 12 + d.index.month).to_numpy()
    g = len(np.unique(mon))
    _, mu, t = clustered_t(d.to_numpy(), mon)
    return {"days": len(d), "months": g, "bp_day": float(mu * 1e4), "t": float(t),
            "crit": float(student.ppf(0.975, g - 1))}


def decide(tables):
    """The frozen decision, both at 2x costs. T2 (the pairs without Kraken, whole window) decides, T1 (Kraken pairs
    after DEV_END) must agree in sign. HARM when T2's t <= -crit; PASS when T2's t >= crit and T1's mean > 0; else NULL."""
    t1 = read(contrast(tables, ["+".join(p) for p in KRAKEN], start=DEV_END))
    t2 = read(contrast(tables, ["+".join(p) for p in GENERAL]))
    v = "HARM" if t2["t"] <= -t2["crit"] else "PASS" if t2["t"] >= t2["crit"] and t1["bp_day"] > 0 else "NULL"
    return {"verdict": v, "T1_kraken": t1, "T2_general": t2}


def coin_parts(tables, trades, names, cost=COSTS[1], start=None):
    """bp a day that each coin adds to (band minus fixed), trades entered after `start`, summed over the pairs that
    were run and divided by their number. A trade earns price + funding - 4 legs of cost, on 2 x SLOTS units."""
    names = [n for n in names if n in tables]
    out = []
    for n in names:
        t, x = tables[n], trades[trades.pair == n]
        days = t.date if start is None else t.date[t.date > pd.Timestamp(start)]
        x = x[x.entry_day >= t.day[days.index[0]]] if len(days) else x.iloc[:0]
        sign = x.book.map({"band": 1.0, "fixed": -1.0}).fillna(0.0)
        out.append((sign * (x.price_pnl + x.funding_pnl - 4 * cost)).groupby(x.coin).sum() * 1e4 / (2 * SLOTS) / len(days))
    return (pd.concat(out).groupby(level=0).sum() / len(names)).sort_values(ascending=False)


def shape(x):
    """Rule 17's line for a daily net series: bp a day, sd, skew, share of days above 0, worst and best month, and the
    share of the total that the best month carries."""
    b = x * 1e4
    m = b.groupby([b.index.year, b.index.month]).sum()
    return {"bp_day": b.mean(), "sd": b.std(), "skew": b.skew(), "days_up": (b > 0).mean(), "worst_day": b.min(),
            "worst_month_bp": m.min(), "best_month_bp": m.max(), "best_month_share": m.max() / m.sum()}


def group(tables, trades, names, start):
    """Everything promised for one set of pairs."""
    names = [n for n in names if n in tables]
    cut = pd.Timestamp(start or "1970-01-01")
    out = {"pairs": names}
    for b in ("fixed", "band", "late"):
        for c in ("1x", "2x", "3x"):
            x = pd.concat({n: tables[n].set_index("date")[f"{b}_net_{c}"] for n in names}, axis=1).mean(axis=1)
            out[f"{b}_{c}"] = shape(x[x.index > cut])
        for col in ("funding", "gross", "legs", "held"):
            x = pd.concat({n: tables[n].set_index("date")[f"{b}_{col}"] for n in names}, axis=1).mean(axis=1)
            k = 1e4 / (2 * SLOTS) if col in ("funding", "gross") else 1.0
            out[f"{b}_{col}_day"] = float(x[x.index > cut].mean() * k)
    for b in ("band", "late"):
        for c in ("1x", "2x", "3x"):
            d = contrast(tables, names, c, b, start)
            out[f"{b}_minus_fixed_{c}"] = {**read(d), "by_year": {int(y): float(v.mean() * 1e4) for y, v in
                                                                 d.groupby(d.index.year)}}
    for c in ("1x", "2x", "3x"):
        out[f"by_pair_{c}"] = {n: float(contrast(tables, [n], c, start=start).mean() * 1e4) for n in names}
    d = contrast(tables, names, start=start)
    full = d[d.index >= (d.index[0] + pd.offsets.MonthBegin(0))]
    out["band_minus_fixed_2x_full_months"] = read(full)
    p = coin_parts(tables, trades, names, start=start)
    # the difference that no trade entered in the window explains: positions carried in, and T1's days after an exit
    whole = out["band_minus_fixed_2x"]["bp_day"]
    out["coins"] = {"sum_bp_day": float(p.sum()), "carried_in_bp_day": float(whole - p.sum()), "top": {k: float(v) for k, v in p.head(3).items()},
                    "bottom": {k: float(v) for k, v in p.tail(3).items()}, "without_top1": float(p.iloc[1:].sum()),
                    "without_top3": float(p.iloc[3:].sum())}
    return out


def inputs():
    """One row per price and funding file that the frozen coin list and venues name: present or not, sha256, last time."""
    spec = tomllib.loads(SPEC.read_text())
    sym = pd.read_csv(ROOT / SYMBOLS, dtype=str).fillna("")
    rows, used = [], {x for p in KRAKEN + GENERAL for x in p}
    for v in spec["venues"]:
        for s in sorted(set(sym[v["name"]]) - {""}) if v["name"] in used else []:
            for k in ("prices", "funding"):
                f = ROOT / "data" / v[k] / f"{s}.parquet"
                r = {"venue": v["name"], "kind": k, "symbol": s, "present": f.exists()}
                if r["present"]:
                    t = pd.read_parquet(f, columns=["t"]).t
                    r |= {"rows": len(t), "last_t": int(t.max()) if len(t) else None,
                          "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
                rows.append(r)
    return pd.DataFrame(rows, columns=["venue", "kind", "symbol", "present", "rows", "last_t", "sha256"])


def safe_pair(a, b):
    """pair(), with an error returned as text: one bad pair must not lose the only run."""
    try:
        return pair(a, b)
    except Exception as e:                                                          # noqa: BLE001
        return f"{type(e).__name__}: {e}"


def verdict(got):
    """decision.json's content but for the inputs, from {pair: (daily, trades, fits), None or an error text}."""
    left = {k: v or "no fit" for k, v in got.items() if not isinstance(v, tuple)}
    ok = {k: v for k, v in got.items() if isinstance(v, tuple)}
    tables = {k: v[0] for k, v in ok.items()}
    sets = {"kraken": (["+".join(p) for p in KRAKEN], DEV_END), "general": (["+".join(p) for p in GENERAL], None)}
    n1, n2 = (sum(n in tables for n in names) for names, _ in sets.values())
    res = decide(tables) if n1 >= 3 and n2 >= 8 else {"verdict": "INCOMPLETE"}
    res["left_out"] = left
    sets["general_after_development"] = (sets["general"][0], DEV_END)
    sets["general_without_binance"] = ([n for n in sets["general"][0] if "binance" not in n], None)
    for k, (names, start) in sets.items():
        if any(n in tables for n in names):
            res[k] = group(tables, pd.concat([v[1] for v in ok.values()]), names, start)
    return res


def run():
    from concurrent.futures import ProcessPoolExecutor
    files = inputs()                                             # checked before the one run is spent
    late = files[files.last_t >= END_MS]
    if len(late):
        sys.exit(f"{len(late)} input files hold rows at or after 2026-10-01 00:00 UTC, the first {late.symbol.iloc[0]}")
    out = LANE / "results"
    out.mkdir(parents=True, exist_ok=True)
    try:
        (out / ".read_started").touch(exist_ok=False)
    except FileExistsError:
        sys.exit("already started once: this lane is read one time")
    files.to_csv(out / "inputs.csv", index=False, lineterminator="\n")
    todo = KRAKEN + GENERAL
    with ProcessPoolExecutor(3) as ex:
        got = dict(zip(["+".join(p) for p in todo], ex.map(safe_pair, *zip(*todo))))
    ok = {k: v for k, v in got.items() if isinstance(v, tuple)}
    if ok:
        for name, i in (("daily", 0), ("trades", 1), ("fits", 2)):
            x = pd.concat([v[i].assign(pair=k) for k, v in ok.items()])
            x.to_csv(out / f"{name}.csv.gz", index=False, float_format="%.7g", lineterminator="\n",
                     compression={"method": "gzip", "mtime": 0})
    miss = files[~files.present]
    res = verdict(got) | {"input_files": int(files.present.sum()),
                          "missing_inputs": sorted(set(miss.venue + "/" + miss.symbol))}
    (out / "decision.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    for k, v in ok.items():
        show(k, *v)
    print(json.dumps({k: v for k, v in res.items() if "kraken" not in k.lower()[:6] and not k.startswith("general")},
                     indent=1, default=float))


def main(argv):
    if argv[0] == "dev":
        end = argv[3] if len(argv) > 3 else DEV_END
        if end > DEV_END:
            sys.exit("development reads nothing after " + DEV_END)
        r = pair(argv[1], argv[2], end)
        print("no fit") if r is None else show("+".join(argv[1:3]), *r)
    elif argv[0] == "run":
        run()


if __name__ == "__main__":
    main(sys.argv[1:])
