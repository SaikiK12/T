"""R750 d_macro_release_v1: after a scheduled US CPI, payrolls or FOMC release, does the first 15-minute move of
BTC, ETH and SOL perps continue or reverse over the next 4 hours, net of Binance taker cost (M1050, child of M290)?

The rule (experiments/d_macro_release_v1/PREREG.md):
- events: every scheduled row of data/macro_calendar/releases.csv (CPI, NFP, FOMC) with t0 = release_ts_utc in
  2021-01-01 .. 2026-11-30 (2020 is the reserved sample of docs/GATES.md and is never read); rows sharing a
  timestamp are one event; FOMC_UNSCHEDULED rows have no clock and only mark release days;
- coins BTCUSDT, ETHUSDT, SOLUSDT, Binance USD-M 1m klines, no minute before 2021-01-01 read;
- signal r0 = ln(close of minute t0+14 / open of minute t0); entry at the open of minute t0+16; exit at the open of
  minute t0+16+240; T1 side = sign(r0) (continuation), T2 side = -sign(r0) (reversal); a coin with r0 = 0 does not
  trade; the event return is the mean over the coins that trade, so each event is one observation;
- cost per coin round trip at 1x = 2 x (5 bp taker + 1 bp slippage) = 12 bp; 2x and 3x reported;
- placebo: the same computation at the same New York clock time and weekday 7 and 14 days before, when that New York
  date holds no release and the time is not before 2021-01-01;
- verdict per trial on 2024-01-01 .. 2026-11-30 (decide()).

usage: python scripts/run_d_macro_release.py run      (once; refuses if results/.read_started exists)
       python scripts/run_d_macro_release.py power    (reads BTC on non-release placebo days of 2021-2023 only)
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
LANE = ROOT / "experiments" / "d_macro_release_v1"
M = 60_000
D = 86_400_000
NY = "America/New_York"

COINS = ("BTCUSDT", "ETHUSDT", "SOLUSDT")
COIN_START = {s: "2021-01-01" for s in COINS}   # 2020 is a reserved sample (docs/GATES.md:37-49): never read
SCHEDULED = ("CPI", "NFP", "FOMC")
UNSCHEDULED = "FOMC_UNSCHEDULED"
WINDOW = ("2021-01-01", "2026-12-01")           # t0 and every placebo time in [start, end)
VERDICT_START = "2024-01-01"                     # verdict sample: t0 in [2024-01-01, 2026-12-01)
VERDICT_DAYS = (date(2026, 12, 1) - date(2024, 1, 1)).days

SIGNAL_LAST = 14                                 # r0 uses minutes t0 .. t0+14 (open of t0, close of t0+14)
ENTRY = 16                                       # entry at the open of minute t0+16 (minute t0+15 skipped)
HOLD = 240                                       # primary exit at the open of minute t0+16+240
SECONDARY = (60, 1440)
PLACEBO_WEEKS = (1, 2)

FEE_BP = 5.0                                     # Binance USD-M taker, base tier (scripts/run_carrycost_hist.py:17)
SLIP_BP = 1.0
COST_RT = 2 * (FEE_BP + SLIP_BP) / 1e4           # 12 bp round trip at 1x
COSTS = (0, 1, 2, 3)

FP_TARGET, FP_STOP = 2.0, 1.0                    # first passage: target 2|r0|, stop 1|r0| (descriptive)
BOOT_N, BOOT_BLOCK, SEED = 10_000, 3, 750
T_PASS, T_BOOT, T_PLACEBO, T_NULL = 2.0, 2.0, 1.5, 1.0
CASH, BAR = 1.13, 1.52                           # bp/day of stake (docs/reviews/yields_20261203.md)


# ---- calendar -------------------------------------------------------------------------------------------------------

def _ms(iso):
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def _ny_date(t_ms):
    import pandas as pd
    return pd.Timestamp(t_ms, unit="ms", tz="UTC").tz_convert(NY).date()


def load_calendar(path):
    """(events, release_dates). events: [{t0, types}] sorted, one per distinct scheduled timestamp inside WINDOW.
    release_dates: New York dates of every scheduled release (any date) plus each unscheduled row's date and the
    day after it (the 2020-03-02 action's statement came on 2020-03-03)."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    lo, hi = _ms(WINDOW[0] + "T00:00:00Z"), _ms(WINDOW[1] + "T00:00:00Z")
    by_ts, release_dates = {}, set()
    for r in rows:
        kind = r["event_type"]
        if kind in SCHEDULED and r["release_ts_utc"]:
            t0 = _ms(r["release_ts_utc"])
            release_dates.add(_ny_date(t0))
            if lo <= t0 < hi:
                by_ts.setdefault(t0, []).append(kind)
        elif kind == UNSCHEDULED:
            d = date.fromisoformat(r["release_local"][:10])
            release_dates.update({d, d + timedelta(days=1)})
        elif kind in SCHEDULED:
            raise SystemExit(f"scheduled row without a clock: {r}")
    events = [{"t0": t0, "types": "+".join(sorted(set(k)))} for t0, k in sorted(by_ts.items())]
    return events, release_dates


def placebo_times(t0, release_dates, weeks=PLACEBO_WEEKS):
    """[(weeks_before, t_ms)]: the same New York wall-clock time 7*w days earlier, kept when that New York date is
    not a release day and the time is not before WINDOW[0]."""
    import pandas as pd
    lo = _ms(WINDOW[0] + "T00:00:00Z")
    local = pd.Timestamp(t0, unit="ms", tz="UTC").tz_convert(NY).tz_localize(None)
    out = []
    for w in weeks:
        p = (local - pd.Timedelta(days=7 * w)).tz_localize(NY)
        t = int(p.tz_convert("UTC").value // 1_000_000)
        if p.date() in release_dates or t < lo:
            continue
        out.append((w, t))
    return out


# ---- prices ---------------------------------------------------------------------------------------------------------

def load_klines(folder, sym):
    import pandas as pd
    df = pd.read_parquet(Path(folder) / f"{sym}.parquet", columns=["t", "open", "high", "low", "close"])
    k = {c: df[c].to_numpy() for c in df.columns}
    if np.any(np.diff(k["t"]) <= 0):
        raise SystemExit(f"{sym}: minute times not strictly increasing")
    k["start"] = _ms(COIN_START[sym] + "T00:00:00Z")
    return k


def bar(k, t):
    """Index of the minute opening at t, or -1 when the coin has no such minute or t is before its start."""
    if t < k["start"]:
        return -1
    i = int(np.searchsorted(k["t"], t))
    return i if i < len(k["t"]) and k["t"][i] == t else -1


def signal(k, t0):
    """r0 = ln(close of minute t0+14 / open of minute t0); None if a minute is missing."""
    i0, i1 = bar(k, t0), bar(k, t0 + SIGNAL_LAST * M)
    if i0 < 0 or i1 < 0:
        return None
    return math.log(k["close"][i1] / k["open"][i0])


def hold_return(k, t0, hold):
    """ln(open of minute t0+ENTRY+hold / open of minute t0+ENTRY); None if a minute is missing."""
    ie, ix = bar(k, t0 + ENTRY * M), bar(k, t0 + (ENTRY + hold) * M)
    if ie < 0 or ix < 0:
        return None
    return math.log(k["open"][ix] / k["open"][ie])


def side_of(r0, trial):
    s = (r0 > 0) - (r0 < 0)
    return s if trial == "T1" else -s


def first_passage(k, t0, direction, a, hold=HOLD):
    """Target FP_TARGET*a and stop FP_STOP*a in log terms from the entry open, scanned on 1m highs and lows of minutes
    t0+ENTRY .. t0+ENTRY+hold-1; a minute touching both counts as the stop. Else exit at the open of t0+ENTRY+hold.
    Returns (outcome, gross) with outcome in target/stop/time, or None if a minute is missing."""
    ie, ix = bar(k, t0 + ENTRY * M), bar(k, t0 + (ENTRY + hold) * M)
    if ie < 0 or ix < 0 or ix - ie != hold:
        return None
    p = k["open"][ie]
    hi = np.log(k["high"][ie:ix] / p)
    lo = np.log(k["low"][ie:ix] / p)
    fav, adv = (hi, -lo) if direction > 0 else (-lo, hi)
    for j in range(hold):
        if adv[j] >= FP_STOP * a:
            return "stop", -FP_STOP * a
        if fav[j] >= FP_TARGET * a:
            return "target", FP_TARGET * a
    return "time", direction * math.log(k["open"][ix] / p)


def measure(klines, t0, with_fp=True):
    """Per-coin raw measures at one clock time: {sym: {r0, ret_60, ret_240, ret_1440, fp_T1, fp_T2}}; coins with a
    missing signal or primary-exit minute are absent."""
    out = {}
    for sym, k in klines.items():
        r0 = signal(k, t0)
        if r0 is None:
            continue
        r240 = hold_return(k, t0, HOLD)
        if r240 is None:
            continue
        row = {"r0": r0, "ret_240": r240}
        for h in SECONDARY:
            row[f"ret_{h}"] = hold_return(k, t0, h)
        if with_fp:
            for trial in ("T1", "T2"):
                d = side_of(r0, trial)
                row[f"fp_{trial}"] = first_passage(k, t0, d, abs(r0)) if d else None
        out[sym] = row
    return out


def event_return(coins, trial, horizon=HOLD, cost=1, drop=None):
    """Mean over traded coins of side*ret - cost*COST_RT; None when no coin trades (r0 = 0 or ret missing)."""
    vals = []
    for sym, c in coins.items():
        if sym == drop:
            continue
        s = side_of(c["r0"], trial)
        ret = c.get(f"ret_{horizon}")
        if s == 0 or ret is None:
            continue
        vals.append(s * ret - cost * COST_RT)
    return sum(vals) / len(vals) if vals else None


# ---- statistics -----------------------------------------------------------------------------------------------------

def tstat(x):
    x = np.asarray(x, dtype=float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def boot_t(x, seed=SEED):
    """mean / sd of Politis-Romano stationary bootstrap means over events in time order (lab/inference.py), block 3."""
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
    """Frozen verdict from: net2_mean, net2_t, net2_boot_t, placebo_t, net1_without_largest, gross_t."""
    ok = (m["net2_mean"] > 0 and m["net2_t"] >= T_PASS and m["net2_boot_t"] >= T_BOOT
          and m["placebo_t"] >= T_PLACEBO and m["net1_without_largest"] > 0)
    if ok:
        return "PASS"
    if not (abs(m["gross_t"]) >= T_NULL):          # a nan t is not evidence: NULL
        return "NULL"
    return "PARTIAL"


def _bp(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(1e4 * x, 3)


def _year(t0):
    return datetime.fromtimestamp(t0 / 1000, tz=timezone.utc).year


def trial_stats(evs, trial, days=None):
    """evs: [{t0, types, coins, placebos: [coins, ...]}] of one sample. Returns the numbers of one trial."""
    gross = [(e, event_return(e["coins"], trial, cost=0)) for e in evs]
    gross = [(e, g) for e, g in gross if g is not None]
    ev = [e for e, _ in gross]
    g = np.array([x for _, x in gross])
    out = {"events": len(ev)}
    if not ev:
        return out
    # every traded coin pays the same round trip, so the event's cost is cost*COST_RT whatever the coin count
    nets = {c: g - c * COST_RT for c in COSTS}
    for c in COSTS:
        x = nets[c]
        out[f"net{c}_mean_bp"] = _bp(float(x.mean()))
        out[f"net{c}_t"] = tstat(x)
    out["gross_t"] = out["net0_t"]
    out["net2_boot_t"], out["net2_boot_p"] = boot_t(nets[2])
    n1 = nets[1]
    big = int(np.argmax(n1))
    out["largest_event"] = {"t0": _iso(ev[big]["t0"]), "types": ev[big]["types"], "net1_bp": _bp(float(n1[big]))}
    rest = np.delete(n1, big)
    out["net1_without_largest_mean_bp"] = _bp(float(rest.mean())) if len(rest) else None
    out["largest_share_of_net1_sum"] = float(n1[big] / n1.sum()) if n1.sum() > 0 else None
    out["net1_sum_bp"] = _bp(float(n1.sum()))
    out["skew_net1"] = skew(n1)
    worst = int(np.argmin(n1))
    out["worst_event"] = {"t0": _iso(ev[worst]["t0"]), "types": ev[worst]["types"], "net1_bp": _bp(float(n1[worst]))}
    out["best_event"] = out["largest_event"]
    out["share_events_net1_positive"] = float((n1 > 0).mean())
    if days:
        out["bp_day_net1"] = float(1e4 * n1.sum() / days)
        out["bp_day_net2"] = float(1e4 * nets[2].sum() / days)
        out["bp_day_net3"] = float(1e4 * nets[3].sum() / days)
        out["days"] = days
    # placebo difference (gross; the cost is the same on both sides)
    diffs, plac = [], []
    for e, ge in zip(ev, g):
        pv = [event_return(p, trial, cost=0) for p in e["placebos"]]
        pv = [x for x in pv if x is not None]
        plac += pv
        if pv:
            diffs.append(ge - sum(pv) / len(pv))
    out["placebo_n_events"] = len(diffs)
    out["placebo_n_days"] = len(plac)
    out["placebo_gross_mean_bp"] = _bp(float(np.mean(plac))) if plac else None
    out["placebo_gross_t"] = tstat(plac)
    out["placebo_diff_mean_bp"] = _bp(float(np.mean(diffs))) if diffs else None
    out["placebo_t"] = tstat(diffs)
    # by year (net 1x)
    years = {}
    for e, x in zip(ev, n1):
        y = years.setdefault(_year(e["t0"]), {"events": 0, "net1_sum_bp": 0.0})
        y["events"] += 1
        y["net1_sum_bp"] += 1e4 * float(x)
    tot = 1e4 * float(n1.sum())
    for y in years.values():
        y["net1_mean_bp"] = y["net1_sum_bp"] / y["events"]
    out["by_year"] = {str(k): v for k, v in sorted(years.items())}
    out["best_year_share"] = max(v["net1_sum_bp"] for v in years.values()) / tot if tot > 0 else None
    # by event type (an event counts in every type it holds)
    out["by_type"] = {}
    for kind in SCHEDULED:
        x = [v for e, v in zip(ev, n1) if kind in e["types"].split("+")]
        out["by_type"][kind] = {"events": len(x), "net1_mean_bp": _bp(float(np.mean(x))) if x else None,
                                "net1_t": tstat(x)}
    # by coin and leave one coin out (net 1x)
    out["by_coin"], out["leave_one_coin_out"] = {}, {}
    for sym in COINS:
        x = [event_return({sym: e["coins"][sym]}, trial, cost=1) for e in ev if sym in e["coins"]]
        x = [v for v in x if v is not None]
        out["by_coin"][sym] = {"events": len(x), "net1_mean_bp": _bp(float(np.mean(x))) if x else None,
                               "net1_t": tstat(x)}
        y = [event_return(e["coins"], trial, cost=1, drop=sym) for e in ev]
        y = [v for v in y if v is not None]
        out["leave_one_coin_out"][sym] = {"events": len(y), "net1_mean_bp": _bp(float(np.mean(y))) if y else None,
                                          "net1_t": tstat(y)}
    # secondary horizons
    out["horizons"] = {}
    for h in SECONDARY:
        x = [event_return(e["coins"], trial, horizon=h, cost=0) for e in ev]
        x = np.array([v for v in x if v is not None])
        out["horizons"][str(h)] = {"events": len(x)}
        if len(x):
            for c in (0, 1, 2, 3):
                out["horizons"][str(h)][f"net{c}_mean_bp"] = _bp(float((x - c * COST_RT).mean()))
                out["horizons"][str(h)][f"net{c}_t"] = tstat(x - c * COST_RT)
    out["first_passage"] = fp_stats(ev, trial)
    out["first_passage_placebo"] = fp_stats([{"coins": p} for e in ev for p in e["placebos"]], trial)
    m = {"net2_mean": out["net2_mean_bp"], "net2_t": out["net2_t"], "net2_boot_t": out["net2_boot_t"],
         "placebo_t": out["placebo_t"], "net1_without_largest": out["net1_without_largest_mean_bp"] or 0.0,
         "gross_t": out["gross_t"]}
    m = {k: (float("nan") if v is None else v) for k, v in m.items()}
    out["verdict"] = decide(m)
    return out


def fp_stats(evs, trial):
    """First passage at target 2|r0|, stop |r0|: leg counts, target share of resolved legs against the driftless
    1/3, the mean cost-adjusted break-even (|r0| + c)/(3|r0|), and the event-level net at 1x."""
    legs, ev_net = [], []
    for e in evs:
        vals = []
        for c in e["coins"].values():
            fp = c.get(f"fp_{trial}")
            if fp is None:
                continue
            legs.append((fp[0], abs(c["r0"])))
            vals.append(fp[1] - COST_RT)
        if vals:
            ev_net.append(sum(vals) / len(vals))
    res = [(o, a) for o, a in legs if o != "time"]
    n_t = sum(o == "target" for o, _ in res)
    return {"legs": len(legs), "target": n_t, "stop": sum(o == "stop" for o, _ in res),
            "time": sum(o == "time" for o, _ in legs),
            "target_share_of_resolved": n_t / len(res) if res else None,
            "driftless_baseline": FP_STOP / (FP_STOP + FP_TARGET),
            "cost_breakeven_mean": float(np.mean([(FP_STOP * a + COST_RT) / ((FP_STOP + FP_TARGET) * a)
                                                  for _, a in res])) if res else None,
            "events": len(ev_net), "net1_mean_bp": _bp(float(np.mean(ev_net))) if ev_net else None,
            "net1_t": tstat(ev_net)}


def _iso(t):
    return datetime.fromtimestamp(t / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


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


# ---- run ------------------------------------------------------------------------------------------------------------

def build(klines, events, release_dates):
    evs = []
    for e in events:
        coins = measure(klines, e["t0"])
        plist = []
        for w, t in placebo_times(e["t0"], release_dates):
            pc = measure(klines, t)
            if pc:
                plist.append((w, t, pc))
        evs.append({**e, "coins": coins, "placebos": [p for _, _, p in plist], "placebo_meta": plist})
    return evs


def _fp_fields(c):
    out = {}
    for trial in ("T1", "T2"):
        fp = c.get(f"fp_{trial}")
        out[f"fp_{trial}_outcome"] = fp[0] if fp else ""
        out[f"fp_{trial}_gross_bp"] = _bp(fp[1]) if fp else ""
    return out


def write_rows(res, evs):
    cols = ["t0_utc", "types", "sample", "coin", "r0_bp", "ret_60_bp", "ret_240_bp", "ret_1440_bp",
            "fp_T1_outcome", "fp_T1_gross_bp", "fp_T2_outcome", "fp_T2_gross_bp"]
    with open(res / "events.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        for e in evs:
            for sym, c in e["coins"].items():
                w.writerow({"t0_utc": _iso(e["t0"]), "types": e["types"], "sample": sample_of(e["t0"]),
                            "coin": sym, "r0_bp": _bp(c["r0"]), "ret_60_bp": _bp(c["ret_60"]),
                            "ret_240_bp": _bp(c["ret_240"]), "ret_1440_bp": _bp(c["ret_1440"]), **_fp_fields(c)})
    with open(res / "placebo.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["event_t0_utc", "weeks_before", "placebo_t_utc", *cols[2:]], lineterminator="\n")
        w.writeheader()
        for e in evs:
            for wk, t, pc in e["placebo_meta"]:
                for sym, c in pc.items():
                    w.writerow({"event_t0_utc": _iso(e["t0"]), "weeks_before": wk, "placebo_t_utc": _iso(t),
                                "sample": sample_of(e["t0"]), "coin": sym, "r0_bp": _bp(c["r0"]),
                                "ret_60_bp": _bp(c["ret_60"]), "ret_240_bp": _bp(c["ret_240"]),
                                "ret_1440_bp": _bp(c["ret_1440"]), **_fp_fields(c)})


def sample_of(t0):
    return "verdict" if t0 >= _ms(VERDICT_START + "T00:00:00Z") else "discovery"


def summarize(evs):
    out = {}
    disc_days = (date(2024, 1, 1) - date.fromisoformat(WINDOW[0])).days
    for name, days in (("verdict", VERDICT_DAYS), ("discovery", disc_days)):
        sub = [e for e in evs if sample_of(e["t0"]) == name]
        years = {}
        for e in sub:
            years[_year(e["t0"])] = years.get(_year(e["t0"]), 0) + 1
        out[name] = {"events_per_year": {str(k): v for k, v in sorted(years.items())},
                     "T1": trial_stats(sub, "T1", days), "T2": trial_stats(sub, "T2", days)}
    return out


def run():
    from lab.prereg import verify
    prereg = LANE / "PREREG.md"
    sha = verify(prereg)
    check_hashes(prereg)
    dk, dc = ROOT / "data" / "klines_1m", ROOT / "data" / "macro_calendar"
    pairs = ((dk, "klines_1m_xasset"), (dc, "macro_calendar"))
    for d, p in pairs:
        check_data(d, ROOT / "docs" / "provenance" / f"{p}.json")
    res = LANE / "results"
    res.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(res / ".read_started", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit("results/.read_started exists: this lane runs once")
    log = []

    def say(s):
        print(s)
        log.append(s)

    events, release_dates = load_calendar(dc / "releases.csv")
    klines = {s: load_klines(dk, s) for s in COINS}
    evs = build(klines, events, release_dates)
    summ = summarize(evs)
    for d, p in pairs:
        check_data(d, ROOT / "docs" / "provenance" / f"{p}.json")
    write_rows(res, evs)
    doc = {"prereg_sha256": sha, "cost_rt_1x_bp": 1e4 * COST_RT, "cash_bp_day": CASH, "bar_bp_day": BAR,
           "verdict": {t: summ["verdict"][t].get("verdict") for t in ("T1", "T2")}, "samples": summ}
    (res / "summary.json").write_text(json.dumps(doc, indent=1, default=str) + "\n")
    for line in report(summ):
        say(line)
    (res / "run.log").write_text("\n".join(log) + "\n")


def report(summ):
    lines = []
    for name in ("verdict", "discovery"):
        lines.append(f"== {name} sample: events per year {summ[name]['events_per_year']}")
        for t in ("T1", "T2"):
            s = summ[name][t]
            if not s.get("verdict"):
                lines.append(f"{t}: no event")
                continue
            lines.append(
                f"{t}: events {s['events']} gross {s['net0_mean_bp']} bp (t {s['net0_t']:.2f}); net 1x "
                f"{s['net1_mean_bp']} (t {s['net1_t']:.2f}); net 2x {s['net2_mean_bp']} (t {s['net2_t']:.2f}, "
                f"boot t {s['net2_boot_t']:.2f}); net 3x {s['net3_mean_bp']}; placebo diff "
                f"{s['placebo_diff_mean_bp']} (t {s['placebo_t']:.2f}, n {s['placebo_n_events']}); without largest "
                f"{s['net1_without_largest_mean_bp']}; bp/day 1x {s.get('bp_day_net1', float('nan')):.3f}; "
                f"rule {s['verdict']}")
    lines.append(f"VERDICT T1 {summ['verdict']['T1'].get('verdict')} T2 {summ['verdict']['T2'].get('verdict')}")
    return lines


def power():
    """sd of BTC's 4 h return (entry t+16, exit t+256 minutes) at the placebo clock times of 2021-2023 events, which
    are non-release days by construction; no event-day minute is read. Prints expected t and P(t >= 2) at 2x cost."""
    from statistics import NormalDist
    events, release_dates = load_calendar(ROOT / "data" / "macro_calendar" / "releases.csv")
    k = load_klines(ROOT / "data" / "klines_1m", "BTCUSDT")
    cut = _ms(VERDICT_START + "T00:00:00Z")
    rets = []
    for e in events:
        if e["t0"] >= cut:
            continue
        for _, t in placebo_times(e["t0"], release_dates):
            r = hold_return(k, t, HOLD)
            if r is not None:
                rets.append(r)
    sd = float(np.std(rets, ddof=1))
    n_ver = sum(e["t0"] >= cut for e in events)
    print(f"placebo days (2021-2023, non-release) {len(rets)}; sd of BTC 4 h return {1e4 * sd:.1f} bp; "
          f"verdict events {n_ver}")
    for infl in (1.0, 1.5):
        for eff in (10, 20, 40, 60):
            net2 = eff / 1e4 - 2 * COST_RT
            se = infl * sd / math.sqrt(n_ver)
            et = net2 / se
            print(f"sd x{infl}: gross {eff} bp/event, net 2x {1e4 * net2:.0f} bp: expected t {et:.2f}, "
                  f"P(t >= 2) {1 - NormalDist().cdf(2 - et):.3f}; gross expected t {eff / 1e4 / se:.2f}")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    if len(sys.argv) == 2 and sys.argv[1] == "run":
        run()
    elif len(sys.argv) == 2 and sys.argv[1] == "power":
        power()
    else:
        sys.exit(__doc__)
