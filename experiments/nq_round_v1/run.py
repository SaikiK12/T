"""R562 nq_round_v1 (PREREG.md beside this file): do round NQ levels (multiples of 50 points) reverse a touch and
carry a break more than arbitrary levels, on the 10 NQ tbbo weeks the lab holds, measured as first passages?

Osler's mechanism (FRBNY SR150): take-profit orders cluster at round numbers (reversals there), stop-loss orders
just beyond them (runs after a cross). Every rule below runs identically on the round grid (offset 0) and on control
grids whose barriers never contain a round level: the half-step grid (offset 25, the lab's R249/M230 control) for
every cell, and offsets 12, 13, 37, 38 for the 10-point cells. The test is round against control, and round net of
cost.

usage: python experiments/nq_round_v1/run.py [--count-only] [--weeks N]
  --count-only  fresh touches and events per grid and cell (no prices after a touch are read); refuses after the freeze
  --weeks N     the first N weeks only (development; refuses after the freeze)
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sst

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRE = HERE / "PREREG.md"
OUT = HERE / "results"
DATA = ROOT / "data" / "databento" / "nq_tbbo"
STEP = 50.0
GRIDS = {"round": 0.0, "half": 25.0, "p12": 12.0, "p13": 13.0, "p37": 37.0, "p38": 38.0}
D_AWAY = 20.0          # a touch is fresh when price printed at least this far from L since the last touch of L
LAT_NS = 10**9         # entry: the quote before the first trade at or after touch + 1 s
H_NS = 60 * 60 * 10**9  # time cap: exit at the touch of the first trade at or after entry + 60 minutes
MAX_GAP_NS = 300 * 10**9  # a hold spanning a trade gap above 5 minutes (a halt) is flagged, never dropped
BREAK_C = 5.0          # cross leg: a print this far beyond L after a fresh touch, within BREAK_WIN_NS
BREAK_WIN_NS = 30 * 60 * 10**9
ABS_W_NS = 10 * 10**9  # absorption leg: window after the touch (R558's W)
ABS_BEYOND = 1.0       # the level held: no print more than this many points beyond L in the window
ABS_PCT = 50           # absorbed volume at L >= this percentile of the week's round-grid candidates
# cells: name -> (leg, s, T). Fade and absorb barriers: stop L + dirn*s, target L - dirn*T. Cross: entered at
# L + dirn*BREAK_C, stop at L - dirn*2 (7 points behind), target L + dirn*22 (17 ahead).
CELLS = {"fade_20_20": ("fade", 20.0, 20.0), "fade_10_10": ("fade", 10.0, 10.0), "fade_5_20": ("fade", 5.0, 20.0),
         "cross_7_17": ("cross", 7.0, 17.0), "absorb_10_10": ("absorb", 10.0, 10.0)}
# control grids per cell: every barrier of a control event stays strictly between two round levels
CONTROL = {"fade_20_20": ("half",), "fade_5_20": ("half",), "cross_7_17": ("half",),
           "fade_10_10": ("half", "p12", "p13", "p37", "p38"), "absorb_10_10": ("half", "p12", "p13", "p37", "p38")}
PRIMARY = "fade_20_20"
SECONDARY = ("fade_10_10", "fade_5_20", "cross_7_17", "absorb_10_10")
# MNQ fees, round trip in index points (IBKR, read 2026-12-15 for R558): 2 x (0.25 + 0.353) / $2 per point
FEE_PTS = 2 * (0.25 + 0.353) / 2.0
COST_X = (1, 2, 3)
BAR_NET_BP, T_NET, T_DIFF = 0.3, 2.24, 1.96


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def weeks():
    return sorted(DATA.glob("GLBX.MDP3_NQ.v.0_tbbo_*.csv.zst"))


def frozen():
    side = HERE / "PREREG.sha256"
    return side.exists()


def check_frozen():
    side = (HERE / "PREREG.sha256").read_text().split()[0]
    if sha(PRE) != side:
        raise SystemExit("PREREG changed after the freeze")
    pins = re.findall(r"^\| (\S+) \| ([0-9a-f]{64}) \|$", PRE.read_text(), flags=re.M)
    assert len(pins) == 11, f"expected 11 pins, got {len(pins)}"
    for path, h in pins:
        if sha(ROOT / path) != h:
            raise SystemExit(f"input changed: {path}")
    print("PREREG and 11 pins verified", flush=True)


def load(path):
    d = pd.read_csv(path, compression="zstd", usecols=["ts_event", "instrument_id", "side", "price", "size",
                                                        "bid_px_00", "ask_px_00"])
    d = d[d.side.isin(["A", "B"])]
    d = d.assign(ns=pd.to_datetime(d.ts_event, utc=True).astype("int64")).sort_values("ns", kind="stable")
    return d.drop(columns="ts_event").reset_index(drop=True)


# ------------------------------------------------------------------ events (features only)

def fresh_touches(px, inst, off):
    """Fresh touches of every level L = STEP*k + off: the first print at L, or the first print past L (a cross between
    consecutive prints of one instrument), after some print at least D_AWAY from L since the previous touch of L (the
    first touch of a level needs such a print before it). Returns rows (i, L, dirn): i the touch print, dirn +1 when
    the price came from below L, -1 from above."""
    out = []
    lo, hi = np.floor((px.min() - off) / STEP), np.ceil((px.max() - off) / STEP)
    same = np.r_[False, inst[1:] == inst[:-1]]
    for k in np.arange(lo, hi + 1):
        L = k * STEP + off
        dist = px - L
        at = np.flatnonzero(dist == 0)
        cross = np.flatnonzero((np.sign(dist[1:]) * np.sign(dist[:-1]) < 0) & same[1:]) + 1
        hits = np.unique(np.r_[at, cross])
        if not len(hits):
            continue
        cf = np.cumsum(np.abs(dist) >= D_AWAY)
        prev = None
        for h in hits:
            if h == 0:
                prev = h
                continue
            # a far print strictly before the touch print: after the previous touch, or anywhere before the first
            fresh = (cf[h - 1] > 0) if prev is None else (cf[h - 1] - cf[prev] > 0)
            prev = h
            if not fresh or not same[h]:
                continue
            p0 = px[h - 1]
            if p0 == L:
                continue
            out.append((h, L, 1 if p0 < L else -1))
    return out


def break_events(px, ns, touches):
    """Cross events. For each fresh touch: the first print at or beyond L + dirn*BREAK_C within BREAK_WIN_NS, before
    any print at L - dirn*D_AWAY (the touch reversed first). Returns rows (j, L, dirn)."""
    out = []
    for i, L, dirn in touches:
        end = np.searchsorted(ns, ns[i] + BREAK_WIN_NS)
        seg = dirn * (px[i:end] - L)
        brk = np.flatnonzero(seg >= BREAK_C)
        back = np.flatnonzero(seg <= -D_AWAY)
        if len(brk) and (not len(back) or brk[0] < back[0]):
            out.append((i + brk[0], L, dirn))
    return out


def absorb_stats(d, touches):
    """For each fresh touch: aggressive volume printed at L toward L in ABS_W_NS after the touch (buyers 'B' on a
    rising approach, sellers 'A' on a falling one), and whether any print went ABS_BEYOND points or more beyond L in
    the approach direction (one-sided: a pull-back away from L does not count)."""
    px, ns, side, size = d.price.values, d.ns.values, d.side.values, d["size"].values
    rows = []
    for i, L, dirn in touches:
        end = np.searchsorted(ns, ns[i] + ABS_W_NS)
        seg = slice(i, end)
        agg = "B" if dirn == 1 else "A"
        vol = size[seg][(px[seg] == L) & (side[seg] == agg)].sum()
        beyond = bool((dirn * (px[seg] - L) >= ABS_BEYOND).any())
        rows.append((i, L, dirn, end, int(vol), beyond))
    return rows


# ------------------------------------------------------------------ trades (returns)

def first_passage(d, entry_i, L, dirn_trade, stop, target):
    """A trade in direction dirn_trade (+1 long, -1 short) entered at the quote of row entry_i (a long buys the ask,
    a short sells the bid). It exits at the other side of the touch on the first later row where that quote reaches
    the stop or the target (prices, not distances), or at the first row at or after entry + H_NS. Returns
    (ok, exit_kind, entry_px, exit_px, mid_in, gap) with exit_kind 'T', 'S' or 'H'; gap is True when the hold spans a
    trade gap above MAX_GAP_NS (a halt). Such a trade is kept, filled at the first quote after the gap that meets a
    barrier: selecting trades on their path after entry would be a look-ahead (critic R562 item 2)."""
    ns, bid, ask, inst = d.ns.values, d.bid_px_00.values, d.ask_px_00.values, d.instrument_id.values
    e = entry_i
    px_in = ask[e] if dirn_trade == 1 else bid[e]
    mid_in = (bid[e] + ask[e]) / 2
    end = np.searchsorted(ns, ns[e] + H_NS)          # the time-cap row; len(ns) when the data ends first
    if not np.isfinite(px_in):
        return False, "", np.nan, np.nan, mid_in, False
    q = bid[e + 1:end + 1] if dirn_trade == 1 else ask[e + 1:end + 1]
    if dirn_trade == 1:
        hit_s, hit_t = q <= stop, q >= target
    else:
        hit_s, hit_t = q >= stop, q <= target
    hit = hit_s | hit_t
    if hit.any() and (e + 1 + int(np.argmax(hit))) < min(end, len(ns)) + (end < len(ns)):
        j = int(np.argmax(hit))
        kind = "S" if hit_s[j] else "T"      # a row that meets both (a jump through) counts as the stop
        x = e + 1 + j
    elif end >= len(ns):
        return False, "", px_in, np.nan, mid_in, False   # neither barrier before the data ends: no time-cap row
    else:
        kind, x = "H", end
    gaps = np.diff(ns[e:x + 1])
    gap = bool(len(gaps) and gaps.max() > MAX_GAP_NS)
    if inst[x] != inst[e] or not np.isfinite(q[x - e - 1]):
        return False, kind, px_in, np.nan, mid_in, gap
    px_out = bid[x] if dirn_trade == 1 else ask[x]
    return True, kind, px_in, px_out, mid_in, gap


def entry_row(ns, t_ns):
    return int(np.searchsorted(ns, t_ns))


def trades_for_week(d, wk, count_only=False):
    px, ns, inst = d.price.values, d.ns.values, d.instrument_id.values
    ev, counts = [], {}
    for g, off in GRIDS.items():
        tch = fresh_touches(px, inst, off)
        brk = break_events(px, ns, tch)
        ab = absorb_stats(d, tch)
        counts[(g, "touches")] = len(tch)
        counts[(g, "breaks")] = len(brk)
        specs = []
        for i, L, dirn in tch:
            for c in ("fade_20_20", "fade_10_10", "fade_5_20"):
                specs.append((c, i, ns[i] + LAT_NS, L, dirn, {}))
        for j, L, dirn in brk:
            specs.append(("cross_7_17", j, ns[j] + LAT_NS, L, dirn, {}))
        for i, L, dirn, end, vol, beyond in ab:
            if not beyond:
                specs.append(("absorb_10_10", i, ns[i] + ABS_W_NS + LAT_NS, L, dirn, {"vol": vol}))
        counts[(g, "absorb_candidates")] = sum(1 for x in ab if not x[5])
        counts[(g, "entry_after_data")] = 0
        for c, i, t_in, L, dirn, extra in specs:
            e = entry_row(ns, t_in)
            if e >= len(ns) - 1:
                counts[(g, "entry_after_data")] += 1        # no row left to exit on: counted, not traded
                continue
            leg, s, T = CELLS[c]
            if leg == "cross":
                tr = dirn                                   # follow the cross
                stop, target = L - dirn * (s - BREAK_C), L + dirn * (BREAK_C + T)
            else:
                tr = -dirn                                  # fade the approach
                stop, target = L + dirn * s, L - dirn * T
            row = {"week": wk, "grid": g, "cell": c, "touch_ns": int(ns[i]), "L": L, "dirn": dirn, "trade_dir": tr,
                   "vol": extra.get("vol", np.nan)}
            if not count_only:
                ok, kind, p_in, p_out, mid_in, gap = first_passage(d, e, L, tr, stop, target)
                row |= {"ok": ok, "kind": kind, "px_in": p_in, "px_out": p_out, "mid_in": mid_in,
                        "entry_ns": int(ns[e]), "gap": gap,
                        "spread_in": d.ask_px_00.values[e] - d.bid_px_00.values[e]}
            ev.append(row)
    return ev, counts


def absorb_filter(ev):
    """Keep absorption candidates whose absorbed volume is at least the week's ABS_PCT percentile of the round
    grid's candidates (a look-ahead in the threshold only, as in R558; disclosed). The same threshold applies to the
    placebo grids of that week."""
    a = ev[ev.cell == "absorb_10_10"]
    thr = a[a.grid == "round"].groupby("week").vol.quantile(ABS_PCT / 100)
    keep = a.vol >= a.week.map(thr)
    return pd.concat([ev[ev.cell != "absorb_10_10"], a[keep]], ignore_index=True)


# ------------------------------------------------------------------ statistics and decision

def day_t(x, day):
    """Mean, day-clustered SE and t of x."""
    x, day = np.asarray(x, float), np.asarray(day)
    n = len(x)
    if n < 2:
        return (x.mean() if n else np.nan), np.nan, np.nan
    m = x.mean()
    e = pd.Series(x - m).groupby(day).sum()
    se = float(np.sqrt((e ** 2).sum()) / n)
    return m, se, (m / se if se > 0 else np.nan)


def diff_t(r, p):
    """Round minus placebo, paired by day: per day, mean gross of round events minus mean gross of placebo events;
    mean, SE and t over days with both."""
    a = r.groupby("day").gross_bp.mean()
    b = p.groupby("day").gross_bp.mean()
    dd = (a - b).dropna()
    if len(dd) < 2:
        return np.nan, np.nan, np.nan, len(dd)
    se = dd.std(ddof=1) / np.sqrt(len(dd))
    return dd.mean(), se, dd.mean() / se, len(dd)


def one_sided_p(t, days):
    """One-sided p of a day-paired difference's t, Student t with days - 1 degrees of freedom."""
    if not (np.isfinite(t) and days >= 2):
        return np.nan
    return float(sst.t.sf(t, days - 1))


def add_returns(ev):
    ev = ev[ev.ok.astype(bool)].copy()
    bp = 1e4 / ev.mid_in
    ev["gross_bp"] = ev.trade_dir * (ev.px_out - ev.px_in) * bp     # touch to touch: the spread paid is inside
    ev["fee_bp"] = FEE_PTS * bp
    ev["day"] = pd.to_datetime(ev.entry_ns, utc=True).dt.date
    return ev


def cell_stats(ev, c):
    r = ev[(ev.cell == c) & (ev.grid == "round")]
    p = ev[(ev.cell == c) & ev.grid.isin(CONTROL[c])]
    out = {"cell": c, "n_round": len(r), "n_placebo": len(p), "control": "+".join(CONTROL[c]),
           "gap_share_round": r.gap.mean()}
    for k in COST_X:
        m, se, t = day_t(r.gross_bp - k * r.fee_bp - (k - 1) * spread_bp(r), r.day)
        out[f"net{k}_bp"], out[f"net{k}_se"], out[f"net{k}_t"] = m, se, t
    out["gross_bp"], out["gross_se"], out["gross_t"] = day_t(r.gross_bp, r.day)
    out["placebo_gross_bp"] = p.gross_bp.mean()
    out["diff_bp"], out["diff_se"], out["diff_t"], out["diff_days"] = diff_t(r, p)
    out["hit_T_round"] = (r.kind == "T").mean()
    out["hit_T_placebo"] = (p.kind == "T").mean()
    out["share_H_round"] = (r.kind == "H").mean()
    return out


def spread_bp(r):
    """The spread paid is inside gross (touch to touch, about one spread per round trip). For cost multiples above 1,
    each extra multiple charges the spread quoted at entry once more."""
    return r.spread_in * 1e4 / r.mid_in


def decide(prim):
    """prim: dict from cell_stats for PRIMARY. PROMISING (a pilot result: earns unseen weeks, never money) when the
    round net at 1x >= BAR_NET_BP with day t >= T_NET and the round-minus-placebo gross difference has day t >= T_DIFF.
    MECHANISM when only the difference passes. NULL when the net at 1x <= 0 or its t < 1, and the difference t < 1.
    WEAK otherwise."""
    net_ok = prim["net1_bp"] >= BAR_NET_BP and prim["net1_t"] >= T_NET
    diff_ok = prim["diff_t"] >= T_DIFF and prim["diff_bp"] > 0
    if net_ok and diff_ok:
        return "PROMISING"
    if diff_ok:
        return "MECHANISM"
    if (prim["net1_bp"] <= 0 or not prim["net1_t"] >= 1) and not prim["diff_t"] >= 1:
        return "NULL"
    return "WEAK"


def holm(p):
    p = np.asarray(p, float)
    adj = np.full_like(p, np.nan)
    idx = np.where(~np.isnan(p))[0]
    run = 0.0
    for k, i in enumerate(idx[np.argsort(p[idx])]):
        run = max(run, min(1.0, (len(idx) - k) * p[i]))
        adj[i] = run
    return adj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count-only", action="store_true")
    ap.add_argument("--weeks", type=int)
    a = ap.parse_args()
    if frozen():
        if a.count_only or a.weeks:
            raise SystemExit("frozen: --count-only and --weeks are refused")
        check_frozen()
    files = weeks()[: a.weeks] if a.weeks else weeks()
    rows, counts = [], {}
    for f in files:
        wk = f.name.split("tbbo_")[1][:10]
        d = load(f)
        ninst = d.instrument_id.nunique()
        ev, cnt = trades_for_week(d, wk, a.count_only)
        rows += ev
        counts[wk] = cnt | {("all", "instruments"): ninst, ("all", "prints"): len(d)}
        print(wk, {f"{g}:{k}": v for (g, k), v in cnt.items() if g in ("round", "p13")}, "instruments", ninst, flush=True)
    tot = pd.DataFrame({wk: pd.Series(c) for wk, c in counts.items()}).sum(axis=1).unstack()
    tot = tot.drop(index="all", errors="ignore").dropna(axis=1, how="all")
    tot["cross_firing_rate"] = tot.breaks / tot.touches
    print("\ncounts over all weeks per grid (touches, cross events, absorb candidates, entries after the data end):\n"
          + tot.to_string(), flush=True)
    ev = pd.DataFrame(rows)
    ev = absorb_filter(ev)
    cnt = ev.groupby(["cell", "grid"]).size().unstack()
    print("\nevents per cell and grid:\n" + cnt.to_string(), flush=True)
    if a.count_only:
        return
    OUT.mkdir(exist_ok=True)
    print("\ndropped (data end before a barrier, roll or no quote) per cell and grid:\n"
          + ev[~ev.ok.astype(bool)].groupby(["cell", "grid"]).size().unstack().fillna(0).astype(int).to_string(), flush=True)
    ev = add_returns(ev)
    ev.to_csv(OUT / "events.csv.gz", index=False)
    stats = pd.DataFrame([cell_stats(ev, c) for c in CELLS])
    stats["diff_p_one_sided"] = [one_sided_p(t, n) for t, n in zip(stats.diff_t, stats.diff_days)]
    sec = stats.cell.isin(SECONDARY)
    stats.loc[sec, "diff_p_holm"] = holm(stats.loc[sec, "diff_p_one_sided"].values)
    stats.to_csv(OUT / "summary.csv", index=False)
    prim = stats.set_index("cell").loc[PRIMARY].to_dict()
    print("\n" + stats.round(4).to_string(), flush=True)
    # by week, primary, round grid: the largest week's share of the total net
    r = ev[(ev.cell == PRIMARY) & (ev.grid == "round")]
    wk = r.assign(net=r.gross_bp - r.fee_bp).groupby("week").agg(n=("net", "size"), net_sum=("net", "sum"),
                                                                 net_mean=("net", "mean"), gross_mean=("gross_bp", "mean"))
    tot = wk.net_sum.sum()
    print("\nprimary by week (round grid):\n" + wk.round(3).to_string(), flush=True)
    print(f"largest week's share of the total net: {wk.net_sum.abs().max() / abs(tot) if tot else np.nan:.3f}; "
          f"total net {tot:.1f} bp over {len(r)} trades", flush=True)
    big = wk.net_sum.abs().idxmax()
    rest = r[r.week != big]
    m, se, t = day_t(rest.gross_bp - rest.fee_bp, rest.day)
    print(f"primary net at 1x without its largest week ({big}): {m:.3f} bp, day t {t:.2f}, n {len(rest)}", flush=True)
    for name, sub in (("multiples of 100", r[r.L % 100 == 0]), ("odd 50s", r[r.L % 100 != 0])):
        m, se, t = day_t(sub.gross_bp - sub.fee_bp, sub.day)
        print(f"primary, round {name}: n {len(sub)}, net at 1x {m:.3f} bp (day t {t:.2f}), target-hit share "
              f"{(sub.kind == 'T').mean():.3f}", flush=True)
    wk.to_csv(OUT / "primary_by_week.csv")
    print(f"\nDECISION ({PRIMARY}): {decide(prim)}", flush=True)


if __name__ == "__main__":
    main()
