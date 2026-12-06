"""R549 bitstamp_gap_v1 (method M573): a MECHANISM screen of the Bitstamp-vs-Hyperliquid funding gap.

Is the daily funding difference between Hyperliquid (hourly fundingRate) and Bitstamp-by-Robinhood perps (8-hourly
funding_rate, unit assumed fraction per 8 h, UNVERIFIED) persistent and large enough to cover costs, when a
trailing sign rule (R275's engine convention) is applied on FUNDING ONLY?

This is not a trading verdict. No price leg, basis risk, margin, borrow, withdrawal, queue or capacity is measured,
and the Bitstamp funding formula and the unit of its prints are unverified (docs/reviews/room_20261204/
bitstamp_verify.md section 1.4). Costs are a flat per-leg-side taker charge, not a fill model.

Frozen rules: experiments/bitstamp_gap_v1/PREREG.md. Inputs (read only, never written):
  data/bitstamp_perps/funding/<coin>usd-perp.csv and data/bitstamp_perps/manifest.json   (read in place)
  data/bitstamp_gap/hl_funding/<COIN>.csv and manifest.json                              (scripts/fetch_hl_funding_bitstamp.py)

Day axis: 00:00 UTC. For axis day d, B_d is the sum of the Bitstamp prints with time in (d-1, d] and H_d the sum of the
hourly Hyperliquid rates in (d-1, d] (times rounded to the nearest hour first). A day is observed only when it has
exactly 3 Bitstamp and exactly 24 Hyperliquid prints, all on distinct hours. G_d = H_d - B_d. S_d = sign of the mean of
G over days d-14..d-1 when at least 10 are observed and |mean| * 365 >= 5 %, else 0. The position earns S_d * G_d.
Cost: 2 bp (Bitstamp) + 4.5 bp (Hyperliquid) per leg-side, charged on |change of position|, at 1x, 2x and 3x.
Portfolio: weight 1 / max(10, n_active) per coin with a signal.

Audit lessons built in (docs/reviews/room_20261204/audit_new_code.md):
  L-01  the PREREG inputs block is hashed against the exact bytes that are then parsed (nothing is re-read from disk
        for the measurement); the real run has no --data/--out flags and symlinks or paths leaving the repo are refused.
  L-02  every pinned input and the PREREG are verified BEFORE the measurement and again AFTER it, and the result files
        are written only when the second check passes (to a temporary directory renamed into place).
  L-08  --selftest pins every decision constant with boundary fixtures (see selftest()).
  L-09  net funding is reported at 1x, 2x and 3x cost.

Outputs (real run only): experiments/bitstamp_gap_v1/results/{summary.json,portfolio_daily.csv,coin_days.csv}.

usage: .venv/bin/python -B scripts/run_bitstamp_gap.py --selftest       # synthetic fixtures under /tmp only
       .venv/bin/python scripts/run_bitstamp_gap.py --print-inputs      # sha256 lines for the PREREG inputs block
       .venv/bin/python scripts/run_bitstamp_gap.py                     # frozen real-data run (owner, after freeze)
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402

REGISTRY = "R549"
METHOD = "M573"
LANE_NAME = "bitstamp_gap_v1"
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO", "ASTER"]
SAMPLE_A_COINS = ["BTC", "ETH", "SOL", "XRP"]
WINDOW_START = date(2025, 12, 5)
WINDOW_END = date(2026, 11, 30)
SAMPLE_A_START = date(2025, 2, 22)
SAMPLE_A_END = date(2025, 12, 4)
SEEN_EXCLUDED = tuple(date(2026, 12, 1) + timedelta(days=i) for i in range(6))   # 2026-12-01 .. 2026-12-06
SAMPLE_START_MANIFEST = "2025-02-07T00:00:00Z"    # HL manifest must start no later (sample A trailing history)
END_MANIFEST = "2026-12-01T00:00:00Z"             # HL manifest must end no earlier (exclusive)

DAY_S = 86_400
HOUR_S = 3_600
HL_PRINTS_PER_DAY = 24
BS_PRINTS_PER_DAY = 3
TRAIL_DAYS = 14
MIN_OBS = 10
THRESH_ANN = 0.05          # |mean daily G| * ANN_DAYS must reach 5 % per year
ANN_DAYS = 365
COST_BS_BP = 2.0           # Bitstamp taker, per leg-side
COST_HL_BP = 4.5           # Hyperliquid taker, per leg-side
COST_MULTS = (1, 2, 3)
SLOTS = 10
NW_LAG = 10
TOP_N = 10
T_MIN = 2.0

PREREG_REL = f"experiments/{LANE_NAME}/PREREG.md"
BASE_PINS = ["scripts/fetch_hl_funding_bitstamp.py", "scripts/run_bitstamp_gap.py", "lab/stats.py", "lab/prereg.py",
             "data/bitstamp_perps/manifest.json", "data/bitstamp_gap/hl_funding/manifest.json"]
BS_REL = "data/bitstamp_perps/funding"
HL_REL = "data/bitstamp_gap/hl_funding"
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)  # noqa: E731


class GapError(Exception):
    """Frozen-input, data or integrity failure. The run stops and writes nothing."""


# ----------------------------------------------------------------------------------------------- layout and pins
class Layout:
    """Every path the run reads or writes, derived from one root. The real run uses Layout(ROOT) only."""

    def __init__(self, root):
        self.root = Path(root)
        self.lane = self.root / "experiments" / LANE_NAME
        self.prereg = self.root / PREREG_REL
        self.results = self.lane / "results"


def bs_rel(coin):
    return f"{BS_REL}/{coin.lower()}usd-perp.csv"


def hl_rel(coin):
    return f"{HL_REL}/{coin}.csv"


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


_LINE = re.compile(r"([0-9a-f]{64})  (\S+)")


def parse_block(text):
    """The ```inputs block as {relative path: sha256}. Strict: one 'sha256  path' per line, safe paths, no repeats."""
    m = re.search(r"```inputs\n(.*?)```", text, re.S)
    if not m:
        raise GapError("PREREG has no ```inputs block")
    out = {}
    for ln in m.group(1).strip().splitlines():
        if not ln.strip():
            continue
        g = _LINE.fullmatch(ln.strip())
        if not g:
            raise GapError(f"bad inputs line {ln!r}")
        want, rel = g.groups()
        parts = Path(rel).parts
        if rel.startswith("/") or ".." in parts or "\\" in rel or str(Path(rel)) != rel:
            raise GapError(f"unsafe path in inputs block: {rel!r}")
        if rel in out:
            raise GapError(f"{rel} appears twice in the inputs block")
        out[rel] = want
    return out


def required_pins(coins_used):
    """Every file the measurement reads, as relative paths."""
    return BASE_PINS + [bs_rel(c) for c in COINS] + [hl_rel(c) for c in coins_used]


def read_pinned(root, block):
    """Read EVERY pinned file once; return {rel: bytes}. Raises on a missing file, a symlink, a path outside the
    root or a hash that differs from the block. The measurement parses these exact bytes (L-01)."""
    root = Path(root)
    real_root = root.resolve()
    blobs = {}
    for rel, want in block.items():
        p = root / rel
        if p.is_symlink():
            raise GapError(f"{rel}: symlink refused")
        if not p.is_file():
            raise GapError(f"{rel}: missing")
        if not p.resolve().is_relative_to(real_root):
            raise GapError(f"{rel}: resolves outside the repository")
        data = p.read_bytes()
        got = sha256_bytes(data)
        if got != want:
            raise GapError(f"{rel}: sha256 {got} != frozen {want}")
        blobs[rel] = data
    return blobs


def hl_coins_used(block, blobs):
    """Coins whose Hyperliquid CSV is pinned. A requested coin with no pinned CSV must be listed as skipped by the
    pinned Hyperliquid manifest; the manifest's own per-file hashes must equal the pinned ones."""
    man = json.loads(blobs["data/bitstamp_gap/hl_funding/manifest.json"].decode())
    if man.get("failures"):
        raise GapError(f"HL manifest records failures: {man['failures'][:2]}")
    if not (str(man.get("start", "9")) <= SAMPLE_START_MANIFEST and str(man.get("end_exclusive", "0")) >= END_MANIFEST):
        raise GapError(f"HL manifest window {man.get('start')}..{man.get('end_exclusive')} does not cover the PREREG")
    skipped = set(man.get("skipped_no_hl_data", []))
    files = man.get("files", {})
    used = []
    for c in COINS:
        rel = hl_rel(c)
        if rel in block:
            ent = files.get(f"{c}.csv")
            if ent is None or ent.get("sha256") != block[rel]:
                raise GapError(f"{rel}: pinned hash not in HL manifest")
            if c in skipped:
                raise GapError(f"{c} is both pinned and skipped in the HL manifest")
            used.append(c)
        elif c not in skipped:
            raise GapError(f"{c}: not pinned and not listed as skipped in the HL manifest")
    if set(files) != {f"{c}.csv" for c in used}:
        raise GapError("HL manifest files differ from the pinned HL CSVs")
    return used


def verify_before(layout):
    """PREREG hash + every inputs line + required coverage. Returns (digest, block, blobs, coins_used)."""
    digest = prereg.verify(layout.prereg)
    block = parse_block(layout.prereg.read_text())
    for rel in BASE_PINS + [bs_rel(c) for c in COINS]:
        if rel not in block:
            raise GapError(f"PREREG inputs block lacks {rel}")
    blobs = read_pinned(layout.root, block)
    used = hl_coins_used(block, blobs)
    missing = [r for r in required_pins(used) if r not in block]
    if missing:
        raise GapError(f"PREREG inputs block lacks {missing[:3]}")
    if not used:
        raise GapError("no Hyperliquid CSV is pinned")
    return digest, block, blobs, used


def verify_after(layout, digest, block, used):
    """Same checks after the measurement, from the disk again. Any difference stops the run before any write."""
    if prereg.verify(layout.prereg) != digest:
        raise GapError("PREREG changed during the run")
    if parse_block(layout.prereg.read_text()) != block:
        raise GapError("PREREG inputs block changed during the run")
    blobs = read_pinned(layout.root, block)
    if hl_coins_used(block, blobs) != used:
        raise GapError("pinned Hyperliquid coin set changed during the run")
    return True


# -------------------------------------------------------------------------------------------------- day arithmetic
EPOCH_ORD = date(1970, 1, 1).toordinal()


def day_num(d):
    return d.toordinal() - EPOCH_ORD


def day_date(n):
    return date.fromordinal(int(n) + EPOCH_ORD)


def round_hour_s(t_s):
    """Nearest hour, ties up: a print stamped 08:00:01 or 07:59:59 belongs to 08:00."""
    return (int(math.floor(t_s)) + HOUR_S // 2) // HOUR_S * HOUR_S


def day_of(t_hour_s):
    """Axis day d such that t is in (d-1, d]: a print at exactly 00:00 belongs to the day that ENDS there."""
    return -((-t_hour_s) // DAY_S)


def aggregate(times_s, values, per_day):
    """{day: (sum, n_prints, observed)} and {day: [values]}. Observed: exactly `per_day` prints on distinct hours."""
    by = {}
    for t, v in zip(times_s, values):
        tr = round_hour_s(t)
        by.setdefault(day_of(tr), []).append((tr, v))
    sums = {}
    for d, rows in by.items():
        ok = len(rows) == per_day and len({tr for tr, _ in rows}) == per_day
        sums[d] = (math.fsum(v for _, v in rows) if ok else math.nan, len(rows), ok)
    return sums, {d: [v for _, v in rows] for d, rows in by.items()}


def parse_series(blob, time_col, value_col, time_scale, what):
    """(times in seconds, values) from CSV bytes. Fail closed on a missing column, a bad number or a non-finite value."""
    rows = list(csv.DictReader(io.StringIO(blob.decode())))
    if not rows or time_col not in rows[0] or value_col not in rows[0]:
        raise GapError(f"{what}: needs columns {time_col},{value_col}")
    ts, vs = [], []
    for r in rows:
        try:
            t, v = float(r[time_col]) / time_scale, float(r[value_col])
        except (TypeError, ValueError) as e:
            raise GapError(f"{what}: unparseable row {r!r}") from e
        if not (math.isfinite(t) and math.isfinite(v)):
            raise GapError(f"{what}: non-finite row {r!r}")
        ts.append(t)
        vs.append(v)
    return ts, vs


# ------------------------------------------------------------------------------------------------------- the rules
def signal_from(window, thresh=None):
    """(S, mean, n_obs) from the trailing G values (NaN = unobserved). S in {-1, 0, +1}."""
    thresh = THRESH_ANN if thresh is None else thresh
    obs = [g for g in window if not math.isnan(g)]
    if len(obs) < MIN_OBS:
        return 0, math.nan, len(obs)
    m = math.fsum(obs) / len(obs)
    if abs(m) * ANN_DAYS >= thresh:
        return (1 if m > 0 else -1), m, len(obs)
    return 0, m, len(obs)


def turnover(P, ovl, last):
    """|change of weighted position| per day (an entry is 1, a flip is 2), summed over coins, charged only inside each
    coin's overlap, plus the full liquidation of each coin on its last overlap day."""
    prev = np.zeros_like(P)
    prev[:, 1:] = P[:, :-1]
    T = (np.abs(P - prev) * ovl).sum(axis=0)
    for i, j in enumerate(last):
        if j >= 0:
            T[j] += abs(P[i, j])
    return T


def cost_unit(mult):
    """Fraction of notional per unit of |position change|: one entry or exit is two leg-sides."""
    return mult * (COST_BS_BP + COST_HL_BP) / 1e4


def halves_ann(x):
    """Annualised mean of the first ceil(n/2) and the last floor(n/2) defined days, chronologically."""
    v = x[np.isfinite(x)]
    n = len(v)
    mid = n - n // 2
    f = lambda a: float(a.mean() * ANN_DAYS) if len(a) else None  # noqa: E731
    return {"n_first": mid, "n_second": n - mid, "first_ann": f(v[:mid]), "second_ann": f(v[mid:])}


def top_share(x, k=TOP_N):
    """Sum of the k largest daily nets over the total, when the total is positive and there are at least k days."""
    v = x[np.isfinite(x)]
    total = float(v.sum()) if len(v) else 0.0
    if len(v) < k or total <= 0:
        return None
    return float(np.sort(v)[-k:].sum() / total)


def stats_block(x):
    """Annualised mean, Newey-West t (lag 10), halves and top-10-day share of a daily net series with NaN gaps."""
    x = np.asarray(x, dtype=float)
    v = x[np.isfinite(x)]
    n, mean, t = newey_west_t(x, NW_LAG)
    return {"n_days": int(len(v)), "net_ann": float(v.mean() * ANN_DAYS) if len(v) else None,
            "nw_lag": NW_LAG, "nw_t": None if not math.isfinite(t) else float(t),
            "halves": halves_ann(x), "top10_day_share": top_share(x)}


def decide(net1, net2, t2, half1_2x, half2_2x):
    """DATA_PASS: 2x net > 0 AND NW t >= 2 AND both 2x halves > 0. PARTIAL: not DATA_PASS and 1x net > 0. Else NULL."""
    pos = lambda v: v is not None and math.isfinite(v) and v > 0  # noqa: E731
    ok = (pos(net2) and t2 is not None and math.isfinite(t2) and t2 >= T_MIN and pos(half1_2x) and pos(half2_2x))
    if ok:
        return "DATA_PASS"
    return "PARTIAL" if pos(net1) else "NULL"


# --------------------------------------------------------------------------------------------------- measurement
def load_coin(blobs, coin, with_hl=True):
    bs_t, bs_v = parse_series(blobs[bs_rel(coin)], "time_unix", "funding_rate", 1.0, bs_rel(coin))
    bsum, bprints = aggregate(bs_t, bs_v, BS_PRINTS_PER_DAY)
    out = {"bs_sum": bsum, "bs_prints": bprints, "hl_sum": {}}
    if with_hl and hl_rel(coin) in blobs:
        hl_t, hl_v = parse_series(blobs[hl_rel(coin)], "time", "rate", 1000.0, hl_rel(coin))
        out["hl_sum"], _ = aggregate(hl_t, hl_v, HL_PRINTS_PER_DAY)
    return out


def evaluate(series, coins, start, end):
    """The whole rule on one sample. `series` is {coin: load_coin(...)}. Returns (summary dict, daily rows, coin rows)."""
    s0, s1 = day_num(start), day_num(end)
    n = s1 - s0 + 1
    k = len(coins)
    pre = TRAIL_DAYS
    G = np.full((k, n + pre), math.nan)           # index j+pre is day s0+j
    B = np.full((k, n), math.nan)
    H = np.full((k, n), math.nan)
    for i, c in enumerate(coins):
        for j in range(-pre, n):
            d = s0 + j
            b, h = series[c]["bs_sum"].get(d), series[c]["hl_sum"].get(d)
            if b and h and b[2] and h[2]:
                G[i, j + pre] = h[0] - b[0]
            if j >= 0:
                B[i, j] = b[0] if b and b[2] else math.nan
                H[i, j] = h[0] if h and h[2] else math.nan
    Gw = G[:, pre:]
    obs = np.isfinite(Gw)
    S = np.zeros((k, n))
    TM = np.full((k, n), math.nan)
    ovl = np.zeros((k, n), dtype=bool)
    last = []
    for i in range(k):
        idx = np.flatnonzero(obs[i])
        if len(idx) == 0:
            last.append(-1)
            continue
        ovl[i, idx[0]: idx[-1] + 1] = True
        last.append(int(idx[-1]))
        for j in range(idx[0], idx[-1] + 1):
            s, m, _ = signal_from(list(G[i, j: j + pre]))
            S[i, j], TM[i, j] = s, m
    Gz = np.where(obs, Gw, 0.0)
    earned_unit = S * Gz

    per_coin, coin_rows = {}, []
    for i, c in enumerate(coins):
        o = ovl[i]
        entry = {"overlap_days": int(o.sum()), "overlap_first": None, "overlap_last": None}
        if not o.any():
            per_coin[c] = entry
            continue
        first, lst = int(np.flatnonzero(o)[0]), last[i]
        entry["overlap_first"], entry["overlap_last"] = day_date(s0 + first).isoformat(), day_date(s0 + lst).isoformat()
        P1 = S[i: i + 1]
        costs = {}
        for m in COST_MULTS:
            T = turnover(P1 * o[None], o[None], [lst])
            x = np.where(o, earned_unit[i] - cost_unit(m) * T, math.nan)
            costs[f"{m}x"] = stats_block(x)
        gobs = o & obs[i]
        act = o & (S[i] != 0)
        act_obs = act & obs[i]
        bs_vals = [v for d, vs in series[c]["bs_prints"].items() if s0 + first <= d <= s0 + lst for v in vs]
        entry.update({
            "observed_days": int(gobs.sum()),
            "unobserved_days_in_overlap": int((o & ~obs[i]).sum()),
            "fraction_days_with_signal": float(act.sum() / o.sum()),
            "mean_abs_G_ann": float(np.abs(Gw[i][gobs]).mean() * ANN_DAYS) if gobs.any() else None,
            "mean_G_ann": float(Gw[i][gobs].mean() * ANN_DAYS) if gobs.any() else None,
            "mean_H_ann": float(np.nanmean(H[i][o]) * ANN_DAYS) if np.isfinite(H[i][o]).any() else None,
            "mean_B_ann": float(np.nanmean(B[i][o]) * ANN_DAYS) if np.isfinite(B[i][o]).any() else None,
            "sign_persistence": {"days": int(act_obs.sum()),
                                 "share": float((np.sign(Gw[i][act_obs]) == S[i][act_obs]).mean())
                                 if act_obs.any() else None},
            "bitstamp_zero_print_share": {"prints": len(bs_vals),
                                          "share": float(np.mean([v == 0.0 for v in bs_vals])) if bs_vals else None},
            "costs": costs,
        })
        per_coin[c] = entry
        for j in np.flatnonzero(o):
            coin_rows.append({"date": day_date(s0 + int(j)).isoformat(), "coin": c, "B": B[i, j], "H": H[i, j],
                              "G": Gw[i, j], "trailing_mean": TM[i, j], "S": int(S[i, j]),
                              "earned": earned_unit[i, j]})

    nact = (S != 0).sum(axis=0)
    w = 1.0 / np.maximum(SLOTS, nact)
    Pw = S * w[None, :]
    defined = ovl.any(axis=0)
    earned = (Pw * Gz).sum(axis=0)
    Tp = turnover(Pw, ovl, last)
    nets = {m: np.where(defined, earned - cost_unit(m) * Tp, math.nan) for m in COST_MULTS}
    act_pool = (S != 0) & obs
    pool_obs = ovl & obs
    zero_vals = []
    for i, c in enumerate(coins):
        if last[i] >= 0:
            first = int(np.flatnonzero(ovl[i])[0])
            zero_vals += [v for d, vs in series[c]["bs_prints"].items() if s0 + first <= d <= s0 + last[i] for v in vs]
    portfolio = {
        "n_days": int(defined.sum()),
        "coins_in_overlap": int(sum(1 for c in coins if per_coin[c]["overlap_days"] > 0)),
        "fraction_days_with_signal": float(((nact > 0) & defined).sum() / defined.sum()) if defined.any() else None,
        "mean_n_active": float(nact[defined].mean()) if defined.any() else None,
        "max_n_active": int(nact.max()) if n else 0,
        "mean_abs_G_ann_pooled": float(np.abs(Gw[pool_obs]).mean() * ANN_DAYS) if pool_obs.any() else None,
        "sign_persistence": {"days": int(act_pool.sum()),
                             "share": float((np.sign(Gw[act_pool]) == S[act_pool]).mean()) if act_pool.any() else None},
        "bitstamp_zero_print_share": {"prints": len(zero_vals),
                                      "share": float(np.mean([v == 0.0 for v in zero_vals])) if zero_vals else None},
        "costs": {f"{m}x": stats_block(nets[m]) for m in COST_MULTS},
    }
    daily = []
    for j in np.flatnonzero(defined):
        daily.append({"date": day_date(s0 + int(j)).isoformat(), "n_active": int(nact[j]), "weight": w[j],
                      "earned": earned[j], "turnover": Tp[j], "net_1x": nets[1][j], "net_2x": nets[2][j],
                      "net_3x": nets[3][j]})
    return {"portfolio": portfolio, "per_coin": per_coin}, daily, coin_rows


def build_summary(series, used, digest, block):
    primary, daily, coin_rows = evaluate(series, used, WINDOW_START, WINDOW_END)
    pc = primary["portfolio"]["costs"]
    decision = {
        "rule": ("DATA_PASS: portfolio 2x net > 0 AND Newey-West t (lag 10) >= 2 AND both 2x halves > 0; "
                 "PARTIAL: not DATA_PASS and 1x net > 0; else NULL"),
        "net_ann_1x": pc["1x"]["net_ann"], "net_ann_2x": pc["2x"]["net_ann"], "net_ann_3x": pc["3x"]["net_ann"],
        "nw_t_2x": pc["2x"]["nw_t"],
        "half_first_2x": pc["2x"]["halves"]["first_ann"], "half_second_2x": pc["2x"]["halves"]["second_ann"],
    }
    decision["outcome"] = decide(decision["net_ann_1x"], decision["net_ann_2x"], decision["nw_t_2x"],
                                 decision["half_first_2x"], decision["half_second_2x"])
    a_coins = [c for c in SAMPLE_A_COINS if c in used]
    sample_a, daily_a, coin_rows_a = evaluate(series, a_coins, SAMPLE_A_START, SAMPLE_A_END)
    summary = {
        "lane": LANE_NAME, "registry_id": REGISTRY, "method": METHOD, "trials": 1, "mode": "mechanism-screen",
        "question": ("Is the Hyperliquid-minus-Bitstamp daily funding gap persistent and large enough to cover costs "
                     "under R275's trailing sign rule, on funding only?"),
        "prereg_sha256": digest,
        "rule": {"window": [WINDOW_START.isoformat(), WINDOW_END.isoformat()],
                 "sample_a": [SAMPLE_A_START.isoformat(), SAMPLE_A_END.isoformat(), SAMPLE_A_COINS],
                 "seen_excluded": [d.isoformat() for d in SEEN_EXCLUDED], "trail_days": TRAIL_DAYS,
                 "min_obs": MIN_OBS, "threshold_ann": THRESH_ANN, "ann_days": ANN_DAYS,
                 "hl_prints_per_day": HL_PRINTS_PER_DAY, "bs_prints_per_day": BS_PRINTS_PER_DAY,
                 "cost_bp_per_leg_side": {"bitstamp": COST_BS_BP, "hyperliquid": COST_HL_BP},
                 "cost_multipliers": list(COST_MULTS), "round_trip_bp_1x": 2 * (COST_BS_BP + COST_HL_BP),
                 "slots": SLOTS, "weight": "1 / max(slots, n_active)", "nw_lag": NW_LAG, "top_n": TOP_N,
                 "t_min": T_MIN},
        "coins_used": used,
        "coins_skipped_no_hl_data": [c for c in COINS if c not in used],
        "primary": primary,
        "decision": decision,
        "sample_a": {"role": "reported only, not part of the decision", **sample_a},
        "inputs": block,
        "notes": [
            "Mechanism screen on funding only: no price leg, no basis risk, no margin, no borrow and no capacity.",
            "Bitstamp funding formula and the unit of funding_rate (fraction per 8 h) are unverified "
            "(bitstamp_verify.md section 1.4).",
            "Net values are fractions of one-leg notional per year (mean daily net x 365), not returns on capital.",
            "2026-12-01 .. 2026-12-06 are excluded as already looked at; no later day is read.",
        ],
    }
    return summary, daily, coin_rows, daily_a, coin_rows_a


# --------------------------------------------------------------------------------------------------------- output
def _clean(obj):
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        obj = float(obj)
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    return obj


DAILY_COLS = ["date", "n_active", "weight", "earned", "turnover", "net_1x", "net_2x", "net_3x"]
COIN_COLS = ["sample", "date", "coin", "B", "H", "G", "trailing_mean", "S", "earned"]


def _write_csv(path, cols, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if isinstance(r.get(k), float) and not math.isfinite(r[k]) else r.get(k, ""))
                        for k in cols})


def write_outputs(layout, summary, daily, coin_rows, coin_rows_a):
    """Write to a sibling temporary directory and rename it into place. Refuses to replace an existing results/."""
    if layout.results.exists():
        raise GapError(f"{layout.results} exists: the lane is a single run")
    tmp = Path(tempfile.mkdtemp(prefix="results.tmp.", dir=layout.lane))
    try:
        (tmp / "summary.json").write_text(json.dumps(_clean(summary), indent=1, allow_nan=False) + "\n")
        _write_csv(tmp / "portfolio_daily.csv", DAILY_COLS, daily)
        _write_csv(tmp / "coin_days.csv", COIN_COLS,
                   [{"sample": "primary", **r} for r in coin_rows] + [{"sample": "A", **r} for r in coin_rows_a])
        if layout.results.exists():
            raise GapError(f"{layout.results} appeared during the run")
        os.rename(tmp, layout.results)
    except BaseException:
        for p in tmp.glob("*"):
            p.unlink()
        tmp.rmdir()
        raise


def run_pipeline(layout, hook=None):
    """verify -> measure -> verify again -> write. `hook(stage)` is a test seam called between measure and re-verify."""
    if layout.results.exists():
        raise GapError(f"{layout.results} exists: the lane is a single run")
    digest, block, blobs, used = verify_before(layout)
    log(f"PREREG verified {digest[:12]}; {len(block)} pinned inputs match; coins {len(used)}/{len(COINS)}")
    series = {c: load_coin(blobs, c) for c in used}
    summary, daily, coin_rows, daily_a, coin_rows_a = build_summary(series, used, digest, block)
    if hook is not None:
        hook("after_measure")
    verify_after(layout, digest, block, used)
    log("second verification passed; writing results")
    write_outputs(layout, summary, daily, coin_rows, coin_rows_a)
    return summary


def print_inputs(layout):
    """sha256 lines for the PREREG inputs block, from the files as they are now (hashes only, no statistic)."""
    rels = list(BASE_PINS)
    rels += sorted(str(p.relative_to(layout.root)) for p in (layout.root / BS_REL).glob("*.csv"))
    rels += sorted(str(p.relative_to(layout.root)) for p in (layout.root / HL_REL).glob("*.csv"))
    for rel in rels:
        p = layout.root / rel
        print(f"{sha256_file(p)}  {rel}" if p.is_file() else f"# MISSING {rel}")


# ------------------------------------------------------------------------------- synthetic selftest ( /tmp only )
def _check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _close(a, b, tol=1e-12):
    return a is not None and b is not None and abs(a - b) <= tol


def synth_hl(day_values, jitter_ms=0):
    """Hourly HL rows (time ms, rate, premium) for {day: H_d}: 24 prints of H_d / 24 at (d-1)+1h .. d."""
    rows = []
    for d, h in sorted(day_values.items()):
        for k in range(1, 25):
            rows.append([((d - 1) * DAY_S + k * HOUR_S) * 1000 + jitter_ms, h / 24.0, 0.0])
    return rows


def synth_bs(day_values, jitter_s=0):
    """8-hourly Bitstamp rows for {day: B_d}: 3 prints of B_d / 3 at (d-1)+8h, +16h, +24h."""
    rows = []
    for d, b in sorted(day_values.items()):
        for k in (1, 2, 3):
            t = (d - 1) * DAY_S + k * 8 * HOUR_S + jitter_s
            rows.append(["x-perp", t, "", b / 3.0])
    return rows


def _blob(header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue().encode()


def _series_from(h_days, b_days, hjit=0, bjit=0):
    blobs = {bs_rel("AAA"): _blob(["contract", "time_unix", "time_utc", "funding_rate"], synth_bs(b_days, bjit)),
             hl_rel("AAA"): _blob(["time", "rate", "premium"], synth_hl(h_days, hjit))}
    return {"AAA": load_coin(blobs, "AAA")}


def _make_root(root, coin_pairs, skipped=(), tamper_manifest=False, man_start=None, man_end=None):
    """A synthetic repo under `root`: stand-in code files, Bitstamp CSVs for every coin, HL CSVs for `coin_pairs`,
    both manifests and a frozen PREREG whose inputs block pins them. Returns the Layout."""
    root = Path(root)
    lay = Layout(root)

    def put(rel, data):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode())

    for rel in ["scripts/fetch_hl_funding_bitstamp.py", "scripts/run_bitstamp_gap.py", "lab/stats.py", "lab/prereg.py"]:
        put(rel, f"# stand-in for {rel}\n")
    put("data/bitstamp_perps/manifest.json", "{}\n")
    start = day_num(date(2025, 11, 1))
    n_days = day_num(date(2025, 12, 31)) - start + 1
    hl_files = {}
    for c in COINS:
        d = {start + j: 0.0004 for j in range(n_days)}
        put(bs_rel(c), _blob(["contract", "time_unix", "time_utc", "funding_rate"], synth_bs({k: 0.0001 for k in d})))
        if c in coin_pairs:
            data = _blob(["time", "rate", "premium"], synth_hl(d))
            put(hl_rel(c), data)
            hl_files[f"{c}.csv"] = {"rows": 24 * n_days, "sha256": sha256_bytes(data)}
    man = {"start": man_start or SAMPLE_START_MANIFEST, "end_exclusive": man_end or END_MANIFEST, "files": hl_files,
           "skipped_no_hl_data": [c for c in COINS if c not in coin_pairs] if not skipped else list(skipped),
           "failures": []}
    if tamper_manifest:
        man["failures"] = [{"coin": "X"}]
    put("data/bitstamp_gap/hl_funding/manifest.json", json.dumps(man, indent=1) + "\n")
    rels = list(BASE_PINS) + [bs_rel(c) for c in COINS] + [hl_rel(c) for c in COINS if c in coin_pairs]
    lines = "\n".join(f"{sha256_file(root / r)}  {r}" for r in rels)
    put(PREREG_REL, f"# PREREG synthetic\n\n```inputs\n{lines}\n```\n")
    prereg.freeze(lay.prereg)
    (root / "experiments" / LANE_NAME).mkdir(parents=True, exist_ok=True)
    return lay


def _dir_snapshot(p):
    p = Path(p)
    if not p.exists():
        return None
    return sorted((str(x.relative_to(p)), x.stat().st_mtime_ns, x.stat().st_size) for x in p.rglob("*"))


def selftest():  # noqa: C901 - one long list of pinned constants
    """Synthetic fixtures under /tmp only. Never reads data/ or writes the lane's results/ (L-08: every decision
    constant has a boundary fixture; each block below names the constant it pins)."""
    tmp = Path(tempfile.mkdtemp(prefix="bitstamp_gap_selftest_", dir="/tmp"))
    log(f"synthetic fixtures: {tmp}")
    repo_before = {p: _dir_snapshot(ROOT / p) for p in ("experiments/bitstamp_gap_v1/results", "data/bitstamp_gap",
                                                       "data/bitstamp_perps")}

    # 0) constants written in the PREREG
    _check((TRAIL_DAYS, MIN_OBS, THRESH_ANN, ANN_DAYS, NW_LAG, SLOTS, TOP_N, T_MIN) == (14, 10, 0.05, 365, 10, 10, 10, 2.0),
           "decision constants differ from the PREREG")
    _check((COST_BS_BP, COST_HL_BP, COST_MULTS) == (2.0, 4.5, (1, 2, 3)), "cost constants differ from the PREREG")
    _check((HL_PRINTS_PER_DAY, BS_PRINTS_PER_DAY) == (24, 3), "prints-per-day constants differ")
    _check((WINDOW_START, WINDOW_END, SAMPLE_A_START, SAMPLE_A_END) ==
           (date(2025, 12, 5), date(2026, 11, 30), date(2025, 2, 22), date(2025, 12, 4)), "window constants differ")
    _check(SEEN_EXCLUDED[0] == date(2026, 12, 1) and SEEN_EXCLUDED[-1] == date(2026, 12, 6) and len(SEEN_EXCLUDED) == 6,
           "seen exclusion differs")
    _check(all(d > WINDOW_END for d in SEEN_EXCLUDED), "a seen day lies inside the window")
    _check(COINS == ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO", "ASTER"]
           and SAMPLE_A_COINS == COINS[:4], "coin lists differ")
    _check(abs(2 * (COST_BS_BP + COST_HL_BP) - 13.0) < 1e-12, "1x round trip is not 13 bp")
    _check(cost_unit(1) == 6.5e-4 and cost_unit(2) == 13e-4 and cost_unit(3) == 19.5e-4, "cost_unit wrong")
    log("constants ok")

    # 1) clock: hour rounding, (d-1, d] attribution, exact boundary prints
    d0 = day_num(date(2026, 1, 10))
    mid = d0 * DAY_S
    _check(round_hour_s(mid + 1799) == mid and round_hour_s(mid + 1800) == mid + HOUR_S and round_hour_s(mid - 1800) == mid,
           "hour rounding boundary wrong (half up)")
    _check(round_hour_s(mid + 1) == mid and round_hour_s(mid - 1) == mid, "one second of jitter must not move a print")
    _check(day_of(mid) == d0 and day_of(mid + HOUR_S) == d0 + 1 and day_of(mid - HOUR_S) == d0,
           "(d-1, d] attribution wrong: 00:00 belongs to the day it ends")
    _check(day_of(mid - DAY_S) == d0 - 1 and day_of(mid - DAY_S + 1) == d0, "left edge of (d-1, d] must be open")
    # a print at exactly d-1 is excluded from d, a print at d included; jitter on either side keeps the day
    sums, _ = aggregate([mid - DAY_S, mid - DAY_S + 8 * HOUR_S, mid - DAY_S + 16 * HOUR_S, mid], [9.0, 1.0, 2.0, 4.0], 3)
    _check(sums[d0] == (7.0, 3, True) and sums[d0 - 1][1] == 1, "print at d-1 not excluded / print at d not included")
    sums, _ = aggregate([mid - 16 * HOUR_S + 1, mid - 8 * HOUR_S - 1, mid + 1], [1.0, 2.0, 4.0], 3)
    _check(sums[d0] == (7.0, 3, True), "second-level jitter moved a print to another day")
    log("clock ok")

    # 2) observed-day rules: exactly 3 Bitstamp and 24 HL prints on distinct hours
    for n_bs, ok in ((2, False), (3, True), (4, False)):
        times = [mid - 8 * HOUR_S * k for k in range(min(n_bs, 3))] + ([mid - 4 * HOUR_S] if n_bs == 4 else [])
        s, _ = aggregate(times, [1.0] * len(times), 3)
        _check(s[d0][1] == n_bs and s[d0][2] is ok, f"Bitstamp {n_bs} prints: observed should be {ok}")
    for n_hl, ok in ((23, False), (24, True), (25, False)):
        times = [mid - k * HOUR_S for k in range(min(n_hl, 24))] + ([mid - 600] if n_hl == 25 else [])
        s, _ = aggregate(times, [1.0] * len(times), 24)
        _check(s[d0][1] == n_hl and s[d0][2] is ok, f"HL {n_hl} prints: observed should be {ok}")
    s, _ = aggregate([mid - k * HOUR_S for k in range(23)] + [mid - 22 * HOUR_S + 1], [1.0] * 24, 24)
    _check(s[d0][1] == 24 and s[d0][2] is False, "24 prints on 23 distinct hours must be unobserved")
    _check(math.isnan(s[d0][0]), "an unobserved day must have NaN sum, not a partial sum")
    log("observed-day rules ok")

    # 3) trailing signal: 14-day window, minimum 10 observed days, 5 %/yr threshold with >=, sign, G = H - B
    nan = math.nan
    s, m, n = signal_from([0.001] * 10 + [nan] * 4)
    _check((s, n) == (1, 10) and _close(m, 0.001), "10 observed days must give a signal")
    _check(signal_from([0.001] * 9 + [nan] * 5)[0] == 0 and signal_from([0.001] * 9 + [nan] * 5)[2] == 9, "9 observed days must be flat")
    _check(signal_from([-0.001] * 14)[0] == -1, "negative mean must short the signal (-1)")
    g = 0.05 / ANN_DAYS
    _check(signal_from([g * 1.0001] * 14)[0] == 1 and signal_from([g * 0.9999] * 14)[0] == 0, "5 %/yr threshold misplaced")
    _check(signal_from([-g * 1.0001] * 14)[0] == -1 and signal_from([-g * 0.9999] * 14)[0] == 0, "threshold not symmetric")
    gm = signal_from([g] * 14)[1]
    _check(signal_from([g] * 14, thresh=abs(gm) * ANN_DAYS)[0] == 1, "|mean| * 365 == threshold must be a signal (>=)")
    _check(signal_from([g] * 14, thresh=math.nextafter(abs(gm) * ANN_DAYS, 1.0))[0] == 0, "just above the threshold must be flat")
    _check(signal_from([0.01, -0.01] * 7)[0] == 0 and signal_from([0.0] * 14)[0] == 0, "zero mean must be flat")
    # window is exactly days d-14 .. d-1: a huge value on d-15 or on d must not matter, d-14 and d-1 must
    start = date(2026, 1, 20)
    ds = day_num(start)
    h_days = {ds + j: 0.0 for j in range(-20, 6)}
    b_days = {ds + j: 0.0 for j in range(-20, 6)}
    for j in range(-14, 0):
        h_days[ds + j] = 0.0005                                   # 18.25 %/yr, so S = +1
    h_days[ds - 15] = -10.0                                       # outside the window: must be ignored
    h_days[ds] = -10.0                                            # same day: must be ignored (no look-ahead)
    ser = _series_from(h_days, b_days)
    res, daily, rows = evaluate(ser, ["AAA"], start, start)
    _check(rows[0]["S"] == 1 and _close(rows[0]["trailing_mean"], 0.0005), "trailing window is not exactly d-14..d-1")
    _check(_close(rows[0]["G"], -10.0) and _close(rows[0]["earned"], -10.0), "position must earn S_d * G_d with G = H - B")
    h_days[ds - 14] = -10.0                                       # first day of the window must matter
    res, daily, rows = evaluate(_series_from(h_days, b_days), ["AAA"], start, start)
    _check(abs(rows[0]["trailing_mean"] - (13 * 0.0005 - 10.0) / 14) < 1e-12, "day d-14 must be inside the trailing window")
    h_days[ds - 14] = 0.0005
    h_days[ds - 1] = -10.0                                        # last day of the window must matter
    res, daily, rows = evaluate(_series_from(h_days, b_days), ["AAA"], start, start)
    _check(abs(rows[0]["trailing_mean"] - (13 * 0.0005 - 10.0) / 14) < 1e-12, "day d-1 must be inside the trailing window")
    # gap sign: Bitstamp above Hyperliquid -> G < 0 -> S = -1 and the position earns |G|
    h2 = {ds + j: 0.0 for j in range(-20, 3)}
    b2 = {ds + j: 0.001 for j in range(-20, 3)}
    res, daily, rows = evaluate(_series_from(h2, b2), ["AAA"], start, start)
    _check(rows[0]["S"] == -1 and _close(rows[0]["G"], -0.001) and _close(rows[0]["earned"], 0.001), "gap sign / orientation wrong")
    log("signal ok")

    # 4) cost, flips, weights, portfolio net: hand-computed fixture on one coin, two days of position
    # turnover is pinned directly (entry 1, exit 1, flip 2), then a constant-gap fixture is hand-computed.
    P = np.array([[0.0, 1.0, 1.0, -1.0, 0.0, 0.0]])
    ovl = np.ones((1, 6), dtype=bool)
    T = turnover(P, ovl, [5])
    _check(list(T) == [0.0, 1.0, 0.0, 2.0, 1.0, 0.0], f"turnover wrong (entry 1, flip 2, exit 1): {T}")
    Pe = np.array([[1.0, 1.0]])
    _check(list(turnover(Pe, np.ones((1, 2), dtype=bool), [1])) == [1.0, 1.0], "initial entry and final liquidation must be charged")
    # an unobserved or non-overlap day does not charge; liquidation lands on the last overlap day
    Pn = np.array([[0.0, 1.0, 1.0, 0.0]])
    on = np.array([[False, True, True, False]])
    _check(list(turnover(Pn, on, [2])) == [0.0, 1.0, 1.0, 0.0], "turnover must stay inside the overlap and liquidate on its last day")
    # constant gap: 1 coin, +1 for the whole sample -> net = earned - (entry + exit) at 6.5 bp * mult, weight 1/10
    ds2 = day_num(date(2026, 3, 1))
    days = list(range(-14, 20))
    ser = _series_from({ds2 + j: 0.0008 for j in days}, {ds2 + j: 0.0 for j in days})
    res, daily, rows = evaluate(ser, ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    _check(len(daily) == 10 and all(r["n_active"] == 1 for r in daily), "10-day fixture not fully active")
    _check(all(abs(r["weight"] - 0.1) < 1e-15 for r in daily), "weight with 1 active coin must be 1/10 (slots)")
    for r in daily:
        _check(abs(r["earned"] - 0.1 * 0.0008) < 1e-15, "portfolio earned must be weight * S * G")
    tot = {m: sum(r[f"net_{m}x"] for r in daily) for m in COST_MULTS}
    for m in COST_MULTS:
        want = 10 * 0.1 * 0.0008 - 0.1 * 2 * m * 6.5e-4        # one entry + one exit at weight 1/10
        _check(abs(tot[m] - want) < 1e-12, f"{m}x net wrong: {tot[m]} vs {want}")
    pc = res["per_coin"]["AAA"]["costs"]
    for m in COST_MULTS:
        want = (10 * 0.0008 - 2 * m * 6.5e-4) / 10 * ANN_DAYS
        _check(abs(pc[f"{m}x"]["net_ann"] - want) < 1e-9, f"per-coin {m}x annualised net wrong")
    _check(_close(res["portfolio"]["costs"]["2x"]["net_ann"], tot[2] / 10 * ANN_DAYS, 1e-9), "annualisation x365 wrong")
    # weight is 1/n_active only above the slot count: 11 coins active -> 1/11, 10 -> 1/10
    k = 11
    ser11 = {}
    for i in range(k):
        ser11[f"C{i}"] = _series_from({ds2 + j: 0.0008 for j in days}, {ds2 + j: 0.0 for j in days})["AAA"]
    res11, daily11, _ = evaluate(ser11, list(ser11), date(2026, 3, 1), date(2026, 3, 3))
    _check(all(r["n_active"] == 11 and abs(r["weight"] - 1 / 11) < 1e-15 for r in daily11), "11 active must weigh 1/11")
    _check(abs(daily11[0]["earned"] - 11 * (1 / 11) * 0.0008) < 1e-15, "equal weight across 11 active coins wrong")
    ser10 = {f"C{i}": ser11[f"C{i}"] for i in range(10)}
    res10, daily10, _ = evaluate(ser10, list(ser10), date(2026, 3, 1), date(2026, 3, 3))
    _check(all(abs(r["weight"] - 0.1) < 1e-15 for r in daily10), "10 active must weigh 1/10")
    log("cost, turnover and weight ok")

    # 5) window edges: days outside [start, end] never enter the sample, pre-window days feed only the trailing mean
    res, daily, _ = evaluate(ser, ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    _check(daily[0]["date"] == "2026-03-01" and daily[-1]["date"] == "2026-03-10", "window edges wrong")
    _check(WINDOW_END + timedelta(days=1) in SEEN_EXCLUDED, "seen exclusion must start the day after the window")

    # 6) statistics: Newey-West lag 10 (independent implementation), halves split, top-10 share, annualised mean
    rng = np.random.default_rng(549)
    x = np.cumsum(rng.normal(0, 1e-4, 41)) * 0.1 + 2e-4
    sb = stats_block(x)

    def nw(x, lag):
        z = x - x.mean()
        s = float(z @ z)
        for l in range(1, lag + 1):
            s += 2.0 * (1.0 - l / (lag + 1.0)) * float(z[l:] @ z[:-l])
        return x.mean() / (math.sqrt(s) / len(x))

    _check(abs(sb["nw_t"] - nw(x, 10)) < 1e-9 and abs(sb["nw_t"] - nw(x, 9)) > 1e-6 and abs(sb["nw_t"] - nw(x, 11)) > 1e-6,
           "Newey-West lag is not exactly 10")
    _check(sb["nw_lag"] == 10 and abs(sb["net_ann"] - x.mean() * 365) < 1e-12, "net_ann is not mean * 365")
    h = halves_ann(np.arange(1.0, 8.0))                         # n = 7: first 4, second 3
    _check((h["n_first"], h["n_second"]) == (4, 3) and abs(h["first_ann"] - 2.5 * 365) < 1e-9
           and abs(h["second_ann"] - 6.0 * 365) < 1e-9, "halves must split ceil(n/2) / floor(n/2)")
    h = halves_ann(np.array([1.0, 1.0, math.nan, 3.0, 3.0]))
    _check((h["n_first"], h["n_second"]) == (2, 2) and abs(h["second_ann"] - 3 * 365) < 1e-9, "NaN days must not count in halves")
    ts = np.array([10.0] + [1.0] * 9 + [-1.0, 0.5])             # 12 days, total 18.5, ten largest sum to 19
    _check(abs(top_share(ts) - 19.0 / 18.5) < 1e-12, "top-10 share must be the ten largest days over the total")
    t11 = np.array([5.0] * 10 + [1.0])
    _check(abs(top_share(t11) - 50.0 / 51.0) < 1e-12, "top-10 share of 11 days wrong")
    _check(top_share(np.array([1.0] * 9)) is None and top_share(np.array([-1.0] * 12)) is None, "top-10 share guards wrong")
    _check(abs(top_share(np.array([1.0] * 10)) - 1.0) < 1e-12, "exactly 10 days must give a share")
    _check(top_share(np.array([1.0] * 5 + [-1.0] * 5)) is None, "a zero total has no top-10 share")
    log("statistics ok")

    # 7) decision boundaries (1x > 0, 2x > 0, t >= 2, both halves > 0)
    D = decide
    _check(D(0.1, 0.05, 2.0, 0.01, 0.01) == "DATA_PASS", "t exactly 2.0 must pass")
    _check(D(0.1, 0.05, 1.9999999, 0.01, 0.01) == "PARTIAL", "t just below 2 must not pass")
    _check(D(0.1, 1e-12, 3.0, 0.01, 0.01) == "DATA_PASS" and D(0.1, 0.0, 3.0, 0.01, 0.01) == "PARTIAL", "2x net must be strictly > 0")
    _check(D(0.1, 0.05, 3.0, 0.0, 0.01) == "PARTIAL" and D(0.1, 0.05, 3.0, 0.01, 0.0) == "PARTIAL", "each half must be strictly > 0")
    _check(D(0.1, 0.05, 3.0, -0.01, 0.01) == "PARTIAL", "a negative half must fail")
    _check(D(1e-12, -0.01, 3.0, 0.01, 0.01) == "PARTIAL" and D(0.0, -0.01, 3.0, 0.01, 0.01) == "NULL", "1x net must be strictly > 0")
    _check(D(0.1, 0.05, None, 0.01, 0.01) == "PARTIAL" and D(0.1, 0.05, math.nan, 0.01, 0.01) == "PARTIAL", "undefined t must fail")
    _check(D(None, None, None, None, None) == "NULL" and D(-1, -2, -3, -1, -1) == "NULL", "empty or negative must be NULL")
    log("decision ok")

    # 8) diagnostics: sign persistence (zero G is a miss), signal fraction, zero-print share, |G|, gap days
    days = list(range(-14, 12))
    hh = {ds2 + j: 0.0008 for j in days}
    bb = {ds2 + j: 0.0 for j in days}
    hh[ds2 + 3] = -0.0008                                       # sign flips against the position
    hh[ds2 + 4] = 0.0                                           # G == 0 is not a match
    res, daily, rows = evaluate(_series_from(hh, bb), ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    sp = res["per_coin"]["AAA"]["sign_persistence"]
    _check(sp["days"] == 10 and abs(sp["share"] - 0.8) < 1e-12, f"sign persistence must be 8/10, got {sp}")
    sp = res["portfolio"]["sign_persistence"]
    _check(sp["days"] == 10 and abs(sp["share"] - 0.8) < 1e-12, f"pooled sign persistence must be 8/10, got {sp}")
    _check(abs(res["portfolio"]["mean_abs_G_ann_pooled"] - 9 * 0.0008 / 10 * 365) < 1e-9, "pooled mean |G| wrong")
    _check(res["per_coin"]["AAA"]["fraction_days_with_signal"] == 1.0, "signal fraction wrong")
    _check(abs(res["per_coin"]["AAA"]["mean_abs_G_ann"] - (8 * 0.0008 + 0.0008 + 0.0) / 10 * 365) < 1e-9, "mean |G| annualised wrong")
    bz = {ds2 + j: 0.0 for j in days}
    bz[ds2 + 5] = 0.0003
    bz[ds2 + 7] = -0.0003                                       # a negative print is not a zero print
    res, _, _ = evaluate(_series_from(hh, bz), ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    z = res["per_coin"]["AAA"]["bitstamp_zero_print_share"]
    _check(z["prints"] == 30 and abs(z["share"] - 24 / 30) < 1e-12, f"zero-print share must be 24/30 (6 non-zero prints): {z}")
    zp = res["portfolio"]["bitstamp_zero_print_share"]
    _check(zp["prints"] == 30 and abs(zp["share"] - 24 / 30) < 1e-12, f"pooled zero-print share wrong: {zp}")
    # a day with a missing print breaks the observation and leaves a gap, not a zero
    hg = dict(hh)
    del hg[ds2 + 6]
    res, daily, rows = evaluate(_series_from(hg, bb), ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    _check(res["per_coin"]["AAA"]["unobserved_days_in_overlap"] == 1 and res["per_coin"]["AAA"]["observed_days"] == 9,
           "a missing HL day must be unobserved")
    r6 = next(r for r in rows if r["date"] == "2026-03-07")
    _check(r6["earned"] == 0.0 and r6["S"] == 1, "an unobserved day earns nothing but keeps the position")
    # a flat signal day: half-threshold gap never trades
    fl = _series_from({ds2 + j: 0.00005 for j in days}, {ds2 + j: 0.0 for j in days})
    res, daily, _ = evaluate(fl, ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    _check(res["portfolio"]["fraction_days_with_signal"] == 0.0 and all(r["net_2x"] == 0.0 for r in daily), "below-threshold gap must be flat and free")
    # hour-level jitter on both venues does not change a day
    j1 = _series_from({ds2 + j: 0.0008 for j in days}, {ds2 + j: 0.0 for j in days}, hjit=10, bjit=1)
    r1, d1, _ = evaluate(j1, ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    _check(abs(sum(r["earned"] for r in d1) - 10 * 0.1 * 0.0008) < 1e-12, "millisecond jitter on HL prints changed the sums")
    log("diagnostics ok")

    # 9) L-01 / L-02: verification covers the exact files, is repeated after the measurement, and a failure writes nothing
    lay = _make_root(tmp / "repo_ok", ["BTC", "ETH", "SOL"])
    summary = run_pipeline(lay)
    _check((lay.results / "summary.json").exists() and (lay.results / "portfolio_daily.csv").exists()
           and (lay.results / "coin_days.csv").exists(), "result files not written")
    _check(summary["coins_used"] == ["BTC", "ETH", "SOL"] and "DOGE" in summary["coins_skipped_no_hl_data"], "skipped coins not reported")
    _check(summary["trials"] == 1 and summary["registry_id"] == "R549" and summary["method"] == "M573", "ids wrong")
    _check(not list(lay.lane.glob("results.tmp.*")), "temporary results directory left behind")
    try:
        run_pipeline(lay)
        _check(False, "a second run must refuse to replace results/")
    except GapError:
        pass
    # (a) a file edited AFTER verify_before and before verify_after -> nothing written
    lay = _make_root(tmp / "repo_after", ["BTC", "ETH"])
    victim = lay.root / hl_rel("BTC")

    def corrupt(stage):
        victim.write_bytes(victim.read_bytes() + b"1,1,1\n")

    try:
        run_pipeline(lay, hook=corrupt)
        _check(False, "a post-measurement edit must stop the run")
    except GapError as e:
        _check("sha256" in str(e), f"unexpected error {e}")
    _check(not lay.results.exists() and not list(lay.lane.glob("results.tmp.*")), "failed second check must write nothing")
    # (b) a file edited BEFORE the run (the audit's L-01 repro: a file the run reads but the old check did not hash)
    lay = _make_root(tmp / "repo_before", ["BTC"])
    (lay.root / bs_rel("ETH")).write_bytes((lay.root / bs_rel("ETH")).read_bytes() + b"x,1,,1\n")
    try:
        run_pipeline(lay)
        _check(False, "an edited Bitstamp CSV must be refused")
    except GapError:
        pass
    _check(not lay.results.exists(), "refused run wrote results")
    # (c) PREREG edited after freeze, a symlinked input, a path outside the repo, a missing pin, bad lines
    lay = _make_root(tmp / "repo_prereg", ["BTC"])
    lay.prereg.write_text(lay.prereg.read_text() + "\nedited\n")
    try:
        run_pipeline(lay)
        _check(False, "an edited PREREG must be refused")
    except prereg.PreregError:
        pass
    lay = _make_root(tmp / "repo_link", ["BTC"])
    real = lay.root / bs_rel("ETH")
    keep = real.read_bytes()
    elsewhere = tmp / "elsewhere.csv"
    elsewhere.write_bytes(keep)
    real.unlink()
    real.symlink_to(elsewhere)
    try:
        run_pipeline(lay)
        _check(False, "a symlinked input must be refused")
    except GapError as e:
        _check("symlink" in str(e), str(e))
    lay = _make_root(tmp / "repo_parentlink", ["BTC"])
    d_hl = lay.root / HL_REL
    moved = tmp / "moved_hl"
    d_hl.rename(moved)
    d_hl.symlink_to(moved)
    try:
        run_pipeline(lay)
        _check(False, "a symlinked parent directory leaving the repo must be refused")
    except GapError as e:
        _check("outside" in str(e), str(e))
    for kw in ({"man_start": "2025-02-07T00:00:01Z"}, {"man_end": "2026-11-30T23:00:00Z"}):
        lay = _make_root(tmp / ("repo_cov_" + next(iter(kw))), ["BTC"], **kw)
        try:
            run_pipeline(lay)
            _check(False, f"an HL manifest not covering the PREREG window must be refused: {kw}")
        except GapError as e:
            _check("does not cover" in str(e), str(e))
    lay = _make_root(tmp / "repo_cov_ok", ["BTC"], man_start="2025-02-07T00:00:00Z", man_end="2026-12-01T00:00:00Z")
    run_pipeline(lay)
    lay = _make_root(tmp / "repo_nopin", ["BTC", "ETH"])
    text = lay.prereg.read_text()
    side = prereg.sidecar(lay.prereg)
    keep_line = [ln for ln in text.splitlines() if ln.endswith(hl_rel("ETH"))][0]
    side.unlink()
    lay.prereg.write_text(text.replace(keep_line + "\n", ""))
    prereg.freeze(lay.prereg)
    try:
        run_pipeline(lay)
        _check(False, "an HL coin that is neither pinned nor skipped must be refused")
    except GapError as e:
        _check("ETH" in str(e), str(e))
    for bad in ("abc  scripts/x.py", f"{'0' * 64}  /etc/passwd", f"{'0' * 64}  ../x", f"{'0' * 64}  a/./b",
                f"{'0' * 64} a"):
        try:
            parse_block(f"```inputs\n{bad}\n```")
            _check(False, f"bad inputs line accepted: {bad!r}")
        except GapError:
            pass
    try:
        parse_block(f"```inputs\n{'0' * 64}  a\n{'1' * 64}  a\n```")
        _check(False, "duplicate path accepted")
    except GapError:
        pass
    lay = _make_root(tmp / "repo_fail", ["BTC"], tamper_manifest=True)
    try:
        run_pipeline(lay)
        _check(False, "a manifest with failures must be refused")
    except GapError:
        pass
    # (d) the real entry point has no --data / --out and refuses unknown flags
    for flag in ("--data", "--out"):
        try:
            _parse_args([flag, "/tmp/x"])
            _check(False, f"{flag} must not exist")
        except SystemExit:
            pass
    log("verification before and after ok; failed second check writes nothing; no --data/--out")

    # 10) the selftest left the repository's data and results untouched
    for p, snap in repo_before.items():
        _check(_dir_snapshot(ROOT / p) == snap, f"selftest changed {p}")
    log("SELFTEST PASS (synthetic fixtures only; no real data read, nothing written under the repository)")
    return True


def _parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true", help="synthetic fixtures under /tmp only; no real data")
    ap.add_argument("--print-inputs", action="store_true", help="print sha256 lines for the PREREG inputs block")
    return ap.parse_args(argv)


def main(argv=None):
    a = _parse_args(argv)
    if a.selftest:
        try:
            selftest()
        except Exception as e:  # noqa: BLE001 - the selftest must report failure plainly
            log(f"SELFTEST FAIL: {type(e).__name__}: {e}")
            raise
        return 0
    if a.print_inputs:
        print_inputs(Layout(ROOT))
        return 0
    summary = run_pipeline(Layout(ROOT))
    d = summary["decision"]
    log(f"{REGISTRY} {d['outcome']}: net ann 1x {d['net_ann_1x']} 2x {d['net_ann_2x']} 3x {d['net_ann_3x']}, "
        f"NW t(2x) {d['nw_t_2x']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
