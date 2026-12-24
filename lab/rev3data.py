"""REVERSE-3 (REV3-DATA, 2026-12-24): fixed windows, weekly grid, point-in-time climbers and matched non-climbers.

New module for lanes R932 (experiments/x_revclimb_v1) and R933 (experiments/x_revdyn_v1). It never imports a
frozen module's internals for writing; lab/revtop.py (R930, frozen) defines the weekly mark-to-market pnl that the
panel reuses (realized qualifying pnl + change in net unrealized pnl; lab/revgmx.py, the GMX interface's leaderboard).

Everything here is pure and works on arrays the caller reads with bounds before 2026-10-01.

Fixed before any outcome statistic (campaign/handoffs/REV3-DATA.md):
- Weekly grid, 165 weeks, no gap: pre 61 x 7 days from 2023-08-01 (Tuesday) to 2024-10-01; formation 52 weeks from
  2024-10-01, the last one 8 days (it absorbs the frame's 1-day window 2025-09-30); evaluation 52 x 7 days from
  2025-10-01 (Wednesday) to 2026-09-30T00:00Z. The evaluation frame's last 1-day window (2026-09-30) is not scored:
  its end state would need a window starting at the cut (as R930, EVAL_SCORED = 52).
- Climber: see climb_events().
"""
import math

import numpy as np
import pandas as pd

CUT_S = 1790812800                       # 2026-10-01T00:00:00Z
DAY = 86400
WEEK = 7 * DAY
PRE = (1690848000, 1727740800)           # 2023-08-01 .. 2024-10-01 (exclusive), 61 x 7 days
FORMATION = (1727740800, 1759276800)     # 2024-10-01 .. 2025-10-01 (exclusive)
EVALUATION = (1759276800, CUT_S)         # 2025-10-01 .. 2026-10-01 (exclusive); scored to 2026-09-30T00:00Z
EVAL_SCORED_END = 1759276800 + 52 * WEEK  # 2026-09-30T00:00:00Z
N_PRE, N_FORM, N_EVAL = 61, 52, 52
N_WEEKS = N_PRE + N_FORM + N_EVAL         # 165

TOP_SHARE = 0.01        # climber: trailing 13-week top 1% by mtm pnl (USD)
TRAIL = 13              # trailing window of the ranking, weeks (the climb window is [e-12, e])
OUTSIDE = 13            # weeks outside the top 1% just before the entry week (e-13 .. e-1)
PRE_CLIMB = 13          # matching window [e-25, e-13]
POST = 13               # follow-up window [e+1, e+13] (liquidation / drawdown base rate)
FIRST_ENTRY = TRAIL - 1 + OUTSIDE        # 25: first week where an entry can be classified
K_MATCH = 5
ACT_BUCKETS = (0, 1, 4, 9, 14)           # pre-climb active-week strata: 0, 1-3, 4-8, 9-13


def pre_windows():
    """Weekly pre frame windows [from, to): 61 x 7 days, 2023-08-01 .. 2024-10-01."""
    out = [(PRE[0] + k * WEEK, PRE[0] + (k + 1) * WEEK) for k in range(N_PRE)]
    assert out[-1][1] == PRE[1]
    return out


def week_grid():
    """The 165-week grid: week, segment, from, to (exclusive), days."""
    rows = []
    for k in range(N_PRE):
        rows.append(("pre", PRE[0] + k * WEEK, PRE[0] + (k + 1) * WEEK))
    for k in range(N_FORM):
        a = FORMATION[0] + k * WEEK
        rows.append(("formation", a, FORMATION[1] if k == N_FORM - 1 else a + WEEK))
    for k in range(N_EVAL):
        a = EVALUATION[0] + k * WEEK
        rows.append(("evaluation", a, a + WEEK))
    g = pd.DataFrame(rows, columns=["segment", "from", "to"])
    g.insert(0, "week", np.arange(len(g)))
    g["days"] = (g["to"] - g["from"]) // DAY
    assert len(g) == N_WEEKS and g["to"].iloc[-1] == EVAL_SCORED_END and (g["from"].values[1:] == g["to"].values[:-1]).all()
    return g


def frame_week(frm, grid):
    """Grid week of a frame window that starts at `frm` (the formation 1-day window maps to formation week 51)."""
    starts = grid["from"].values
    k = np.searchsorted(starts, np.asarray(frm), side="right") - 1
    return k


REALIZED_PLUS = ("realizedPnl", "realizedPriceImpact", "realizedSwapImpact", "positiveFundingFeesUsd")
REALIZED_MINUS = ("realizedFees", "realizedSwapFees")


def weekly_panel(frame, grid, u_after):
    """Long account x week panel from frame rows (USD columns, as lab/revtop.panel).

    frame: rows with account, from and the periodAccountStats fields; each row's `from` maps to a grid week (several
    frame windows may share a week: their flows add, the week's start state is the first window's).
    u_after: dict account -> net unrealized pnl at the grid's end (start state of the window after the last week).
    mtm = realized qualifying pnl + U(start of next week) - U(start of week); U = 0 where an account has no row.
    Returns one row per (account, week) where the account has a frame row in that week."""
    f = frame.copy()
    f["week"] = frame_week(f["from"].values, grid)
    assert (f["week"] >= 0).all() and (f["week"] < len(grid)).all()
    f["q"] = sum(f[c] for c in REALIZED_PLUS) - sum(f[c] for c in REALIZED_MINUS)
    imp = f["realizedPriceImpact"] + f["realizedSwapImpact"]
    f["cost"] = f["realizedFees"] + f["realizedSwapFees"] + np.maximum(-imp, 0.0)
    f["u"] = f["startUnrealizedPnl"] - f["startUnrealizedFees"]
    f = f.sort_values(["account", "week", "from"])
    g = f.groupby(["account", "week"], sort=True)
    p = g.agg(q_realized=("q", "sum"), cost=("cost", "sum"), funding_received=("positiveFundingFeesUsd", "sum"),
              volume=("volume", "sum"), closed=("closedCount", "sum"), wins=("wins", "sum"),
              losses=("losses", "sum"), max_capital=("maxCapital", "max"), net_capital=("netCapital", "last"),
              sum_max_size=("sumMaxSize", "sum"), u_start=("u", "first")).reset_index()
    nxt = p[["account", "week", "u_start"]].rename(columns={"u_start": "u_end"})
    nxt["week"] = nxt["week"] - 1
    p = p.merge(nxt, on=["account", "week"], how="left")
    last = p["week"] == len(grid) - 1
    p.loc[last, "u_end"] = p.loc[last, "account"].map(u_after)
    p["u_end"] = p["u_end"].fillna(0.0)
    p["mtm_pnl"] = p["q_realized"] + p["u_end"] - p["u_start"]
    p["active"] = (p["volume"] > 0) | (p["closed"] > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        p["ret_on_max_capital"] = np.where(p["max_capital"] >= 1.0, p["mtm_pnl"] / p["max_capital"], np.nan)
    p = p.merge(grid[["week", "segment", "days"]], on="week", how="left")
    return p


def dense(panel, accounts, col, n_weeks):
    """accounts x weeks float matrix of one panel column (0 where absent)."""
    idx = pd.Index(accounts)
    m = np.zeros((len(accounts), n_weeks))
    i = idx.get_indexer(panel["account"])
    ok = i >= 0
    np.add.at(m, (i[ok], panel["week"].values[ok]), panel[col].astype(float).values[ok])
    return m


def trailing_sum(m, n):
    """Sum over weeks w-n+1..w (NaN for w < n-1)."""
    c = np.cumsum(np.pad(m, ((0, 0), (1, 0))), axis=1)
    out = np.full(m.shape, np.nan)
    out[:, n - 1:] = c[:, n:] - c[:, :-n]
    return out


UNIVERSE_MIN_VOLUME = 10_000.0          # trailing 13-week traded volume (USD) to enter the ranking universe


def top_sets(pnl13, vol13, accounts, weeks):
    """Per week: boolean matrix of the trailing 13-week top 1% (ties by account id), and universe sizes.

    Universe U_w: trailing 13-week volume >= UNIVERSE_MIN_VOLUME. Top_w: the first ceil(1% |U_w|) accounts of U_w by
    trailing 13-week mtm pnl (descending; ties by account id ascending), keeping only pnl > 0."""
    n_acc, n_w = pnl13.shape
    top = np.zeros((n_acc, n_w), dtype=bool)
    usize = np.zeros(n_w, dtype=int)
    order_id = np.argsort(np.argsort(np.asarray(accounts)))
    for w in weeks:
        u = np.where(vol13[:, w] >= UNIVERSE_MIN_VOLUME)[0]
        usize[w] = len(u)
        if len(u) == 0:
            continue
        k = int(math.ceil(TOP_SHARE * len(u)))
        o = np.lexsort((order_id[u], -pnl13[u, w]))[:k]
        sel = u[o]
        sel = sel[pnl13[sel, w] > 0]
        top[sel, w] = True
    return top, usize


def climb_events(top, first_week=FIRST_ENTRY):
    """Point-in-time climb entries: (account index, entry week e).

    An entry at week e: the account is in Top_e and was in no Top_w for w = e-13 .. e-1 (13 weeks outside just
    before). Only e >= 25, so that those 13 weeks each have a full trailing window and the matching window
    [e-25, e-13] lies on the grid. Uses ranks up to week e only."""
    n_acc, n_w = top.shape
    out = []
    for e in range(first_week, n_w):
        prev = top[:, e - OUTSIDE:e].any(axis=1)
        for a in np.where(top[:, e] & ~prev)[0]:
            out.append((int(a), e))
    return out


def match_features(mtm, vol, cap, act, e):
    """Pre-climb behaviour over weeks [e-25, e-13] for every account, plus the first active week in [e-12, e]."""
    a, b = e - TRAIL - PRE_CLIMB + 1, e - TRAIL + 1          # [e-25, e-12) = weeks e-25 .. e-13
    n_act = act[:, a:b].sum(axis=1)
    x = np.column_stack([np.log1p(vol[:, a:b].sum(axis=1)), np.log1p(cap[:, a:b].max(axis=1)),
                         np.arcsinh(mtm[:, a:b].sum(axis=1) / 1e3), np.arcsinh(mtm[:, a:b].std(axis=1) / 1e3),
                         n_act.astype(float)])
    win = act[:, b:e + 1]
    has = win.any(axis=1)
    first = np.where(has, b + np.argmax(win, axis=1), -1)
    rows = np.arange(len(first))
    fw = np.clip(first, 0, None)
    x_new = np.column_stack([np.log1p(cap[rows, fw]), np.log1p(vol[rows, fw])])
    return n_act, x, first, x_new


def act_bucket(n_act):
    return np.searchsorted(np.asarray(ACT_BUCKETS[1:]), np.asarray(n_act), side="right")


def nearest(xc, xpool, k):
    """Indices (into xpool) and distances of the k nearest rows by z-scored Euclidean distance (pool sd)."""
    sd = xpool.std(axis=0)
    sd = np.where(sd > 0, sd, 1.0)
    d = np.sqrt((((xpool - xc) / sd) ** 2).sum(axis=1))
    o = np.argsort(d, kind="stable")[:k]
    return o, d[o]


def matched_controls(events, top, vol13, mtm, vol, cap, act, k=K_MATCH):
    """K nearest non-climbers per event, with replacement across events.

    Pool at entry week e: accounts in the ranking universe U_e (trailing 13-week volume >= the floor), in no Top_w for
    w = e-13 .. e, other than the climber. Seasoned climbers (>= 1 active week in [e-25, e-13]): same active-week
    stratum (0, 1-3, 4-8, 9-13), nearest on z-scored [log1p volume, log1p max capital, asinh(pnl / 1k),
    asinh(sd of weekly pnl / 1k), active weeks] of [e-25, e-13]. New climbers (no activity there): same first active
    week s in [e-12, e], nearest on [log1p max capital, log1p volume] of week s. Information up to week e only."""
    out = []
    by_week = {}
    for a, e in events:
        by_week.setdefault(e, []).append(a)
    for e, accs in sorted(by_week.items()):
        n_act, x, first, x_new = match_features(mtm, vol, cap, act, e)
        bucket = act_bucket(n_act)
        pool = (vol13[:, e] >= UNIVERSE_MIN_VOLUME) & ~top[:, e - OUTSIDE:e + 1].any(axis=1)
        for a in accs:
            if n_act[a] > 0:
                cand = np.where(pool & (bucket == bucket[a]) & (n_act > 0))[0]
                kind, xc, xp = "seasoned", x[a], x
            else:
                cand = np.where(pool & (n_act == 0) & (first == first[a]))[0]
                kind, xc, xp = "new", x_new[a], x_new
            cand = cand[cand != a]
            if len(cand) == 0:
                out.append((a, e, kind, -1, 0, np.nan, 0))
                continue
            o, d = nearest(xc, xp[cand], k)
            for r, (j, dist) in enumerate(zip(cand[o], d)):
                out.append((a, e, kind, int(j), r + 1, float(dist), len(cand)))
    return out
