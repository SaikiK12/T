"""R751 d_event_vol_v1: is the Deribit one-day at-the-money straddle mispriced on days that hold a scheduled US CPI,
payrolls or FOMC release, against its realized move and against matched non-event days (M1051)?

The rule (experiments/d_event_vol_v1/PREREG.md):
- coins BTC and ETH; dates D from 2024-11-21 to 2026-11-29 (the last D whose expiry D+1 08:00 has a Binance close);
- implied IV of D = amount-weighted IV of the option trades in data/deribit_windows with timestamp in [D 08:00,
  D 10:00), expiry D+1 08:00 UTC and strike within +-2% of the trade's index price; D is skipped under 5 BTC or
  100 ETH traded (O3b's minimum);
- entry at D 10:00: P0 = Binance perp close of the hourly bar opening D 09:00; premium = 0.7979 * IV *
  sqrt(22/8760) in bp of spot; move = |ln P(D+1 08:00) / P0| in bp, P(D+1 08:00) = close of the bar opening 07:00;
- event day: a scheduled release (data/macro_calendar/releases.csv) with release_ts_utc in (D 10:00, D+1 08:00];
  controls: non-event qualifying days of the same weekday 7, 14 and 21 days before or after;
- cost of one straddle held to expiry, in bp of spot, at 1x: measured half-spread (coin-year mean over days of the
  amount-weighted IV of taker buys minus taker sells, screen trades only, halved, priced with the premium formula,
  floored at 0) + Deribit taker fee on both legs (3 bp of the underlying per leg, capped at 12.5% of the leg price
  taken as premium / 2) + delivery fee on Friday expiries only (1.5 bp on the in-the-money leg, capped at 12.5% of
  its payoff; daily options are exempt); 2x and 3x scale all of it;
- T1 short straddle: net = premium - move - m * cost; T2 long straddle: net = move - premium - m * cost; the event's
  number is the mean over the coins that qualify that day;
- contrast: event (move - premium) minus the mean (move - premium) of its controls, per coin, then averaged; signed
  so that a positive value favours the trial (T1: -c, T2: +c);
- verdict per trial (decide()).

usage: python scripts/run_d_event_vol.py run      (once; refuses if results/.read_started exists)
       python scripts/run_d_event_vol.py power    (calendar and traded amounts only; no IV, price or move read)
"""
import csv
import hashlib
import json
import math
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments" / "d_event_vol_v1"
H = 3_600_000
DAY = 24 * H

COINS = ("BTC", "ETH")
MIN_AMOUNT = {"BTC": 5.0, "ETH": 100.0}         # O3b (scripts/measure_daily_vrp.py) and O7 minimums
FIRST_D, LAST_D = date(2024, 11, 21), date(2026, 11, 29)
SCHEDULED = ("CPI", "NFP", "FOMC")
K_BAND = 0.02
IV_FROM_H, IV_TO_H = 8, 10                       # trades in [D 08:00, D 10:00)
ENTRY_H = 10                                     # entry at D 10:00; P0 = close of the bar opening 09:00
EXPIRY_H = 32                                    # D+1 08:00
HOURS = EXPIRY_H - ENTRY_H                       # 22 hours to expiry
CONTROL_WEEKS = (-3, -2, -1, 1, 2, 3)

FEE_BP = 3.0                                     # Deribit options taker, standard tier, of the underlying per leg
DELIVERY_BP = 1.5                                # BTC/ETH options delivery (Friday expiries); daily options 0
CAP = 0.125                                      # both fees capped at 12.5% of the option's value
COSTS = (0, 1, 2, 3)

BOOT_N, BOOT_BLOCK, SEED = 10_000, 3, 751
T_PASS, T_BOOT, T_CONTRAST, T_NULL = 2.0, 2.0, 1.5, 1.0
CASH, BAR = 1.13, 1.52                           # bp/day of stake (docs/reviews/yields_20261203.md)

MONTHS = {m: i + 1 for i, m in enumerate(("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT",
                                          "NOV", "DEC"))}
_NAME = re.compile(r"^(BTC|ETH)-(\d{1,2})([A-Z]{3})(\d{2})-(\d+(?:\.\d+)?)-([CP])$")


# ---- options --------------------------------------------------------------------------------------------------------

def _ms(d, hour=0):
    return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000) + hour * H


def parse_instrument(name):
    """'BTC-1MAR25-83000-C' -> (expiry ms at 08:00 UTC, strike, 'C'); None for anything else (combos, futures)."""
    m = _NAME.match(name)
    if not m or m.group(3) not in MONTHS:
        return None
    d = date(2000 + int(m.group(4)), MONTHS[m.group(3)], int(m.group(2)))
    return _ms(d, 8), float(m.group(5)), m.group(6)


def straddle_bp(iv_pct, hours=HOURS):
    return 0.7979 * iv_pct / 100 * math.sqrt(hours / 8760) * 1e4


def select(trades):
    """Rows of a trades DataFrame (timestamp, instrument_name, iv, index_price, amount, ...) that count for some D:
    timestamp in [D 08:00, D 10:00), expiry D+1 08:00, |strike / index - 1| <= 2%, iv > 0, amount > 0.
    Adds columns D (date), expiry, strike."""
    import pandas as pd
    names = trades["instrument_name"].astype(str)
    parsed = {n: parse_instrument(n) for n in names.unique()}
    exp = names.map(lambda n: parsed[n][0] if parsed[n] else -1).astype("int64")
    strike = names.map(lambda n: parsed[n][1] if parsed[n] else np.nan).astype(float)
    ts = trades["timestamp"].astype("int64")
    day0 = (ts // DAY) * DAY
    hour = (ts - day0) // H
    keep = ((hour >= IV_FROM_H) & (hour < IV_TO_H) & (exp == day0 + EXPIRY_H * H)
            & ((strike / trades["index_price"] - 1).abs() <= K_BAND + 1e-12)     # 1e-12: float ties count
            & (trades["iv"].astype(float) > 0) & (trades["amount"].astype(float) > 0))
    out = trades[keep].copy()
    out["D"] = pd.to_datetime(day0[keep], unit="ms", utc=True).dt.date
    out["expiry"] = exp[keep]
    out["strike"] = strike[keep]
    return out


def implied_by_day(sel, min_amount):
    """{D: {iv, amount, trades}} for days with at least min_amount traded."""
    out = {}
    for D, g in sel.groupby("D"):
        a = g["amount"].astype(float).to_numpy()
        if a.sum() < min_amount:
            continue
        out[D] = {"iv": float(np.average(g["iv"].astype(float), weights=a)), "amount": float(a.sum()),
                  "trades": int(len(g))}
    return out


def _screen(sel):
    """Trades with a real taker on the book: not block, not combo, not liquidation."""
    ok = np.ones(len(sel), dtype=bool)
    for c in ("block_trade_id", "combo_id", "liquidation"):
        if c in sel.columns:
            ok &= sel[c].isna().to_numpy()
    return sel[ok]


def spread_by_year(sel):
    """{year: {half_iv, days}}: per day, amount-weighted IV of taker buys minus that of taker sells (screen trades,
    days with both sides); the year's mean over days, halved. In vol points."""
    s = _screen(sel)
    per = {}
    for D, g in s.groupby("D"):
        b, x = g[g["direction"] == "buy"], g[g["direction"] == "sell"]
        if len(b) and len(x):
            d = (np.average(b["iv"].astype(float), weights=b["amount"].astype(float))
                 - np.average(x["iv"].astype(float), weights=x["amount"].astype(float)))
            per.setdefault(D.year, []).append(d)
    return {y: {"half_iv": float(np.mean(v)) / 2, "days": len(v)} for y, v in sorted(per.items())}


def mark_spread_by_year(sel):
    """Descriptive: {year: half-spread per leg in bp of the underlying}, amount-weighted signed (price - mark_price)
    of screen trades (inverse options: price is in coin per coin of underlying, so x 1e4 is bp)."""
    s = _screen(sel)
    if "mark_price" not in s.columns or not len(s):
        return {}
    sign = np.where(s["direction"] == "buy", 1.0, -1.0)
    v = sign * (s["price"].astype(float) - s["mark_price"].astype(float)) * 1e4
    w = s["amount"].astype(float).to_numpy()
    yrs = np.array([d.year for d in s["D"]])
    return {int(y): float(np.average(v[yrs == y], weights=w[yrs == y])) for y in sorted(set(yrs))}


def fee_leg_bp(leg_bp):
    """Taker fee of one leg: 3 bp of the underlying, never more than 12.5% of the leg's price."""
    return min(FEE_BP, CAP * leg_bp)


def delivery_bp(D, payoff_bp):
    """Delivery fee at the D+1 08:00 expiry: 0 for daily options (expiry not on a Friday); on a Friday expiry 1.5 bp
    of the underlying on the leg that finishes in the money, capped at 12.5% of its payoff."""
    if (D + timedelta(days=1)).weekday() != 4 or payoff_bp <= 0:
        return 0.0
    return min(DELIVERY_BP, CAP * payoff_bp)


def cost_bp(D, premium, half_iv, payoff_bp):
    """Cost at 1x of one straddle held to expiry: (half-spread, entry fee on both legs, delivery, total)."""
    hs = max(0.0, straddle_bp(half_iv))
    fee = 2 * fee_leg_bp(premium / 2)
    dl = delivery_bp(D, payoff_bp)
    return hs, fee, dl, hs + fee + dl


def net(trial, premium, move, cost, m):
    gross = premium - move if trial == "T1" else move - premium
    return gross - m * cost


# ---- prices ---------------------------------------------------------------------------------------------------------

def load_closes(path):
    """{bar open ms: close} of a 1h kline parquet."""
    import pandas as pd
    k = pd.read_parquet(path, columns=["t", "close"])
    return dict(zip(k["t"].astype("int64").tolist(), k["close"].astype(float).tolist()))


def price_at(closes, t):
    """P(t) = close of the hourly bar opening at t - 1 h (O3b convention); None if absent."""
    return closes.get(t - H)


def move_of(closes, D):
    """(P0, P1, move bp, payoff bp of the ITM leg) or None."""
    p0, p1 = price_at(closes, _ms(D, ENTRY_H)), price_at(closes, _ms(D, EXPIRY_H))
    if not p0 or not p1:
        return None
    return p0, p1, abs(math.log(p1 / p0)) * 1e4, abs(p1 / p0 - 1) * 1e4


# ---- calendar -------------------------------------------------------------------------------------------------------

def load_releases(path):
    """[(ts ms, type)] of every scheduled release with a clock."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        if r["event_type"] in SCHEDULED:
            if not r["release_ts_utc"]:
                raise SystemExit(f"scheduled row without a clock: {r}")
            t = int(datetime.fromisoformat(r["release_ts_utc"].replace("Z", "+00:00")).timestamp() * 1000)
            out.append((t, r["event_type"]))
    return sorted(out)


def event_types(D, releases):
    """Sorted types of the releases with ts in (D 10:00, D+1 08:00]; empty for a non-event day."""
    lo, hi = _ms(D, ENTRY_H), _ms(D, EXPIRY_H)
    return sorted({k for t, k in releases if lo < t <= hi})


def all_days():
    return [FIRST_D + timedelta(days=i) for i in range((LAST_D - FIRST_D).days + 1)]


def controls(D, event_days, ok_days):
    """Non-event days among D +- 7, 14, 21 that are in the window and qualify (ok_days)."""
    out = []
    for w in CONTROL_WEEKS:
        c = D + timedelta(days=7 * w)
        if FIRST_D <= c <= LAST_D and c not in event_days and c in ok_days:
            out.append(c)
    return out


# ---- statistics -----------------------------------------------------------------------------------------------------

def tstat(x):
    x = np.asarray(x, dtype=float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def boot_t(x, seed=SEED):
    """mean / sd of Politis-Romano stationary bootstrap means over events in time order (lab/inference.py), block 3;
    and the share of bootstrap means <= 0."""
    from lab.inference import boot_means
    x = np.asarray(x, dtype=float)
    if len(x) < 2:
        return float("nan"), float("nan")
    b = boot_means(x, n_boot=BOOT_N, block=BOOT_BLOCK, rng=np.random.default_rng(seed)).astype(float)
    sd = b.std(ddof=1)
    return (float(x.mean() / sd) if sd > 0 else float("nan")), float((b <= 0).mean())


def skew(x):
    x = np.asarray(x, dtype=float)
    if len(x) < 3 or x.std() == 0:
        return float("nan")
    return float(((x - x.mean()) ** 3).mean() / x.std() ** 3)


def decide(m):
    """Frozen verdict from: net2_mean, net2_t, net2_boot_t, contrast_t, net1_without_largest, gross_t."""
    ok = (m["net2_mean"] > 0 and m["net2_t"] >= T_PASS and m["net2_boot_t"] >= T_BOOT
          and m["contrast_t"] >= T_CONTRAST and m["net1_without_largest"] > 0)
    if ok:
        return "PASS"
    if not (abs(m["gross_t"]) >= T_NULL):          # a nan t is not evidence: NULL
        return "NULL"
    return "PARTIAL"


def _r(x, n=3):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), n)


# ---- assembly -------------------------------------------------------------------------------------------------------

def build_days(implied, closes, spreads, releases):
    """implied/closes/spreads keyed by coin. Returns {coin: {D: row}} for every qualifying day with a move."""
    out = {}
    for c in COINS:
        rows = {}
        for D, im in implied[c].items():
            if not (FIRST_D <= D <= LAST_D):
                continue
            mv = move_of(closes[c], D)
            if mv is None:
                continue
            sp = spreads[c].get(D.year)
            if sp is None:
                continue
            prem = straddle_bp(im["iv"])
            hs, fee, dl, tot = cost_bp(D, prem, sp["half_iv"], mv[3])
            rows[D] = {"coin": c, "D": D, "iv": im["iv"], "amount": im["amount"], "trades": im["trades"],
                       "premium": prem, "move": mv[2], "p0": mv[0], "p1": mv[1], "half_spread": hs, "fee": fee,
                       "delivery": dl, "cost1": tot, "types": event_types(D, releases)}
        out[c] = rows
    return out


def event_list(days):
    """[{D, types, coins: {coin: row}, controls: {coin: [rows]}}] for event days with at least one coin."""
    ev_days = {D for c in COINS for D, r in days[c].items() if r["types"]}
    out = []
    for D in sorted(ev_days):
        coins = {c: days[c][D] for c in COINS if D in days[c]}
        ctl = {}
        for c in coins:
            ok = {d for d, r in days[c].items() if not r["types"]}
            ctl[c] = [days[c][d] for d in controls(D, ev_days, ok)]
        types = next(iter(coins.values()))["types"]
        out.append({"D": D, "types": "+".join(types), "coins": coins, "controls": ctl})
    return out


def event_value(e, trial, m, drop=None, only=None):
    vals = [net(trial, r["premium"], r["move"], r["cost1"], m) for c, r in e["coins"].items()
            if c != drop and (only is None or c == only)]
    return sum(vals) / len(vals) if vals else None


def contrast_value(e, trial):
    """Mean over coins with controls of [(move - prem) event - mean (move - prem) controls], signed for the trial."""
    vals = []
    for c, r in e["coins"].items():
        cs = e["controls"].get(c) or []
        if cs:
            vals.append((r["move"] - r["premium"]) - float(np.mean([x["move"] - x["premium"] for x in cs])))
    if not vals:
        return None
    v = sum(vals) / len(vals)
    return -v if trial == "T1" else v


def trial_stats(evs, trial, n_days):
    out = {"events": len(evs)}
    if not evs:
        return out
    nets = {m: np.array([event_value(e, trial, m) for e in evs]) for m in COSTS}
    for m in COSTS:
        out[f"net{m}_mean_bp"] = _r(nets[m].mean())
        out[f"net{m}_t"] = tstat(nets[m])
        out[f"bp_day_net{m}"] = float(nets[m].sum() / n_days)
    out["gross_t"] = out["net0_t"]
    out["net2_boot_t"], out["net2_boot_p"] = boot_t(nets[2])
    n1 = nets[1]
    big = int(np.argmax(n1))
    rest = np.delete(n1, big)
    out["largest_event"] = {"D": str(evs[big]["D"]), "types": evs[big]["types"], "net1_bp": _r(n1[big])}
    out["net1_without_largest_mean_bp"] = _r(rest.mean()) if len(rest) else None
    out["largest_share_of_net1_sum"] = float(n1[big] / n1.sum()) if n1.sum() > 0 else None
    out["net1_sum_bp"] = _r(n1.sum())
    worst = int(np.argmin(n1))
    out["worst_event"] = {"D": str(evs[worst]["D"]), "types": evs[worst]["types"], "net1_bp": _r(n1[worst])}
    out["skew_net1"] = skew(n1)
    out["share_events_net1_positive"] = float((n1 > 0).mean())
    out["days"] = n_days
    cv = [contrast_value(e, trial) for e in evs]
    cv = [x for x in cv if x is not None]
    out["contrast_n_events"] = len(cv)
    out["contrast_mean_bp"] = _r(np.mean(cv)) if cv else None
    out["contrast_t"] = tstat(cv)
    years = {}
    for e, x in zip(evs, n1):
        y = years.setdefault(e["D"].year, {"events": 0, "net1_sum_bp": 0.0})
        y["events"] += 1
        y["net1_sum_bp"] += float(x)
    for y in years.values():
        y["net1_mean_bp"] = y["net1_sum_bp"] / y["events"]
    tot = float(n1.sum())
    out["by_year"] = {str(k): v for k, v in sorted(years.items())}
    out["best_year_share"] = max(v["net1_sum_bp"] for v in years.values()) / tot if tot > 0 else None
    out["by_type"] = {}
    for kind in SCHEDULED:
        x = [v for e, v in zip(evs, n1) if kind in e["types"].split("+")]
        out["by_type"][kind] = {"events": len(x), "net1_mean_bp": _r(np.mean(x)) if x else None, "net1_t": tstat(x)}
    out["by_coin"], out["leave_one_coin_out"] = {}, {}
    for c in COINS:
        x = [event_value(e, trial, 1, only=c) for e in evs]
        x = [v for v in x if v is not None]
        g = [event_value(e, trial, 0, only=c) for e in evs]
        g = [v for v in g if v is not None]
        out["by_coin"][c] = {"events": len(x), "net1_mean_bp": _r(np.mean(x)) if x else None, "net1_t": tstat(x),
                             "gross_mean_bp": _r(np.mean(g)) if g else None, "gross_t": tstat(g)}
        y = [event_value(e, trial, 1, drop=c) for e in evs]
        y = [v for v in y if v is not None]
        out["leave_one_coin_out"][c] = {"events": len(y), "net1_mean_bp": _r(np.mean(y)) if y else None,
                                        "net1_t": tstat(y)}
    m = {"net2_mean": out["net2_mean_bp"], "net2_t": out["net2_t"], "net2_boot_t": out["net2_boot_t"],
         "contrast_t": out["contrast_t"], "net1_without_largest": out["net1_without_largest_mean_bp"] or 0.0,
         "gross_t": out["gross_t"]}
    m = {k: (float("nan") if v is None else v) for k, v in m.items()}
    out["verdict"] = decide(m)
    return out


def describe(days, evs):
    """Descriptive numbers: per coin and year counts, premium, move, ratio, cost parts; event vs non-event days."""
    out = {}
    for c in COINS:
        for y in sorted({D.year for D in days[c]}):
            for kind in ("event", "non_event"):
                rows = [r for D, r in days[c].items() if D.year == y and bool(r["types"]) == (kind == "event")]
                if not rows:
                    continue
                f = lambda k: float(np.mean([r[k] for r in rows]))  # noqa: E731
                out[f"{c}/{y}/{kind}"] = {"days": len(rows), "iv": _r(f("iv")), "premium_bp": _r(f("premium")),
                                          "move_bp": _r(f("move")), "move_over_premium": _r(f("move") / f("premium")),
                                          "move_minus_premium_bp": _r(f("move") - f("premium")),
                                          "move_minus_premium_t": tstat([r["move"] - r["premium"] for r in rows]),
                                          "half_spread_bp": _r(f("half_spread")), "fee_bp": _r(f("fee")),
                                          "delivery_bp": _r(f("delivery")), "cost1_bp": _r(f("cost1"))}
    n_ctl = {c: sum(len(e["controls"].get(c) or []) for e in evs) for c in COINS}
    out["controls_per_coin"] = n_ctl
    return out


# ---- inputs ---------------------------------------------------------------------------------------------------------

def check_hashes(prereg):
    pairs = re.findall(r"\|\s*`([^`]+)`\s*\|\s*([0-9a-f]{64})\s*\|", Path(prereg).read_text(encoding="utf-8"))
    if not pairs:
        raise SystemExit("no input hashes in the PREREG")
    for path, digest in pairs:
        got = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"{path} changed since the freeze: {got} != {digest}")
    return pairs


def check_data(folder, provenance):
    """Every file's sha256 against the provenance record, and no file more or less."""
    p = json.loads(Path(provenance).read_text())
    want = {f["path"]: f["sha256"] for f in p["file_hashes"]}
    have = {str(x.relative_to(folder)): hashlib.sha256(x.read_bytes()).hexdigest()
            for x in sorted(Path(folder).rglob("*")) if x.is_file()}
    if have != want:
        raise SystemExit(f"{folder} differs from {provenance}: {sorted(set(have.items()) ^ set(want.items()))[:4]}")


COLS = ["timestamp", "instrument_name", "iv", "index_price", "amount", "direction", "price", "mark_price",
        "block_trade_id", "combo_id", "liquidation"]


def load_selected(coin, cols=COLS):
    import pandas as pd
    files = sorted((ROOT / "data" / "deribit_windows" / coin).glob("*.parquet"))
    return select(pd.concat([pd.read_parquet(f, columns=cols) for f in files], ignore_index=True))


DATA = (("deribit_windows", "deribit_windows"), ("klines_1h", "klines_1h_xasset"), ("macro_calendar", "macro_calendar"))


def run():
    from lab.prereg import verify
    prereg = LANE / "PREREG.md"
    sha = verify(prereg)
    check_hashes(prereg)
    for d, p in DATA:
        check_data(ROOT / "data" / d, ROOT / "docs" / "provenance" / f"{p}.json")
    res = LANE / "results"
    res.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(res / ".read_started", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit("results/.read_started exists: this lane runs once")
    releases = load_releases(ROOT / "data" / "macro_calendar" / "releases.csv")
    sel = {c: load_selected(c) for c in COINS}
    sel = {c: s[(s["D"] >= FIRST_D) & (s["D"] <= LAST_D)] for c, s in sel.items()}
    implied = {c: implied_by_day(sel[c], MIN_AMOUNT[c]) for c in COINS}
    spreads = {c: spread_by_year(sel[c]) for c in COINS}
    marks = {c: mark_spread_by_year(sel[c]) for c in COINS}
    closes = {c: load_closes(ROOT / "data" / "klines_1h" / f"{c}USDT.parquet") for c in COINS}
    days = build_days(implied, closes, spreads, releases)
    evs = event_list(days)
    n_days = len(all_days())
    summ = {"T1": trial_stats(evs, "T1", n_days), "T2": trial_stats(evs, "T2", n_days)}
    desc = describe(days, evs)
    for d, p in DATA:
        check_data(ROOT / "data" / d, ROOT / "docs" / "provenance" / f"{p}.json")
    cal_event_days = [D for D in all_days() if event_types(D, releases)]
    doc = {"prereg_sha256": sha, "window": [str(FIRST_D), str(LAST_D)], "calendar_days": n_days,
           "calendar_event_days": len(cal_event_days), "events_used": len(evs),
           "qualifying_days": {c: len(days[c]) for c in COINS},
           "spread_half_iv_by_year": {c: {str(y): v for y, v in spreads[c].items()} for c in COINS},
           "mark_half_spread_leg_bp_by_year": {c: {str(y): v for y, v in marks[c].items()} for c in COINS},
           "cash_bp_day": CASH, "bar_bp_day": BAR,
           "verdict": {t: summ[t].get("verdict") for t in ("T1", "T2")}, "trials": summ, "describe": desc}
    (res / "summary.json").write_text(json.dumps(doc, indent=1, default=str) + "\n")
    write_days(res / "days.csv", days, evs)
    lines = report(doc)
    for s in lines:
        print(s)
    (res / "run.log").write_text("\n".join(lines) + "\n")


def write_days(path, days, evs):
    ctl_of = {}
    for e in evs:
        for c, rows in e["controls"].items():
            for r in rows:
                ctl_of.setdefault((c, r["D"]), []).append(str(e["D"]))
    cols = ["date", "coin", "weekday", "iv", "amount", "trades", "premium_bp", "move_bp", "half_spread_bp", "fee_bp",
            "delivery_bp", "cost1_bp", "event", "event_types", "control_of"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        for c in COINS:
            for D, r in sorted(days[c].items()):
                w.writerow({"date": str(D), "coin": c, "weekday": D.strftime("%a"), "iv": _r(r["iv"]),
                            "amount": _r(r["amount"], 2), "trades": r["trades"], "premium_bp": _r(r["premium"]),
                            "move_bp": _r(r["move"]), "half_spread_bp": _r(r["half_spread"]), "fee_bp": _r(r["fee"]),
                            "delivery_bp": _r(r["delivery"]), "cost1_bp": _r(r["cost1"]),
                            "event": int(bool(r["types"])), "event_types": "+".join(r["types"]),
                            "control_of": " ".join(ctl_of.get((c, D), []))})


def report(doc):
    lines = [f"window {doc['window']}, calendar event days {doc['calendar_event_days']}, events used "
             f"{doc['events_used']}, qualifying days {doc['qualifying_days']}",
             f"half-spread (vol points) by year {doc['spread_half_iv_by_year']}"]
    for t in ("T1", "T2"):
        s = doc["trials"][t]
        if not s.get("verdict"):
            lines.append(f"{t}: no event")
            continue
        lines.append(f"{t}: events {s['events']} gross {s['net0_mean_bp']} bp (t {s['net0_t']:.2f}); net 1x "
                     f"{s['net1_mean_bp']} (t {s['net1_t']:.2f}); net 2x {s['net2_mean_bp']} (t {s['net2_t']:.2f}, "
                     f"boot t {s['net2_boot_t']:.2f}, p {s['net2_boot_p']:.3f}); net 3x {s['net3_mean_bp']}; contrast "
                     f"{s['contrast_mean_bp']} (t {s['contrast_t']:.2f}, n {s['contrast_n_events']}); without largest "
                     f"{s['net1_without_largest_mean_bp']}; bp/day 1x {s['bp_day_net1']:.3f}; rule {s['verdict']}")
    lines.append(f"VERDICT T1 {doc['verdict']['T1']} T2 {doc['verdict']['T2']}")
    return lines


# ---- power (no outcome read) ----------------------------------------------------------------------------------------

# O3b and O7 published weekday rows (mean move - premium bp, t, n), docs/reviews/o3b_daily_vrp.md:7-11 and
# docs/reviews/o7_eth_daily_vrp.md:7-11. sd = |mean| * sqrt(n) / |t|.
O3B = {"BTC": [(11.52, 0.94, 248), (-18.77, -1.73, 248), (-15.48, -1.32, 247), (7.13, 0.59, 247),
               (-23.97, -2.17, 247)],
       "ETH": [(-1.94, -0.13, 247), (-6.56, -0.46, 247), (18.29, 1.13, 246), (20.94, 1.26, 246),
               (-23.48, -1.61, 247)]}
POWER_COST_1X = 16.0                             # O3b's reference round trip, bp (assumed; the measured cost is unread)
POWER_RHO = 0.8                                  # assumed BTC-ETH correlation of (move - premium)


def o3b_sd():
    return {c: float(np.mean([abs(m) * math.sqrt(n) / abs(t) for m, t, n in rows])) for c, rows in O3B.items()}


def power():
    """Event days from the calendar, qualifying days from traded amounts only; the sd from O3b's published table."""
    from statistics import NormalDist
    releases = load_releases(ROOT / "data" / "macro_calendar" / "releases.csv")
    ev = [D for D in all_days() if event_types(D, releases)]
    ok = {}
    for c in COINS:
        s = load_selected(c, cols=["timestamp", "instrument_name", "iv", "index_price", "amount"])
        s = s[(s["D"] >= FIRST_D) & (s["D"] <= LAST_D)]
        amt = s.groupby("D")["amount"].sum()
        ok[c] = {D for D, a in amt.items() if a >= MIN_AMOUNT[c]}
    n_ev = sum(1 for D in ev if any(D in ok[c] for c in COINS))
    by_type = {k: sum(1 for D in ev if k in event_types(D, releases)) for k in SCHEDULED}
    sd = o3b_sd()
    sd_pair = math.sqrt((sd["BTC"] ** 2 + sd["ETH"] ** 2 + 2 * POWER_RHO * sd["BTC"] * sd["ETH"]) / 4)
    print(f"calendar days {len(all_days())}; event days {len(ev)} {by_type}; qualifying days "
          f"{ {c: len(ok[c]) for c in COINS} }; event days with >= 1 coin {n_ev}; "
          f"event days with both coins {sum(1 for D in ev if all(D in ok[c] for c in COINS))}")
    print(f"O3b weekday sd of (move - premium): BTC {sd['BTC']:.1f} bp, ETH {sd['ETH']:.1f} bp; two-coin mean "
          f"(rho {POWER_RHO}) {sd_pair:.1f} bp")
    for infl in (1.0, 1.5):
        se = infl * sd_pair / math.sqrt(n_ev)
        for eff in (20, 40, 60):
            net2 = eff - 2 * POWER_COST_1X
            et = net2 / se
            print(f"sd x{infl}: gross {eff} bp/event, net 2x {net2:.0f}: expected t {et:.2f}, P(t >= 2) "
                  f"{1 - NormalDist().cdf(2 - et):.3f}; gross expected t {eff / se:.2f}")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    if len(sys.argv) == 2 and sys.argv[1] == "run":
        run()
    elif len(sys.argv) == 2 and sys.argv[1] == "power":
        power()
    else:
        sys.exit(__doc__)
