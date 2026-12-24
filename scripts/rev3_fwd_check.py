"""R933 x_revdyn_v1: forward GMX frame check before the one-shot read (REV3-FIX, 2026-12-24; review finding 5).

Why. The frozen `scripts/rev3_fwd.py read` claims its one-shot marker (results/.fwd_read_started) before it parses
the GMX frames that `rev3_fwd.py fetch` saved, and `fetch` keeps any HTTP 200 body without "errors" in its first 200
bytes. Empty periodAccountStats lists would make the read raise KeyError 'from' after the marker (the lane's only
read used up with no result); missing or thin weeks would leave the trader-informed detector in CASH and give NULL
or REVERSAL instead of DATA_GAP. This check runs before the read and reads nothing but the frames' account lists.

Rule. Every one of the 39 weekly forward windows must hold a readable periodAccountStats list with at least
MIN_SHARE (0.5) x the median number of accounts per evaluation week of the held panel
(data/rev3_gmx_20261224/panel/weekly_accounts.parquet, weeks 113-164: 2,996 accounts, so 1,498), and the end-state
window (2027-06-30, start fields only) a non-empty one. It computes no pnl, price or statistic of the forward window
and writes nothing.

Where it runs. `scripts/kiro_forward_reads.py` calls problems() in its preflight before R933's read step: on a
failure the wrapper exits 3 (PREFLIGHT) and the read stays available. By hand on the lab host:
  .venv/bin/python scripts/rev3_fwd.py fetch && .venv/bin/python scripts/rev3_fwd_check.py \
    && .venv/bin/python scripts/rev3_fwd.py read
If the gap cannot be closed (the indexer is gone and the raw Arbitrum-log fallback, not yet written, cannot reproduce
the evaluation frames within 1%), the lane reports DATA_GAP (PREREG Stop rules: never PASS) in its FINDINGS.
The command refuses to run before 2027-06-30T01:00Z, as fetch and read do (the forward series are reserved).
"""
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import revdyn as rd  # noqa: E402  (frozen: forward grid, clock guard; imported read-only)

FWD = ROOT / "data" / "rev3_fwd_20270630"
HELD = ROOT / "data" / "rev3_gmx_20261224"
EVAL_WEEKS = (113, 164)                   # lab/revclimb.SEGMENTS["evaluation"]
MIN_SHARE = 0.5
PREFLIGHT_EXIT = 3


def windows():
    """(from, to) of the 39 weekly forward windows and of the end-state window, as rev3_fwd.fetch requests them."""
    return rd.forward_weeks() + [(rd.FWD_END_S, rd.FWD_END_S + 86400)]


def frame_accounts(path):
    """(distinct account ids in the saved periodAccountStats list, None) or (None, reason)."""
    p = Path(path)
    if not p.exists():
        return None, "missing"
    try:
        d = json.loads(gzip.decompress(p.read_bytes()))
    except (OSError, EOFError, ValueError) as e:
        return None, f"unreadable ({type(e).__name__})"
    if not isinstance(d, dict) or d.get("errors"):
        return None, "error response"
    rows = (d.get("data") or {}).get("periodAccountStats") if isinstance(d.get("data"), dict) else None
    if not isinstance(rows, list):
        return None, "no periodAccountStats list"
    return len({r.get("id") for r in rows if isinstance(r, dict) and r.get("id")}), None


def eval_median(held=HELD):
    """Median number of accounts per evaluation week of the held panel (rows with week 113..164 only)."""
    import pyarrow.parquet as pq
    t = pq.read_table(Path(held) / "panel" / "weekly_accounts.parquet", columns=["week", "account"],
                      filters=[("week", ">=", EVAL_WEEKS[0]), ("week", "<=", EVAL_WEEKS[1])]).to_pandas()
    n = t.groupby("week").account.nunique()
    if len(n) != EVAL_WEEKS[1] - EVAL_WEEKS[0] + 1:
        raise ValueError(f"held panel has {len(n)} evaluation weeks, expected {EVAL_WEEKS[1] - EVAL_WEEKS[0] + 1}")
    return float(n.median())


def problems(fwd=FWD, held=HELD, median=None, share=MIN_SHARE):
    """([reasons the read must not start], {window key: account count or None}); no reason means the frames pass."""
    if median is None:
        try:
            median = eval_median(held)
        except (OSError, ValueError) as e:
            return [f"held panel {Path(held).name}/panel/weekly_accounts.parquet unusable ({e})"], {}
    need = share * median
    bad, counts = [], {}
    ws = windows()
    for k, (f, t) in enumerate(ws):
        key = f"frame_{f}_{t}"
        n, why = frame_accounts(Path(fwd) / "gmx" / f"{key}.json.gz")
        counts[key] = n
        end = k == len(ws) - 1
        if why:
            bad.append(f"{key}: {why}")
        elif n == 0:
            bad.append(f"{key}: empty periodAccountStats list")
        elif not end and n < need:
            bad.append(f"{key}: {n} accounts < {need:.0f} ({share} x the evaluation weekly median {median:.0f})")
    return bad, counts


def main(now_s=None):
    import time
    try:
        rd.refuse_before(time.time() if now_s is None else now_s)
    except rd.TooEarly as e:
        print(str(e), file=sys.stderr)
        return 1
    bad, counts = problems()
    weekly = [v for v in list(counts.values())[:-1] if v is not None]
    print(json.dumps({"windows": len(counts), "weekly_accounts_min": min(weekly) if weekly else None,
                      "problems": len(bad)}))
    for b in bad:
        print(f"PREFLIGHT R933 frames: {b}", file=sys.stderr)
    if bad:
        print("R933 read not started: no marker written, the read stays available (persistent gap: DATA_GAP)",
              file=sys.stderr)
        return PREFLIGHT_EXIT
    return 0


if __name__ == "__main__":
    sys.exit(main())
