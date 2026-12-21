"""Track C (microstructure) bulk downloader with a provenance manifest per dataset.

A download manifest is a JSON file {"dataset": NAME, "source": TEXT, "items": [{"url", "dest", "checksum_url"?,
"group"?, "size"?}]}. `fetch` downloads every item into its dest (resume via HTTP Range on a .part file, retries with
backoff, a wall-clock limit per file), skips a file already on disk whose size matches the server's, verifies the
Binance `.CHECKSUM` sidecar when an item names one, and records url, bytes, sha256, fetched_utc and status (ok,
failed, missing) per file in docs/provenance/<NAME>.json. `head` asks the server for each item's size without
downloading, for budgeting. `plan d1|d1h|d2` writes the Track C manifests from data/c_manifest/sample.json.

Integrity only: the provenance records bytes, sha256, the archive check and the number of data rows; no statistic of
the market data is computed here.

`plan d3` also writes data/c_manifest/sample_d3.json (Bybit ob500 + Bybit/OKX trades days); `trim` applies the
fixed D3 budget rule (drop LINKUSDT, then holdout to 6 days) to a HEADed manifest.

usage: python scripts/c_fetch_micro.py plan d1|d1h|d2|d3
       python scripts/c_fetch_micro.py head MANIFEST [--workers 4]
       python scripts/c_fetch_micro.py trim data/c_manifest/d3.json
       python scripts/c_fetch_micro.py fetch MANIFEST [--workers 2] [--timeout 1200] [--max-gb 25]
"""
import argparse
import gzip
import hashlib
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROV = ROOT / "docs" / "provenance"
MANIFESTS = ROOT / "data" / "c_manifest"
UA = {"User-Agent": "lab-trackc/1"}
CHUNK = 1 << 20


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(msg):
    print(f"{utc()} {msg}", flush=True)


def rate_wait(e, k):
    """Seconds to wait after HTTP 429: the server's Retry-After or x-ratelimit-reset-after, else a growing backoff."""
    h = getattr(e, "headers", None) or {}
    for name in ("Retry-After", "x-ratelimit-reset-after"):
        try:
            return min(float(h.get(name)) + 1, 300)
        except (TypeError, ValueError):
            pass
    return min(30 * (k + 1), 300)


def head(url, timeout=30, tries=6):
    """(status, bytes or None, md5 or None) for url; status is 'ok', 'missing' (404/403) or 'failed'.
    md5 is the server's x-md5 header when it sends one (datasets.tardis.dev does)."""
    req = urllib.request.Request(url, method="HEAD", headers=UA)
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                n = r.headers.get("Content-Length")
                md5 = (r.headers.get("x-md5") or "").strip('"') or None
                return "ok", int(n) if n is not None else None, md5
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < tries - 1:
                time.sleep(rate_wait(e, k))
                continue
            return ("missing" if e.code in (403, 404) else "failed"), None, None
        except Exception:
            return "failed", None, None
    return "failed", None, None


def download(url, dest, size=None, timeout=1200, sock_timeout=60):
    """Stream url into dest via dest.part, resuming a partial file with a Range request. Raises on error."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    have = part.stat().st_size if part.exists() else 0
    headers = dict(UA)
    if have:
        headers["Range"] = f"bytes={have}-"
    req = urllib.request.Request(url, headers=headers)
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=sock_timeout) as r:
        mode = "ab" if have and r.status == 206 else "wb"
        with open(part, mode) as f:
            while True:
                if time.time() - t0 > timeout:
                    raise TimeoutError(f"wall limit {timeout}s")
                b = r.read(CHUNK)
                if not b:
                    break
                f.write(b)
    got = part.stat().st_size
    if size is not None and got != size:
        raise IOError(f"size {got} != expected {size}")
    part.replace(dest)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def digests(path):
    """(sha256, md5) of a file in one pass."""
    h, m = hashlib.sha256(), hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
            m.update(b)
    return h.hexdigest(), m.hexdigest()


def rows(path):
    """Data rows (lines after a header line) in a .zip (first member) or .csv.gz; raises on a corrupt archive."""
    path = str(path)
    if path.endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            name = z.namelist()[0]
            with z.open(name) as f:
                n = sum(b.count(b"\n") for b in iter(lambda: f.read(CHUNK), b""))
            with z.open(name) as f:
                first = f.readline()
    elif path.endswith(".gz"):
        with gzip.open(path, "rb") as f:
            n = sum(b.count(b"\n") for b in iter(lambda: f.read(CHUNK), b""))
        with gzip.open(path, "rb") as f:
            first = f.readline()
    else:
        return None
    has_header = bool(first) and not first[:1].isdigit()
    return n - (1 if has_header else 0)


def checksum_of(text):
    """The sha256 in a Binance .CHECKSUM body ('<hex>  <file>')."""
    return text.strip().split()[0].lower() if text.strip() else None


def fetch_text(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read().decode()


class Provenance:
    """docs/provenance/<dataset>.json, rewritten atomically after every file."""

    def __init__(self, dataset, source, path=None):
        self.path = Path(path) if path else PROV / f"{dataset}.json"
        self.lock = threading.Lock()
        if self.path.exists():
            self.doc = json.loads(self.path.read_text())
        else:
            self.doc = {"folder": "", "source": source, "script": "scripts/c_fetch_micro.py", "files": {}}
        self.doc["dataset"] = dataset
        self.doc["source"] = source

    def put(self, rel, rec):
        with self.lock:
            self.doc["files"][rel] = rec
            self.save()

    def get(self, rel):
        return self.doc["files"].get(rel)

    def save(self):
        files = self.doc["files"]
        ok = [r for r in files.values() if r["status"] == "ok"]
        self.doc["recorded_utc"] = utc()
        self.doc["summary"] = {
            "ok": len(ok), "bytes_ok": sum(r["bytes"] or 0 for r in ok),
            **{s: sum(1 for r in files.values() if r["status"] == s) for s in ("failed", "missing", "skipped_budget")}}
        ordered = dict(sorted(files.items()))
        h = hashlib.sha256()
        for rel, r in ordered.items():
            if r["status"] == "ok":
                h.update(f"{rel}:{r['sha256']}\n".encode())
        self.doc["combined_sha256"] = h.hexdigest()
        self.doc["files"] = ordered
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.doc, indent=1) + "\n")
        tmp.replace(self.path)


def rel_dest(dest):
    p = Path(dest)
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


def fetch_one(item, prov, timeout=1200, retries=6, get_head=head, get=download, get_text=fetch_text):
    """Download one manifest item and record it; returns the provenance record."""
    url, dest = item["url"], Path(item["dest"])
    if not dest.is_absolute():
        dest = ROOT / dest
    rel = rel_dest(dest)
    res = get_head(url)
    status, size = res[0], res[1]
    md5 = res[2] if len(res) > 2 else None
    rec = {"url": url, "bytes": None, "sha256": None, "fetched_utc": utc(), "status": status,
           "group": item.get("group"), "checksum_verified": None, "rows": None, "error": None}
    if status == "missing":
        prov.put(rel, rec)
        return rec
    old = prov.get(rel)
    if dest.exists() and size is not None and dest.stat().st_size == size and old and old.get("status") == "ok" \
            and old.get("sha256") and not (md5 and not old.get("md5")):
        return old
    err = None
    for k in range(retries):
        try:
            if not (dest.exists() and size is not None and dest.stat().st_size == size):
                get(url, dest, size=size, timeout=timeout)
            err = None
            break
        except Exception as e:
            err = f"{type(e).__name__}: {e}"[:200]
            if isinstance(e, urllib.error.HTTPError) and e.code == 429:
                time.sleep(rate_wait(e, k))
            else:
                time.sleep(min(2 ** k * 2, 30))
    if err:
        rec.update(status="failed", error=err)
        prov.put(rel, rec)
        return rec
    rec["status"] = "ok"
    rec["bytes"] = dest.stat().st_size
    rec["sha256"], got_md5 = digests(dest)
    if md5:                                       # the server's x-md5 header (Tardis)
        rec["md5"] = got_md5
        rec["checksum_verified"] = got_md5 == md5
        if not rec["checksum_verified"]:
            rec.update(status="failed", error=f"x-md5 mismatch: want {md5}")
    if item.get("checksum_url"):
        try:
            want = checksum_of(get_text(item["checksum_url"]))
            rec["checksum_verified"] = want == rec["sha256"]
            if not rec["checksum_verified"]:
                rec.update(status="failed", error=f"CHECKSUM mismatch: want {want}")
        except Exception as e:
            rec["checksum_verified"] = None
            rec["error"] = f"checksum unavailable: {type(e).__name__}: {e}"[:200]
    if rec["status"] == "ok":
        try:
            rec["rows"] = rows(dest)
        except Exception as e:
            rec.update(status="failed", error=f"corrupt archive: {type(e).__name__}: {e}"[:200])
    prov.put(rel, rec)
    return rec


def run_fetch(manifest, workers=2, timeout=1200, max_gb=25.0, prov_path=None, **kw):
    m = json.loads(Path(manifest).read_text())
    prov = Provenance(m["dataset"], m.get("source", ""), prov_path)
    prov.doc["folder"] = m.get("folder", prov.doc.get("folder", ""))
    items = [i for i in m["items"] if not i.get("skip")]
    for i in m["items"]:
        if i.get("skip"):
            prov.put(rel_dest(ROOT / i["dest"]), {"url": i["url"], "bytes": i.get("size"), "sha256": None,
                                                 "fetched_utc": utc(), "status": "skipped_budget",
                                                 "group": i.get("group"), "error": i.get("skip")})
    budget = max_gb * 1e9
    used = [0]
    lock = threading.Lock()

    def job(item):
        with lock:
            if used[0] > budget:
                return {"status": "failed", "error": "track budget reached"}
        rec = fetch_one(item, prov, timeout=timeout, **kw)
        with lock:
            used[0] += rec.get("bytes") or 0
        log(f"{rec['status']:7s} {rec.get('bytes') or 0:>11} {item['url']}" +
            (f"  ({rec['error']})" if rec.get("error") else ""))
        return rec

    with ThreadPoolExecutor(max_workers=workers) as ex:
        out = list(ex.map(job, items))
    prov.save()
    log(f"done {m['dataset']}: {prov.doc['summary']}")
    return out


def run_head(manifest, workers=4):
    m = json.loads(Path(manifest).read_text())
    with ThreadPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(lambda i: head(i["url"])[:2], m["items"]))
    for i, (s, n) in zip(m["items"], res):
        i["head"], i["size"] = s, n
    Path(manifest).write_text(json.dumps(m, indent=1) + "\n")
    tot = {}
    for i in m["items"]:
        g = tot.setdefault(i.get("group", ""), {"n": 0, "ok": 0, "bytes": 0})
        g["n"] += 1
        g["ok"] += i["head"] == "ok"
        g["bytes"] += i["size"] or 0
    for g, t in tot.items():
        log(f"{g}: {t['ok']}/{t['n']} present, {t['bytes'] / 1e9:.2f} GB")
    log(f"total {sum(t['bytes'] for t in tot.values()) / 1e9:.2f} GB")
    return m


def plan_d1(sample):
    base = "https://data.binance.vision/data/futures/um/daily"
    items = []
    for split, key in (("discovery", "d1_discovery_days"), ("validation", "d1_validation_days")):
        for day in sample[key]:
            for sym in sample["binance_um_symbols"]:
                for kind in ("bookTicker", "aggTrades"):
                    name = f"{sym}-{kind}-{day}.zip"
                    url = f"{base}/{kind}/{sym}/{name}"
                    items.append({"url": url, "checksum_url": url + ".CHECKSUM", "group": f"{kind}/{split}",
                                  "dest": f"data/binance_um_tick/{kind}/{sym}/{name}"})
    return {"dataset": "c_binance_um_tick", "folder": "data/binance_um_tick",
            "source": "data.binance.vision USD-M futures daily bookTicker and aggTrades", "items": items}


def plan_d1h(sample):
    """Binance aggTrades on the holdout first-of-month days (bookTicker ends in 2024, so trades only): the primary
    source for the holdout trades that Tardis's free tier stopped serving (transfer limit, 2026-12-21)."""
    base = "https://data.binance.vision/data/futures/um/daily/aggTrades"
    items = []
    for day in sample["tardis_fom"]["holdout_binance_days"]:
        for sym in sample["binance_um_symbols"]:
            name = f"{sym}-aggTrades-{day}.zip"
            url = f"{base}/{sym}/{name}"
            items.append({"url": url, "checksum_url": url + ".CHECKSUM", "group": "aggTrades/holdout_fom",
                          "dest": f"data/binance_um_tick/aggTrades/{sym}/{name}"})
    return {"dataset": "c_binance_um_tick", "folder": "data/binance_um_tick",
            "source": "data.binance.vision USD-M futures daily bookTicker and aggTrades", "items": items}


def plan_d2(sample):
    t = sample["tardis_fom"]
    base = "https://datasets.tardis.dev/v1"
    items = []

    def add(ex, kind, day, sym, group):
        y, mo, d = day.split("-")
        items.append({"url": f"{base}/{ex}/{kind}/{y}/{mo}/{d}/{sym}.csv.gz", "group": group,
                      "dest": f"data/tardis_fom/{ex}/{kind}/{day}_{sym}.csv.gz"})

    seen = set()

    def add_once(ex, kind, day, sym, group):
        if (ex, kind, day, sym) not in seen:
            seen.add((ex, kind, day, sym))
            add(ex, kind, day, sym, group)

    for day in t["holdout_binance_days"]:
        for sym in sample["binance_um_symbols"]:
            for kind in ("quotes", "trades"):
                add_once("binance-futures", kind, day, sym, f"a_holdout_binance_{kind}")
    for split in ("discovery", "validation", "holdout"):
        for day in t[f"leadlag_{split}_days"]:
            for ex, fmt in t["leadlag_venues"].items():
                for c in t["leadlag_coins"]:
                    add_once(ex, "quotes", day, fmt.format(C=c), f"b_leadlag_{split}_{ex}")
    for split in ("discovery", "validation", "holdout"):
        for day in t[f"leadlag_{split}_days"]:
            add_once("deribit", "quotes", day, "BTC-PERPETUAL", "b_optional_deribit")
            add_once("binance-futures", "quotes", day, "BTCUSDT", "b_optional_deribit")
    q = t["queue_calibration"]
    for day in q["days"]:
        for sym in q["symbols"]:
            for kind in q["types"]:
                add_once("binance-futures", kind, day, sym, f"c_queue_{kind}")
    return {"dataset": "c_tardis_fom", "folder": "data/tardis_fom",
            "source": "datasets.tardis.dev free first-of-month CSV samples", "items": items}


D3_SYMBOLS = ("SOLUSDT", "DOGEUSDT", "LINKUSDT")
D3_HOLDOUT = ("2025-07-01", "2025-09-01", "2025-11-01", "2026-01-01", "2026-03-01", "2026-05-01", "2026-07-01",
              "2026-09-01")
D3_RULE = ("fixed before any D3 download (FEAT-002): discovery = the first 6 chronological seed-700 2023 days of "
           "sample.json, validation = the first 6 of its 2024 days, holdout = the 8 listed first-of-month days; "
           "after HEAD, if the total exceeds 9 GB drop LINKUSDT, then trim the holdout to its first 6 days, in that "
           "order; nothing is substituted")


def sample_d3(sample):
    """The D3 day/symbol sample, a pure function of sample.json and the fixed rule above."""
    return {"track": "C (microstructure)", "rule": D3_RULE, "symbols": list(D3_SYMBOLS),
            "discovery_days": sorted(sample["d1_discovery_days"])[:6],
            "validation_days": sorted(sample["d1_validation_days"])[:6],
            "holdout_days": list(D3_HOLDOUT), "budget_gb": 9.0}


def plan_d3(s3):
    """Bybit linear ob500 deltas + Bybit trades + OKX swap trades on the D3 days (replaces the lost Tardis lead-lag
    quotes and L2)."""
    items = []
    for split in ("discovery", "validation", "holdout"):
        for day in s3[f"{split}_days"]:
            for sym in s3["symbols"]:
                base = sym[:-4]
                items.append({"url": f"https://quote-saver.bycsi.com/orderbook/linear/{sym}/{day}_{sym}_ob500.data.zip",
                              "group": f"bybit_ob500/{split}", "sym": sym, "day": day, "split": split,
                              "dest": f"data/bybit_okx/bybit_ob500/{sym}/{day}_{sym}_ob500.data.zip"})
                items.append({"url": f"https://public.bybit.com/trading/{sym}/{sym}{day}.csv.gz",
                              "group": f"bybit_trades/{split}", "sym": sym, "day": day, "split": split,
                              "dest": f"data/bybit_okx/bybit_trades/{sym}/{sym}{day}.csv.gz"})
                d8 = day.replace("-", "")
                items.append({"url": f"https://static.okx.com/cdn/okex/traderecords/trades/daily/{d8}/"
                                     f"{base}-USDT-SWAP-trades-{day}.zip",
                              "group": f"okx_trades/{split}", "sym": sym, "day": day, "split": split,
                              "dest": f"data/bybit_okx/okx_trades/{base}-USDT-SWAP/{base}-USDT-SWAP-trades-{day}.zip"})
    return {"dataset": "c_bybit_okx", "folder": "data/bybit_okx",
            "source": "Bybit quote-saver ob500 + public.bybit.com trades + static.okx.com swap trades", "items": items}


def ob200_fallback(m, get_head=head):
    """Bybit's archive switched linear books from ob500 to ob200 files in late August 2025 (HEAD 2026-12-21:
    2025-08-15 ob500 200, 2025-08-25 ob500 404 / ob200 200). For a D3 ob500 item that HEADs 404, point it at the
    same day's and symbol's ob200 file (same venue, same day, 200 levels instead of 500; the top of book is
    identical) and HEAD again. A format change only: the day/symbol sample is unchanged."""
    for i in m["items"]:
        if i["group"].startswith("bybit_ob500") and i.get("head") == "missing" and not i.get("format_fallback"):
            url = i["url"].replace("_ob500.data.zip", "_ob200.data.zip")
            s, n = get_head(url)[:2]
            i.update(format_fallback={"from": i["url"], "head": s}, url=url, head=s, size=n,
                     dest=i["dest"].replace("_ob500.data.zip", "_ob200.data.zip"))


def trim_d3(m, budget_gb=9.0):
    """Apply the fixed trim rule to a HEADed D3 manifest: over budget -> drop LINKUSDT, then holdout to 6 days.
    Marks items with 'skip' (recorded as skipped_budget) and returns the list of steps applied."""
    def total():
        return sum(i.get("size") or 0 for i in m["items"] if not i.get("skip"))
    steps = []
    fell = [i for i in m["items"] if i.get("format_fallback")]
    if fell:
        steps.append(f"ob500 -> ob200 format fallback on {len(fell)} files")
    if total() > budget_gb * 1e9:
        for i in m["items"]:
            if i["sym"] == "LINKUSDT":
                i["skip"] = "D3 rule step 1: over 9 GB, LINKUSDT dropped"
        steps.append("drop LINKUSDT")
    if total() > budget_gb * 1e9:
        keep = sorted({i["day"] for i in m["items"] if i["split"] == "holdout"})[:6]
        for i in m["items"]:
            if i["split"] == "holdout" and i["day"] not in keep and not i.get("skip"):
                i["skip"] = "D3 rule step 2: still over 9 GB, holdout trimmed to 6 days"
        steps.append("holdout to 6 days")
    m["trim"] = {"steps": steps, "bytes_kept": total(), "budget_gb": budget_gb}
    return steps


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("plan", "head", "fetch", "trim"))
    ap.add_argument("arg")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--max-gb", type=float, default=25.0)
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        sample = json.loads((MANIFESTS / "sample.json").read_text())
        if a.arg == "d3":
            s3 = sample_d3(sample)
            s3["fixed_utc"] = utc()
            for p in (MANIFESTS / "sample_d3.json", PROV / "c_micro_sample_d3.json"):
                p.write_text(json.dumps(s3, indent=1) + "\n")
            m = plan_d3(s3)
        else:
            m = {"d1": plan_d1, "d1h": plan_d1h, "d2": plan_d2}[a.arg](sample)
        p = MANIFESTS / f"{a.arg}.json"
        p.write_text(json.dumps(m, indent=1) + "\n")
        log(f"{p}: {len(m['items'])} items")
    elif a.cmd == "head":
        run_head(a.arg, workers=a.workers)
    elif a.cmd == "trim":
        m = json.loads(Path(a.arg).read_text())
        ob200_fallback(m)
        steps = trim_d3(m)
        Path(a.arg).write_text(json.dumps(m, indent=1) + "\n")
        log(f"trim: {steps or 'none'}; kept {m['trim']['bytes_kept'] / 1e9:.2f} GB")
    else:
        run_fetch(a.arg, workers=a.workers, timeout=a.timeout, max_gb=a.max_gb)
    return 0


if __name__ == "__main__":
    sys.exit(main())
