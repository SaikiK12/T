"""R866 x_hometoken_v1: home-venue token funding premium (HOMETOKEN, M1261, MENDELEEV2's K38). Modes:
  power - before the freeze: counts and dispersion of the planned series only (no mean or t is printed or written);
  run   - once, after the freeze: verifies PREREG.sha256 and refuses a second read (results/.read_started).

T1 (decisive): token-day home-venue funding minus (a) the same token's funding on the reference venues (Binance, OKX;
the home venue excluded) and (b) the median funding of the home venue's other top-20 coins by trailing 30-day volume;
pooled over the instances with a token- and week-clustered t (lab/hometoken.py). T2: short home perp hedged by spot
(owner book: HL spot for HYPE, OKX spot for LIT and DYDX) or by the OKX perp (premium capture, descriptive), through
STAKEALTS' frozen replay (scripts/run_x_stakealts.py simulate, imported unchanged). T3: dated buyback and points events.
Data rule: funding and bars filtered hour/day < 2026-10-01 inside pyarrow (never load-then-drop).
Usage: OMP_NUM_THREADS=1 python scripts/run_x_hometoken.py power|run
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import hometoken as ht  # noqa: E402
from lab import prereg  # noqa: E402
from lab import yieldtri as yt  # noqa: E402
import run_x_stakealts as sa  # noqa: E402  (R872's frozen replay, read-only import)

LANE = ROOT / "experiments" / "x_hometoken_v1"
RES = LANE / "results"
CUT_MS = 1_790_812_800_000                  # 2026-10-01 00:00 UTC
DAY_MS = 86_400_000
W0 = pd.Timestamp("2025-01-01")
W0_MS = int(W0.value // 1_000_000)
Y2026 = pd.Timestamp("2026-01-01")
FUND = ROOT / "data/allvenue_funding/panel_funding_hourly.parquet"
BARS = ROOT / "data/allvenue_funding/panel_bars_daily.parquet"
GUARD = ROOT / "data/allvenue_funding/panel_identity_guard.csv"

INSTANCES = [("HYPEUSDT", "hyperliquid"), ("LITUSDT", "lighter"), ("DYDXUSDT", "dydx"), ("BNBUSDT", "binance")]
REF_VENUES = ("binance", "okx")
TOPK, VOL_DAYS, MIN_HOURS, MIN_DID = 20, 30, 20, 5
TRADFI = {"XAU", "XAG", "XPT", "XPD", "PAXG", "XAUT", "SPX", "QQQ", "SPY", "AAPL", "COIN", "CRCL", "HOOD", "MSTR",
          "NVDA", "TSLA", "NATGAS", "CSOPSAMSUNG2L", "CSOPSKHYNIX2L", "LGELECTRONICS", "GOOGL", "AMZN", "META", "MSFT"}

# T2 costs at 1x, bp of notional per leg-side (x1/x2/x3; 2x decides). PREREG section "T2" gives the sources.
HOME_SIDE = {"hyperliquid": 7.6, "lighter": 3.0, "dydx": 7.6, "binance": 5.0}
HOME_MM = {"hyperliquid": yt.hl_maintenance(10.0), "lighter": 0.12, "dydx": 0.10, "binance": 0.005}
OKX_PERP_SIDE, OKX_SPOT_SIDE, HL_SPOT_SIDE = 5.0, 10.0, 4.0
HAZ = (0.0533, 0.4875)                      # C3 Jeffreys rate and severity (allocator v3), on all the capital
OWNER = {"HYPEUSDT": None, "LITUSDT": "okx_spot", "DYDXUSDT": "okx_spot"}   # owner book hedge legs (None = HL spot)
LEVERAGES, MULTS = (1.0, 2.0), (1.0, 2.0, 3.0)
HURDLE = sa.HURDLE                          # 0.679 bp/day of capital (after-tax Livret A)

# T3 events: (token, kind, id, date); dYdX from data/wind_down_20261223/raw/gov_proposals.json (voting end, PASSED),
# LIT from research/discovery/changelog_20261223.csv C41 (TGE, sha256 f5d8db74...). Window +-7 days (LIT: 0..+14).
EVENTS = [("DYDXUSDT", "buyback", "p225", "2025-03-11"), ("DYDXUSDT", "buyback", "p231", "2025-03-24"),
          ("DYDXUSDT", "buyback", "p304", "2025-11-07"), ("DYDXUSDT", "buyback", "p313", "2025-11-13"),
          ("DYDXUSDT", "points", "p331", "2025-12-24"), ("DYDXUSDT", "points", "p352", "2026-03-06"),
          ("DYDXUSDT", "points", "p376", "2026-04-06"), ("DYDXUSDT", "points", "p383", "2026-05-07"),
          ("DYDXUSDT", "points", "p385", "2026-06-05"), ("DYDXUSDT", "points", "p390", "2026-07-10"),
          ("LITUSDT", "points", "C41", "2025-12-30")]
EV_HALF = 7


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ms(ts) -> int:
    return int(pd.Timestamp(ts).value // 1_000_000)


def week_of(day_ms):
    return (np.asarray(day_ms) // DAY_MS + 3) // 7          # Monday-based week index (1970-01-01 was a Thursday)


# ---------------------------------------------------------------------------------------------------------- data
def guard_table():
    g = pd.read_csv(GUARD)
    return {(v, s): verdict for v, s, verdict in zip(g.venue, g.symbol, g.verdict)}


def eligible(asset: str, venue: str, symbol: str, guards) -> bool:
    if asset.startswith("X:") or not asset.endswith("USDT"):
        return False
    base = asset[:-4]
    return base not in TRADFI and guards.get((venue, symbol)) in ("pass", "ref")


def daily_funding():
    """{venue: DataFrame day x asset of bp/day} for the home and reference venues, one symbol per (venue, asset)
    (the one with the most days), days with >= 20 hourly rows; also {venue: {asset: symbol}}."""
    venues = sorted({v for _, v in INSTANCES} | set(REF_VENUES))
    t = pq.read_table(FUND, columns=["venue", "asset", "symbol", "hour", "rate_per_hour"],
                      filters=[("venue", "in", venues), ("hour", ">=", W0_MS - 40 * DAY_MS), ("hour", "<", CUT_MS)])
    t = t.filter(pc.invert(pc.match_substring(t["symbol"], ":")))
    t = t.append_column("day", pc.multiply(pc.divide(t["hour"], DAY_MS), DAY_MS))
    g = t.group_by(["venue", "asset", "symbol", "day"]).aggregate([("rate_per_hour", "mean"),
                                                                    ("rate_per_hour", "count")]).to_pandas()
    assert (g["day"] % DAY_MS == 0).all()
    n = g.groupby(["venue", "asset", "symbol"]).size().rename("nd").reset_index()
    pick = n.sort_values("nd").drop_duplicates(["venue", "asset"], keep="last")
    g = g.merge(pick[["venue", "asset", "symbol"]], on=["venue", "asset", "symbol"])
    g["f"] = np.where(g["rate_per_hour_count"] >= MIN_HOURS, g["rate_per_hour_mean"] * 24.0 * 1e4, np.nan)
    out = {v: x.pivot(index="day", columns="asset", values="f").sort_index() for v, x in g.groupby("venue")}
    syms = {v: dict(zip(x.asset, x.symbol)) for v, x in pick.groupby("venue")}
    return out, syms


def trailing_volume(venues):
    b = pq.read_table(BARS, columns=["venue", "asset", "symbol", "day", "close", "volume", "kind"],
                      filters=[("venue", "in", sorted(venues)), ("kind", "==", "perp"),
                               ("day", ">=", W0_MS - 40 * DAY_MS), ("day", "<", CUT_MS)]).to_pandas()
    b = b[~b.symbol.str.contains(":")]
    b["usd"] = b.volume * b.close
    out = {}
    for v, x in b.groupby("venue"):
        p = x.pivot_table(index="day", columns="asset", values="usd", aggfunc="sum").sort_index()
        out[v] = p.rolling(VOL_DAYS, min_periods=10).mean().shift(1)    # through day d-1: point in time
    return out


def t1_panel():
    fd, syms = daily_funding()
    guards = guard_table()
    vol = trailing_volume({v for _, v in INSTANCES})
    rows = []
    for tok, home in INSTANCES:
        fh = fd[home]
        refs = [v for v in REF_VENUES if v != home]
        fr_tok = pd.concat([fd[v][tok] for v in refs if tok in fd[v]], axis=1).mean(axis=1)
        elig = [a for a in fh.columns if a != tok and a in syms[home] and eligible(a, home, syms[home][a], guards)]
        vh = vol[home].reindex(columns=elig)
        ref_all = {v: fd[v] for v in refs}
        days = fh.index[(fh.index >= W0_MS) & (fh.index < CUT_MS)]
        for d in days:
            f_home = fh.at[d, tok] if tok in fh.columns else np.nan
            f_ref = fr_tok.get(d, np.nan)
            if not np.isfinite(f_home) or not np.isfinite(f_ref):
                continue
            fv = fh.loc[d, elig]
            tv = vh.loc[d] if d in vh.index else pd.Series(dtype=float)
            cand = tv[np.isfinite(tv) & np.isfinite(fv.reindex(tv.index))].sort_values(ascending=False)
            top = list(cand.index[:TOPK])
            med = float(np.median(fv[top])) if len(top) >= TOPK // 2 else np.nan
            gaps = []
            for c in top:
                rc = [ref_all[v].at[d, c] for v in refs if c in ref_all[v].columns and d in ref_all[v].index]
                rc = [x for x in rc if np.isfinite(x)]
                if rc:
                    gaps.append(fv[c] - float(np.mean(rc)))
            did_med = float(np.median(gaps)) if len(gaps) >= MIN_DID else np.nan
            rows.append({"token": tok, "home": home, "day": int(d), "f_home": f_home, "f_ref": f_ref,
                         "n_ref": int(sum(np.isfinite(fd[v].at[d, tok]) for v in refs
                                          if tok in fd[v].columns and d in fd[v].index)),
                         "y_a": f_home - f_ref, "med20": med, "n20": len(top), "y_b": f_home - med,
                         "did_med": did_med, "n_did": len(gaps), "y_did": (f_home - f_ref) - did_med})
    p = pd.DataFrame(rows)
    p["date"] = pd.to_datetime(p.day, unit="ms")
    p["week"] = week_of(p.day)
    return p, syms


def bars_of(venue, asset, kind):
    b = pq.read_table(BARS, columns=["venue", "asset", "symbol", "day", "open", "high", "close", "kind"],
                      filters=[("venue", "==", venue), ("asset", "==", asset), ("kind", "==", kind),
                               ("day", ">=", W0_MS), ("day", "<", CUT_MS)]).to_pandas()
    b = b[~b.symbol.str.contains(":")]
    if b.empty:
        return b
    b = b[b.symbol == b.symbol.value_counts().idxmax()]
    return b.drop_duplicates("day").set_index("day").sort_index()


def ftt_crash():
    """FTT's fall at FTX's failure: Binance FTT perp close 2022-11-05 -> close 2022-11-14 (price fact, not funding)."""
    b = pq.read_table(BARS, columns=["venue", "asset", "symbol", "day", "close", "kind"],
                      filters=[("venue", "==", "binance"), ("asset", "==", "FTTUSDT"), ("kind", "==", "perp"),
                               ("day", ">=", ms("2022-11-05")), ("day", "<=", ms("2022-11-14"))]).to_pandas()
    b = b.set_index("day").sort_index()
    c0, c1 = float(b.close.iloc[0]), float(b.close.iloc[-1])
    return {"close_2022_11_05": c0, "close_2022_11_14": c1, "crash": round(1.0 - c1 / c0, 4),
            "days": [str(pd.to_datetime(b.index[0], unit="ms").date()), str(pd.to_datetime(b.index[-1], unit="ms").date())]}


def t2_frame(tok, home, hedge, fd, start_ms):
    """Daily rows for one instance. Price rule (power step, before the freeze): every leg marks on the token's OKX
    perp bars (liquid global mark; dYdX's DYDX trade candles carry stale prints, e.g. open 0.12 vs 0.337 on
    2025-10-11), so the basis term is 0 as in STAKEALTS' S-B; band and liquidation checks use the OKX high/close.
    Funding to the book (bp/day of notional): f_home (spot hedge) or f_home - f_okx (OKX perp long)."""
    p = bars_of("okx", tok, "perp")
    df = pd.DataFrame(index=p.index)
    df["perp"] = np.log(p.close / p.open) * 1e4
    df["xc"] = p.close / p.open - 1.0
    df["xh"] = p.high / p.open - 1.0
    df["spot"] = df["perp"]
    f_home = fd[home][tok].reindex(df.index)
    if hedge == "okx_spot":                      # the spot hedge exists from the day after OKX spot's first bar
        s = bars_of("okx_spot", tok, "spot")
        start_ms = max(start_ms, int(s.index.min()) + DAY_MS)
    df["f"] = f_home if hedge in ("hl_spot", "okx_spot") else f_home - fd["okx"][tok].reindex(df.index)
    df = df[(df.index >= start_ms) & (df.index < CUT_MS)].dropna()
    df["date"] = pd.to_datetime(df.index, unit="ms")
    df["month"] = df.date.dt.strftime("%Y-%m")
    return df


def run_instance(df, home, hedge, L, mult, crash):
    if df.empty:
        return pd.DataFrame()
    mm = HOME_MM[home]
    perp_side = HOME_SIDE[home]
    stake = {m: 0.0 for m in set(df.month)}
    months = sorted(set(df.month))
    if hedge in ("hl_spot", "okx_spot"):
        side = HL_SPOT_SIDE if hedge == "hl_spot" else OKX_SPOT_SIDE
        tr = 0.0 if hedge == "hl_spot" else sa.transfer_bp(L, mult)
        haz = [(HAZ[0], HAZ[1], lambda n, L_: 1.0), (HAZ[0], HAZ[1] * crash, lambda n, L_: n)]
        return sa.simulate(df, stake, L, mult, mm, side, perp_side, haz, transfer_day=tr, months=months)
    r = sa.simulate(df, stake, L, mult, mm, OKX_PERP_SIDE, perp_side, [], transfer_day=sa.transfer_bp(L, mult),
                    months=months)
    k = ht.perp_perp_share(L) / yt.notional_share(L)
    n = ht.perp_perp_share(L)
    hz = yt.hazard_bp_day(HAZ[0], HAZ[1], 1.0) + ht.wrongway_bp_day(HAZ[0], HAZ[1], crash, n)
    for c in ("basis", "funding", "gross", "liq_pnl", "event_cost"):
        r[c] = r[c] * k
    r["hazard"] = hz
    r["net"] = r.gross + r.liq_pnl - r.event_cost - r.transfer - r.hazard
    return r


def owner_book(fd, starts, L, mult, crash):
    parts = []
    for tok, hedge in (("HYPEUSDT", "hl_spot"), ("LITUSDT", "okx_spot"), ("DYDXUSDT", "okx_spot")):
        home = dict(INSTANCES)[tok]
        r = run_instance(t2_frame(tok, home, hedge, fd, starts[tok]), home, hedge, L, mult, crash)
        if len(r):
            r["token"] = tok
            parts.append(r)
    allr = pd.concat(parts)
    bk = allr.groupby("day").agg(net=("net", "mean"), k=("token", "size")).reset_index()
    bk["date"] = pd.to_datetime(bk.day, unit="ms")
    bk["month"] = bk.date.dt.strftime("%Y-%m")
    return bk, allr


# ---------------------------------------------------------------------------------------------------------- stats
def tw(p, col, since=None):
    z = p if since is None else p[p.date >= since]
    r = ht.twoway_cluster_t(z[col].to_numpy(), z.token.to_numpy(), z.week.to_numpy())
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}


def se_only(s):
    return {k: v for k, v in s.items() if k not in ("mean", "t")}


def starts_from(p):
    return {tok: int(g.day.min()) for tok, g in p.groupby("token")}


def power():
    p, syms = t1_panel()
    out = {"label": "power before the freeze: counts and dispersion only, no mean or t computed for output",
           "hurdle_bp": HURDLE, "rule": "t >= 2 one-sided; MDE80 = (2 + 0.8416) x SE"}
    out["counts"] = {tok: {"days": int(len(g)), "first": str(g.date.min().date()), "last": str(g.date.max().date()),
                           "days_2026": int((g.date >= Y2026).sum()), "n20_min": int(g.n20.min()),
                           "days_b": int(g.y_b.notna().sum()), "days_did": int(g.y_did.notna().sum()),
                           "ref_venues_mean": round(float(g.n_ref.mean()), 3)} for tok, g in p.groupby("token")}
    out["symbols"] = {tok: {v: syms[v].get(tok) for v in sorted(syms)} for tok, _ in INSTANCES}
    for col in ("y_a", "y_b", "y_did"):
        s = se_only(tw(p, col))
        s["mde80_bp_day"] = round(ht.mde80(s["se"]), 4)
        out[f"T1_{col}"] = s
        s26 = se_only(tw(p, col, Y2026))
        s26["mde80_bp_day"] = round(ht.mde80(s26["se"]), 4)
        out[f"T1_{col}_2026"] = s26
    out["T1_counts_only_K38"] = {"sigma": 8, "n": 1500, "deff": 10,
                                 "mde80_bp_day": round(ht.mde80(8 * (10 / 1500) ** 0.5, crit=1.96), 4), "crit": 1.96}
    crash = ftt_crash()
    out["ftt_crash"] = crash
    fd, _ = daily_funding()
    st = starts_from(p)
    for L in LEVERAGES:
        bk, _ = owner_book(fd, st, L, 2.0, crash["crash"])
        s = se_only(sa.nwstats(bk, minus=HURDLE))
        s["mde80_bp_day"] = round(yt.mde80(s["se"]), 4)
        out[f"T2_owner_L{int(L)}_2x"] = s
        s26 = se_only(sa.nwstats(bk, minus=HURDLE, since=Y2026))
        out[f"T2_owner_L{int(L)}_2x_2026"] = s26
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out, indent=1, default=str))


def run():
    sha = prereg.verify(LANE / "PREREG.md")
    RES.mkdir(parents=True, exist_ok=True)
    flag = RES / ".read_started"
    if flag.exists():
        raise SystemExit("results/.read_started exists: the frozen read already started; a rerun is a new lane")
    flag.write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + "\n")
    t0 = time.time()
    pw = json.loads((LANE / "power.json").read_text())
    L_MAIN = 1.0                                # power.json: L 1 has the smaller T2 MDE80 (0.88 vs 6.78)
    p, syms = t1_panel()
    p.to_csv(RES / "t1_daily.csv", index=False)
    res = {"prereg_sha256": sha, "script_sha256": sha_file(Path(__file__)), "lab_hometoken_sha256":
           sha_file(ROOT / "lab/hometoken.py"), "stakealts_sha256": sha_file(ROOT / "scripts/run_x_stakealts.py"),
           "lab_yieldtri_sha256": sha_file(ROOT / "lab/yieldtri.py"), "hurdle_bp": HURDLE, "cells": []}
    cells = res["cells"]

    def cell(test, label, stats, decisive=False):
        cells.append({"test": test, "label": label, "decisive": decisive, **stats})

    # T1
    for col in ("y_a", "y_b", "y_did"):
        cell("T1", f"{col} pooled", tw(p, col), decisive=col in ("y_a", "y_b"))
        cell("T1", f"{col} pooled 2026", tw(p, col, Y2026))
        for tok, g in p.groupby("token"):
            n, mu, t = sa.newey_west_t(g.set_index("day")[col].reindex(
                range(int(g.day.min()), int(g.day.max()) + DAY_MS, DAY_MS)).to_numpy(), sa.NW_LAG)
            cell("T1", f"{col} {tok}", {"n": n, "mean": round(mu, 4), "t_nw": round(t, 4)})
    a = [c for c in cells if c["label"] == "y_a pooled"][0]
    b = [c for c in cells if c["label"] == "y_b pooled"][0]
    t1_pass = a["mean"] > 0 and a["t"] >= 2 and b["mean"] > 0 and b["t"] >= 2
    t1_fail = (a["mean"] <= 0 and b["mean"] <= 0) or (a["t"] <= -2 or b["t"] <= -2)
    res["T1_verdict"] = "PASS" if t1_pass else ("FAIL" if t1_fail else "NULL")
    # T2
    crash = pw["ftt_crash"]["crash"]
    fd, _ = daily_funding()
    st = starts_from(p)
    t2 = {}
    for L in LEVERAGES:
        for mult in MULTS:
            bk, allr = owner_book(fd, st, L, mult, crash)
            s = sa.nwstats(bk)
            sh = sa.nwstats(bk, minus=HURDLE)
            s26 = sa.nwstats(bk, since=Y2026)
            cell("T2", f"owner book L{int(L)} {int(mult)}x", {**s, "t_vs_H": sh["t"], "mean_2026": s26["mean"],
                                                               "se_2026": s26["se"]},
                 decisive=(L == L_MAIN and mult == 2.0))
            t2[(L, mult)] = (s, sh, s26)
            if mult == 2.0:
                comp = allr.groupby("token")[["funding", "basis", "gross", "liq_pnl", "event_cost", "transfer",
                                              "hazard", "net"]].mean().round(4)
                res[f"T2_components_L{int(L)}_2x"] = comp.to_dict(orient="index")
                res[f"T2_liquidations_L{int(L)}"] = allr.groupby("token").liquidated.sum().astype(int).to_dict()
                bk.to_csv(RES / f"t2_owner_book_L{int(L)}_2x.csv", index=False)
                for tok, g in allr.groupby("token"):
                    n, mu, t = sa.newey_west_t(g.set_index("day")["net"].reindex(
                        range(int(g.day.min()), int(g.day.max()) + DAY_MS, DAY_MS)).to_numpy(), sa.NW_LAG)
                    cell("T2", f"owner {tok} L{int(L)} 2x", {"n": n, "mean": round(mu, 4), "t_nw": round(t, 4),
                                                             "first": str(g.date.min().date())})
    for tok, home in INSTANCES:
        for L in LEVERAGES:
            df = t2_frame(tok, home, "okx_perp", fd, st[tok])
            r = run_instance(df, home, "okx_perp", L, 2.0, crash)
            n, mu, t = sa.newey_west_t(r.set_index("day")["net"].reindex(
                range(int(r.day.min()), int(r.day.max()) + DAY_MS, DAY_MS)).to_numpy(), sa.NW_LAG)
            cell("T2", f"premium capture {tok} L{int(L)} 2x", {"n": n, "mean": round(mu, 4), "t_nw": round(t, 4),
                                                              "funding": round(float(r.funding.mean()), 4),
                                                              "liquidations": int(r.liquidated.sum())})
    s, sh, s26 = t2[(L_MAIN, 2.0)]
    s3 = t2[(L_MAIN, 3.0)][0]
    t2_pass = sh["t"] >= 1.96 and s3["mean"] > HURDLE and s26["mean"] > HURDLE
    res["T2_verdict"] = "PASS" if t2_pass else ("FAIL" if sh["t"] <= -1.96 else "NULL")
    res["T2_decisive_L"] = L_MAIN
    # T3
    for tok, kind in (("DYDXUSDT", "buyback"), ("DYDXUSDT", "points"), ("LITUSDT", "points")):
        g = p[p.token == tok].copy()
        inwin = np.zeros(len(g), dtype=bool)
        for et, ek, eid, ed in EVENTS:
            if et != tok or ek != kind:
                continue
            e = ms(ed)
            lo, hi = (e, e + 14 * DAY_MS) if eid == "C41" else (e - EV_HALF * DAY_MS, e + EV_HALF * DAY_MS)
            inwin |= (g.day.to_numpy() >= lo) & (g.day.to_numpy() <= hi)
        for col in ("y_a", "y_b"):
            gi, go = g[inwin], g[~inwin]
            ri = ht.twoway_cluster_t(gi[col].to_numpy(), gi.week.to_numpy(), gi.week.to_numpy())
            ro = ht.twoway_cluster_t(go[col].to_numpy(), go.week.to_numpy(), go.week.to_numpy())
            diff = ri["mean"] - ro["mean"]
            se = (ri["se"] ** 2 + ro["se"] ** 2) ** 0.5
            cell("T3", f"{tok} {kind} {col}", {"n_in": ri["n"], "n_out": ro["n"], "mean_in": round(ri["mean"], 4),
                                               "mean_out": round(ro["mean"], 4), "diff": round(diff, 4),
                                               "t": round(diff / se, 4) if se == se and se > 0 else None})
    res["trials"] = len(cells)
    res["runtime_s"] = round(time.time() - t0, 1)
    res["ran_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (RES / "summary.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "cells"}, indent=1, default=str))
    for c in cells:
        print(json.dumps(c, default=str))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["power", "run"])
    a = ap.parse_args(argv)
    power() if a.mode == "power" else run()


if __name__ == "__main__":
    main()
