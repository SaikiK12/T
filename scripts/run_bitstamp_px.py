"""R550 bitstamp_px_v1 (method M574): R549's funding-gap trade WITH price legs. A MECHANISM screen, not a trading verdict.

R549 asked whether the Hyperliquid-minus-Bitstamp daily funding gap G_d = H_d - B_d covers costs under a trailing sign
rule (funding only). This lane keeps that signal, those 13 coins, the 10 slots, the weights and the 6.5 bp cost
exactly as R549 and adds the price legs the funding-only screen left out: with S_d = +1 (long Bitstamp, short
Hyperliquid) the price P&L of axis day d is (P_B(d)/P_B(d-1) - 1) - (P_H(d)/P_H(d-1) - 1) per unit of one-leg notional,
simple returns, the two legs at equal notional rebalanced to the same notional every day (the drift of the two notionals
and the cost of that daily rebalancing are NOT modelled); S_d = -1 earns the negative. Total daily earned = S_d * G_d +
the price leg.

PRIMARY missing-price rule: a coin-day whose price leg is missing (any of P_B(d), P_B(d-1), P_H(d), P_H(d-1) is missing,
which includes a Bitstamp day with no bar) earns NOTHING, neither funding nor price; the position and the costs are
unchanged. The earlier rule (zero price leg, funding kept) is reported only, as missing_price_variants.
keep_funding_on_missing_price at 1x, 2x and 3x.

Price at axis day d 00:00 UTC is the CLOSE of the daily bar that OPENED on d-1 (it closes at d 00:00). The bar opened on
2026-11-30 is axis day 2026-12-01 (seen-excluded) and is never read.

Frozen rules: experiments/bitstamp_px_v1/PREREG.md. The signal and cost engine is scripts/run_bitstamp_gap.py (R549,
hash-pinned there): this runner executes the EXACT BYTES it just hash-verified from the PREREG inputs block (nothing is
imported from disk after the check) and never edits it. Inputs (read only, never written):
  data/bitstamp_perps/funding/<coin>usd-perp.csv, data/bitstamp_perps/manifest.json    (R549, read in place)
  data/bitstamp_gap/hl_funding/<COIN>.csv, manifest.json                              (R549)
  data/bitstamp_px/{bitstamp,hyperliquid}/<COIN>.csv, manifest.json                   (scripts/fetch_bitstamp_hl_prices.py)

Audit lessons built in (docs/reviews/room_20261204/audit_new_code.md):
  L-01  every file listed in the PREREG inputs block (code, funding, prices, manifests) is hashed and the measurement
        parses those exact bytes; the real run has no --data/--out flags; symlinks and paths leaving the repo are
        refused.
  L-02  all pins and the PREREG are verified BEFORE and AFTER the measurement; results go to a temporary directory
        renamed into place only after the second check passes.
  L-08  --selftest pins every decision constant with boundary fixtures; tests/test_run_bitstamp_px.py runs mutants of
        this file against the selftest.
  L-09  net is reported at 1x, 2x and 3x cost.

Outputs (real run only): experiments/bitstamp_px_v1/results/{summary.json,portfolio_daily.csv,coin_days.csv}.

usage: .venv/bin/python -B scripts/run_bitstamp_px.py --selftest       # synthetic fixtures under /tmp only
       .venv/bin/python scripts/run_bitstamp_px.py --print-inputs      # sha256 lines for the PREREG inputs block
       .venv/bin/python scripts/run_bitstamp_px.py                     # frozen real-data run (owner, after freeze)
"""
import argparse
import csv
import hashlib
import io
import json
import math
import re
import shutil
import sys
import tempfile
import time
import types
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

REGISTRY = "R550"
METHOD = "M574"
LANE_NAME = "bitstamp_px_v1"
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO", "ASTER"]
WINDOW_START = date(2025, 12, 5)
WINDOW_END = date(2026, 11, 30)
SEEN_EXCLUDED = tuple(date(2026, 12, 1) + timedelta(days=i) for i in range(6))     # 2026-12-01 .. 2026-12-06
PX_START_MANIFEST = "2025-11-15T00:00:00Z"        # price manifest must start no later (bar open times)
PX_END_MANIFEST = "2026-12-01T00:00:00Z"          # ... and end no earlier (exclusive)

DAY_S = 86_400
ANN_DAYS = 365
NW_LAG = 20                # Newey-West lag of the decision statistic (R549 used 10)
T_MIN = 2.0
TOP_MAX = 0.5              # DATA_PASS needs the top-10-day share of the 2x net strictly below this
MISMATCH_TOL = 0.02        # flag a coin-day when |P_B - P_H| > 2 % of P_H at the axis day
THIN_USD = 50_000.0        # descriptive capacity line: Bitstamp daily notional strictly below this
VOL_PCT = 10               # 10th percentile of Bitstamp daily notional
BOOT_BLOCK = 30
BOOT_REPS = 2000
BOOT_SEED = 550
BOOT_PCT = (5.0, 95.0)     # 90 % interval
BILL_ANN = 0.0413          # the 4.13 %/yr T-bill hurdle used since R275
CAPITAL_LEV = 1.0          # capital view: margin = notional on each leg -> capital = 2 x one-leg notional
STAKE_LEV = 2.0            # stake view: margin = notional / 2 on each leg -> capital = one-leg notional
VENUES = ("bitstamp", "hyperliquid")
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

GAP_REL = "scripts/run_bitstamp_gap.py"
GAP_BASE_PINS = ["scripts/fetch_hl_funding_bitstamp.py", GAP_REL, "lab/stats.py", "lab/prereg.py",
                 "data/bitstamp_perps/manifest.json", "data/bitstamp_gap/hl_funding/manifest.json"]
OWN_PINS = ["scripts/fetch_bitstamp_hl_prices.py", "scripts/run_bitstamp_px.py"]
PX_DIR = "data/bitstamp_px"
PX_MANIFEST = f"{PX_DIR}/manifest.json"
BASE_PINS = GAP_BASE_PINS + OWN_PINS + [PX_MANIFEST]
PREREG_REL = f"experiments/{LANE_NAME}/PREREG.md"
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)  # noqa: E731


class PxError(Exception):
    """Frozen-input, data or integrity failure. The run stops and writes nothing."""


# ----------------------------------------------------------------------------------------------- layout and pins
class Layout:
    """Every path the run reads or writes, derived from one root. The real run uses Layout(ROOT) only."""

    def __init__(self, root):
        self.root = Path(root)
        self.lane = self.root / "experiments" / LANE_NAME
        self.prereg = self.root / PREREG_REL
        self.results = self.lane / "results"


def px_rel(venue, coin):
    return f"{PX_DIR}/{venue}/{coin}.csv"


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


_LINE = re.compile(r"([0-9a-f]{64})  (\S+)")


def parse_block(text):
    """The ```inputs block as {relative path: sha256}. Strict: one 'sha256  path' per line, safe paths, no repeats."""
    m = re.search(r"```inputs\n(.*?)```", text, re.S)
    if not m:
        raise PxError("PREREG has no ```inputs block")
    out = {}
    for ln in m.group(1).strip().splitlines():
        if not ln.strip():
            continue
        g = _LINE.fullmatch(ln.strip())
        if not g:
            raise PxError(f"bad inputs line {ln!r}")
        want, rel = g.groups()
        parts = Path(rel).parts
        if rel.startswith("/") or ".." in parts or "\\" in rel or str(Path(rel)) != rel:
            raise PxError(f"unsafe path in inputs block: {rel!r}")
        if rel in out:
            raise PxError(f"{rel} appears twice in the inputs block")
        out[rel] = want
    return out


def read_pinned(root, block):
    """Read EVERY pinned file once; return {rel: bytes}. Raises on a missing file, a symlink (the file or any parent
    directory), a path outside the root or a hash that differs from the block. The measurement parses these exact
    bytes (L-01)."""
    root = Path(root)
    real_root = root.resolve()
    blobs = {}
    for rel, want in block.items():
        p = root / rel
        if p.is_symlink():
            raise PxError(f"{rel}: symlink refused")
        if not p.is_file():
            raise PxError(f"{rel}: missing")
        if not p.resolve().is_relative_to(real_root):
            raise PxError(f"{rel}: resolves outside the repository")
        data = p.read_bytes()
        got = sha256_bytes(data)
        if got != want:
            raise PxError(f"{rel}: sha256 {got} != frozen {want}")
        blobs[rel] = data
    return blobs


def module_from_bytes(name, rel, data):
    """Execute pinned source bytes as a module. `__file__` is the real repository path so the module's own ROOT stays
    the real root; nothing is read from disk and no bytecode is written."""
    mod = types.ModuleType(name)
    mod.__file__ = str(ROOT / rel)
    exec(compile(data, str(ROOT / rel), "exec"), mod.__dict__)  # noqa: S102 - pinned, hash-verified bytes
    return mod


def load_engine(blobs):
    """R549's signal/cost engine and the reference statistics, built from the verified bytes only."""
    stats = module_from_bytes("px_pinned_stats", "lab/stats.py", blobs["lab/stats.py"])
    gap = module_from_bytes("px_pinned_gap_engine", GAP_REL, blobs[GAP_REL])
    gap.newey_west_t = stats.newey_west_t
    if list(gap.COINS) != COINS or list(gap.BASE_PINS) != GAP_BASE_PINS:
        raise PxError("the pinned R549 engine disagrees with this runner about coins or base pins")
    return types.SimpleNamespace(gap=gap, stats=stats, nw=stats.newey_west_t)


def required_pins(used):
    """Every file the measurement reads, as relative paths."""
    return (BASE_PINS + [f"data/bitstamp_perps/funding/{c.lower()}usd-perp.csv" for c in COINS]
            + [f"data/bitstamp_gap/hl_funding/{c}.csv" for c in used]
            + [px_rel(v, c) for v in VENUES for c in used])


def check_px_manifest(block, blobs, used):
    """The pinned price manifest: no failures, covers the PREREG window, every used coin has both CSVs pinned with
    the manifest's own hash, and nothing else is listed."""
    man = json.loads(blobs[PX_MANIFEST].decode())
    if man.get("failures"):
        raise PxError(f"price manifest records failures: {man['failures'][:2]}")
    if not (str(man.get("start", "9")) <= PX_START_MANIFEST and str(man.get("end_exclusive", "0")) >= PX_END_MANIFEST):
        raise PxError(f"price manifest window {man.get('start')}..{man.get('end_exclusive')} does not cover the PREREG")
    files = man.get("files", {})
    skipped = set(man.get("skipped_no_data", []))
    for v in VENUES:
        for c in used:
            key, rel = f"{v}/{c}.csv", px_rel(v, c)
            if key in skipped or key not in files:
                raise PxError(f"{key}: a coin with funding has no price history in the manifest")
            if rel not in block or files[key].get("sha256") != block[rel]:
                raise PxError(f"{rel}: pinned hash not in the price manifest")
    pinned = {rel[len(PX_DIR) + 1:] for rel in block if rel.startswith(PX_DIR + "/") and rel.endswith(".csv")}
    if set(files) != pinned:
        raise PxError("price manifest files differ from the pinned price CSVs")
    return man


def verify_prereg(layout):
    """(digest, bytes) of the frozen PREREG; the inputs block is parsed from the very bytes that were hashed."""
    for p in (layout.prereg, prereg.sidecar(layout.prereg)):
        if p.is_symlink():
            raise PxError(f"{p.name}: symlink refused")
    digest = prereg.verify(layout.prereg)
    data = layout.prereg.read_bytes()
    if sha256_bytes(data) != digest:
        raise PxError("PREREG changed while it was being verified")
    return digest, data


def verify_before(layout):
    """PREREG hash + every inputs line + required coverage. Returns (digest, prereg_bytes, block, blobs, used, eng)."""
    digest, pbytes = verify_prereg(layout)
    block = parse_block(pbytes.decode())
    for rel in BASE_PINS + [f"data/bitstamp_perps/funding/{c.lower()}usd-perp.csv" for c in COINS]:
        if rel not in block:
            raise PxError(f"PREREG inputs block lacks {rel}")
    blobs = read_pinned(layout.root, block)
    eng = load_engine(blobs)
    try:
        used = eng.gap.hl_coins_used(block, blobs)   # R549's own coin rule (pinned HL CSVs / skipped list)
    except eng.gap.GapError as e:
        raise PxError(str(e)) from e
    if not used:
        raise PxError("no Hyperliquid funding CSV is pinned")
    check_px_manifest(block, blobs, used)
    missing = [r for r in required_pins(used) if r not in block]
    if missing:
        raise PxError(f"PREREG inputs block lacks {missing[:3]}")
    return digest, pbytes, block, blobs, used, eng


def verify_after(layout, digest, pbytes, block, blobs):
    """Same checks after the measurement, from the disk again. Any difference stops the run before any write."""
    d2, p2 = verify_prereg(layout)
    if d2 != digest or p2 != pbytes:
        raise GapChanged("PREREG changed during the run")
    if read_pinned(layout.root, block) != blobs:
        raise GapChanged("a pinned input changed during the run")
    return True


class GapChanged(PxError):
    """A pinned file or the PREREG changed between the two verifications."""


# --------------------------------------------------------------------------------------------------- price parsing
def parse_bars(blob, what):
    """{'t': [bar open s], 'close': [...], 'volume': [...]} from a price CSV's bytes. Fail closed on a missing
    column, a bad or non-finite number, a bar not opened at 00:00 UTC, a repeated or unordered time, a non-positive
    close, a negative volume or a notional that is not close * volume."""
    rows = list(csv.DictReader(io.StringIO(blob.decode())))
    need = ("time_unix", "open", "high", "low", "close", "volume", "notional")
    if not rows or any(k not in rows[0] for k in need):
        raise PxError(f"{what}: needs columns {','.join(need)}")
    out = {"t": [], "close": [], "volume": []}
    for r in rows:
        try:
            t = int(r["time_unix"])
            vals = {k: float(r[k]) for k in need[1:]}
        except (TypeError, ValueError) as e:
            raise PxError(f"{what}: unparseable row {r!r}") from e
        if not all(math.isfinite(v) for v in vals.values()):
            raise PxError(f"{what}: non-finite row {r!r}")
        if t % DAY_S != 0:
            raise PxError(f"{what}: bar opens at {t}, not at 00:00 UTC")
        if out["t"] and t <= out["t"][-1]:
            raise PxError(f"{what}: times not strictly increasing at {t}")
        if vals["close"] <= 0 or vals["volume"] < 0:
            raise PxError(f"{what}: close must be > 0 and volume >= 0: {r!r}")
        if abs(vals["notional"] - vals["close"] * vals["volume"]) > 1e-9 * max(1.0, vals["close"] * vals["volume"]):
            raise PxError(f"{what}: notional is not close * volume: {r!r}")
        out["t"].append(t)
        out["close"].append(vals["close"])
        out["volume"].append(vals["volume"])
    return out


def axis_series(bars, first_axis, last_axis):
    """{axis day number: (close, base volume)}. The bar OPENED on day n closes at 00:00 of day n+1, so it is the price
    at axis day n+1. Axis days outside [first_axis, last_axis] are dropped: the bar opened 2026-11-30 (axis day
    2026-12-01, seen-excluded) is never kept."""
    out = {}
    for t, c, v in zip(bars["t"], bars["close"], bars["volume"]):
        d = t // DAY_S + 1
        if first_axis <= d <= last_axis:
            out[d] = (c, v)
    return out


def load_all_px(blobs, used, man, day_num):
    """{coin: {venue: {axis day: (close, volume)}}} from the pinned bytes; each file is checked against its manifest
    entry (rows, first and last bar)."""
    first, last = day_num(WINDOW_START) - 1, day_num(WINDOW_END)
    px = {}
    for c in used:
        px[c] = {}
        for v in VENUES:
            rel = px_rel(v, c)
            bars = parse_bars(blobs[rel], rel)
            ent = man["files"][f"{v}/{c}.csv"]
            if (len(bars["t"]), bars["t"][0], bars["t"][-1]) != (ent["rows"], ent["first_time"], ent["last_time"]):
                raise PxError(f"{rel}: rows/first/last differ from the price manifest")
            px[c][v] = axis_series(bars, first, last)
    return px


# ------------------------------------------------------------------------------------------------------- statistics
def views(net_ann):
    """One annualised net (fraction of ONE-LEG notional per year) as three bases, each also minus the 4.13 % bill.
    capital view: margin = notional on each leg, capital = 2 x one-leg notional, so net / 2.
    stake view at 2x leverage: margin = notional / 2 on each leg, capital = one-leg notional, so net."""
    if net_ann is None or not math.isfinite(net_ann):
        return None
    base = {"one_leg_notional": net_ann,
            "two_leg_capital_1x_margin": net_ann * CAPITAL_LEV / 2.0,
            "stake_2x_leverage": net_ann * STAKE_LEV / 2.0}
    return {**base, "minus_bill": {k: v - BILL_ANN for k, v in base.items()}}


def stats_px(eng, x):
    """Annualised mean, Newey-West t (lag 20), halves, top-10-day share and the three bases of a daily net series."""
    x = np.asarray(x, dtype=float)
    v = x[np.isfinite(x)]
    n, mean, t = eng.nw(x, NW_LAG)
    net = float(v.mean() * ANN_DAYS) if len(v) else None
    return {"n_days": int(len(v)), "net_ann": net, "nw_lag": NW_LAG, "nw_t": None if not math.isfinite(t) else float(t),
            "halves": eng.gap.halves_ann(x), "top10_day_share": eng.gap.top_share(x), "views": views(net)}


def decide_px(net1, net2, t2, half1_2x, half2_2x, top2x):
    """DATA_PASS: 2x net > 0 AND NW t (lag 20) >= 2 AND both 2x halves > 0 AND top-10-day share of the 2x net < 0.5.
    PARTIAL: not DATA_PASS and 1x net > 0. Else NULL. An undefined value fails the test it enters."""
    pos = lambda v: v is not None and math.isfinite(v) and v > 0  # noqa: E731
    ok = (pos(net2) and t2 is not None and math.isfinite(t2) and t2 >= T_MIN and pos(half1_2x) and pos(half2_2x)
          and top2x is not None and math.isfinite(top2x) and top2x < TOP_MAX)
    if ok:
        return "DATA_PASS"
    return "PARTIAL" if pos(net1) else "NULL"


def mismatch_flag(pb, ph):
    """True when |P_B/P_H - 1| > 2 %, written as |P_B - P_H| > 0.02 * P_H (P_H > 0) so a ratio of exactly 1.02 is not
    flagged by float noise in the division."""
    return bool(abs(pb - ph) > MISMATCH_TOL * ph)


def boot_indices(n, block, starts_row):
    """One resample: the blocks beginning at `starts_row`, each `block` consecutive days, cut to n days."""
    return (np.asarray(starts_row)[:, None] + np.arange(block)[None, :]).ravel()[:n]


def block_bootstrap(x, block=None, reps=None, seed=None):
    """Moving-block bootstrap (30-day blocks) of the annualised mean of the finite days of x: 5th/95th percentiles."""
    block, reps, seed = BOOT_BLOCK if block is None else block, BOOT_REPS if reps is None else reps, \
        BOOT_SEED if seed is None else seed
    v = np.asarray(x, dtype=float)
    v = v[np.isfinite(v)]
    n = len(v)
    if n < block:
        return {"n_days": n, "block_days": block, "reps": reps, "seed": seed, "lo": None, "hi": None}
    nb = -(-n // block)
    starts = np.random.default_rng(seed).integers(0, n - block + 1, size=(reps, nb))
    means = np.array([v[boot_indices(n, block, row)].mean() * ANN_DAYS for row in starts])
    lo, hi = np.percentile(means, BOOT_PCT)
    return {"n_days": n, "block_days": block, "reps": reps, "seed": seed, "pct": list(BOOT_PCT),
            "lo": float(lo), "hi": float(hi)}


def corr_block(x, y):
    """Pearson correlation and the OLS slope of y on x over the pairs (all finite)."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    n = len(x)
    if n < 3:
        return {"n": n, "corr": None, "slope_y_on_x": None}
    dx, dy = x - x.mean(), y - y.mean()
    sxx, syy, sxy = float(dx @ dx), float(dy @ dy), float(dx @ dy)
    return {"n": n, "corr": sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else None,
            "slope_y_on_x": sxy / sxx if sxx > 0 else None}


def volume_block(v):
    """Median, 10th percentile and the share strictly below 50k USD of Bitstamp daily notional (close * base volume)."""
    v = np.asarray(v, dtype=float)
    v = v[np.isfinite(v)]
    if not len(v):
        return {"coin_days": 0, "median_usd": None, "p10_usd": None, "share_below_50k": None}
    return {"coin_days": int(len(v)), "median_usd": float(np.median(v)), "p10_usd": float(np.percentile(v, VOL_PCT)),
            "share_below_50k": float((v < THIN_USD).mean())}


# --------------------------------------------------------------------------------------------------- measurement
def evaluate_px(eng, series, px, coins, start, end):
    """The whole rule on one window. `series` is {coin: gap.load_coin(...)}, `px` {coin: {venue: {axis day: (close,
    volume)}}}. R549's engine produces S and G; this adds the price legs. Returns (summary, daily rows, coin rows)."""
    g = eng.gap
    prim, _, rows_f = g.evaluate(series, coins, start, end)
    s0, s1 = g.day_num(start), g.day_num(end)
    n, k = s1 - s0 + 1, len(coins)
    idx = {c: i for i, c in enumerate(coins)}
    S, G, TM = np.zeros((k, n)), np.full((k, n), math.nan), np.full((k, n), math.nan)
    ovl = np.zeros((k, n), dtype=bool)
    last = [-1] * k
    for r in rows_f:
        i, j = idx[r["coin"]], (date.fromisoformat(r["date"]) - start).days
        ovl[i, j], S[i, j], G[i, j], TM[i, j] = True, r["S"], r["G"], r["trailing_mean"]
        last[i] = max(last[i], j)
    # price at axis day s0 + j - 1 is column j of PB/PH (n + 1 columns); VOL[i, j] is the bar that closes at axis day j
    PB, PH = np.full((k, n + 1), math.nan), np.full((k, n + 1), math.nan)
    VOL = np.full((k, n), math.nan)
    for c, i in idx.items():
        for jj in range(n + 1):
            b, h = px[c]["bitstamp"].get(s0 - 1 + jj), px[c]["hyperliquid"].get(s0 - 1 + jj)
            if b:
                PB[i, jj] = b[0]
                if jj >= 1:
                    VOL[i, jj - 1] = b[0] * b[1]
            if h:
                PH[i, jj] = h[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        rB, rH = PB[:, 1:] / PB[:, :-1] - 1.0, PH[:, 1:] / PH[:, :-1] - 1.0
    pg = rB - rH                                              # price P&L of +1 (long Bitstamp, short Hyperliquid)
    pgok = np.isfinite(pg)
    PXz = np.where(pgok, pg, 0.0)                             # a missing price leg has no price P&L ...
    both = np.isfinite(PB) & np.isfinite(PH)
    flag = np.zeros(both.shape, dtype=bool)
    for i in range(k):
        for jj in np.flatnonzero(both[i]):
            flag[i, jj] = mismatch_flag(PB[i, jj], PH[i, jj])
    Fw = flag[:, 1:]                                          # flagged at axis day s0 + j
    drop = Fw | flag[:, :-1]                                  # price return of day j has an endpoint flagged
    Gz = np.where(ovl & np.isfinite(G), G, 0.0)               # funding observed on the day (R549's own definition)
    # PRIMARY missing-price rule: a coin-day whose price leg is missing (any of P_B(d), P_B(d-1), P_H(d), P_H(d-1), which
    # includes a Bitstamp day with no bar) earns NOTHING, funding and price; the position and the costs are unchanged.
    Gk = np.where(pgok, Gz, 0.0)
    fund_all_u = S * Gz                                       # funding as R549 earns it (engine cross-check, variant)
    fund_u, px_u = S * Gk, S * PXz

    nact = (S != 0).sum(axis=0)
    w = 1.0 / np.maximum(g.SLOTS, nact)
    Pw = S * w[None, :]
    defined = ovl.any(axis=0)
    ef_all, ep = (Pw * Gz).sum(axis=0), (Pw * PXz).sum(axis=0)
    ef = (Pw * Gk).sum(axis=0)                                # funding gross under the primary rule
    ef_miss = (Pw * Gz * ~pgok).sum(axis=0)                   # funding that R549 would have earned on missing-price days
    Tp = g.turnover(Pw, ovl, last)
    cu = {m: g.cost_unit(m) for m in g.COST_MULTS}
    nets = {m: np.where(defined, ef + ep - cu[m] * Tp, math.nan) for m in g.COST_MULTS}
    # reported only: the previous rule (zero price leg, funding kept on the days whose price leg is missing)
    nets_kf = {m: np.where(defined, ef_all + ep - cu[m] * Tp, math.nan) for m in g.COST_MULTS}
    fnets = {m: np.where(defined, ef_all - cu[m] * Tp, math.nan) for m in g.COST_MULTS}
    keep = ~drop
    nets_wo = {m: np.where(defined, (Pw * (Gk + PXz) * keep).sum(axis=0) - cu[m] * Tp, math.nan) for m in g.COST_MULTS}
    # the funding-only recomputation must equal the pinned R549 engine, or the price legs are added to a different rule
    for m in g.COST_MULTS:
        a, b = float(fnets[m][defined].mean() * ANN_DAYS) if defined.any() else None, \
            prim["portfolio"]["costs"][f"{m}x"]["net_ann"]
        if (a is None) != (b is None) or (a is not None and abs(a - b) > 1e-12):
            raise PxError(f"funding-only portfolio net at {m}x differs from the pinned R549 engine: {a} vs {b}")

    port_costs = {f"{m}x": stats_px(eng, nets[m]) for m in g.COST_MULTS}
    ann = lambda a: float(a[defined].mean() * ANN_DAYS) if defined.any() else None  # noqa: E731
    pg_obs = ovl & np.isfinite(G) & pgok
    act = pg_obs & (S != 0)
    pool = corr_block(G[pg_obs], pg[pg_obs])
    pool_tm = ovl & np.isfinite(TM) & pgok
    port_corr = {
        "pairs": "overlap coin-days with G observed and a complete price leg",
        "pooled_G_vs_pricegap_return": pool,
        "pooled_trailing_mean_vs_pricegap_return": corr_block(TM[pool_tm], pg[pool_tm]),
        "mean_of_per_coin_corr": None,
        "position_days": int(act.sum()),
        "position_days_funding_ann": float((S * Gz)[act].mean() * ANN_DAYS) if act.any() else None,
        "position_days_price_ann": float((S * PXz)[act].mean() * ANN_DAYS) if act.any() else None,
        "price_to_funding_ratio": (float((S * PXz)[act].sum() / (S * Gz)[act].sum())
                                   if act.any() and (S * Gz)[act].sum() != 0 else None),
    }
    ex = np.array(nets[2])
    wk = []
    for wd in range(7):
        m_ = np.array([g.day_date(s0 + j).weekday() == wd for j in range(n)]) & defined
        wk.append({"weekday": WEEKDAYS[wd], "n_days": int(m_.sum()),
                   "net_2x_ann": float(ex[m_].mean() * ANN_DAYS) if m_.any() else None,
                   "funding_gross_ann": float(ef[m_].mean() * ANN_DAYS) if m_.any() else None,
                   "price_gross_ann": float(ep[m_].mean() * ANN_DAYS) if m_.any() else None})
    n_cd = int(both[:, 1:][ovl].sum())
    fund_total = float(ef_all.sum())
    portfolio = {
        "n_days": int(defined.sum()),
        "coins_in_overlap": int(sum(1 for c in coins if ovl[idx[c]].any())),
        "mean_n_active": float(nact[defined].mean()) if defined.any() else None,
        "max_n_active": int(nact.max()) if n else 0,
        "costs": port_costs,
        "components": {
            "funding_gross_ann": ann(ef), "price_gross_ann": ann(ep),
            "funding_gross_ann_if_kept_on_missing_price": ann(ef_all),
            "cost_drag_ann": {f"{m}x": ann(cu[m] * Tp) for m in g.COST_MULTS},
            "funding_only_net_ann": {f"{m}x": ann(fnets[m]) for m in g.COST_MULTS},
            "funding_only_net_nw_t_lag20": {f"{m}x": stats_px(eng, fnets[m])["nw_t"] for m in g.COST_MULTS},
            "price_gross_nw_t_lag20": stats_px(eng, np.where(defined, ep, math.nan))["nw_t"],
            "funding_only_views_2x": views(ann(fnets[2])),
        },
        "price_gap_vs_funding_gap": port_corr,
        "missing_price_variants": {
            "primary_rule": ("a coin-day whose price leg is missing (any of P_B(d), P_B(d-1), P_H(d), P_H(d-1)) earns "
                             "nothing (funding and price are both 0); the position and the costs are unchanged"),
            "keep_funding_on_missing_price": {f"{m}x": stats_px(eng, nets_kf[m]) for m in g.COST_MULTS},
            "rule_keep_funding_on_missing_price": ("reported only: the price leg of a missing-price coin-day is 0 but its "
                                                   "funding is still earned (the rule used before this change)"),
        },
        "mismatch_flag_variants": {
            "with_flagged_coin_days": {f"{m}x": stats_px(eng, nets[m]) for m in g.COST_MULTS},
            "without_flagged_coin_days": {f"{m}x": stats_px(eng, nets_wo[m]) for m in g.COST_MULTS},
            "rule_without": ("a coin-day earns nothing (funding and price) when its axis day or the day before is "
                             "flagged; the position and the costs are unchanged"),
            "coin_days_dropped_in_without": int((drop & ovl).sum()),
        },
        "bootstrap_2x": block_bootstrap(nets[2]),
        "weekday_2x": wk,
        "bitstamp_notional": volume_block(VOL[ovl]),
        "mismatch": {
            "tolerance": MISMATCH_TOL, "coin_days_with_both_prices": n_cd,
            "flagged_coin_days": int((Fw & ovl).sum()),
            "share_flagged": float((Fw & ovl).sum() / n_cd) if n_cd else None,
            "flagged_coin_days_with_position": int((Fw & ovl & (S != 0)).sum()),
        },
        "price_leg_missing": {
            "coin_days_in_overlap": int((ovl & ~pgok).sum()),
            "coin_days_with_position": int((ovl & ~pgok & (S != 0)).sum()),
            "funding_gross_ann_on_missing_price_days": ann(ef_miss),
            "share_of_funding_gross_from_missing_price_days": float(ef_miss.sum() / fund_total) if fund_total != 0 else None,
            "share_definition": ("sum over days of the funding that the missing-price coin-days would earn if kept, over the "
                                 "sum of the funding gross of the keep_funding_on_missing_price variant; undefined if 0"),
        },
    }

    per_coin, coin_rows, rcs = {}, [], []
    for c, i in idx.items():
        o = ovl[i]
        entry = {"overlap_days": int(o.sum())}
        if not o.any():
            per_coin[c] = entry
            continue
        T = g.turnover((S[i] * o)[None], o[None], [last[i]])
        costs, fcheck = {}, {}
        for m in g.COST_MULTS:
            costs[f"{m}x"] = stats_px(eng, np.where(o, fund_u[i] + px_u[i] - cu[m] * T, math.nan))
            fx = np.where(o, fund_all_u[i] - cu[m] * T, math.nan)
            fcheck[f"{m}x"] = float(fx[o].mean() * ANN_DAYS)
            want = prim["per_coin"][c]["costs"][f"{m}x"]["net_ann"]
            if abs(fcheck[f"{m}x"] - want) > 1e-12:
                raise PxError(f"funding-only net of {c} at {m}x differs from the pinned R549 engine")
        po = o & np.isfinite(G[i]) & pgok[i]
        cc = corr_block(G[i][po], pg[i][po])
        if cc["corr"] is not None:
            rcs.append(cc["corr"])
        pm = o & np.isfinite(TM[i]) & pgok[i]
        a_ = o & (S[i] != 0)
        bothc = o & both[i, 1:]
        entry.update({
            "funding_gross_ann": float(fund_u[i][o].mean() * ANN_DAYS),
            "price_gross_ann": float(px_u[i][o].mean() * ANN_DAYS),
            "cost_drag_ann": {f"{m}x": float((cu[m] * T)[o].mean() * ANN_DAYS) for m in g.COST_MULTS},
            "funding_only_net_ann": fcheck,
            "price_gap_vs_funding_gap": {"G_vs_pricegap_return": cc,
                                         "trailing_mean_vs_pricegap_return": corr_block(TM[i][pm], pg[i][pm])},
            "bitstamp_notional": volume_block(VOL[i][o]),
            "mismatch": {"coin_days_with_both_prices": int(bothc.sum()), "flagged_coin_days": int((Fw[i] & o).sum()),
                         "share_flagged": float((Fw[i] & o).sum() / bothc.sum()) if bothc.any() else None,
                         "max_abs_mismatch": float(np.nanmax(np.abs(PB[i, 1:] / PH[i, 1:] - 1.0)[bothc]))
                         if bothc.any() else None,
                         "flagged_coin_days_with_position": int((Fw[i] & a_).sum())},
            "price_leg_missing_days": int((o & ~pgok[i]).sum()),
            "price_leg_missing_days_with_position": int((a_ & ~pgok[i]).sum()),
            "funding_gross_ann_on_missing_price_days": float((fund_all_u[i] - fund_u[i])[o].mean() * ANN_DAYS),
            "share_of_portfolio_funding_gross_from_missing_price_days":
                float((Pw[i] * Gz[i] * ~pgok[i]).sum() / fund_total) if fund_total != 0 else None,
            "costs": costs,
        })
        per_coin[c] = entry
        for j in np.flatnonzero(o):
            coin_rows.append({
                "date": g.day_date(s0 + int(j)).isoformat(), "coin": c, "S": int(S[i, j]), "G": G[i, j],
                "trailing_mean": TM[i, j], "P_B": PB[i, j + 1], "P_H": PH[i, j + 1], "r_B": rB[i, j], "r_H": rH[i, j],
                "price_gap_return": pg[i, j],
                "mismatch": PB[i, j + 1] / PH[i, j + 1] - 1.0 if both[i, j + 1] else math.nan,
                "flagged": int(Fw[i, j]), "bitstamp_notional_usd": VOL[i, j],
                "price_missing": int(not pgok[i, j]), "earned_funding": fund_u[i, j], "earned_price": px_u[i, j],
                "funding_if_kept": fund_all_u[i, j]})
    port_corr["mean_of_per_coin_corr"] = float(np.mean(rcs)) if rcs else None
    daily = [{"date": g.day_date(s0 + int(j)).isoformat(), "n_active": int(nact[j]), "weight": w[j],
              "funding_earned": ef[j], "price_earned": ep[j], "turnover": Tp[j], "net_1x": nets[1][j],
              "net_2x": nets[2][j], "net_3x": nets[3][j]} for j in np.flatnonzero(defined)]
    return {"portfolio": portfolio, "per_coin": per_coin}, daily, coin_rows


def build_summary(eng, series, px, used, digest, block):
    g = eng.gap
    primary, daily, coin_rows = evaluate_px(eng, series, px, used, WINDOW_START, WINDOW_END)
    pc = primary["portfolio"]["costs"]
    decision = {
        "rule": ("DATA_PASS: portfolio 2x net (funding + price) > 0 AND Newey-West t (lag 20) >= 2 AND both 2x halves "
                 "> 0 AND top-10-day share of the 2x net < 0.5; PARTIAL: not DATA_PASS and 1x net > 0; else NULL"),
        "net_ann_1x": pc["1x"]["net_ann"], "net_ann_2x": pc["2x"]["net_ann"], "net_ann_3x": pc["3x"]["net_ann"],
        "nw_t_2x": pc["2x"]["nw_t"], "half_first_2x": pc["2x"]["halves"]["first_ann"],
        "half_second_2x": pc["2x"]["halves"]["second_ann"], "top10_day_share_2x": pc["2x"]["top10_day_share"],
    }
    decision["outcome"] = decide_px(decision["net_ann_1x"], decision["net_ann_2x"], decision["nw_t_2x"],
                                    decision["half_first_2x"], decision["half_second_2x"],
                                    decision["top10_day_share_2x"])
    summary = {
        "lane": LANE_NAME, "registry_id": REGISTRY, "method": METHOD, "trials": 1, "mode": "mechanism-screen",
        "question": ("Does R549's funding-gap trade (same signal, coins, slots, costs) still pay at 2x cost once the "
                     "price legs of the two venues are included?"),
        "prereg_sha256": digest,
        "rule": {"window": [WINDOW_START.isoformat(), WINDOW_END.isoformat()],
                 "seen_excluded": [d.isoformat() for d in SEEN_EXCLUDED], "trail_days": g.TRAIL_DAYS,
                 "min_obs": g.MIN_OBS, "threshold_ann": g.THRESH_ANN, "ann_days": ANN_DAYS,
                 "cost_bp_per_leg_side": {"bitstamp": g.COST_BS_BP, "hyperliquid": g.COST_HL_BP},
                 "cost_multipliers": list(g.COST_MULTS), "slots": g.SLOTS, "weight": "1 / max(slots, n_active)",
                 "nw_lag": NW_LAG, "t_min": T_MIN, "top10_share_max": TOP_MAX, "mismatch_tolerance": MISMATCH_TOL,
                 "thin_volume_usd": THIN_USD, "bootstrap": {"block_days": BOOT_BLOCK, "reps": BOOT_REPS,
                                                           "seed": BOOT_SEED, "pct": list(BOOT_PCT)},
                 "bill_ann": BILL_ANN, "capital_lev": CAPITAL_LEV, "stake_lev": STAKE_LEV,
                 "price": "close of the daily bar opened on d-1 (closes at d 00:00 UTC)",
                 "missing_price": "coin-day with any of P_B(d), P_B(d-1), P_H(d), P_H(d-1) missing earns nothing "
                                  "(funding and price 0); position and costs unchanged"},
        "coins_used": used,
        "coins_skipped_no_hl_funding": [c for c in COINS if c not in used],
        "primary": primary,
        "decision": decision,
        "inputs": block,
        "notes": [
            "Mechanism screen: price legs are daily closes at 00:00 UTC; no fill model, no intraday path, no margin "
            "call or liquidation, no basis between the two venues' funding clocks, no transfer or borrow cost.",
            "Equal one-leg notional on each leg, rebalanced to the same notional daily; the drift of the two notionals "
            "and the cost of that daily rebalancing are not modelled. Costs are R549's: 6.5 bp per unit of position "
            "change at 1x.",
            "Net values are fractions of one-leg notional per year (mean daily net x 365); the capital and 2x-leverage "
            "stake views are in `views`.",
            "PRIMARY missing-price rule: a coin-day whose price leg is missing (any of P_B(d), P_B(d-1), P_H(d), "
            "P_H(d-1); a Bitstamp day with no bar is one) earns nothing, neither funding nor price; the position and the "
            "costs are unchanged, and the day is counted. The earlier rule (zero price leg, funding kept) is reported "
            "only, as missing_price_variants.keep_funding_on_missing_price at 1x, 2x and 3x.",
            "The Bitstamp funding formula and unit stay unverified (bitstamp_verify.md section 1.4).",
            "2026-12-01 .. 2026-12-06 are excluded as already looked at; the bar opened 2026-11-30 is not read.",
        ],
    }
    return summary, daily, coin_rows


# --------------------------------------------------------------------------------------------------------- output
DAILY_COLS = ["date", "n_active", "weight", "funding_earned", "price_earned", "turnover", "net_1x", "net_2x", "net_3x"]
COIN_COLS = ["date", "coin", "S", "G", "trailing_mean", "P_B", "P_H", "r_B", "r_H", "price_gap_return", "mismatch",
             "flagged", "bitstamp_notional_usd", "price_missing", "earned_funding", "earned_price", "funding_if_kept"]


def write_outputs(eng, layout, summary, daily, coin_rows):
    """Write to a sibling temporary directory and rename it into place. Refuses to replace an existing results/."""
    if layout.results.exists():
        raise PxError(f"{layout.results} exists: the lane is a single run")
    tmp = Path(tempfile.mkdtemp(prefix="results.tmp.", dir=layout.lane))
    try:
        (tmp / "summary.json").write_text(json.dumps(eng.gap._clean(summary), indent=1, allow_nan=False) + "\n")
        eng.gap._write_csv(tmp / "portfolio_daily.csv", DAILY_COLS, daily)
        eng.gap._write_csv(tmp / "coin_days.csv", COIN_COLS, coin_rows)
        if layout.results.exists():
            raise PxError(f"{layout.results} appeared during the run")
        tmp.rename(layout.results)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def run_pipeline(layout, hook=None):
    """verify -> measure -> verify again -> write. `hook(stage)` is a test seam called between measure and re-verify."""
    if layout.results.exists():
        raise PxError(f"{layout.results} exists: the lane is a single run")
    digest, pbytes, block, blobs, used, eng = verify_before(layout)
    log(f"PREREG verified {digest[:12]}; {len(block)} pinned inputs match; coins {len(used)}/{len(COINS)}")
    man = check_px_manifest(block, blobs, used)
    series = {c: eng.gap.load_coin(blobs, c) for c in used}
    px = load_all_px(blobs, used, man, eng.gap.day_num)
    summary, daily, coin_rows = build_summary(eng, series, px, used, digest, block)
    if hook is not None:
        hook("after_measure")
    verify_after(layout, digest, pbytes, block, blobs)
    log("second verification passed; writing results")
    write_outputs(eng, layout, summary, daily, coin_rows)
    return summary


def print_inputs(layout):
    """sha256 lines for the PREREG inputs block, from the files as they are now (hashes only, no statistic)."""
    root = layout.root
    rels = list(GAP_BASE_PINS) + OWN_PINS + [PX_MANIFEST]
    rels += sorted(str(p.relative_to(root)) for p in (root / "data/bitstamp_perps/funding").glob("*.csv"))
    rels += sorted(str(p.relative_to(root)) for p in (root / "data/bitstamp_gap/hl_funding").glob("*.csv"))
    rels += sorted(str(p.relative_to(root)) for p in (root / PX_DIR).glob("*/*.csv"))
    for rel in rels:
        p = root / rel
        print(f"{sha256_file(p)}  {rel}" if p.is_file() else f"# MISSING {rel}")


# ------------------------------------------------------------------------------- synthetic selftest ( /tmp only )
def _check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _close(a, b, tol=1e-12):
    return a is not None and b is not None and abs(a - b) <= tol


def real_engine():
    """The engine from the repository's own bytes (selftest and tests only; the real run uses the pinned blobs)."""
    return load_engine({rel: (ROOT / rel).read_bytes() for rel in ("lab/stats.py", GAP_REL)})


def synth_bars(axis_price, axis_vol=None):
    """CSV bytes of daily bars from {axis day: price}: the bar closing at axis day d opened on d-1."""
    rows = []
    for d, p in sorted(axis_price.items()):
        vol = (axis_vol or {}).get(d, 10.0)
        rows.append([(d - 1) * DAY_S, repr(p * 0.99), repr(p * 1.01), repr(p * 0.98), repr(p), repr(vol),
                     repr(p * vol)])
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["time_unix", "open", "high", "low", "close", "volume", "notional"])
    w.writerows(rows)
    return buf.getvalue().encode()


def _px_from(eng, pb, ph, vol=None):
    """px dict {coin AAA: {venue: {axis day: (close, volume)}}} through the real parse + axis mapping."""
    out = {}
    for venue, prices in (("bitstamp", pb), ("hyperliquid", ph)):
        bars = parse_bars(synth_bars(prices, vol if venue == "bitstamp" else None), venue)
        out[venue] = axis_series(bars, -10 ** 9, 10 ** 9)
    return {"AAA": out}


def _make_root(eng, root, coins, days_lo, days_hi, h_day, b_day, pb, ph, vol=None, drop_px=(), skip_px=(),
               man_start=None, man_end=None, tamper_px_manifest=False, extra_px=None):
    """A synthetic repository under `root`: R549's real code bytes, Bitstamp funding CSVs for every coin, Hyperliquid
    funding CSVs for `coins`, price CSVs for `coins` (px prices `pb(c, d)`, `ph(c, d)` per axis day), manifests and a
    frozen PREREG that pins everything. Returns the Layout."""
    g = eng.gap
    root = Path(root)
    lay = Layout(root)

    def put(rel, data):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode())

    for rel in ("scripts/fetch_hl_funding_bitstamp.py", GAP_REL, "lab/stats.py", "lab/prereg.py"):
        put(rel, (ROOT / rel).read_bytes())
    for rel in OWN_PINS:
        put(rel, f"# stand-in for {rel}\n")
    put("data/bitstamp_perps/manifest.json", "{}\n")
    days = range(days_lo, days_hi + 1)
    hl_files, px_files = {}, {}
    for c in COINS:
        put(g.bs_rel(c), g._blob(["contract", "time_unix", "time_utc", "funding_rate"],
                                 g.synth_bs({d: b_day(c, d) for d in days})))
        if c in coins:
            data = g._blob(["time", "rate", "premium"], g.synth_hl({d: h_day(c, d) for d in days}))
            put(g.hl_rel(c), data)
            hl_files[f"{c}.csv"] = {"rows": 24 * len(days), "sha256": sha256_bytes(data)}
    hl_man = {"start": g.SAMPLE_START_MANIFEST, "end_exclusive": g.END_MANIFEST, "files": hl_files,
              "skipped_no_hl_data": [c for c in COINS if c not in coins], "failures": []}
    put("data/bitstamp_gap/hl_funding/manifest.json", json.dumps(hl_man, indent=1) + "\n")
    px_skipped = []
    pdays = range(days_lo - 3, days_hi + 2)
    for c in coins:
        for v, fn in (("bitstamp", pb), ("hyperliquid", ph)):
            key = f"{v}/{c}.csv"
            if key in skip_px:
                px_skipped.append(key)
                continue
            prices = {d: fn(c, d) for d in pdays if (key, d) not in set(drop_px)}
            prices.update((extra_px or {}).get(v, {}))
            data = synth_bars(prices, {d: vol(c, d) for d in pdays} if (vol and v == "bitstamp") else None)
            put(f"{PX_DIR}/{key}", data)
            ts = sorted((d - 1) * DAY_S for d in prices)
            px_files[key] = {"rows": len(ts), "first_time": ts[0], "last_time": ts[-1], "sha256": sha256_bytes(data)}
    px_man = {"start": man_start or PX_START_MANIFEST, "end_exclusive": man_end or PX_END_MANIFEST, "files": px_files,
              "skipped_no_data": px_skipped, "failures": [{"file": "x"}] if tamper_px_manifest else []}
    put(PX_MANIFEST, json.dumps(px_man, indent=1) + "\n")
    rels = BASE_PINS + [f"data/bitstamp_perps/funding/{c.lower()}usd-perp.csv" for c in COINS]
    rels += [g.hl_rel(c) for c in COINS if c in coins]
    rels += [f"{PX_DIR}/{k}" for k in sorted(px_files)]
    lines = "\n".join(f"{sha256_file(root / r)}  {r}" for r in rels)
    put(PREREG_REL, f"# PREREG synthetic\n\n```inputs\n{lines}\n```\n")
    prereg.freeze(lay.prereg)
    return lay


def _dir_snapshot(p):
    p = Path(p)
    if not p.exists():
        return None
    return sorted((str(x.relative_to(p)), x.stat().st_mtime_ns, x.stat().st_size) for x in p.rglob("*"))


def selftest():  # noqa: C901 - one long list of pinned constants
    """Synthetic fixtures under /tmp only. Never reads data/ or writes the lane's results/ (L-08: every decision
    constant has a boundary fixture; each block below names the constant it pins)."""
    tmp = Path(tempfile.mkdtemp(prefix="bitstamp_px_selftest_", dir="/tmp"))
    log(f"synthetic fixtures: {tmp}")
    watched = ("experiments/bitstamp_px_v1/results", "data/bitstamp_px", "data/bitstamp_gap", "data/bitstamp_perps")
    repo_before = {p: _dir_snapshot(ROOT / p) for p in watched}
    try:
        _selftest_body(tmp)
        for p, snap in repo_before.items():
            _check(_dir_snapshot(ROOT / p) == snap, f"selftest changed {p}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    log("SELFTEST PASS (synthetic fixtures only; no real data read, nothing written under the repository)")
    return True


def _selftest_body(tmp):  # noqa: C901
    eng = real_engine()
    g = eng.gap
    nan = math.nan

    # 0) constants written in the PREREG, and the pinned R549 engine's own constants this lane relies on
    _check((REGISTRY, METHOD, LANE_NAME) == ("R550", "M574", "bitstamp_px_v1"), "ids differ")
    _check((NW_LAG, T_MIN, TOP_MAX, MISMATCH_TOL, THIN_USD, VOL_PCT) == (20, 2.0, 0.5, 0.02, 50_000.0, 10), "decision constants differ")
    _check((BOOT_BLOCK, BOOT_REPS, BOOT_SEED, BOOT_PCT) == (30, 2000, 550, (5.0, 95.0)), "bootstrap constants differ")
    _check((BILL_ANN, CAPITAL_LEV, STAKE_LEV, ANN_DAYS) == (0.0413, 1.0, 2.0, 365), "annualisation constants differ")
    _check((WINDOW_START, WINDOW_END) == (date(2025, 12, 5), date(2026, 11, 30)), "window differs")
    _check(SEEN_EXCLUDED[0] == date(2026, 12, 1) and SEEN_EXCLUDED[-1] == date(2026, 12, 6) and len(SEEN_EXCLUDED) == 6
           and all(d > WINDOW_END for d in SEEN_EXCLUDED) and WINDOW_END + timedelta(days=1) == SEEN_EXCLUDED[0],
           "seen exclusion differs")
    _check(COINS == ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO", "ASTER"], "coins differ")
    _check(VENUES == ("bitstamp", "hyperliquid") and DAY_S == 86_400, "venues or day length differ")
    _check((PX_START_MANIFEST, PX_END_MANIFEST) == ("2025-11-15T00:00:00Z", "2026-12-01T00:00:00Z"), "price manifest window differs")
    _check((g.TRAIL_DAYS, g.MIN_OBS, g.THRESH_ANN, g.COST_BS_BP, g.COST_HL_BP, g.COST_MULTS, g.SLOTS) ==
           (14, 10, 0.05, 2.0, 4.5, (1, 2, 3), 10), "R549 engine constants differ from the PREREG")
    _check(g.cost_unit(1) == 6.5e-4 and g.cost_unit(2) == 13e-4 and g.cost_unit(3) == 19.5e-4, "cost per unit change is not 6.5 bp x mult")
    _check(g.WINDOW_START == WINDOW_START and g.WINDOW_END == WINDOW_END, "engine window differs")
    _check(PREREG_REL == "experiments/bitstamp_px_v1/PREREG.md" and PX_MANIFEST == "data/bitstamp_px/manifest.json", "paths differ")
    _check(OWN_PINS == ["scripts/fetch_bitstamp_hl_prices.py", "scripts/run_bitstamp_px.py"], "own pins differ")
    log("constants ok")

    # 1) price clock: the bar OPENED on d-1 is the price at axis day d; the bar opened 2026-11-30 is never kept
    d0 = g.day_num(date(2026, 1, 10))
    bars = parse_bars(synth_bars({d0: 100.0, d0 + 1: 110.0, d0 + 2: 121.0}), "t")
    _check(bars["t"] == [(d0 - 1) * DAY_S, d0 * DAY_S, (d0 + 1) * DAY_S] and bars["close"] == [100.0, 110.0, 121.0], "bar open times wrong")
    ax = axis_series(bars, d0, d0 + 2)
    _check(ax[d0][0] == 100.0 and ax[d0 + 1][0] == 110.0 and ax[d0 + 2][0] == 121.0, "price at axis d must be the close of the bar opened d-1")
    _check(sorted(axis_series(bars, d0 + 1, d0 + 1)) == [d0 + 1], "axis window must be inclusive on both ends")
    _check(sorted(axis_series(bars, d0 + 1, d0 + 2)) == [d0 + 1, d0 + 2] and sorted(axis_series(bars, d0, d0 + 1)) == [d0, d0 + 1],
           "axis window edges wrong")
    end_n = g.day_num(WINDOW_END)
    late = parse_bars(synth_bars({end_n: 5.0, end_n + 1: 7.0}), "late")      # opened 2026-11-29 and 2026-11-30
    kept = axis_series(late, g.day_num(WINDOW_START) - 1, end_n)
    _check(sorted(kept) == [end_n] and kept[end_n][0] == 5.0, "the bar opened 2026-11-30 (axis 2026-12-01) must not be kept")
    _check(late["t"][-1] == g.day_num(date(2026, 11, 30)) * DAY_S, "fixture bar must be the one opened 2026-11-30")
    for bad_t in (DAY_S + 3600, DAY_S - 1):
        try:
            parse_bars(b"time_unix,open,high,low,close,volume,notional\n" + f"{bad_t},1,1,1,1,1,1\n".encode(), "bad")
            _check(False, f"a bar opened at {bad_t} must be refused")
        except PxError:
            pass
    head = b"time_unix,open,high,low,close,volume,notional\n"
    for bad in (b"86400,1,1,1,0,1,0\n", b"86400,1,1,1,-1,1,-1\n", b"86400,1,1,1,nan,1,1\n", b"86400,1,1,1,1,-1,-1\n",
                b"86400,1,1,1,2,3,7\n", b"86400,1,1,1,1,1,1\n86400,1,1,1,1,1,1\n", b"172800,1,1,1,1,1,1\n86400,1,1,1,1,1,1\n"):
        try:
            parse_bars(head + bad, "bad")
            _check(False, f"bad bars accepted: {bad!r}")
        except PxError:
            pass
    parse_bars(head + b"86400,1,1,1,2,3,6\n", "ok")                           # volume 0 and notional = close * volume are fine
    parse_bars(head + b"86400,1,1,1,2,0,0\n", "zero volume")
    log("price clock ok")

    # 2) price leg orientation and arithmetic, hand-computed: S = +1 earns rB - rH, S = -1 earns the negative
    ds2 = g.day_num(date(2026, 3, 1))
    days = list(range(-14, 20))
    pb = {ds2 + j: 100.0 * 1.01 ** j for j in range(-3, 14)}
    ph = {ds2 + j: 100.0 * 1.005 ** j for j in range(-3, 14)}
    pxd = _px_from(eng, pb, ph)
    ser_pos = g._series_from({ds2 + j: 0.0008 for j in days}, {ds2 + j: 0.0 for j in days})
    res, daily, rows = evaluate_px(eng, ser_pos, pxd, ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    _check(len(daily) == 10 and all(r["n_active"] == 1 and abs(r["weight"] - 0.1) < 1e-15 for r in daily), "fixture not fully active at weight 1/10")
    for r in rows:
        _check(r["S"] == 1 and _close(r["price_gap_return"], 0.005, 1e-12) and _close(r["earned_price"], 0.005, 1e-12)
               and _close(r["earned_funding"], 0.0008, 1e-15), "S=+1 must earn (rB - rH) and G")
        _check(_close(r["r_B"], 0.01, 1e-12) and _close(r["r_H"], 0.005, 1e-12), "simple returns P(d)/P(d-1) - 1 wrong")
    _check(_close(rows[0]["P_B"], 100.0) and _close(rows[0]["P_H"], 100.0) and _close(rows[1]["P_B"], 101.0), "price column must be the axis-day price")
    for r in daily:
        _check(_close(r["funding_earned"], 0.1 * 0.0008, 1e-15) and _close(r["price_earned"], 0.1 * 0.005, 1e-12), "portfolio legs = weight * S * (G, price)")
    tot = {m: sum(r[f"net_{m}x"] for r in daily) for m in (1, 2, 3)}
    for m in (1, 2, 3):
        want = 10 * 0.1 * (0.0008 + 0.005) - 0.1 * 2 * m * 6.5e-4
        _check(abs(tot[m] - want) < 1e-12, f"{m}x net (funding + price - cost) wrong: {tot[m]} vs {want}")
        pcn = res["per_coin"]["AAA"]["costs"][f"{m}x"]["net_ann"]
        _check(abs(pcn - (10 * (0.0008 + 0.005) - 2 * m * 6.5e-4) / 10 * 365) < 1e-9, f"per-coin {m}x annualised net wrong")
        _check(abs(res["portfolio"]["costs"][f"{m}x"]["net_ann"] - tot[m] / 10 * 365) < 1e-9, "portfolio annualisation x365 wrong")
        _check(abs(res["portfolio"]["components"]["funding_only_net_ann"][f"{m}x"] -
                   (10 * 0.1 * 0.0008 - 0.1 * 2 * m * 6.5e-4) / 10 * 365) < 1e-9, "funding-only component wrong")
        _check(_close(res["portfolio"]["components"]["cost_drag_ann"][f"{m}x"], 0.1 * 2 * m * 6.5e-4 / 10 * 365, 1e-9), "cost drag wrong")
    cmp_ = res["portfolio"]["components"]
    _check(_close(cmp_["funding_gross_ann"], 0.1 * 0.0008 * 365, 1e-9) and _close(cmp_["price_gross_ann"], 0.1 * 0.005 * 365, 1e-9),
           "gross components wrong")
    _check(_close(res["per_coin"]["AAA"]["price_gross_ann"], 0.005 * 365, 1e-9) and _close(res["per_coin"]["AAA"]["funding_gross_ann"], 0.0008 * 365, 1e-9),
           "per-coin gross components wrong (one-leg notional)")
    # gap sign: Bitstamp above Hyperliquid -> G < 0 -> S = -1 -> the price leg is the NEGATIVE of rB - rH
    ser_neg = g._series_from({ds2 + j: 0.0 for j in days}, {ds2 + j: 0.001 for j in days})
    res_n, daily_n, rows_n = evaluate_px(eng, ser_neg, pxd, ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    for r in rows_n:
        _check(r["S"] == -1 and _close(r["price_gap_return"], 0.005, 1e-12) and _close(r["earned_price"], -0.005, 1e-12)
               and _close(r["earned_funding"], 0.001, 1e-15), "S=-1 must earn the negative price leg and |G|")
    for r in daily_n:
        _check(_close(r["price_earned"], -0.1 * 0.005, 1e-12) and _close(r["funding_earned"], 0.1 * 0.001, 1e-15), "portfolio price leg must be weight * S * price gap with S = -1")
    for m in (1, 2, 3):
        _check(abs(sum(r[f"net_{m}x"] for r in daily_n) - (10 * 0.1 * (0.001 - 0.005) - 0.1 * 2 * m * 6.5e-4)) < 1e-12, f"S=-1 portfolio {m}x net wrong")
        _check(abs(res_n["per_coin"]["AAA"]["costs"][f"{m}x"]["net_ann"] - (10 * (0.001 - 0.005) - 2 * m * 6.5e-4) / 10 * 365) < 1e-9, f"S=-1 per-coin {m}x net wrong")
    _check(_close(res_n["per_coin"]["AAA"]["price_gross_ann"], -0.005 * 365, 1e-9), "per-coin gross price leg must carry S")
    log("price leg arithmetic ok")

    # 3) PRIMARY missing-price rule: a coin-day whose price leg is missing (any of P_B(d), P_B(d-1), P_H(d), P_H(d-1), a
    # Bitstamp day with no bar included) earns NOTHING, funding and price, while the position and the costs stay. The old
    # rule (zero price leg, funding kept) is the reported-only variant keep_funding_on_missing_price.
    win = (date(2026, 3, 1), date(2026, 3, 10))
    fday, fund_day = 0.1 * (0.0008 + 0.005), 0.1 * 0.0008           # weighted funding + price of an ordinary day; funding alone
    cost_m = lambda m: 0.1 * 2 * m * 6.5e-4                         # entry and final liquidation of one coin at weight 1/10  # noqa: E731

    def check_missing(tag, res_x, daily_x, rows_x, miss):
        """`miss` = the set of 0-based window days whose price leg is missing; everything is hand-computed."""
        k_ = len(miss)
        for j, r in enumerate(rows_x):
            if j in miss:
                _check(r["earned_funding"] == 0.0 and r["earned_price"] == 0.0 and r["price_missing"] == 1 and r["S"] == 1
                       and r["funding_if_kept"] == 0.0008 and r["price_gap_return"] != r["price_gap_return"],
                       f"{tag}: day {j} must earn nothing but keep its position and report the funding it would have kept")
            else:
                _check(r["earned_funding"] == 0.0008 and _close(r["earned_price"], 0.005, 1e-12) and r["price_missing"] == 0
                       and r["funding_if_kept"] == 0.0008, f"{tag}: day {j} must earn funding and price")
        for j, r in enumerate(daily_x):
            _check(_close(r["funding_earned"], 0.0 if j in miss else fund_day, 1e-15)
                   and _close(r["price_earned"], 0.0 if j in miss else 0.1 * 0.005, 1e-12), f"{tag}: portfolio day {j} legs wrong")
        pm = res_x["portfolio"]
        for m in (1, 2, 3):
            want = (10 * fday - k_ * fday - cost_m(m)) / 10 * 365
            kept = (10 * fday - k_ * (fday - fund_day) - cost_m(m)) / 10 * 365
            _check(_close(pm["costs"][f"{m}x"]["net_ann"], want, 1e-9), f"{tag}: primary {m}x net must drop funding and price on missing days")
            _check(_close(pm["missing_price_variants"]["keep_funding_on_missing_price"][f"{m}x"]["net_ann"], kept, 1e-9),
                   f"{tag}: keep_funding_on_missing_price {m}x net wrong")
            _check(_close(pm["mismatch_flag_variants"]["with_flagged_coin_days"][f"{m}x"]["net_ann"], want, 1e-9), f"{tag}: with-flagged is the primary")
            _check(_close(res_x["per_coin"]["AAA"]["costs"][f"{m}x"]["net_ann"], (10 * 0.0058 - k_ * 0.0058 - 2 * m * 6.5e-4) / 10 * 365, 1e-9),
                   f"{tag}: per-coin {m}x primary net wrong (one-leg notional)")
            _check(_close(pm["components"]["funding_only_net_ann"][f"{m}x"], (10 * fund_day - cost_m(m)) / 10 * 365, 1e-9),
                   f"{tag}: funding-only net must stay the R549 engine's")
        _check(_close(pm["components"]["funding_gross_ann"], (10 - k_) * fund_day / 10 * 365, 1e-9)
               and _close(pm["components"]["funding_gross_ann_if_kept_on_missing_price"], 10 * fund_day / 10 * 365, 1e-9)
               and _close(pm["components"]["price_gross_ann"], (10 - k_) * 0.1 * 0.005 / 10 * 365, 1e-9), f"{tag}: gross components wrong")
        for wk_ in pm["weekday_2x"]:                                # 2026-03-01 is a Sunday: window day j has weekday (6 + j) % 7
            js = [j for j in range(10) if WEEKDAYS[(6 + j) % 7] == wk_["weekday"]]
            _check(wk_["n_days"] == len(js) and (not js or (
                _close(wk_["funding_gross_ann"], sum(0.0 if j in miss else fund_day for j in js) / len(js) * 365, 1e-9)
                and _close(wk_["price_gross_ann"], sum(0.0 if j in miss else 0.1 * 0.005 for j in js) / len(js) * 365, 1e-9))),
                   f"{tag}: weekday {wk_['weekday']} gross legs must exclude the missing-price days")
        miss_info = pm["price_leg_missing"]
        _check(miss_info["coin_days_in_overlap"] == k_ and miss_info["coin_days_with_position"] == k_, f"{tag}: missing coin-days not counted")
        _check(_close(miss_info["funding_gross_ann_on_missing_price_days"], k_ * fund_day / 10 * 365, 1e-9)
               and _close(miss_info["share_of_funding_gross_from_missing_price_days"], k_ / 10.0, 1e-12), f"{tag}: missing-day funding share wrong")
        pc = res_x["per_coin"]["AAA"]
        _check(pc["price_leg_missing_days"] == k_ and pc["price_leg_missing_days_with_position"] == k_
               and _close(pc["funding_gross_ann_on_missing_price_days"], k_ * 0.0008 / 10 * 365, 1e-9)
               and _close(pc["share_of_portfolio_funding_gross_from_missing_price_days"], k_ / 10.0, 1e-12)
               and _close(pc["funding_gross_ann"], (10 - k_) * 0.0008 / 10 * 365, 1e-9), f"{tag}: per-coin missing report wrong")
        if k_:
            _check(not _close(pm["costs"]["2x"]["net_ann"], pm["missing_price_variants"]["keep_funding_on_missing_price"]["2x"]["net_ann"], 1e-6),
                   f"{tag}: the primary rule and the variant must differ on a fixture with missing days")
        else:
            _check(_close(pm["costs"]["2x"]["net_ann"], pm["missing_price_variants"]["keep_funding_on_missing_price"]["2x"]["net_ann"], 1e-12)
                   and miss_info["share_of_funding_gross_from_missing_price_days"] == 0.0, f"{tag}: no missing day, no difference")

    # (a) one price missing on either venue kills the day it ends and the day it starts (P(d) and P(d-1) both matter)
    for venue_, pbm, phm in (("bitstamp", {d: v for d, v in pb.items() if d != ds2 + 5}, ph),
                             ("hyperliquid", pb, {d: v for d, v in ph.items() if d != ds2 + 5})):
        r_ = evaluate_px(eng, ser_pos, _px_from(eng, pbm, phm), ["AAA"], *win)
        check_missing(f"{venue_} price at axis day 5 missing", *r_, {5, 6})
        _check(r_[0]["portfolio"]["mismatch"]["coin_days_with_both_prices"] == 9 and r_[0]["per_coin"]["AAA"]["mismatch"]["coin_days_with_both_prices"] == 9,
               "a coin-day without both prices must not count in the mismatch denominator")
    # (b) window edges: the price before the window is needed by day 0; the last window day needs axis days 8 and 9 only
    for tag_, gone, miss_ in (("axis day s0-1 missing", ds2 - 1, {0}), ("axis day s0 missing", ds2, {0, 1}),
                              ("axis day s0-2 not used", ds2 - 2, set()), ("last window day missing", ds2 + 9, {9}),
                              ("axis day after the window not used", ds2 + 10, set())):
        r_ = evaluate_px(eng, ser_pos, _px_from(eng, {d: v for d, v in pb.items() if d != gone}, ph), ["AAA"], *win)
        check_missing(tag_, *r_, miss_)
    # (c) a dormant listing (ENA-like): only four daily bars; only the two days with both neighbouring bars earn anything
    dorm = {d: v for d, v in pb.items() if d in (ds2 + 2, ds2 + 3, ds2 + 4, ds2 + 8)}
    r_ = evaluate_px(eng, ser_pos, _px_from(eng, dorm, ph), ["AAA"], *win)
    check_missing("dormant listing with 4 bars", *r_, {0, 1, 2, 5, 6, 7, 8, 9})
    _check(_close(r_[0]["portfolio"]["costs"]["2x"]["net_ann"], (2 * fday - cost_m(2)) / 10 * 365, 1e-9), "a dormant listing must earn only its two complete days")
    # (d) no price at all on one venue: nothing earned, cost still paid
    r_ = evaluate_px(eng, ser_pos, _px_from(eng, pb, {ds2 + 5: 100.0}), ["AAA"], *win)
    _check(r_[0]["portfolio"]["components"]["funding_gross_ann"] == 0.0 and r_[0]["portfolio"]["components"]["price_gross_ann"] == 0.0
           and _close(r_[0]["portfolio"]["costs"]["2x"]["net_ann"], -cost_m(2) / 10 * 365, 1e-9)
           and r_[0]["portfolio"]["price_leg_missing"]["share_of_funding_gross_from_missing_price_days"] == 1.0, "no price series: no earnings, costs stay")
    # (e) two coins, only AAA with a gap: the share is of the PORTFOLIO's funding gross; BBB has none
    pxd2 = {"AAA": _px_from(eng, {d: v for d, v in pb.items() if d != ds2 + 5}, ph)["AAA"], "BBB": pxd["AAA"]}
    res2, daily2, rows2 = evaluate_px(eng, {"AAA": ser_pos["AAA"], "BBB": ser_pos["AAA"]}, pxd2, ["AAA", "BBB"], *win)
    _check(all(r["n_active"] == 2 and abs(r["weight"] - 0.1) < 1e-15 for r in daily2), "two active coins weigh 1/10 each")
    pm2 = res2["portfolio"]["price_leg_missing"]
    _check(pm2["coin_days_in_overlap"] == 2 and _close(pm2["share_of_funding_gross_from_missing_price_days"], 0.1, 1e-12)
           and _close(res2["per_coin"]["AAA"]["share_of_portfolio_funding_gross_from_missing_price_days"], 0.1, 1e-12)
           and res2["per_coin"]["BBB"]["share_of_portfolio_funding_gross_from_missing_price_days"] == 0.0
           and res2["per_coin"]["BBB"]["price_leg_missing_days_with_position"] == 0
           and res2["per_coin"]["BBB"]["funding_gross_ann_on_missing_price_days"] == 0.0, "share of the portfolio funding gross wrong")
    for m in (1, 2, 3):
        _check(_close(res2["portfolio"]["costs"][f"{m}x"]["net_ann"], (20 * fday - 2 * fday - 2 * cost_m(m)) / 10 * 365, 1e-9)
               and _close(res2["portfolio"]["missing_price_variants"]["keep_funding_on_missing_price"][f"{m}x"]["net_ann"],
                          (20 * fday - 2 * (fday - fund_day) - 2 * cost_m(m)) / 10 * 365, 1e-9), f"two-coin {m}x nets wrong")
    # (f) a missing price on a day without a position is counted in overlap but not with a position, and earns nothing anyway
    ser_flat = g._series_from({ds2 + j: 0.0001 for j in days}, {ds2 + j: 0.0 for j in days})
    r_ = evaluate_px(eng, ser_flat, _px_from(eng, {d: v for d, v in pb.items() if d != ds2 + 5}, ph), ["AAA"], *win)
    _check(r_[0]["portfolio"]["price_leg_missing"]["coin_days_in_overlap"] == 2 and r_[0]["portfolio"]["price_leg_missing"]["coin_days_with_position"] == 0
           and r_[0]["per_coin"]["AAA"]["price_leg_missing_days"] == 2 and r_[0]["per_coin"]["AAA"]["price_leg_missing_days_with_position"] == 0
           and r_[0]["portfolio"]["price_leg_missing"]["share_of_funding_gross_from_missing_price_days"] is None, "no-position missing days must be counted apart")
    # (g) missing prices on days outside the coin's overlap (its funding ends on day 6) are not coin-days of the window
    ser_short = g._series_from({ds2 + j: 0.0008 for j in range(-14, 7)}, {ds2 + j: 0.0 for j in range(-14, 7)})
    r_ = evaluate_px(eng, ser_short, _px_from(eng, {d: v for d, v in pb.items() if d not in (ds2 + 5, ds2 + 8)}, ph), ["AAA"], *win)
    _check(len(r_[2]) == 7 and r_[0]["portfolio"]["price_leg_missing"]["coin_days_in_overlap"] == 2
           and r_[0]["portfolio"]["price_leg_missing"]["coin_days_with_position"] == 2
           and r_[0]["per_coin"]["AAA"]["price_leg_missing_days"] == 2 and r_[0]["per_coin"]["AAA"]["price_leg_missing_days_with_position"] == 2,
           "missing prices outside the overlap must not be counted")
    _check(res["portfolio"]["price_leg_missing"]["coin_days_in_overlap"] == 0 and res["portfolio"]["price_leg_missing"]["coin_days_with_position"] == 0
           and res["portfolio"]["price_leg_missing"]["share_of_funding_gross_from_missing_price_days"] == 0.0, "no price missing in the full fixture")
    log("missing price rule and keep_funding_on_missing_price variant ok")

    # 4) mark-mismatch guard: |P_B - P_H| > 2 % of P_H, strict, on either side; flagged coin-days are NOT dropped
    for a, b, want in ((102.0, 100.0, False), (102.0001, 100.0, True), (98.0, 100.0, False), (97.9999, 100.0, True),
                       (100.0, 100.0, False), (50.0, 49.0, True), (51.0, 50.0, False), (51.01, 50.0, True)):
        _check(mismatch_flag(a, b) is want, f"mismatch_flag({a}, {b}) must be {want}")
    _check(mismatch_flag(100.0, 102.0) is False and mismatch_flag(100.0, 102.1) is True,
           "the 2 % is of P_H (denominator), not of P_B")
    pbf = {d: 100.0 for d in range(ds2 - 3, ds2 + 14)}
    phf = {d: 100.0 for d in range(ds2 - 3, ds2 + 14)}
    phf[ds2 + 3] = 98.0                                              # 2.04 % above P_H: flagged (2 > 0.02 * 98)
    phf[ds2 + 6] = 100.0 / 1.0199                                    # 1.99 %: not flagged
    phf[ds2 + 8] = 100.0 / 1.0201                                    # 2.01 %: flagged
    res_g, daily_g, rows_g = evaluate_px(eng, ser_pos, _px_from(eng, pbf, phf), ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    fl = {r["date"]: r["flagged"] for r in rows_g}
    _check([d for d, f in fl.items() if f] == ["2026-03-04", "2026-03-09"], f"flag set wrong: {fl}")
    mm = res_g["portfolio"]["mismatch"]
    _check(mm["coin_days_with_both_prices"] == 10 and mm["flagged_coin_days"] == 2 and abs(mm["share_flagged"] - 0.2) < 1e-15
           and mm["flagged_coin_days_with_position"] == 2 and mm["tolerance"] == 0.02, "mismatch share / counts wrong")
    pcm = res_g["per_coin"]["AAA"]["mismatch"]
    _check(pcm["flagged_coin_days"] == 2 and pcm["coin_days_with_both_prices"] == 10 and abs(pcm["share_flagged"] - 0.2) < 1e-15
           and pcm["flagged_coin_days_with_position"] == 2, "per-coin flagged count wrong")
    _check(_close(pcm["max_abs_mismatch"], 100.0 / 98.0 - 1.0, 1e-12), "max |mismatch| wrong")
    # primary numbers keep flagged coin-days; the descriptive 'without' drops the flagged axis day and the day after
    earned_all = [r["earned_funding"] + r["earned_price"] for r in rows_g]
    want_with = (0.1 * sum(earned_all) - 0.1 * 2 * 2 * 6.5e-4) / 10 * 365
    _check(_close(res_g["portfolio"]["costs"]["2x"]["net_ann"], want_with, 1e-9)
           and _close(res_g["portfolio"]["mismatch_flag_variants"]["with_flagged_coin_days"]["2x"]["net_ann"], want_with, 1e-9),
           "flagged coin-days must NOT be dropped in the primary numbers")
    drop_idx = {3, 4, 8, 9}                                          # flagged days 3 and 8 (0-based) and the days after
    want_wo = (0.1 * sum(e for j, e in enumerate(earned_all) if j not in drop_idx) - 0.1 * 2 * 2 * 6.5e-4) / 10 * 365
    wov = res_g["portfolio"]["mismatch_flag_variants"]
    _check(wov["coin_days_dropped_in_without"] == 4 and _close(wov["without_flagged_coin_days"]["2x"]["net_ann"], want_wo, 1e-9),
           "without-variant must drop the flagged day and the day after, keeping position and cost")
    _check(not _close(want_wo, want_with, 1e-6), "fixture must make the variants differ")
    # a flagged day at the very last window day drops only that day (no day after in the window)
    phl = dict(pbf)
    phl[ds2 + 9] = 98.0
    res_l = evaluate_px(eng, ser_pos, _px_from(eng, pbf, phl), ["AAA"], date(2026, 3, 1), date(2026, 3, 10))[0]
    _check(res_l["portfolio"]["mismatch_flag_variants"]["coin_days_dropped_in_without"] == 1, "flag on the last day drops one coin-day")
    # a flag on the axis day BEFORE the window (s0-1) drops day s0 (its return starts there)
    phs = dict(pbf)
    phs[ds2 - 1] = 98.0
    res_s = evaluate_px(eng, ser_pos, _px_from(eng, pbf, phs), ["AAA"], date(2026, 3, 1), date(2026, 3, 10))[0]
    _check(res_s["portfolio"]["mismatch_flag_variants"]["coin_days_dropped_in_without"] == 1 and res_s["portfolio"]["mismatch"]["flagged_coin_days"] == 0,
           "a flag at s0-1 must drop day s0 but is not a window coin-day")
    # a flagged day and a missing price on overlapping days: the primary drops missing days, 'without' also drops the flagged
    # day and the day after (once, no double subtraction), and the variant that keeps funding differs by the missing days only
    pbc = {d: v for d, v in pbf.items() if d != ds2 + 4}                 # Bitstamp bar missing: days 4 and 5 have no price leg
    phc = dict(pbf)
    phc[ds2 + 3] = 98.0                                                 # flagged at axis day 3: days 3 and 4 dropped in 'without'
    res_c2, daily_c2, rows_c2 = evaluate_px(eng, ser_pos, _px_from(eng, pbc, phc), ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    _check([r["price_missing"] for r in rows_c2] == [0, 0, 0, 0, 1, 1, 0, 0, 0, 0] and [r["flagged"] for r in rows_c2] == [0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
           "combined fixture: missing days 4, 5 and flagged day 3")
    earned_c = [r["earned_funding"] + r["earned_price"] for r in rows_c2]
    _check(earned_c[4] == 0.0 and earned_c[5] == 0.0 and all(earned_c[j] > 0.0007 for j in (0, 1, 2, 3, 6, 7, 8, 9)), "missing days earn nothing, others at least their funding")
    wv = res_c2["portfolio"]["mismatch_flag_variants"]
    want_c = (0.1 * sum(earned_c) - 0.1 * 2 * 2 * 6.5e-4) / 10 * 365
    want_c_wo = (0.1 * sum(e for j, e in enumerate(earned_c) if j not in (3, 4)) - 0.1 * 2 * 2 * 6.5e-4) / 10 * 365
    want_c_kf = (0.1 * (sum(earned_c) + 2 * 0.0008) - 0.1 * 2 * 2 * 6.5e-4) / 10 * 365
    _check(_close(res_c2["portfolio"]["costs"]["2x"]["net_ann"], want_c, 1e-9) and _close(wv["with_flagged_coin_days"]["2x"]["net_ann"], want_c, 1e-9),
           "primary net with a flagged day and missing days wrong")
    _check(wv["coin_days_dropped_in_without"] == 2 and _close(wv["without_flagged_coin_days"]["2x"]["net_ann"], want_c_wo, 1e-9),
           "'without' must not earn funding on a missing-price day and must drop the flagged day and the day after")
    _check(_close(res_c2["portfolio"]["missing_price_variants"]["keep_funding_on_missing_price"]["2x"]["net_ann"], want_c_kf, 1e-9),
           "keep_funding_on_missing_price must add back the funding of the missing days only")
    _check(res_c2["portfolio"]["mismatch"]["flagged_coin_days"] == 1 and res_c2["portfolio"]["mismatch"]["coin_days_with_both_prices"] == 9,
           "flagged coin-days are still counted (and not dropped) in the primary")
    log("mismatch guard ok")

    # 5) Bitstamp daily notional: close * base volume of the bar closing at axis d; median, p10, share strictly < 50k
    for v, want in (([10_000.0 * k for k in range(1, 12)], 20_000.0), ([10_000.0 * k for k in range(1, 11)], 19_000.0)):
        _check(_close(volume_block(v)["p10_usd"], want, 1e-9), f"10th percentile wrong for {len(v)} values")
    vb = volume_block([49_999.99, 50_000.0, 50_000.01, 10.0])
    _check(vb["share_below_50k"] == 0.5 and vb["coin_days"] == 4 and _close(vb["median_usd"], 49_999.995, 1e-6), "50k boundary: strictly below")
    _check(volume_block([50_000.0])["share_below_50k"] == 0.0 and volume_block([49_999.999999])["share_below_50k"] == 1.0, "50k boundary wrong")
    _check(volume_block([nan, nan])["coin_days"] == 0 and volume_block([nan, 1.0])["coin_days"] == 1, "NaN notional must not count")
    vol = {ds2 + j: 1000.0 * (j + 4) for j in range(-3, 14)}          # base volume of the bar closing at axis day
    pxv = _px_from(eng, pb, ph, vol)
    res_v, _, rows_v = evaluate_px(eng, ser_pos, pxv, ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    _check(_close(rows_v[0]["bitstamp_notional_usd"], pb[ds2] * 4000.0, 1e-6) and
           _close(rows_v[1]["bitstamp_notional_usd"], pb[ds2 + 1] * 5000.0, 1e-6),
           "notional of day d must be close * volume of the bar closing at d (opened d-1)")
    _check(res_v["per_coin"]["AAA"]["bitstamp_notional"]["coin_days"] == 10, "volume coin-days wrong")
    log("volume ok")

    # 6) correlation between the funding gap and the price-gap return (the key diagnostic)
    cb = corr_block([1.0, 2.0, 3.0, 4.0], [-2.0, -4.0, -6.0, -8.0])
    _check(_close(cb["corr"], -1.0, 1e-12) and _close(cb["slope_y_on_x"], -2.0, 1e-12) and cb["n"] == 4, "corr/slope of an exact line wrong")
    xs = np.array([0.1, 0.5, -0.3, 0.9, 0.2])
    ys = np.array([0.3, -0.2, 0.8, 0.1, 0.5])
    cb = corr_block(xs, ys)
    _check(_close(cb["corr"], np.corrcoef(xs, ys)[0, 1], 1e-12) and _close(cb["slope_y_on_x"], np.polyfit(xs, ys, 1)[0], 1e-12), "corr/slope differ from numpy")
    _check(corr_block([1, 2], [1, 2])["corr"] is None and corr_block([1, 1, 1], [1, 2, 3])["corr"] is None
           and corr_block([1, 1, 1], [1, 2, 3])["slope_y_on_x"] is None, "degenerate correlation must be None")
    # a series where price loses the gap one-for-one: pg = -G, so corr = -1, slope = -1, S*pg = -S*G
    rng = np.random.default_rng(550)
    gseries = {ds2 + j: 0.0008 + 0.0004 * rng.standard_normal() for j in days}      # H - B with B = 0
    ser_v = g._series_from(gseries, {ds2 + j: 0.0 for j in days})
    pbx, phx = {}, {}
    pbx[ds2 - 3], phx[ds2 - 3] = 100.0, 100.0
    for j in range(-2, 14):
        gj = gseries[ds2 + j]
        phx[ds2 + j] = phx[ds2 + j - 1]                                  # Hyperliquid flat
        pbx[ds2 + j] = pbx[ds2 + j - 1] * (1.0 - gj)                     # r_B = -G, r_H = 0
    res_c, daily_c, rows_c = evaluate_px(eng, ser_v, _px_from(eng, pbx, phx), ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    pc_ = res_c["portfolio"]["price_gap_vs_funding_gap"]
    _check(pc_["pooled_G_vs_pricegap_return"]["n"] == 10 and _close(pc_["pooled_G_vs_pricegap_return"]["corr"], -1.0, 1e-9)
           and _close(pc_["pooled_G_vs_pricegap_return"]["slope_y_on_x"], -1.0, 1e-9), "price legs losing the gap must give corr -1, slope -1")
    _check(_close(res_c["per_coin"]["AAA"]["price_gap_vs_funding_gap"]["G_vs_pricegap_return"]["corr"], -1.0, 1e-9), "per-coin corr wrong")
    _check(_close(pc_["price_to_funding_ratio"], -1.0, 1e-9) and pc_["position_days"] == 10, "price/funding ratio wrong")
    _check(_close(res_c["portfolio"]["components"]["price_gross_ann"], -res_c["portfolio"]["components"]["funding_gross_ann"], 1e-9),
           "price leg must cancel the funding gross when it loses the gap")
    _check(pc_["mean_of_per_coin_corr"] is not None and _close(pc_["mean_of_per_coin_corr"], -1.0, 1e-9), "mean of per-coin corr wrong")
    # a flat window gives an undefined correlation (zero variance), not a number
    flat = evaluate_px(eng, g._series_from({ds2 + j: 0.0008 for j in days}, {ds2 + j: 0.0 for j in days}), pxd, ["AAA"], date(2026, 3, 1), date(2026, 3, 10))[0]
    _check(flat["portfolio"]["price_gap_vs_funding_gap"]["pooled_G_vs_pricegap_return"]["corr"] is None, "constant G must give corr None")
    log("correlation ok")

    # 7) statistics: Newey-West lag 20 (independent implementation), halves, top-10 share, annualised mean, three bases
    rng = np.random.default_rng(574)
    x = np.cumsum(rng.normal(0, 1e-4, 80)) * 0.1 + 2e-4

    def nw(x, lag):
        z = x - x.mean()
        s = float(z @ z)
        for l in range(1, lag + 1):
            s += 2.0 * (1.0 - l / (lag + 1.0)) * float(z[l:] @ z[:-l])
        return x.mean() / (math.sqrt(s) / len(x))

    sb = stats_px(eng, x)
    _check(abs(sb["nw_t"] - nw(x, 20)) < 1e-9 and abs(sb["nw_t"] - nw(x, 19)) > 1e-6 and abs(sb["nw_t"] - nw(x, 21)) > 1e-6
           and abs(sb["nw_t"] - nw(x, 10)) > 1e-6, "Newey-West lag is not exactly 20")
    _check(sb["nw_lag"] == 20 and abs(sb["net_ann"] - x.mean() * 365) < 1e-12 and sb["n_days"] == 80, "net_ann is not mean * 365")
    _check(sb["halves"] == g.halves_ann(x) and sb["top10_day_share"] == g.top_share(x), "halves / top-10 share not from the engine")
    xn = x.copy()
    xn[5] = nan
    _check(stats_px(eng, xn)["n_days"] == 79 and _close(stats_px(eng, xn)["net_ann"], np.nanmean(xn) * 365), "NaN days must not count")
    h = g.halves_ann(np.arange(1.0, 8.0))
    _check((h["n_first"], h["n_second"]) == (4, 3), "halves must split ceil(n/2) / floor(n/2)")
    ts = np.array([10.0] + [1.0] * 9 + [-1.0, 0.5])
    _check(abs(g.top_share(ts) - 19.0 / 18.5) < 1e-12 and g.top_share(np.array([1.0] * 9)) is None, "top-10 share guards wrong")
    vw = views(0.1)
    _check(vw["one_leg_notional"] == 0.1 and _close(vw["two_leg_capital_1x_margin"], 0.05) and _close(vw["stake_2x_leverage"], 0.1),
           "capital view must be net / 2, stake at 2x leverage net x 2 / 2")
    _check(_close(vw["minus_bill"]["one_leg_notional"], 0.1 - 0.0413) and _close(vw["minus_bill"]["two_leg_capital_1x_margin"], 0.05 - 0.0413)
           and _close(vw["minus_bill"]["stake_2x_leverage"], 0.1 - 0.0413), "excess over the 4.13 % bill wrong")
    _check(views(None) is None and views(nan) is None, "undefined net must have no views")
    _check(_close(sb["views"]["two_leg_capital_1x_margin"], sb["net_ann"] / 2), "stats must carry the capital view")
    log("statistics ok")

    # 8) bootstrap: 30-day moving blocks, seeded, 5th/95th percentile of the annualised mean (independent re-implementation)
    xb = np.cumsum(np.random.default_rng(3).normal(0, 1e-3, 100)) * 0.01 + 1e-4
    bb = block_bootstrap(xb)
    n_b, nb_b = 100, 4
    starts = np.random.default_rng(550).integers(0, n_b - 30 + 1, size=(2000, nb_b))
    means = []
    for row in starts:
        sample = []
        for s in row:
            sample.extend(xb[s:s + 30])
        means.append(sum(sample[:n_b]) / n_b * 365)
    lo, hi = np.percentile(means, [5, 95])
    _check(_close(bb["lo"], lo, 1e-9) and _close(bb["hi"], hi, 1e-9) and bb["block_days"] == 30 and bb["reps"] == 2000 and bb["seed"] == 550
           and bb["n_days"] == 100, "bootstrap interval differs from the independent implementation")
    _check(block_bootstrap(xb) == bb, "bootstrap must be deterministic")
    _check(block_bootstrap(xb, block=29)["lo"] != bb["lo"] and block_bootstrap(xb, seed=551)["lo"] != bb["lo"], "block and seed must matter")
    ix = boot_indices(70, 30, [5, 40, 10])
    _check(len(ix) == 70 and list(ix[:30]) == list(range(5, 35)) and list(ix[30:60]) == list(range(40, 70)) and list(ix[60:]) == list(range(10, 20)),
           "resample must be consecutive blocks cut to n")
    _check(block_bootstrap(np.full(60, 1e-4))["lo"] == block_bootstrap(np.full(60, 1e-4))["hi"] and
           _close(block_bootstrap(np.full(60, 1e-4))["lo"], 1e-4 * 365, 1e-12), "constant series must give a point interval")
    _check(block_bootstrap(np.ones(29))["lo"] is None and block_bootstrap(np.ones(30))["lo"] is not None, "need at least one block of days")
    _check(block_bootstrap(np.r_[np.ones(40), np.full(5, nan)])["n_days"] == 40, "NaN days must not enter the bootstrap")
    log("bootstrap ok")

    # 9) day-of-week split by the weekday of the axis day (2026-03-02 is a Monday)
    pbw = {ds2 + j: 100.0 for j in range(-3, 20)}
    res_w, daily_w, _ = evaluate_px(eng, ser_pos, _px_from(eng, pbw, dict(pbw)), ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
    wk = {r["weekday"]: r for r in res_w["portfolio"]["weekday_2x"]}
    _check(date(2026, 3, 2).weekday() == 0 and [r["weekday"] for r in res_w["portfolio"]["weekday_2x"]] == list(WEEKDAYS), "weekday labels wrong")
    _check(wk["Mon"]["n_days"] == 2 and wk["Tue"]["n_days"] == 2 and wk["Sun"]["n_days"] == 2 and sum(r["n_days"] for r in wk.values()) == 10,
           f"weekday day counts wrong: {[(k, v['n_days']) for k, v in wk.items()]}")
    byd = {r["date"]: r for r in daily_w}
    _check(_close(wk["Mon"]["net_2x_ann"], (byd["2026-03-02"]["net_2x"] + byd["2026-03-09"]["net_2x"]) / 2 * 365, 1e-12), "Monday split must average Mar 2 and Mar 9")
    _check(_close(wk["Tue"]["net_2x_ann"], (byd["2026-03-03"]["net_2x"] + byd["2026-03-10"]["net_2x"]) / 2 * 365, 1e-12), "Tuesday split must average Mar 3 and Mar 10")
    _check(wk["Wed"]["n_days"] == 1 and _close(wk["Wed"]["net_2x_ann"], byd["2026-03-04"]["net_2x"] * 365, 1e-12), "Wednesday split must be Mar 4 only")
    _check(_close(wk["Sun"]["funding_gross_ann"], 0.1 * 0.0008 * 365, 1e-9) and _close(wk["Sun"]["price_gross_ann"], 0.0, 1e-12), "weekday gross components wrong")
    log("weekday ok")

    # 10) decision boundaries: 2x net > 0, t >= 2, both halves > 0, top-10 share < 0.5 (strict); 1x > 0 for PARTIAL
    D = decide_px
    ok = (0.1, 0.05, 2.0, 0.01, 0.01, 0.3)
    _check(D(*ok) == "DATA_PASS", "all conditions at their boundary must pass")
    _check(D(0.1, 0.05, 1.9999999, 0.01, 0.01, 0.3) == "PARTIAL", "t just below 2 must not pass")
    _check(D(0.1, 1e-12, 3.0, 0.01, 0.01, 0.3) == "DATA_PASS" and D(0.1, 0.0, 3.0, 0.01, 0.01, 0.3) == "PARTIAL", "2x net must be strictly > 0")
    _check(D(0.1, 0.05, 3.0, 0.0, 0.01, 0.3) == "PARTIAL" and D(0.1, 0.05, 3.0, 0.01, 0.0, 0.3) == "PARTIAL"
           and D(0.1, 0.05, 3.0, -0.01, 0.01, 0.3) == "PARTIAL", "each half must be strictly > 0")
    _check(D(0.1, 0.05, 3.0, 0.01, 0.01, 0.4999999) == "DATA_PASS" and D(0.1, 0.05, 3.0, 0.01, 0.01, 0.5) == "PARTIAL"
           and D(0.1, 0.05, 3.0, 0.01, 0.01, 0.50000001) == "PARTIAL", "top-10 share must be strictly below 0.5")
    _check(D(0.1, 0.05, 3.0, 0.01, 0.01, None) == "PARTIAL" and D(0.1, 0.05, 3.0, 0.01, 0.01, nan) == "PARTIAL", "undefined share must fail")
    _check(D(0.1, 0.05, 3.0, 0.01, 0.01, 0.0) == "DATA_PASS", "a zero share is below 0.5")
    _check(D(1e-12, -0.01, 3.0, 0.01, 0.01, 0.3) == "PARTIAL" and D(0.0, -0.01, 3.0, 0.01, 0.01, 0.3) == "NULL", "1x net must be strictly > 0")
    _check(D(0.1, 0.05, None, 0.01, 0.01, 0.3) == "PARTIAL" and D(0.1, 0.05, nan, 0.01, 0.01, 0.3) == "PARTIAL", "undefined t must fail")
    _check(D(None, None, None, None, None, None) == "NULL" and D(-1, -2, -3, -1, -1, 0.1) == "NULL", "empty or negative must be NULL")
    log("decision ok")

    # 11) the engine and the lane agree: weights 1/10 (<= 10 active) and 1/11 (11 active), turnover at the weighted position
    ser11 = {}
    for i in range(11):
        ser11[f"C{i}"] = g._series_from({ds2 + j: 0.0008 for j in days}, {ds2 + j: 0.0 for j in days})["AAA"]
    px11 = {f"C{i}": _px_from(eng, pb, ph)["AAA"] for i in range(11)}
    res11, daily11, _ = evaluate_px(eng, ser11, px11, list(ser11), date(2026, 3, 1), date(2026, 3, 3))
    _check(all(r["n_active"] == 11 and abs(r["weight"] - 1 / 11) < 1e-15 for r in daily11), "11 active must weigh 1/11")
    _check(abs(daily11[0]["price_earned"] - 11 * (1 / 11) * 0.005) < 1e-12, "equal weight across 11 coins on the price leg wrong")
    log("weights ok")

    # 12) end of window: no price after axis day 2026-11-30 may enter (the bar opened 2026-11-30 is a seen day)
    e0, w0 = g.day_num(date(2026, 11, 20)), g.day_num(date(2026, 11, 30))
    fdays = {e0 - 20 + j: 0.0008 for j in range(0, 45)}
    ser_e = g._series_from(fdays, {k: 0.0 for k in fdays})
    prices = {d: 100.0 * 1.001 ** (d - e0) for d in range(e0 - 3, w0 + 5)}
    poisoned = dict(prices)
    poisoned[w0 + 1] = 1e9                                                  # the bar opened 2026-11-30
    poisoned[w0 + 2] = 1e9
    clean_px = {"AAA": {v: axis_series(parse_bars(synth_bars(prices if v == "bitstamp" else {d: 100.0 for d in prices}), v),
                                       g.day_num(WINDOW_START) - 1, w0) for v in VENUES}}
    pois_px = {"AAA": {v: axis_series(parse_bars(synth_bars(poisoned if v == "bitstamp" else {d: 100.0 for d in prices}), v),
                                      g.day_num(WINDOW_START) - 1, w0) for v in VENUES}}
    r_clean = evaluate_px(eng, ser_e, clean_px, ["AAA"], date(2026, 11, 20), WINDOW_END)
    r_pois = evaluate_px(eng, ser_e, pois_px, ["AAA"], date(2026, 11, 20), WINDOW_END)
    _check(json.dumps(g._clean(r_clean[0]), sort_keys=True) == json.dumps(g._clean(r_pois[0]), sort_keys=True) and r_clean[1] == r_pois[1],
           "a price after axis day 2026-11-30 changed the result")
    _check(len(r_clean[1]) == 11 and r_clean[1][-1]["date"] == "2026-11-30", "window must end on 2026-11-30")
    log("window end ok")

    # 13) L-01 / L-02: every pinned file is hashed and the measurement parses those bytes; verified before AND after; a
    # failed second check writes nothing; the real entry point has no --data/--out
    h_day = lambda c, d: 0.0004                                              # noqa: E731
    b_day = lambda c, d: 0.0001                                              # noqa: E731
    pbf_ = lambda c, d: 100.0 * 1.0005 ** (d - 20_000)                       # noqa: E731
    phf_ = lambda c, d: 100.0 * 1.0003 ** (d - 20_000)                       # noqa: E731
    lo_d, hi_d = g.day_num(date(2025, 11, 20)), g.day_num(date(2026, 1, 20))

    def root_for(name, **kw):
        return _make_root(eng, tmp / name, kw.pop("coins", ["BTC", "ETH", "SOL"]), lo_d, hi_d, h_day, b_day, pbf_, phf_, **kw)

    lay = root_for("repo_ok")
    summary = run_pipeline(lay)
    _check(sorted(p.name for p in lay.results.iterdir()) == ["coin_days.csv", "portfolio_daily.csv", "summary.json"], "result files not written")
    _check(summary["coins_used"] == ["BTC", "ETH", "SOL"] and "DOGE" in summary["coins_skipped_no_hl_funding"], "skipped coins not reported")
    _check(summary["trials"] == 1 and summary["registry_id"] == "R550" and summary["method"] == "M574", "ids wrong")
    _check(sorted(summary["primary"]["portfolio"]["missing_price_variants"]["keep_funding_on_missing_price"]) == ["1x", "2x", "3x"]
           and "earns nothing" in summary["primary"]["portfolio"]["missing_price_variants"]["primary_rule"]
           and "nothing" in summary["rule"]["missing_price"] and any("PRIMARY missing-price rule" in n for n in summary["notes"]),
           "the summary must state the primary missing-price rule and carry the variant at 1x, 2x and 3x")
    _check(json.loads((lay.results / "summary.json").read_text())["decision"]["outcome"] == summary["decision"]["outcome"], "summary not written")
    _check(summary["decision"]["outcome"] in ("DATA_PASS", "PARTIAL", "NULL") and not list(lay.lane.glob("results.tmp.*")), "outcome / temp dir wrong")
    _check(summary["primary"]["portfolio"]["n_days"] > 0 and summary["primary"]["portfolio"]["components"]["price_gross_ann"] is not None, "pipeline measured nothing")
    try:
        run_pipeline(lay)
        _check(False, "a second run must refuse to replace results/")
    except PxError:
        pass
    # (a) a file edited AFTER the first verification and before the second -> nothing written (price file, funding file, engine)
    for what, rel in (("px", px_rel("hyperliquid", "BTC")), ("funding", "data/bitstamp_perps/funding/dogeusd-perp.csv"),
                      ("engine", GAP_REL), ("pxman", PX_MANIFEST)):
        lay = root_for("repo_after_" + what)
        victim = lay.root / rel

        def corrupt(stage, victim=victim):
            victim.write_bytes(victim.read_bytes() + b"\n")

        try:
            run_pipeline(lay, hook=corrupt)
            _check(False, f"a post-measurement edit of {rel} must stop the run")
        except PxError as e:
            _check(isinstance(e, GapChanged) or "sha256" in str(e), f"unexpected error {e}")
        _check(not lay.results.exists() and not list(lay.lane.glob("results.tmp.*")), "failed second check must write nothing")
    # an edit that restores the pinned hash after the first check but changes the bytes is impossible; a PREREG edit is not
    lay = root_for("repo_after_prereg")
    try:
        run_pipeline(lay, hook=lambda s: lay.prereg.write_text(lay.prereg.read_text() + "\nedited\n"))
        _check(False, "a PREREG edited during the run must stop it")
    except (PxError, prereg.PreregError):
        pass
    _check(not lay.results.exists(), "PREREG edit during the run wrote results")
    # (b) edited BEFORE the run: price file, funding file, R549 engine, my scripts' stand-ins, price manifest (L-01)
    for rel in (px_rel("bitstamp", "ETH"), "data/bitstamp_perps/funding/ethusd-perp.csv", GAP_REL, "lab/stats.py",
                OWN_PINS[1], PX_MANIFEST, "data/bitstamp_gap/hl_funding/BTC.csv"):
        lay = root_for("repo_before_" + rel.replace("/", "_"))
        (lay.root / rel).write_bytes((lay.root / rel).read_bytes() + b"\n")
        try:
            run_pipeline(lay)
            _check(False, f"an edited {rel} must be refused")
        except PxError as e:
            _check("sha256" in str(e), str(e))
        _check(not lay.results.exists(), "refused run wrote results")
    # (c) PREREG edited after the freeze, a symlinked input, a symlinked parent, a missing file
    lay = root_for("repo_prereg")
    lay.prereg.write_text(lay.prereg.read_text() + "\nedited\n")
    try:
        run_pipeline(lay)
        _check(False, "an edited PREREG must be refused")
    except prereg.PreregError:
        pass
    lay = root_for("repo_link")
    real = lay.root / px_rel("bitstamp", "ETH")
    elsewhere = tmp / "elsewhere.csv"
    elsewhere.write_bytes(real.read_bytes())
    real.unlink()
    real.symlink_to(elsewhere)
    try:
        run_pipeline(lay)
        _check(False, "a symlinked input must be refused")
    except PxError as e:
        _check("symlink" in str(e), str(e))
    real.unlink()
    try:
        run_pipeline(lay)
        _check(False, "a missing input must be refused")
    except PxError as e:
        _check("missing" in str(e), str(e))
    lay = root_for("repo_parentlink")
    d_px = lay.root / PX_DIR / "bitstamp"
    d_px.rename(tmp / "moved_bitstamp")
    d_px.symlink_to(tmp / "moved_bitstamp")
    try:
        run_pipeline(lay)
        _check(False, "a symlinked parent directory leaving the repo must be refused")
    except PxError as e:
        _check("outside" in str(e), str(e))
    # (d) price coverage: a funding coin without prices, a manifest with failures, a window the manifest does not cover
    lay = root_for("repo_skip_px", skip_px=("bitstamp/ETH.csv",))
    try:
        run_pipeline(lay)
        _check(False, "a funding coin with no price file must be refused")
    except PxError as e:
        _check("no price history" in str(e), str(e))
    lay = root_for("repo_px_fail", tamper_px_manifest=True)
    try:
        run_pipeline(lay)
        _check(False, "a price manifest with failures must be refused")
    except PxError as e:
        _check("failures" in str(e), str(e))
    for kw in ({"man_start": "2025-11-15T00:00:01Z"}, {"man_end": "2026-11-30T00:00:00Z"}):
        lay = root_for("repo_cov_" + next(iter(kw)), **kw)
        try:
            run_pipeline(lay)
            _check(False, f"a price manifest not covering the PREREG window must be refused: {kw}")
        except PxError as e:
            _check("does not cover" in str(e), str(e))
    lay = root_for("repo_cov_ok", man_start="2025-11-15T00:00:00Z", man_end="2026-12-01T00:00:00Z")
    run_pipeline(lay)
    # a price manifest whose entry disagrees with its CSV (manifest re-pinned and the PREREG re-frozen) is refused
    def repin(lay, rel, new_bytes):
        (lay.root / rel).write_bytes(new_bytes)
        text = lay.prereg.read_text()
        old_line = [ln for ln in text.splitlines() if ln.endswith("  " + rel)][0]
        prereg.sidecar(lay.prereg).unlink()
        lay.prereg.write_text(text.replace(old_line, f"{sha256_bytes(new_bytes)}  {rel}"))
        prereg.freeze(lay.prereg)

    for field, bump, msg in (("rows", 1, "differ from the price manifest"), ("first_time", -DAY_S, "differ from the price manifest"),
                             ("last_time", DAY_S, "differ from the price manifest"), ("sha256", "0" * 64, "not in the price manifest")):
        lay = root_for("repo_manifest_" + field)
        man = json.loads((lay.root / PX_MANIFEST).read_text())
        ent = man["files"]["bitstamp/BTC.csv"]
        ent[field] = bump if field == "sha256" else ent[field] + bump
        repin(lay, PX_MANIFEST, (json.dumps(man, indent=1) + "\n").encode())
        try:
            run_pipeline(lay)
            _check(False, f"a price manifest entry with a wrong {field} must be refused")
        except PxError as e:
            _check(msg in str(e), str(e))
    lay = root_for("repo_manifest_extra")
    man = json.loads((lay.root / PX_MANIFEST).read_text())
    man["files"]["bitstamp/XRP.csv"] = dict(man["files"]["bitstamp/BTC.csv"])
    repin(lay, PX_MANIFEST, (json.dumps(man, indent=1) + "\n").encode())
    try:
        run_pipeline(lay)
        _check(False, "a manifest listing a CSV that is not pinned must be refused")
    except PxError as e:
        _check("differ from the pinned price CSVs" in str(e), str(e))
    # a consistent edit of PREREG.md AND its sidecar during the run passes prereg.verify but must still be caught
    lay = root_for("repo_after_prereg2")

    def refreeze(stage):
        prereg.sidecar(lay.prereg).unlink()
        lay.prereg.write_text(lay.prereg.read_text() + "\nedited and re-frozen\n")
        prereg.freeze(lay.prereg)

    try:
        run_pipeline(lay, hook=refreeze)
        _check(False, "a PREREG re-frozen during the run must stop it")
    except GapChanged:
        pass
    _check(not lay.results.exists() and not list(lay.lane.glob("results.tmp.*")), "re-frozen PREREG wrote results")
    # a price CSV missing from the inputs block, and bad block lines
    lay = root_for("repo_nopin")
    text = lay.prereg.read_text()
    keep_line = [ln for ln in text.splitlines() if ln.endswith(px_rel("hyperliquid", "SOL"))][0]
    prereg.sidecar(lay.prereg).unlink()
    lay.prereg.write_text(text.replace(keep_line + "\n", ""))
    prereg.freeze(lay.prereg)
    try:
        run_pipeline(lay)
        _check(False, "a price CSV that is not pinned must be refused")
    except PxError as e:
        _check("hyperliquid/SOL" in str(e) or "price manifest" in str(e), str(e))
    for bad in ("abc  scripts/x.py", f"{'0' * 64}  /etc/passwd", f"{'0' * 64}  ../x", f"{'0' * 64}  a/./b", f"{'0' * 64} a"):
        try:
            parse_block(f"```inputs\n{bad}\n```")
            _check(False, f"bad inputs line accepted: {bad!r}")
        except PxError:
            pass
    try:
        parse_block(f"```inputs\n{'0' * 64}  a\n{'1' * 64}  a\n```")
        _check(False, "duplicate path accepted")
    except PxError:
        pass
    # (e) the pinned R549 engine really is what runs: a one-byte change in its pinned copy changes behaviour or is refused
    blobs = {rel: (ROOT / rel).read_bytes() for rel in ("lab/stats.py", GAP_REL)}
    changed = dict(blobs)
    changed[GAP_REL] = blobs[GAP_REL].replace(b"THRESH_ANN = 0.05", b"THRESH_ANN = 0.06", 1)
    _check(changed[GAP_REL] != blobs[GAP_REL] and load_engine(changed).gap.THRESH_ANN == 0.06, "the engine must be executed from the given bytes")
    # (f) no override flags
    for flag in ("--data", "--out"):
        try:
            _parse_args([flag, "/tmp/x"])
            _check(False, f"{flag} must not exist")
        except SystemExit:
            pass
    log("verification before and after ok; failed second check writes nothing; no --data/--out")

    # 14) a poisoned bar opened 2026-11-30 (axis 2026-12-01) inside a pinned price CSV does not change a pipeline result
    z0, z1 = g.day_num(WINDOW_START) - 1, g.day_num(WINDOW_END)
    poison = {"bitstamp": {z1: 123.0, z1 + 1: 1e9}, "hyperliquid": {z1: 123.0, z1 + 1: 1e-9}}
    lay_p = root_for("repo_poison", extra_px=poison)
    _check(b"1e-09" in (lay_p.root / px_rel("hyperliquid", "BTC")).read_bytes() or b"1e-9" in (lay_p.root / px_rel("hyperliquid", "BTC")).read_bytes(),
           "the poisoned bar must be present in the pinned file")
    sp = run_pipeline(lay_p)
    _check(json.dumps(g._clean(sp["primary"]), sort_keys=True) == json.dumps(g._clean(summary["primary"]), sort_keys=True)
           and sp["decision"] == summary["decision"], "a price bar after axis day 2026-11-30 changed the pipeline result")
    digest_p, pbytes_p, block_p, blobs_p, used_p, eng_p = verify_before(lay_p)
    px_p = load_all_px(blobs_p, used_p, check_px_manifest(block_p, blobs_p, used_p), eng_p.gap.day_num)
    for v in VENUES:
        _check(min(px_p["BTC"][v]) == z0 and max(px_p["BTC"][v]) == z1 and z1 + 1 not in px_p["BTC"][v] and px_p["BTC"][v][z1][0] == 123.0,
               f"loaded axis days must end at 2026-11-30 and start at 2025-12-04 for {v}: {min(px_p['BTC'][v])}..{max(px_p['BTC'][v])}")
    log("poisoned seen-day bar ignored")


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
        f"NW t(2x) {d['nw_t_2x']}, top-10 share {d['top10_day_share_2x']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
