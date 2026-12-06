"""Raw public Hyperliquid xyz 1H candles and funding for a later frozen RTH/night study.

Acquisition only: no returns, spreads, correlations, performance or any other market statistic is computed.

universe  -> 76 control coins read from experiments/xyzwknd_v1/universe.csv plus 11 treated names
             (URNM DKNG BIRD BX ZM EBAY BB BOT SHAZ NCLD ICE). API name is xyz:<coin>.
bars      -> data/rth_night/ (gitignored, raw public data, keyless)
    - candles/<COIN>.csv: candleSnapshot 1 h (t open ms, T close ms, o, h, l, c, v, n) over [--start, now)
    - funding/<COIN>.csv: fundingHistory (time ms, rate, premium) over the same window
    - receipts.jsonl: one line per response (request body, sha256, bytes, fetch time), so every request is
      reproducible without storing the raw payloads a second time
    - manifest.json: source, fetch time, per-file row counts, first/last timestamp, sha256, gaps and failures

Public endpoint only (POST https://api.hyperliquid.xyz/info), generic client name, paced, retries with backoff.

Safety (audit X-01..X-05): exit code 1 when any request failed; a failed coin never leaves a CSV behind (files are
written to a temp name and renamed only on success); the run refuses to start when OUT/manifest.json or
OUT/receipts.jsonl already exists (use --out with a new directory) and never appends to receipts.jsonl; candles still
forming at fetch time (t + 1h > fetch time) are dropped and counted in the manifest; hitting the page cap or a
non-list / malformed page raises; coin names must match [A-Za-z0-9_.-]+ before they are used in a path.

usage: .venv/bin/python scripts/fetch_rth_night.py [--start 2026-10-25T00:00:00Z] [--end 2026-12-04T09:30:00Z]
       [--out DIR]  (--end defaults to the current UTC time; --out defaults to data/rth_night)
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
UNIVERSE = ROOT / "experiments" / "xyzwknd_v1" / "universe.csv"
OUT = ROOT / "data" / "rth_night"
INFO = "https://api.hyperliquid.xyz/info"
UA = "lab-research-fetch/1.0"
TREATED = ["URNM", "DKNG", "BIRD", "BX", "ZM", "EBAY", "BB", "BOT", "SHAZ", "NCLD", "ICE"]
CONTROL_N = 76
HOUR_MS = 3_600_000
PACE_S = 0.5
MAX_PAGES = 1000
COIN_RE = re.compile(r"[A-Za-z0-9_.-]+")
CANDLE_KEYS = ("t", "T", "o", "h", "l", "c", "v", "n")
FUNDING_KEYS = ("time", "fundingRate", "premium")


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def epoch_ms(s):
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)


def now_ms():
    return int(time.time() * 1000)


def valid_coin(coin):
    """True only for a strict [A-Za-z0-9_.-]+ name (fullmatch: no newline, slash or other separator)."""
    return isinstance(coin, str) and COIN_RE.fullmatch(coin) is not None


def check_coin(coin):
    if not valid_coin(coin):
        raise ValueError(f"invalid coin name {coin!r}: must match [A-Za-z0-9_.-]+")
    return coin


def iso_ms(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(t) / 1000))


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


def check_page(page, keys, what):
    """A response page must be a JSON list of dicts carrying `keys` (null counts as empty)."""
    if page is None:
        return []
    if not isinstance(page, list):
        raise RuntimeError(f"{what}: expected a JSON list, got {type(page).__name__}")
    for x in page:
        if not isinstance(x, dict) or any(k not in x for k in keys):
            raise RuntimeError(f"{what}: malformed row {str(x)[:120]!r}")
    return page


def candles(coin, s0, s1, rec):
    rows, t = [], s0
    for _ in range(MAX_PAGES):
        if t >= s1:
            break
        page = check_page(post({"type": "candleSnapshot",
                                "req": {"coin": coin, "interval": "1h", "startTime": t, "endTime": s1}}, rec),
                          CANDLE_KEYS, "candleSnapshot " + coin)
        rows += page
        if len(page) < 5000:
            break
        nxt = int(page[-1]["t"]) + 1
        if nxt <= t:
            break
        t = nxt
    else:
        if t < s1:
            raise RuntimeError(f"candleSnapshot {coin}: page cap {MAX_PAGES} reached before {iso_ms(s1)}; "
                               "history would be truncated")
    out = {int(x["t"]): x for x in rows if s0 <= int(x["t"]) < s1}
    return [out[k] for k in sorted(out)]


def drop_forming(rows, fetch_ms):
    """Remove candles still forming at fetch time (open + 1 h > fetch time). Returns (kept, dropped_count)."""
    kept = [x for x in rows if int(x["t"]) + HOUR_MS <= fetch_ms]
    return kept, len(rows) - len(kept)


def funding(coin, s0, s1, rec):
    rows, t = [], s0
    for _ in range(MAX_PAGES):
        if t >= s1:
            break
        page = check_page(post({"type": "fundingHistory", "coin": coin, "startTime": t, "endTime": s1}, rec),
                          FUNDING_KEYS, "fundingHistory " + coin)
        if not page:
            break
        rows += [x for x in page if int(x["time"]) < s1]
        nxt = int(page[-1]["time"]) + 1
        if nxt <= t:
            break
        t = nxt
        if len(page) < 500:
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


def discard_stale(path):
    """A coin that failed must not keep a CSV from an earlier, partial run of the same directory."""
    path.unlink(missing_ok=True)
    path.with_name(path.name + ".tmp").unlink(missing_ok=True)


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
    """Missing hour opens between the first and last observation (pre-listing time is not a gap)."""
    if not obs_ms:
        return []
    have = {hour_floor(t) for t in obs_ms}
    return [h for h in range(hour_floor(min(obs_ms)), hour_floor(max(obs_ms)) + 1, HOUR_MS) if h not in have]


def file_entry(path, rows, first_key, last_key, first_t, last_t):
    return {"rows": rows, first_key: first_t, last_key: last_t,
            "first_iso": iso_ms(first_t) if first_t is not None else "",
            "last_iso": iso_ms(last_t) if last_t is not None else "",
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-10-25T00:00:00Z")
    ap.add_argument("--end", default=None, help="exclusive UTC end, default now")
    ap.add_argument("--out", default=str(OUT), help="output directory; must not already hold manifest.json")
    a = ap.parse_args(argv)
    out = Path(a.out)
    s0 = epoch_ms(a.start)
    s1 = epoch_ms(a.end) if a.end else now_ms()

    for existing in ("manifest.json", "receipts.jsonl"):
        if (out / existing).exists():
            print(f"refusing to run: {out / existing} already exists (raw data is frozen and hashed); "
                  "pass --out with a new directory", file=sys.stderr)
            return 2

    with open(UNIVERSE, newline="") as f:
        control = [r["coin"] for r in csv.DictReader(f)]
    if len(control) != CONTROL_N:
        raise SystemExit(f"expected {CONTROL_N} control symbols in {UNIVERSE}, found {len(control)}")
    treated = [c for c in TREATED if c not in control]
    coins = control + treated
    bad = [c for c in coins if not valid_coin(c)]
    if bad:
        print(f"refusing to run: invalid coin name(s) {bad!r}; must match [A-Za-z0-9_.-]+", file=sys.stderr)
        return 2

    (out / "candles").mkdir(parents=True, exist_ok=True)
    (out / "funding").mkdir(parents=True, exist_ok=True)
    man = {
        "source": "api.hyperliquid.xyz/info (candleSnapshot 1h, fundingHistory; dex xyz; public, no key)",
        "start": a.start,
        "end_exclusive": iso_ms(s1),
        "fetched_utc": now_iso(),
        "control_n": len(control),
        "treated": treated,
        "symbols": coins,
        "files": {},
        "gaps": {},
        "dropped_forming_candles": {"rule": "open + 1h > fetch time", "total": 0, "by_coin": {}},
        "failures": [],
    }
    with open(out / "receipts.jsonl", "x") as rec:
        for coin in coins:
            check_coin(coin)
            name = "xyz:" + coin
            krows = []
            kp = out / "candles" / f"{coin}.csv"
            fp = out / "funding" / f"{coin}.csv"
            try:
                fetch_ms = now_ms()   # taken before the request: a candle completing mid-request is dropped, not kept
                k, n_forming = drop_forming(candles(name, s0, s1, rec), fetch_ms)
                krows = [[int(x["t"]), int(x["T"]), x["o"], x["h"], x["l"], x["c"], x["v"], int(x["n"])]
                         for x in k]
                write_csv(kp, ["t", "T", "o", "h", "l", "c", "v", "n"], krows)
                if n_forming:
                    man["dropped_forming_candles"]["by_coin"][coin] = n_forming
                    man["dropped_forming_candles"]["total"] += n_forming
                man["files"][f"candles/{coin}.csv"] = file_entry(
                    kp, len(krows), "first_t", "last_t",
                    krows[0][0] if krows else None, krows[-1][0] if krows else None)
                kgap = missing_within([r[0] for r in krows])
            except Exception as e:
                krows = []
                kgap = []
                discard_stale(kp)
                man["failures"].append({"coin": coin, "endpoint": "candleSnapshot", "error": repr(e)})
            frows = []
            try:
                fr = funding(name, s0, s1, rec)
                frows = [[int(x["time"]), x["fundingRate"], x["premium"]] for x in fr]
                write_csv(fp, ["time", "rate", "premium"], frows)
                man["files"][f"funding/{coin}.csv"] = file_entry(
                    fp, len(frows), "first_time", "last_time",
                    frows[0][0] if frows else None, frows[-1][0] if frows else None)
                fgap = missing_within([r[0] for r in frows])
            except Exception as e:
                frows = []
                fgap = []
                discard_stale(fp)
                man["failures"].append({"coin": coin, "endpoint": "fundingHistory", "error": repr(e)})
            if kgap or fgap:
                man["gaps"][coin] = {"candles_missing_hours": len(kgap), "candles_missing": gap_ranges(kgap),
                                     "funding_missing_hours": len(fgap), "funding_missing": gap_ranges(fgap)}
            print(coin, len(krows), "candles", len(frows), "funding",
                  "gaps", len(kgap), len(fgap), flush=True)
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(len(coins), "symbols;", len(man["files"]), "files;", len(man["failures"]), "failures;",
          man["dropped_forming_candles"]["total"], "forming candles dropped")
    return 1 if man["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
