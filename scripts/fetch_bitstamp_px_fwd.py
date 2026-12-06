"""Fetch wrapper for R551 bitstamp_px_fwd (method M575): raw public data for ONE look, at read time, into a NEW directory.

Acquisition only: no return, gap, mean or performance number is computed. Nothing under data/bitstamp_perps,
data/bitstamp_gap or data/bitstamp_px is written (those are hash-pinned by the frozen R549 / R550 lanes); this wrapper
only READS the pinned Bitstamp funding CSVs as a seed.

It executes the EXACT BYTES of the three pinned fetchers (verified against the frozen PREREG's inputs block; none of them
is edited) and fills data/bitstamp_px_fwd/look<N>/ :
    px/          scripts/fetch_bitstamp_hl_prices.py   --start <first axis day - 2 d> --end <last axis day 00:00>
                 daily bars of both venues; the bar OPENED on d-1 is the price at axis day d (R550's clock)
    hl_funding/  scripts/fetch_hl_funding_bitstamp.py  --start <first axis day - 15 d> --end <last axis day 01:00>
                 Hyperliquid hourly funding; the first 14 pre-window days are signal input only (seen, not scored)
    bs_perps/    scripts/record_bitstamp_perps.py      --out <new dir> --only <13 contracts> --max-requests 600
                 Bitstamp 8-hourly funding. The recorder merges into a directory, so the 13 pinned CSVs of
                 data/bitstamp_perps/funding are COPIED into the new directory first and the recorder then pages
                 back from now until it reaches them; the pinned originals are never written.
    fwd_manifest.json   written last: look, window, fetch time, the arguments used, the sha256 of the seed copies and of
                 the fetcher bytes, and sha256 + size of EVERY file below. The runner pins the data through this
                 manifest (its hash goes into the receipt) and verifies it before and after the measurement.
The fetch is staged in data/bitstamp_px_fwd/look<N>.partial and renamed to look<N> only when all three fetchers exited 0
and the manifest is written. A failed fetch leaves its .partial directory (nothing is deleted); move it aside by hand and
fetch again: the runner never reads a .partial directory.

REFUSES: before the look's read date (UTC; 2027-03-07 for look 1, 2027-06-05 for look 2, 2027-12-07 for look 3); unless the PREREG is frozen and the
three fetchers match its pins; when look<N> or look<N>.partial exists; a --start/--end/--out that is not the look's own
window and directory (they exist so that the command line states what is fetched).

usage (owner, on or after the read date, after the freeze):
  .venv/bin/python scripts/fetch_bitstamp_px_fwd.py --look 1 --start 2026-12-07 --end 2027-03-06 --out data/bitstamp_px_fwd/look1
  .venv/bin/python scripts/fetch_bitstamp_px_fwd.py --look 2 --start 2026-12-07 --end 2027-06-04 --out data/bitstamp_px_fwd/look2
  .venv/bin/python scripts/fetch_bitstamp_px_fwd.py --look 3 --start 2026-12-07 --end 2027-12-06 --out data/bitstamp_px_fwd/look3
"""
import argparse
import hashlib
import json
import os
import re
import sys
import types
from datetime import date, datetime, timedelta, timezone
from datetime import time as dtime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

LANE_NAME = "bitstamp_px_fwd"
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO", "ASTER"]
FWD_START = date(2026, 12, 7)
LOOK_DAYS = {1: 90, 2: 180, 3: 365}
READ_DATES = {1: date(2027, 3, 7), 2: date(2027, 6, 5), 3: date(2027, 12, 7)}
TRAIL_FETCH_DAYS = 15
HOUR_S = 3_600
MAX_REQUESTS = 600
DATA_DIR = f"data/{LANE_NAME}"
PX_SUB, HL_SUB, BS_SUB = "px", "hl_funding", "bs_perps"
MANIFEST_NAME = "fwd_manifest.json"
SEED_DIR = "data/bitstamp_perps/funding"
PREREG_REL = f"experiments/{LANE_NAME}/PREREG.md"
FETCHERS = {"px": "scripts/fetch_bitstamp_hl_prices.py", "hl": "scripts/fetch_hl_funding_bitstamp.py",
            "rec": "scripts/record_bitstamp_perps.py"}
_LINE = re.compile(r"([0-9a-f]{64})  (\S+)")


class FetchRefused(Exception):
    """A precondition failed; nothing was fetched."""


def utc_now():
    return datetime.now(timezone.utc)


def window(look):
    return FWD_START, FWD_START + timedelta(days=LOOK_DAYS[look] - 1)


def read_allowed(now, look):
    if now.tzinfo is None:
        raise FetchRefused("the clock must return a timezone-aware UTC datetime")
    return now >= datetime.combine(READ_DATES[look], dtime(0, 0), tzinfo=timezone.utc)


def iso_utc(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def day_start_iso(d, extra_s=0):
    return iso_utc(datetime.combine(d, dtime(0, 0), tzinfo=timezone.utc) + timedelta(seconds=extra_s))


def contract(coin):
    return f"{coin.lower()}usd-perp"


def fetch_args(look, staging):
    """The exact argument lists passed to the three pinned fetchers' main()."""
    s, e = window(look)
    return {
        "px": ["--start", day_start_iso(s - timedelta(days=2)), "--end", day_start_iso(e), "--out", str(Path(staging) / PX_SUB)],
        "hl": ["--start", day_start_iso(s - timedelta(days=TRAIL_FETCH_DAYS)), "--end", day_start_iso(e, HOUR_S),
               "--out", str(Path(staging) / HL_SUB)],
        "rec": ["--out", str(Path(staging) / BS_SUB), "--only", ",".join(contract(c) for c in COINS),
                "--max-requests", str(MAX_REQUESTS)],
    }


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def load_tools(root):
    """The three fetchers' main() functions, executed from bytes verified against the frozen PREREG's inputs block."""
    root = Path(root)
    path = root / PREREG_REL
    prereg.verify(path)
    m = re.search(r"```inputs\n(.*?)```", path.read_text(), re.S)
    if not m:
        raise FetchRefused("PREREG has no inputs block")
    pins = {}
    for ln in m.group(1).strip().splitlines():
        g = _LINE.fullmatch(ln.strip())
        if g:
            pins[g.group(2)] = g.group(1)
    mains, code = {}, {}
    for key, rel in FETCHERS.items():
        p = root / rel
        if p.is_symlink() or not p.is_file():
            raise FetchRefused(f"{rel}: missing or a symlink")
        data = p.read_bytes()
        if pins.get(rel) != sha256_bytes(data):
            raise FetchRefused(f"{rel}: sha256 differs from the frozen PREREG pin")
        mod = types.ModuleType(f"fwd_pinned_{key}")
        mod.__file__ = str(p)
        exec(compile(data, str(p), "exec"), mod.__dict__)  # noqa: S102 - pinned, hash-verified bytes
        mains[key], code[rel] = mod.main, sha256_bytes(data)
    return types.SimpleNamespace(px_main=mains["px"], hl_main=mains["hl"], rec_main=mains["rec"], code_sha=code)


def tree_files(staging):
    """{rel posix path: bytes} of every file under `staging` except the manifest; a symlink raises."""
    staging, out = Path(staging), {}
    for dirpath, dirnames, filenames in os.walk(staging, followlinks=False):
        for name in dirnames + filenames:
            if (Path(dirpath) / name).is_symlink():
                raise FetchRefused(f"{Path(dirpath) / name}: symlink in the fetched tree")
        for name in filenames:
            p = Path(dirpath) / name
            rel = p.relative_to(staging).as_posix()
            if rel != MANIFEST_NAME:
                out[rel] = p.read_bytes()
    return out


def fetch_look(root, look, now, tools=None, start=None, end=None, out=None):
    """Fetch one look. Returns 0 on success, 2 on a refusal, 1 when a fetcher failed (the .partial directory stays)."""
    root = Path(root)
    try:
        s, e = window(look)
        if not read_allowed(now, look):
            raise FetchRefused(f"look {look} may be fetched on or after {READ_DATES[look]} 00:00 UTC; it is {iso_utc(now)}")
        if (start is not None and start != s.isoformat()) or (end is not None and end != e.isoformat()):
            raise FetchRefused(f"--start/--end must be the look's own window {s}..{e}")
        dest = root / DATA_DIR / f"look{look}"
        if out is not None and Path(out).resolve() != dest.resolve():
            raise FetchRefused(f"--out must be {dest}: the runner reads only that directory")
        staging = dest.with_name(dest.name + ".partial")
        if dest.exists() or staging.exists():
            raise FetchRefused(f"{dest} or {staging} exists: raw data is never overwritten; move it aside by hand")
        tools = tools or load_tools(root)
        seed_src = root / SEED_DIR
        seeds = {}
        for c in COINS:
            p = seed_src / f"{contract(c)}.csv"
            if p.is_symlink() or not p.is_file():
                raise FetchRefused(f"seed {p} is missing or a symlink")
            seeds[f"{contract(c)}.csv"] = p.read_bytes()
    except (FetchRefused, prereg.PreregError) as err:
        print(f"refusing to fetch: {err}", file=sys.stderr)
        return 2
    args = fetch_args(look, staging)
    (staging / BS_SUB / "funding").mkdir(parents=True)
    for name, data in seeds.items():
        (staging / BS_SUB / "funding" / name).write_bytes(data)
    for key, fn in (("px", tools.px_main), ("hl", tools.hl_main), ("rec", tools.rec_main)):
        code = fn(args[key])
        if code != 0:
            print(f"{key} fetcher exited {code}: {staging} is kept and never read; move it aside and fetch again", file=sys.stderr)
            return 1
    files = tree_files(staging)
    man = {"schema": 1, "lane": LANE_NAME, "look": look, "window_start": s.isoformat(), "window_end": e.isoformat(),
           "n_days": LOOK_DAYS[look], "fetch_utc": iso_utc(now),
           "fetch_args": {k: [a if not a.startswith(str(staging)) else a.replace(str(staging), "<staging>") for a in v]
                          for k, v in args.items()},
           "seed_from": SEED_DIR, "seed_sha256": {k: sha256_bytes(v) for k, v in seeds.items()},
           "fetcher_sha256": getattr(tools, "code_sha", {}),
           "files": {rel: {"sha256": sha256_bytes(b), "bytes": len(b)} for rel, b in sorted(files.items())}}
    (staging / MANIFEST_NAME).write_text(json.dumps(man, indent=1) + "\n")
    staging.rename(dest)
    print(f"look {look}: {len(files)} files fetched into {dest}; fetch manifest sha256 "
          f"{sha256_bytes((dest / MANIFEST_NAME).read_bytes())}")
    return 0


def main(argv=None, clock=None, tools=None, root=ROOT):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--look", type=int, choices=sorted(LOOK_DAYS), required=True)
    ap.add_argument("--start", help="first scored axis day; must be the look's own (2026-12-07)")
    ap.add_argument("--end", help="last scored axis day; must be the look's own (2027-03-06, 2027-06-04 or 2027-12-06)")
    ap.add_argument("--out", help="must be data/bitstamp_px_fwd/look<N>")
    a = ap.parse_args(argv)
    return fetch_look(root, a.look, (clock or utc_now)(), tools, a.start, a.end, a.out)


if __name__ == "__main__":
    sys.exit(main())
