"""R558 nq_absorb_v1 (experiments/nq_absorb_v1/PREREG.md): "key levels + absorption" (reel 26) on one week of NQ
top-of-book trades (Databento GLBX.MDP3 tbbo, NQ.v.0 = NQZ6, 2026-11-30..12-04).

An absorption: in a window of W seconds, aggressive volume at one price L reaches the volume floor q and at least
REFILL_K times the largest size displayed at L in the window (the level refilled), nothing traded beyond L in the
window, and the first quote of the next second has not crossed L. The fade (short after absorbed buyers, long after
absorbed sellers) is entered LAT_S after that next second at the touch, and closed after 1, 5 or 15 minutes at the
touch, at the IBKR MNQ fees read on 2026-12-15. Key level: a node of the trailing 12 h volume profile.

Primary: W 10 s, q = the 99th percentile, all events, horizons 1 and 15 minutes (Bonferroni over the two). The other
five (W, percentile) cells of FAMILY are the knob band. Verifies the frozen PREREG and the input hash, writes
results/events.csv and results/summary.csv, prints the decision. Run once.

usage: python scripts/run_nq_absorb.py [--count-only]
  --count-only  events per family cell (features only, no returns); refuses after the freeze
"""
import argparse
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

EXP = ROOT / "experiments" / "nq_absorb_v1"
PRE = EXP / "PREREG.md"
RAW = ROOT / "data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-11-30T000000Z_2026-12-05T000000Z.csv.zst"
TICK = 0.25
FAMILY = ((10, 99.0), (10, 99.5), (30, 99.0), (30, 99.5), (60, 99.0), (60, 99.5))   # (window s, volume percentile)
PRIMARY = (10, 99.0)
PRIMARY_H = (1, 15)           # minutes; Bonferroni over these two
HORIZONS = (1, 5, 15)
REFILL_K = 3.0                # traded at L >= K x the largest size displayed at L in the window
LAT_S = 1                     # entry delay after the confirming second, seconds
MAX_GAP_S = 5                 # the confirming second must come within this many seconds of the trigger second
EXIT_SLACK_S = 60             # a trade whose exit print is more than this after its target time is dropped (halts)
COOLDOWN_S = 15 * 60          # per side: no new event while the last one's 15-minute trade is open
PROFILE_H = 12                # trailing volume profile, hours
HVN_SMOOTH = 2                # +- ticks summed before the node test
HVN_SPAN = 8                  # a node is the largest smoothed level within +- this many ticks
HVN_PCT = 80                  # and at least this percentile of the smoothed nonzero levels
AT_HVN = 2                    # an absorbed price within +- this many ticks of a node is "at a key level"
WARMUP = pd.Timestamp("2026-11-30 12:00", tz="UTC")
# round trip in index points = 2 sides x (commission + exchange and regulatory fee) / dollars per point; pages read
# 2026-12-15: IBKR futures commissions (fixed, <= 1,000 contracts a month: 0.85 NQ, 0.25 E-micro), IBKR CME fee page
# (NQ 1.386, MNQ 0.353), CME contract specs (NQ $20, MNQ $2 per index point)
FEE_PTS = {"MNQ": 2 * (0.25 + 0.353) / 2.0, "NQ": 2 * (0.85 + 1.386) / 20.0}
COST_X = (1, 2, 3)            # cost multiples reported (spread paid and fee); the decision uses 1x
BAR_NET_BP, T_MIN, P_FLIP, N_MIN, ROBUST_MIN, REEL_BP = 0.5, 2.24, 0.0125, 20, 3, 5.0
FLIPS, SEED = 20000, 558


def load(path=RAW):
    d = pd.read_csv(path, compression="zstd", usecols=["ts_event", "side", "price", "size", "bid_px_00", "ask_px_00",
                                                        "bid_sz_00", "ask_sz_00"])
    return prep(d)


def prep(d):
    d = d[d.side.isin(["A", "B"])].copy()
    d["ns"] = pd.to_datetime(d.ts_event, utc=True).astype("int64")
    d = d.sort_values("ns", kind="stable").reset_index(drop=True)
    d["s"] = d.ns // 10**9
    d["tk"] = np.rint(d.price / TICK).astype("int64")
    return d.drop(columns="ts_event")


def windows(d, side, win):
    """Per (price, second) of the aggressor side: volume traded at the price in the trailing `win` seconds (vw) and
    the largest size displayed there before those trades (dw). side 'B' = buyers hitting the ask, 'A' = sellers
    hitting the bid."""
    x = d[d.side == side]
    px, sz = (x.ask_px_00, x.ask_sz_00) if side == "B" else (x.bid_px_00, x.bid_sz_00)
    disp = np.where(np.rint(px / TICK) == x.tk, sz, 0)
    g = pd.DataFrame({"s": x.s.values, "tk": x.tk.values, "v": x["size"].values, "disp": disp})
    g = g.groupby(["tk", "s"], sort=True).agg(v=("v", "sum"), disp=("disp", "max")).reset_index()
    out = [pd.DataFrame({"tk": pd.Series(dtype="int64"), "s": pd.Series(dtype="int64"), "vw": pd.Series(dtype=float),
                         "dw": pd.Series(dtype=float)})]
    for tk, h in g.groupby("tk", sort=False):
        r = pd.DataFrame({"v": h.v.values, "disp": h.disp.values}, index=pd.to_datetime(h.s.values, unit="s"))
        out.append(pd.DataFrame({"tk": tk, "s": h.s.values, "vw": r.v.rolling(f"{win}s").sum().values,
                                 "dw": r.disp.rolling(f"{win}s").max().values}))
    return pd.concat(out, ignore_index=True)


def extremes(d, win):
    """Per second with trades: highest and lowest traded tick over the trailing `win` seconds, and the bid and ask
    (in ticks) quoted before the first trade of the next second that has trades."""
    sec = d.groupby("s").agg(hi=("tk", "max"), lo=("tk", "min"))
    r = pd.DataFrame({"hi": sec.hi.values, "lo": sec.lo.values}, index=pd.to_datetime(sec.index, unit="s"))
    sec["hi_w"] = r.hi.rolling(f"{win}s").max().values
    sec["lo_w"] = r.lo.rolling(f"{win}s").min().values
    first = d.groupby("s").head(1).set_index("s")
    nxt = np.searchsorted(first.index.values, sec.index.values, side="right")
    ok = nxt < len(first)
    j = np.minimum(nxt, len(first) - 1)
    sec["next_s"] = np.where(ok, first.index.values[j], -1)
    sec["next_ask"] = np.where(ok, np.rint(first.ask_px_00.values[j] / TICK), np.nan)
    sec["next_bid"] = np.where(ok, np.rint(first.bid_px_00.values[j] / TICK), np.nan)
    return sec


def floor_q(d, win, pct):
    wb, wa = windows(d, "B", win), windows(d, "A", win)
    return float(np.percentile(np.concatenate([wb.vw.values, wa.vw.values]), pct))


def candidates(d, win, q):
    """Absorption triggers before the cooldown, both sides: (s, next_s, tk, dirn, vw, dw). dirn -1 = fade absorbed
    buyers (short), +1 = fade absorbed sellers (long). Only triggers at or after WARMUP."""
    sec = extremes(d, win)
    rows = []
    for side, dirn in (("B", -1), ("A", +1)):
        w = windows(d, side, win)
        w = w[(w.vw >= q) & (w.vw >= REFILL_K * w.dw)].join(sec, on="s")
        w = w[(w.next_s >= 0) & (w.next_s - w.s <= MAX_GAP_S)]
        if dirn == -1:      # nothing printed above L in the window; the next second opens with the ask not above L
            w = w[(w.hi_w == w.tk) & (w.next_ask <= w.tk)]
        else:               # nothing printed below L in the window; the next second opens with the bid not below L
            w = w[(w.lo_w == w.tk) & (w.next_bid >= w.tk)]
        rows.append(pd.DataFrame({"s": w.s.values, "next_s": w.next_s.values, "tk": w.tk.values, "dirn": dirn,
                                  "vw": w.vw.values, "dw": w.dw.values}))
    c = pd.concat(rows, ignore_index=True).sort_values(["s", "dirn", "tk"]).reset_index(drop=True)
    return c[pd.to_datetime(c.s, unit="s", utc=True) >= WARMUP].reset_index(drop=True)


def cooldown(c):
    """First trigger per side, then nothing on that side for COOLDOWN_S."""
    keep, last = [], {-1: -10**12, 1: -10**12}
    for r in c.itertuples():
        if r.s - last[r.dirn] >= COOLDOWN_S:
            keep.append(r.Index)
            last[r.dirn] = r.s
    return c.loc[keep].reset_index(drop=True)


def hvn_flags(d, ev):
    """At a key level: a node of the trailing PROFILE_H volume profile (trades before the trigger second) within
    +-AT_HVN ticks of the absorbed price. Returns the flag and the distance in ticks to the nearest node."""
    ns, tk, v = d.ns.values, d.tk.values, d["size"].values
    out, dist = [], []
    for r in ev.itertuples():
        t1 = r.s * 10**9
        i0, i1 = np.searchsorted(ns, t1 - PROFILE_H * 3600 * 10**9), np.searchsorted(ns, t1)
        if i1 <= i0:
            out.append(False)
            dist.append(10**6)
            continue
        lo = tk[i0:i1].min()
        prof = np.bincount(tk[i0:i1] - lo, weights=v[i0:i1])
        sm = np.convolve(prof, np.ones(2 * HVN_SMOOTH + 1), mode="same")
        nz = sm[sm > 0]
        pad = np.pad(sm, HVN_SPAN, constant_values=-1)
        wmax = np.lib.stride_tricks.sliding_window_view(pad, 2 * HVN_SPAN + 1).max(axis=1)
        nodes = np.flatnonzero((sm >= wmax) & (sm >= np.percentile(nz, HVN_PCT)) & (sm > 0)) + lo
        dd = int(np.abs(nodes - r.tk).min()) if len(nodes) else 10**6
        dist.append(dd)
        out.append(dd <= AT_HVN)
    return np.array(out, bool), np.array(dist)


def trade(d, ev):
    """Entry at the quote before the first trade at or after (next_s + 1 + LAT_S) s, i.e. LAT_S after the confirming
    second ends: a short sells at the bid, a long buys at the ask. Exit at the quote before the first trade at or
    after entry + h minutes, at the other side of the touch. Per horizon: fade-signed mid move (gross_h) and touch move
    (touch_h) in points; ok_h is False when the exit print is more than EXIT_SLACK_S after its target (a halt)."""
    ns = d.ns.values
    bid, ask = d.bid_px_00.values, d.ask_px_00.values
    mid = (bid + ask) / 2
    i_in = np.searchsorted(ns, (ev.next_s.values + 1 + LAT_S) * 10**9)
    ok = (ev.next_s.values >= 0) & (i_in < len(d))
    i_in = np.minimum(i_in, len(d) - 1)
    dirn = ev.dirn.values
    px_in = np.where(dirn == -1, bid[i_in], ask[i_in])
    ok &= np.isfinite(px_in) & np.isfinite(mid[i_in])
    res = {"ok": ok, "entry_ns": ns[i_in], "mid_in": mid[i_in]}
    for h in HORIZONS:
        target = ns[i_in] + h * 60 * 10**9
        i_out = np.searchsorted(ns, target)
        okh = i_out < len(d)
        i_out = np.minimum(i_out, len(d) - 1)
        okh &= ns[i_out] - target <= EXIT_SLACK_S * 10**9
        px_out = np.where(dirn == -1, ask[i_out], bid[i_out])
        okh &= np.isfinite(px_out) & np.isfinite(mid[i_out])
        res[f"ok_{h}"] = ok & okh
        res[f"gross_{h}"] = dirn * (mid[i_out] - mid[i_in])
        res[f"touch_{h}"] = dirn * (px_out - px_in)
    return pd.DataFrame(res)


def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return n, (x.mean() if n else np.nan), np.nan, np.nan
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(n)
    return n, m, se, (m / se if se > 0 else np.nan)


def signflip_p(x, flips=FLIPS, seed=SEED):
    """One-sided p of mean(x) > 0 under random signs (exact under a symmetric null, robust to unequal variances)."""
    x = np.asarray(x, float)
    if len(x) < 2:
        return np.nan
    s = np.random.default_rng(seed).choice((-1.0, 1.0), size=(flips, len(x)))
    return float((1 + ((s * x).mean(axis=1) >= x.mean()).sum()) / (flips + 1))


def day_se(x, day):
    """Standard error of the mean with errors clustered by day."""
    x = np.asarray(x, float)
    if len(x) < 2:
        return np.nan
    e = pd.Series(x - x.mean()).groupby(np.asarray(day)).sum()
    return float(np.sqrt((e ** 2).sum()) / len(x))


def cell(g, h, fee_pts, k=1):
    """n, gross bp (mean, se, t, sign-flip p, day-clustered se), net bp at k times the cost (the spread paid, gross -
    touch, and fee_pts) (mean, se, t), hit share."""
    g = g[g[f"ok_{h}"]]
    bp = 1e4 / g.mid_in.values
    gross = g[f"gross_{h}"].values
    net = (gross - k * (gross - g[f"touch_{h}"].values) - k * fee_pts) * bp
    n, gm, gse, gt = stats(gross * bp)
    _, nm, nse, nt = stats(net)
    day = pd.to_datetime(g.entry_ns.values, utc=True).date
    hit = float((gross > 0).mean()) if n else np.nan
    return {"n": n, "gross_bp": gm, "gross_se": gse, "gross_t": gt, "gross_flip_p": signflip_p(gross * bp),
            "gross_se_day": day_se(gross * bp, day), "net_bp": nm, "net_se": nse, "net_t": nt, "hit": hit}


def band_votes(m, h):
    """Band cells (FAMILY without the primary) whose 1x MNQ mean net over all events is above zero at horizon h."""
    b = m[(m.set == "all") & (m.horizon_min == h) & (m.fees == "MNQ") & (m.cost_x == 1)]
    b = b[~((b.win_s == PRIMARY[0]) & (b.pct == PRIMARY[1]))]
    return int((b.net_bp > 0).sum())


def decide(prim, votes):
    """prim: {h: (n, net_bp, net_t, gross_flip_p)} for the primary cell at 1x MNQ cost at each PRIMARY_H horizon;
    votes: {h: band_votes}. A horizon passes on n >= N_MIN, net >= BAR_NET_BP, net t >= T_MIN and sign-flip p <= P_FLIP.
    PROMISING if a horizon passes and at least ROBUST_MIN of the five band cells have net > 0 there; FRAGILE if it
    passes without them; NULL if every horizon has net <= 0 or t < 1; else WEAK."""
    passed = [h for h, (n, net, t, p) in prim.items() if n >= N_MIN and net >= BAR_NET_BP and t >= T_MIN and p <= P_FLIP]
    if passed:
        return "PROMISING" if any(votes[h] >= ROBUST_MIN for h in passed) else "FRAGILE"
    if all(net <= 0 or not t >= 1.0 for (n, net, t, p) in prim.values()):
        return "NULL"
    return "WEAK"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pinned(key="nq_tbbo"):
    for line in PRE.read_text().splitlines():
        if key in line and "|" in line:
            cells = [c.strip(" `") for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and len(cells[-1]) == 64:
                return cells[-1]
    return None


def events(d, win, pct):
    q = floor_q(d, win, pct)
    ev = cooldown(candidates(d, win, q))
    return ev, q


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--count-only", action="store_true")
    a = ap.parse_args(argv)
    if a.count_only:
        if (EXP / "PREREG.sha256").exists():
            raise SystemExit("frozen: --count-only is a pre-freeze design step")
        d = load()
        for win, pct in FAMILY:
            ev, q = events(d, win, pct)
            days = pd.to_datetime(ev.s, unit="s", utc=True).dt.date.nunique()
            print(f"W {win}s pct {pct} q {q:.0f}: events {len(ev)} over {days} days "
                  f"(short {(ev.dirn == -1).sum()}, long {(ev.dirn == 1).sum()})", flush=True)
        return
    prereg.verify(PRE)
    want = pinned()
    if want is None or sha(RAW) != want:
        raise SystemExit("input sha256 differs from the PREREG")
    if pinned("scripts/run_nq_absorb.py") != sha(__file__):
        raise SystemExit("runner sha256 differs from the PREREG")
    d = load()
    rows, evs = [], []
    for win, pct in FAMILY:
        ev, q = events(d, win, pct)
        ev = pd.concat([ev, trade(d, ev)], axis=1)
        ev["win_s"], ev["pct"], ev["q"] = win, pct, q
        if (win, pct) == PRIMARY:
            ev["at_hvn"], ev["hvn_dist_ticks"] = hvn_flags(d, ev)
            t = pd.to_datetime(ev.s, unit="s", utc=True)
            ev["rth"] = (t.dt.hour * 60 + t.dt.minute).between(14 * 60 + 30, 21 * 60 - 1)
            sets = (("all", ev.dirn != 0), ("at_hvn", ev.at_hvn), ("off_hvn", ~ev.at_hvn), ("short", ev.dirn == -1),
                    ("long", ev.dirn == 1), ("rth", ev.rth), ("overnight", ~ev.rth))
        else:
            sets = (("all", ev.dirn != 0),)
        for h in HORIZONS:
            for name, m in sets:
                for fees, k in (("MNQ", 1), ("MNQ", 2), ("MNQ", 3), ("NQ", 1)):
                    rows.append({"win_s": win, "pct": pct, "q": q, "horizon_min": h, "set": name, "fees": fees,
                                 "cost_x": k, **cell(ev[m.values], h, FEE_PTS[fees], k)})
        evs.append(ev)
    s = pd.DataFrame(rows)
    s["gross_upper95_bp"] = s.gross_bp + 1.96 * s.gross_se
    (EXP / "results").mkdir(exist_ok=True)
    pd.concat(evs, ignore_index=True).to_csv(EXP / "results" / "events.csv", index=False, lineterminator="\n",
                                             float_format="%.6f")
    s.to_csv(EXP / "results" / "summary.csv", index=False, lineterminator="\n", float_format="%.4f")
    pd.set_option("display.width", 250)
    m = s[(s.fees == "MNQ") & (s.cost_x == 1)]
    print(s[s.fees == "MNQ"].round(3).to_string(index=False))
    prim, votes = {}, {}
    for h in PRIMARY_H:
        p = m[(m.win_s == PRIMARY[0]) & (m.pct == PRIMARY[1]) & (m.set == "all") & (m.horizon_min == h)].iloc[0]
        prim[h] = (int(p.n), float(p.net_bp), float(p.net_t), float(p.gross_flip_p))
        votes[h] = band_votes(s, h)
    v = decide(prim, votes)
    print(f"\nprimary (W {PRIMARY[0]} s, pct {PRIMARY[1]}, all events, MNQ fees 1x): "
          + "; ".join(f"{h} min n {n} net {net:.3f} bp t {t:.2f} flip p {fp:.4f}, band {votes[h]}/{len(FAMILY) - 1} > 0"
                      for h, (n, net, t, fp) in prim.items()) + f" -> {v}")
    for st in ("all", "at_hvn"):
        r = m[(m.win_s == PRIMARY[0]) & (m.pct == PRIMARY[1]) & (m.set == st) & (m.horizon_min == 15)].iloc[0]
        print(f"reel size ({REEL_BP} bp gross at 15 min, {st}) rejected: {bool(r.gross_upper95_bp < REEL_BP)} "
              f"(upper end of the two-sided 95% interval {r.gross_upper95_bp:.2f} bp, n {int(r.n)})")
    ev0 = evs[FAMILY.index(PRIMARY)]
    sh, lo_ = ev0[ev0.dirn == -1], ev0[ev0.dirn == 1]
    over = sum(int(((lo_.entry_ns < e + 15 * 60 * 10**9) & (lo_.entry_ns + 15 * 60 * 10**9 > e)).sum())
               for e in sh.entry_ns.values)
    print(f"short-long pairs open at once at 15 min: {over}")


if __name__ == "__main__":
    main()
