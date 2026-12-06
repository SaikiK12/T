"""R551 bitstamp_px_fwd (method M575): the FORWARD (gate 1) version of R550 bitstamp_px_v1, on days nobody has read.

R550's rule is UNCHANGED: the same 13 coins, R549's trailing 14-day sign rule on the Hyperliquid-minus-Bitstamp daily
funding gap G_d, 10 slots, 2 bp + 4.5 bp per leg-side (1x, 2x, 3x), equal-notional legs rebalanced daily at no cost,
a coin-day with a missing price leg earns nothing (position and cost stay), a 2 % mark-mismatch guard that reports and
never drops. Only the scored days change: axis days 2026-12-07 .. the look's last day, none of which existed when the
rule was frozen. The R550 runner (scripts/run_bitstamp_px.py) and R549's engine (scripts/run_bitstamp_gap.py) are
hash-pinned by their own frozen lanes and are NOT edited: this runner executes their exact bytes, after verifying them
against the inputs block of experiments/bitstamp_px_fwd/PREREG.md, and calls R550's evaluate_px on the forward window.

Three looks, frozen in the PREREG:
  LOOK 1  90 scored axis days (2026-12-07 .. 2027-03-06), first read on or after 2027-03-07 00:00 UTC.
          FUTILITY_NULL (the lane stops) if the 2x net on one-leg notional is <= 0 or the 5th percentile of its
          moving-block bootstrap (30-day blocks, 2000 draws, seed 551) is below -5 %/yr; otherwise CONTINUE. The look-1
          report is status only and can never say PASS.
  LOOK 2  180 scored axis days (2026-12-07 .. 2027-06-04), first read on or after 2027-06-05 00:00 UTC.
          PASS if 2x net > 0, Newey-West (lag 20) t >= 2.0, both halves of the 180 days > 0 and the 2x annualised net
          after REMOVING the 10 largest daily nets (days, not coin-days) is still > 0. Futility: 2x net <= 0 -> NULL
          (the lane stops). Otherwise CONTINUE (to look 3). The top-10-day share is reported, never required.
  LOOK 3  365 scored axis days (2026-12-07 .. 2027-12-06), first read on or after 2027-12-07 00:00 UTC (the day after
          the last axis day, as at looks 1 and 2). The same PASS rule with t >= 2.0; anything else is NULL. Looks 2
          and 3 share one alpha (one-sided t >= 2.0 at each; PREREG "Alpha shared by looks 2 and 3").
  Net of the 4.13 % bill on the two-leg-capital basis (net / 2) is reported, not required.
  Every look is INCONCLUSIVE (never NULL) when any of the 52 data files (13 coins x Bitstamp price, Hyperliquid price,
  Bitstamp funding, Hyperliquid funding) misses more than 3 % of the window's axis days (observed-day rules as R549/R550),
  or when the scored days are fewer than the look's count. An INCONCLUSIVE look computes no return and is a used look.

The runner REFUSES to run before the look's read date (a UTC clock injected only by the tests; there is no clock, --data
or --out flag), refuses a second run per look (results_look<N>/ exists), refuses look 2 unless look 1 ran and did not
stop the lane, refuses look 3 unless look 2 ran and was CONTINUE or INCONCLUSIVE (a NULL or a PASS at look 2 ends the
lane), and verifies before AND after the measurement (L-01, L-02) the PREREG, the pinned code and every data file of the
fetch-time manifest data/bitstamp_px_fwd/look<N>/fwd_manifest.json (written by scripts/fetch_bitstamp_px_fwd.py). The
manifest's sha256 goes into the receipt. Results are written to a temporary directory renamed into place only after the
second verification passed (receipt.json is inside it).

usage: .venv/bin/python -B scripts/run_bitstamp_px_fwd.py --selftest        # synthetic fixtures under /tmp only
       .venv/bin/python scripts/run_bitstamp_px_fwd.py --status             # read-only: days elapsed, coins, next look date
       .venv/bin/python scripts/run_bitstamp_px_fwd.py --print-inputs       # sha256 lines for the PREREG inputs block
       .venv/bin/python scripts/run_bitstamp_px_fwd.py --look 1|2|3         # frozen real run (owner, on or after the date)
"""
import argparse
import contextlib
import hashlib
import io
import json
import math
import os
import re
import shutil
import sys
import tempfile
import time
import types
from datetime import date, datetime, timedelta, timezone
from datetime import time as dtime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

REGISTRY = "R551"
METHOD = "M575"
LANE_NAME = "bitstamp_px_fwd"
PARENT_LANE = "bitstamp_px_v1"
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO", "ASTER"]
VENUES = ("bitstamp", "hyperliquid")
FWD_START = date(2026, 12, 7)                              # first scored axis day; fixed
LOOK_DAYS = {1: 90, 2: 180, 3: 365}                        # scored axis days at each look
READ_DATES = {1: date(2027, 3, 7), 2: date(2027, 6, 5), 3: date(2027, 12, 7)}  # first UTC day on which the look may be read
PRIOR_LOOK = {2: 1, 3: 2}                                  # the look that must have run, and not stopped the lane, first
DECISION_LOOKS = (2, 3)                                    # looks that can PASS (look 1 is futility-only)
CONTINUING = ("CONTINUE", "INCONCLUSIVE")                  # receipt statuses after which the next look may run
TRAIL_FETCH_DAYS = 15                                      # funding is fetched from FWD_START - 15 days (signal input only)
MISSING_MAX_PCT = 3                                        # a data file may miss at most 3 % of the window's axis days
NW_LAG = 20
T_MIN = 2.0                                                # looks 2 and 3: Newey-West t at or above (one-sided, shared alpha)
BEST_DROP = 10                                             # looks 2 and 3: best daily nets removed (days, not coin-days)
FUTILITY_NET_MAX = 0.0                                     # looks 1-3: 2x net at or below this is futile (look 1 stops the lane, 2/3 NULL)
FUTILITY_P5_MIN = -0.05                                    # look 1: bootstrap 5th percentile strictly below this stops it
BOOT_BLOCK = 30
BOOT_REPS = 2000
BOOT_SEED = 551
BOOT_PCT = (5.0, 95.0)
BILL_ANN = 0.0413
ANN_DAYS = 365
DAY_S = 86_400
HOUR_S = 3_600
STATUS_LOOK1 = ("FUTILITY_NULL", "CONTINUE", "INCONCLUSIVE")
OUTCOME_LOOK2 = ("PASS", "NULL", "CONTINUE", "INCONCLUSIVE")
OUTCOME_LOOK3 = ("PASS", "NULL", "INCONCLUSIVE")

GAP_REL = "scripts/run_bitstamp_gap.py"
PX_REL = "scripts/run_bitstamp_px.py"
SELF_REL = "scripts/run_bitstamp_px_fwd.py"
CODE_PINS = ["scripts/fetch_hl_funding_bitstamp.py", "scripts/fetch_bitstamp_hl_prices.py",
             "scripts/record_bitstamp_perps.py", "scripts/fetch_bitstamp_px_fwd.py", GAP_REL, PX_REL, SELF_REL,
             "lab/stats.py", "lab/prereg.py"]
ENGINE_PINS = (PX_REL, GAP_REL, "lab/stats.py")
PREREG_REL = f"experiments/{LANE_NAME}/PREREG.md"
DATA_DIR = f"data/{LANE_NAME}"
MANIFEST_NAME = "fwd_manifest.json"
PX_SUB, HL_SUB, BS_SUB = "px", "hl_funding", "bs_perps"
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)  # noqa: E731


class FwdError(Exception):
    """Frozen-input, data or integrity failure. The run stops and writes nothing."""


class FwdChanged(FwdError):
    """A pinned file, the PREREG or a fetched data file changed between the two verifications."""


class TooEarly(FwdError):
    """The look's read date has not arrived."""


class AlreadyRun(FwdError):
    """The look already ran (or look 1 stopped the lane)."""


# ----------------------------------------------------------------------------------------------- calendar and rules
def window(look):
    """(first, last) scored axis day of a look, both inclusive."""
    return FWD_START, FWD_START + timedelta(days=LOOK_DAYS[look] - 1)


def read_allowed(now, look):
    """True on or after READ_DATES[look] 00:00 UTC. `now` is a timezone-aware datetime."""
    if now.tzinfo is None:
        raise FwdError("the clock must return a timezone-aware UTC datetime")
    return now >= datetime.combine(READ_DATES[look], dtime(0, 0), tzinfo=timezone.utc)


def axis_days_elapsed(now):
    """Axis days whose closing bar exists at `now`: axis day d is complete at d 00:00 UTC."""
    return max(0, (now.astimezone(timezone.utc).date() - FWD_START).days + 1)


def coverage_ok(missing, n):
    """A file passes when it misses at most MISSING_MAX_PCT % of the n axis days (integer arithmetic, no float)."""
    return missing * 100 <= MISSING_MAX_PCT * n


def futility_status(net2, p5):
    """Look 1. FUTILITY_NULL when the 2x net is <= 0 or the bootstrap 5th percentile is below -5 %/yr; an undefined
    value stops the lane too. Otherwise CONTINUE. Never a pass."""
    def bad(v):
        return v is None or not math.isfinite(v)
    if bad(net2) or net2 <= FUTILITY_NET_MAX or bad(p5) or p5 < FUTILITY_P5_MIN:
        return "FUTILITY_NULL"
    return "CONTINUE"


def net_ex_best(x, k=None):
    """Annualised mean (x 365) of the daily nets that remain after REMOVING the k largest finite daily nets (days of the
    portfolio series, not coin-days). Undefined (None) with k or fewer finite days. Scale-free: it is positive exactly
    when the total exceeds the sum of the k best days. The old top-10-day share is reported by the engine, not gated."""
    k = BEST_DROP if k is None else k
    v = np.asarray(x, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) <= k:
        return None
    return float(np.sort(v)[:-k].mean() * ANN_DAYS)


def _pos(v):
    return v is not None and math.isfinite(v) and v > 0


def decide_pass(net2, t2, half1_2x, half2_2x, ex_best2x):
    """Looks 2 and 3. PASS: 2x net > 0 AND NW (lag 20) t >= 2.0 AND both 2x halves > 0 AND the 2x net after removing the 10
    largest daily nets > 0; else NULL. An undefined value fails the test it enters."""
    ok = (_pos(net2) and t2 is not None and math.isfinite(t2) and t2 >= T_MIN and _pos(half1_2x) and _pos(half2_2x)
          and _pos(ex_best2x))
    return "PASS" if ok else "NULL"


def decision_outcome(look, net2, t2, half1_2x, half2_2x, ex_best2x):
    """PASS (the lane stops), or not. A non-pass is NULL when the 2x net is <= 0 or undefined (futility, both looks) and at
    look 3 (the last look); at look 2 a non-pass with 2x net > 0 is CONTINUE (look 3 may run)."""
    if decide_pass(net2, t2, half1_2x, half2_2x, ex_best2x) == "PASS":
        return "PASS"
    return "CONTINUE" if look == 2 and _pos(net2) else "NULL"


def boot_indices(n, block, starts_row):
    """One resample: the blocks beginning at `starts_row`, each `block` consecutive days, cut to n days."""
    return (np.asarray(starts_row)[:, None] + np.arange(block)[None, :]).ravel()[:n]


def block_bootstrap(x, block=None, reps=None, seed=None, pct=None):
    """Moving-block bootstrap of the annualised mean of the finite days of x: lo / hi percentiles (5th / 95th)."""
    block = BOOT_BLOCK if block is None else block
    reps = BOOT_REPS if reps is None else reps
    seed = BOOT_SEED if seed is None else seed
    pct = BOOT_PCT if pct is None else pct
    v = np.asarray(x, dtype=float)
    v = v[np.isfinite(v)]
    n = len(v)
    if n < block:
        return {"n_days": n, "block_days": block, "reps": reps, "seed": seed, "pct": list(pct), "lo": None, "hi": None}
    nb = -(-n // block)
    starts = np.random.default_rng(seed).integers(0, n - block + 1, size=(reps, nb))
    means = np.array([v[boot_indices(n, block, row)].mean() * ANN_DAYS for row in starts])
    lo, hi = np.percentile(means, pct)
    return {"n_days": n, "block_days": block, "reps": reps, "seed": seed, "pct": list(pct),
            "lo": float(lo), "hi": float(hi)}


# ----------------------------------------------------------------------------------------------- layout and pins
class Layout:
    """Every path the run reads or writes, derived from one root. The real run uses Layout(ROOT) only."""

    def __init__(self, root):
        self.root = Path(root)
        self.lane = self.root / "experiments" / LANE_NAME
        self.prereg = self.root / PREREG_REL
        self.data = self.root / DATA_DIR

    def look_dir(self, look):
        return self.data / f"look{look}"

    def results(self, look):
        return self.lane / f"results_look{look}"


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


_LINE = re.compile(r"([0-9a-f]{64})  (\S+)")


def parse_block(text):
    """The ```inputs block as {relative path: sha256}. Strict: one 'sha256  path' per line, safe paths, no repeats."""
    m = re.search(r"```inputs\n(.*?)```", text, re.S)
    if not m:
        raise FwdError("PREREG has no ```inputs block")
    out = {}
    for ln in m.group(1).strip().splitlines():
        if not ln.strip():
            continue
        g = _LINE.fullmatch(ln.strip())
        if not g:
            raise FwdError(f"bad inputs line {ln!r}")
        want, rel = g.groups()
        parts = Path(rel).parts
        if rel.startswith("/") or ".." in parts or "\\" in rel or str(Path(rel)) != rel:
            raise FwdError(f"unsafe path in inputs block: {rel!r}")
        if rel in out:
            raise FwdError(f"{rel} appears twice in the inputs block")
        out[rel] = want
    return out


def read_pinned(root, block):
    """Read EVERY pinned file once; return {rel: bytes}. Raises on a missing file, a symlink (the file or any parent
    directory), a path outside the root or a hash that differs from the block (L-01)."""
    root = Path(root)
    real_root = root.resolve()
    blobs = {}
    for rel, want in block.items():
        p = root / rel
        if p.is_symlink():
            raise FwdError(f"{rel}: symlink refused")
        if not p.is_file():
            raise FwdError(f"{rel}: missing")
        if not p.resolve().is_relative_to(real_root):
            raise FwdError(f"{rel}: resolves outside the repository")
        data = p.read_bytes()
        got = sha256_bytes(data)
        if got != want:
            raise FwdError(f"{rel}: sha256 {got} != frozen {want}")
        blobs[rel] = data
    return blobs


def verify_prereg(layout):
    """(digest, bytes) of the frozen PREREG; the inputs block is parsed from the very bytes that were hashed."""
    for p in (layout.prereg, prereg.sidecar(layout.prereg)):
        if p.is_symlink():
            raise FwdError(f"{p.name}: symlink refused")
    digest = prereg.verify(layout.prereg)
    data = layout.prereg.read_bytes()
    if sha256_bytes(data) != digest:
        raise FwdError("PREREG changed while it was being verified")
    return digest, data


def read_data(layout, look):
    """Every file of data/bitstamp_px_fwd/look<N>/ except the manifest, hashed against fwd_manifest.json.
    Returns (manifest dict, manifest sha256, {rel under the look dir: bytes}). Symlinks (files or directories), a path
    leaving the repository, an unlisted file, a listed file that is missing and any hash or size difference raise."""
    d = layout.look_dir(look)
    real_root = layout.root.resolve()
    if d.is_symlink() or not d.is_dir():
        raise FwdError(f"{d}: the fetched look directory is missing (run scripts/fetch_bitstamp_px_fwd.py --look {look})")
    if not d.resolve().is_relative_to(real_root):
        raise FwdError(f"{d}: resolves outside the repository")
    mp = d / MANIFEST_NAME
    if mp.is_symlink() or not mp.is_file():
        raise FwdError(f"{MANIFEST_NAME} missing in {d.name}: the fetch did not finish")
    mbytes = mp.read_bytes()
    try:
        man = json.loads(mbytes.decode())
    except ValueError as e:
        raise FwdError(f"{MANIFEST_NAME} is not JSON") from e
    listed = man.get("files") if isinstance(man, dict) else None
    if not isinstance(listed, dict):
        raise FwdError(f"{MANIFEST_NAME} has no files table")
    actual = {}
    for dirpath, dirnames, filenames in os.walk(d, followlinks=False):
        for name in dirnames:
            if (Path(dirpath) / name).is_symlink():
                raise FwdError(f"{Path(dirpath) / name}: symlinked directory refused")
        for name in filenames:
            p = Path(dirpath) / name
            if p.is_symlink():
                raise FwdError(f"{p}: symlink refused")
            rel = p.relative_to(d).as_posix()
            if rel != MANIFEST_NAME:
                actual[rel] = p.read_bytes()
    if set(actual) != set(listed):
        extra, gone = sorted(set(actual) - set(listed)), sorted(set(listed) - set(actual))
        raise FwdError(f"files differ from {MANIFEST_NAME}: unlisted {extra[:3]}, missing {gone[:3]}")
    for rel, ent in listed.items():
        got = sha256_bytes(actual[rel])
        if not isinstance(ent, dict) or ent.get("sha256") != got or ent.get("bytes") != len(actual[rel]):
            raise FwdError(f"{rel}: sha256 {got} differs from {MANIFEST_NAME}")
    return man, sha256_bytes(mbytes), actual


def check_fwd_manifest(man, look):
    """The fetch-time manifest must describe THIS look's window and have been written on or after the read date."""
    s, e = window(look)
    want = {"schema": 1, "lane": LANE_NAME, "look": look, "window_start": s.isoformat(), "window_end": e.isoformat(),
            "n_days": LOOK_DAYS[look]}
    for k, v in want.items():
        if man.get(k) != v:
            raise FwdError(f"{MANIFEST_NAME}: {k} is {man.get(k)!r}, expected {v!r}")
    try:
        fetched = datetime.strptime(man.get("fetch_utc", ""), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as err:
        raise FwdError(f"{MANIFEST_NAME}: bad fetch_utc {man.get('fetch_utc')!r}") from err
    if not read_allowed(fetched, look):
        raise FwdError(f"{MANIFEST_NAME}: fetched {man['fetch_utc']}, before the read date {READ_DATES[look]}")


def verify_before(layout, look):
    """PREREG hash, every code pin, the fetch-time manifest and every data file. Returns a state namespace."""
    digest, pbytes = verify_prereg(layout)
    block = parse_block(pbytes.decode())
    if set(block) != set(CODE_PINS):
        raise FwdError(f"PREREG inputs block must pin exactly the code files: {sorted(set(block) ^ set(CODE_PINS))[:3]}")
    code = read_pinned(layout.root, block)
    man, msha, data = read_data(layout, look)
    check_fwd_manifest(man, look)
    return types.SimpleNamespace(digest=digest, pbytes=pbytes, block=block, code=code, man=man, msha=msha, data=data)


def verify_after(layout, look, st):
    """Same checks after the measurement, from the disk again. Any difference stops the run before any write."""
    try:
        d2, p2 = verify_prereg(layout)
        if d2 != st.digest or p2 != st.pbytes:
            raise FwdChanged("PREREG changed during the run")
        if read_pinned(layout.root, st.block) != st.code:
            raise FwdChanged("a pinned code file changed during the run")
        man2, msha2, data2 = read_data(layout, look)
        if msha2 != st.msha or data2 != st.data:
            raise FwdChanged("a fetched data file or the fetch manifest changed during the run")
    except FwdChanged:
        raise
    except (FwdError, prereg.PreregError) as e:
        raise FwdChanged(f"the inputs changed during the run: {e}") from e
    return True


# ------------------------------------------------------------------------------------------- pinned modules and data
_MODS = {}


def module_from_bytes(name, rel, data):
    mod = types.ModuleType(name)
    mod.__file__ = str(ROOT / rel)
    exec(compile(data, str(ROOT / rel), "exec"), mod.__dict__)  # noqa: S102 - pinned, hash-verified bytes
    return mod


def load_modules(code):
    """(R550 runner module, R549 engine namespace) built from the verified bytes only (cached by hash)."""
    key = tuple(sha256_bytes(code[r]) for r in ENGINE_PINS)
    if key not in _MODS:
        px = module_from_bytes("fwd_pinned_px_runner", PX_REL, code[PX_REL])
        eng = px.load_engine({r: code[r] for r in ENGINE_PINS})
        _MODS[key] = (px, eng)
    return _MODS[key]


def px_path(venue, coin):
    return f"{PX_SUB}/{venue}/{coin}.csv"


def hl_path(coin):
    return f"{HL_SUB}/{coin}.csv"


def bs_path(coin):
    return f"{BS_SUB}/funding/{coin.lower()}usd-perp.csv"


def iso_utc(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def day_start_iso(d, extra_s=0):
    return iso_utc(datetime.combine(d, dtime(0, 0), tzinfo=timezone.utc) + timedelta(seconds=extra_s))


def needed_windows(look):
    """The request windows every fetch manifest must cover: price bars opened in [s-2d, e 00:00), Hyperliquid funding
    in [s-15d, e 01:00), as the fetch wrapper requests them."""
    s, e = window(look)
    return {"px": (day_start_iso(s - timedelta(days=2)), day_start_iso(e)),
            "hl": (day_start_iso(s - timedelta(days=TRAIL_FETCH_DAYS)), day_start_iso(e, HOUR_S))}


def _manifest_json(data, rel):
    try:
        m = json.loads(data[rel].decode())
    except (KeyError, ValueError) as e:
        raise FwdError(f"{rel}: missing or not JSON") from e
    if not isinstance(m, dict):
        raise FwdError(f"{rel}: not an object")
    return m


def check_sub_manifests(data, look):
    """Per-source manifests written by the pinned fetchers: no failures, windows cover the PREREG's, every CSV listed
    with its own sha256. Returns the set of (kind, coin) whose CSV is present."""
    need = needed_windows(look)
    present = set()
    px = _manifest_json(data, f"{PX_SUB}/manifest.json")
    if px.get("failures"):
        raise FwdError(f"price manifest records failures: {px['failures'][:2]}")
    if not (str(px.get("start", "9")) <= need["px"][0] and str(px.get("end_exclusive", "0")) >= need["px"][1]):
        raise FwdError(f"price manifest window {px.get('start')}..{px.get('end_exclusive')} does not cover the look")
    hl = _manifest_json(data, f"{HL_SUB}/manifest.json")
    if hl.get("failures"):
        raise FwdError(f"HL funding manifest records failures: {hl['failures'][:2]}")
    if not (str(hl.get("start", "9")) <= need["hl"][0] and str(hl.get("end_exclusive", "0")) >= need["hl"][1]):
        raise FwdError(f"HL funding manifest window {hl.get('start')}..{hl.get('end_exclusive')} does not cover the look")
    bs = _manifest_json(data, f"{BS_SUB}/manifest.json")
    runs = bs.get("runs")
    if not isinstance(runs, list) or not runs or runs[-1].get("errors"):
        raise FwdError(f"Bitstamp recorder manifest records errors: {(runs or [{}])[-1].get('errors', 'no run')}")
    px_files, hl_files, bs_files = px.get("files", {}), hl.get("files", {}), bs.get("files", {})
    for v in VENUES:
        for c in COINS:
            key, rel = f"{v}/{c}.csv", px_path(v, c)
            if rel in data:
                if px_files.get(key, {}).get("sha256") != sha256_bytes(data[rel]):
                    raise FwdError(f"{rel}: not in the price manifest with this sha256")
                present.add((f"px_{v}", c))
    for c in COINS:
        if hl_path(c) in data:
            if hl_files.get(f"{c}.csv", {}).get("sha256") != sha256_bytes(data[hl_path(c)]):
                raise FwdError(f"{hl_path(c)}: not in the HL funding manifest with this sha256")
            present.add(("hl_funding", c))
        if bs_path(c) in data:
            if bs_files.get(f"funding/{c.lower()}usd-perp.csv", {}).get("sha256") != sha256_bytes(data[bs_path(c)]):
                raise FwdError(f"{bs_path(c)}: not in the Bitstamp recorder manifest with this sha256")
            present.add(("bs_funding", c))
    known = {px_path(v, c) for v in VENUES for c in COINS} | {hl_path(c) for c in COINS} | {bs_path(c) for c in COINS}
    unexpected = {r for r in data if r.endswith(".csv")} - known
    if unexpected:
        raise FwdError(f"unexpected CSV in the fetched data: {sorted(unexpected)[:3]}")
    return present


def load_inputs(px_mod, eng, data, look, present):
    """Parse the verified bytes. Returns (series, pxd): the R549 engine's per-coin series and R550's price dict
    {coin: {venue: {axis day: (close, volume)}}}. An absent file is an empty series (it then fails the coverage test)."""
    g = eng.gap
    s, e = window(look)
    first, last = g.day_num(s) - 1, g.day_num(e)
    series, pxd, days = {}, {}, {}
    try:
        for c in COINS:
            ent = {"bs_sum": {}, "bs_prints": {}, "hl_sum": {}}
            if ("bs_funding", c) in present:
                t, v = g.parse_series(data[bs_path(c)], "time_unix", "funding_rate", 1.0, bs_path(c))
                ent["bs_sum"], ent["bs_prints"] = g.aggregate(t, v, g.BS_PRINTS_PER_DAY)
            if ("hl_funding", c) in present:
                t, v = g.parse_series(data[hl_path(c)], "time", "rate", 1000.0, hl_path(c))
                ent["hl_sum"], _ = g.aggregate(t, v, g.HL_PRINTS_PER_DAY)
            series[c] = ent
            pxd[c] = {}
            for v_ in VENUES:
                pxd[c][v_] = {}
                if (f"px_{v_}", c) in present:
                    bars = px_mod.parse_bars(data[px_path(v_, c)], px_path(v_, c))
                    pxd[c][v_] = px_mod.axis_series(bars, first, last)
    except (px_mod.PxError, g.GapError) as err:
        raise FwdError(str(err)) from err
    return series, pxd


def coverage_report(g, series, pxd, look):
    """Missing axis days per data file over the look's window, the per-file 3 % test and a pooled coin-day count."""
    s, e = window(look)
    s0, s1 = g.day_num(s), g.day_num(e)
    n = s1 - s0 + 1
    files, failing = {}, []
    pooled_missing = 0
    for c in COINS:
        m = {
            "bitstamp_price": sum(1 for d in range(s0, s1 + 1) if d not in pxd[c]["bitstamp"]),
            "hyperliquid_price": sum(1 for d in range(s0, s1 + 1) if d not in pxd[c]["hyperliquid"]),
            "bitstamp_funding": sum(1 for d in range(s0, s1 + 1) if not (series[c]["bs_sum"].get(d) or (0, 0, False))[2]),
            "hyperliquid_funding": sum(1 for d in range(s0, s1 + 1) if not (series[c]["hl_sum"].get(d) or (0, 0, False))[2]),
        }
        files[c] = m
        for kind, miss in m.items():
            if not coverage_ok(miss, n):
                failing.append([c, kind, miss])
        for d in range(s0, s1 + 1):
            leg = all(d - k in pxd[c][v] for v in VENUES for k in (0, 1))
            gap = (series[c]["bs_sum"].get(d) or (0, 0, False))[2] and (series[c]["hl_sum"].get(d) or (0, 0, False))[2]
            pooled_missing += int(not (leg and gap))
    return {"n_days": n, "max_missing_pct": MISSING_MAX_PCT, "missing_days_per_file": files, "failing_files": failing,
            "ok": not failing, "pooled_coin_days": n * len(COINS), "pooled_missing_coin_days": pooled_missing,
            "pooled_share_missing": pooled_missing / (n * len(COINS)),
            "definition": ("a data file misses an axis day when it has no bar that closes on it (price) or no observed day "
                           "(Bitstamp 3 prints and Hyperliquid 24 prints on distinct hours, funding); a file fails when "
                           f"missing * 100 > {MISSING_MAX_PCT} * n_days; the pooled count is reported, not tested")}


# ------------------------------------------------------------------------------------------------------- the looks
def read_receipt(layout, look):
    """The receipt of a finished look, or None."""
    p = layout.results(look) / "receipt.json"
    if p.is_symlink() or not p.is_file():
        return None
    return json.loads(p.read_text())


def gate_look(layout, look):
    """Refuse a second run of a look; look 2 unless look 1 ran, look 3 unless look 2 ran, and either unless the prior
    look did not end the lane (only CONTINUE and INCONCLUSIVE let the next look run; a futility NULL or a PASS stops it)."""
    if layout.results(look).exists():
        raise AlreadyRun(f"{layout.results(look)} exists: each look runs once")
    prev = PRIOR_LOOK.get(look)
    if prev is None:
        return None
    prior = read_receipt(layout, prev)
    if prior is None:
        raise AlreadyRun(f"look {prev} has not run: it must run first (it can stop the lane)")
    if prior.get("status") not in CONTINUING:
        raise AlreadyRun(f"look {prev} stopped the lane ({prior.get('status')}): look {look} does not run")
    return prior


def common_header(look, digest, st, coverage):
    s, e = window(look)
    return {
        "lane": LANE_NAME, "registry_id": REGISTRY, "method": METHOD, "parent_lane": PARENT_LANE, "look": look,
        "scored_axis_days_required": LOOK_DAYS[look], "window": [s.isoformat(), e.isoformat()],
        "read_date": READ_DATES[look].isoformat(), "prereg_sha256": digest, "fwd_manifest_sha256": st.msha,
        "fetch_utc": st.man["fetch_utc"], "coins": COINS, "coverage": coverage,
        "rule": {"fwd_start": FWD_START.isoformat(), "look_days": LOOK_DAYS,
                 "read_dates": {k: v.isoformat() for k, v in READ_DATES.items()},
                 "missing_max_pct_per_file": MISSING_MAX_PCT, "nw_lag": NW_LAG, "t_min": T_MIN, "best_days_removed": BEST_DROP,
                 "futility_net_max": FUTILITY_NET_MAX, "futility_p5_min": FUTILITY_P5_MIN,
                 "bootstrap": {"block_days": BOOT_BLOCK, "reps": BOOT_REPS, "seed": BOOT_SEED, "pct": list(BOOT_PCT)},
                 "bill_ann": BILL_ANN, "trailing_signal_days_before_the_window": "seen, public, not scored"},
    }


def look1_status(pc, boot):
    """Look 1 status from the cost columns of the portfolio: the 2x column and the bootstrap 5th percentile only."""
    return futility_status(pc["2x"]["net_ann"], boot["lo"])


def decision_block(look, pc, daily):
    """Decision block (look 2 or 3) from the cost columns of the portfolio and its daily nets: the 2x column decides
    (L-09: 1x and 3x are reported). The top-10-day share is descriptive only."""
    d2 = pc["2x"]
    views = d2.get("views") or {}
    ex = {m: net_ex_best([r[f"net_{m}"] for r in daily]) for m in ("1x", "2x", "3x")}
    decision = {"rule": ("PASS: 2x net > 0 AND NW t (lag 20) >= 2.0 AND both 2x halves > 0 AND the 2x net after removing the "
                         "10 largest daily nets > 0. Futility: 2x net <= 0 -> NULL. "
                         + ("Otherwise CONTINUE (look 3 may run)" if look == 2 else "Otherwise NULL (last look)")),
                **{f"net_ann_{m}": pc[m]["net_ann"] for m in ("1x", "2x", "3x")},
                "nw_t_2x": d2["nw_t"], "half_first_2x": d2["halves"]["first_ann"],
                "half_second_2x": d2["halves"]["second_ann"],
                "best_days_removed": BEST_DROP, "net_ann_2x_without_best10_days": ex["2x"],
                "net_ann_1x_without_best10_days": ex["1x"], "net_ann_3x_without_best10_days": ex["3x"],
                "top10_day_share_2x": d2["top10_day_share"],
                "top10_day_share_note": "descriptive only (scale-dependent); not a condition of PASS",
                "two_leg_capital_net_ann_2x": views.get("two_leg_capital_1x_margin"),
                "two_leg_capital_minus_bill_2x": (views.get("minus_bill") or {}).get("two_leg_capital_1x_margin"),
                "two_leg_capital_note": "reported, not required for PASS"}
    decision["outcome"] = decision_outcome(look, d2["net_ann"], d2["nw_t"], d2["halves"]["first_ann"], d2["halves"]["second_ann"],
                                           ex["2x"])
    return decision


def daily_bootstrap(daily):
    """The bootstrap of the 2x daily net series (the one the futility test reads)."""
    return block_bootstrap([r["net_2x"] for r in daily])


def build_summary(look, st, coverage, primary, daily, boot, prior):
    """The summary dict. Look 1 is status only and carries no statistic beyond the futility inputs."""
    head = common_header(look, st.digest, st, coverage)
    notes = ["Mechanism screen on daily bars, equal-notional legs rebalanced daily at no cost (R550 rule, unchanged).",
             "The Bitstamp funding formula and unit stay unverified; nothing here authorises an order."]
    if primary is None:
        reason = ("a data file misses more than 3 % of the axis days" if not coverage["ok"]
                  else "fewer scored axis days than the look requires")
        return {**head, "status": "INCONCLUSIVE", "outcome": "INCONCLUSIVE", "reason": reason,
                "note": "no return, net or statistic was computed", "notes": notes}
    pc = primary["portfolio"]["costs"]
    if look == 1:
        net = {f"net_ann_{m}": pc[m]["net_ann"] for m in ("1x", "2x", "3x")}
        return {**head, "status": look1_status(pc, boot), "mode": "status-only: look 1 can stop the lane and can never pass it",
                "futility": {"rule": ("FUTILITY_NULL if 2x net on one-leg notional <= 0 or the 5th percentile of its "
                                      "30-day moving-block bootstrap < -5 %/yr; else CONTINUE"),
                             **net, "bootstrap_2x": boot, "n_days": primary["portfolio"]["n_days"]},
                "notes": notes}
    decision = decision_block(look, pc, daily)
    primary["portfolio"]["bootstrap_2x"] = boot
    return {**head, "status": decision["outcome"], "outcome": decision["outcome"], "decision": decision,
            "prior_look": PRIOR_LOOK[look], "prior_look_status": prior.get("status") if prior else None,
            "primary": primary, "notes": notes}


def measure(layout, look, st):
    """Parse, check coverage, and (only when the data cover the window) evaluate. Returns (summary, daily, coin_rows)."""
    px_mod, eng = load_modules(st.code)
    present = check_sub_manifests(st.data, look)
    series, pxd = load_inputs(px_mod, eng, st.data, look, present)
    coverage = coverage_report(eng.gap, series, pxd, look)
    prior = read_receipt(layout, PRIOR_LOOK[look]) if look in PRIOR_LOOK else None
    if not coverage["ok"]:
        return build_summary(look, st, coverage, None, [], None, prior), [], []
    s, e = window(look)
    primary, daily, coin_rows = px_mod.evaluate_px(eng, series, pxd, COINS, s, e)
    if primary["portfolio"]["n_days"] != LOOK_DAYS[look]:
        return build_summary(look, st, coverage, None, [], None, prior), [], []
    boot = daily_bootstrap(daily)
    return build_summary(look, st, coverage, primary, daily, boot, prior), daily, coin_rows


def write_outputs(eng, px_mod, layout, look, st, summary, daily, coin_rows, now):
    """Write to a sibling temporary directory and rename it into place. Receipt.json (with the sha256 of the fetch
    manifest and of every output) is written last, inside it. Refuses to replace an existing results directory."""
    res = layout.results(look)
    tmp = Path(tempfile.mkdtemp(prefix=f"results_look{look}.tmp.", dir=layout.lane))
    try:
        (tmp / "summary.json").write_text(json.dumps(eng.gap._clean(summary), indent=1, allow_nan=False) + "\n")
        if look in DECISION_LOOKS and summary["status"] != "INCONCLUSIVE":
            eng.gap._write_csv(tmp / "portfolio_daily.csv", px_mod.DAILY_COLS, daily)
            eng.gap._write_csv(tmp / "coin_days.csv", px_mod.COIN_COLS, coin_rows)
        outputs = {p.name: sha256_file(p) for p in sorted(tmp.iterdir())}
        receipt = {"lane": LANE_NAME, "registry_id": REGISTRY, "method": METHOD, "look": look, "status": summary["status"],
                   "run_utc": iso_utc(now), "prereg_sha256": st.digest, "fwd_manifest_sha256": st.msha,
                   "fetch_utc": st.man["fetch_utc"], "code_pins": st.block,
                   "data_files": {r: sha256_bytes(b) for r, b in sorted(st.data.items())},
                   "outputs": outputs, "verified": "PREREG, code pins and data files before and after the measurement"}
        (tmp / "receipt.json").write_text(json.dumps(receipt, indent=1, sort_keys=True) + "\n")
        if res.exists():
            raise AlreadyRun(f"{res} exists: each look runs once")
        tmp.rename(res)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def utc_now():
    return datetime.now(timezone.utc)


def run_pipeline(layout, look, clock=None, hook=None):
    """clock check -> look gate -> verify -> measure -> verify again -> write. `clock` is injected by the tests only;
    `hook(stage)` is a test seam called between measure and re-verify."""
    if look not in LOOK_DAYS:
        raise FwdError(f"look must be one of {sorted(LOOK_DAYS)}")
    now = (clock or utc_now)()
    if not read_allowed(now, look):
        raise TooEarly(f"look {look} may be read on or after {READ_DATES[look]} 00:00 UTC; it is {iso_utc(now)}")
    gate_look(layout, look)
    st = verify_before(layout, look)
    log(f"PREREG verified {st.digest[:12]}; {len(st.code)} code pins and {len(st.data)} data files match; "
        f"fetch manifest {st.msha[:12]}")
    summary, daily, coin_rows = measure(layout, look, st)
    if hook is not None:
        hook("after_measure")
    verify_after(layout, look, st)
    log("second verification passed; writing results")
    px_mod, eng = load_modules(st.code)
    write_outputs(eng, px_mod, layout, look, st, summary, daily, coin_rows, now)
    return summary


# ------------------------------------------------------------------------------------------------- status and inputs
def status_report(layout, clock=None):
    """Read-only: days elapsed, the coins, the next look date. No data file is opened and no return is computed."""
    now = (clock or utc_now)()
    today = now.astimezone(timezone.utc).date()
    looks, nxt, stopped = [], None, None
    for k in sorted(LOOK_DAYS):
        rc = read_receipt(layout, k)
        s, e = window(k)
        state = f"done: {rc.get('status')}" if rc else ("due" if read_allowed(now, k) else "not_due")
        if stopped and not rc:
            state = f"stopped: look {stopped[0]} was {stopped[1]}"
        looks.append({"look": k, "scored_days": LOOK_DAYS[k], "window": [s.isoformat(), e.isoformat()],
                      "read_date": READ_DATES[k].isoformat(), "days_until_read": max(0, (READ_DATES[k] - today).days),
                      "state": state})
        if nxt is None and not rc and not stopped:
            nxt = {"look": k, "read_date": READ_DATES[k].isoformat(), "state": state}
        if rc and not stopped and rc.get("status") not in CONTINUING:
            stopped = (k, rc.get("status"))
    return {"lane": LANE_NAME, "registry_id": REGISTRY, "method": METHOD, "now_utc": iso_utc(now), "window_start": FWD_START.isoformat(),
            "axis_days_elapsed": axis_days_elapsed(now), "n_coins": len(COINS), "coins": COINS, "looks": looks,
            "next_look": nxt, "note": "read-only: no data file was opened and no return was computed"}


def print_inputs(layout):
    """sha256 lines for the PREREG inputs block, from the files as they are now (hashes only, no statistic)."""
    for rel in CODE_PINS:
        p = layout.root / rel
        print(f"{sha256_file(p)}  {rel}" if p.is_file() else f"# MISSING {rel}")


# ------------------------------------------------------------------------------- synthetic selftest ( /tmp only )
def _check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _close(a, b, tol=1e-12):
    return a is not None and b is not None and abs(a - b) <= tol


def _utc(y, m, d, hh=0, mm=0, ss=0):
    return datetime(y, m, d, hh, mm, ss, tzinfo=timezone.utc)


def real_modules():
    """R550's runner and R549's engine from the repository's own bytes (selftest and tests only)."""
    return load_modules({rel: (ROOT / rel).read_bytes() for rel in ENGINE_PINS})


def _pg(prof, j, n, noise):
    """Exact price-gap return (r_B - r_H) of axis day j (0 = first scored day) for a named profile."""
    kind = prof[0]
    if kind == "noise":
        return noise
    if kind == "const":
        return -prof[1] + noise
    if kind == "blocks":
        return (prof[2] if j < prof[1] else prof[3]) + noise
    if kind == "spikes":
        return (prof[2] if j >= 5 and (j - 5) % 17 == 0 and (j - 5) // 17 < prof[1] else 0.0) + noise
    if kind == "spikes_drift":                    # prof[1] spikes of +prof[2] every prof[4] (default 17) days from day 5, on a drift of -prof[3]
        step = prof[4] if len(prof) > 4 else 17
        return (prof[2] if j >= 5 and (j - 5) % step == 0 and (j - 5) // step < prof[1] else 0.0) - prof[3] + noise
    if kind == "secondhalf":
        return (0.0 if j < n // 2 else -prof[1]) + noise
    raise ValueError(kind)


def _gen(px_mod, g, look, *, seed=1, gmean=0.001, gsd=0.0002, pgsd=0.0003, rhsd=0.01, prof=("noise",), drop=(), absent=(),
         tail=True):
    """Synthetic raw files of a look for all 13 coins: ({rel: bytes}, {rel: (rows, first_time, last_time)}).
    G = gmean + gsd * z with Bitstamp funding 0, so S = +1; the price gap is exact (r_B - r_H = _pg). `drop` holds
    (coin, kind, j) to remove one axis day (kind pxb pxh bs hl), `absent` holds (coin, kind) whole files, `tail` adds
    three poisoned axis days after the window (they must never be read)."""
    n, s0 = LOOK_DAYS[look], g.day_num(FWD_START)
    nt = 3 if tail else 0
    drop, absent = set(drop), set(absent)
    files, meta = {}, {}
    for ci, c in enumerate(COINS):
        rng = np.random.default_rng(seed * 1000 + ci)
        fj = list(range(-16, n + nt))
        z = rng.standard_normal(400)
        hd = {s0 + j: (0.5 if j >= n else float(gmean + gsd * z[k])) for k, j in enumerate(fj) if (c, "hl", j) not in drop}
        bd = {s0 + j: 0.0 for j in fj if (c, "bs", j) not in drop}
        pj = list(range(-3, n + nt))
        rh, pz = rng.normal(0.0, rhsd, 400), rng.standard_normal(400)
        pb, ph, vb, vh = {}, {}, 100.0, 100.0
        for k, j in enumerate(pj):
            if k:
                vh *= 1.0 + float(rh[k])
                vb *= 1.0 + float(rh[k]) + float(_pg(prof, j, n, float(pgsd * pz[k])))
            hv, bv = (1e-3, 1e9) if j >= n else (vh, vb)
            if (c, "pxh", j) not in drop:
                ph[s0 + j] = hv
            if (c, "pxb", j) not in drop:
                pb[s0 + j] = bv
        for v, prices, kind in (("bitstamp", pb, "pxb"), ("hyperliquid", ph, "pxh")):
            if (c, kind) not in absent:
                rel = px_path(v, c)
                files[rel] = px_mod.synth_bars(prices)
                meta[rel] = (len(prices), (min(prices) - 1) * DAY_S, (max(prices) - 1) * DAY_S)
        if (c, "hl") not in absent:
            files[hl_path(c)] = g._blob(["time", "rate", "premium"], g.synth_hl(hd))
        if (c, "bs") not in absent:
            files[bs_path(c)] = g._blob(["contract", "time_unix", "time_utc", "funding_rate"], g.synth_bs(bd))
    return files, meta


def _put(root, rel, data):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data if isinstance(data, bytes) else data.encode())


def _make_repo(root, patches=None):
    """A synthetic repository: R550's runner, R549's engine, lab/stats.py and lab/prereg.py with the real bytes, stand-ins
    for the fetchers and for this file, and a frozen PREREG that pins exactly CODE_PINS. `patches` = {rel: (old, new)}
    edits a pinned file's bytes in the repository AND in its PREREG pin (to prove the engines come from the pinned bytes)."""
    root = Path(root)
    lay = Layout(root)
    for rel in CODE_PINS:
        data = (ROOT / rel).read_bytes() if rel in ENGINE_PINS + ("lab/prereg.py",) else f"# stand-in for {rel}\n"
        if patches and rel in patches:
            _check(patches[rel][0].encode() in data, f"patch target {patches[rel][0]!r} not in {rel}")
            data = data.replace(patches[rel][0].encode(), patches[rel][1].encode(), 1)
        _put(root, rel, data)
    lines = "\n".join(f"{sha256_file(root / r)}  {r}" for r in CODE_PINS)
    _put(root, PREREG_REL, f"# PREREG synthetic\n\n```inputs\n{lines}\n```\n")
    prereg.freeze(lay.prereg)
    return lay


def _sub_manifests(look, files, meta, *, fetch_utc, px_start=None, px_end=None, hl_start=None, hl_end=None,
                   px_failures=(), hl_failures=(), bs_errors=()):
    """The three per-source manifests ({rel: bytes}) as the pinned fetchers write them, for the given raw files."""
    _, e = window(look)
    need = needed_windows(look)
    px_files, hl_files, bs_files = {}, {}, {}
    for rel, data in files.items():
        sha = sha256_bytes(data)
        if rel.startswith(PX_SUB + "/"):
            rows, first, last = meta[rel]
            px_files[rel[len(PX_SUB) + 1:]] = {"rows": rows, "first_time": first, "last_time": last, "sha256": sha}
        elif rel.startswith(HL_SUB + "/"):
            hl_files[rel[len(HL_SUB) + 1:]] = {"sha256": sha}
        else:
            bs_files[rel[len(BS_SUB) + 1:]] = {"sha256": sha}
    subs = {
        f"{PX_SUB}/manifest.json": {"start": px_start or need["px"][0], "end_exclusive": px_end or day_start_iso(e, 4 * DAY_S),
                                    "files": px_files, "skipped_no_data": [], "failures": list(px_failures)},
        f"{HL_SUB}/manifest.json": {"start": hl_start or need["hl"][0], "end_exclusive": hl_end or day_start_iso(e, 4 * DAY_S),
                                    "files": hl_files, "skipped_no_hl_data": [], "failures": list(hl_failures)},
        f"{BS_SUB}/manifest.json": {"fetch_time_utc": fetch_utc, "files": bs_files,
                                    "runs": [{"fetch_time_utc": fetch_utc, "errors": list(bs_errors)}]},
    }
    return {r: (json.dumps(m, indent=1) + "\n").encode() for r, m in subs.items()}


def _assemble(lay, look, files, meta, *, fetch_utc=None, extra=None, man_over=None, **kw):
    """Write `files` plus the three per-source manifests and fwd_manifest.json the way the fetch wrapper does."""
    d = lay.look_dir(look)
    s, e = window(look)
    fetch_utc = fetch_utc or day_start_iso(READ_DATES[look], HOUR_S)
    allf = {**files, **_sub_manifests(look, files, meta, fetch_utc=fetch_utc, **kw), **(extra or {})}
    for rel, data in allf.items():
        _put(d, rel, data)
    man = {"schema": 1, "lane": LANE_NAME, "look": look, "window_start": s.isoformat(), "window_end": e.isoformat(),
           "n_days": LOOK_DAYS[look], "fetch_utc": fetch_utc,
           "files": {r: {"sha256": sha256_bytes(b), "bytes": len(b)} for r, b in allf.items() if r not in (extra or {})}}
    man.update(man_over or {})
    _put(d, MANIFEST_NAME, json.dumps(man, indent=1) + "\n")
    return d


def _reseal(lay, look):
    """Rewrite fwd_manifest.json's file table from the files on disk (for fixtures that edit a file AND its manifest)."""
    d = lay.look_dir(look)
    man = json.loads((d / MANIFEST_NAME).read_text())
    man["files"] = {}
    for p in sorted(d.rglob("*")):
        if p.is_file() and p.name != MANIFEST_NAME:
            man["files"][p.relative_to(d).as_posix()] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}
    (d / MANIFEST_NAME).write_text(json.dumps(man, indent=1) + "\n")


_AUDIT = {"on": False, "root": "", "hits": []}


def _audit_hook(event, args):
    if _AUDIT["on"] and event in ("open", "os.scandir", "os.listdir", "glob.glob", "os.stat") and args and isinstance(args[0], (str, bytes, os.PathLike)):
        if str(os.fspath(args[0])).startswith(_AUDIT["root"]):
            _AUDIT["hits"].append((event, str(args[0])))


def _dir_snapshot(p):
    p = Path(p)
    if not p.exists():
        return None
    return sorted((str(x.relative_to(p)), x.stat().st_mtime_ns, x.stat().st_size) for x in p.rglob("*"))


_AUDIT_INSTALLED = []


def selftest():
    """Synthetic fixtures under /tmp only. Never reads data/ or writes a results directory of the lane (L-08: every
    decision constant has a boundary fixture; each block below names the constant it pins)."""
    tmp = Path(tempfile.mkdtemp(prefix="bitstamp_px_fwd_selftest_", dir="/tmp"))
    log(f"synthetic fixtures: {tmp}")
    if not _AUDIT_INSTALLED:
        sys.addaudithook(_audit_hook)
        _AUDIT_INSTALLED.append(True)
    watched = ("data/bitstamp_px_fwd", "experiments/bitstamp_px_fwd/results_look1", "experiments/bitstamp_px_fwd/results_look2",
               "experiments/bitstamp_px_fwd/results_look3", "data/bitstamp_px", "data/bitstamp_gap", "data/bitstamp_perps")
    before = {p: _dir_snapshot(ROOT / p) for p in watched}
    try:
        _selftest_body(tmp)
        for p, snap in before.items():
            _check(_dir_snapshot(ROOT / p) == snap, f"selftest changed {p}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    log("SELFTEST PASS (synthetic fixtures only; no real data read, nothing written under the repository)")
    return True


def _quiet_parse(argv):
    with contextlib.redirect_stderr(io.StringIO()):
        return _parse_args(argv)


def _selftest_body(tmp):  # noqa: C901 - one long list of pinned constants and boundary fixtures
    px_mod, eng = real_modules()
    g = eng.gap
    nan = math.nan

    # 0) constants written in the PREREG, and the pinned engines' own constants this lane relies on
    _check((REGISTRY, METHOD, LANE_NAME, PARENT_LANE) == ("R551", "M575", "bitstamp_px_fwd", "bitstamp_px_v1"), "ids differ")
    _check(COINS == ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO", "ASTER"], "coins differ")
    _check(list(px_mod.COINS) == COINS and list(g.COINS) == COINS and VENUES == ("bitstamp", "hyperliquid"), "coin or venue set differs from R550/R549")
    _check(FWD_START == date(2026, 12, 7) and LOOK_DAYS == {1: 90, 2: 180, 3: 365} and DAY_S == 86_400 and HOUR_S == 3_600, "window constants differ")
    _check(READ_DATES == {1: date(2027, 3, 7), 2: date(2027, 6, 5), 3: date(2027, 12, 7)}, "read dates differ")
    _check(PRIOR_LOOK == {2: 1, 3: 2} and DECISION_LOOKS == (2, 3) and CONTINUING == ("CONTINUE", "INCONCLUSIVE"), "look order constants differ")
    _check(TRAIL_FETCH_DAYS == 15 and MISSING_MAX_PCT == 3 and NW_LAG == 20 and T_MIN == 2.0 and BEST_DROP == 10, "decision constants differ")
    _check("TOP_MAX" not in globals(), "the top-10-day share bar must be gone (the share is descriptive only)")
    _check(g.TOP_N == BEST_DROP, "the descriptive share and the removal both use ten days")
    _check(FUTILITY_NET_MAX == 0.0 and FUTILITY_P5_MIN == -0.05, "futility constants differ")
    _check((BOOT_BLOCK, BOOT_REPS, BOOT_SEED, BOOT_PCT) == (30, 2000, 551, (5.0, 95.0)), "bootstrap constants differ")
    _check((BILL_ANN, ANN_DAYS) == (0.0413, 365) and px_mod.BILL_ANN == BILL_ANN and px_mod.NW_LAG == NW_LAG and px_mod.ANN_DAYS == ANN_DAYS,
           "bill, annualisation or NW lag differ from R550")
    _check((px_mod.MISMATCH_TOL, px_mod.CAPITAL_LEV, px_mod.STAKE_LEV, px_mod.DAY_S) == (0.02, 1.0, 2.0, DAY_S), "R550 guard / bases differ")
    _check((g.TRAIL_DAYS, g.MIN_OBS, g.THRESH_ANN, g.COST_BS_BP, g.COST_HL_BP, g.COST_MULTS, g.SLOTS) ==
           (14, 10, 0.05, 2.0, 4.5, (1, 2, 3), 10), "R549 engine constants differ from the PREREG (rule must be R550's)")
    _check(g.cost_unit(1) == 6.5e-4 and g.cost_unit(2) == 13e-4 and g.cost_unit(3) == 19.5e-4, "cost per unit change is not 6.5 bp x mult")
    _check(STATUS_LOOK1 == ("FUTILITY_NULL", "CONTINUE", "INCONCLUSIVE") and OUTCOME_LOOK2 == ("PASS", "NULL", "CONTINUE", "INCONCLUSIVE")
           and OUTCOME_LOOK3 == ("PASS", "NULL", "INCONCLUSIVE"), "status words differ")
    _check(CODE_PINS == ["scripts/fetch_hl_funding_bitstamp.py", "scripts/fetch_bitstamp_hl_prices.py", "scripts/record_bitstamp_perps.py",
                         "scripts/fetch_bitstamp_px_fwd.py", GAP_REL, PX_REL, SELF_REL, "lab/stats.py", "lab/prereg.py"]
           and SELF_REL == "scripts/run_bitstamp_px_fwd.py" and PREREG_REL == "experiments/bitstamp_px_fwd/PREREG.md"
           and DATA_DIR == "data/bitstamp_px_fwd" and MANIFEST_NAME == "fwd_manifest.json", "pins or paths differ")
    log("constants ok")

    # 1) window arithmetic: 90, 180 and 365 scored axis days from 2026-12-07, and the read date is the day after the last one
    _check(window(1) == (date(2026, 12, 7), date(2027, 3, 6)) and window(2) == (date(2026, 12, 7), date(2027, 6, 4))
           and window(3) == (date(2026, 12, 7), date(2027, 12, 6)), "windows differ")
    for k, n in LOOK_DAYS.items():
        s_, e_ = window(k)
        _check((e_ - s_).days + 1 == n and READ_DATES[k] - e_ == timedelta(days=1) and s_ == FWD_START, f"look {k}: day count or read date inconsistent")
    # 2) the read date, to the second, for both looks (UTC)
    for k, (y, m, d) in ((1, (2027, 3, 7)), (2, (2027, 6, 5)), (3, (2027, 12, 7))):
        prev = _utc(y, m, d) - timedelta(seconds=1)
        _check(not read_allowed(prev, k) and read_allowed(_utc(y, m, d), k) and read_allowed(_utc(y, m, d, 0, 0, 1), k)
               and read_allowed(_utc(y + 1, m, d), k) and not read_allowed(_utc(y - 1, m, d), k), f"look {k} read-date boundary wrong")
    _check(not read_allowed(_utc(2027, 3, 6, 23, 59, 59), 1) and not read_allowed(_utc(2027, 6, 4, 23, 59, 59), 2)
           and not read_allowed(_utc(2027, 12, 6, 23, 59, 59), 3) and not read_allowed(_utc(2027, 12, 6), 3)
           and read_allowed(_utc(2027, 3, 7), 2) is False and read_allowed(_utc(2027, 6, 5), 1) and read_allowed(_utc(2027, 6, 5), 3) is False
           and read_allowed(_utc(2027, 12, 7), 2), "looks must use their own dates")
    try:
        read_allowed(datetime(2027, 3, 7), 1)
        _check(False, "a naive clock must be refused")
    except FwdError:
        pass
    # a clock in another zone is compared as an instant: 2027-03-07T01:00+01:00 is 2027-03-07T00:00Z
    _check(read_allowed(datetime(2027, 3, 7, 1, tzinfo=timezone(timedelta(hours=1))), 1)
           and not read_allowed(datetime(2027, 3, 7, 0, 59, 59, tzinfo=timezone(timedelta(hours=1))), 1), "zone handling wrong")
    for now, want in ((_utc(2026, 12, 6, 23, 59, 59), 0), (_utc(2026, 12, 7), 1), (_utc(2026, 12, 7, 23, 59, 59), 1), (_utc(2026, 12, 8), 2),
                      (_utc(2027, 3, 6), 90), (_utc(2027, 3, 7), 91), (_utc(2026, 11, 1), 0), (_utc(2027, 12, 5), 364), (_utc(2027, 12, 6), 365),
                      (_utc(2027, 12, 7), 366)):
        _check(axis_days_elapsed(now) == want, f"axis days elapsed at {now} should be {want}, got {axis_days_elapsed(now)}")
    _check(axis_days_elapsed(datetime(2026, 12, 7, 0, 30, tzinfo=timezone(timedelta(hours=1)))) == 0
           and axis_days_elapsed(datetime(2026, 12, 6, 23, 30, tzinfo=timezone(timedelta(hours=-1)))) == 1, "days elapsed must use the UTC date")
    log("calendar ok")

    # 3) coverage: at most 3 % of the axis days (integer arithmetic) -- 90 days: 2 ok, 3 not; 180 days: 5 ok, 6 not
    for miss, n, want in ((0, 90, True), (2, 90, True), (3, 90, False), (5, 180, True), (6, 180, False), (3, 100, True), (4, 100, False),
                          (0, 1, True), (1, 33, False), (1, 34, True), (90, 90, False), (10, 365, True), (11, 365, False), (9, 300, True),
                          (10, 300, False)):
        _check(coverage_ok(miss, n) is want, f"coverage_ok({miss}, {n}) must be {want}")
    # 4) look 1: futility on the 2x net (<= 0) and on the bootstrap 5th percentile (< -5 %/yr), both strict as written
    F = futility_status
    _check(F(0.01, -0.0499) == "CONTINUE" and F(0.01, -0.05) == "CONTINUE" and F(0.01, -0.0500001) == "FUTILITY_NULL", "p5 boundary must be strictly below -0.05")
    _check(F(1e-12, 0.0) == "CONTINUE" and F(0.0, 0.1) == "FUTILITY_NULL" and F(-1e-12, 0.1) == "FUTILITY_NULL", "2x net must be strictly > 0")
    _check(F(None, 0.1) == "FUTILITY_NULL" and F(nan, 0.1) == "FUTILITY_NULL" and F(0.1, None) == "FUTILITY_NULL" and F(0.1, nan) == "FUTILITY_NULL",
           "an undefined futility input stops the lane")
    _check(F(0.5, 0.2) == "CONTINUE" and F(-0.5, -0.5) == "FUTILITY_NULL" and F(-0.5, 0.2) == "FUTILITY_NULL" and F(0.5, -0.5) == "FUTILITY_NULL",
           "each futility test must fire alone")
    _check(all(F(a, b) in ("FUTILITY_NULL", "CONTINUE") for a in (-1, 0, 1) for b in (-1, 0, 1)), "look 1 never says PASS")
    # 5) looks 2 and 3: PASS needs 2x net > 0, t >= 2.0, both halves > 0 and the 2x net after removing the ten best DAYS > 0
    D = decide_pass
    ok = (0.1, 2.0, 0.01, 0.01, 0.01)
    _check(D(*ok) == "PASS", "all conditions at their boundary must pass")
    _check(D(0.1, 1.99, 0.01, 0.01, 0.01) == "NULL" and D(0.1, 1.9999999, 0.01, 0.01, 0.01) == "NULL" and D(0.1, 2.0, 0.01, 0.01, 0.01) == "PASS"
           and D(0.1, 2.0000001, 0.01, 0.01, 0.01) == "PASS" and D(0.1, 2.5, 0.01, 0.01, 0.01) == "PASS" and D(0.1, 3.0, 0.01, 0.01, 0.01) == "PASS",
           "t must be >= 2.0 (1.99 fails, 2.0 passes)")
    _check(D(1e-12, 3.0, 0.01, 0.01, 0.01) == "PASS" and D(0.0, 3.0, 0.01, 0.01, 0.01) == "NULL" and D(-0.1, 3.0, 0.01, 0.01, 0.01) == "NULL", "2x net must be strictly > 0")
    _check(D(0.1, 3.0, 0.0, 0.01, 0.01) == "NULL" and D(0.1, 3.0, 0.01, 0.0, 0.01) == "NULL" and D(0.1, 3.0, -0.01, 0.01, 0.01) == "NULL"
           and D(0.1, 3.0, 0.01, -0.01, 0.01) == "NULL" and D(0.1, 3.0, 1e-12, 1e-12, 0.01) == "PASS", "each half must be strictly > 0")
    _check(D(0.1, 3.0, 0.01, 0.01, 1e-12) == "PASS" and D(0.1, 3.0, 0.01, 0.01, 0.0) == "NULL" and D(0.1, 3.0, 0.01, 0.01, -1e-12) == "NULL"
           and D(0.1, 3.0, 0.01, 0.01, -0.5) == "NULL", "the net after removing the 10 best days must be strictly > 0")
    _check(D(0.1, None, 0.01, 0.01, 0.01) == "NULL" and D(0.1, nan, 0.01, 0.01, 0.01) == "NULL" and D(0.1, 3.0, 0.01, 0.01, None) == "NULL"
           and D(0.1, 3.0, 0.01, 0.01, nan) == "NULL" and D(None, 3.0, 0.01, 0.01, 0.01) == "NULL" and D(0.1, 3.0, None, 0.01, 0.01) == "NULL"
           and D(0.1, 3.0, 0.01, None, 0.01) == "NULL" and D(nan, 3.0, 0.01, 0.01, 0.01) == "NULL", "an undefined value must fail its test")
    _check(set(D(a, b, c, d, e) for a in (-1, 1) for b in (1, 3) for c in (-1, 1) for d in (-1, 1) for e in (-0.1, 0.9)) == {"PASS", "NULL"}, "decision words")
    # the old top-10-day share is no longer an argument of the rule: a share of 0.9 and of 2.0 pass when the net after removal is > 0
    # outcomes: PASS stops the lane; a non-pass is NULL on futility (2x net <= 0 or undefined) and at look 3, CONTINUE at look 2 otherwise
    O = decision_outcome
    for look in (2, 3):
        _check(O(look, 0.1, 2.0, 0.01, 0.01, 0.01) == "PASS" and O(look, 0.0, 9.0, 0.01, 0.01, 0.01) == "NULL" and O(look, -0.1, 9.0, 0.01, 0.01, 0.01) == "NULL"
               and O(look, None, 9.0, 0.01, 0.01, 0.01) == "NULL" and O(look, nan, 9.0, 0.01, 0.01, 0.01) == "NULL", f"look {look} outcomes")
    _check(O(2, 0.1, 1.99, 0.01, 0.01, 0.01) == "CONTINUE" and O(2, 1e-12, 1.0, -0.01, 0.01, 0.01) == "CONTINUE" and O(2, 0.1, 3.0, 0.01, 0.01, 0.0) == "CONTINUE"
           and O(2, 0.1, 3.0, 0.01, -0.01, 0.01) == "CONTINUE" and O(2, 0.1, None, 0.01, 0.01, 0.01) == "CONTINUE", "a look-2 non-pass with 2x net > 0 continues")
    _check(O(3, 0.1, 1.99, 0.01, 0.01, 0.01) == "NULL" and O(3, 0.1, 3.0, 0.01, 0.01, 0.0) == "NULL" and O(3, 0.1, 3.0, -0.01, 0.01, 0.01) == "NULL"
           and O(3, 0.1, 3.0, 0.01, 0.01, None) == "NULL", "a look-3 non-pass is NULL (the last look)")
    # net after removing the ten best days (days of the portfolio series): exactly 10 days leave nothing, 11 leave one
    X = net_ex_best
    _check(X([1.0] * 10) is None and X([]) is None and X([1.0] * 9) is None and X([1.0] * 10 + [nan] * 5) is None, "10 or fewer finite days: undefined")
    _check(_close(X([5.0] * 10 + [1.0]), 1.0 * 365) and _close(X([-1.0] + [5.0] * 10), -365.0) and _close(X([5.0] * 10 + [0.0]), 0.0), "exactly 11 days leave the smallest one")
    _check(_close(X([5.0] * 10 + [1.0, nan, 3.0]), 2.0 * 365) and _close(X([0.5, 9.0, 7.0, 8.0, 6.0, 5.0, 4.0, 3.0, 2.0, 1.0, 10.0, 0.1]), 0.3 * 365),
           "the ten LARGEST finite days are removed, the rest is averaged")
    _check(_close(X(list(range(1, 21))), 5.5 * 365) and _close(X(list(range(1, 21)), k=5), 8.0 * 365) and X(list(range(1, 21)), k=19) == 1.0 * 365
           and X(list(range(1, 21)), k=20) is None, "removal of the k best days, the mean of the rest, times 365")
    rr = np.random.default_rng(7).normal(1e-3, 1e-2, 365)
    _check(_close(X(rr), np.sort(rr)[:355].mean() * 365) and (X(rr) > 0) == (rr.sum() > np.sort(rr)[-10:].sum()), "net after removal > 0 exactly when the total exceeds the ten best days")
    _check(X([3.0] * 10 + [-1e-9]) < 0 < X([3.0] * 10 + [1e-9]) and X(np.r_[np.full(10, 3.0), 0.0]) == 0.0, "sign boundary of the net after removal")

    def drows(v1, v2=None, v3=None):
        v2 = v1 if v2 is None else v2
        v3 = v1 if v3 is None else v3
        return [{"net_1x": a_, "net_2x": b_, "net_3x": c_} for a_, b_, c_ in zip(v1, v2, v3)]

    def col(net=0.1, t=3.0, h1=0.01, h2=0.01, top=0.3):
        return {"net_ann": net, "nw_t": t, "halves": {"first_ann": h1, "second_ann": h2}, "top10_day_share": top,
                "views": {"two_leg_capital_1x_margin": net / 2, "minus_bill": {"two_leg_capital_1x_margin": net / 2 - BILL_ANN}}}

    good_d, bad_d = drows([1e-3] * 30), drows([1e-3] * 10 + [-1e-3] * 20)           # ten best days removed: + 1e-3 vs - 1e-3 remain
    _check(X([r["net_2x"] for r in bad_d]) < 0 < X([r["net_2x"] for r in good_d]), "decision-block fixtures")
    for look in (2, 3):
        for field, bad in (("net", -0.1), ("t", 1.9), ("h1", -0.01), ("h2", -0.01)):
            good_c, bad_c = col(), col(**{field: bad})
            want_bad = "NULL" if (look == 3 or field == "net") else "CONTINUE"
            _check(decision_block(look, {"1x": good_c, "2x": bad_c, "3x": good_c}, good_d)["outcome"] == want_bad
                   and decision_block(look, {"1x": bad_c, "2x": good_c, "3x": bad_c}, good_d)["outcome"] == "PASS", f"look {look} must decide on the 2x column ({field})")
        good_c = col()
        up, down = [1e-3] * 30, [1e-3] * 10 + [-1e-3] * 20
        _check(decision_block(look, {"1x": good_c, "2x": good_c, "3x": good_c}, drows(up, down, up))["outcome"] == ("NULL" if look == 3 else "CONTINUE")
               and decision_block(look, {"1x": good_c, "2x": good_c, "3x": good_c}, drows(down, up, down))["outcome"] == "PASS",
               f"look {look}: the 2x column of the daily nets decides the removal test")
    # a large top-10-day share is descriptive only: share 0.9 and 3.0 do not prevent a PASS
    for share in (0.0, 0.6, 0.9, 3.0, None):
        _check(decision_block(2, {"1x": col(), "2x": col(top=share), "3x": col()}, good_d)["outcome"] == "PASS", f"top-10 share {share} must not matter")
    dec = decision_block(2, {"1x": col(net=0.3), "2x": col(net=0.2, top=0.45), "3x": col(net=0.1)},
                         drows([2e-3] * 10 + [1e-3] * 20, [3e-3] * 10 + [1e-3] * 20, [4e-3] * 10 + [1e-3] * 20))
    _check(dec["net_ann_1x"] == 0.3 and dec["net_ann_2x"] == 0.2 and dec["net_ann_3x"] == 0.1 and dec["top10_day_share_2x"] == 0.45
           and dec["two_leg_capital_net_ann_2x"] == 0.1 and _close(dec["two_leg_capital_minus_bill_2x"], 0.1 - 0.0413, 1e-15)
           and _close(dec["net_ann_1x_without_best10_days"], 1e-3 * 365, 1e-12) and _close(dec["net_ann_2x_without_best10_days"], 1e-3 * 365, 1e-12)
           and dec["best_days_removed"] == 10 and "descriptive" in dec["top10_day_share_note"] and dec["outcome"] == "PASS"
           and "look 3 may run" in dec["rule"] and "last look" not in dec["rule"], "decision block")
    dec3 = decision_block(3, {"1x": col(), "2x": col(), "3x": col()}, drows([1e-3] * 10 + [-2e-3] * 10, [2e-3] * 10 + [5e-3] * 10, [4e-3] * 10 + [5e-3] * 10))
    _check(_close(dec3["net_ann_1x_without_best10_days"], -2e-3 * 365, 1e-12) and _close(dec3["net_ann_2x_without_best10_days"], 2e-3 * 365, 1e-12)
           and _close(dec3["net_ann_3x_without_best10_days"], 4e-3 * 365, 1e-12) and dec3["outcome"] == "PASS" and "last look" in dec3["rule"], "decision block, look 3, three columns")
    for bad_net, bad_p5 in ((-0.1, 0.2), (0.1, -0.06)):
        _check(look1_status({"1x": col(), "2x": col(net=bad_net), "3x": col()}, {"lo": bad_p5 if bad_net > 0 else 0.2}) == "FUTILITY_NULL"
               and look1_status({"1x": col(net=-1), "2x": col(), "3x": col(net=-1)}, {"lo": 0.2}) == "CONTINUE", "look 1 must read the 2x column")
    _check(look1_status({"2x": col()}, {"lo": -0.0501, "hi": 0.5}) == "FUTILITY_NULL" and look1_status({"2x": col()}, {"lo": -0.05, "hi": -0.9}) == "CONTINUE",
           "look 1 must read the 5th percentile, not the 95th")
    log("decision rules ok")

    # 6) bootstrap: 30-day moving blocks, seed 551, 5th/95th percentile of the annualised mean (independent loop)
    for n_b in (90, 100, 180, 365):
        xb = np.cumsum(np.random.default_rng(3).normal(0, 1e-3, n_b)) * 0.01 + 1e-4
        bb = block_bootstrap(xb)
        nb_b = -(-n_b // 30)
        starts = np.random.default_rng(551).integers(0, n_b - 30 + 1, size=(2000, nb_b))
        means = []
        for row in starts:
            sample = []
            for s_ in row:
                sample.extend(xb[s_:s_ + 30])
            means.append(sum(sample[:n_b]) / n_b * 365)
        lo, hi = np.percentile(means, [5, 95])
        _check(_close(bb["lo"], lo, 1e-9) and _close(bb["hi"], hi, 1e-9) and bb["block_days"] == 30 and bb["reps"] == 2000
               and bb["seed"] == 551 and bb["n_days"] == n_b and bb["pct"] == [5.0, 95.0], f"bootstrap differs from the independent loop at n={n_b}")
        _check(bb["lo"] < bb["hi"], "5th percentile below the 95th")
    xb = np.cumsum(np.random.default_rng(3).normal(0, 1e-3, 90)) * 0.01 + 1e-4
    bb = block_bootstrap(xb)
    _check(block_bootstrap(xb) == bb and block_bootstrap(xb, block=29)["lo"] != bb["lo"] and block_bootstrap(xb, seed=550)["lo"] != bb["lo"]
           and block_bootstrap(xb, reps=1000)["lo"] != bb["lo"] and block_bootstrap(xb, pct=(10.0, 90.0))["lo"] != bb["lo"], "bootstrap parameters must matter")
    rows3 = [{"net_1x": 0.001 * (k % 7), "net_2x": 1e-4 * ((k * 5) % 11) - 2e-4, "net_3x": -0.002 * (k % 3)} for k in range(90)]
    _check(daily_bootstrap(rows3) == block_bootstrap([r["net_2x"] for r in rows3]) != block_bootstrap([r["net_1x"] for r in rows3])
           and daily_bootstrap(rows3) != block_bootstrap([r["net_3x"] for r in rows3]), "the bootstrap must read the 2x column")
    ix = boot_indices(70, 30, [5, 40, 10])
    _check(len(ix) == 70 and list(ix[:30]) == list(range(5, 35)) and list(ix[30:60]) == list(range(40, 70)) and list(ix[60:]) == list(range(10, 20)),
           "resample must be consecutive blocks cut to n")
    _check(_close(block_bootstrap(np.full(60, 1e-4))["lo"], 1e-4 * 365, 1e-12) and block_bootstrap(np.ones(29))["lo"] is None
           and block_bootstrap(np.ones(30))["lo"] is not None and block_bootstrap(np.r_[np.ones(40), np.full(5, nan)])["n_days"] == 40,
           "bootstrap edge cases wrong")
    log("bootstrap ok")

    # 7) inputs block: strict parser, exactly the code pins
    h = "0" * 64
    _check(parse_block(f"```inputs\n{h}  a/b.py\n```") == {"a/b.py": h}, "block parser")
    for bad in (f"{h} a", f"{h}  /abs", f"{h}  ../up", "zz  a", f"{h}  a\n{h}  a", f"{h}  a/./b"):
        try:
            parse_block(f"```inputs\n{bad}\n```")
            _check(False, f"bad inputs line accepted: {bad!r}")
        except FwdError:
            pass
    try:
        parse_block("no block")
        _check(False, "a PREREG without an inputs block must be refused")
    except FwdError:
        pass
    log("inputs block ok")

    # 8) --status is read-only: days elapsed, coins, next look date; no data file is opened, nothing is written
    lay0 = Layout(tmp / "repo_status")
    lay0.lane.mkdir(parents=True)
    _put(lay0.look_dir(1), "px/manifest.json", "{}")
    snap0 = _dir_snapshot(lay0.root)
    _AUDIT.update(on=True, root=str(lay0.data), hits=[])
    st0 = status_report(lay0, lambda: _utc(2026, 12, 6, 23, 59, 59))
    _check(st0["axis_days_elapsed"] == 0 and st0["coins"] == COINS and st0["n_coins"] == 13 and st0["window_start"] == "2026-12-07"
           and st0["next_look"] == {"look": 1, "read_date": "2027-03-07", "state": "not_due"} and st0["looks"][0]["days_until_read"] == 91
           and st0["looks"][1]["days_until_read"] == 181 and st0["looks"][2]["days_until_read"] == 366
           and [k["state"] for k in st0["looks"]] == ["not_due", "not_due", "not_due"] and [k["scored_days"] for k in st0["looks"]] == [90, 180, 365]
           and st0["looks"][2]["window"] == ["2026-12-07", "2027-12-06"] and st0["looks"][2]["read_date"] == "2027-12-07", f"status wrong: {st0}")
    st1 = status_report(lay0, lambda: _utc(2027, 3, 6, 23, 59, 59))
    _check(st1["axis_days_elapsed"] == 90 and st1["looks"][0]["state"] == "not_due" and st1["looks"][0]["days_until_read"] == 1, "status at 2027-03-06 wrong")
    st2 = status_report(lay0, lambda: _utc(2027, 3, 7))
    _check(st2["axis_days_elapsed"] == 91 and st2["looks"][0]["state"] == "due" and st2["looks"][0]["days_until_read"] == 0
           and st2["looks"][1]["state"] == "not_due" and st2["next_look"]["look"] == 1 and st2["next_look"]["state"] == "due", "status at 2027-03-07 wrong")
    st3 = status_report(lay0, lambda: _utc(2027, 6, 5))
    _check(st3["axis_days_elapsed"] == 181 and st3["looks"][1]["state"] == "due" and st3["looks"][0]["state"] == "due"
           and st3["looks"][2]["state"] == "not_due" and st3["looks"][2]["days_until_read"] == 185, "status at 2027-06-05 wrong")
    st5 = status_report(lay0, lambda: _utc(2027, 12, 6, 23, 59, 59))
    st6 = status_report(lay0, lambda: _utc(2027, 12, 7))
    _check(st5["axis_days_elapsed"] == 365 and st5["looks"][2]["state"] == "not_due" and st5["looks"][2]["days_until_read"] == 1
           and st6["axis_days_elapsed"] == 366 and st6["looks"][2]["state"] == "due" and st6["looks"][2]["days_until_read"] == 0, "status at the look-3 date wrong")
    st4 = status_report(lay0, lambda: _utc(2027, 4, 1))
    _AUDIT["on"] = False
    _check(st4["looks"][0]["days_until_read"] == 0 and st4["looks"][1]["days_until_read"] == 65 and st4["looks"][2]["days_until_read"] == 250 and st4["axis_days_elapsed"] == 116,
           "days until read must not go negative")
    st7 = status_report(lay0, lambda: _utc(2028, 1, 1))
    _check(all(k["days_until_read"] == 0 for k in st7["looks"]), "days until read must not go negative after the last look")
    _check(json.loads(json.dumps(st0)) == st0 and _dir_snapshot(lay0.root) == snap0 and _AUDIT["hits"] == [],
           f"status must not read data or write files: {_AUDIT['hits'][:2]}")
    for flag in ("--data", "--out", "--now", "--clock", "--start", "--end"):
        try:
            _quiet_parse([flag, "/tmp/x"])
            _check(False, f"{flag} must not exist")
        except SystemExit:
            pass
    _check(_parse_args(["--status"]).status and _parse_args(["--look", "2"]).look == 2 and _parse_args(["--look", "3"]).look == 3, "cli flags")
    for bad_look in ("0", "4"):
        try:
            _quiet_parse(["--look", bad_look])
            _check(False, "look must be 1, 2 or 3")
        except SystemExit:
            pass
    log("status and cli ok")

    # 9) the clock gate comes before everything: no file is read when it is too early; look 2 needs look 1, look 3 needs look 2
    lay_e = Layout(tmp / "repo_early")
    for k, (y, m, d) in ((1, (2027, 3, 7)), (2, (2027, 6, 5)), (3, (2027, 12, 7))):
        try:
            run_pipeline(lay_e, k, clock=lambda y=y, m=m, d=d: _utc(y, m, d) - timedelta(seconds=1))
            _check(False, f"look {k} one second early must be refused")
        except TooEarly:
            pass
    try:
        run_pipeline(lay_e, 4, clock=lambda: _utc(2030, 1, 1))
        _check(False, "look 4 does not exist")
    except FwdError:
        pass
    _check(not lay_e.root.exists() or not list(lay_e.root.rglob("*")), "an early refusal wrote something")
    log("clock gate ok")

    # 10) pipeline fixtures. Scenario A: ordinary positive carry, look 1.
    def new_repo(name):
        return _make_repo(tmp / name)

    def put_look(lay, look, **kw):
        asm = {k: kw.pop(k) for k in list(kw) if k in ("fetch_utc", "px_start", "px_end", "hl_start", "hl_end", "px_failures", "hl_failures",
                                                         "bs_errors", "extra", "man_over")}
        files, meta = _gen(px_mod, g, look, **kw)
        return _assemble(lay, look, files, meta, **asm)

    def at(look, hours=3):
        return lambda: datetime.combine(READ_DATES[look], dtime(0, 0), tzinfo=timezone.utc) + timedelta(hours=hours)

    def run(lay, look, **kw):
        kw.setdefault("clock", at(look))
        return run_pipeline(lay, look, **kw)

    def refuses(lay, look, needle, exc=FwdError, done=False, **kw):
        try:
            run(lay, look, **kw)
            _check(False, f"expected a refusal mentioning {needle!r}")
        except (exc, prereg.PreregError) as e:
            _check(needle in str(e), f"refusal text {str(e)!r} lacks {needle!r}")
        _check((done or not lay.results(look).exists()) and not list(lay.lane.glob(f"results_look{look}.tmp.*")), "a refused run wrote results")

    lay_a = new_repo("repo_a")
    put_look(lay_a, 1)
    sa = run(lay_a, 1)
    _check(sa["status"] == "CONTINUE" and sa["look"] == 1 and sa["futility"]["n_days"] == 90 and sa["window"] == ["2026-12-07", "2027-03-06"],
           f"scenario A should CONTINUE on 90 days: {sa['status']}")
    res = lay_a.results(1)
    _check(sorted(p.name for p in res.iterdir()) == ["receipt.json", "summary.json"] and not list(lay_a.lane.glob("results_look1.tmp.*")), "look 1 writes only summary and receipt")
    txt = (res / "summary.json").read_text()
    _check("PASS" not in txt and "decision" not in sa and "primary" not in sa and "nw_t_2x" not in txt and "top10_day_share" not in txt and "half_first" not in txt
           and "status-only" in sa["mode"], "the look-1 report must be status only and never a pass")
    rc = json.loads((res / "receipt.json").read_text())
    man_a = lay_a.look_dir(1) / MANIFEST_NAME
    _check(rc["fwd_manifest_sha256"] == sha256_file(man_a) and rc["status"] == "CONTINUE" and rc["look"] == 1 and rc["lane"] == LANE_NAME
           and rc["outputs"]["summary.json"] == sha256_file(res / "summary.json") and rc["prereg_sha256"] == sha256_file(lay_a.prereg)
           and rc["code_pins"] == parse_block(lay_a.prereg.read_text()) and rc["run_utc"] == "2027-03-07T03:00:00Z"
           and set(rc["data_files"]) == set(json.loads(man_a.read_text())["files"]) and sa["fwd_manifest_sha256"] == rc["fwd_manifest_sha256"],
           "the receipt must carry the fetch-manifest hash, the PREREG hash, the pins and every data hash")
    keep = (res / "summary.json").read_bytes()
    refuses(lay_a, 1, "each look runs once", AlreadyRun, done=True)
    _check((res / "summary.json").read_bytes() == keep, "a second run replaced the results")
    s_ = status_report(lay_a, at(1))
    _check(s_["looks"][0]["state"] == "done: CONTINUE" and s_["next_look"] == {"look": 2, "read_date": "2027-06-05", "state": "not_due"}, "status after look 1")
    # three poisoned axis days after the window were present in every file of scenario A: the result is the same without them
    lay_a2 = new_repo("repo_a_notail")
    put_look(lay_a2, 1, tail=False)
    sa2 = run(lay_a2, 1)
    _check(json.dumps(g._clean(sa2["futility"]), sort_keys=True) == json.dumps(g._clean(sa["futility"]), sort_keys=True), "data after the window changed the result")
    (lay_a2.look_dir(1) / hl_path("BTC")).write_bytes(b"corrupt")                    # even with the data now corrupt, a second run is refused first
    refuses(lay_a2, 1, "each look runs once", AlreadyRun, done=True)
    log("scenario A (CONTINUE, receipt, second run refused, tail ignored) ok")

    # B) hand-computed nets at 1x, 2x, 3x (L-09): 13 coins, G = 0.0005 a day, exact zero price gap, weight 1/13 each
    lay_h = new_repo("repo_hand")
    put_look(lay_h, 1, gmean=0.0005, gsd=0.0, pgsd=0.0)
    sh = run(lay_h, 1)
    for m in (1, 2, 3):
        want = (90 * 0.0005 - 2 * m * 6.5e-4) / 90 * 365
        _check(_close(sh["futility"][f"net_ann_{m}x"], want, 1e-9), f"hand net at {m}x: {sh['futility'][f'net_ann_{m}x']} vs {want}")
    _check(sh["status"] == "CONTINUE" and sh["futility"]["n_days"] == 90, "hand scenario")
    # a flat fixture: no signal, so the 2x net is exactly 0 -> FUTILITY_NULL (<= 0)
    lay_f = new_repo("repo_flat")
    put_look(lay_f, 1, gmean=0.0, gsd=0.0, pgsd=0.0)
    sf = run(lay_f, 1)
    _check(sf["futility"]["net_ann_2x"] == 0.0 and sf["status"] == "FUTILITY_NULL", "a 2x net of exactly 0 must stop the lane")
    # 1x net > 0 but 2x net < 0: the 2x net decides
    d_ = 0.0005 - 0.002 / 90
    lay_c = new_repo("repo_c")
    put_look(lay_c, 1, gmean=0.0005, gsd=0.0, pgsd=0.0, prof=("const", d_))
    sc = run(lay_c, 1)
    _check(sc["futility"]["net_ann_1x"] > 0 > sc["futility"]["net_ann_2x"] and sc["status"] == "FUTILITY_NULL", "the 2x net, not the 1x net, must decide")
    # positive mean (+17 %/yr) but a bootstrap 5th percentile below -5 %/yr: 30 good days then 60 bad ones
    lay_d = new_repo("repo_d")
    put_look(lay_d, 1, gmean=0.001, gsd=0.0, pgsd=0.0, prof=("blocks", 30, 0.001, -0.0013))
    sd = run(lay_d, 1)
    _check(sd["futility"]["net_ann_2x"] > 0.1 and sd["futility"]["bootstrap_2x"]["lo"] < -0.05 < 0 < sd["futility"]["bootstrap_2x"]["hi"]
           and sd["status"] == "FUTILITY_NULL", f"the bootstrap 5th percentile must stop the lane: {sd['futility']}")
    # 1x > 2x > 0 > 3x: the 3x column does not decide either
    lay_c3 = new_repo("repo_c3")
    put_look(lay_c3, 1, gmean=0.0005, gsd=0.0, pgsd=0.0, prof=("const", 0.0005 - 0.003 / 90))
    sc3 = run(lay_c3, 1)["futility"]
    _check(sc3["net_ann_1x"] > sc3["net_ann_2x"] > 0 > sc3["net_ann_3x"] and sc3["bootstrap_2x"]["lo"] > -0.05, f"3x must not decide: {sc3}")
    log("scenarios B (hand 1x/2x/3x), flat, 2x-not-1x, bootstrap futility ok")

    # C) coverage: per file, at most 3 % of the 90 axis days missing; 2 pass, 3 give INCONCLUSIVE (never NULL), and no return is computed
    lay_k = new_repo("repo_cov_ok")
    put_look(lay_k, 1, drop=[("ETH", "pxb", 10), ("ETH", "pxb", 40)])
    sk = run(lay_k, 1)
    _check(sk["status"] == "CONTINUE" and sk["coverage"]["missing_days_per_file"]["ETH"]["bitstamp_price"] == 2 and sk["coverage"]["ok"], "2 of 90 missing must pass")
    for kind in ("pxb", "pxh", "bs", "hl"):
        lay_i = new_repo(f"repo_cov_{kind}")
        put_look(lay_i, 1, drop=[("SOL", kind, 0), ("SOL", kind, 45), ("SOL", kind, 89)])
        si = run(lay_i, 1)
        _check(si["status"] == "INCONCLUSIVE" and si["outcome"] == "INCONCLUSIVE" and si["coverage"]["failing_files"][0][:1] == ["SOL"]
               and si["coverage"]["failing_files"][0][2] == 3 and "futility" not in si and "primary" not in si and "no return" in si["note"]
               and "99" not in "" and json.loads((lay_i.results(1) / "receipt.json").read_text())["status"] == "INCONCLUSIVE",
               f"3 of 90 missing ({kind}) must be INCONCLUSIVE with no statistic: {si['status']}")
    lay_inc = new_repo("repo_cov_absent")
    put_look(lay_inc, 1, absent=[("ENA", "bs")])
    _check(run(lay_inc, 1)["status"] == "INCONCLUSIVE", "an absent file must be INCONCLUSIVE")
    lay_i = new_repo("repo_cov_absent_px")
    put_look(lay_i, 1, absent=[("ENA", "pxb")])
    sz = run(lay_i, 1)
    _check(sz["status"] == "INCONCLUSIVE" and ["ENA", "bitstamp_price", 90] in sz["coverage"]["failing_files"], "an absent price file misses all 90 days")
    # a bar missing before the window start only (axis day s0-1) is not a missing window day but kills the first price leg
    lay_i = new_repo("repo_cov_edge")
    put_look(lay_i, 1, drop=[("BTC", "pxb", -1), ("BTC", "pxb", 89), ("BTC", "pxb", 90), ("BTC", "hl", 5)])
    se = run(lay_i, 1)
    _check(se["coverage"]["missing_days_per_file"]["BTC"]["bitstamp_price"] == 1 and se["coverage"]["pooled_missing_coin_days"] == 3
           and se["coverage"]["missing_days_per_file"]["BTC"]["hyperliquid_funding"] == 1, "coverage counts axis days s0..e only; pooled counts price legs and funding")
    # every coin misses the first scored day on one file (1.1 %, within 3 %), so the portfolio has 89 scored days, not 90
    lay_i = new_repo("repo_scored")
    put_look(lay_i, 1, drop=[(c, "hl", 0) for c in COINS])
    ss = run(lay_i, 1)
    _check(ss["status"] == "INCONCLUSIVE" and ss["coverage"]["ok"] and "fewer scored" in ss["reason"] and "futility" not in ss,
           f"fewer scored days than the look requires must be INCONCLUSIVE: {ss['status']}")
    log("scenario C (coverage boundary 2/3 of 90, four file kinds, absent file) ok")

    # D) integrity (L-01): every pinned code file, the PREREG, every kind of fetched file, symlinks, unlisted files
    base = new_repo("repo_int")
    put_look(base, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    for rel in CODE_PINS:
        lay = new_repo("int_code_" + rel.replace("/", "_"))
        put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
        (lay.root / rel).write_bytes((lay.root / rel).read_bytes() + b"\n")
        refuses(lay, 1, "sha256")
    for rel in (px_path("bitstamp", "ETH"), px_path("hyperliquid", "ETH"), hl_path("BTC"), bs_path("SOL"), f"{PX_SUB}/manifest.json",
                f"{HL_SUB}/manifest.json", f"{BS_SUB}/manifest.json"):
        lay = new_repo("int_data_" + rel.replace("/", "_"))
        d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
        (d / rel).write_bytes((d / rel).read_bytes() + b"\n")
        refuses(lay, 1, "differs from fwd_manifest.json")
    lay = new_repo("int_unlisted")
    d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    _put(d, "px/notes.txt", "x")
    refuses(lay, 1, "unlisted")
    lay = new_repo("int_unlisted_csv")
    d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    _put(d, "px/bitstamp/FOO.csv", "x")
    refuses(lay, 1, "unlisted")
    lay = new_repo("int_gone")
    d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    (d / hl_path("DOGE")).unlink()
    refuses(lay, 1, "missing")
    lay = new_repo("int_link")
    d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    (tmp / "elsewhere.csv").write_bytes((d / bs_path("BTC")).read_bytes())
    (d / bs_path("BTC")).unlink()
    (d / bs_path("BTC")).symlink_to(tmp / "elsewhere.csv")
    refuses(lay, 1, "symlink")
    lay = new_repo("int_dirlink")
    d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    (d / PX_SUB / "hyperliquid").rename(tmp / "moved_hl")
    (d / PX_SUB / "hyperliquid").symlink_to(tmp / "moved_hl")
    refuses(lay, 1, "symlinked directory")
    lay = new_repo("int_nodir")
    refuses(lay, 1, "missing")
    lay = new_repo("int_nomanifest")
    d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    (d / MANIFEST_NAME).unlink()
    refuses(lay, 1, "did not finish")
    lay = new_repo("int_prereg")
    put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    lay.prereg.write_text(lay.prereg.read_text() + "\nedited\n")
    refuses(lay, 1, "changed after freezing")
    lay = new_repo("int_prereg_unfrozen")
    put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    prereg.sidecar(lay.prereg).unlink()
    refuses(lay, 1, "freeze the spec")
    for tag, edit in (("missing_pin", lambda t: t.replace(next(ln for ln in t.splitlines() if ln.endswith("lab/stats.py")) + "\n", "")),
                      ("extra_pin", lambda t: t.replace("```\n", f"{'0' * 64}  data/x.csv\n```\n", 1) if False else t.replace("\n```\n", f"\n{'0' * 64}  data/x.csv\n```\n"))):
        lay = new_repo("int_block_" + tag)
        put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
        text = lay.prereg.read_text()
        prereg.sidecar(lay.prereg).unlink()
        lay.prereg.write_text(edit(text))
        prereg.freeze(lay.prereg)
        refuses(lay, 1, "pin exactly the code files")
    for tag in ("flip", "size"):
        lay = new_repo("int_" + tag)
        d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
        if tag == "flip":
            b = bytearray((d / hl_path("BTC")).read_bytes())
            b[12] ^= 1
            (d / hl_path("BTC")).write_bytes(bytes(b))
        else:
            m_ = json.loads((d / MANIFEST_NAME).read_text())
            m_["files"][hl_path("BTC")]["bytes"] += 1
            (d / MANIFEST_NAME).write_text(json.dumps(m_))
        refuses(lay, 1, "differs from fwd_manifest.json")
    for tag, rel, key in (("px", f"{PX_SUB}/manifest.json", "bitstamp/ETH.csv"), ("hl", f"{HL_SUB}/manifest.json", "BTC.csv"),
                          ("bs", f"{BS_SUB}/manifest.json", "funding/solusd-perp.csv")):
        lay = new_repo("int_sub_" + tag)
        d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
        m_ = json.loads((d / rel).read_text())
        m_["files"][key]["sha256"] = "0" * 64
        (d / rel).write_text(json.dumps(m_))
        _reseal(lay, 1)
        refuses(lay, 1, "manifest with this sha256")
    lay = new_repo("int_unexpected_csv")
    d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    _put(d, "px/bitstamp/FOO.csv", "x")
    _reseal(lay, 1)
    refuses(lay, 1, "unexpected CSV")
    lay = new_repo("int_code_link")
    put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    (tmp / "copy.py").write_bytes((lay.root / PX_REL).read_bytes())
    (lay.root / PX_REL).unlink()
    (lay.root / PX_REL).symlink_to(tmp / "copy.py")
    refuses(lay, 1, "symlink")
    lay = new_repo("int_libdir")
    put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    (lay.root / "lab").rename(tmp / "moved_lab")
    (lay.root / "lab").symlink_to(tmp / "moved_lab")
    refuses(lay, 1, "resolves outside")
    lay = new_repo("int_prereg_link")
    put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    (tmp / "pre.md").write_bytes(lay.prereg.read_bytes())
    lay.prereg.unlink()
    lay.prereg.symlink_to(tmp / "pre.md")
    refuses(lay, 1, "symlink")
    lay = new_repo("int_lookdir_link")
    d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    d.rename(lay.data / "look1_real")
    d.symlink_to(lay.data / "look1_real")
    refuses(lay, 1, "missing")
    lay = new_repo("int_datadir_link")
    put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    lay.data.rename(tmp / "moved_data")
    lay.data.symlink_to(tmp / "moved_data")
    refuses(lay, 1, "resolves outside")
    lay = new_repo("int_manifest_link")
    d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    (tmp / "man.json").write_bytes((d / MANIFEST_NAME).read_bytes())
    (d / MANIFEST_NAME).unlink()
    (d / MANIFEST_NAME).symlink_to(tmp / "man.json")
    refuses(lay, 1, "did not finish")
    # the engine and the R550 runner come from the PINNED bytes: a repository whose pinned R549 engine charges 3 bp instead of 2 bp
    lay = _make_repo(tmp / "int_engine", patches={GAP_REL: ("COST_BS_BP = 2.0", "COST_BS_BP = 3.0")})
    put_look(lay, 1, gmean=0.0005, gsd=0.0, pgsd=0.0)
    se3 = run(lay, 1)
    for m in (1, 2, 3):
        _check(_close(se3["futility"][f"net_ann_{m}x"], (90 * 0.0005 - 2 * m * 7.5e-4) / 90 * 365, 1e-9), f"the engine must come from the pinned bytes ({m}x)")
    lay = _make_repo(tmp / "int_px_runner", patches={PX_REL: ("pg = rB - rH ", "pg = rB + rH ")})
    put_look(lay, 1, gmean=0.0005, gsd=0.0, pgsd=0.0)
    se4 = run(lay, 1)
    _check(abs(se4["futility"]["net_ann_2x"] - (90 * 0.0005 - 2 * 2 * 6.5e-4) / 90 * 365) > 1e-3, "the R550 runner must come from the pinned bytes")
    lay = new_repo("int_bs_noruns")
    d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    m_ = json.loads((d / f"{BS_SUB}/manifest.json").read_text())
    m_["runs"] = []
    (d / f"{BS_SUB}/manifest.json").write_text(json.dumps(m_))
    _reseal(lay, 1)
    refuses(lay, 1, "recorder manifest")
    log("integrity before the run ok")

    # E) fetch manifest content: window, look, schema, fetch time vs the read date, sub-manifest failures and coverage of the request
    wr = lambda man, look=1: check_fwd_manifest(man, look)  # noqa: E731
    good = {"schema": 1, "lane": LANE_NAME, "look": 1, "window_start": "2026-12-07", "window_end": "2027-03-06", "n_days": 90, "fetch_utc": "2027-03-07T00:00:00Z"}
    wr(good)
    for k, v in (("schema", 2), ("lane", "x"), ("look", 2), ("window_start", "2026-12-08"), ("window_end", "2027-03-05"), ("n_days", 89),
                 ("fetch_utc", "2027-03-06T23:59:59Z"), ("fetch_utc", "garbage")):
        try:
            wr({**good, k: v})
            _check(False, f"{k}={v} must be refused")
        except FwdError:
            pass
    wr({**good, "look": 2, "window_end": "2027-06-04", "n_days": 180, "fetch_utc": "2027-06-05T00:00:00Z"}, 2)
    try:
        wr({**good, "look": 2, "window_end": "2027-06-04", "n_days": 180, "fetch_utc": "2027-06-04T23:59:59Z"}, 2)
        _check(False, "look 2 data fetched before its read date must be refused")
    except FwdError:
        pass
    need1 = needed_windows(1)
    _check(need1 == {"px": ("2026-12-05T00:00:00Z", "2027-03-06T00:00:00Z"), "hl": ("2026-11-22T00:00:00Z", "2027-03-06T01:00:00Z")}, f"needed windows {need1}")
    _check(needed_windows(2) == {"px": ("2026-12-05T00:00:00Z", "2027-06-04T00:00:00Z"), "hl": ("2026-11-22T00:00:00Z", "2027-06-04T01:00:00Z")}, "needed windows, look 2")
    _check(needed_windows(3) == {"px": ("2026-12-05T00:00:00Z", "2027-12-06T00:00:00Z"), "hl": ("2026-11-22T00:00:00Z", "2027-12-06T01:00:00Z")}, "needed windows, look 3")
    for tag, kw, needle in (("pxfail", {"px_failures": [{"file": "x"}]}, "price manifest records failures"),
                            ("hlfail", {"hl_failures": [{"coin": "x"}]}, "HL funding manifest records failures"),
                            ("bserr", {"bs_errors": ["boom"]}, "recorder manifest records errors"),
                            ("pxstart", {"px_start": "2026-12-05T00:00:01Z"}, "does not cover"),
                            ("pxend", {"px_end": "2027-03-05T23:59:59Z"}, "does not cover"),
                            ("hlstart", {"hl_start": "2026-11-22T00:00:01Z"}, "does not cover"),
                            ("hlend", {"hl_end": "2027-03-06T00:59:59Z"}, "does not cover"),
                            ("early", {"fetch_utc": "2027-03-06T23:59:59Z"}, "before the read date")):
        lay = new_repo("man_" + tag)
        put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0, **kw)
        refuses(lay, 1, needle)
    lay = new_repo("man_exact_edges")
    put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0, px_start="2026-12-05T00:00:00Z", px_end="2027-03-06T00:00:00Z",
             hl_start="2026-11-22T00:00:00Z", hl_end="2027-03-06T01:00:00Z", fetch_utc="2027-03-07T00:00:00Z")
    _check(run(lay, 1)["status"] == "CONTINUE", "manifests that cover the request exactly must be accepted")
    lay = new_repo("man_window")
    put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0, man_over={"window_end": "2027-03-05"})
    refuses(lay, 1, "window_end")
    log("fetch manifest checks ok")

    # F) verification AFTER the measurement (L-02): any change between the two checks writes nothing and leaves no temporary directory
    def corrupt(rel_fn):
        return lambda stage: rel_fn()

    for tag in ("data", "manifest", "code", "prereg", "prereg_refrozen"):
        lay = new_repo("after_" + tag)
        d = put_look(lay, 1, gmean=0.001, gsd=0.0, pgsd=0.0)

        def edit(stage, lay=lay, d=d, tag=tag):
            if tag == "data":
                (d / hl_path("BTC")).write_bytes((d / hl_path("BTC")).read_bytes() + b"\n")
            elif tag == "manifest":
                (d / MANIFEST_NAME).write_bytes((d / MANIFEST_NAME).read_bytes() + b"\n")
            elif tag == "code":
                (lay.root / SELF_REL).write_bytes((lay.root / SELF_REL).read_bytes() + b"\n")
            elif tag == "prereg":
                lay.prereg.write_text(lay.prereg.read_text() + "\nedited\n")
            else:
                prereg.sidecar(lay.prereg).unlink()
                lay.prereg.write_text(lay.prereg.read_text() + "\nedited and re-frozen\n")
                prereg.freeze(lay.prereg)

        try:
            run(lay, 1, hook=edit)
            _check(False, f"an edit of {tag} during the run must stop it")
        except (FwdChanged, prereg.PreregError) as e:
            _check(isinstance(e, FwdChanged) or "changed after freezing" in str(e), str(e))
        _check(not lay.results(1).exists() and not list(lay.lane.glob("results_look1.tmp.*")), f"{tag}: failed second check wrote something")
    log("verification after the run ok")

    # G) look 2 (180 days): gating on look 1, the four tests of the pass rule, futility, CONTINUE and the INCONCLUSIVE boundary
    def look2_repo(name, **kw):
        lay = _make_repo(tmp / name)
        shutil.copytree(lay_a.results(1), lay.results(1))
        put_look(lay, 2, **kw)
        return lay

    lay = new_repo("look2_nolook1")
    put_look(lay, 2)
    refuses(lay, 2, "look 1 has not run", AlreadyRun)
    lay = new_repo("look2_stopped")
    shutil.copytree(lay_f.results(1), lay.results(1))
    put_look(lay, 2)
    refuses(lay, 2, "stopped the lane", AlreadyRun)
    _check(status_report(lay, at(2))["next_look"] is None and status_report(lay, at(2))["looks"][1]["state"].startswith("stopped")
           and status_report(lay, at(3))["looks"][2]["state"].startswith("stopped: look 1 was FUTILITY_NULL"), "status after a futility stop")
    lay = look2_repo("look2_early")
    refuses(lay, 2, "look 2", TooEarly, clock=lambda: _utc(2027, 6, 4, 23, 59, 59))
    # PASS: noisy carry + 10 spike days of +2 % (top-10 share about 0.56: descriptive only)
    lay_p = look2_repo("look2_pass", prof=("spikes", 10, 0.02))
    sp = run(lay_p, 2)
    dp = sp["decision"]
    _check(sp["status"] == "PASS" and dp["outcome"] == "PASS" and dp["nw_t_2x"] >= 2.0 and dp["half_first_2x"] > 0 and dp["half_second_2x"] > 0
           and dp["net_ann_2x"] > 0 and dp["net_ann_2x_without_best10_days"] > 0 and sp["prior_look"] == 1 and sp["prior_look_status"] == "CONTINUE"
           and 0.5 < dp["top10_day_share_2x"] < 0.6, f"look 2 PASS fixture: {dp}")
    _check(sorted(p_.name for p_ in lay_p.results(2).iterdir()) == ["coin_days.csv", "portfolio_daily.csv", "receipt.json", "summary.json"], "look 2 outputs")
    rows = (lay_p.results(2) / "portfolio_daily.csv").read_text().splitlines()
    _check(len(rows) == 181 and rows[1].startswith("2026-12-07,") and rows[-1].startswith("2027-06-04,"), "look 2 must score 2026-12-07 .. 2027-06-04 (180 days)")
    cd = (lay_p.results(2) / "coin_days.csv").read_text().splitlines()
    _check(min(r.split(",")[0] for r in cd[1:]) == "2026-12-07" and max(r.split(",")[0] for r in cd[1:]) == "2027-06-04", "coin-days outside the window")
    cols = {m: [float(r.split(",")[k]) for r in rows[1:]] for m, k in (("1x", 6), ("2x", 7), ("3x", 8))}
    daily_net = cols["2x"]
    _check(_close(dp["net_ann_2x"], sum(daily_net) / 180 * 365, 1e-9) and abs(dp["nw_t_2x"] - eng.nw(np.array(daily_net), 20)[2]) < 1e-9
           and abs(px_mod.stats_px(eng, np.array(daily_net))["nw_t"] - dp["nw_t_2x"]) < 1e-12, "look 2 statistics differ from the daily file")
    _check(_close(dp["two_leg_capital_net_ann_2x"], dp["net_ann_2x"] / 2, 1e-12) and _close(dp["two_leg_capital_minus_bill_2x"], dp["net_ann_2x"] / 2 - 0.0413, 1e-12),
           "two-leg capital basis (net / 2) and the bill are reported")
    for m in ("1x", "2x", "3x"):                     # the net after removing the ten best DAYS, independent of net_ex_best, from the daily file
        want = sum(sorted(cols[m])[:-10]) / 170 * 365
        _check(_close(dp[f"net_ann_{m}_without_best10_days"], want, 1e-9), f"net after removing the 10 best days differs from the daily file ({m})")
    top = sorted(daily_net)[-10:]
    _check(_close(dp["top10_day_share_2x"], sum(top) / sum(daily_net), 1e-9) and _close(dp["net_ann_2x_without_best10_days"], (sum(daily_net) - sum(top)) / 170 * 365, 1e-9),
           "top-10 share (descriptive) and the removal differ from the daily file")
    half = (len(daily_net) + 1) // 2
    _check(_close(dp["half_first_2x"], sum(daily_net[:half]) / half * 365, 1e-9) and _close(dp["half_second_2x"], sum(daily_net[half:]) / (180 - half) * 365, 1e-9), "halves")
    bl = sp["primary"]["portfolio"]["bootstrap_2x"]
    _check(bl["seed"] == 551 and bl["block_days"] == 30 and bl["n_days"] == 180, "look 2 reports the lane's own bootstrap")
    s_p = status_report(lay_p, at(3))
    _check(s_p["looks"][1]["state"] == "done: PASS" and s_p["looks"][2]["state"] == "stopped: look 2 was PASS" and s_p["next_look"] is None, "status after a look-2 PASS")
    # a top-10-day share of 0.71 (spikes of +4 %) is above the old bar of 0.6 and does not matter any more: PASS
    sn = run(look2_repo("look2_share", prof=("spikes", 10, 0.04)), 2)["decision"]
    _check(sn["outcome"] == "PASS" and 0.6 < sn["top10_day_share_2x"] < 1.0 and sn["nw_t_2x"] >= 2.0 and sn["net_ann_2x_without_best10_days"] > 0,
           f"a top-10 share above 0.6 must not stop a PASS: {sn}")
    # CONTINUE only because the net after removing the ten best days is negative (t, halves and net pass; the share is above 1)
    spk = dict(gmean=0.0005, gsd=0.0, pgsd=0.0, prof=("spikes_drift", 10, 0.01, 0.00065))
    lay_x2 = look2_repo("look2_exbest", **spk)
    sx = run(lay_x2, 2)
    dx = sx["decision"]
    _check(sx["status"] == "CONTINUE" and dx["net_ann_2x"] > 0 and dx["nw_t_2x"] >= 2.0 and dx["half_first_2x"] > 0 and dx["half_second_2x"] > 0
           and dx["net_ann_2x_without_best10_days"] < 0 and dx["top10_day_share_2x"] > 1.0
           and sorted(p_.name for p_ in lay_x2.results(2).iterdir()) == ["coin_days.csv", "portfolio_daily.csv", "receipt.json", "summary.json"],
           f"only the removal of the ten best days may fail: {dx}")
    # CONTINUE only because the second half is negative (the whole 180 days is positive with a large t)
    sh2 = run(look2_repo("look2_half", gsd=0.00005, prof=("secondhalf", 0.00102)), 2)["decision"]
    _check(sh2["outcome"] == "CONTINUE" and sh2["half_second_2x"] < 0 < sh2["half_first_2x"] and sh2["net_ann_2x"] > 0 and sh2["nw_t_2x"] >= 2.0
           and sh2["net_ann_2x_without_best10_days"] > 0, f"only the second half may fail: {sh2}")
    # t below 2.0 with a positive 2x net: CONTINUE at look 2 (look 3 may run)
    weak = dict(gmean=0.00015, gsd=1e-5, pgsd=0.01)
    lay_w2 = look2_repo("look2_weak", **weak)
    sw2 = run(lay_w2, 2)
    _check(sw2["status"] == "CONTINUE" and 0 < sw2["decision"]["net_ann_2x"] and sw2["decision"]["nw_t_2x"] < 2.0, f"a weak positive look 2 must CONTINUE: {sw2['decision']}")
    # hand nets at look 2, 1x/2x/3x
    lay_h2 = look2_repo("look2_hand", gmean=0.0005, gsd=0.0, pgsd=0.0)
    sh3 = run(lay_h2, 2)
    for m in (1, 2, 3):
        _check(_close(sh3["decision"][f"net_ann_{m}x"], (180 * 0.0005 - 2 * m * 6.5e-4) / 180 * 365, 1e-9), f"look 2 hand net at {m}x")
    d3 = sh3["decision"]
    _check(d3["net_ann_2x"] > 0 and d3["outcome"] == decision_outcome(2, d3["net_ann_2x"], d3["nw_t_2x"], d3["half_first_2x"], d3["half_second_2x"],
                                                                       d3["net_ann_2x_without_best10_days"]), "the outcome must be the decision rule applied to the 2x numbers")
    # futility at look 2: 1x net > 0 > 2x net is NULL (the lane stops), not CONTINUE
    lay_dr = look2_repo("look2_drift", gmean=0.0005, gsd=0.0, pgsd=0.0, prof=("const", 0.0005 - 0.002 / 180))
    sdr = run(lay_dr, 2)["decision"]
    _check(sdr["net_ann_1x"] > 0 > sdr["net_ann_2x"] and sdr["outcome"] == "NULL", "look 2 futility decides on the 2x net")
    _check(status_report(lay_dr, at(3))["looks"][2]["state"] == "stopped: look 2 was NULL" and status_report(lay_dr, at(3))["next_look"] is None, "status after a look-2 NULL")
    s_w = status_report(lay_w2, at(2))
    _check(s_w["looks"][1]["state"] == "done: CONTINUE" and s_w["next_look"] == {"look": 3, "read_date": "2027-12-07", "state": "not_due"}, "status after a look-2 CONTINUE")
    # INCONCLUSIVE at 6 of 180 (3.33 %), and 5 of 180 (2.78 %) still evaluates
    lay6 = look2_repo("look2_cov6", drop=[("LINK", "hl", j) for j in (5, 30, 60, 90, 120, 150)])
    s6 = run(lay6, 2)
    _check(s6["status"] == "INCONCLUSIVE" and s6["coverage"]["failing_files"] == [["LINK", "hyperliquid_funding", 6]] and "decision" not in s6
           and sorted(p_.name for p_ in lay6.results(2).iterdir()) == ["receipt.json", "summary.json"], "6 of 180 missing must be INCONCLUSIVE, with no daily file")
    s5 = run(look2_repo("look2_cov5", drop=[("LINK", "hl", j) for j in (5, 30, 60, 90, 120)]), 2)
    _check(s5["status"] in ("PASS", "CONTINUE", "NULL") and s5["coverage"]["ok"], "5 of 180 missing must be evaluated")
    lay_r = new_repo("race")
    put_look(lay_r, 1, gmean=0.001, gsd=0.0, pgsd=0.0)
    refuses(lay_r, 1, "each look runs once", AlreadyRun, done=True, hook=lambda stage: lay_r.results(1).mkdir())
    _check(lay_r.results(1).is_dir() and not list(lay_r.results(1).iterdir()), "a results directory that appears during the run must not be replaced")
    lay = _make_repo(tmp / "look2_after_inconclusive")
    shutil.copytree(lay_inc.results(1), lay.results(1))
    put_look(lay, 2, prof=("spikes", 10, 0.02))
    s2i = run(lay, 2)
    _check(s2i["prior_look_status"] == "INCONCLUSIVE" and s2i["status"] in ("PASS", "CONTINUE", "NULL"), "an INCONCLUSIVE look 1 is a used look but does not stop the lane")
    log("look 2 (gating, PASS, removal of the 10 best days, share not a gate, t 2.0, halves, CONTINUE, futility, coverage 5/6 of 180) ok")

    # G3) look 3 (365 days): needs look 2 to have run and not ended the lane; the same pass rule; anything else is NULL
    def look3_repo(name, prior, **kw):
        lay = _make_repo(tmp / name)
        shutil.copytree(lay_a.results(1), lay.results(1))
        shutil.copytree(prior.results(2), lay.results(2))
        put_look(lay, 3, **kw)
        return lay

    lay = new_repo("look3_nolook2")
    shutil.copytree(lay_a.results(1), lay.results(1))
    put_look(lay, 3)
    refuses(lay, 3, "look 2 has not run", AlreadyRun)
    refuses(look3_repo("look3_after_null", lay_dr), 3, "stopped the lane (NULL)", AlreadyRun)
    refuses(look3_repo("look3_after_pass", lay_p), 3, "stopped the lane (PASS)", AlreadyRun)
    lay = look3_repo("look3_early", lay_w2)
    refuses(lay, 3, "look 3", TooEarly, clock=lambda: _utc(2027, 12, 6, 23, 59, 59))
    refuses(lay, 3, "look 3", TooEarly, clock=lambda: _utc(2027, 12, 6))
    # PASS at look 3 after a CONTINUE at look 2 (t >= 2.0 on 365 days, the 10 best days removed still > 0)
    lay_p3 = look3_repo("look3_pass", lay_w2)
    s3 = run(lay_p3, 3)
    d3 = s3["decision"]
    _check(s3["status"] == "PASS" and d3["outcome"] == "PASS" and s3["look"] == 3 and s3["prior_look"] == 2 and s3["prior_look_status"] == "CONTINUE"
           and s3["window"] == ["2026-12-07", "2027-12-06"] and s3["scored_axis_days_required"] == 365 and d3["nw_t_2x"] >= 2.0
           and d3["half_first_2x"] > 0 and d3["half_second_2x"] > 0 and d3["net_ann_2x_without_best10_days"] > 0, f"look 3 PASS fixture: {d3}")
    rows3 = (lay_p3.results(3) / "portfolio_daily.csv").read_text().splitlines()
    cd3 = (lay_p3.results(3) / "coin_days.csv").read_text().splitlines()
    _check(sorted(p_.name for p_ in lay_p3.results(3).iterdir()) == ["coin_days.csv", "portfolio_daily.csv", "receipt.json", "summary.json"]
           and len(rows3) == 366 and rows3[1].startswith("2026-12-07,") and rows3[-1].startswith("2027-12-06,")
           and min(r.split(",")[0] for r in cd3[1:]) == "2026-12-07" and max(r.split(",")[0] for r in cd3[1:]) == "2027-12-06",
           "look 3 must score 2026-12-07 .. 2027-12-06 (365 days)")
    net3 = [float(r.split(",")[7]) for r in rows3[1:]]
    _check(_close(d3["net_ann_2x"], sum(net3) / 365 * 365, 1e-9) and abs(d3["nw_t_2x"] - eng.nw(np.array(net3), 20)[2]) < 1e-9
           and _close(d3["net_ann_2x_without_best10_days"], sum(sorted(net3)[:-10]) / 355 * 365, 1e-9)
           and _close(d3["top10_day_share_2x"], sum(sorted(net3)[-10:]) / sum(net3), 1e-9)
           and s3["primary"]["portfolio"]["bootstrap_2x"]["n_days"] == 365, "look 3 statistics differ from the daily file")
    rc3 = json.loads((lay_p3.results(3) / "receipt.json").read_text())
    _check(rc3["look"] == 3 and rc3["status"] == "PASS" and rc3["run_utc"] == "2027-12-07T03:00:00Z" and rc3["fwd_manifest_sha256"] == sha256_file(lay_p3.look_dir(3) / MANIFEST_NAME),
           "look 3 receipt")
    refuses(lay_p3, 3, "each look runs once", AlreadyRun, done=True)
    _check(status_report(lay_p3, at(3))["looks"][2]["state"] == "done: PASS" and status_report(lay_p3, at(3))["next_look"] is None, "status after a look-3 PASS")
    # look 3 after an INCONCLUSIVE look 2 (a used look that does not stop the lane): NULL only because the ten best days carry the gain
    spk3 = dict(gmean=0.0005, gsd=0.0, pgsd=0.0, prof=("spikes_drift", 10, 0.02, 0.00065, 36))
    lay_x3 = look3_repo("look3_exbest", lay6, **spk3)
    sx3 = run(lay_x3, 3)
    dx3 = sx3["decision"]
    _check(sx3["status"] == "NULL" and sx3["prior_look_status"] == "INCONCLUSIVE" and dx3["net_ann_2x"] > 0 and dx3["nw_t_2x"] >= 2.0 and dx3["half_first_2x"] > 0
           and dx3["half_second_2x"] > 0 and dx3["net_ann_2x_without_best10_days"] < 0 and dx3["top10_day_share_2x"] > 1.0,
           f"look 3: only the removal of the ten best days may fail, and it is NULL (the last look): {dx3}")
    # t below 2.0 with a positive 2x net is NULL at look 3 (it would be CONTINUE at look 2)
    sw3 = run(look3_repo("look3_weak", lay_w2, **weak), 3)
    _check(sw3["status"] == "NULL" and 0 < sw3["decision"]["net_ann_2x"] and sw3["decision"]["nw_t_2x"] < 2.0, f"a weak positive look 3 must be NULL: {sw3['decision']}")
    # futility at look 3: 1x net > 0 > 2x net is NULL
    sdr3 = run(look3_repo("look3_drift", lay_w2, gmean=0.0005, gsd=0.0, pgsd=0.0, prof=("const", 0.0005 - 0.002 / 365)), 3)["decision"]
    _check(sdr3["net_ann_1x"] > 0 > sdr3["net_ann_2x"] and sdr3["outcome"] == "NULL", "look 3 futility decides on the 2x net")
    # hand nets at look 3, 1x/2x/3x
    sh4 = run(look3_repo("look3_hand", lay_w2, gmean=0.0005, gsd=0.0, pgsd=0.0), 3)
    for m in (1, 2, 3):
        _check(_close(sh4["decision"][f"net_ann_{m}x"], (365 * 0.0005 - 2 * m * 6.5e-4) / 365 * 365, 1e-9), f"look 3 hand net at {m}x")
    # coverage at look 3: 10 of 365 (2.74 %) evaluates, 11 (3.01 %) is INCONCLUSIVE with no statistic
    s10 = run(look3_repo("look3_cov10", lay_w2, drop=[("LINK", "hl", j) for j in range(5, 355, 35)]), 3)
    _check(s10["coverage"]["ok"] and s10["coverage"]["missing_days_per_file"]["LINK"]["hyperliquid_funding"] == 10 and s10["status"] in ("PASS", "NULL"), "10 of 365 missing must be evaluated")
    lay11 = look3_repo("look3_cov11", lay_w2, drop=[("LINK", "hl", j) for j in range(5, 355, 32)])
    s11 = run(lay11, 3)
    _check(s11["status"] == "INCONCLUSIVE" and s11["coverage"]["failing_files"] == [["LINK", "hyperliquid_funding", 11]] and "decision" not in s11
           and sorted(p_.name for p_ in lay11.results(3).iterdir()) == ["receipt.json", "summary.json"], "11 of 365 missing must be INCONCLUSIVE, with no daily file")
    # fewer than 365 scored days (every coin misses the first axis day on one file: 1 of 365 per file is within 3 %): INCONCLUSIVE
    s364 = run(look3_repo("look3_364", lay_w2, drop=[(c, "hl", 0) for c in COINS]), 3)
    _check(s364["status"] == "INCONCLUSIVE" and s364["coverage"]["ok"] and "fewer scored" in s364["reason"], "364 scored days must be INCONCLUSIVE at look 3")
    log("look 3 (gating on look 2, read date, 365 days, PASS, removal of the 10 best days, t 2.0, futility, coverage 10/11 of 365) ok")
    # H) the real entry point has no override flags, and the clock is not a flag
    _check(_parse_args(["--selftest"]).selftest and _parse_args(["--print-inputs"]).print_inputs, "cli")


def _parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true", help="synthetic fixtures under /tmp only; no real data")
    ap.add_argument("--status", action="store_true", help="read-only: days elapsed, coins, next look date")
    ap.add_argument("--print-inputs", action="store_true", help="print sha256 lines for the PREREG inputs block")
    ap.add_argument("--look", type=int, choices=sorted(LOOK_DAYS), help="run look 1 (90 days), look 2 (180) or look 3 (365)")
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
    if a.status:
        print(json.dumps(status_report(Layout(ROOT)), indent=1))
        return 0
    if a.look is None:
        print("nothing to do: pass --look 1|2|3, --status, --print-inputs or --selftest", file=sys.stderr)
        return 2
    summary = run_pipeline(Layout(ROOT), a.look)
    log(f"{REGISTRY} look {a.look}: {summary['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
