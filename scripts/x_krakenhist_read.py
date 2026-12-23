"""R920 x_krakenhist_v1 read (written after the freeze, before the read; PREREG section "Order" step 3).

Implements T1-T3 of experiments/x_krakenhist_v1/PREREG.md on the reconstruction frozen there (lab.krakenhist, raw
OHLC4 lag 0, n = 24 before 2026-06-02) and R275's book through lab.xfund on admitted coin-days.

    python scripts/x_krakenhist_read.py run      # once: writes results/.read_started first, refuses if it exists
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import krakenhist as kh  # noqa: E402
from lab import prereg, xfund  # noqa: E402
import run_x_krakenhist as rk  # noqa: E402

LANE, POOL, KH = rk.LANE, rk.POOL, rk.KH
RES = LANE / "results"
DAY, H = kh.DAY, kh.H
OOS0, OOS1, CUT, EEA = rk.OOS0, rk.OOS1, rk.CUT, rk.EEA
COSTS = rk.COSTS
L, TH, K = 14, 0.05, 20


def read(path, cols, lo, hi):
    return pq.read_table(path, columns=cols, filters=[("t", ">=", lo), ("t", "<", hi)]).to_pandas()


def recon_funding(sym):
    """Reconstructed settlements (t = settlement ms = applies-from hour + 1 h, rate) for hours < 2025-12-17."""
    m, s = rk.candles(KH, "mark", sym, OOS0 - 2 * DAY, OOS1), rk.candles(KH, "spot", sym, OOS0 - 2 * DAY, OOS1)
    if m is None or s is None or not len(m) or not len(s):
        return None
    r = kh.rate(kh.premium(m, s, "ohlc4"), lag_h=0)
    r = r[r.t < OOS1]                                   # the hour the rate applies to is before the cut
    return pd.DataFrame({"t": r.t.to_numpy() + H, "rate": r.rate.to_numpy()})


def universe(sym_rows, t0, nd):
    f64 = lambda s: s.to_numpy(np.float64)
    keys, series, daily_rates, used = [], [], {}, []
    for _, r in sym_rows.iterrows():
        kf = recon_funding(r.kraken)
        if kf is None:
            continue
        pub = read(POOL / "kraken" / "funding" / f"{r.kraken}.parquet", ["t", "rate"], OOS1 + 1, CUT)
        kf = pd.concat([kf, pub], ignore_index=True).sort_values("t")
        kb = read(POOL / "kraken" / "bars" / f"{r.kraken}.parquet", ["t", "close", "volume"], t0 - 7 * DAY, CUT)
        hb = read(POOL / "hyperliquid" / "bars" / f"{r.hyperliquid}.parquet", ["t", "close", "volume"],
                  t0 - 7 * DAY, CUT)
        hf = read(POOL / "hyperliquid" / "funding" / f"{r.hyperliquid}.parquet", ["t", "rate"], t0 - 7 * DAY, CUT)
        row = []
        for b, f in ((kb, kf), (hb, hf)):
            if not len(b) or not len(f):
                row.append(None)
                continue
            close, fresh = xfund.daily_prices(f64(b.t), f64(b.close), f64(b.volume), 24 * H, t0, nd)
            fs, n = xfund.daily_funding(f64(f.t), f64(f.rate), t0, nd)
            row.append(xfund.Daily.build(close, fresh, fs, n))
            daily_rates.setdefault(r.key, []).append((fs, n))
        if row[0] is None or row[1] is None:
            continue
        keys.append(r.key)
        series.append(row)
        used.append({"key": r.key, "kraken": r.kraken, "hyperliquid": r.hyperliquid,
                     "recon_hours": int((kf.t <= OOS1).sum()), "pub_hours": int(len(pub))})
    return xfund.Universe(keys, ["kraken", "hyperliquid"], series, t0, nd, 30, 0.9, 20), daily_rates, used


def allowed_array(u, sym_by_key, v_star):
    out = np.zeros((u.nd, len(u.keys)), bool)
    for c, k in enumerate(u.keys):
        v = rk.usd_volume_trailing(sym_by_key[k], u.t0, u.t0 + u.nd * DAY if u.t0 + u.nd * DAY <= CUT else CUT)
        days = ((v.index.to_numpy() - u.t0) // DAY).astype(int)
        ok = (days >= 0) & (days < u.nd)
        out[days[ok], c] = v.to_numpy()[ok] >= v_star
    return out


class AdmBook(xfund.Book):
    """R275's book; entries only on admitted coin-days, and a held pair exits on a non-admitted day (costed)."""

    def __init__(self, allowed, **kw):
        super().__init__(**kw)
        self.allowed = allowed

    def exits(self, u, d, forced_fn=None):
        out = super().exits(u, d, forced_fn)
        keep = []
        for p in self.open:
            (out.append((p, False)) if not self.allowed[d, p.coin] else keep.append(p))
        self.open = keep
        return out

    def entries(self, u, d):
        if len(self.open) >= self.slots:
            return []
        held = {p.coin for p in self.open}
        cs = []
        for c in range(len(u.keys)):
            if c in held or not self.allowed[d, c]:
                continue
            x = u.candidate(c, self.vset, d, self.lookback)
            if x is not None and x.spread >= self.threshold:
                cs.append((c, x))
        cs.sort(key=lambda z: (-z[1].spread, z[0]))
        new = [xfund.Position(c, x.lo, x.hi, d, x.spread) for c, x in cs[: self.slots - len(self.open)]]
        self.open.extend(new)
        return new


def stats(x):
    x = np.asarray(x, float) * 1e4
    se, n = rk.nw_se(x)
    return {"n": int(n), "mean_bp_day": float(x.mean()), "nw_t": float(x.mean() / se) if se > 0 else None,
            "ann_pct": float(x.mean() * 365 / 100)}


def contrast(series, e, w=120):
    s = series
    a = s[(s.index >= e) & (s.index < e + w * DAY)]
    b = s[(s.index >= e - w * DAY) & (s.index < e)]
    return float(a.mean() - b.mean()) if len(a) >= w * 0.8 and len(b) >= w * 0.8 else None


def event(series, w=120):
    c0 = contrast(series, EEA, w)
    pl = []
    for e in range(OOS0 + w * DAY, OOS1 - w * DAY + 1, DAY):
        if abs(e - EEA) >= 60 * DAY:
            c = contrast(series, e, w)
            if c is not None:
                pl.append(c)
    pl = np.array(pl)
    return {"contrast": c0, "before": float(series[(series.index >= EEA - w * DAY) & (series.index < EEA)].mean()),
            "after": float(series[(series.index >= EEA) & (series.index < EEA + w * DAY)].mean()),
            "placebos": int(len(pl)), "placebo_p_one_sided": float(np.mean(pl >= c0)) if len(pl) else None,
            "placebo_mean": float(pl.mean()) if len(pl) else None, "placebo_sd": float(pl.std()) if len(pl) else None}


def run():
    prereg.verify(LANE / "PREREG.md")
    RES.mkdir(parents=True, exist_ok=True)
    if (RES / ".read_started").exists():
        raise SystemExit("read already started: this lane is read once")
    (RES / ".read_started").write_text(pd.Timestamp.now(tz="UTC").isoformat() + "\n")
    cal = json.loads((LANE / "calibration.json").read_text())
    v_star = cal["admission"]["v_star"]
    sym = rk.symbols()
    sym_by_key = dict(zip(sym.key, sym.kraken))
    t0 = OOS0
    nd = int((CUT - t0) // DAY)                          # days 0..nd-1; last interval ends 2026-09-30 00:00
    u, drates, used = universe(sym, t0, nd)
    allowed = allowed_array(u, sym_by_key, v_star)
    book = AdmBook(allowed, vset=[0, 1], lookback=L, threshold=TH, slots=K)
    w0 = xfund.window_start(u, [0, 1], L)
    rows, trades = xfund.replay(u, book, w0)
    rows["date"] = pd.to_datetime(t0 + rows.day * DAY, unit="ms")
    rows["end_ms"] = t0 + (rows.day + 1) * DAY
    for kc, c in COSTS.items():
        rows[f"net_{kc}"] = xfund.net(rows, K, c)
    tr = pd.DataFrame(trades)
    rows.to_csv(RES / "daily.csv", index=False)
    tr.to_csv(RES / "trades.csv", index=False)
    oos = rows[rows.end_ms <= OOS1]
    pubp = rows[rows.end_ms >= OOS1 + DAY]
    out = {"read_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "prereg_sha256": prereg.verify(LANE / "PREREG.md"), "v_star": v_star, "coins": len(u.keys),
           "coins_used": used, "book_start": str(rows.date.iloc[0].date()) if len(rows) else None,
           "admitted_coin_days_oos": int(allowed[: int((OOS1 - t0) // DAY)].sum())}
    t1 = {}
    for name, z in (("oos", oos), ("2024", oos[oos.date < "2025-01-01"]), ("2025", oos[oos.date >= "2025-01-01"]),
                    ("published_2025-12-17_2026-09-30", pubp)):
        t1[name] = {kc: stats(z[f"net_{kc}"]) for kc in COSTS}
        t1[name]["held_mean"] = float(z.held.mean()) if len(z) else None
        t1[name]["funding_share"] = float(z.funding.sum() / z.gross.sum()) if len(z) and z.gross.sum() else None
        t1[name]["days_with_positions"] = int((z.held > 0).sum())
    o2 = t1["oos"]["2x"]
    out["T1"] = t1
    out["T1_verdict"] = "PASS" if o2["mean_bp_day"] > 0 and (o2["nw_t"] or 0) >= 2 else "FAIL"
    out["T1_trades"] = {"oos": int(((tr.entry_day >= w0) & ((t0 + (tr.entry_day + 1) * DAY) <= OOS1)).sum())
                        if len(tr) else 0,
                        "long_kraken_oos": int(((tr.long == "kraken") & ((t0 + (tr.entry_day + 1) * DAY) <= OOS1))
                                               .sum()) if len(tr) else 0}
    # T2: |D| and D per day over admitted coins (both venues >= 20 settlements that day), bp/day
    recs = []
    for c, k in enumerate(u.keys):
        (fk, nk), (fh, nh) = drates[k]
        dd = np.arange(nd)
        ok = (nk >= 20) & (nh >= 20) & allowed[:, c]
        recs.append(pd.DataFrame({"day": t0 + (dd[ok] - 1) * DAY, "D": 1e4 * (fk[ok] - fh[ok])}))
    dz = pd.concat(recs)
    dz = dz[dz.day < OOS1]
    absd = dz.assign(a=dz.D.abs()).groupby("day").a.mean().sort_index()
    sd_ = dz.groupby("day").D.mean().sort_index()
    net2 = pd.Series(oos.net_2x.to_numpy() * 1e4, index=(t0 + oos.day.to_numpy() * DAY))
    out["T2"] = {"absD": event(absd), "D": event(sd_), "net_2x": event(net2),
                 "coins_per_day_mean": float(dz.groupby("day").size().mean())}
    t2 = out["T2"]["absD"]
    out["T2_reading"] = ("gap appeared or widened" if t2["contrast"] is not None and t2["contrast"] > 0 and
                         (t2["placebo_p_one_sided"] or 1) <= 0.10 else "no widening beyond placebo")
    # T3: monthly 2x net 2024-01..2026-09 (continuous book)
    mon = rows.assign(m=rows.date.dt.strftime("%Y-%m")).groupby("m").net_2x.mean() * 1e4
    hl, b, se = kh.half_life_months(mon.to_numpy())
    ci = None
    if b is not None:
        lo_b, hi_b = b - 1.96 * se, b + 1.96 * se
        ci = [math.log(2) / -lo_b if lo_b < 0 else math.inf, math.log(2) / -hi_b if hi_b < 0 else math.inf]
    out["T3"] = {"monthly_net_2x_bp_day": {k: float(v) for k, v in mon.items()}, "half_life_months": hl,
                 "slope_ln_per_month": b, "slope_se": se, "slope_t": (b / se) if b is not None and se else None,
                 "half_life_ci95": ci, "nonpositive_months": int((mon <= 0).sum()), "months": int(len(mon)),
                 "segment_half_life": 6.1}
    out["cash_bp_day"], out["stake_bar_bp_day"] = 1.13, 1.52
    (RES / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    brief = {"T1": out["T1_verdict"], "oos_2x": o2, "oos_1x": t1["oos"]["1x"], "oos_3x": t1["oos"]["3x"],
             "2024_2x": t1["2024"]["2x"], "2025_2x": t1["2025"]["2x"], "pub_2x": t1["published_2025-12-17_2026-09-30"]["2x"],
             "held": t1["oos"]["held_mean"], "fshare": t1["oos"]["funding_share"], "trades": out["T1_trades"],
             "T2": {k: {kk: out["T2"][k][kk] for kk in ("before", "after", "contrast", "placebo_p_one_sided")}
                    for k in ("absD", "D", "net_2x")},
             "T3": {k: out["T3"][k] for k in ("half_life_months", "half_life_ci95", "slope_t", "nonpositive_months")},
             "coins": out["coins"], "book_start": out["book_start"]}
    print(json.dumps(brief, default=float))
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
    else:
        raise SystemExit(__doc__)
