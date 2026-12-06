"""Raw public Hyperliquid funding history for the coins that Bitstamp perps share (R549 bitstamp_gap_v1, M573).

Acquisition only: no funding statistic, gap, mean, sign, correlation or performance number is computed.

coins     -> BTC ETH SOL XRP DOGE SUI ADA AVAX LINK ENA HYPE TAO ASTER (the Bitstamp contract is <coin>usd-perp,
             the Hyperliquid name is the coin itself, no dex prefix). A coin for which Hyperliquid returns no
             funding row at all is skipped and listed in manifest["skipped_no_hl_data"]; it is not a failure.
output    -> data/bitstamp_gap/hl_funding/ (gitignored, raw public data, keyless)
    - <COIN>.csv: fundingHistory rows (time ms, rate = fundingRate as published, a fraction per HOUR, premium)
      over [--start, --end), one row per print, ascending, duplicates by time removed
    - receipts.jsonl: one line per response (request body, sha256, bytes, fetch time)
    - manifest.json: source, window, fetch time, per-file row count, first/last timestamp and sha256, hourly gaps,
      skipped coins and failures. Written last.

Public endpoint only (POST https://api.hyperliquid.xyz/info), generic client name, paced at one request per
PACE_S seconds, retries with backoff. No credentials.

Safety (audit X-01..X-05, same as scripts/fetch_rth_night.py): refuses to start when OUT/manifest.json,
OUT/receipts.jsonl or any OUT/*.csv already exists (raw data is hashed by the PREREG and never overwritten);
exit code 1 when any request failed; a failed coin never leaves a CSV (temp file renamed only on success);
hitting the page cap or a non-list / malformed page raises; coin names must match [A-Za-z0-9_.-]+; the window
must lie in the past. The default window is fixed, not "now", so the file set is reproducible.

usage: .venv/bin/python scripts/fetch_hl_funding_bitstamp.py [--start 2024-09-27T00:00:00Z]
       [--end 2026-12-01T00:00:00Z] [--out DIR]       (run by the owner, not in the authoring session)
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "bitstamp_gap" / "hl_funding"
INFO = "https://api.hyperliquid.xyz/info"
UA = "lab-research-fetch/1.0"
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO", "ASTER"]
DEFAULT_START = "2024-09-27T00:00:00Z"
DEFAULT_END = "2026-12-01T00:00:00Z"      # exclusive: the last print fetched is 2026-11-30 23:00 UTC
HOUR_MS = 3_600_000
PACE_S = 0.5
MAX_PAGES = 1000
PAGE_ROWS = 500                            # fundingHistory returns at most 500 rows per request
COIN_RE = re.compile(r"[A-Za-z0-9_.-]+")
FUNDING_KEYS = ("time", "fundingRate", "premium")


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def now_ms():
    return int(time.time() * 1000)


def epoch_ms(s):
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)


def iso_ms(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(t) / 1000))


def valid_coin(coin):
    """True only for a strict [A-Za-z0-9_.-]+ name (fullmatch: no newline, slash or other separator)."""
    return isinstance(coin, str) and COIN_RE.fullmatch(coin) is not None


def http(body, tries=6):
    """POST one info request; retries with exponential backoff, longer on HTTP 429."""
    head = {"User-Agent": UA, "Accept": "application/json", "Content-Type": "application/json"}
    data = json.dumps(body).encode()
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(INFO, data=data, headers=head), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if k == tries - 1:
                raise
            wait = 20 * (k + 1) if e.code == 429 else 2 ** (k + 1)
        except Exception:
            if k == tries - 1:
                raise
            wait = 2 ** (k + 1)
        time.sleep(wait)


def post(body, rec):
    raw = http(body)
    if raw is None:
        raise RuntimeError("HTTP 404 for " + json.dumps(body, sort_keys=True))
    rec.write(json.dumps({"body": body, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                          "at": now_iso()}) + "\n")
    rec.flush()
    time.sleep(PACE_S)
    return json.loads(raw)


def check_page(page, what):
    """A response page must be a JSON list of dicts carrying the funding keys (null counts as empty)."""
    if page is None:
        return []
    if not isinstance(page, list):
        raise RuntimeError(f"{what}: expected a JSON list, got {type(page).__name__}")
    for x in page:
        if not isinstance(x, dict) or any(k not in x for k in FUNDING_KEYS):
            raise RuntimeError(f"{what}: malformed row {str(x)[:120]!r}")
    return page


def funding(coin, s0, s1, rec):
    """All fundingHistory rows with s0 <= time < s1, ascending, one per timestamp."""
    rows, t = [], s0
    for _ in range(MAX_PAGES):
        if t >= s1:
            break
        page = check_page(post({"type": "fundingHistory", "coin": coin, "startTime": t, "endTime": s1}, rec),
                          "fundingHistory " + coin)
        if not page:
            break
        rows += [x for x in page if s0 <= int(x["time"]) < s1]
        nxt = int(page[-1]["time"]) + 1
        if nxt <= t:
            break
        t = nxt
        if len(page) < PAGE_ROWS:
            break
    else:
        if t < s1:
            raise RuntimeError(f"fundingHistory {coin}: page cap {MAX_PAGES} reached before {iso_ms(s1)}; "
                               "history would be truncated")
    out = {int(x["time"]): x for x in rows}
    return [out[k] for k in sorted(out)]


def write_csv(path, header, rows):
    """Write to a temp name and rename on success, so a failure never leaves a partial or replaced file."""
    tmp = path.with_name(path.name + ".tmp")
    try:
        with open(tmp, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header)
            w.writerows(rows)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def hour_floor(t):
    return int(t) // HOUR_MS * HOUR_MS


def gap_ranges(hours):
    """Sorted hour-open ms -> compact [{from, to, hours}] runs (data-quality metadata, not a statistic)."""
    runs = []
    for h in hours:
        if runs and h == runs[-1][1] + HOUR_MS:
            runs[-1][1] = h
        else:
            runs.append([h, h])
    return [{"from": iso_ms(a), "to": iso_ms(b), "hours": (b - a) // HOUR_MS + 1} for a, b in runs]


def missing_within(obs_ms):
    """Missing hours between the first and last observation (pre-listing time is not a gap)."""
    if not obs_ms:
        return []
    have = {int(round(t / HOUR_MS)) * HOUR_MS for t in obs_ms}
    return [h for h in range(min(have), max(have) + 1, HOUR_MS) if h not in have]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=DEFAULT_START)
    ap.add_argument("--end", default=DEFAULT_END, help="exclusive UTC end")
    ap.add_argument("--out", default=str(OUT), help="output directory; must hold no manifest, receipts or CSV")
    a = ap.parse_args(argv)
    out = Path(a.out)
    s0, s1 = epoch_ms(a.start), epoch_ms(a.end)
    if s0 >= s1:
        print("refusing to run: --start must be before --end", file=sys.stderr)
        return 2
    if s1 > now_ms():
        print("refusing to run: --end lies in the future, the last hour would be partial", file=sys.stderr)
        return 2

    existing = [p for p in ("manifest.json", "receipts.jsonl") if (out / p).exists()]
    existing += sorted(p.name for p in out.glob("*.csv")) if out.exists() else []
    if existing:
        print(f"refusing to run: {out} already holds {existing[:5]} (raw data is hashed by the PREREG and "
              "never overwritten); pass --out with a new directory", file=sys.stderr)
        return 2
    bad = [c for c in COINS if not valid_coin(c)]
    if bad:
        print(f"refusing to run: invalid coin name(s) {bad!r}", file=sys.stderr)
        return 2

    out.mkdir(parents=True, exist_ok=True)
    man = {
        "source": "api.hyperliquid.xyz/info (fundingHistory; public, no key); rate = fundingRate as published, "
                  "a fraction per hour",
        "start": iso_ms(s0),
        "end_exclusive": iso_ms(s1),
        "fetched_utc": now_iso(),
        "coins_requested": COINS,
        "files": {},
        "skipped_no_hl_data": [],
        "gaps": {},
        "failures": [],
    }
    with open(out / "receipts.jsonl", "x") as rec:
        for coin in COINS:
            path = out / f"{coin}.csv"
            try:
                rows = funding(coin, s0, s1, rec)
                if not rows:
                    man["skipped_no_hl_data"].append(coin)
                    print(coin, "no Hyperliquid funding rows: skipped", flush=True)
                    continue
                table = [[int(x["time"]), x["fundingRate"], x["premium"]] for x in rows]
                write_csv(path, ["time", "rate", "premium"], table)
                missing = missing_within([r[0] for r in table])
                man["files"][f"{coin}.csv"] = {
                    "rows": len(table), "first_time": table[0][0], "last_time": table[-1][0],
                    "first_iso": iso_ms(table[0][0]), "last_iso": iso_ms(table[-1][0]),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                if missing:
                    man["gaps"][coin] = {"missing_hours": len(missing), "missing": gap_ranges(missing)}
                print(coin, len(table), "funding rows", "missing hours", len(missing), flush=True)
            except Exception as e:  # noqa: BLE001 - recorded, exit code 1
                path.unlink(missing_ok=True)
                path.with_name(path.name + ".tmp").unlink(missing_ok=True)
                man["failures"].append({"coin": coin, "endpoint": "fundingHistory", "error": repr(e)})
                print(coin, "FAILED", repr(e), flush=True)
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(len(COINS), "coins;", len(man["files"]), "files;", len(man["skipped_no_hl_data"]), "skipped;",
          len(man["failures"]), "failures")
    return 1 if man["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
