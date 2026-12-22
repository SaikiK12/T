"""R755 d_weekday_vol_v1: repriced at the cost R751 measured (about 8 bp BTC, 10 bp ETH a straddle), does the Deribit
one-day at-the-money straddle pay on O3b's two weekdays: sold on Saturday (T1, O3b/O7 "Saturday rich") or bought on
Sunday (T2, "Sunday cheap"), decided at 2x and 3x of that cost (M1053)?

The rule (experiments/d_weekday_vol_v1/PREREG.md). Everything that R751 measured is imported unchanged from R751's
frozen runner scripts/run_d_event_vol.py (PREREG sha d1215d4e...): the window 2024-11-21..2026-11-29, the implied IV
(amount-weighted IV of trades in [D 08:00, D 10:00), expiry D+1 08:00, strike within +-2% of index, 5 BTC / 100 ETH
minimum), premium 0.7979 * IV * sqrt(22/8760), move |ln P(D+1 08:00) / P(D 10:00)| from Binance 1h closes, and the
cost at 1x (coin-year measured half-spread + 3 bp taker fee a leg capped at 12.5% + delivery on Friday expiries).
- T1, D a Saturday: short straddle, net = premium - move - m * cost; T2, D a Sunday: long, net = move - premium - m *
  cost. A day's value is the mean over the coins that qualify that day (one value per calendar day).
- Two frozen robustness legs: (a) cost with the half-spread measured on the trial's own weekday (coin-year mean over
  that weekday's days), (b) the move against Deribit's own settlement: |ln delivery(D+1) / index(D 10:00)|, index =
  the index price of the coin's last option trade in [D 09:30, D 10:00).
- verdict per trial: decide().

usage: python scripts/run_d_weekday_vol.py run      (once; refuses if results/.read_started exists)
       python scripts/run_d_weekday_vol.py power    (traded amounts and O3b/O7 published rows only; no IV, price or
                                                     move read)
"""
import csv
import json
import math
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import run_d_event_vol as E  # noqa: E402  R751's frozen measurement

LANE = ROOT / "experiments" / "d_weekday_vol_v1"
DAYS7 = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
TRIALS = {"T1": "Sat", "T2": "Sun"}              # T1 short (E.net "T1"), T2 long (E.net "T2")
SIDE = {"T1": "short", "T2": "long"}
SPLIT = date(2025, 11, 25)                       # second half starts here: 369 + 370 calendar days
FRESH = date(2026, 11, 1)                        # after O3b/O7's window (2022-01..2026-10)
NATIVE_FROM_MIN = 30                             # index of the last option trade in [D 09:30, D 10:00)
SEED = 755
T_PASS, T_BOOT, T_NULL = 2.0, 2.0, 1.0
COSTS = E.COSTS                                  # 0, 1, 2, 3
CASH, BAR = E.CASH, E.BAR
DELIVERY_INDEX = {"BTC": "btc_usd", "ETH": "eth_usd"}
DATA = (("deribit_windows", "deribit_windows"), ("klines_1h", "klines_1h_xasset"),
        ("deribit_delivery", "deribit_delivery"))


def weekday(D):
    return DAYS7[D.weekday()]


# ---- cost on the trial's own weekday --------------------------------------------------------------------------------

def spread_by_weekday_year(sel):
    """{(weekday, year): {half_iv, days}}: R751's half-spread (daily amount-weighted IV of taker buys minus taker
    sells, screen trades, days with both sides, halved) averaged over the days of one weekday in one year."""
    s = E._screen(sel)
    per = {}
    for D, g in s.groupby("D"):
        b, x = g[g["direction"] == "buy"], g[g["direction"] == "sell"]
        if len(b) and len(x):
            d = (np.average(b["iv"].astype(float), weights=b["amount"].astype(float))
                 - np.average(x["iv"].astype(float), weights=x["amount"].astype(float)))
            per.setdefault((weekday(D), D.year), []).append(d)
    return {k: {"half_iv": float(np.mean(v)) / 2, "days": len(v)} for k, v in sorted(per.items())}


def cost_weekday(row, wd_spreads):
    """1x cost with the weekday half-spread in place of the coin-year one; None if that cell has no two-sided day."""
    sp = wd_spreads.get((weekday(row["D"]), row["D"].year))
    if sp is None:
        return None
    return max(0.0, E.straddle_bp(sp["half_iv"])) + row["fee"] + row["delivery"]


# ---- move against Deribit's own settlement --------------------------------------------------------------------------

def load_delivery(path):
    with open(path, newline="") as f:
        return {date.fromisoformat(r["date"]): float(r["delivery_price"]) for r in csv.DictReader(f)}


def index_at_entry(trades):
    """{D: index price of the last trade in [D 09:30, D 10:00)} from a frame with timestamp and index_price."""
    ts = trades["timestamp"].astype("int64").to_numpy()
    ix = trades["index_price"].astype(float).to_numpy()
    lo_off, hi_off = E.ENTRY_H * E.H - NATIVE_FROM_MIN * 60_000, E.ENTRY_H * E.H
    day0 = (ts // E.DAY) * E.DAY
    off = ts - day0
    keep = (off >= lo_off) & (off < hi_off) & (ix > 0)
    out = {}
    order = np.argsort(ts[keep], kind="stable")
    for d0, v in zip(day0[keep][order], ix[keep][order]):
        out[date(1970, 1, 1) + timedelta(days=int(d0 // E.DAY))] = float(v)    # later trades overwrite earlier
    return out


def native_move(D, index0, delivery):
    p0, p1 = index0.get(D), delivery.get(D + timedelta(days=1))
    if not p0 or not p1:
        return None
    return abs(math.log(p1 / p0)) * 1e4


# ---- per-day values and statistics ----------------------------------------------------------------------------------

def trial_days(days, trial, cost_key="cost1", move_key="move"):
    """[(D, {m: value})] for the trial's weekday, value = mean over coins with the needed fields."""
    wd = TRIALS[trial]
    dates = sorted({D for c in E.COINS for D in days[c] if weekday(D) == wd})
    out = []
    for D in dates:
        rows = [days[c][D] for c in E.COINS if D in days[c]]
        rows = [r for r in rows if r.get(cost_key) is not None and r.get(move_key) is not None]
        if not rows:
            continue
        out.append((D, {m: float(np.mean([E.net(trial, r["premium"], r[move_key], r[cost_key], m) for r in rows]))
                        for m in COSTS}))
    return out


def decide(m):
    """Frozen verdict from net2_mean, net3_mean, net2_t, net2_boot_t, net1_without_largest, h1_net2_mean,
    h2_net2_mean, wdcost_net2_mean, native_net2_mean and gross_t."""
    keys = ("net2_mean", "net3_mean", "net1_without_largest", "h1_net2_mean", "h2_net2_mean", "wdcost_net2_mean",
            "native_net2_mean")
    ok = (all(m[k] > 0 for k in keys) and m["net2_t"] >= T_PASS and m["net2_boot_t"] >= T_BOOT)
    if ok:
        return "PASS"
    g = m["gross_t"]
    if not (abs(g) >= T_NULL):                   # a nan t is not evidence: NULL
        return "NULL"
    return "FAIL" if g <= -T_NULL else "PARTIAL"


def _mean(x):
    return float(np.mean(x)) if len(x) else float("nan")


def stats(vals, n_cal):
    """Statistics of [(D, {m: v})]."""
    out = {"days": len(vals)}
    if not vals:
        return out
    v = {m: np.array([x[m] for _, x in vals]) for m in COSTS}
    for m in COSTS:
        out[f"net{m}_mean_bp"] = E._r(v[m].mean())
        out[f"net{m}_t"] = E.tstat(v[m])
        out[f"bp_day_net{m}"] = float(v[m].sum() / n_cal)
    out["gross_t"] = out["net0_t"]
    out["net2_boot_t"], out["net2_boot_p"] = E.boot_t(v[2], seed=SEED)
    n1 = v[1]
    big = int(np.argmax(n1))
    out["largest_day"] = {"D": str(vals[big][0]), "net1_bp": E._r(n1[big])}
    out["net1_without_largest_mean_bp"] = E._r(np.delete(n1, big).mean()) if len(n1) > 1 else None
    worst = int(np.argmin(n1))
    out["worst_day"] = {"D": str(vals[worst][0]), "net1_bp": E._r(n1[worst])}
    out["skew_net1"] = E.skew(n1)
    out["share_days_net1_positive"] = float((n1 > 0).mean())
    for name, sel in (("h1", lambda D: D < SPLIT), ("h2", lambda D: D >= SPLIT), ("fresh", lambda D: D >= FRESH)):
        x = [x for D, x in vals if sel(D)]
        out[name] = {"days": len(x), **{f"net{m}_mean_bp": E._r(_mean([y[m] for y in x])) for m in COSTS},
                     "net2_t": E.tstat([y[2] for y in x])}
    years = {}
    for D, x in vals:
        years.setdefault(D.year, []).append(x)
    out["by_year"] = {str(y): {"days": len(x), **{f"net{m}_mean_bp": E._r(_mean([z[m] for z in x])) for m in COSTS}}
                      for y, x in sorted(years.items())}
    return out


def trial_stats(days, trial, n_cal):
    base = trial_days(days, trial)
    out = stats(base, n_cal)
    if not base:
        out["verdict"] = "NULL"
        return out
    wd = trial_days(days, trial, cost_key="cost1_wd")
    nat = trial_days(days, trial, move_key="move_native")
    out["weekday_cost"] = {"days": len(wd), **{f"net{m}_mean_bp": E._r(_mean([x[m] for _, x in wd])) for m in COSTS},
                           "net2_t": E.tstat([x[2] for _, x in wd])}
    out["native_move"] = {"days": len(nat), **{f"net{m}_mean_bp": E._r(_mean([x[m] for _, x in nat]))
                                               for m in COSTS}, "net2_t": E.tstat([x[2] for _, x in nat])}
    out["by_coin"] = {}
    for c in E.COINS:
        one = {c2: (days[c2] if c2 == c else {}) for c2 in E.COINS}
        x = trial_days(one, trial)
        out["by_coin"][c] = {"days": len(x), **{f"net{m}_mean_bp": E._r(_mean([y[m] for _, y in x])) for m in COSTS},
                             "gross_t": E.tstat([y[0] for _, y in x])}
    nan = float("nan")
    m = {"net2_mean": out["net2_mean_bp"], "net3_mean": out["net3_mean_bp"], "net2_t": out["net2_t"],
         "net2_boot_t": out["net2_boot_t"], "net1_without_largest": out["net1_without_largest_mean_bp"],
         "h1_net2_mean": out["h1"]["net2_mean_bp"], "h2_net2_mean": out["h2"]["net2_mean_bp"],
         "wdcost_net2_mean": out["weekday_cost"]["net2_mean_bp"], "native_net2_mean": out["native_move"]["net2_mean_bp"],
         "gross_t": out["gross_t"]}
    m = {k: (nan if v is None else float(v)) for k, v in m.items()}
    out["verdict"] = decide(m)
    return out


def weekday_table(days):
    """Descriptive: for every weekday and both sides, n, gross mean and t, net 1x/2x/3x (R751's cost)."""
    rows = []
    for wd in DAYS7:
        for trial in ("T1", "T2"):
            vals = []
            for D in sorted({D for c in E.COINS for D in days[c] if weekday(D) == wd}):
                rs = [days[c][D] for c in E.COINS if D in days[c]]
                vals.append({m: float(np.mean([E.net(trial, r["premium"], r["move"], r["cost1"], m) for r in rs]))
                             for m in COSTS})
            g = [v[0] for v in vals]
            rows.append({"weekday": wd, "side": SIDE[trial], "days": len(vals), "gross_mean_bp": E._r(_mean(g)),
                         "gross_t": E._r(E.tstat(g)),
                         **{f"net{m}_mean_bp": E._r(_mean([v[m] for v in vals])) for m in (1, 2, 3)}})
    return rows


# ---- run ------------------------------------------------------------------------------------------------------------

def run():
    from lab.prereg import verify
    import pandas as pd
    prereg = LANE / "PREREG.md"
    sha = verify(prereg)
    E.check_hashes(prereg)
    for d, p in DATA:
        E.check_data(ROOT / "data" / d, ROOT / "docs" / "provenance" / f"{p}.json")
    res = LANE / "results"
    res.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(res / ".read_started", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit("results/.read_started exists: this lane runs once")
    sel = {c: E.load_selected(c) for c in E.COINS}
    sel = {c: s[(s["D"] >= E.FIRST_D) & (s["D"] <= E.LAST_D)] for c, s in sel.items()}
    implied = {c: E.implied_by_day(sel[c], E.MIN_AMOUNT[c]) for c in E.COINS}
    spreads = {c: E.spread_by_year(sel[c]) for c in E.COINS}
    wd_spreads = {c: spread_by_weekday_year(sel[c]) for c in E.COINS}
    closes = {c: E.load_closes(ROOT / "data" / "klines_1h" / f"{c}USDT.parquet") for c in E.COINS}
    days = E.build_days(implied, closes, spreads, [])          # weekend days hold no US release (PREREG)
    native = {}
    for c in E.COINS:
        files = sorted((ROOT / "data" / "deribit_windows" / c).glob("*.parquet"))
        tr = pd.concat([pd.read_parquet(f, columns=["timestamp", "index_price"]) for f in files], ignore_index=True)
        idx0 = index_at_entry(tr)
        dl = load_delivery(ROOT / "data" / "deribit_delivery" / f"{DELIVERY_INDEX[c]}.csv")
        native[c] = {"index0": idx0, "delivery": dl}
        for D, r in days[c].items():
            r["cost1_wd"] = cost_weekday(r, wd_spreads[c])
            r["move_native"] = native_move(D, idx0, dl)
            p1d = dl.get(D + timedelta(days=1))
            r["p1_vs_delivery_bp"] = (math.log(r["p1"] / p1d) * 1e4) if p1d else None
    n_cal = len(E.all_days())
    summ = {t: trial_stats(days, t, n_cal) for t in TRIALS}
    for d, p in DATA:
        E.check_data(ROOT / "data" / d, ROOT / "docs" / "provenance" / f"{p}.json")
    check = {}
    for c in E.COINS:
        x = np.array([r["p1_vs_delivery_bp"] for r in days[c].values() if r["p1_vs_delivery_bp"] is not None])
        check[c] = {"days": int(len(x)), "median_abs_bp": E._r(np.median(np.abs(x))),
                    "p95_abs_bp": E._r(np.percentile(np.abs(x), 95)), "mean_bp": E._r(x.mean()),
                    "max_abs_bp": E._r(np.abs(x).max())}
    cost_tab = {c: {"coin_year_half_iv": {str(y): v for y, v in spreads[c].items()},
                    "weekday_year_half_iv": {f"{k[0]}/{k[1]}": v for k, v in wd_spreads[c].items()
                                             if k[0] in TRIALS.values()},
                    "cost1_mean_bp_by_trial_day": {t: E._r(_mean([r["cost1"] for D, r in days[c].items()
                                                                  if weekday(D) == wd])) for t, wd in TRIALS.items()},
                    "cost1_wd_mean_bp_by_trial_day": {t: E._r(_mean([r["cost1_wd"] for D, r in days[c].items()
                                                                     if weekday(D) == wd and r["cost1_wd"] is not None]))
                                                      for t, wd in TRIALS.items()}} for c in E.COINS}
    doc = {"prereg_sha256": sha, "window": [str(E.FIRST_D), str(E.LAST_D)], "calendar_days": n_cal,
           "qualifying_days": {c: len(days[c]) for c in E.COINS}, "cash_bp_day": CASH, "bar_bp_day": BAR,
           "settlement_check_binance_p1_vs_deribit_delivery": check, "cost": cost_tab,
           "verdict": {t: summ[t].get("verdict") for t in TRIALS}, "trials": summ,
           "weekday_table": weekday_table(days)}
    (res / "summary.json").write_text(json.dumps(doc, indent=1, default=str) + "\n")
    write_days(res / "days.csv", days)
    lines = report(doc)
    for s in lines:
        print(s)
    (res / "run.log").write_text("\n".join(lines) + "\n")


def write_days(path, days):
    cols = ["date", "coin", "weekday", "iv", "premium_bp", "move_bp", "move_native_bp", "p1_vs_delivery_bp",
            "half_spread_bp", "fee_bp", "delivery_bp", "cost1_bp", "cost1_wd_bp"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        for c in E.COINS:
            for D, r in sorted(days[c].items()):
                if weekday(D) not in TRIALS.values():
                    continue
                w.writerow({"date": str(D), "coin": c, "weekday": weekday(D), "iv": E._r(r["iv"]),
                            "premium_bp": E._r(r["premium"]), "move_bp": E._r(r["move"]),
                            "move_native_bp": E._r(r["move_native"]), "p1_vs_delivery_bp": E._r(r["p1_vs_delivery_bp"]),
                            "half_spread_bp": E._r(r["half_spread"]), "fee_bp": E._r(r["fee"]),
                            "delivery_bp": E._r(r["delivery"]), "cost1_bp": E._r(r["cost1"]),
                            "cost1_wd_bp": E._r(r["cost1_wd"])})


def report(doc):
    lines = [f"window {doc['window']}, qualifying days {doc['qualifying_days']}",
             f"settlement check (Binance P1 vs Deribit delivery, bp) {doc['settlement_check_binance_p1_vs_deribit_delivery']}"]
    for t in TRIALS:
        s = doc["trials"][t]
        if not s.get("days"):
            lines.append(f"{t}: no day")
            continue
        lines.append(f"{t} ({TRIALS[t]} {SIDE[t]}): days {s['days']} gross {s['net0_mean_bp']} (t {s['net0_t']:.2f}); "
                     f"net 1x {s['net1_mean_bp']} (t {s['net1_t']:.2f}); 2x {s['net2_mean_bp']} (t {s['net2_t']:.2f}, "
                     f"boot t {s['net2_boot_t']:.2f}, p {s['net2_boot_p']:.3f}); 3x {s['net3_mean_bp']} "
                     f"(t {s['net3_t']:.2f}); halves 2x {s['h1']['net2_mean_bp']} / {s['h2']['net2_mean_bp']}; "
                     f"weekday cost 2x {s['weekday_cost']['net2_mean_bp']}; native move 2x "
                     f"{s['native_move']['net2_mean_bp']}; without largest 1x {s['net1_without_largest_mean_bp']}; "
                     f"bp/day 1x/2x/3x {s['bp_day_net1']:.3f}/{s['bp_day_net2']:.3f}/{s['bp_day_net3']:.3f}; "
                     f"rule {s['verdict']}")
    lines.append(f"VERDICT T1 {doc['verdict']['T1']} T2 {doc['verdict']['T2']}")
    return lines


# ---- power (no outcome read) ----------------------------------------------------------------------------------------

# O3b and O7 published Saturday and Sunday rows (mean move - premium bp, t, n): docs/reviews/o3b_daily_vrp.md:11-12,
# docs/reviews/o7_eth_daily_vrp.md:11-12. sd = |mean| * sqrt(n) / |t|. Year rows (bp, 2024 / 2025 / 2026): lines 18-20.
O3B = {"Sat": {"BTC": (-47.81, -7.34, 248), "ETH": (-40.57, -3.88, 246)},
       "Sun": {"BTC": (21.00, 1.83, 248), "ETH": (52.11, 2.99, 246)}}
O3B_YEARS = {"Sat": {"BTC": (-21.5, -40.1, 14.6), "ETH": (-3.3, -41.8, 7.8)},
             "Sun": {"BTC": (20.4, 66.2, -35.3), "ETH": (38.2, 127.9, -2.4)}}
POWER_COST_1X = 9.0                              # R751 measured: BTC about 8, ETH about 10 (FINDINGS); mean of the two
POWER_RHO = 0.8                                  # assumed BTC-ETH correlation of (move - premium), as R751
POWER_SIMS = 20_000


def sd_pair(wd, rho=POWER_RHO):
    sd = {c: abs(m) * math.sqrt(n) / abs(t) for c, (m, t, n) in O3B[wd].items()}
    return math.sqrt((sd["BTC"] ** 2 + sd["ETH"] ** 2 + 2 * rho * sd["BTC"] * sd["ETH"]) / 4), sd


def p_pass(gross, sd, n1, n2, cost=POWER_COST_1X, sims=POWER_SIMS, seed=SEED):
    """P(net2 t >= 2, net2 and net3 means > 0, both halves' net2 means > 0) for iid normal day values with mean
    gross and sd, n1 + n2 days (the boot, largest-day, weekday-cost and native legs are not simulated)."""
    rng = np.random.default_rng(seed)
    x = rng.normal(gross, sd, size=(sims, n1 + n2))
    n2x, n3x = x - 2 * cost, x - 3 * cost
    t = n2x.mean(1) / (n2x.std(1, ddof=1) / math.sqrt(n1 + n2))
    ok = (t >= T_PASS) & (n3x.mean(1) > 0) & (n2x[:, :n1].mean(1) > 0) & (n2x[:, n1:].mean(1) > 0)
    return float(ok.mean())


def power():
    s = {c: E.load_selected(c, cols=["timestamp", "instrument_name", "iv", "index_price", "amount"]) for c in E.COINS}
    ok = {}
    for c in E.COINS:
        x = s[c][(s[c]["D"] >= E.FIRST_D) & (s[c]["D"] <= E.LAST_D)]
        amt = x.groupby("D")["amount"].sum()
        ok[c] = {D for D, a in amt.items() if a >= E.MIN_AMOUNT[c]}
    for wd in TRIALS.values():
        dates = [D for D in E.all_days() if weekday(D) == wd]
        n_any = [D for D in dates if any(D in ok[c] for c in E.COINS)]
        n1 = sum(1 for D in n_any if D < SPLIT)
        n2 = len(n_any) - n1
        sp, sd = sd_pair(wd)
        se = sp / math.sqrt(len(n_any))
        full = -np.mean([O3B[wd][c][0] for c in E.COINS]) if wd == "Sat" else np.mean([O3B[wd][c][0] for c in E.COINS])
        sign = -1 if wd == "Sat" else 1
        # window-implied gross from O3b's year rows, weighted by window days per year (2024: 41, 2025: 365, 2026: 333)
        w = (41, 365, 333)
        yr = sign * np.mean([np.average(O3B_YEARS[wd][c], weights=w) for c in E.COINS])
        print(f"{wd}: calendar {len(dates)}, qualifying BTC {sum(1 for D in dates if D in ok['BTC'])} ETH "
              f"{sum(1 for D in dates if D in ok['ETH'])}, any {len(n_any)} (halves {n1}/{n2}); O3b sd BTC "
              f"{sd['BTC']:.1f} ETH {sd['ETH']:.1f}, two-coin day sd (rho {POWER_RHO}) {sp:.1f}, se {se:.1f}")
        print(f"  gross implied for the trial: O3b/O7 2022-2026 {full:.1f} bp; O3b/O7 year rows weighted to this "
              f"window {yr:.1f} bp")
        for m in (2, 3):
            mde = (T_PASS + 0.8416) * se + m * POWER_COST_1X
            print(f"  t>=2 at 80% power needs net {m}x of {(T_PASS + 0.8416) * se:.1f} bp: gross {mde:.1f} bp")
        for g in (20, 40, 60, round(full, 1), round(yr, 1)):
            for infl in (1.0, 1.5):
                print(f"  gross {g} bp, sd x{infl}: expected net2 t {(g - 2 * POWER_COST_1X) / (infl * se):.2f}, "
                      f"P(PASS legs simulated) {p_pass(g, infl * sp, n1, n2):.3f}")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "run":
        run()
    elif len(sys.argv) == 2 and sys.argv[1] == "power":
        power()
    else:
        sys.exit(__doc__)
