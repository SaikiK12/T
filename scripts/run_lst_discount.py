"""R553 lst_discount_v1: the LST discount on Binance (WBETH/ETH, BNSOL/SOL) as a resting-quote (maker) overlay.

The rule (experiments/lst_discount_v1/PREREG.md):
- fair rate at the open of hour k = the 90th percentile of the 168 previous hourly closes (the Gemini agent's
  envelope, scripts/five_family_extension_lab.py:131-145), defined from k = 168 on;
- flat: a post-only bid at min(fair * exp(E/1e4), last trade * (1 - 1 bp)), re-priced at each hour open;
- long the LST (bought with the underlying): a post-only ask at max(fair * exp(X/1e4), last trade * (1 + 1 bp)),
  re-priced at each hour open;
- a quote fills at its own price only in a minute with volume > 0 whose low is strictly below the bid (high strictly
  above the ask); a quote placed after a fill is live from the next minute;
- fee per side: 7.5 bp at 1x (Binance regular tier paying in BNB), with 2x, 3x and 10 bp (no BNB) reported.

usage: python scripts/run_lst_discount.py run      (once; refuses if results/.read_started exists)
       python scripts/run_lst_discount.py power    (the decision rule's power on simulated trips; no data read)
"""
import csv
import hashlib
import json
import math
import os
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments" / "lst_discount_v1"
H = 3_600_000
D = 86_400_000
END_MS = 1_794_960_000_000            # 2026-11-18 00:00 UTC: nothing at or after this time is read
SEALED_FROM = "2026-11-18"
TAIL = (1_759_968_000_000, 1_760_659_200_000)   # 2025-10-09 00:00 .. 2025-10-17 00:00 UTC, reported apart
LOOKBACK, PCT_IDX = 168, int(0.90 * 168)        # index 151 of a full window (Gemini also used partial ones)
OFFSET = 1e-4                         # post-only guard: 1 bp inside the last trade
FEES = {"1x": 7.5, "2x": 15.0, "3x": 22.5, "noBNB": 10.0}   # bp per side
BAR = 0.39                            # bp a day of the stake, net at 1x
T_CRIT = 2.50                         # one-sided, Bonferroni over 4 rows at alpha 0.05
BEST_YEAR_MAX = 0.60                  # best calendar year's share of the net sum
MIN_TRIPS = 10
PAIRS = {"WBETHETH": "WBETH/ETH", "BNSOLSOL": "BNSOL/SOL"}
RULES = {("WBETHETH", "gemini"): (-15.0, -3.0), ("BNSOLSOL", "gemini"): (-25.0, -5.0),
         ("WBETHETH", "fitted"): (-30.0, 0.0), ("BNSOLSOL", "fitted"): (-30.0, 0.0)}
STAKE_EUR = 2000.0
CASH = {"USD T-bill": 1.13, "Livret A": 0.47}


def _ms(x):
    x = np.asarray(x, dtype=np.int64)
    return np.where(x > 10**14, x // 1000, x)        # 2025+ files are in microseconds


def load_klines(folder, sym, interval):
    """Open time (ms), high, low, close, volume, quote volume; sorted, deduplicated, before END_MS."""
    parts = []
    for f in sorted(Path(folder).glob(f"{sym}-{interval}-*.zip")):
        if sealed(f.name):
            continue                                  # a file dated in the sealed window is never opened
        with zipfile.ZipFile(f) as z:
            for n in z.namelist():
                a = np.loadtxt(z.open(n), delimiter=",", usecols=(0, 2, 3, 4, 5, 7), ndmin=2)
                parts.append(a)
    a = np.concatenate(parts)
    t = _ms(a[:, 0].astype(np.int64))
    order = np.argsort(t, kind="stable")
    t, a = t[order], a[order]
    keep = np.concatenate([[True], np.diff(t) > 0]) & (t < END_MS)
    return {"t": t[keep], "h": a[keep, 1], "l": a[keep, 2], "c": a[keep, 3], "v": a[keep, 4], "qv": a[keep, 5]}


def fair_by_hour(t1, c1):
    """{hour open ms: fair} from the 168 previous hourly closes; requires a gap-free hourly series."""
    if len(t1) and not np.all(np.diff(t1) == H):
        raise SystemExit("hourly series has gaps: the fair window would not be 168 hours")
    out = {}
    for k in range(LOOKBACK, len(t1)):
        out[int(t1[k])] = float(np.sort(c1[k - LOOKBACK:k])[PCT_IDX])
    return out


def simulate(m, fair, E, X):
    """Resting-quote replay on minute candles. Returns trips as dicts (fill times and prices); fees not applied."""
    t, hi, lo, cl, v, qv = m["t"], m["h"], m["l"], m["c"], m["v"], m["qv"]
    trips, pos, order, cur_hour, last_c, ent = [], False, None, None, None, None
    eE, eX = math.exp(E / 1e4), math.exp(X / 1e4)
    for i in range(len(t)):
        hr = int(t[i]) // H * H
        if hr != cur_hour:                       # hour open: re-price from the fair known now
            cur_hour = hr
            f = fair.get(hr)
            if f is None or last_c is None:
                order = None
            elif pos:
                order = max(f * eX, last_c * (1 + OFFSET))
            else:
                order = min(f * eE, last_c * (1 - OFFSET))
        if order is not None and v[i] > 0:
            if not pos and lo[i] < order:
                pos, ent = True, (int(t[i]), order, float(qv[i]))
                f = fair.get(hr)
                order = max(f * eX, float(cl[i]) * (1 + OFFSET))      # live from the next minute
            elif pos and hi[i] > order:
                trips.append({"entry_ms": ent[0], "entry_px": ent[1], "entry_qv": ent[2], "exit_ms": int(t[i]),
                              "exit_px": order, "exit_qv": float(qv[i]), "open_at_end": 0})
                pos, ent = False, None
                f = fair.get(hr)
                order = min(f * eE, float(cl[i]) * (1 - OFFSET))
        if v[i] > 0:
            last_c = float(cl[i])
    if pos:                                      # marked at the last trade, charged a fee like any exit
        trips.append({"entry_ms": ent[0], "entry_px": ent[1], "entry_qv": ent[2], "exit_ms": int(t[-1]),
                      "exit_px": last_c, "exit_qv": 0.0, "open_at_end": 1})
    for tr in trips:
        tr["gross_bp"] = math.log(tr["exit_px"] / tr["entry_px"]) * 1e4
    return trips


def in_tail(tr):
    return tr["entry_ms"] < TAIL[1] and tr["exit_ms"] >= TAIL[0]


def day_closes(m):
    """Last traded close of each UTC day (carried forward), {day ms: close}."""
    out, last = {}, None
    for ti, ci, vi in zip(m["t"], m["c"], m["v"]):
        if vi > 0:
            last = float(ci)
        if last is not None:
            out[int(ti) // D * D] = last
    return out


def daily_pnl(trips, closes, fee, days):
    """Mark-to-market bp of the stake per day; fees on the fill days. Sums to the trips' net."""
    pnl = {d: 0.0 for d in days}
    held = {d: 0 for d in days}
    for tr in trips:
        d0, d1 = tr["entry_ms"] // D * D, tr["exit_ms"] // D * D
        prev = tr["entry_px"]
        d = d0
        while d <= d1:
            px = tr["exit_px"] if d == d1 else closes.get(d, prev)
            x = math.log(px / prev) * 1e4 - (fee if d == d0 else 0.0) - (fee if d == d1 else 0.0)
            if d in pnl:
                pnl[d] += x
                held[d] = 1
            prev = px
            d += D
    return pnl, held


def row_stats(net, years, ydays, days_total, daily, months):
    """The decision's inputs for one row. net: per-trip net bp; years: exit year of each trip."""
    n = len(net)
    s = float(np.sum(net)) if n else 0.0
    sd = float(np.std(net, ddof=1)) if n > 1 else float("nan")
    t = s / (sd * math.sqrt(n)) if n > 1 and sd > 0 else float("nan")
    by_year = {}
    for y in sorted(ydays):
        sel = [x for x, yy in zip(net, years) if yy == y]
        by_year[y] = {"trips": len(sel), "net_bp": float(sum(sel)), "days": ydays[y],
                      "bp_day": float(sum(sel)) / ydays[y] if ydays[y] else float("nan")}
    best = max((b["net_bp"] for b in by_year.values()), default=0.0)
    share = best / s if s > 0 else float("nan")
    vals = list(daily.values())
    return {"trips": n, "net_sum_bp": s, "mean_bp": s / n if n else float("nan"), "sd_bp": sd,
            "bp_day": s / days_total, "se_bp_day": sd * math.sqrt(n) / days_total if n > 1 else float("nan"),
            "t": t, "best_year_share": share, "by_year": by_year,
            "pos_day_share": sum(1 for x in vals if x > 0) / len(vals) if vals else float("nan"),
            "pos_day_share_active": (sum(1 for x in vals if x > 0) / max(1, sum(1 for x in vals if x != 0))),
            "worst_month_bp": min(months.values()) if months else float("nan"),
            "worst_month": min(months, key=months.get) if months else ""}


def row_pass(r):
    return (r["trips"] >= MIN_TRIPS and r["bp_day"] >= BAR and r["t"] >= T_CRIT
            and r["best_year_share"] <= BEST_YEAR_MAX)


def decide(rows):
    """PASS if any of the four rows passes at 1x, else FAIL."""
    return "PASS" if any(row_pass(r) for r in rows) else "FAIL"


def power(n_trips, mean_bp, sd_bp, years=3.0, nsim=4000, seed=553):
    """Share of simulated books (normal trips, spread evenly over the years) that pass the frozen rule."""
    rng = np.random.default_rng(seed)
    days = int(365 * years)
    ydays = {y: days // int(years) for y in range(int(years))}
    hits = 0
    for _ in range(nsim):
        net = list(rng.normal(mean_bp, sd_bp, n_trips))
        yrs = [int(i * years / n_trips) for i in range(n_trips)]
        r = row_stats(net, yrs, ydays, days, {0: 0.0}, {"m": 0.0})
        hits += decide([r]) == "PASS"
    return hits / nsim


def check_hashes(prereg):
    import re
    pairs = re.findall(r"\|\s*`([^`]+)`\s*\|\s*([0-9a-f]{64})\s*\|", Path(prereg).read_text(encoding="utf-8"))
    if not pairs:
        raise SystemExit("no input hashes in the PREREG")
    for path, digest in pairs:
        got = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"{path} changed since the freeze: {got} != {digest}")
    return pairs


def sealed(name):
    """True for a kline file dated on or after SEALED_FROM (its bytes are never read)."""
    stem = Path(name).stem
    parts = stem.split("-", 2)
    if len(parts) < 3:
        return False
    date = parts[2]
    return date >= SEALED_FROM[:len(date)]


def check_data(folder, provenance):
    """Every file's sha256 against the provenance record; a sealed-window file is checked by name only."""
    p = json.loads(Path(provenance).read_text())
    want = {f["path"]: ("sealed" if sealed(f["path"]) else f["sha256"]) for f in p["file_hashes"]}
    have = {str(x.relative_to(folder)): ("sealed" if sealed(x.name) else hashlib.sha256(x.read_bytes()).hexdigest())
            for x in sorted(Path(folder).rglob("*")) if x.is_file()}
    if have != want:
        raise SystemExit(f"{folder} differs from {provenance}: {sorted(set(have.items()) ^ set(want.items()))[:4]}")


def window_days(start_ms):
    days = [d for d in range(start_ms // D * D, END_MS, D) if not (TAIL[0] <= d < TAIL[1])]
    return days


def compute(data1h, data1m):
    out_rows, trips_out, daily_out = [], [], []
    for sym in PAIRS:
        k1 = load_klines(data1h, sym, "1h")
        fair = fair_by_hour(k1["t"], k1["c"])
        m = load_klines(data1m, sym, "1m")
        closes = day_closes(m)
        days = window_days(int(k1["t"][LOOKBACK]))       # days from the first fair hour's day, tail week out
        ydays = {}
        for d in days:
            y = int(np.datetime64(d, "ms").astype("datetime64[Y]").astype(int) + 1970)
            ydays[y] = ydays.get(y, 0) + 1
        for rule in ("gemini", "fitted"):
            E, X = RULES[(sym, rule)]
            trips = simulate(m, fair, E, X)
            main = [tr for tr in trips if not in_tail(tr)]
            tail = [tr for tr in trips if in_tail(tr)]
            minutes_in = sum((tr["exit_ms"] - tr["entry_ms"]) for tr in main) / (len(days) * D)
            for fk, fee in FEES.items():
                net = [tr["gross_bp"] - 2 * fee for tr in main]
                yrs = [int(np.datetime64(tr["exit_ms"], "ms").astype("datetime64[Y]").astype(int) + 1970)
                       for tr in main]
                pnl, held = daily_pnl(main, closes, fee, days)
                months = {}
                for d, x in pnl.items():
                    mo = str(np.datetime64(d, "ms").astype("datetime64[M]"))
                    months[mo] = months.get(mo, 0.0) + x
                r = row_stats(net, yrs, ydays, len(days), pnl, months)
                r.update({"pair": PAIRS[sym], "rule": rule, "E": E, "X": X, "fee_side_bp": fee, "cost": fk,
                          "days": len(days), "time_in_trade": minutes_in, "eur_day": r["bp_day"] * STAKE_EUR / 1e4,
                          "tail_trips": len(tail), "tail_net_bp": sum(tr["gross_bp"] - 2 * fee for tr in tail),
                          "open_at_end": sum(tr["open_at_end"] for tr in main),
                          "median_fill_minute_quote_volume": float(np.median([tr["entry_qv"] for tr in main]))
                          if main else float("nan")})
                r["pass"] = row_pass(r)
                out_rows.append(r)
                if fk == "1x":
                    for d in days:
                        daily_out.append({"pair": PAIRS[sym], "rule": rule, "date": str(np.datetime64(d, "ms"))[:10],
                                          "in_trade": held[d], "net_bp_1x": round(pnl[d], 4)})
            for tr in trips:
                trips_out.append({"pair": PAIRS[sym], "rule": rule, "tail_week": int(in_tail(tr)), **tr})
    return out_rows, trips_out, daily_out


def write(res, rows, trips, daily):
    verdict = decide([r for r in rows if r["cost"] == "1x"])
    with open(res / "trips.csv", "w", newline="") as f:
        cols = list(trips[0]) if trips else ["pair", "rule", "tail_week"]
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(trips)
    with open(res / "daily.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(daily[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(daily)
    with open(res / "by_year.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pair", "rule", "cost", "year", "trips", "net_bp", "days", "bp_day"])
        for r in rows:
            for y, b in r["by_year"].items():
                w.writerow([r["pair"], r["rule"], r["cost"], y, b["trips"], round(b["net_bp"], 2), b["days"],
                            round(b["bp_day"], 4)])
    summ = {"verdict": verdict, "bar_bp_day": BAR, "t_crit": T_CRIT, "best_year_max": BEST_YEAR_MAX,
            "cash_bp_day": CASH, "rows": [{k: v for k, v in r.items() if k != "by_year"} for r in rows]}
    (res / "summary.json").write_text(json.dumps(summ, indent=1, default=str) + "\n")
    return verdict


def run():
    from lab.prereg import verify
    prereg = LANE / "PREREG.md"
    verify(prereg)
    check_hashes(prereg)
    d1h, d1m = ROOT / "data" / "lst_1h", ROOT / "data" / "lst_1m"
    for d, p in ((d1h, "lst_1h"), (d1m, "lst_1m")):
        check_data(d, ROOT / "docs" / "provenance" / f"{p}.json")
    res = LANE / "results"
    res.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(res / ".read_started", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit("results/.read_started exists: this lane runs once")
    rows, trips, daily = compute(d1h / "raw", d1m / "raw")
    for d, p in ((d1h, "lst_1h"), (d1m, "lst_1m")):
        check_data(d, ROOT / "docs" / "provenance" / f"{p}.json")
    verdict = write(res, rows, trips, daily)
    for r in rows:
        print(f"{r['pair']} {r['rule']} {r['cost']}: trips {r['trips']} bp/day {r['bp_day']:.3f} "
              f"(SE {r['se_bp_day']:.3f}) t {r['t']:.2f} best-year share {r['best_year_share']:.2f} pass {r['pass']}")
    print("VERDICT", verdict)


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "run":
        sys.path.insert(0, str(ROOT))
        run()
    elif len(sys.argv) == 2 and sys.argv[1] == "power":
        for n, mu, sd in [(15, 15, 13), (30, 15, 13), (45, 10, 13), (60, 8, 15), (30, 5, 13), (100, 3, 13)]:
            print(f"trips {n} over 3 years, mean net {mu} bp, sd {sd}: bp/day {n * mu / 1095:.2f}, "
                  f"P(PASS) {power(n, mu, sd):.2f}")
    else:
        sys.exit(__doc__)
