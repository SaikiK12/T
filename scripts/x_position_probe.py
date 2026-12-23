"""x_position_v1 (R926) T3 feasibility probe: does Kraken's analytics endpoint keep long-short-info history, so that
positioning for 2026-12-24..2027-06-29 can be fetched at the read (2027-06-30) instead of recorded now?

Four public GETs (no key, no order), each with `to` before 2026-10-01 at request time, raw bodies stored with sha256:
- old daily window (2023-05..06, about 3.5 years back): is deep daily history served?
- daily 2026-09-01..09-28 on PF_SOLUSD and PF_XBTUSD: are served values the same as R862's stored panel (fetched
  2026-12-22)? A revision would make a read-time fetch differ from what a recorder would have stored;
- hourly 2025-06-01..06-02 (before R862's hourly start 2025-12-01): is old hourly history served?
Writes experiments/x_position_v1/probe/{probe.json, raw/*.json}. Computes nothing that links positioning to funding.

usage: python scripts/x_position_probe.py
"""
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_kraken_analytics as fk  # noqa: E402

OUT = ROOT / "experiments" / "x_position_v1" / "probe"
STORED = ROOT / "data" / "kraken_analytics_20261222"
CUT_S = fk.CUT_S
s_ = lambda x: int(datetime.fromisoformat(x).replace(tzinfo=timezone.utc).timestamp())
REQ = [("old_daily", "PF_XBTUSD", 86400, s_("2023-05-01"), s_("2023-06-30")),
       ("recent_daily_sol", "PF_SOLUSD", 86400, s_("2026-09-01"), s_("2026-09-28")),
       ("recent_daily_btc", "PF_XBTUSD", 86400, s_("2026-09-01"), s_("2026-09-28")),
       ("old_hourly", "PF_XBTUSD", 3600, s_("2025-06-01"), s_("2025-06-02"))]


def stored_values(sym, interval, lo, hi):
    sub = "daily" if interval == 86400 else "hourly"
    d = json.loads((STORED / sub / "long-short-info" / f"{sym}.json").read_text())
    out = {}
    for i, ts in enumerate(d["timestamp"]):
        if lo <= ts <= hi and ts + interval <= CUT_S:
            out[ts] = (d["data"]["longCount"][i], d["data"]["shortCount"][i])
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "raw").mkdir(exist_ok=True)
    log = []
    for name, sym, iv, lo, hi in REQ:
        assert hi < CUT_S, "every request ends before 2026-10-01"
        url = fk.URL.format(sym=sym, typ="long-short-info", since=lo, iv=iv, to=hi)
        t = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        raw = fk.fetch(url)
        rec = {"name": name, "url": url, "fetched_utc": t, "http": 200 if raw is not None else 404}
        if raw is not None:
            rec["sha256"] = hashlib.sha256(raw).hexdigest()
            rec["bytes"] = len(raw)
            (OUT / "raw" / f"{name}.json").write_bytes(raw)
            res = (json.loads(raw).get("result") or {})
            ts = [x for x in (res.get("timestamp") or []) if x + iv <= CUT_S]
            rec["buckets"] = len(ts)
            rec["first"] = datetime.fromtimestamp(min(ts), timezone.utc).isoformat() if ts else None
            rec["last"] = datetime.fromtimestamp(max(ts), timezone.utc).isoformat() if ts else None
            data = res.get("data") or {}
            served = {x: (data["longCount"][i], data["shortCount"][i]) for i, x in enumerate(res.get("timestamp") or [])
                      if x + iv <= CUT_S} if ts else {}
            try:
                st = stored_values(sym, iv, lo, hi)
            except FileNotFoundError:
                st = {}
            common = sorted(set(st) & set(served))
            rec["stored_buckets_in_window"] = len(st)
            rec["common_with_r862"] = len(common)
            rec["identical_with_r862"] = int(sum(st[k] == tuple(served[k]) for k in common))
        log.append(rec)
        time.sleep(0.6)
    (OUT / "probe.json").write_text(json.dumps(log, indent=1) + "\n")
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
