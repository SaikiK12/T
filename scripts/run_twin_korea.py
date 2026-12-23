"""R585 `twin_korea_v1` (TWIN5): the preference share of a Korean company against its ordinary share, R582's rule on a market nobody here has looked at.

    python scripts/run_twin_korea.py fetch      # daily prices of every pair from aikstockdata.com, cut at 2026-09-30 before anything is written, into data/twin_korea/ (private copy)
    python scripts/run_twin_korea.py count      # lines, dates, traded value and tick sizes; no gain, no direction

Source to quote: 한국주식데이터(aikstockdata.com), from the Financial Services Commission's public data portal. Licence aiksd-public-1.1: non-profit use with the source named, no commercial redistribution.
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "twin_korea"
CUT = "20260930"
SITE = "https://aikstockdata.com/data/public/"
AGENT = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) research-reader"}
FIELDS = ("date", "open", "high", "low", "close", "volume")


def get(path: str) -> dict:
    for wait in (0, 20, 60):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(SITE + path, headers=AGENT), timeout=60) as r:
                return json.load(r)
        except OSError as e:
            print(path, type(e).__name__, e, flush=True)
    raise SystemExit(f"{path}: refused three times, stopped")


def pairs() -> dict[str, dict]:
    """A preference share has the first five digits of its ordinary share and another last digit; the ordinary one ends in 0."""
    names = {c: (n, m) for c, n, m in get("search_index_rows.json")["rows"]}
    return {c: dict(ordinary=c[:5] + "0", name=names[c][0], company=names[c[:5] + "0"][0], market=names[c][1]) for c in sorted(names) if c[-1] != "0" and c[:5] + "0" in names}


def fetch() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    book = DATA / "pairs.json"
    if not book.exists():
        book.write_text(json.dumps(pairs(), ensure_ascii=False, indent=1))
    P = json.loads(book.read_text())
    seen = DATA / "meta.json"
    meta = json.loads(seen.read_text()) if seen.exists() else {}
    for c in sorted({*P, *(p["ordinary"] for p in P.values())}):
        out = DATA / f"{c}.csv.gz"
        if out.exists() and c in meta:
            continue
        d = get(f"s/{c}_history.json")
        at = [d["columns"].index(f) for f in FIELDS]
        rows = [[r[k] for k in at] for r in d["rows"] if str(r[0]) <= CUT]
        with gzip.open(out, "wt", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(FIELDS)
            w.writerows(rows)
        meta[c] = dict(rows=len(rows), later_rows_not_kept=len(d["rows"]) - len(rows), first=str(rows[0][0]) if rows else None, last=str(rows[-1][0]) if rows else None, snapshot=d.get("snapshot_id"),
                       breaks=[b for b in d.get("breaks", []) if str(b.get("date")) <= CUT], real_moves=[b for b in d.get("big_moves_not_breaks", []) if str(b.get("date")) <= CUT])
        seen.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        time.sleep(2)
    print(len(P), "pairs,", len(meta), "lines;", sum(m["rows"] for m in meta.values()), "rows kept; first dates", sorted({m["first"] for m in meta.values()})[:3], "last dates", sorted({m["last"] for m in meta.values()})[-3:])


if __name__ == "__main__":
    {"fetch": fetch}[sys.argv[1]]()
