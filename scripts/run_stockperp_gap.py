"""R547 stockperp_gap_v1: the funding gap on stock perps between Kraken (premium only, no interest term) and trade.xyz
on Hyperliquid HIP-3 (0.5 x [premium + clamp(0.01%/8 h - premium)]), as set out in
experiments/stockperp_gap_v1/PREREG.md. Kraken's reserved sample, batch 1 of 4 (docs/GATES.md).

- **Data.** Kraken: `data/kraken_hist/reserved/` (funding hourly, 1d candles) for the reserved set, read in one run of
  `run` under RESERVED-VENUE-READ; `data/kraken_hist/open/` for the open set. xyz: `data/hip3list/` (funding hourly,
  4 h candles). Every file is read with a filter t < CUTOFF (2026-11-16 00:00 UTC), so no row of R479's forward window
  (from 2026-11-16) is materialised.
- **Books** on `lab.xfund_v2` (fixed quantities, dead legs, blowout exit), the identity guard of R275 (30 days,
  correlation >= 0.9 on 20 observations):
  - C1 FIXED: short Kraken, long xyz on every eligible pair of the set, one slot per pair, no spread exit. The side was
    fixed before the freeze from the open set (`pilot`), where Kraken's stock-perp longs paid 28.4%/yr on average
    (pair means) against 7.1% on xyz. The venues' rules alone gave the opposite side in the first draft;
  - C2 R275: R275's book unchanged (L14d th5% K20), the side chosen by the trailing spread (reported).
- **Decision** on C1 alone (the batch's only candidate, ALPHA 0.05; C2 and C1 without spikes are reported): R391's batch rule (one-sided NW
  p at 1x, 2x mean > 0, trimmed mean > 0 with the top and bottom 10 days removed as GATES says, leave-two-coins-out
  mean > 0), UNREADABLE below 60 book days, below 5 pairs, or when a fail-closed check fails. The decided set is the
  nine reserved single stocks that pass the level check (median Kraken/xyz price ratio within 2% over their first 20
  common days; the open set's SKHY/SKHX pair sat at 0.14); gold (GLD token), copper and EUR are reported.

usage: python scripts/run_stockperp_gap.py run
       python scripts/run_stockperp_gap.py pilot OUT_DIR     (open set only; never touches reserved/)
"""
import hashlib
import json
import re
import math
import os
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.stats as sps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import xfund as v1  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402

LANE = ROOT / "experiments" / "stockperp_gap_v1"
TOKEN = "RESERVED-VENUE-READ"
CUTOFF_MS = int(pd.Timestamp("2026-11-16", tz="UTC").value // 10**6)
T_MIN_MS = int(pd.Timestamp("2025-01-01", tz="UTC").value // 10**6)
ALPHA = 0.05
LEVEL_TOL, LEVEL_DAYS, MIN_PAIRS = 0.02, 20, 5
N_MIN = 60
TRIM_DAYS = 10
LOOKBACK = 14
R275 = (14, 0.05, 20)
COSTS = (0.0015, 0.0030, 0.0045)          # per leg per side at 1x / 2x / 3x (assumed; PREREG "Cost")
CADENCE_MIN, CADENCE_SHARE = 20, 0.90     # settlements a day, share of settled days
SPIKE_X = 20                              # a Kraken settlement above 20x the pair's median |rate| (dividends, events)


def read(path, cols):
    """The parquet's rows with t < CUTOFF_MS only (rows of the forward window are never materialised)."""
    return pd.read_parquet(path, columns=cols, filters=[("t", "<", CUTOFF_MS)])


class Unreadable(Exception):
    pass


def check_t(df, path):
    if len(df) and (df.t.min() < T_MIN_MS or df.t.max() >= CUTOFF_MS):
        raise Unreadable(f"{path}: t outside [2025-01-01, cutoff) in ms")


def load_daily(prices, funding, vol_col, bar_h, t0, nd, drop_spikes=False):
    p = read(prices, ["t", "close", vol_col])
    g = read(funding, ["t", "rate"])
    check_t(p, prices)
    check_t(g, funding)
    if drop_spikes:   # reported sensitivity: settlements above SPIKE_X x the median |rate| set to 0 (ex-dates, events)
        med = g.rate.abs().median()
        g = g.assign(rate=g.rate.where(g.rate.abs() <= SPIKE_X * med, 0.0)) if med > 0 else g
    f64 = lambda s: s.to_numpy(np.float64)
    close, fresh = v2.daily_prices(f64(p.t), f64(p.close), f64(p[vol_col]), bar_h * v1.H, t0, nd)
    f, n = v1.daily_funding(f64(g.t), f64(g.rate), t0, nd)
    return v2.Daily.build(close, fresh, f, n, None)


def paths(r):
    kr = ROOT / "data" / "kraken_hist" / r.set
    hx = ROOT / "data" / "hip3list"
    return [kr / "candles_1d" / f"{r.kraken}.parquet", kr / "funding" / f"{r.kraken}.parquet",
            hx / "prices" / f"{r.xyz}.parquet", hx / "funding" / f"{r.xyz}.parquet"]


def check_files(sym):
    """Fail closed: every file of every row exists and is non-empty, before anything is read."""
    for _, r in sym.iterrows():
        for p in paths(r):
            if not p.is_file() or p.stat().st_size == 0:
                raise Unreadable(f"missing or empty: {p.relative_to(ROOT)}")


def load(spec, keep, drop_spikes=False):
    """Universe over the rows of `symbols.csv` whose key is in `keep`; venues kraken (route-specific folder), xyz.
    drop_spikes zeroes Kraken's spike settlements (reported sensitivity only)."""
    t0 = int(pd.Timestamp(spec["start"], tz="UTC").value // 10**6)
    nd = int((pd.Timestamp(spec["end"], tz="UTC").value // 10**6 + v1.DAY - t0) // v1.DAY + 1)
    sym = pd.read_csv(ROOT / spec["symbols"], dtype=str)
    sym = sym[sym.key.isin(keep)].reset_index(drop=True)
    check_files(sym)
    series = []
    for _, r in sym.iterrows():
        kc, kf, xc, xf = paths(r)
        series.append([load_daily(kc, kf, "volume", 24, t0, nd, drop_spikes), load_daily(xc, xf, "volume", 4, t0, nd)])
    if any(s is None for pair in series for s in pair):
        raise Unreadable("a series failed to build")
    return v1.Universe(sym.key.tolist(), ["kraken", "xyz"], series, t0, nd, spec["corr_days"], spec["corr_min"],
                       spec["corr_obs"])


def cadence(u):
    """Per pair and venue: share of settled days with at least CADENCE_MIN settlements."""
    out = {}
    for c, key in enumerate(u.keys):
        for v, s in zip(u.names, u.series[c]):
            n = np.diff(np.asarray(s.cumn, float), prepend=0.0)
            settled = n[n > 0]
            out[f"{key}/{v}"] = float((settled >= CADENCE_MIN).mean()) if len(settled) else 0.0
    return out


def level(u):
    """Per pair: median log(Kraken close / xyz close) over the first LEVEL_DAYS days both legs are fresh."""
    out = {}
    for c, key in enumerate(u.keys):
        a, h = u.series[c]
        ca, ch = np.asarray(a.close, float), np.asarray(h.close, float)
        ok = np.asarray(a.fresh, bool) & np.asarray(h.fresh, bool) & np.isfinite(ca) & np.isfinite(ch) & (ca > 0) & (ch > 0)
        r = np.log(ca[ok] / ch[ok])[:LEVEL_DAYS]
        out[key] = float(np.median(r)) if len(r) >= LEVEL_DAYS else None
    return out


def level_pass(lv):
    return [k for k, v in lv.items() if v is not None and abs(v) <= math.log1p(LEVEL_TOL)]


@dataclass
class FixedBook(v2.Book):
    """Long leg `long_leg` (0 Kraken, 1 xyz), short the other, on every eligible pair. Eligibility is R275's: both
    legs fresh, LOOKBACK days of funding on both, the identity guard. No spread exit; a pair leaves only as dead or
    blowout, and may re-enter once eligible again, LOOKBACK days after its exit at the earliest (no same-day churn)."""
    long_leg: int = 1
    cooldown: dict = None

    def exits(self, u, d, forced_fn=None):
        out, keep = [], []
        for p in self.open:
            a, h = u.series[p.coin][p.lo], u.series[p.coin][p.hi]
            reason = None
            if a.last_fresh < d or h.last_fresh < d:
                reason = "dead"
            elif v2.ratio_move(a, h, p, d) > math.log1p(self.blowout):
                reason = "blowout"
            if reason:
                out.append((p, reason))
                self.cooldown = {**(self.cooldown or {}), p.coin: d + self.lookback}
            else:
                keep.append(p)
        self.open = keep
        return out

    def entries(self, u, d):
        held = {p.coin for p in self.open}
        lo, hi = self.long_leg, 1 - self.long_leg
        new = []
        for c in range(len(u.keys)):
            if c in held or len(self.open) + len(new) >= self.slots or d < (self.cooldown or {}).get(c, -1):
                continue
            x = u.candidate(c, self.vset, d, self.lookback)
            if x is None:
                continue
            a, h = u.series[c][lo], u.series[c][hi]
            if math.isfinite(a.val[d]) and math.isfinite(h.val[d]) and a.val[d] > 0 and h.val[d] > 0:
                spread = (h.window(d, self.lookback) - a.window(d, self.lookback)) * 365.0 / self.lookback
                new.append(v2.Position(c, lo, hi, d, spread, pl_e=float(a.val[d]), ph_e=float(h.val[d])))
        self.open.extend(new)
        return new


def run_book(u, book):
    rows, trades = v2.replay(u, book, v2.window_start(u, [0, 1], LOOKBACK))
    tr = pd.DataFrame(trades)
    if not len(tr):
        tr = pd.DataFrame(columns=["coin", "long", "short", "price_pnl", "funding_pnl", "unobserved", "reason"])
    return rows, tr


def trimmed_days(x, k=TRIM_DAYS):
    """GATES' trimmed mean: the top and bottom k days removed."""
    s = np.sort(np.asarray(x, float))
    return float(s[k:-k].mean()) if len(s) > 2 * k else math.nan


def block_boot_p(x, block=10, reps=5000, seed=547):
    """Reported only: one-sided p of the mean under a circular block bootstrap of the demeaned series."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 2 * block:
        return math.nan
    rng = np.random.default_rng(seed)
    z = x - x.mean()
    nb = int(math.ceil(n / block))
    starts = rng.integers(0, n, size=(reps, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(reps, -1)[:, :n] % n
    means = z[idx].mean(axis=1)
    return float((means >= x.mean()).mean())


def t5(x):
    """Reported: iid t of the sums over non-overlapping 5-day blocks (daily nets reverse; a second estimator)."""
    x = np.asarray(x, float)
    w = x[: len(x) // 5 * 5].reshape(-1, 5).sum(axis=1)
    return float(w.mean() / (w.std(ddof=1) / math.sqrt(len(w)))) if len(w) > 2 and w.std(ddof=1) > 0 else math.nan


def summarize(u, rows, tr, slots):
    """R391's statistics on the book's 1x daily net, plus the reported rows."""
    if not len(rows):
        return {"n": 0}
    dates = pd.to_datetime(u.t0 + rows.day * v1.DAY, unit="ms").dt.normalize()
    nets = {m: pd.Series(v2.net(rows, slots, c).to_numpy(float), index=dates) for m, c in zip((1, 2, 3), COSTS)}
    first = int(np.argmax(rows.held.to_numpy() > 0)) if (rows.held > 0).any() else len(rows)
    x = nets[1].iloc[first:]
    out = {"n": int(len(x)), "first_held": str(x.index[0].date()) if len(x) else None}
    if len(x) < 3:
        return out
    _, mu, t = newey_west_t(x.to_numpy(), 10)
    held = rows.held.iloc[first:].to_numpy(float)
    pnl = tr.price_pnl.astype(float) + tr.funding_pnl.astype(float)
    by = ((pnl - 4 * COSTS[0]) / (2 * slots)).groupby(tr.coin).sum().sort_values()
    top = by.index[::-1][:2].tolist()
    cum = x.cumsum()
    out.update({
        "mean_1x_bp": float(mu * 1e4), "ann_1x_pct": float(mu * 36500), "t_nw_1x": float(t),
        "p_one_sided": float(sps.norm.sf(t)), "p_block_boot_reported": block_boot_p(x.to_numpy()),
        "t_iid_5day_reported": t5(x.to_numpy()), "acf1_reported": float(np.corrcoef(x.to_numpy()[:-1], x.to_numpy()[1:])[0, 1]),
        "sd_1x_bp": float(x.std(ddof=1) * 1e4),
        "mean_2x_bp": float(nets[2].iloc[first:].mean() * 1e4), "mean_3x_bp": float(nets[3].iloc[first:].mean() * 1e4),
        "trimmed_mean_bp": float(trimmed_days(x.to_numpy()) * 1e4),
        "trimmed_10pct_bp_reported": float(sps.trim_mean(x.to_numpy(), 0.10) * 1e4),
        "l2co_dropped": top, "l2co_mean_bp": float((x.sum() - by[top].sum()) / len(x) * 1e4),
        "by_coin_bp_per_day": {c: float(v / len(x) * 1e4) for c, v in by.items()},
        "funding_share": float(rows.funding.iloc[first:].sum() / rows.gross.iloc[first:].sum())
        if rows.gross.iloc[first:].sum() else math.nan,
        "avg_held": float(held.mean()), "capital_in_use": float(held.mean() / slots),
        "mean_1x_bp_on_capital_in_use": float(mu * 1e4 / (held.mean() / slots)) if held.mean() > 0 else math.nan,
        "max_dd_pct": float((cum - np.maximum.accumulate(np.concatenate([[0.0], cum.to_numpy()]))[1:]).min() * 100),
        "pos_day_share": float((x > 0).mean()),
        "by_month_bp_per_day": {str(k)[:7]: float(v * 1e4) for k, v in x.groupby(x.index.to_period("M")).mean().items()},
        "trades": int(len(tr)), "round_trips_by_coin": {str(k): int(v) for k, v in tr.coin.value_counts().items()},
        "short_kraken_trade_share": float((tr["short"] == "kraken").mean()) if len(tr) else math.nan,
        "unobserved_pair_days": int(rows.unobserved.iloc[first:].sum()),
        "exit_reasons": {str(k): int(v) for k, v in tr.get("reason", pd.Series(dtype=str)).value_counts().items()},
    })
    return out


def decide(r, alpha=ALPHA):
    if r.get("n", 0) < N_MIN or "p_one_sided" not in r:
        return "UNREADABLE", {}
    checks = {"p_le_alpha": r["p_one_sided"] <= alpha, "mean_2x_pos": r["mean_2x_bp"] > 0,
              "trimmed_pos": r["trimmed_mean_bp"] > 0, "l2co_pos": r["l2co_mean_bp"] > 0}
    checks = {k: bool(v) for k, v in checks.items()}
    return ("PASS" if all(checks.values()) else "FAIL"), checks


def funding_gap(u):
    """Per pair, over days both legs have settlements: mean daily funding (xyz - kraken) annualised, %/yr."""
    out = {}
    for c, key in enumerate(u.keys):
        a, h = u.series[c]
        fa, fh = np.diff(a.cumf, prepend=0.0), np.diff(h.cumf, prepend=0.0)
        ok = (np.diff(a.cumn, prepend=0) > 0) & (np.diff(h.cumn, prepend=0) > 0)
        out[key] = {"days": int(ok.sum()), "xyz_pct": float(fh[ok].mean() * 36500) if ok.any() else None,
                    "kraken_pct": float(fa[ok].mean() * 36500) if ok.any() else None,
                    "gap_pct": float((fh[ok] - fa[ok]).mean() * 36500) if ok.any() else None,
                    "kraken_above_share": float((fa[ok] > fh[ok]).mean()) if ok.any() else None}
    return out


def gap_by_month(u):
    """Reported: per month, the mean over pairs of each pair's mean daily (xyz - kraken) funding, %/yr."""
    per = {}
    for c, key in enumerate(u.keys):
        a, h = u.series[c]
        fa, fh = np.diff(a.cumf, prepend=0.0), np.diff(h.cumf, prepend=0.0)
        ok = (np.diff(a.cumn, prepend=0) > 0) & (np.diff(h.cumn, prepend=0) > 0)
        months = pd.to_datetime(u.t0 + np.arange(len(ok)) * v1.DAY, unit="ms").strftime("%Y-%m")
        df = pd.DataFrame({"m": months[ok], "g": (fh - fa)[ok] * 36500})
        for m, v in df.groupby("m").g.mean().items():
            per.setdefault(m, []).append(float(v))
    return {m: {"mean_gap_pct": float(np.mean(v)), "pairs": len(v)} for m, v in sorted(per.items())}


def units(spec, keys):
    """Pilot only (open files): median of (rate_usd / rate) / daily close per Kraken contract; 1 if rate is per hour as
    paid (rate_usd is USD per contract per hour, experiments/kraken_carry_v1/PREREG.md:49)."""
    sym = pd.read_csv(ROOT / spec["symbols"], dtype=str)
    out = {}
    for _, r in sym[sym.key.isin(keys)].iterrows():
        assert r.set == "open"
        g = read(paths(r)[1], ["t", "rate", "rate_usd"])
        c = read(paths(r)[0], ["t", "close"])
        g["d"] = g.t // v1.DAY
        c["d"] = c.t // v1.DAY
        m = g[g.rate != 0].merge(c[["d", "close"]], on="d")
        out[r.key] = float(np.median(m.rate_usd / m.rate / m.close)) if len(m) else None
    return out


def spikes(spec, keys):
    """Reported: Kraken settlements above SPIKE_X times the pair's median |rate|, and their share of its funding."""
    sym = pd.read_csv(ROOT / spec["symbols"], dtype=str)
    out = {}
    for _, r in sym[sym.key.isin(keys)].iterrows():
        g = read(paths(r)[1], ["t", "rate"])
        g = g[g.t >= int(pd.Timestamp(spec["start"], tz="UTC").value // 10**6)]
        med = g.rate.abs().median()
        big = g[g.rate.abs() > SPIKE_X * med] if med > 0 else g.iloc[:0]
        out[r.key] = {"n": int(len(big)), "share_of_sum": float(big.rate.sum() / g.rate.sum()) if g.rate.sum() else None,
                      "days": sorted({str(pd.Timestamp(t, unit="ms").date()) for t in big.t})}
    return out


def books(sp, sets, res, decides_name):
    rep, daily = {}, []
    for name, keys in sets:
        u = load(sp, keys)
        rep.setdefault("funding_gap_pct_yr", {}).update(funding_gap(u))
        rep.setdefault("funding_gap_by_month", {})[name] = gap_by_month(u)
        rep.setdefault("cadence_share", {}).update(cadence(u))
        rep.setdefault("kraken_spikes", {}).update(spikes(sp, keys))
        lv = level(u)
        rep.setdefault("level_log_ratio", {}).update(lv)
        kept = level_pass(lv)
        rep.setdefault("level_excluded", {})[name] = [k for k in keys if k not in kept]
        if name == decides_name and len(kept) < MIN_PAIRS:
            raise Unreadable(f"{len(kept)} decided pairs pass the level check (< {MIN_PAIRS})")
        if not kept:
            continue
        if kept != list(u.keys):
            u = load(sp, kept)
        keys = kept
        cands = [("C1_fixed", u, FixedBook([0, 1], LOOKBACK, -math.inf, len(keys), long_leg=1)),
                 ("C2_r275", u, v2.Book([0, 1], *R275))]
        if name == decides_name:
            cands.append(("C1_nospike", load(sp, keys, drop_spikes=True),
                          FixedBook([0, 1], LOOKBACK, -math.inf, len(keys), long_leg=1)))
        for cand, u, book in cands:
            rows, tr = run_book(u, book)
            r = summarize(u, rows, tr, book.slots)
            verdict, checks = decide(r) if (name == decides_name and cand == "C1_fixed") else ("REPORTED", {})
            rep.setdefault("books", {})[f"{name}/{cand}"] = {"verdict": verdict, "checks": checks, **r}
            if len(rows):
                d = pd.DataFrame({"date": pd.to_datetime(u.t0 + rows.day * v1.DAY, unit="ms").dt.date,
                                  "net_1x": v2.net(rows, book.slots, COSTS[0]).to_numpy(float), "held": rows.held})
                d.insert(0, "book", f"{name}/{cand}")
                daily.append(d)
            if len(tr) and res is not None:
                tr.assign(book=f"{name}/{cand}").to_csv(res / f"trades_{name}_{cand}.csv", index=False,
                                                        lineterminator="\n")
    return rep, daily


def contrast(gaps, stock_keys, fx_key="EUR"):
    """Reported: mean gap of the decided stocks minus EUR's gap (%/yr)."""
    g = [gaps[k]["gap_pct"] for k in stock_keys if gaps.get(k) and gaps[k]["gap_pct"] is not None]
    e = (gaps.get(fx_key) or {}).get("gap_pct")
    return {"stocks_mean_gap": float(np.mean(g)) if g else None, "eur_gap": e,
            "contrast": float(np.mean(g) - e) if g and e is not None else None}


def pilot(out_dir):
    """Open set only (read by R525 and in this lane's design): calibration before the freeze. Never reads reserved/."""
    sp = tomllib.loads((LANE / "spec.toml").read_text())
    sym = pd.read_csv(ROOT / sp["symbols"], dtype=str)
    opened = sym[sym.set == "open"]
    assert not (opened.set == "reserved").any()
    stocks = [k for k in opened.key if k not in ("GOLD_XAU", "SILVER")]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rep, daily = books(sp, (("open_stocks", stocks), ("open_all", opened.key.tolist())), out, None)
    rep["units_rate_usd_over_rate_over_close"] = units(sp, opened.key.tolist())
    (out / "pilot.json").write_text(json.dumps(rep, indent=1, default=str))
    if daily:
        pd.concat(daily).to_csv(out / "pilot_daily.csv", index=False, lineterminator="\n")
    return rep


def check_hashes(prereg, reserved):
    """The PREREG's input table, the rows under a `reserved/` folder only (reserved=True) or all others (False)."""
    text = Path(prereg).read_text(encoding="utf-8")
    pairs = re.findall(r"\|\s*`([^`]+)`\s*\|\s*([0-9a-f]{64})\s*\|", text)
    if not pairs:
        raise SystemExit("no input hashes in the PREREG")
    pick = [(p, h) for p, h in pairs if ("/reserved/" in p) == reserved]
    for path, digest in pick:
        got = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"{path} changed since the freeze: {got} != {digest}")
    return pick


def start_read(res):
    """One run: an exclusive sentinel, created after every non-reserved check and before any reserved byte is read."""
    res.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(res / ".read_started", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit("results/.read_started exists: this lane runs once")


def run(lane=LANE):
    from lab.prereg import verify
    verify(lane / "PREREG.md")
    if TOKEN not in (lane / "PREREG.md").read_text():
        raise SystemExit(f"the frozen PREREG does not declare {TOKEN}")
    sp = tomllib.loads((lane / "spec.toml").read_text())
    sym = pd.read_csv(ROOT / sp["symbols"], dtype=str)
    check_files(sym)                                   # existence and size only, every row
    check_hashes(lane / "PREREG.md", reserved=False)   # code, docs, open data
    res = lane / "results"
    start_read(res)
    check_hashes(lane / "PREREG.md", reserved=True)    # the reserved files' bytes, after the sentinel
    decided = sym[(sym.set == "reserved") & (sym.decides == "yes")].key.tolist()
    reserved = sym[sym.set == "reserved"].key.tolist()
    opened = sym[sym.set == "open"].key.tolist()
    rep = {"cutoff_utc": "2026-11-16T00:00:00Z", "costs_per_leg_side": COSTS, "alpha": ALPHA,
           "decided_set": decided}
    try:
        b, daily = books(sp, (("reserved_stocks", decided), ("reserved_all", reserved), ("placebo_eur", ["EUR"]),
                              ("open_set", opened)), res, "reserved_stocks")
        rep.update(b)
        kept = [k for k in decided if k not in rep["level_excluded"]["reserved_stocks"]]
        bad = {k: v for k, v in rep["cadence_share"].items() if k.split("/")[0] in kept and v < CADENCE_SHARE}
        rep["cadence_failures"] = bad
        if bad:
            for k in [k for k in rep["books"] if k.startswith("reserved_stocks/")]:
                rep["books"][k]["verdict"] = "UNREADABLE"
        rep["contrast_pct_yr"] = contrast(rep["funding_gap_pct_yr"], kept)
    except Unreadable as e:
        rep["unreadable"] = str(e)
        daily = []
    if daily:
        pd.concat(daily).to_csv(res / "daily.csv", index=False, lineterminator="\n")
    (res / "report.json").write_text(json.dumps(rep, indent=1, default=str))
    print(json.dumps({k: {kk: v.get(kk) for kk in ("verdict", "checks", "n", "mean_1x_bp", "t_nw_1x", "mean_2x_bp",
                                                   "capital_in_use", "short_kraken_trade_share")}
                      for k, v in rep.get("books", {}).items()}, indent=1, default=str))
    return rep


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["run"]:
        run()
    elif len(a) == 2 and a[0] == "pilot":
        pilot(a[1])
    else:
        raise SystemExit(__doc__)
