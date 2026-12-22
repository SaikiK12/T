"""Symbol identity over time: ticker reuse, renames, redenominations and contract-multiplier changes.

`lab.allvenue.price_guard` checks a venue's contract against the Binance perp once, on the median over the whole
overlap. It cannot see a ticker whose meaning changes in time, and it sees nothing when the reference is itself
reused: Binance NUUSDT is NuCypher until 2022-02-15 and Nu Holdings from 2026-11-12, after 1,731 untraded days and at
23 times the price, and Gate NU_USDT "passes" against it. This module scans every (venue, symbol) daily series for
the signals of an identity change and returns one row per flag with the numbers behind it.

Signals (all on traded days only):
- gap: an untraded run of at least GAP_MIN days. Reported with the price step across it, the volume regime before
  and after, the cross-venue level before and after, and how many of the gap's days any other venue traded the
  same asset key (an asset dead everywhere that comes back at another price is the NU pattern);
- xvenue: a step of at least XV_STEP in the series' log price against the leave-one-out median of the other venues
  on the same asset key and day (medians over XV_WIN observations each side). A step within MULT_TOL of k ln 10
  (k != 0) is a contract-multiplier change; a series whose whole-life level is off by k ln 10 has a wrong multiplier;
- jump: a one-day move of at least JUMP_DAY that no other venue can confirm (no other venue traded the asset on both
  days); near k ln 10 it is a redenomination candidate;
- orphan: a series that keeps trading at least ORPHAN_DAYS after every other series of its asset key stopped (MATIC
  on dYdX after the POL migration). Its price is then matched against every other asset key's consensus; a match is
  the rename's new key;
- rename: a Binance perp that stops while another Binance perp starts within RENAME_DAYS at the same price
  (|log ratio| < RENAME_TOL) or at a power-of-ten ratio (a redenomination);
- handover: the same across asset keys, on the cross-venue consensus (median log price over venues): key A's last
  traded day and key B's first are within HANDOVER_DAYS, and on their overlap days B's consensus equals A's (or a
  power of ten of it) with daily-return correlation >= HANDOVER_CORR (MATIC -> POL, 2024-09);
- volume_break: a step of at least VOL_STEP in the series' log volume against the other venues' median log volume
  on the same asset key and day (medians of VOL_WIN observations each side, VOL_MIN of them finite), away from a gap
  or price flag: a contract-size
  change on a venue that counts volume in contracts, or another market under the same ticker;
- listing (`listing_flags`, from contract metadata only): a venue listing date later than the series' first traded
  day (`listed_late`: the symbol was reused or re-created), and a run of LIST_GAP_MONTHS or more whole months without
  a bars file in the venue's archive listing between two months with one, while the panel shows no trade in the
  missing months before the cut (`relisted`; a hole in the archive alone is not one). Listing months may lie after
  the price cut: only file names and listing dates are read there, never prices or funding.

Point in time: `flags(..., cut=CUT)` drops every price row dated on or after the cut before any statistic (the
runner also filters at read time, so those rows are never loaded). Rows from 2026-10-01 on are reserved by R569 and
other lanes.

A flag is evidence for review, not a verdict. Timing: every statistic uses only the series' own days and the same
days on other venues; the guard is a data audit, not a point-in-time feature, and must not feed a decision as is.
"""
import math

import numpy as np
import pandas as pd

DAY = 86_400_000
LN10 = math.log(10)
GAP_MIN = 5                     # untraded days that make a gap worth a look
GAP_LONG = 30                   # untraded days flagged whatever the price does
JUMP_GAP = math.log(3)          # |log price step| across a gap that makes it an identity suspect
JUMP_DAY = math.log(4)          # one-day |log move| that needs another venue to confirm it
JUMP_XL = math.log(100)         # a rise this large in a few days is a new coin under the old ticker, confirmed or not
XV_STEP = math.log(1.5)         # step in log(price / other venues' median) that breaks identity
XV_WIN = 7                      # observations each side of a step
XV_MIN = 3                      # of which at least this many must have another venue
MULT_TOL = 0.15                 # |step - k ln 10| that reads as a power-of-ten multiplier change
LEVEL_TOL = math.log(1.05)      # whole-life median |log ratio| above this on a guard-passed series is a flag
VOL_BREAK = math.log(10)        # |log median volume after / before| that marks a volume regime break across a gap
VOL_WIN = 30
VOL_STEP = math.log(100)        # step in log(volume / other venues' median volume) that is a volume_break
VOL_MIN = 10                    # observations each side (of VOL_WIN) a volume step needs
ORPHAN_DAYS = 30
RENAME_DAYS = 7
RENAME_TOL = math.log(1.03)
RENAME_CORR = 0.95              # daily-return correlation over the overlap for a confirmed rename
OVERLAP_MIN = 5
MATCH_TOL = math.log(1.03)
HANDOVER_DAYS = 14              # MATIC's last Binance perp day 2024-09-04, POL's first 2024-09-13
HANDOVER_CORR = 0.9
HANDOVER_NEW = 30               # key B must start at least this many days after key A
LIST_GAP_MONTHS = 3
LIST_LATE = 30                  # listing date this many days after the first traded day
CUT = "2026-10-01"
MATCH_MIN = 10
FLAG_COLS = ("venue", "symbol", "asset", "kind", "flag", "day_from", "day_to", "gap_days", "other_days",
             "px_before", "px_after", "log_step", "pow10", "xv_before", "xv_after", "vol_step", "match", "evidence")


def loo_median(group, x):
    """Median of x over the other rows of each row's group; NaN when the row is alone or x is not finite."""
    group, x = np.asarray(group), np.asarray(x, float)
    out = np.full(len(x), np.nan)
    idx = np.flatnonzero(np.isfinite(x))
    if not len(idx):
        return out
    order = idx[np.lexsort((x[idx], group[idx]))]
    g, v = group[order], x[order]
    starts = np.r_[0, np.flatnonzero(g[1:] != g[:-1]) + 1]
    n = np.diff(np.r_[starts, len(g)])
    s0, n0 = np.repeat(starts, n), np.repeat(n, n)
    i = np.arange(len(g)) - s0
    m = n0 - 1

    def at(j):                                  # j-th value of the group with row i taken out
        j = j + (j >= i)
        return v[s0 + np.minimum(j, n0 - 1)]

    lo, hi = np.maximum((m - 1) // 2, 0), np.maximum(m // 2, 0)
    out[order] = np.where(m > 0, (at(lo) + at(hi)) / 2, np.nan)
    return out


def pow10(step, tol=MULT_TOL):
    """k when step is within tol of k ln 10 for an integer k != 0, else 0."""
    if not np.isfinite(step):
        return 0
    k = int(round(step / LN10))
    return k if k and abs(step - k * LN10) < tol else 0


def prepare(bars):
    """bars: one row per (venue, symbol, day) with asset, close_adj (in the asset key's units), volume; day in epoch
    ms. Keeps traded rows only (volume > 0) and adds d (epoch day), lp (log price), lv (log volume) and xv (log price
    minus the other venues' median on the same asset key and day)."""
    ok = np.isfinite(bars.close_adj) & (bars.close_adj > 0)
    if "volume" in bars:
        ok &= bars.volume.fillna(0) > 0      # a bar without a trade has a stale close (Binance writes them after a delisting)
    b = bars[ok].copy()
    b["d"] = (b.day.astype("int64") // DAY).astype("int64")
    b = b.sort_values(["venue", "symbol", "d"]).drop_duplicates(["venue", "symbol", "d"], keep="last")
    b["lp"] = np.log(b.close_adj.astype(float))
    vol = b.volume.astype(float) if "volume" in b else pd.Series(np.nan, index=b.index)
    b["lv"] = np.log(vol.where(vol > 0))
    code = pd.factorize(b.asset.astype(str) + "|" + b.d.astype(str))[0]
    b["xv"] = b.lp - loo_median(code, b.lp.to_numpy())
    b["xl"] = b.lv - loo_median(code, b.lv.to_numpy())
    return b.reset_index(drop=True)


def _med(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(np.median(x)) if len(x) else math.nan


def _row(g, kind, flag, i0, i1, **kw):
    r = dict(venue=g.venue.iat[0], symbol=g.symbol.iat[0], asset=g.asset.iat[0], kind=kind, flag=flag,
             day_from=str(pd.Timestamp(int(g.d.iat[i0]) * DAY, unit="ms").date()),
             day_to=str(pd.Timestamp(int(g.d.iat[i1]) * DAY, unit="ms").date()))
    r.update(kw)
    return r


def _asset_days(b):
    return {a: np.unique(g.d.to_numpy()) for a, g in b.groupby("asset", sort=False)}


def _steps(x, bar, win=XV_WIN, min_obs=XV_MIN):
    """(median before, median after, step, candidate) of x around each row: medians of the `win` observations
    before the row and of the row and the win - 1 after it, each needing min_obs finite values."""
    s = pd.Series(np.asarray(x, float))
    cnt_b = s.notna().rolling(win, min_periods=1).sum().shift(1).to_numpy()
    med_b = s.rolling(win, min_periods=min_obs).median().shift(1).to_numpy()
    rev = s[::-1].reset_index(drop=True)
    med_a = rev.rolling(win, min_periods=min_obs).median()[::-1].to_numpy()
    cnt_a = rev.notna().rolling(win, min_periods=1).sum()[::-1].to_numpy()
    step = med_a - med_b
    cand = np.isfinite(step) & (np.abs(step) >= bar) & (cnt_b >= min_obs) & (cnt_a >= min_obs)
    return med_b, med_a, step, cand


def _peaks(cand, step, x=None):
    """One row per run of consecutive candidate rows: the row of the largest one-day |change| of x in the run (the
    break day), else of the largest |step|."""
    out, i, n = [], 0, len(cand)
    while i < n:
        if not cand[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and cand[j + 1]:
            j += 1
        k = i + int(np.argmax(np.abs(step[i:j + 1])))
        if x is not None:
            dx = np.abs(np.diff(np.asarray(x, float)[max(i - 1, 0):j + 1]))
            if len(dx) and np.isfinite(dx).any():
                k = max(i - 1, 0) + 1 + int(np.nanargmax(dx))
        out.append(k)
        i = j + 1
    return out


def series_flags(g, asset_days, kind=""):
    """Flags for one series g (prepared rows of one venue and symbol, sorted by day)."""
    out = []
    d, lp, lv, xv = (g[c].to_numpy() for c in ("d", "lp", "lv", "xv"))
    n = len(d)
    if n < 2:
        return out
    days = asset_days.get(g.asset.iat[0], np.array([], np.int64))
    gap_rows = set()
    for i in np.flatnonzero(np.diff(d) - 1 >= GAP_MIN) + 1:
        gd = int(d[i] - d[i - 1] - 1)
        other = int(np.searchsorted(days, d[i]) - np.searchsorted(days, d[i - 1], side="right"))
        step = float(lp[i] - lp[i - 1])
        vb, va = _med(lv[max(0, i - VOL_WIN):i]), _med(lv[i:i + VOL_WIN])
        xb, xa = _med(xv[max(0, i - XV_WIN):i]), _med(xv[i:i + XV_WIN])
        vstep = va - vb if np.isfinite(va) and np.isfinite(vb) else math.nan
        xstep = xa - xb if np.isfinite(xa) and np.isfinite(xb) else math.nan
        dead = other < 0.5 * gd
        if np.isfinite(xstep) and abs(xstep) >= XV_STEP:
            flag = "multiplier" if pow10(xstep) else "reuse"
            why = f"cross-venue level moves {xstep:+.2f} across the gap"
        elif step >= JUMP_XL:           # every venue may reuse the ticker together (LUNA 2022-05-28): no cross check
            flag = "reuse"
            why = f"price x{math.exp(step):.3g} across {gd} untraded days (other venues traded {other} of them)"
        elif abs(step) >= JUMP_GAP and (dead or not np.isfinite(xa)):
            flag = "redenom" if pow10(step) and not dead else "reuse"
            why = (f"asset traded elsewhere on {other} of {gd} gap days; price x{math.exp(step):.3g} across it"
                   + (f"; volume x{math.exp(vstep):.3g}" if np.isfinite(vstep) else ""))
        elif gd >= GAP_LONG or (np.isfinite(vstep) and abs(vstep) >= VOL_BREAK):
            flag = "relist"
            why = f"{gd} untraded days; price x{math.exp(step):.3g}; other venues continuous" if not dead else \
                f"{gd} untraded days, asset traded elsewhere on {other}; price x{math.exp(step):.3g}"
        else:
            continue
        gap_rows.add(i)
        out.append(_row(g, kind, flag, i - 1, i, gap_days=gd, other_days=other, px_before=math.exp(lp[i - 1]),
                        px_after=math.exp(lp[i]), log_step=step, pow10=pow10(step), xv_before=xb, xv_after=xa,
                        vol_step=vstep, evidence=why))
    med_b, med_a, step, cand = _steps(xv, XV_STEP)
    price_rows = set(gap_rows)
    for k in _peaks(cand, step, xv):
        if not any(abs(k - r) <= XV_WIN for r in gap_rows):
            p = pow10(step[k])
            price_rows.add(k)
            out.append(_row(g, kind, "multiplier" if p else "xvenue_break", max(k - 1, 0), k, gap_days=0,
                            px_before=math.exp(lp[k - 1]) if k else math.nan, px_after=math.exp(lp[k]),
                            log_step=float(step[k]), pow10=p, xv_before=float(med_b[k]), xv_after=float(med_a[k]),
                            evidence=f"median log price vs other venues {med_b[k]:+.2f} -> {med_a[k]:+.2f}"))
    xl = g["xl"].to_numpy() if "xl" in g else np.full(n, np.nan)
    vb, va, vstep, vcand = _steps(xl, VOL_STEP, VOL_WIN, VOL_MIN)
    for k in _peaks(vcand, vstep, xl):
        if any(abs(k - r) <= VOL_WIN for r in price_rows):
            continue                    # the price flag already covers it
        out.append(_row(g, kind, "volume_break", max(k - 1, 0), k, gap_days=0,
                        px_before=math.exp(lp[k - 1]) if k else math.nan, px_after=math.exp(lp[k]),
                        log_step=float(xv[k] - xv[k - 1]) if k and np.isfinite(xv[k] - xv[k - 1]) else math.nan,
                        pow10=pow10(float(vstep[k])), vol_step=float(vstep[k]),
                        evidence=f"median log volume vs other venues {vb[k]:+.2f} -> {va[k]:+.2f} "
                                 f"(x{math.exp(vstep[k]):.3g}); price level vs other venues unchanged"))
    lvl = _med(xv)
    if np.isfinite(lvl) and abs(lvl) > LEVEL_TOL and np.isfinite(xv).sum() >= MATCH_MIN:
        p = pow10(lvl)
        out.append(_row(g, kind, "multiplier" if p else "level", 0, n - 1, log_step=lvl, pow10=p,
                        evidence=f"whole-life median log price vs other venues {lvl:+.3f} on "
                                 f"{int(np.isfinite(xv).sum())} days"))
    dl, dd = np.diff(lp), np.diff(d) - 1
    both = np.isfinite(xv[1:]) & np.isfinite(xv[:-1])
    short = dd < GAP_MIN                  # consecutive traded rows that the gap rule above does not cover
    for i in np.flatnonzero(short & (((np.abs(dl) >= JUMP_DAY) & ~both) | (dl >= JUMP_XL))) + 1:
        p = pow10(float(dl[i - 1]))
        up_xl = dl[i - 1] >= JUMP_XL
        flag = "reuse" if up_xl else "redenom" if p else "jump"
        why = (f"price x{math.exp(dl[i - 1]):.3g} over {int(dd[i - 1]) + 1} day(s)"
               + (" (other venues show the same: every venue may have reused the ticker)" if both[i - 1] and up_xl
                  else " with no other venue on both days" if not both[i - 1] else ""))
        out.append(_row(g, kind, flag, i - 1, i, gap_days=int(dd[i - 1]), px_before=math.exp(lp[i - 1]),
                        px_after=math.exp(lp[i]), log_step=float(dl[i - 1]), pow10=p, evidence=why))
    return out


def orphans(b, end_day):
    """Series that trade ORPHAN_DAYS or more after every other series of their asset key stopped, each matched to the
    asset keys whose consensus price it tracks then (median |log ratio| < MATCH_TOL over MATCH_MIN+ days)."""
    out = []
    last = b.groupby(["asset", "venue", "symbol"], sort=False).d.max()
    cons = b.groupby(["asset", "d"]).lp.median()
    for (a, v, s), l_own in last.items():
        others = last.loc[a].drop((v, s), errors="ignore")
        if not len(others):
            continue
        l_oth = int(others.max())
        if l_own - l_oth < ORPHAN_DAYS:
            continue
        g = b[(b.venue == v) & (b.symbol == s) & (b.d > l_oth)]
        seg = pd.Series(g.lp.to_numpy(), index=g.d.to_numpy())
        c = cons[cons.index.get_level_values("d").isin(seg.index)]
        c = c.drop(a, level="asset", errors="ignore")
        diff = (c - seg.reindex(c.index.get_level_values("d")).to_numpy()).abs()
        m = diff.groupby(level="asset").agg(["median", "size"])
        m = m[(m["size"] >= MATCH_MIN) & (m["median"] < MATCH_TOL)].sort_values("median")
        match = ";".join(f"{k}({r['median']:.3f},{int(r['size'])}d)" for k, r in m.head(3).iterrows())
        gg = b[(b.venue == v) & (b.symbol == s)].reset_index(drop=True)
        i0 = int(np.searchsorted(gg.d.to_numpy(), l_oth, side="right"))
        out.append(_row(gg, "", "orphan", max(i0 - 1, 0), len(gg) - 1, gap_days=0,
                        other_days=int(l_own - l_oth), match=match,
                        evidence=f"trades {int(l_own - l_oth)} days after the asset's other {len(others)} series "
                                 f"stopped; price matches {match or 'no other asset key'}"))
    return out


def renames(b, venue="binance", end_day=None):
    """Binance perps that stop while another starts within RENAME_DAYS at the same price or a power-of-ten ratio."""
    p = b[b.venue == venue]
    span = p.groupby("symbol").d.agg(["min", "max"])
    end_day = end_day if end_day is not None else int(b.d.max())
    out = []
    lp = {s: pd.Series(g.lp.to_numpy(), index=g.d.to_numpy()) for s, g in p.groupby("symbol")}
    for a, (fa, la) in span.iterrows():
        if la > end_day - RENAME_DAYS:
            continue
        cand = span[(span["min"] > fa) & (span["min"] >= la - 30) & (span["min"] <= la + RENAME_DAYS)].drop(a, errors="ignore")
        for bb, (fb, lb) in cand.iterrows():
            sa, sb = lp[a], lp[bb]
            ov = sa.index.intersection(sb.index)
            if len(ov) >= OVERLAP_MIN:
                r = float(np.median(sb[ov] - sa[ov]))
                ra, rb = sa[ov].diff().dropna(), sb[ov].diff().dropna()
                corr = float(np.corrcoef(ra, rb)[0, 1]) if ra.std() > 0 and rb.std() > 0 else math.nan
                ok = np.isfinite(corr) and corr > RENAME_CORR
            else:                       # no overlap: only a same-price handover counts, as a candidate
                r, corr = float(sb.iloc[0] - sa.iloc[-1]), math.nan
                ok = fb - la <= RENAME_DAYS and abs(r) < RENAME_TOL
            k = int(round(r / LN10))
            if not ok or abs(r - k * LN10) >= RENAME_TOL:
                continue
            ga = p[p.symbol == a].reset_index(drop=True)
            flag = ("rename" if k == 0 else "redenom") if len(ov) >= OVERLAP_MIN else "rename_candidate"
            out.append(_row(ga, "", flag, len(ga) - 1, len(ga) - 1, gap_days=int(fb - la),
                            px_before=math.exp(sa.iloc[-1]), px_after=math.exp(sb.iloc[0]), log_step=r, pow10=k,
                            match=bb, evidence=f"{a} last traded {pd.Timestamp(int(la) * DAY, unit='ms').date()}, "
                                               f"{bb} first {pd.Timestamp(int(fb) * DAY, unit='ms').date()}; log ratio "
                                               f"{r:+.3f}" + (f", {len(ov)} overlap days, return corr {corr:.2f}"
                                                              if len(ov) >= 3 else "")))
    return out


def handovers(b):
    """Asset keys whose consensus price is continued by another key that starts near its end (a rename), or at a
    power of ten of it (a redenomination): one row per (old key, new key)."""
    cons = b.groupby(["asset", "d"]).lp.median()
    span = b.groupby("asset").d.agg(["min", "max"])
    end = int(b.d.max())
    out = []
    keys = {a: s.droplevel("asset") for a, s in cons.groupby(level="asset")}
    for a, (fa, la) in span.iterrows():
        if la > end - HANDOVER_DAYS:
            continue                    # still trading at the panel's end
        cand = span[(span["min"] >= fa + HANDOVER_NEW) & (span["min"] >= la - 30)
                    & (span["min"] <= la + HANDOVER_DAYS)].drop(a, errors="ignore")
        for nb, (fb, lb) in cand.iterrows():
            sa, sb = keys[a], keys[nb]
            ov = sa.index.intersection(sb.index)
            if len(ov) >= OVERLAP_MIN:
                diff = (sb[ov] - sa[ov]).to_numpy()
                r = float(np.median(diff))
                ra, rb = np.diff(sa[ov].to_numpy()), np.diff(sb[ov].to_numpy())
                corr = float(np.corrcoef(ra, rb)[0, 1]) if ra.std() > 0 and rb.std() > 0 else math.nan
                ok = np.isfinite(corr) and corr >= HANDOVER_CORR
            else:
                r, corr = float(sb.iloc[0] - sa.iloc[-1]), math.nan
                ok = fb - la <= HANDOVER_DAYS and len(ov) == 0 and abs(r) < RENAME_TOL    # same price only
            k = int(round(r / LN10))
            if not ok or abs(r - k * LN10) >= RENAME_TOL:
                continue
            flag = ("rename" if k == 0 else "redenom") if len(ov) >= OVERLAP_MIN else "rename_candidate"
            day = lambda x: str(pd.Timestamp(int(x) * DAY, unit="ms").date())
            out.append(dict(venue="*", symbol=a, asset=a, kind="", flag=flag, day_from=day(la), day_to=day(fb),
                            gap_days=int(fb - la), log_step=r, pow10=k, match=nb,
                            evidence=f"{a} last traded {day(la)} on any venue, {nb} first {day(fb)}; consensus log "
                                     f"ratio {r:+.3f}" + (f" on {len(ov)} overlap days, return corr {corr:.2f}"
                                                          if len(ov) >= OVERLAP_MIN else "")))
    return out


def month_runs(months, min_gap=LIST_GAP_MONTHS):
    """[(last month before, first month after, missing months)] for runs of min_gap or more whole months missing from
    a sorted list of 'YYYY-MM' strings."""
    idx = sorted({int(m[:4]) * 12 + int(m[5:7]) - 1 for m in months})
    fmt = lambda i: f"{i // 12:04d}-{i % 12 + 1:02d}"
    return [(fmt(x), fmt(y), y - x - 1) for x, y in zip(idx, idx[1:]) if y - x - 1 >= min_gap]


def listing_flags(meta, traded, cut=CUT):
    """Flags from contract metadata only. meta: rows venue, symbol, asset, listed_ms (or NaN) and months (an iterable
    of 'YYYY-MM' with a bars file in the venue's archive listing); traded: {(venue, symbol): sorted traded epoch days
    before the cut} (an int is read as the first traded day). Months after the cut are read as listing dates, never
    as prices."""
    out = []
    cut_m = cut[:7]
    cut_d = pd.Timestamp(cut, tz="UTC").value // 10**6 // DAY
    day = lambda ms: str(pd.Timestamp(int(ms), unit="ms").date())
    mday = lambda m: pd.Timestamp(f"{m}-01", tz="UTC").value // 10**6 // DAY
    for r in meta.itertuples():
        base = dict(venue=r.venue, symbol=r.symbol, asset=r.asset, kind="")
        td = traded.get((r.venue, r.symbol))
        td = None if td is None else np.atleast_1d(np.asarray(td, np.int64))
        ft = int(td[0]) if td is not None and len(td) else None
        lst = getattr(r, "listed_ms", math.nan)
        if ft is not None and lst is not None and np.isfinite(lst) and lst / DAY - ft >= LIST_LATE:
            out.append(dict(base, flag="listed_late", day_from=day(ft * DAY), day_to=day(lst),
                            gap_days=int(lst / DAY - ft),
                            evidence=f"venue listing date {day(lst)} is {int(lst / DAY - ft)} days after the first "
                                     f"traded day {day(ft * DAY)}: the contract under this symbol was listed again"))
        for a, b2, gap in month_runs(list(getattr(r, "months", ()) or ())):
            lo = mday(f"{int(a[:4]) + (a[5:] == '12'):04d}-{int(a[5:]) % 12 + 1:02d}")
            hi = min(mday(b2), cut_d)
            if td is not None and ((td >= lo) & (td < hi)).any():
                continue                    # the panel traded in the missing months: a hole in the archive listing
            after = b2 >= cut_m
            out.append(dict(base, flag="relisted", day_from=f"{a}-01", day_to=f"{b2}-01", gap_days=int(gap),
                            evidence=f"archive has bars files to {a}, none for {gap} months, then from {b2}"
                                     + (" (after the price cut: listing months only, prices not read)" if after
                                        else "")))
    return out


def flags(bars, kinds=None, cut=None, meta=None):
    """All flags for a daily bars frame (columns venue, symbol, asset, day, close_adj, volume; optional kind). With
    `cut` ('YYYY-MM-DD'), rows dated on or after it are dropped first; `meta` adds the listing flags."""
    if cut is not None:
        bars = bars[bars.day.astype("int64") < pd.Timestamp(cut, tz="UTC").value // 10**6]
    b = prepare(bars)
    ad = _asset_days(b)
    kinds = kinds if kinds is not None else (b.groupby(["venue", "symbol"]).kind.first().to_dict() if "kind" in b
                                             else {})
    rows = []
    for (v, s), g in b.groupby(["venue", "symbol"], sort=False):
        rows += series_flags(g.reset_index(drop=True), ad, kinds.get((v, s), ""))
    rows += orphans(b, int(b.d.max()))
    rows += renames(b)
    rows += handovers(b)
    if meta is not None:
        traded = {k: g.to_numpy() for k, g in b.groupby(["venue", "symbol"]).d}
        rows += listing_flags(meta, traded, cut or CUT)
    f = pd.DataFrame(rows, columns=list(FLAG_COLS))
    if len(f):
        f["kind"] = [kinds.get((v, s), k) for v, s, k in zip(f.venue, f.symbol, f.kind)]
    return f.sort_values(["asset", "venue", "symbol", "day_from"], ignore_index=True)


def series_table(bars, end=None):
    """One row per series: first and last traded day, traded days, longest gap, delisted (stops 7+ days before end)."""
    b = prepare(bars)
    end = int(b.d.max()) if end is None else int(end)
    g = b.groupby(["venue", "symbol", "asset"])
    t = g.d.agg(first="min", last="max", days="size")
    t["max_gap"] = g.d.apply(lambda x: int((np.diff(x.to_numpy()) - 1).max()) if len(x) > 1 else 0)
    t["delisted"] = t["last"] < end - 7
    for c in ("first", "last"):
        t[c] = pd.to_datetime(t[c] * DAY, unit="ms").dt.date.astype(str)
    return t.reset_index()
