"""Hyperliquid leaderboard captures for the REVERSE-2 track (REV2-DATA, 2026-12-23; data/rev_hl_20261223).

A capture is the JSON body of https://stats-data.hyperliquid.xyz/Mainnet/leaderboard as archived by the Wayback
Machine: {"leaderboardRows": [{"ethAddress", "accountValue", "displayName", "prize",
"windowPerformances": [[window, {"pnl", "roi", "vlm"}], ...]}, ...]}. The windows are day, week, month and allTime;
the 2025-01-26 capture also carries perpDay, perpWeek, perpMonth and perpAllTime. Values are decimal strings in USD.

Window PnL between two captures a < b is the change in cumulative perp pnl, P_b - P_a, for an address present in
both. It is missing (NaN), never zero, when the address is absent from either capture: absence from the leaderboard
is not a zero PnL. The window's volume is the change in cumulative perp vlm on the same rule.

Cumulative basis (pnl_cum, vlm_cum): perpAllTime where the capture carries it (2025-01-26), else allTime. In the
2025-01-26 capture allTime includes spot; from 2025-02-27 on allTime equals the earlier perpAllTime (REV2-DATA,
formation_structure.json "alltime_meaning_first_pair"), so the perp fields are the comparable ones.
"""
from datetime import datetime, timezone

import numpy as np
import pandas as pd

WINDOWS = ("day", "week", "month", "allTime", "perpDay", "perpWeek", "perpMonth", "perpAllTime")
FIELDS = ("pnl", "roi", "vlm")
DAY_S = 86400


def ts_utc(ts):
    """Wayback timestamp 'YYYYmmddHHMMSS' -> aware UTC datetime."""
    return datetime.strptime(ts, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)


def ts_epoch(ts):
    return int(ts_utc(ts).timestamp())


def capture_rows(obj):
    """One capture's rows as a DataFrame: address (lower case), account_value, display_name, prize and
    <window>_<field> for every window present (NaN where a row lacks it)."""
    rows = obj["leaderboardRows"]
    cols = {"address": [], "account_value": [], "display_name": [], "prize": []}
    perf = {f"{w}_{f}": [] for w in WINDOWS for f in FIELDS}
    for r in rows:
        cols["address"].append(str(r["ethAddress"]).lower())
        cols["account_value"].append(float(r["accountValue"]))
        cols["display_name"].append(r.get("displayName"))
        cols["prize"].append(float(r.get("prize") or 0))
        wp = dict(r.get("windowPerformances") or [])
        for w in WINDOWS:
            d = wp.get(w)
            for f in FIELDS:
                v = None if d is None else d.get(f)
                perf[f"{w}_{f}"].append(np.nan if v is None else float(v))
    df = pd.DataFrame({**cols, **perf})
    present = [c for c in perf if df[c].notna().any()]
    df = df[list(cols) + present].copy()
    for f, out in (("pnl", "pnl_cum"), ("vlm", "vlm_cum")):
        perp = f"perpAllTime_{f}"
        df[out] = df[perp].fillna(df[f"allTime_{f}"]) if perp in df else df[f"allTime_{f}"]
    return df


def nodes(timestamps, gap_s=DAY_S):
    """Window nodes: captures less than gap_s apart (chained) form one cluster, and the cluster's last capture is
    its node. The other captures of a cluster are duplicates kept for integrity checks."""
    ts = sorted(timestamps)
    out = []
    for i, t in enumerate(ts):
        nxt = ts[i + 1] if i + 1 < len(ts) else None
        if nxt is None or ts_epoch(nxt) - ts_epoch(t) >= gap_s:
            out.append(t)
    return out


def midpoint_capture(timestamps):
    """The capture nearest the midpoint of [first, last] (the earlier one on a tie)."""
    ts = sorted(timestamps)
    mid = (ts_epoch(ts[0]) + ts_epoch(ts[-1])) / 2
    return min(ts, key=lambda t: (abs(ts_epoch(t) - mid), t))


def window_pnl(p_a, p_b):
    """P_b - P_a, NaN where either side is missing."""
    return pd.Series(p_b, dtype="float64") - pd.Series(p_a, dtype="float64")


def subperiods(long, node_ts):
    """Per address and consecutive node pair (a, b): pnl = pnl_cum_b - pnl_cum_a, vlm = vlm_cum_b - vlm_cum_a,
    account values at both ends and presence flags. `long` has address, ts, account_value, pnl_cum and vlm_cum.
    Addresses are those present at a or b."""
    keep = long[long.ts.isin(node_ts)].set_index(["ts", "address"])[["account_value", "pnl_cum", "vlm_cum"]]
    parts = []
    for k, (a, b) in enumerate(zip(node_ts[:-1], node_ts[1:]), start=1):
        xa = keep.loc[a] if a in keep.index.get_level_values(0) else keep.iloc[:0]
        xb = keep.loc[b] if b in keep.index.get_level_values(0) else keep.iloc[:0]
        j = xa.join(xb, how="outer", lsuffix="_a", rsuffix="_b")
        part = pd.DataFrame({
            "address": j.index.values, "k": k, "ts_a": a, "ts_b": b,
            "days": (ts_epoch(b) - ts_epoch(a)) / DAY_S,
            "present_a": j.pnl_cum_a.notna().values, "present_b": j.pnl_cum_b.notna().values,
            "v_a": j.account_value_a.values, "v_b": j.account_value_b.values,
            "pnl": window_pnl(j.pnl_cum_a.values, j.pnl_cum_b.values).values,
            "vlm": window_pnl(j.vlm_cum_a.values, j.vlm_cum_b.values).values})
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def window_table(long, start_ts, end_ts, node_ts):
    """Per address over one window [start_ts, end_ts]: values at both ends, window pnl and volume (NaN unless present
    at both ends), the number of window nodes where present, and the first and last node seen."""
    ix = long[long.ts.isin(node_ts)]
    s = ix[ix.ts == start_ts].set_index("address")
    e = ix[ix.ts == end_ts].set_index("address")
    seen = ix.groupby("address").ts.agg(["count", "min", "max"])
    out = pd.DataFrame(index=seen.index)
    out["present_start"] = out.index.isin(s.index)
    out["present_end"] = out.index.isin(e.index)
    out["v_start"] = s.account_value.reindex(out.index)
    out["v_end"] = e.account_value.reindex(out.index)
    out["pnl_cum_start"] = s.pnl_cum.reindex(out.index)
    out["pnl_cum_end"] = e.pnl_cum.reindex(out.index)
    out["vlm_cum_start"] = s.vlm_cum.reindex(out.index)
    out["vlm_cum_end"] = e.vlm_cum.reindex(out.index)
    out["window_pnl"] = (out.pnl_cum_end - out.pnl_cum_start).values
    out["window_vlm"] = (out.vlm_cum_end - out.vlm_cum_start).values
    out["nodes_present"] = seen["count"]
    out["nodes_total"] = len(node_ts)
    out["first_node"] = seen["min"]
    out["last_node"] = seen["max"]
    return out.reset_index()
