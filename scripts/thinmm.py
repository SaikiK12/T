"""Thin-book passive quotes on Kraken Futures hedged on a deep venue (x_thinmm_v1, R865; M1227-M1229).

usage (in this order; every Kraken request ends before 2026-10-01, R569; no Kraken book is read):
  python scripts/thinmm.py design        # universe, Kraken-volume terciles, seeded coin-days -> experiments/x_thinmm_v1/sample.csv
  python scripts/thinmm.py fetch-world   # Binance USD-M 1m daily zips for the sampled coin-days + live Kraken fee page
  python scripts/thinmm.py power         # MDE from the design and world 1m noise only -> experiments/x_thinmm_v1/power.json
  (write and freeze experiments/x_thinmm_v1/PREREG.md, commit)
  python scripts/thinmm.py fetch-kraken  # the sample's new Kraken executions (resumable) + 1m trade candles for the check
  python scripts/thinmm.py check         # second sources: Kraken charts 1m vs the tape; Binance vs Kraken's index (1h)
  python scripts/thinmm.py run           # frozen read -> experiments/x_thinmm_v1/results/
Public endpoints only, no key, no order. At most 2 requests per second per host.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import random
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import kraken_impact as ki  # noqa: E402  (CAPACITY's throttled fetcher and its seeded day sampler)
from lab import prereg  # noqa: E402
from lab import thinmm as tm  # noqa: E402

LANE = ROOT / "experiments" / "x_thinmm_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
OUT = ROOT / "data" / "thinmm_20261223"
CAP = ROOT / "data" / "kraken_impact_20261223"
POOL = ROOT / "data" / "allvenue_funding"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
BV = "https://data.binance.vision/data/futures/um/daily/klines/{s}/1m/{s}-1m-{d}.zip"
FEE_URLS = ("https://support.kraken.com/articles/fees-for-derivatives-trading-eea",
            "https://www.kraken.com/features/fee-schedule",
            "https://futures.kraken.com/derivatives/api/v3/feeschedules")
CUT = datetime(2026, 10, 1, tzinfo=timezone.utc)
CUT_MS = int(CUT.timestamp() * 1000)
VOL_FROM = datetime(2026, 1, 1, tzinfo=timezone.utc)
SEED_NEW = "THINMM-R865"
N_NEW_THIN = 7                 # new seeded days per thin coin, on top of CAPACITY's 5
MAX_PAGES = 20                 # 20,000 executions per new coin-day
KS = (10, 20, 40)              # bp
Q = 1000.0                     # USD per quote (owner scale 500..2,000)
H = 60                         # minutes before a forced two-leg unwind
TAIL = 90                      # minutes kept after the last quote minute for the unwind search
LOOKBACK = 10                  # minutes of the no-cross filter
ID_TOL_BP = 300.0              # coin-day identity guard: |median ln(Kraken print / W)| above this drops the coin-day
COST_MULTS = (1.0, 2.0, 3.0)
MIN_FILL_DAYS = 20             # a k with fills on fewer distinct days cannot pass T1 (UNDERPOWERED)
DAY_MS = 86_400_000


# ------------------------------------------------------------------------------------------------ helpers
def symbols():
    with open(SYMBOLS) as h:
        return list(csv.DictReader(h))


def binance_symbol(key, universe):
    for mult, pre in ((1, ""), (1000, "1000"), (10000, "10000"), (1000000, "1000000")):
        s = f"{pre}{key}USDT"
        if s in universe:
            return s, mult
    return None, None


def median(v):
    v = sorted(v)
    n = len(v)
    return float("nan") if not n else (v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2]))


def kraken_adv(sym):
    """Median daily USD volume of the Kraken perp over 2026-01-01..2026-09-30 (CAPACITY's 1d trade candles)."""
    p = CAP / "candles" / f"{sym}.json"
    if not p.exists():
        return float("nan")
    lo = int(VOL_FROM.timestamp() * 1000)
    c = [x for x in json.loads(p.read_text())["candles"] if lo <= int(x["time"]) < CUT_MS]
    return median([float(x["volume"]) * float(x["close"]) for x in c])


def new_days(key, n, exclude):
    days = [(VOL_FROM + timedelta(days=i)).date() for i in range((CUT - VOL_FROM).days)]
    days = [d for d in days if d not in exclude]
    return sorted(random.Random(f"{SEED_NEW}:{key}").sample(days, n))


def log(rec):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "fetch_log.jsonl", "a") as h:
        h.write(json.dumps(rec, sort_keys=True) + "\n")


def get_bytes(url, timeout=40, tries=4):
    host = urllib.parse.urlsplit(url).netloc
    for k in range(tries):
        ki._throttle(host)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "quant-lab-thinmm/1"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code in (404, 403, 451):
                return e.code, b""
            time.sleep(5 * 2 ** k)
        except (urllib.error.URLError, TimeoutError) as e:
            time.sleep(3)
    return 0, b""


import urllib.parse  # noqa: E402


# ------------------------------------------------------------------------------------------------- design
def design(a):
    universe = set(json.loads((POOL / "binance_universe.json").read_text()))
    rows = []
    for s in symbols():
        bsym, mult = binance_symbol(s["key"], universe)
        rows.append({**s, "adv_usd": kraken_adv(s["kraken"]), "binance": bsym or "", "bmult": mult or ""})
    ok = [r for r in rows if math.isfinite(r["adv_usd"])]
    adv = sorted(r["adv_usd"] for r in ok)
    t1, t2 = adv[len(adv) // 3], adv[2 * len(adv) // 3]
    for r in rows:
        v = r["adv_usd"]
        r["tercile"] = "" if not math.isfinite(v) else ("thin" if v < t1 else ("liquid" if v >= t2 else "mid"))
    capped = {}
    for line in open(CAP / "fetch_log.jsonl"):
        x = json.loads(line)
        if x.get("what") == "executions":
            capped[(x["symbol"], x["day"])] = bool(x["capped"])
    out = []
    for r in rows:
        if r["tercile"] not in ("thin", "liquid"):
            continue
        cap_days = ki.sample_days(r["key"], 5)
        for d in cap_days:
            exists = (CAP / "executions" / r["kraken"] / f"{d}.csv.gz").exists()
            out.append({"key": r["key"], "kraken": r["kraken"], "binance": r["binance"], "bmult": r["bmult"],
                        "group": r["tercile"], "day": str(d), "source": "capacity" if exists else "missing",
                        "capped": int(capped.get((r["kraken"], str(d)), False))})
        if r["tercile"] == "thin":
            for d in new_days(r["key"], N_NEW_THIN, set(cap_days)):
                out.append({"key": r["key"], "kraken": r["kraken"], "binance": r["binance"], "bmult": r["bmult"],
                            "group": "thin", "day": str(d), "source": "new", "capped": ""})
    LANE.mkdir(parents=True, exist_ok=True)
    with open(LANE / "universe.csv", "w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(LANE / "sample.csv", "w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    summ = {"tercile_cuts_usd": [t1, t2], "n_universe": len(rows), "n_with_volume": len(ok)}
    for g in ("thin", "liquid"):
        c = [r for r in rows if r["tercile"] == g]
        summ[g] = {"coins": len(c), "on_binance_um": sum(bool(r["binance"]) for r in c),
                   "excluded_not_on_binance": [r["key"] for r in c if not r["binance"]],
                   "coin_days": sum(1 for x in out if x["group"] == g and x["binance"]),
                   "distinct_days": len({x["day"] for x in out if x["group"] == g and x["binance"]})}
    (LANE / "design.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))
    return 0


def sample():
    with open(LANE / "sample.csv") as h:
        return [r for r in csv.DictReader(h) if r["binance"]]


# ------------------------------------------------------------------------------------------------ fetchers
def world_path(bsym, day):
    return OUT / "binance_um_1m" / bsym / f"{day}.csv.gz"


def fetch_world(a):
    t0 = time.time()
    for r in sample():
        p = world_path(r["binance"], r["day"])
        miss = p.with_suffix(".missing")
        if p.exists() or miss.exists():
            continue
        if time.time() - t0 > a.budget:
            print("time budget reached; rerun to resume")
            return 0
        assert date.fromisoformat(r["day"]) < CUT.date()
        url = BV.format(s=r["binance"], d=r["day"])
        st, body = get_bytes(url)
        rec = {"what": "binance_um_1m", "url": url, "status": st, "bytes": len(body),
               "sha256": hashlib.sha256(body).hexdigest() if body else "", "utc": datetime.now(timezone.utc).isoformat()}
        if st != 200:
            p.parent.mkdir(parents=True, exist_ok=True)
            miss.write_text(json.dumps(rec))
            log(rec)
            continue
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            raw = z.read(z.namelist()[0]).decode()
        rows = []
        for line in raw.splitlines():
            f = line.split(",")
            if not f or not f[0].strip().isdigit():
                continue
            ot = int(f[0])
            ot = ot // 1000 if ot > 10 ** 14 else ot
            rows.append({"t": ot, "open": f[1], "high": f[2], "low": f[3], "close": f[4], "volume": f[5]})
        ki.write_gz_csv(p, ("t", "open", "high", "low", "close", "volume"), rows)
        rec["n"] = len(rows)
        log(rec)
    fetch_fees()
    print("world complete")
    return 0


def fetch_fees():
    for url in FEE_URLS:
        name = url.rstrip("/").split("/")[-1]
        api = "/api/" in url
        p = OUT / "fees" / f"{name}.{'json' if api else 'html'}"
        if p.exists():
            continue
        st, body = get_bytes(url)
        p.parent.mkdir(parents=True, exist_ok=True)
        if body:
            p.write_bytes(body)
        txt = body.decode("utf-8", "replace")
        rec = {"what": "fee_page", "url": url, "status": st, "bytes": len(body),
               "sha256": hashlib.sha256(body).hexdigest() if body else "",
               "has_0.02%": "0.02%" in txt, "has_0.05%": "0.05%" in txt, "utc": datetime.now(timezone.utc).isoformat()}
        if api and body:
            try:
                rec["tier0"] = [{"name": s.get("name"), "first_tier": (s.get("tiers") or [None])[0]}
                                for s in json.loads(txt).get("feeSchedules", [])]
            except ValueError:
                pass
        log(rec)


def exec_path(r):
    base = CAP if r["source"] == "capacity" else OUT
    return base / "executions" / r["kraken"] / f"{r['day']}.csv.gz"


def fetch_kraken(a):
    t0 = time.time()
    for r in sample():
        if r["source"] != "new":
            continue
        p = exec_path(r)
        if p.exists():
            continue
        if time.time() - t0 > a.budget:
            print("time budget reached; rerun to resume")
            return 0
        d = date.fromisoformat(r["day"])
        s = int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000)
        e = min(s + DAY_MS, CUT_MS)
        assert e <= CUT_MS
        els, pages, capped = ki.kraken_page(r["kraken"], "executions", s, e, MAX_PAGES)
        rows = [ki.exec_row(x) for x in els if "Execution" in x.get("event", {})]
        rows = [x for x in rows if s <= int(x["ts"]) < e]
        ki.write_gz_csv(p, ki.EXEC_FIELDS, rows)
        log({"what": "executions", "symbol": r["kraken"], "day": r["day"], "n": len(rows), "pages": pages,
             "capped": capped, "since": s, "before": e, "utc": datetime.now(timezone.utc).isoformat()})
    # Kraken 1m trade candles for the second-source check: the first 8 new thin coin-days in sample order
    for r in [x for x in sample() if x["source"] == "new"][:8]:
        p = OUT / "kraken_trade_1m" / f"{r['kraken']}_{r['day']}.json"
        if p.exists():
            continue
        d = date.fromisoformat(r["day"])
        lo = int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())
        hi = min(lo + 86400 - 60, int(CUT.timestamp()) - 60)
        body, _ = ki.http_json(f"{ki.KCHART}/{r['kraken']}/1m?from={lo}&to={hi}")
        c = [x for x in body.get("candles", []) if x["time"] < CUT_MS]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"symbol": r["kraken"], "day": r["day"], "candles": c}))
        log({"what": "kraken_trade_1m", "symbol": r["kraken"], "day": r["day"], "n": len(c),
             "utc": datetime.now(timezone.utc).isoformat()})
    print("kraken complete")
    return 0


# ------------------------------------------------------------------------------------------------- loaders
_usdt = None


def usdt_usd(day):
    """USDT in USD: Kraken spot USDTZUSD daily close of the previous day (a dated rate known at the open)."""
    global _usdt
    if _usdt is None:
        import pyarrow.parquet as pq
        t = pq.read_table(POOL / "kraken_spot" / "bars" / "USDTZUSD.parquet",
                          filters=[("t", "<", CUT_MS)]).to_pydict()
        _usdt = dict(zip(t["t"], t["close"]))
    d = datetime.fromisoformat(day).replace(tzinfo=timezone.utc) - timedelta(days=1)
    ms = int(d.timestamp() * 1000)
    for back in range(0, 8):
        v = _usdt.get(ms - back * DAY_MS)
        if v:
            return float(v)
    return 1.0


def load_world(r):
    """World mids (USD per coin) by minute of the day: open of each Binance USD-M 1m kline / bmult x USDT/USD."""
    p = world_path(r["binance"], r["day"])
    if not p.exists():
        return None
    fx = usdt_usd(r["day"]) / float(r["bmult"])
    t0 = int(datetime.fromisoformat(r["day"]).replace(tzinfo=timezone.utc).timestamp() * 1000)
    w = [None] * 1440
    for x in ki.read_gz_csv(p):
        i = (int(x["t"]) - t0) // 60000
        if 0 <= i < 1440:
            w[i] = float(x["open"]) * fx
    return w


def load_prints(r):
    p = exec_path(r)
    if not p.exists():
        return None
    out = []
    for x in ki.read_gz_csv(p):
        if int(x["ts"]) >= CUT_MS:
            continue
        px, qty = float(x["price"]), float(x["qty"])
        out.append((int(x["ts"]), px, px * qty, x["taker_dir"]))
    out.sort()
    return out


def coverage(r, prints):
    """(t0, end_ms): the tape is complete from 00:00 to end_ms (the last print when the fetch was capped)."""
    t0 = int(datetime.fromisoformat(r["day"]).replace(tzinfo=timezone.utc).timestamp() * 1000)
    capped = r["capped"] == "1"
    if r["source"] == "new":
        capped = capped_new().get((r["kraken"], r["day"]), False)
    end = (prints[-1][0] if prints else t0) if capped else min(t0 + DAY_MS, CUT_MS)
    return t0, end


_cn = None


def capped_new():
    global _cn
    if _cn is None:
        _cn = {}
        if (OUT / "fetch_log.jsonl").exists():
            for line in open(OUT / "fetch_log.jsonl"):
                x = json.loads(line)
                if x.get("what") == "executions":
                    _cn[(x["symbol"], x["day"])] = bool(x["capped"])
    return _cn


# --------------------------------------------------------------------------------------------------- power
def power(a):
    """MDE of T1 from the design (distinct days) and world 1m noise only: no Kraken print is compared with W here."""
    import numpy as np
    rows = sample()
    sig = {"thin": [], "liquid": []}
    for r in rows:
        w = load_world(r)
        if not w:
            continue
        v = np.array([x for x in w if x is not None], float)
        if len(v) > 100:
            sig[r["group"]].append(float(np.std(np.diff(np.log(v))) * 1e4))
    D = {g: len({r["day"] for r in rows if r["group"] == g and world_path(r["binance"], r["day"]).exists()})
         for g in ("thin", "liquid")}
    s1 = {g: float(np.median(v)) if v else float("nan") for g, v in sig.items()}
    alpha1 = 0.05 / 3                                   # Holm's first step, one-sided
    tab = []
    for fpd in (0.5, 2.0, 10.0):                        # fills per coin-day (unknown before the freeze)
        for mult in (1.0, 3.0, 6.0):                    # per-fill sd as multiples of the world 1m sd
            for tau in (0.0, 3.0):                      # between-day sd of the true daily mean, bp
                cpd = len([r for r in rows if r["group"] == "thin"]) / max(D["thin"], 1)
                m = fpd * cpd                           # fills per calendar day
                sf = mult * s1["thin"]
                se = math.sqrt(sf ** 2 / (m * D["thin"]) + tau ** 2 / D["thin"])
                tab.append({"fills_per_coin_day": fpd, "sd_mult_of_world_1m": mult, "tau_bp": tau,
                            "per_fill_sd_bp": round(sf, 2), "se_bp": round(se, 3),
                            "mde80_bp": round(tm.mde(se, D["thin"] - 1, alpha1), 2),
                            "mde80_t2_bp": round((2.0 + 0.8416) * se, 2)})
    res = {"distinct_days": D, "coin_days": {g: sum(1 for r in rows if r["group"] == g) for g in D},
           "median_world_1m_sd_bp": s1, "alpha_holm_first_one_sided": alpha1, "table": tab,
           "note": "per-fill noise as multiples of the world 1m sd (hedge slippage is <= 1m of world moves; the "
                   "forced unwind adds the Kraken-world basis change, hence 3x and 6x); no fill or P&L statistic used"}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "table"}, indent=1))
    for x in tab:
        print(x)
    return 0


# --------------------------------------------------------------------------------------------------- check
def check(a):
    """Second sources: (1) Kraken charts v1 1m trade candles vs the executions tape (close = last print of the minute);
    (2) the world mid against Kraken's own index (charts v1 spot 1h, INDEXGAP's pool) at the hour."""
    import numpy as np
    out = {"kraken_1m_vs_tape": [], "world_vs_kraken_index": {}}
    for p in sorted((OUT / "kraken_trade_1m").glob("*.json")):
        j = json.loads(p.read_text())
        r = next(x for x in sample() if x["kraken"] == j["symbol"] and x["day"] == j["day"])
        pr = load_prints(r) or []
        last = {}
        vol = {}
        for t, px, usd, _d in pr:
            last[t // 60000] = px
            vol[t // 60000] = vol.get(t // 60000, 0.0) + usd / px
        d_bp, n, vc, vt = [], 0, 0.0, 0.0
        for c in j["candles"]:
            mi = int(c["time"]) // 60000
            if float(c["volume"]) > 0 and mi in last:
                d_bp.append(1e4 * math.log(float(c["close"]) / last[mi]))
                vc += float(c["volume"])
                vt += vol[mi]
                n += 1
        out["kraken_1m_vs_tape"].append({"symbol": j["symbol"], "day": j["day"], "minutes_compared": n,
                                         "median_abs_close_diff_bp": round(float(np.median(np.abs(d_bp))), 3) if d_bp else None,
                                         "share_exact": round(float(np.mean(np.abs(d_bp) < 1e-6)), 3) if d_bp else None,
                                         "volume_ratio_candles_over_tape": round(vc / vt, 4) if vt else None})
    import pyarrow.parquet as pq
    idx_dir = ROOT / "data" / "index_gap_20261223"
    diffs = {"thin": [], "liquid": []}
    for r in sample():
        cand = list(idx_dir.rglob(f"*spot*{r['kraken']}*")) or list(idx_dir.rglob(f"{r['kraken']}*spot*"))
        if not cand:
            continue
        w = load_world(r)
        if not w:
            continue
        p = cand[0]
        try:
            if p.suffix == ".parquet":
                t = pq.read_table(p, filters=[("time", "<", CUT_MS)]).to_pydict()
                ser = dict(zip(t["time"], t["open"]))
            else:
                body = json.loads(p.read_text())
                ser = {int(c["time"]): float(c["open"]) for c in body.get("candles", []) if int(c["time"]) < CUT_MS}
        except Exception:
            continue
        t0 = int(datetime.fromisoformat(r["day"]).replace(tzinfo=timezone.utc).timestamp() * 1000)
        for hh in range(24):
            v = ser.get(t0 + hh * 3_600_000)
            wm = w[hh * 60]
            if v and wm:
                diffs[r["group"]].append(1e4 * math.log(wm / float(v)))
    for g, v in diffs.items():
        v = np.array(v)
        if len(v):
            out["world_vs_kraken_index"][g] = {"n_hours": int(len(v)), "median_bp": round(float(np.median(v)), 2),
                                               "median_abs_bp": round(float(np.median(np.abs(v))), 2),
                                               "share_abs_gt_100bp": round(float(np.mean(np.abs(v) > 100)), 4)}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "check_second_source.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


# ----------------------------------------------------------------------------------------------------- run
def carry_capday(rows):
    """CARRY_KHL gross funding per capital-day (bp, 1x: capital = both legs' notional) on each coin-day: direction =
    sign of the prior 7 days' mean (HL minus Kraken) funding gap (long the venue that receives), Kraken PF_ and HL
    hourly rates from allvenue_funding (rows < 2026-10-01 only)."""
    import pandas as pd
    import pyarrow.parquet as pq
    syms = {s["kraken"]: s for s in symbols()}
    lo = int((VOL_FROM - timedelta(days=10)).timestamp() * 1000)
    parts = []
    for v, names in (("kraken", sorted({r["kraken"] for r in rows})),
                     ("hyperliquid", sorted({syms[r["kraken"]]["hyperliquid"] for r in rows}))):
        t = pq.read_table(POOL / "panel_funding_hourly.parquet", columns=["symbol", "hour", "rate_per_hour"],
                          filters=[("venue", "=", v), ("symbol", "in", names), ("guard", "=", "pass"),
                                   ("hour", ">=", lo), ("hour", "<", CUT_MS)]).to_pandas()
        assert t.empty or t.hour.max() < CUT_MS
        t["day"] = (t.hour // DAY_MS) * DAY_MS
        g = t.groupby(["symbol", "day"]).rate_per_hour.agg(["sum", "count"])
        parts.append((v, g[g["count"] >= 20]["sum"] * 1e4))
    k_, h_ = dict(parts)["kraken"], dict(parts)["hyperliquid"]
    out = {}
    for r in rows:
        d0 = int(datetime.fromisoformat(r["day"]).replace(tzinfo=timezone.utc).timestamp() * 1000)
        try:
            s = (h_.loc[syms[r["kraken"]]["hyperliquid"]] - k_.loc[r["kraken"]]).dropna()   # bp/day: long K, short HL
        except KeyError:
            continue
        if not isinstance(s, pd.Series) or s.empty:
            continue
        prior = s[(s.index >= d0 - 7 * DAY_MS) & (s.index < d0)]
        if d0 not in s.index or len(prior) < 4:
            continue
        sign = 1.0 if prior.mean() >= 0 else -1.0
        out[(r["kraken"], r["day"])] = sign * float(s.loc[d0]) / 2.0
    return out


def run(a):
    import numpy as np
    sha = prereg.verify(PREREG)
    RES.mkdir(parents=True, exist_ok=True)
    mark = RES / ".read_started"
    reason = getattr(a, "reason", "") or ""
    if mark.exists() and not reason:
        raise SystemExit(f"{mark} exists: the frozen read already ran; a rerun needs --reason (logged)")
    with open(mark, "a") as h:
        h.write(datetime.now(timezone.utc).isoformat() + (f" rerun: {reason}" if reason else "") + "\n")
    rows = sample()
    base = tm.Costs()
    ref_bn = tm.Costs(taker_h=5.0)
    fills, cd_rows, drops = [], [], {}
    for r in rows:
        pr = load_prints(r)
        w = load_world(r)
        if pr is None or w is None:
            drops.setdefault("no_data", []).append(f"{r['kraken']} {r['day']}")
            continue
        t0, end = coverage(r, pr)
        nq = int((end - t0) // 60000) - H - TAIL
        good = [(px, w[(t - t0) // 60000]) for t, px, _u, _d in pr if 0 <= (t - t0) // 60000 < 1440
                and w[(t - t0) // 60000]]
        if nq < 60 or len(good) < 5:
            drops.setdefault("short_or_empty", []).append(f"{r['kraken']} {r['day']}")
            continue
        p10 = 10.0 ** round(median([math.log10(px / ww) for px, ww in good]))   # unit alignment (1000-coin lots)
        if p10 != 1.0:
            w = [None if x is None else x * p10 for x in w]
            good = [(px, ww * p10) for px, ww in good]
            drops.setdefault("pow10_aligned", []).append(f"{r['kraken']} {r['day']} x{p10:g}")
        gap = median([1e4 * math.log(px / ww) for px, ww in good])
        if abs(gap) > ID_TOL_BP:
            drops.setdefault("identity", []).append(f"{r['kraken']} {r['day']} {gap:.0f}bp")
            continue
        prints_usd = sum(p[2] for p in pr if p[0] < end)
        for k in KS:
            fs = tm.simulate(t0, w, pr, k, Q, H, nq, lookback_min=LOOKBACK, end_ms=end)
            for f in fs:
                rec = {"group": r["group"], "kraken": r["kraken"], "day": r["day"], "k": k, "t": f.t, "side": f.side,
                       "usd": f.usd, "entry_bp": f.entry_bp(), "netted_usd": f.netted,
                       "unwound_usd": sum(u[0] for u in f.unwinds), "stale_unwind": int(any(u[3] for u in f.unwinds)),
                       "unwind_delay_s": max([u[4] for u in f.unwinds], default=0) / 1000.0,
                       "unwind_basis_bp": (1e4 * sum(u[0] * f.side * (u[1] - u[2]) / f.price for u in f.unwinds) /
                                           sum(u[0] for u in f.unwinds)) if f.unwinds else 0.0}
                for m in COST_MULTS:
                    rec[f"net_bp_{m:g}x"] = f.net_bp(base.scaled(m))
                    rec[f"net_usd_{m:g}x"] = f.net_usd(base.scaled(m))
                rec["net_bp_bn_1x"] = f.net_bp(ref_bn)
                for tau in (1, 5, 30):
                    mk = f.markout_bp(tau)
                    rec[f"mk{tau}_bp"] = mk if mk is not None else float("nan")
                fills.append(rec)
            cd_rows.append({"group": r["group"], "kraken": r["kraken"], "day": r["day"], "k": k,
                            "quote_minutes": nq, "prints": len(pr), "prints_usd": prints_usd,
                            "fills": len(fs), "fill_usd": sum(f.usd for f in fs),
                            **{f"net_usd_{m:g}x": sum(f.net_usd(base.scaled(m)) for f in fs) for m in COST_MULTS}})
    import pandas as pd
    F = pd.DataFrame(fills)
    C = pd.DataFrame(cd_rows)
    F.to_csv(RES / "fills.csv.gz", index=False, compression="gzip")
    C.to_csv(RES / "coin_day.csv", index=False)
    carry = carry_capday([r for r in rows if r["group"] == "thin"])
    out = {"prereg_sha256": sha, "drops": {k: len(v) for k, v in drops.items()}, "drop_lists": drops,
           "params": {"ks_bp": KS, "q_usd": Q, "H_min": H, "lookback_min": LOOKBACK, "costs_1x": base.__dict__}}
    pv, t1 = [], {}
    for k in KS:
        x = F[(F.group == "thin") & (F.k == k)]
        res = {"fills": int(len(x)), "fill_usd": float(x.usd.sum()) if len(x) else 0.0}
        for m in COST_MULTS:
            mu, se, t, G = tm.clustered_mean(list(x[f"net_bp_{m:g}x"]), list(x.usd), list(x.day)) if len(x) else (
                float("nan"),) * 3 + (0,)
            res[f"{m:g}x"] = {"mean_bp": mu, "se": se, "t": t, "days": G}
        mu, se, t, G = tm.clustered_mean(list(x.net_bp_bn_1x), list(x.usd), list(x.day)) if len(x) else (float("nan"),) * 3 + (0,)
        res["binance_hedge_1x"] = {"mean_bp": mu, "t": t}
        for col in ("entry_bp", "mk1_bp", "mk5_bp", "mk30_bp", "unwind_basis_bp"):
            y = x.dropna(subset=[col])
            if len(y):
                mu, se, t, G = tm.clustered_mean(list(y[col]), list(y.usd), list(y.day))
                res[col] = {"mean": mu, "t": t}
        res["share_netted_usd"] = float(x.netted_usd.sum() / x.usd.sum()) if len(x) else float("nan")
        res["share_unwound_usd"] = float(x.unwound_usd.sum() / x.usd.sum()) if len(x) else float("nan")
        res["share_stale_unwind"] = float(x.stale_unwind.mean()) if len(x) else float("nan")
        res["share_bid_fills"] = float((x.side > 0).mean()) if len(x) else float("nan")
        t2 = res["2x"]
        df = max(t2["days"] - 1, 1)
        pv.append(tm.one_sided_p(t2["t"], df) if t2["days"] >= 2 else 1.0)
        t1[k] = res
    rej = tm.holm(pv)
    for k, p, rj in zip(KS, pv, rej):
        t1[k]["p_one_sided_2x"] = p
        t1[k]["T1_pass"] = bool(rj and t1[k]["2x"]["t"] >= 2.0 and t1[k]["2x"]["mean_bp"] > 0
                                and t1[k]["2x"]["days"] >= MIN_FILL_DAYS)
        t1[k]["underpowered"] = bool(t1[k]["2x"]["days"] < MIN_FILL_DAYS)
    out["T1_thin"] = t1
    # liquid (control) and T3 thin minus liquid at 2x
    t3, liq = {}, {}
    for k in KS:
        x = F[F.k == k]
        y = x[x.group == "liquid"]
        if len(y):
            mu, se, t, G = tm.clustered_mean(list(y["net_bp_2x"]), list(y.usd), list(y.day))
            liq[k] = {"fills": int(len(y)), "mean_bp_2x": mu, "t": t, "days": G,
                      "mean_bp_1x": tm.clustered_mean(list(y["net_bp_1x"]), list(y.usd), list(y.day))[0],
                      "mk30_bp": float(np.average(y.mk30_bp.fillna(0), weights=y.usd))}
        if len(y) and len(x[x.group == "thin"]):
            b, se, t, G = tm.clustered_diff(list(x["net_bp_2x"]), list(x.usd), list((x.group == "thin").astype(float)),
                                            list(x.day))
            t3[k] = {"thin_minus_liquid_bp_2x": b, "se": se, "t": t, "days": G}
    out["liquid"] = liq
    out["T3"] = t3
    # T2: per capital-day (capital = 2 q, both legs at 1x) vs CARRY_KHL gross funding per capital-day, same coin-days
    t2o = {}
    for k in KS:
        c = C[(C.group == "thin") & (C.k == k)].copy()
        c["carry_bp"] = [carry.get((a_, d_), float("nan")) for a_, d_ in zip(c.kraken, c.day)]
        c = c.dropna(subset=["carry_bp"])
        if not len(c):
            continue
        res = {"coin_days": int(len(c)), "carry_gross_bp_capday": float(c.carry_bp.mean())}
        for m in COST_MULTS:
            mm = 1e4 * c[f"net_usd_{m:g}x"] / (2 * Q)
            d = mm - c.carry_bp
            mu, se, t, G = tm.clustered_mean(list(d), [1.0] * len(d), list(c.day))
            res[f"{m:g}x"] = {"mm_bp_capday": float(mm.mean()), "mm_minus_carry_bp": mu, "t": t, "days": G}
        t2o[k] = res
    out["T2"] = t2o
    # capacity and inventory
    cap = {}
    for g in ("thin", "liquid"):
        for k in KS:
            c = C[(C.group == g) & (C.k == k)]
            x = F[(F.group == g) & (F.k == k)]
            if not len(c):
                continue
            cap[f"{g}_k{k}"] = {"coin_days": int(len(c)), "fills_per_coin_day": float(c.fills.mean()),
                                "fill_usd_per_coin_day": float(c.fill_usd.mean()),
                                "share_coin_days_with_fill": float((c.fills > 0).mean()),
                                "kraken_print_usd_per_coin_day": float(c.prints_usd.mean()),
                                "net_usd_per_coin_day_1x": float(c.net_usd_1x.mean()),
                                "net_usd_per_coin_day_2x": float(c.net_usd_2x.mean()),
                                "worst_fill_bp_1x": float(x.net_bp_1x.min()) if len(x) else float("nan"),
                                "p05_fill_bp_1x": float(np.percentile(x.net_bp_1x, 5)) if len(x) else float("nan"),
                                "median_unwind_delay_s": float(x[x.unwound_usd > 0].unwind_delay_s.median())
                                if (x.unwound_usd > 0).any() else float("nan")}
    out["capacity"] = cap
    any_pass = any(t1[k]["T1_pass"] for k in KS)
    all_neg = all(t1[k]["1x"]["mean_bp"] < 0 and t1[k]["1x"]["t"] <= -2 for k in KS if t1[k]["fills"])
    out["verdict"] = "PASS" if any_pass else ("FAIL" if all_neg and any(t1[k]["fills"] for k in KS) else "NULL")
    (RES / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({k: v for k, v in out.items() if k != "drop_lists"}, indent=1, default=float))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("design", "fetch-world", "power", "fetch-kraken", "check", "run"):
        s = sub.add_parser(name)
        s.add_argument("--budget", type=float, default=840.0, help="seconds before a clean stop (resume by rerunning)")
        s.add_argument("--reason", default="", help="run only: why a second read is needed (logged)")
    a = ap.parse_args(argv)
    return {"design": design, "fetch-world": fetch_world, "power": power, "fetch-kraken": fetch_kraken,
            "check": check, "run": run}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
