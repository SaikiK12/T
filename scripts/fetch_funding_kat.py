"""Fetch the venue inputs for the funding known-answer tests (FUNDMATH, 2026-12-22). Public endpoints, no key.

Writes `data/a_funding_kat_20261222/` (a few MB) and its provenance `docs/provenance/a_funding_kat_20261222.json`:
- `hl_funding.csv`: Hyperliquid `fundingHistory` rows (coin, time, fundingRate, premium). The venue publishes the
  hourly average premium next to the settled rate, so the formula can be checked exactly.
- `binance_premium_1m.csv`: Binance USD-M `premiumIndexKlines` 1m (data.binance.vision daily archives).
- `kraken_rates.csv`: Kraken `historicalfundingrates` (absolute and relative rate per hour).
- `kraken_1m.csv`: Kraken charts v1 1m candles, tick types `mark` and `spot` (the index), for the sampled days.

Every sample ends before CUT (2026-10-22 00:00 UTC), the start of the earliest forward carry window (R278/R279). No
forward window of any carry lane is read. Throttled to about 1.5 requests a second per host.

Usage: python scripts/fetch_funding_kat.py [--out data/a_funding_kat_20261222]
"""
import argparse
import csv
import hashlib
import io
import json
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CUT_MS = int(datetime(2026, 10, 22, tzinfo=timezone.utc).timestamp() * 1000)
UA = {"User-Agent": "T-lab-fundmath/1.0", "Content-Type": "application/json"}

HL_COINS = ["BTC", "ETH", "SOL", "DOGE", "kPEPE", "WIF"]
HL_STARTS = ["2023-11-01", "2023-12-01", "2024-03-10", "2025-10-09", "2026-06-01"]
BN_SYMBOLS = ["BTCUSDT", "ETHUSDT", "DOGEUSDT"]
BN_DAYS = ["2021-04-13", "2021-05-19", "2022-11-09", "2024-03-11", "2025-10-10", "2026-06-01"]
KR_SYMBOLS = ["PF_XBTUSD", "PF_ETHUSD", "PF_SOLUSD", "PF_DOGEUSD"]
KR_DAYS = ["2026-01-15", "2026-03-02", "2026-07-01"]
KR_CHART_SYMBOLS = ["PF_XBTUSD", "PF_ETHUSD", "PF_DOGEUSD"]


def _ms(day):
    return int(datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)


def _get(url, data=None, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=UA, method="POST" if data else "GET")
            with urllib.request.urlopen(req, timeout=40) as r:
                body = r.read()
            time.sleep(0.7)
            return body
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (k + 1))
                continue
            if e.code == 404:
                return None
            raise
        except Exception:
            time.sleep(2 * (k + 1))
    raise RuntimeError(f"failed: {url}")


def fetch_hl(out):
    rows = []
    for coin in HL_COINS:
        for start in HL_STARTS:
            t0 = _ms(start)
            body = _get("https://api.hyperliquid.xyz/info",
                        json.dumps({"type": "fundingHistory", "coin": coin, "startTime": t0,
                                    "endTime": min(t0 + 499 * 3600_000, CUT_MS - 1)}).encode())
            for r in json.loads(body or b"[]"):
                if int(r["time"]) < CUT_MS:
                    rows.append([coin, int(r["time"]), r["fundingRate"], r["premium"]])
    with open(out / "hl_funding.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["coin", "time", "fundingRate", "premium"])
        w.writerows(rows)
    return len(rows)


def fetch_binance(out):
    n = 0
    with open(out / "binance_premium_1m.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "open_time", "open", "high", "low", "close"])
        for sym in BN_SYMBOLS:
            for day in BN_DAYS:
                url = (f"https://data.binance.vision/data/futures/um/daily/premiumIndexKlines/{sym}/1m/"
                       f"{sym}-1m-{day}.zip")
                body = _get(url)
                if body is None:
                    continue
                with zipfile.ZipFile(io.BytesIO(body)) as z:
                    text = z.read(z.namelist()[0]).decode()
                for line in text.splitlines():
                    p = line.split(",")
                    if not p[0].isdigit():
                        continue
                    w.writerow([sym, int(p[0]), p[1], p[2], p[3], p[4]])
                    n += 1
    return n


def fetch_kraken(out):
    n_rates = 0
    with open(out / "kraken_rates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "timestamp", "fundingRate", "relativeFundingRate"])
        for sym in KR_SYMBOLS:
            body = _get(f"https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol={sym}")
            for r in json.loads(body).get("rates", []):
                ts = int(datetime.strptime(r["timestamp"], "%Y-%m-%dT%H:%M:%SZ")
                         .replace(tzinfo=timezone.utc).timestamp() * 1000)
                if ts < CUT_MS:
                    w.writerow([sym, ts, repr(r["fundingRate"]), repr(r["relativeFundingRate"])])
                    n_rates += 1
    n_c = 0
    with open(out / "kraken_1m.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "tick", "time", "open", "close"])
        for sym in KR_CHART_SYMBOLS:
            for day in KR_DAYS:
                for tick in ("mark", "spot"):
                    for half in (0, 1):
                        f0 = _ms(day) // 1000 + half * 43200
                        body = _get(f"https://futures.kraken.com/api/charts/v1/{tick}/{sym}/1m?from={f0}"
                                    f"&to={f0 + 43200}")
                        for c in json.loads(body).get("candles", []):
                            if int(c["time"]) < CUT_MS:
                                w.writerow([sym, tick, int(c["time"]), c["open"], c["close"]])
                                n_c += 1
    return n_rates, n_c


def provenance(out, counts):
    files = sorted(p for p in out.iterdir() if p.is_file())
    h = hashlib.sha256()
    for p in files:
        h.update(p.name.encode())
        h.update(hashlib.sha256(p.read_bytes()).hexdigest().encode())
    rec = {
        "folder": f"data/{out.name}",
        "source": "api.hyperliquid.xyz/info fundingHistory; data.binance.vision futures/um/daily/premiumIndexKlines "
                  "1m; futures.kraken.com derivatives/api/v4/historicalfundingrates and api/charts/v1 mark/spot 1m",
        "script": "scripts/fetch_funding_kat.py",
        "recorded_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cut_utc": "2026-10-22T00:00:00Z (every row is earlier: no forward carry window is read)",
        "counts": counts,
        "files": len(files),
        "bytes": sum(p.stat().st_size for p in files),
        "per_file_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "combined_sha256": h.hexdigest(),
    }
    (ROOT / "docs" / "provenance" / f"{out.name}.json").write_text(json.dumps(rec, indent=1) + "\n")
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data" / "a_funding_kat_20261222"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    counts = {"hl_rows": fetch_hl(out), "binance_1m_rows": fetch_binance(out)}
    counts["kraken_rates"], counts["kraken_1m_rows"] = fetch_kraken(out)
    print(json.dumps(provenance(out, counts), indent=1))


if __name__ == "__main__":
    main()
