"""R555 lst_fwd_v1: R553's BNSOL/SOL -30/0 resting-quote rule, read forward on data that did not exist at the freeze.

The rule is R553's, imported unchanged from scripts/run_lst_discount.py (simulate, fair_by_hour, daily_pnl, RULES,
FEES). What is new here (experiments/lst_fwd_v1/PREREG.md):
- the window: 2026-12-11 00:00 UTC (after the freeze) to the stage's end; an interim at 182 days that can only stop,
  a final at 365 days that decides;
- the data: Binance's public daily 1m klines and aggTrades for BNSOLSOL, fetched only at the read, each zip checked
  against Binance's own .CHECKSUM;
- the fills: a trip counts as full at a stake of S BNSOL when the base volume traded strictly below the bid, from the
  entry minute to the exit, is >= S, and the volume strictly above the ask, from the exit minute to the next entry
  (or the window's end), is >= S. The decision reads the full trips only (the lower bound);
- the candle check (L088): every traded minute's open, high, low, close and volume must equal the aggTrades of that
  minute, and every untraded minute must have no aggTrade.

usage: python scripts/run_lst_fwd.py scheduled   (what the workflow calls: runs a stage only when it is due)
       python scripts/run_lst_fwd.py status      (dates and which stages ran; reads no market data)
       python scripts/run_lst_fwd.py power       (the decision's power by block bootstrap of R553's trips; no fetch)
"""
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.run_lst_discount import FEES, RULES, daily_pnl, fair_by_hour, simulate  # noqa: E402  (R553, frozen)

LANE = ROOT / "experiments" / "lst_fwd_v1"
SYM = "BNSOLSOL"
E, X = RULES[(SYM, "fitted")]                    # -30, 0: R553's fitted row, the one that held under partial fills
M = 60_000
H = 3_600_000
D = 86_400_000
START_MS = 1_796_947_200_000                     # 2026-12-11 00:00 UTC: quotes live from here
FAIR_FROM_MS = START_MS - 7 * D                  # 2026-12-04 00:00 UTC: the 168 hours the first fair needs
STAGES = {"interim": START_MS + 182 * D,         # 2027-06-11 00:00 UTC (window end, exclusive)
          "final": START_MS + 365 * D}           # 2027-12-11 00:00 UTC
READ_LAG_D = 2                                   # a stage is due 2 days after its window ends
INTERIM_LATEST_D = 60                            # an interim not read within 60 days of its due date is skipped
PUBLISH_GRACE_D = 5                              # a missing file this close to the end means "not published yet"
STAKES = (10.0, 15.0, 20.0)                      # BNSOL; the decision uses 15 (R553's middle stake)
DECISION_STAKE = 15.0
BAR = 0.39                                       # bp a day: 1.52 break-even - 1.13 cash (yields_20261203.md:10)
DEAD = 0.20                                      # below this lower-bound yield the final reads DEAD
MIN_FULL = 8                                     # full trips needed for PROMISING
MIN_MEAN_FULL = 7.5                              # bp net per full trip (half R553's 14.7) needed for PROMISING
INTERIM_MAX_FULL_TO_STOP = 1                     # interim stops at <= 1 full trip, or a net sum <= 0 over all trips
MAX_MISMATCH = 0.005                             # share of traded minutes whose candle disagrees with aggTrades
MAX_MISSING = 0.10                               # share of window days with no file
STAKE_EUR = 2000.0
CASH = {"USD T-bill": 1.13, "Livret A": 0.47}    # bp a day (docs/reviews/yields_20261203.md)
URL = "https://data.binance.vision/data/spot/daily/{kind}/{sym}/{pre}{sym}-{mid}-{day}.zip"


class NotYet(Exception):
    """A file near the window's end is not published yet: try again on a later day, nothing is burned."""


def day_str(ms):
    return time.strftime("%Y-%m-%d", time.gmtime(ms // 1000))


def url_for(kind, day):
    if kind == "klines":
        return URL.format(kind="klines", sym=SYM, pre="1m/", mid="1m", day=day)
    return URL.format(kind="aggTrades", sym=SYM, pre="", mid="aggTrades", day=day)


def due(stage, now_ms):
    return now_ms >= STAGES[stage] + READ_LAG_D * D


def _get(url, opener, tries=4):
    """Bytes, or None on a 404. Other errors retry, then raise (the read is not started, nothing is burned)."""
    for k in range(tries):
        try:
            with opener(url) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if k == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if k == tries - 1:
                raise
        time.sleep(2 ** k)


def _default_opener(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lab-reader"}), timeout=120)


def fetch(stage, outdir, now_ms, opener=_default_opener):
    """Download every daily file the stage needs into outdir; returns the manifest rows.
    Refuses before the stage is due and never asks for a day at or after the stage's end."""
    if not due(stage, now_ms):
        raise SystemExit(f"{stage} is not due before {day_str(STAGES[stage] + READ_LAG_D * D)}: nothing fetched")
    end = STAGES[stage]
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    rows = []
    for d in range(FAIR_FROM_MS, end, D):
        assert d < end
        day = day_str(d)
        for kind in ("klines", "aggTrades"):
            url = url_for(kind, day)
            dest = outdir / url.rsplit("/", 1)[1]
            if not dest.exists():
                body = _get(url, opener)
                if body is None:
                    if d >= end - PUBLISH_GRACE_D * D:
                        raise NotYet(f"{url} not published yet")
                    rows.append({"day": day, "kind": kind, "url": url, "status": "missing", "sha256": "",
                                 "checksum": ""})
                    continue
                ck = _get(url + ".CHECKSUM", opener)
                want = ck.decode().split()[0] if ck else ""
                got = hashlib.sha256(body).hexdigest()
                if want and want != got:
                    raise SystemExit(f"{url}: sha256 {got} != Binance's CHECKSUM {want}")
                dest.write_bytes(body)
                (outdir / (dest.name + ".CHECKSUM.txt")).write_text(want)
            body = dest.read_bytes()
            ckf = outdir / (dest.name + ".CHECKSUM.txt")
            rows.append({"day": day, "kind": kind, "url": url, "status": "ok",
                         "sha256": hashlib.sha256(body).hexdigest(),
                         "checksum": "match" if ckf.exists() and ckf.read_text() else "none published"})
    return rows


def _ms(a):
    a = np.asarray(a, dtype=np.int64)
    return np.where(a > 10**14, a // 1000, a)    # 2025+ spot files are in microseconds


def _read_csv_zip(path, usecols):
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0]).decode()
    lines = raw.splitlines()
    if lines and not re.match(r"^\s*-?\d", lines[0]):
        lines = lines[1:]                        # a header line, if Binance adds one
    if not lines:
        return np.zeros((0, len(usecols)))
    return np.loadtxt(io.StringIO("\n".join(lines)), delimiter=",", usecols=usecols, ndmin=2, dtype=np.float64)


def load_klines(path):
    a = _read_csv_zip(path, (0, 1, 2, 3, 4, 5, 7))
    return {"t": _ms(a[:, 0].astype(np.int64)), "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4],
            "v": a[:, 5], "qv": a[:, 6]}


def load_agg(path):
    a = _read_csv_zip(path, (1, 2, 5))
    order = np.argsort(_ms(a[:, 2].astype(np.int64)), kind="stable")
    return {"p": a[order, 0], "q": a[order, 1], "ts": _ms(a[order, 2].astype(np.int64))}


def build(outdir, end):
    """The minute grid FAIR_FROM_MS..end (missing minutes and days flat at the previous close, volume 0), the
    aggTrades from START_MS on, and the candle check."""
    outdir = Path(outdir)
    t = np.arange(FAIR_FROM_MS, end, M, dtype=np.int64)
    n = len(t)
    o, h, l, c, v, qv = (np.full(n, np.nan) for _ in range(6))
    v[:], qv[:] = 0.0, 0.0
    aggs, missing_days, fair_missing, traded, mismatched, agg_in_empty = [], [], [], 0, 0, 0
    for d in range(FAIR_FROM_MS, end, D):
        day = day_str(d)
        kf = outdir / url_for("klines", day).rsplit("/", 1)[1]
        af = outdir / url_for("aggTrades", day).rsplit("/", 1)[1]
        if not kf.exists() or not af.exists():
            (missing_days if d >= START_MS else fair_missing).append(day)
            continue
        k = load_klines(kf)
        a = load_agg(af)
        sel = (k["t"] >= d) & (k["t"] < d + D)
        idx = ((k["t"][sel] - FAIR_FROM_MS) // M).astype(np.int64)
        for arr, key in ((o, "o"), (h, "h"), (l, "l"), (c, "c"), (v, "v"), (qv, "qv")):
            arr[idx] = k[key][sel]
        # L088: the candle against the raw trades of its minute
        am = (a["ts"] - d) // M
        kmin = ((k["t"][sel] - d) // M).astype(np.int64)
        for j, mi in enumerate(kmin):
            lo_i, hi_i = np.searchsorted(am, mi), np.searchsorted(am, mi + 1)
            if k["v"][sel][j] > 0:
                traded += 1
                p, q = a["p"][lo_i:hi_i], a["q"][lo_i:hi_i]
                if hi_i == lo_i or not (np.isclose(p[0], k["o"][sel][j]) and np.isclose(p.max(), k["h"][sel][j])
                                        and np.isclose(p.min(), k["l"][sel][j]) and np.isclose(p[-1], k["c"][sel][j])
                                        and np.isclose(q.sum(), k["v"][sel][j], rtol=1e-6)):
                    mismatched += 1
            elif hi_i > lo_i:
                agg_in_empty += 1
        if d >= START_MS:
            aggs.append(a)
    last = np.nan
    for i in range(n):                            # untraded or missing minutes: flat at the previous close
        if np.isnan(c[i]) or v[i] == 0:
            if np.isnan(c[i]) and not np.isnan(last):
                o[i] = h[i] = l[i] = c[i] = last
                v[i] = qv[i] = 0.0
        if not np.isnan(c[i]):
            last = c[i]
    first = np.argmax(~np.isnan(c)) if np.any(~np.isnan(c)) else n
    if first >= n or t[first] > START_MS - H:
        raise SystemExit("no trade before the window: the first fair cannot be formed")
    m = {"t": t[first:], "h": h[first:], "l": l[first:], "c": c[first:], "v": v[first:], "qv": qv[first:]}
    agg = ({k_: np.concatenate([a[k_] for a in aggs]) for k_ in ("p", "q", "ts")} if aggs
           else {"p": np.zeros(0), "q": np.zeros(0), "ts": np.zeros(0, dtype=np.int64)})
    check = {"traded_minutes": traded, "mismatched_minutes": mismatched, "agg_in_untraded_minutes": agg_in_empty,
             "mismatch_share": (mismatched + agg_in_empty) / max(1, traded), "missing_days": missing_days,
             "fair_input_days_missing": fair_missing}
    return m, agg, check


def hourly(m):
    """Hour opens and closes (the last minute's close) from the gap-free minute grid, whole hours only."""
    t, c = m["t"], m["c"]
    h0 = t // H * H
    keep = np.concatenate([h0[1:] != h0[:-1], [True]])
    return h0[keep], c[keep]


def fill_sizes(trips, agg, end):
    """Base volume strictly through each quote: below the bid from the entry minute to the exit minute, above the
    ask from the exit minute to the next entry minute (or the window's end)."""
    ts, p, q = agg["ts"], agg["p"], agg["q"]
    for i, tr in enumerate(trips):
        a0, a1 = np.searchsorted(ts, tr["entry_ms"]), np.searchsorted(ts, tr["exit_ms"])
        tr["entry_qty_through"] = float(q[a0:a1][p[a0:a1] < tr["entry_px"]].sum())
        if tr["open_at_end"]:
            tr["exit_qty_through"] = float("nan")
            continue
        nxt = trips[i + 1]["entry_ms"] if i + 1 < len(trips) else end
        b0, b1 = np.searchsorted(ts, tr["exit_ms"]), np.searchsorted(ts, nxt)
        tr["exit_qty_through"] = float(q[b0:b1][p[b0:b1] > tr["exit_px"]].sum())
    return trips


def is_full(tr, stake):
    """An open-at-end trip's exit is a mark at the last trade, so only its entry must be full."""
    return tr["entry_qty_through"] >= stake and (tr["open_at_end"] or tr["exit_qty_through"] >= stake)


def stats(trips, stake, fee, days, closes):
    """One row: all trips (the frozen model, an upper value) and the full trips (the lower bound, decided on)."""
    W = len(days)
    full = [tr for tr in trips if is_full(tr, stake)]
    net_all = [tr["gross_bp"] - 2 * fee for tr in trips]
    net_full = [tr["gross_bp"] - 2 * fee for tr in full]
    pnl, held = daily_pnl(full, closes, fee, days)
    months = {}
    for d, x in pnl.items():
        months[day_str(d)[:7]] = months.get(day_str(d)[:7], 0.0) + x
    y_lb = sum(net_full) / W
    vals = list(pnl.values())
    best = max(months.values()) if months else 0.0
    return {"stake_bnsol": stake, "fee_side_bp": fee, "days": W, "trips": len(trips), "full_trips": len(full),
            "full_share": len(full) / len(trips) if trips else float("nan"),
            "net_all_bp_day": sum(net_all) / W, "net_lb_bp_day": y_lb,
            "eur_day_lb": y_lb * STAKE_EUR / 1e4, "eur_day_all": sum(net_all) / W * STAKE_EUR / 1e4,
            "mean_net_full_bp": float(np.mean(net_full)) if net_full else float("nan"),
            "poisson_se_lb": y_lb / math.sqrt(len(full)) if full else float("nan"),
            "pos_day_share_lb": sum(1 for x in vals if x > 0) / len(vals) if vals else float("nan"),
            "worst_month_lb": min(months, key=months.get) if months else "",
            "worst_month_lb_bp": min(months.values()) if months else float("nan"),
            "best_month_share_lb": best / sum(net_full) if sum(net_full) > 0 else float("nan"),
            "by_month_lb_bp": months}


def data_trouble(r, check):
    return (check["mismatch_share"] > MAX_MISMATCH or len(check["missing_days"]) > MAX_MISSING * r["days"]
            or len(check.get("fair_input_days_missing", [])) > 0)


def decide_final(r, check):
    """r: the decision row (stake 15 BNSOL, 1x)."""
    if data_trouble(r, check):
        return "VOID_DATA"
    if r["net_lb_bp_day"] >= BAR and r["full_trips"] >= MIN_FULL and r["mean_net_full_bp"] >= MIN_MEAN_FULL:
        return "PROMISING"
    if r["net_lb_bp_day"] < DEAD:
        return "DEAD"
    return "INCONCLUSIVE"


def decide_interim(r, check):
    if data_trouble(r, check):
        return "CONTINUE_DATA_FLAG"              # data trouble is not evidence against the rule: never stops
    if r["full_trips"] <= INTERIM_MAX_FULL_TO_STOP or r["net_all_bp_day"] * r["days"] <= 0:
        return "STOP"
    return "CONTINUE"


def compute(outdir, end, built=None):
    m, agg, check = built if built is not None else build(outdir, end)
    th, ch = hourly(m)
    fair = {k: v for k, v in fair_by_hour(th, ch).items() if k >= START_MS}
    trips = simulate(m, fair, E, X)
    trips = fill_sizes(trips, agg, end)
    days = list(range(START_MS, end, D))
    closes = {}
    last = None
    for ti, ci, vi in zip(m["t"], m["c"], m["v"]):
        if vi > 0:
            last = float(ci)
        if last is not None:
            closes[int(ti) // D * D] = last
    rows = []
    for fk, fee in FEES.items():
        for s in STAKES:
            r = stats(trips, s, fee, days, closes)
            r["cost"] = fk
            rows.append(r)
    return trips, rows, check


def decision_row(rows):
    return next(r for r in rows if r["cost"] == "1x" and r["stake_bnsol"] == DECISION_STAKE)


def _start(res):
    res.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(res / ".read_started", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit(f"{res}/.read_started exists: this stage runs once")


def check_hashes(prereg):
    pairs = re.findall(r"\|\s*`([^`]+)`\s*\|\s*([0-9a-f]{64})\s*\|", Path(prereg).read_text(encoding="utf-8"))
    if not pairs:
        raise SystemExit("no input hashes in the PREREG")
    for path, digest in pairs:
        got = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"{path} changed since the freeze: {got} != {digest}")


def read(stage, now_ms, workdir, lane=LANE, opener=_default_opener, verify_prereg=True):
    """One stage's read. Order: due? -> PREREG and input hashes -> fetch (may defer) -> .read_started -> compute."""
    res = lane / "results" / stage
    if (res / ".read_started").exists():
        return f"{stage}: already read"
    if not due(stage, now_ms):
        return f"{stage}: not due before {day_str(STAGES[stage] + READ_LAG_D * D)}"
    if stage == "interim" and now_ms >= STAGES[stage] + (READ_LAG_D + INTERIM_LATEST_D) * D:
        return "interim: missed (not read by its latest date); the final runs alone"
    if stage == "final":
        ip = lane / "results" / "interim" / "summary.json"
        if ip.exists() and json.loads(ip.read_text()).get("verdict") == "STOP":
            return "final: the lane stopped at the interim; nothing to read"
    if verify_prereg:
        from lab.prereg import verify
        verify(lane / "PREREG.md")
        check_hashes(lane / "PREREG.md")
    end = STAGES[stage]
    try:
        manifest = fetch(stage, workdir, now_ms, opener)
    except NotYet as e:
        return f"{stage}: deferred ({e})"
    built = build(workdir, end)                  # loader and candle check: no trip, no statistic of the rule
    _start(res)
    with open(res / "inputs_manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["day", "kind", "url", "status", "sha256", "checksum"], lineterminator="\n")
        w.writeheader()
        w.writerows(manifest)
    try:
        trips, rows, check = compute(workdir, end, built)
        r = decision_row(rows)
    except Exception as e:                       # the stage is spent, and says why: never a silent half-read
        (res / "summary.json").write_text(json.dumps({"stage": stage, "verdict": "VOID_ERROR",
                                                      "error": type(e).__name__}, indent=1) + "\n")
        raise
    if stage == "interim":
        verdict = decide_interim(r, check)
        if verdict != "STOP":                    # CONTINUE writes the word only: no statistic before the final
            (res / "summary.json").write_text(json.dumps({"stage": stage, "verdict": verdict}, indent=1) + "\n")
            return f"interim: {verdict}"
    else:
        verdict = decide_final(r, check)
    with open(res / "trips.csv", "w", newline="") as f:
        cols = ["entry_ms", "entry_px", "entry_qv", "exit_ms", "exit_px", "exit_qv", "open_at_end", "gross_bp",
                "entry_qty_through", "exit_qty_through"]
        w = csv.DictWriter(f, cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(trips)
    with open(res / "by_month.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cost", "stake_bnsol", "month", "net_lb_bp"])
        for x in rows:
            for mo, v in sorted(x["by_month_lb_bp"].items()):
                w.writerow([x["cost"], x["stake_bnsol"], mo, round(v, 3)])
    summ = {"stage": stage, "verdict": verdict, "window": [day_str(START_MS), day_str(end)],
            "decision_row": {k: v for k, v in r.items() if k != "by_month_lb_bp"}, "data_check": check,
            "bar_bp_day": BAR, "dead_bp_day": DEAD, "cash_bp_day": CASH,
            "idle_book": "SOL held and hedged with a short perp; its carry is not measured here",
            "rows": [{k: v for k, v in x.items() if k != "by_month_lb_bp"} for x in rows]}
    (res / "summary.json").write_text(json.dumps(summ, indent=1, default=str) + "\n")
    return f"{stage}: {verdict}"


def scheduled(now_ms, workdir, lane=LANE, opener=_default_opener, verify_prereg=True):
    out = []
    for stage in ("interim", "final"):
        out.append(read(stage, now_ms, workdir, lane, opener, verify_prereg))
    return out


# ---------- power (before the freeze; reads R553's committed results only, no market data) ----------
def r553_trips():
    import pandas as pd
    res = ROOT / "experiments" / "lst_discount_v1" / "results"
    t = pd.read_csv(res / "trips.csv")
    t = t[(t.pair == "BNSOL/SOL") & (t.rule == "fitted") & (t.tail_week == 0)].copy()
    f = pd.read_csv(res / "fill_check.csv")
    f = f[(f.pair == "BNSOL/SOL") & (f.rule == "fitted")]
    qe = f[f.side == "entry"].set_index("ms").qty_through
    qx = f[f.side == "exit"].set_index("ms").qty_through
    t["full"] = (t.entry_ms.map(qe) >= DECISION_STAKE) & (t.exit_ms.map(qx) >= DECISION_STAKE)
    start = 1_729_123_200_000                    # 2024-10-17 00:00 UTC, R553's first fair day on BNSOL
    t["day"] = (t.exit_ms - start) // D
    return t, 754                                 # R553's BNSOL window: 754 days, tail week out


def power(nsim=4000, seed=555, thin=1.0, full_keep=1.0, shift_bp=0.0, block=30, all_full=False):
    """Shares of simulated forward years reading each joint outcome (interim, then final). A year is 13 blocks of
    `block` days drawn with replacement from R553's BNSOL timeline, which keeps the clustering of trips; the interim
    reads the trips of its first 182 days, the final those of 365. thin keeps each trip with that probability,
    full_keep keeps each full flag, shift_bp moves every trip's net. A STOP at the interim ends the year."""
    t, days = r553_trips()
    if all_full:                                 # the other end: every trip full (the read's wider window, at most)
        t = t.assign(full=True)
    rng = np.random.default_rng(seed)
    nb = days // block
    by_block = [t[(t.day >= b * block) & (t.day < (b + 1) * block)] for b in range(nb)]
    fee = FEES["1x"]
    out = {}
    check = {"mismatch_share": 0.0, "missing_days": []}
    for _ in range(nsim):
        day, net, full = [], [], []
        for i, b in enumerate(rng.integers(0, nb, math.ceil(365 / block))):
            g = by_block[b]
            keep = rng.random(len(g)) < thin
            day += list(i * block + (g.day.values[keep] - b * block))
            net += list(g.gross_bp.values[keep] - 2 * fee + shift_bp)
            full += list(g.full.values[keep] & (rng.random(keep.sum()) < full_keep))
        verdicts = []
        for stage, W in (("interim", 182), ("final", 365)):
            nn = [x for x, d in zip(net, day) if d < W]
            nf = [x for x, d, ff in zip(net, day, full) if d < W and ff]
            r = {"days": W, "full_trips": len(nf), "net_lb_bp_day": sum(nf) / W,
                 "mean_net_full_bp": float(np.mean(nf)) if nf else float("nan"), "net_all_bp_day": sum(nn) / W}
            verdicts.append(decide_interim(r, check) if stage == "interim" else decide_final(r, check))
        key = "STOP" if verdicts[0] == "STOP" else verdicts[1]
        out[key] = out.get(key, 0) + 1
    return {v: round(n / nsim, 3) for v, n in sorted(out.items())}


def status(now_ms):
    lines = [f"window from {day_str(START_MS)}; now {day_str(now_ms)}"]
    for s, e in STAGES.items():
        started = (LANE / "results" / s / ".read_started").exists()
        lines.append(f"{s}: window end {day_str(e)}, due {day_str(e + READ_LAG_D * D)}, "
                     f"{'read' if started else ('due now' if due(s, now_ms) else 'not due')}")
    return lines


def main(argv):
    now = int(time.time() * 1000)
    if len(argv) == 2 and argv[1] == "scheduled":
        work = Path(os.environ.get("LST_FWD_WORKDIR", "/tmp/lst_fwd_data"))
        for line in scheduled(now, work):
            print(line)
    elif len(argv) == 2 and argv[1] == "status":
        print("\n".join(status(now)))
    elif len(argv) == 2 and argv[1] == "power":
        scen = [("as in sample", {}), ("trips x0.5", {"thin": 0.5}), ("trips x0.25", {"thin": 0.25}),
                ("full share x0.5", {"full_keep": 0.5}), ("net -7.5 bp a trip", {"shift_bp": -7.5}),
                ("trips x0.83 (truth at the bar)", {"thin": 0.83}), ("no trips", {"thin": 0.0})]
        for name, kw in scen:
            print(name, json.dumps(power(**kw)))
        print("every trip full (the window's upper end):")
        for name, kw in scen[:-1]:
            print(name, json.dumps(power(all_full=True, **kw)))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
