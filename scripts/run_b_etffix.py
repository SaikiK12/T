"""R651 b_etffix_v1: the US spot-ETF fixing hour (15:00-16:00 New York) on Binance USDT-M BTC and ETH perps.

The rule (experiments/b_etffix_v1/PREREG.md), per coin and day, on 1-minute closes, P(tau) = close of the bar that
opens at tau - 1 min (valid when count > 0 and close > 0; nothing carried forward), times in New York local time:
- cell a ("fix_long"): long from P(15:00) to P(16:00);
- cell b ("fix_chase"): s = sign(ln P(14:59) / P(16:00 of the previous calendar day)), held P(15:00) -> P(16:00);
- cell c ("post_rev"): s = -sign(ln P(15:59) / P(15:00)), held P(16:00) -> P(17:00);
- gross = s x ln(exit / entry) x 1e4 bp; taker cost 1x = 2 x (5.0 fee + 0.5 half spread) = 11 bp a round trip, maker
  cost 1x = 2 x 2.0 = 4 bp; net at kx = gross - k x cost, k = 1, 2, 3.
Day sets: NYSE full trading days after the coin's US spot-ETF launch (scored), weekends and NYSE holidays after the
launch (placebo P1), NYSE full trading days before the launch from 2023-01-03 (placebo P2), early-close days (reported).

usage: python scripts/run_b_etffix.py dev        (dev days only; refuses once results/dev_verdict.json exists)
       python scripts/run_b_etffix.py holdout    (once, only after results/dev_verdict.json with gate 0 passed)
"""
import hashlib
import json
import math
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments" / "b_etffix_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
DATA = ROOT / "data" / "binance_1m"
PROVENANCE = ROOT / "docs" / "provenance" / "binance_1m.json"
NY = ZoneInfo("America/New_York")
MIN = 60_000

COINS = ("BTC", "ETH")
CELLS = ("fix_long", "fix_chase", "post_rev")            # cells a, b, c
PRIMARY = ("BTC", "fix_chase")
LAUNCH = {"BTC": date(2024, 1, 11), "ETH": date(2024, 7, 23)}   # first US spot-ETF trading day
PRE_START = date(2023, 1, 3)
DEV_END = date(2026, 9, 30)
HOLD_START = date(2026, 10, 1)
HOLD_END = date(2026, 12, 18)          # last NYSE day whose 17:00 New York bar is in the data (files end 2026-12-20)
TAKER_FEE, MAKER_FEE, HALF_SPREAD = 5.0, 2.0, 0.5                 # bp, Binance USDT-M VIP0; half spread assumed
COST1X = {"taker": 2 * (TAKER_FEE + HALF_SPREAD), "maker": 2 * MAKER_FEE}
MULTS = (1, 2, 3)
NW_LAG = 5                             # calendar days
TRIM = 0.05
MIN_TRADES = 250

# NYSE full-day closures and 13:00 early closes, 2023-2026 (nyse.com/markets/hours-calendars; see the PREREG).
HOLIDAYS = frozenset(date.fromisoformat(d) for d in """
2023-01-02 2023-01-16 2023-02-20 2023-04-07 2023-05-29 2023-06-19 2023-07-04 2023-09-04 2023-11-23 2023-12-25
2024-01-01 2024-01-15 2024-02-19 2024-03-29 2024-05-27 2024-06-19 2024-07-04 2024-09-02 2024-11-28 2024-12-25
2025-01-01 2025-01-09 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-04 2025-09-01 2025-11-27
2025-12-25
2026-01-01 2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-12-25
""".split())
EARLY_CLOSE = frozenset(date.fromisoformat(d) for d in """
2023-07-03 2023-11-24 2024-07-03 2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24 2026-11-27 2026-12-24
""".split())


class SealedError(Exception):
    pass


# ---------- calendar ----------

def day_class(d):
    if d.weekday() >= 5:
        return "weekend"
    if d in HOLIDAYS:
        return "holiday"
    if d in EARLY_CLOSE:
        return "early"
    return "trading"


def days_between(a, b):
    return [a + timedelta(n) for n in range((b - a).days + 1)]


def ny_ms(d, hh, mm):
    """UTC epoch ms of hh:mm New York local time on day d (daylight saving from zoneinfo)."""
    return int(datetime(d.year, d.month, d.day, hh, mm, tzinfo=NY).timestamp() * 1000)


def stage_range(stage):
    if stage == "dev":
        return PRE_START, DEV_END
    if stage == "holdout":
        return HOLD_START, HOLD_END
    raise ValueError(stage)


def guard(stage, d):
    """Raise unless decision day d belongs to the stage's range."""
    a, b = stage_range(stage)
    if not (a <= d <= b):
        raise SealedError(f"day {d} is not a {stage} day")


def day_sets(stage, coin):
    """{set name: [days]} for one coin and stage. 'trade' is scored; p1, p2 are placebos; 'early' is reported."""
    L = LAUNCH[coin]
    a, b = (L, DEV_END) if stage == "dev" else (HOLD_START, HOLD_END)
    post = days_between(a, b)
    out = {"trade": [d for d in post if day_class(d) == "trading"],
           "p1": [d for d in post if day_class(d) in ("weekend", "holiday")],
           "early": [d for d in post if day_class(d) == "early"]}
    if stage == "dev":
        out["p2"] = [d for d in days_between(PRE_START, L - timedelta(1)) if day_class(d) == "trading"]
    for days in out.values():
        for d in days:
            guard(stage, d)
    return out


# ---------- data ----------

def periods(stage):
    """Kline files a stage may open: dev reads 2023-01..2026-09; holdout reads 2026-09 (the previous 16:00 of
    2026-10-01) to the daily files of 2026-12."""
    def months(a, b):
        y, m = a
        out = []
        while (y, m) <= b:
            out.append(f"{y}-{m:02d}")
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        return out
    if stage == "dev":
        return months((2023, 1), (2026, 9))
    if stage == "holdout":
        return months((2026, 9), (2026, 11)) + [f"2026-12-{d:02d}" for d in range(1, 21)]
    raise ValueError(stage)


def provenance_hashes(path=PROVENANCE):
    return {f["path"]: f["sha256"] for f in json.loads(Path(path).read_text())["file_hashes"]}


def check_hashes(prereg=PREREG):
    pairs = re.findall(r"\|\s*`([^`]+)`\s*\|\s*([0-9a-f]{64})\s*\|", Path(prereg).read_text(encoding="utf-8"))
    if not pairs:
        raise SystemExit("no input hashes in the PREREG")
    for path, digest in pairs:
        got = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"{path} changed since the freeze: {got} != {digest}")
    return pairs


COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "count",
        "taker_buy_volume", "taker_buy_quote_volume", "ignore"]


def read_zip(path):
    """(open_ms, close, count) from one Binance kline zip; with or without a header; microseconds -> ms."""
    import io
    import zipfile
    import pandas as pd
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    head = raw[:20].decode()
    df = pd.read_csv(io.BytesIO(raw), header=0 if head.startswith("open_time") else None,
                     names=None if head.startswith("open_time") else COLS)
    t = df["open_time"].to_numpy(np.int64)
    t = np.where(t > 10 ** 14, t // 1000, t)
    return t, df["close"].to_numpy(float), df["count"].to_numpy(np.int64)


def load_prices(stage, market, sym, want=None):
    """Sorted (open_ms, close) of valid bars from the stage's files only."""
    ts, cs = [], []
    allowed = set(periods(stage))
    for per in periods(stage):
        if per not in allowed:                                         # defensive: never true
            raise SealedError(per)
        rel = f"{market}/{sym}/{sym}-1m-{per}.zip"
        p = DATA / rel
        if want is not None:
            got = hashlib.sha256(p.read_bytes()).hexdigest()
            if want.get(rel) != got:
                raise SystemExit(f"{rel} does not match docs/provenance/binance_1m.json")
        t, c, n = read_zip(p)
        ok = (n > 0) & (c > 0)
        ts.append(t[ok])
        cs.append(c[ok])
    t, c = np.concatenate(ts), np.concatenate(cs)
    o = np.argsort(t, kind="stable")
    t, c = t[o], c[o]
    keep = np.concatenate([[True], t[1:] != t[:-1]])
    return t[keep], c[keep]


def price(P, tau):
    """Close of the valid bar opening at tau - 1 min, else None."""
    t, c = P
    k = int(np.searchsorted(t, tau - MIN))
    if k < len(t) and t[k] == tau - MIN:
        return float(c[k])
    return None


# ---------- the rule ----------

def sgn(x):
    return 0 if x == 0 else (1 if x > 0 else -1)


def cell_trade(P, d, cell):
    """(side, gross_bp, signal_bp) for one day and cell; side 0 = no trade; None when a price is missing."""
    if cell == "fix_long":
        e, x = price(P, ny_ms(d, 15, 0)), price(P, ny_ms(d, 16, 0))
        if e is None or x is None:
            return None
        return 1, 1e4 * math.log(x / e), float("nan")
    if cell == "fix_chase":
        prev = d - timedelta(1)
        a, b = price(P, ny_ms(prev, 16, 0)), price(P, ny_ms(d, 14, 59))
        e, x = price(P, ny_ms(d, 15, 0)), price(P, ny_ms(d, 16, 0))
        if None in (a, b, e, x):
            return None
        sig = 1e4 * math.log(b / a)
        s = sgn(sig)
        return s, s * 1e4 * math.log(x / e), sig
    if cell == "post_rev":
        a, b = price(P, ny_ms(d, 15, 0)), price(P, ny_ms(d, 15, 59))
        e, x = price(P, ny_ms(d, 16, 0)), price(P, ny_ms(d, 17, 0))
        if None in (a, b, e, x):
            return None
        sig = 1e4 * math.log(b / a)
        s = -sgn(sig)
        return s, s * 1e4 * math.log(x / e), sig
    raise ValueError(cell)


def net(gross, route, k):
    return gross - k * COST1X[route]


def day_rows(P, coin, sets, market="um"):
    rows = []
    for name, days in sets.items():
        for d in days:
            for cell in CELLS:
                r = cell_trade(P, d, cell)
                row = {"market": market, "coin": coin, "cell": cell, "set": name, "day": d.isoformat(),
                       "status": "missing", "side": 0, "gross_bp": np.nan, "signal_bp": np.nan}
                if r is not None:
                    row["side"], row["gross_bp"], row["signal_bp"] = r
                    row["status"] = "trade" if r[0] != 0 else "flat"
                rows.append(row)
    return rows


# ---------- statistics ----------

def nw_t(days, x, lag=NW_LAG):
    """Newey-West t (lab.stats) on a calendar-day array: NaN on days without a trade."""
    from lab.stats import newey_west_t
    if not len(x):
        return 0, float("nan"), float("nan")
    ds = [date.fromisoformat(d) for d in days]
    a = min(ds)
    arr = np.full((max(ds) - a).days + 1, np.nan)
    for d, v in zip(ds, x):
        arr[(d - a).days] = v
    return newey_west_t(arr, lag)


def trimmed(x, frac=TRIM):
    from scipy.stats import trim_mean
    return float(trim_mean(np.asarray(x, float), frac)) if len(x) else float("nan")


def leave_two_out_min(x):
    x = np.sort(np.asarray(x, float))
    if len(x) < 3:
        return float("nan")
    return float((x.sum() - x[-1] - x[-2]) / (len(x) - 2))


def welch_t(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 2 or len(y) < 2:
        return float("nan")
    se = math.sqrt(x.var(ddof=1) / len(x) + y.var(ddof=1) / len(y))
    return float((x.mean() - y.mean()) / se) if se > 0 else float("nan")


def cell_stats(t):
    """Statistics of one (coin, cell, set) frame of trades (status 'trade')."""
    g = t.gross_bp.to_numpy(float)
    days = t.day.tolist()
    out = {"n": int(len(g)), "gross": float(g.mean()) if len(g) else float("nan"),
           "gross_nw_t": nw_t(days, g)[2], "hit": float((g > 0).mean()) if len(g) else float("nan"),
           "sd": float(g.std(ddof=1)) if len(g) > 1 else float("nan")}
    for route in ("taker", "maker"):
        for k in MULTS:
            x = net(g, route, k)
            out[f"{route}{k}x"] = float(x.mean()) if len(x) else float("nan")
            out[f"{route}{k}x_t"] = nw_t(days, x)[2]
        x2 = net(g, route, 2)
        out[f"{route}2x_trimmed"] = trimmed(x2)
        out[f"{route}2x_l2o_min"] = leave_two_out_min(x2)
        h = len(x2) // 2
        out[f"{route}2x_half1"] = float(x2[:h].mean()) if h else float("nan")
        out[f"{route}2x_half2"] = float(x2[h:].mean()) if len(x2) - h else float("nan")
    return out


def holm(pvals):
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    adj = np.empty(len(p))
    run = 0.0
    for i, j in enumerate(order):
        run = max(run, min(1.0, (len(p) - i) * p[j]))
        adj[j] = run
    return adj


def score(df, stage):
    """Cell table for one stage (um rows); spot rows give the reported gross diagnostic."""
    from scipy.stats import norm
    out = {"cells": [], "spot": [], "year_primary": {}, "counts": {}}
    um = df[df.market == "um"].sort_values("day", kind="stable")
    for coin in COINS:
        for cell in CELLS:
            c = um[(um.coin == coin) & (um.cell == cell)]
            row = {"coin": coin, "cell": cell, "primary": (coin, cell) == PRIMARY}
            for s in sorted(c.set.unique()):
                cs = c[c.set == s]
                out["counts"][f"{coin}|{cell}|{s}"] = {k: int(v) for k, v in cs.status.value_counts().items()}
                st = cell_stats(cs[cs.status == "trade"])
                row.update({f"{s}_{k}": v for k, v in st.items()})
            tr = c[(c.set == "trade") & (c.status == "trade")].gross_bp
            for p in ("p1", "p2"):
                pl = c[(c.set == p) & (c.status == "trade")].gross_bp
                row[f"diff_{p}"] = float(tr.mean() - pl.mean()) if len(tr) and len(pl) else float("nan")
                row[f"diff_{p}_t"] = welch_t(tr, pl)
            t2 = row.get("trade_taker2x_t", float("nan"))
            row["p_one_sided_taker2x"] = float(1 - norm.cdf(t2)) if math.isfinite(t2) else 1.0
            out["cells"].append(row)
    adj = holm([r["p_one_sided_taker2x"] for r in out["cells"]])
    for r, a in zip(out["cells"], adj):
        r["holm_p_taker2x"] = float(a)
    sp = df[df.market == "spot"]
    for coin in COINS:
        for cell in CELLS:
            for s in ("trade", "p1", "p2"):
                x = sp[(sp.coin == coin) & (sp.cell == cell) & (sp.set == s) & (sp.status == "trade")]
                if len(x):
                    out["spot"].append({"coin": coin, "cell": cell, "set": s, "n": int(len(x)),
                                        "gross": float(x.gross_bp.mean()),
                                        "gross_nw_t": nw_t(x.day.tolist(), x.gross_bp.to_numpy(float))[2]})
    p = um[(um.coin == PRIMARY[0]) & (um.cell == PRIMARY[1]) & (um.set == "trade") & (um.status == "trade")]
    for y in sorted(p.day.str[:4].unique()):
        x = p[p.day.str[:4] == y].gross_bp.to_numpy(float)
        out["year_primary"][y] = {"n": int(len(x)), "gross": float(x.mean()), "taker2x": float(net(x, "taker", 2).mean()),
                                  "maker2x": float(net(x, "maker", 2).mean())}
    out["primary"] = next(r for r in out["cells"] if r["primary"])
    return out


def gate0(prim):
    checks = {"n_ge_250": prim.get("trade_n", 0) >= MIN_TRADES,
              "taker2x_mean_gt_0": prim["trade_taker2x"] > 0,
              "taker2x_nw_t_ge_2": prim["trade_taker2x_t"] >= 2.0,
              "taker2x_trimmed_gt_0": prim["trade_taker2x_trimmed"] > 0,
              "taker2x_both_halves_gt_0": prim["trade_taker2x_half1"] > 0 and prim["trade_taker2x_half2"] > 0,
              "diff_p1_t_ge_1_65": prim["diff_p1_t"] >= 1.65,
              "diff_p2_t_ge_1_65": prim["diff_p2_t"] >= 1.65}
    checks = {k: bool(v) for k, v in checks.items()}
    return checks, all(checks.values())


def gate1(prim):
    return {"taker2x_mean_gt_0": bool(prim["trade_taker2x"] > 0), "taker2x_nw_t_ge_1_65": bool(prim["trade_taker2x_t"] >= 1.65)}


def verdict(g0_checks, g0, g1=None):
    if not g0_checks["n_ge_250"]:
        return "INSUFFICIENT"
    if not g0:
        return "NULL"
    if g1 is None:
        return "DEV_PASS_HOLDOUT_PENDING"
    return "PASS" if all(g1.values()) else "DEV_ONLY"


# ---------- stages ----------

def run_stage(stage, check=True):
    import pandas as pd
    want = provenance_hashes() if check else None
    rows = []
    for coin in COINS:
        sets = day_sets(stage, coin)
        for market in ("um", "spot"):
            P = load_prices(stage, market, f"{coin}USDT", want)
            rows.extend(day_rows(P, coin, sets, market))
            print(f"{stage} {market} {coin}: {sum(len(v) for v in sets.values())} days", flush=True)
    return pd.DataFrame(rows)


def _json(obj, path):
    Path(path).write_text(json.dumps(obj, indent=1, default=float, allow_nan=True) + "\n")


def _exclusive(path):
    try:
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit(f"{path.relative_to(ROOT)} exists: this stage runs once")


def main(argv=None):
    import lab.prereg
    lab.prereg.verify(PREREG)
    import pandas as pd
    from lab import registry
    argv = sys.argv[1:] if argv is None else argv
    if argv not in (["dev"], ["holdout"]):
        raise SystemExit(__doc__)
    stage = argv[0]
    check_hashes()
    RES.mkdir(parents=True, exist_ok=True)
    trials = registry.program_trials(str(ROOT / "registry" / "rounds.csv"))
    if stage == "dev":
        if (RES / "dev_verdict.json").exists():
            raise SystemExit("results/dev_verdict.json exists: the dev stage is decided")
        df = run_stage("dev")
        sc = score(df, "dev")
        df.to_csv(RES / "dev_days.csv.gz", index=False)
        pd.DataFrame(sc["cells"]).to_csv(RES / "dev_cells.csv", index=False)
        checks, ok = gate0(sc["primary"])
        v = verdict(checks, ok)
        _json({"stage": "dev", "program_trials": trials, **sc}, RES / "dev_summary.json")
        _json({"gate0_checks": checks, "gate0_pass": ok, "verdict_after_dev": v, "holdout_allowed": ok,
               "primary": sc["primary"], "program_trials": trials,
               "written_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}, RES / "dev_verdict.json")
        print(json.dumps({"gate0": checks, "verdict": v}, default=float))
    else:
        vpath = RES / "dev_verdict.json"
        if not vpath.exists():
            raise SystemExit("results/dev_verdict.json missing: the holdout stays sealed until the dev verdict")
        dv = json.loads(vpath.read_text())
        if not dv.get("gate0_pass"):
            raise SystemExit("gate 0 failed on dev: by the frozen rule the holdout stays sealed")
        _exclusive(RES / ".holdout_read_started")
        df = run_stage("holdout")
        sc = score(df, "holdout")
        df.to_csv(RES / "holdout_days.csv.gz", index=False)
        pd.DataFrame(sc["cells"]).to_csv(RES / "holdout_cells.csv", index=False)
        g1 = gate1(sc["primary"])
        v = verdict(dv["gate0_checks"], dv["gate0_pass"], g1)
        _json({"stage": "holdout", "program_trials": trials, **sc}, RES / "holdout_summary.json")
        _json({"gate1_checks": g1, "verdict": v, "primary": sc["primary"]}, RES / "holdout_verdict.json")
        print(json.dumps({"gate1": g1, "verdict": v}, default=float))


if __name__ == "__main__":
    main()
