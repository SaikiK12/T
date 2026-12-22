"""Bookkeeping for the R702 c_zerofee_hedge_v1 live recording (data/c_live): the usable recorded hours under the
PREREG's coverage rule, and the provenance manifest docs/provenance/c_live.json.

The PREREG (`experiments/c_zerofee_hedge_v1/PREREG.md`, "Data" and "Splits and cost") counts recorded time as the
seconds in which every needed stream is connected, taken from the recorder's own logs:
- `data/c_live/sessions.csv` has one row per websocket session, written when the session ends;
- `data/c_live/chunks.csv` has a start row and an end row per recorder process.

A chunk whose process was killed has a start row and no end row, and none of its sessions were logged, so none of its
time is usable. Its files are listed in the manifest with status "no_session", so the frozen runner
(`scripts/c_run_zerofee.py`, which reads only status ok) never opens them.

Needed streams: the 12 decided cells read Binance USD-M bookTicker (the hedge price and the basis reference) and the
maker venue's book and trades (Lighter order_book/ticker/trade, MEXC depth.full/deal). Hyperliquid and Binance
aggTrade feed only the secondary lead-lag curve. "usable" is the intersection of the three needed streams' sessions;
the per-venue pairs are reported beside it.

No market statistic is computed here: only timestamps from the two CSV logs, file sizes and hashes.

usage: python scripts/c_live_manifest.py coverage
       python scripts/c_live_manifest.py write      # docs/provenance/c_live.json, after the recording ends
"""
import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIVE = ROOT / "data" / "c_live"
PROV = ROOT / "docs" / "provenance" / "c_live.json"
NEEDED = {"lighter": ["binance/bookTicker", "lighter/book_ticker_trade"],
          "mexc": ["binance/bookTicker", "mexc/depth_deal"]}
ALL_NEEDED = sorted({s for v in NEEDED.values() for s in v})
MIN_HOURS, HARD_STOP_HOURS = 4.0, 6.0  # PREREG "Data": target >= 4 recorded hours, hard stop at 6 h of chunk time


def ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def utc(x):
    return datetime.fromtimestamp(x, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def union(intervals):
    """Merge half-open [a, b) intervals into a sorted disjoint list."""
    out = []
    for a, b in sorted(intervals):
        if b <= a:
            continue
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def intersect(x, y):
    """Intersection of two sorted disjoint interval lists."""
    out, i, j = [], 0, 0
    while i < len(x) and j < len(y):
        a, b = max(x[i][0], y[j][0]), min(x[i][1], y[j][1])
        if a < b:
            out.append((a, b))
        if x[i][1] < y[j][1]:
            i += 1
        else:
            j += 1
    return out


def length(iv):
    return sum(b - a for a, b in iv)


def sessions(live=LIVE):
    """{venue/stream: sorted disjoint [start, end) intervals} from sessions.csv."""
    by = {}
    with open(Path(live) / "sessions.csv", newline="") as f:
        for r in csv.DictReader(f):
            by.setdefault(f"{r['venue']}/{r['stream']}", []).append((ts(r["start_utc"]), ts(r["end_utc"])))
    return {k: union(v) for k, v in by.items()}


def chunks(live=LIVE):
    """Recorder processes from chunks.csv, in order. The chunks are consecutive foreground processes, so a start row
    is complete only when the next row is the end row of the same pid; otherwise the process was killed (orphan)."""
    with open(Path(live) / "chunks.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for i, r in enumerate(rows):
        if r["event"] != "start":
            continue
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        done = nxt is not None and nxt["event"] == "end" and nxt["pid"] == r["pid"]
        out.append({"pid": r["pid"], "start_utc": r["utc"], "start_ns": int(r["unix_ns"]),
                    "end_utc": nxt["utc"] if done else None, "end_ns": int(nxt["unix_ns"]) if done else None,
                    "seconds": round((int(nxt["unix_ns"]) - int(r["unix_ns"])) / 1e9, 1) if done else None,
                    "complete": done})
    return out


def coverage(live=LIVE):
    sess = sessions(live)
    per_venue = {}
    for v, need in NEEDED.items():
        iv = sess.get(need[0], [])
        for s in need[1:]:
            iv = intersect(iv, sess.get(s, []))
        per_venue[v] = iv
    usable = sess.get(ALL_NEEDED[0], [])
    for s in ALL_NEEDED[1:]:
        usable = intersect(usable, sess.get(s, []))
    ch = chunks(live)
    chunk_s = sum(c["seconds"] for c in ch if c["complete"])
    total = length(usable)
    # the 50% split point in usable seconds, in time order (PREREG "Splits and cost")
    half, acc, split = total / 2, 0.0, None
    for a, b in usable:
        if acc + (b - a) >= half:
            split = a + (half - acc)
            break
        acc += b - a
    return {
        "usable_seconds": total, "usable_hours": round(total / 3600, 4),
        "usable_intervals": len(usable), "needed_streams": ALL_NEEDED,
        "per_venue_hours": {v: round(length(iv) / 3600, 4) for v, iv in per_venue.items()},
        "per_stream_hours": {k: round(length(v) / 3600, 4) for k, v in sorted(sess.items())},
        "chunks_complete": sum(c["complete"] for c in ch), "chunk_seconds_complete": round(chunk_s, 1),
        "orphan_chunks": [{"pid": c["pid"], "start_utc": c["start_utc"]} for c in ch if not c["complete"]],
        "min_hours": MIN_HOURS, "hard_stop_hours": HARD_STOP_HOURS,
        "need_more_seconds_for_min": max(0.0, MIN_HOURS * 3600 - total),
        "split_utc_50pct": utc(split) if split is not None else None,
        "first_utc": utc(usable[0][0]) if usable else None, "last_utc": utc(usable[-1][1]) if usable else None,
    }


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def file_status(rel, ch):
    """ok when the file's (date, hour, pid) belongs to a complete chunk; no_session for a killed chunk's file."""
    p = Path(rel)
    if p.suffix != ".gz":
        return "ok"  # chunks.csv, sessions.csv: the recorder's logs
    hh, pid = p.name.split(".")[0].split("-")
    h0 = ts(f"{p.parent.name}T{hh}:00:00Z")
    hit = [c for c in ch if c["pid"] == pid and c["start_ns"] / 1e9 < h0 + 3600
           and (c["end_ns"] is None or c["end_ns"] / 1e9 >= h0)]
    if any(c["complete"] for c in hit):
        return "ok"
    return "no_session" if hit else "unknown"


def write(live=LIVE, prov=PROV):
    live = Path(live)
    root = live.parent.parent
    ch = chunks(live)
    files = {}
    for p in sorted(live.rglob("*")):
        if p.is_file():
            rel = str(p.relative_to(root))
            files[rel] = {"bytes": p.stat().st_size, "sha256": sha256(p), "status": file_status(rel, ch)}
    cov = coverage(live)
    combined = hashlib.sha256("".join(f"{k} {v['sha256']}\n" for k, v in sorted(files.items())).encode()).hexdigest()
    done = [c for c in ch if c["complete"]]
    doc = {
        "folder": "data/c_live", "dataset": "c_live",
        "source": ("public websockets via scripts/c_record_live.py: Binance USD-M bookTicker + aggTrade, MEXC "
                   "depth.full (20 levels) + deal, Lighter order_book + ticker + trade, Hyperliquid l2Book + bbo + "
                   "trades; raw messages with local receive ns r and venue event ms e"),
        "script": ("scripts/c_record_live.py (experiments/c_zerofee_hedge_v1/recording.json chunk_command; wave-2 "
                   "chunks 13+ under timeout <= 900 s)"),
        "lane": "R702 c_zerofee_hedge_v1", "plan": "experiments/c_zerofee_hedge_v1/recording.json",
        "log": "experiments/c_zerofee_hedge_v1/recording_log.jsonl",
        "recorded_utc": f"{done[0]['start_utc']}..{done[-1]['end_utc']}" if done else None,
        "chunks": ch, "coverage": cov,
        "status_rule": ("ok: a file of a complete chunk (start and end rows in chunks.csv, sessions in sessions.csv), "
                        "or one of the two CSV logs; no_session: a file of a killed chunk (start row only, no "
                        "session rows), not usable under the PREREG coverage rule and never read by the runner"),
        "files": files, "n_files": len(files),
        "n_ok": sum(v["status"] == "ok" for v in files.values()),
        "bytes_total": sum(v["bytes"] for v in files.values()),
        "combined_sha256": combined,
        "written_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    Path(prov).write_text(json.dumps(doc, indent=1) + "\n")
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("coverage", "write"))
    a = ap.parse_args(argv)
    if a.cmd == "coverage":
        print(json.dumps(coverage(), indent=1))
        return 0
    doc = write()
    keys = ("recorded_utc", "n_files", "n_ok", "bytes_total", "combined_sha256")
    print(json.dumps({**{k: doc[k] for k in keys}, "usable_hours": doc["coverage"]["usable_hours"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
