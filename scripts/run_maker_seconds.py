"""R544 maker_seconds_v1: R543 found that R513's resting-order saving on Kraken's thin perps rests on fills in the
first five-minute candle. Can a bot that rests its order within seconds of the decision keep them, or was the market
already through the limit at the decision (so a taker would have had the same price)?

    python scripts/run_maker_seconds.py fetch     # Kraken public executions around the 259 orders' decisions
    python scripts/run_maker_seconds.py run       # once, after the freeze and the fetch

The targets are R543's newly missed orders: filled at lat 0 and not at lat 5 (k 1, H 6 h). Every other order has the
same saving at any latency between 0 and 5 minutes, so the saving at latency l is exact: R543's lat-5 saving, plus,
for each target the bot keeps, its lat-0 saving instead. A target is kept at latency l when
  - the market was not already through its limit before the decision (the last execution in the five minutes before
    t0 is not through it), and
  - an execution strictly through the limit prints at t0 + l or later, inside the first candle [t0, t0 + 300 s).
The drop is split into parts (kept, immediate, lost, stale, no through print, no data); see `part()`.
"""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402
from scripts import pilot_kraken_orders as KX  # noqa: E402
from scripts import run_maker_latency as R543  # noqa: E402
from scripts import run_passive_kraken as R513  # noqa: E402
from scripts.run_clockflow import check_inputs  # noqa: E402

LANE = ROOT / "experiments" / "maker_seconds_v1"
R543_ROWS = ROOT / "experiments" / "maker_latency_v1" / "results" / "rows_h6.parquet"
DATA = ROOT / "data" / "kraken_mk2"
BEFORE_MS, CANDLE_MS = 300_000, R513.M5_MS
LATS_S = (0, 1, 2, 5, 10, 30, 60, 120, 299)
PRIMARY_S = 5
HALF_DROP_BP = 2.31            # half of R543's paired drop, +4.62 bp
MAX_BAD_SHARE = 0.10
MAX_PAGES = 30


def targets(rows):
    """R543's newly missed orders at k 1: filled at lat 0, not at lat 5."""
    a = rows[(rows.lat == 0) & (rows.k == 1.0)].set_index(["key", "t", "side"])
    b = rows[(rows.lat == 5) & (rows.k == 1.0)].set_index(["key", "t", "side"])
    m = a.fill & ~b.fill
    return m[m].index.to_frame(index=False)


def limits(tg, coins, mark_of):
    """Add the Kraken symbol, the half-spread and R513's limit (mark at t0 x (1 -/+ hs))."""
    tg = tg.merge(coins[["key", "kraken", "hs_bp"]], on="key")
    tg["mark"] = [mark_of(s, t) for s, t in zip(tg.kraken, tg.t)]
    sgn = np.where(tg.side == "buy", 1, -1)
    tg["limit"] = tg.mark * (1 - sgn * tg.hs_bp / 1e4)
    return tg


class NoData(Exception):
    """The API answered without an `elements` list (an error body)."""


def page_all(sym, start_ms, end_ms, get_fn=None, max_pages=MAX_PAGES, pause=None):
    """All executions in [start, end) by ascending time. Unlike the pilot's pager, a short page does not end the
    window: it ends only when no continuation token comes back, a page is empty, or a page brings no new uid.
    Returns (elements, pages, capped)."""
    get_fn = get_fn or KX.get
    pause = KX.PAUSE if pause is None else pause
    out, seen, token, pages = [], set(), "", 0
    while pages < max_pages:
        params = {"since": start_ms, "before": end_ms, "sort": "asc", "count": 1000}
        if token:
            params["continuation_token"] = token
        h = {}
        body = get_fn(sym, "executions", params, h)
        if not isinstance(body, dict) or not isinstance(body.get("elements"), list):
            raise NoData(f"{sym} {start_ms}: no elements in the answer")
        els = body["elements"]
        pages += 1
        new = [e for e in els if e["uid"] not in seen]
        seen.update(e["uid"] for e in new)
        out += new
        token = h.get("token") or ""
        if not els or not new or not token:
            return out, pages, False
        time.sleep(pause)
    return out, pages, True


def prints(elements):
    """(time ms, price, live mark) of each execution, sorted by time."""
    out = []
    for e in elements:
        x = e["event"]["Execution"]["execution"]
        out.append((int(x["timestamp"]), float(x["price"]), float(x["markPrice"]) if x.get("markPrice") else np.nan))
    return sorted(out)


def classify(side, limit, t0, px):
    """Per target: through the limit before t0 by the last print in the five minutes before (stale), the prints of
    the first candle as (seconds after t0, through the limit), and summaries."""
    thr = (lambda p: p < limit) if side == "buy" else (lambda p: p > limit)
    pre = [p for p in px if t0 - BEFORE_MS <= p[0] < t0]
    win = [((ts - t0) / 1000, thr(p)) for ts, p, _ in px if t0 <= ts < t0 + CANDLE_MS]
    tt = [sec for sec, th in win if th]
    first_win = [m for ts, _, m in px if t0 <= ts < t0 + CANDLE_MS][:1]
    return {"stale": bool(pre) and thr(pre[-1][1]), "pre_prints": len(pre), "win": win, "win_prints": len(win),
            "through_prints": len(tt), "first_through_s": min(tt) if tt else np.nan,
            "last_through_s": max(tt) if tt else np.nan,
            "live_mark_first": first_win[0] if first_win else np.nan, "no_data": False}


PARTS = ("kept", "immediate", "lost", "stale", "no_through_print", "no_data")


def part(c, lat_s):
    """Where a target lands for a bot arriving at t0 + lat_s:
    kept: a through print at or after its arrival; immediate: none after, but the last print before its arrival
    was through the limit (the order is marketable or at the top of the book on arrival); lost: neither."""
    if c.get("no_data"):
        return "no_data"
    if c["stale"]:
        return "stale"
    if c["through_prints"] == 0:
        return "no_through_print"
    if any(th and sec >= lat_s for sec, th in c["win"]):
        return "kept"
    before = [th for sec, th in c["win"] if sec < lat_s]
    if before and before[-1]:
        return "immediate"
    return "lost"


def kept(c, lat_s):
    return part(c, lat_s) == "kept"


def daily(x):
    g = x.groupby("t").mean().sort_index().to_numpy(float)
    if len(g) < 10:
        return {"days": int(len(g))}
    if np.allclose(g, g[0]):
        return {"days": int(len(g)), "mean_bp": float(g.mean()), "nw_t": float("nan"), "se_bp": 0.0}
    _, mu, t = newey_west_t(g, 5)
    return {"days": int(len(g)), "mean_bp": float(mu), "nw_t": float(t), "se_bp": float(abs(mu / t)) if t else math.nan}


def _ab(rows):
    a = rows[(rows.lat == 0) & (rows.k == 1.0)].set_index(["key", "t", "side"]).saving_bp
    b = rows[(rows.lat == 5) & (rows.k == 1.0)].set_index(["key", "t", "side"]).saving_bp
    return a, b


def curve(rows, tg, cls, parts_kept=("kept",)):
    """For each latency: the recovery against lat 5 (paired daily, NW), counting the targets in parts_kept as kept."""
    a, b = _ab(rows)
    idx = list(zip(tg.key, tg.t, tg.side))
    out = {}
    for lat in LATS_S:
        s = b.copy()
        keep = [i for i, c in zip(idx, cls) if part(c, lat) in parts_kept]
        s.loc[keep] = a.loc[keep]
        rec = (s - b).reset_index()
        out[lat] = {"kept": len(keep), "recovery": daily(rec.set_index("t").saving_bp)}
    return out


def verdict(bad_share, days):
    """A measurement lane: MEASURED unless too many targets could not be read."""
    if bad_share > MAX_BAD_SHARE:
        return "INCOMPLETE"
    if days < 30:
        return "UNREADABLE"
    return "MEASURED"


def split(rows, tg, cls, lat_s, n_boot=2000, seed=544):
    """R543's drop (lat 0 minus lat 5, per order over all orders) split by part at latency lat_s, bp and share, with
    95% intervals from a bootstrap over days. Also the stale targets' share of R513's lat-0 level (their +a), the
    second valuation of the stale part."""
    a, b = _ab(rows)
    n_day = a.groupby(level="t").size()
    keys = list(zip(tg.key, tg.t, tg.side))
    d = pd.DataFrame({"t": tg.t.to_numpy(), "drop": [a.loc[i] - b.loc[i] for i in keys],
                      "lvl": [a.loc[i] for i in keys], "part": [part(c, lat_s) for c in cls]})
    by_day = d.pivot_table(index="t", columns="part", values="drop", aggfunc="sum").reindex(
        index=n_day.index, columns=list(PARTS)).fillna(0.0)
    stale_lvl = d[d.part == "stale"].groupby("t")["lvl"].sum().reindex(n_day.index).fillna(0.0).to_numpy()
    n, tot = n_day.to_numpy(float), by_day.to_numpy()
    k = len(PARTS)

    def stat(ix):
        x = tot[ix].sum(axis=0) / n[ix].sum()
        sh = x / x.sum() if x.sum() else x * np.nan
        return np.concatenate([x, sh, [stale_lvl[ix].sum() / n[ix].sum()]])
    point = stat(np.arange(len(n)))
    rng = np.random.default_rng(seed)
    boot = np.array([stat(rng.integers(0, len(n), len(n))) for _ in range(n_boot)])
    lo, hi = np.nanpercentile(boot, 2.5, axis=0), np.nanpercentile(boot, 97.5, axis=0)
    out = {"latency_s": lat_s, "counts": d.part.value_counts().reindex(list(PARTS)).fillna(0).astype(int).to_dict()}
    for j, p_ in enumerate(PARTS):
        out[p_] = {"bp": float(point[j]), "bp_ci": [float(lo[j]), float(hi[j])], "share": float(point[k + j]),
                   "share_ci": [float(lo[k + j]), float(hi[k + j])]}
    out["stale_level_bp"] = {"bp": float(point[-1]), "bp_ci": [float(lo[-1]), float(hi[-1])]}
    out["main_part"] = next((p_ for j, p_ in enumerate(PARTS) if lo[k + j] > 0.5), None)
    return out


def load_targets():
    rows = pd.read_parquet(R543_ROWS)
    print(f"R543 receipts: {R543.check_receipts()} matched")
    coins = R513.coin_table()
    R513.check_data(coins)                 # the hourly marks behind each limit hash to their receipts, as in R543
    marks = {}

    def mark_of(sym, t):
        if sym not in marks:
            mk = pd.read_parquet(R513.DATA / "mark1h" / f"{sym}.parquet")
            marks[sym] = dict(zip(mk.t, mk.open))
        return marks[sym][t]
    return rows, limits(targets(rows), coins, mark_of)


def fetch():
    prereg.verify(LANE / "PREREG.md")
    check_inputs(LANE / "PREREG.md")
    _, tg = load_targets()
    DATA.mkdir(parents=True, exist_ok=True)
    receipts = {}
    for sym, t0 in sorted(set(zip(tg.kraken, tg.t))):
        f = DATA / f"{sym}_{t0}.json"
        if not f.exists():
            try:
                els, pages, capped = page_all(sym, t0 - BEFORE_MS, t0 + CANDLE_MS)
                rec = {"symbol": sym, "t0": int(t0), "pages": pages, "capped": capped, "no_data": False,
                       "elements": els}
            except NoData as e:
                rec = {"symbol": sym, "t0": int(t0), "pages": 0, "capped": False, "no_data": True, "error": str(e),
                       "elements": []}
            f.write_text(json.dumps(rec))
            time.sleep(KX.PAUSE)
        receipts[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
    (DATA / "receipts.json").write_text(json.dumps(receipts, indent=0, sort_keys=True))
    print(f"fetched {len(receipts)} windows for {len(tg)} targets")


def run():
    prereg.verify(LANE / "PREREG.md")
    shas = check_inputs(LANE / "PREREG.md")
    print(f"inputs: {len(shas)} matched")
    res = LANE / "results"
    if (res / "started.json").exists():
        raise SystemExit("this lane was started once already: it is read once")
    rows, tg = load_targets()
    rec = json.loads((DATA / "receipts.json").read_text())
    cls = []
    for r in tg.itertuples():
        f = DATA / f"{r.kraken}_{r.t}.json"
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != rec.get(f.name):
            raise SystemExit(f"{f.name}: missing or differs from its receipt")
        d = json.loads(f.read_text())
        if d.get("no_data"):
            c = {"stale": False, "pre_prints": 0, "win": [], "win_prints": 0, "through_prints": 0,
                 "first_through_s": np.nan, "last_through_s": np.nan, "live_mark_first": np.nan, "no_data": True}
        else:
            c = classify(r.side, r.limit, r.t, prints(d["elements"]))
        c["capped"] = bool(d["capped"])
        cls.append(c)
    res.mkdir(parents=True, exist_ok=True)
    (res / "started.json").write_text(json.dumps({"started": pd.Timestamp.utcnow().isoformat()}) + "\n")
    bad = sum(c["no_data"] or c["capped"] or c["through_prints"] == 0 for c in cls)
    out = {"targets": int(len(tg)), "windows": int(len(set(zip(tg.kraken, tg.t)))), "bad_share": bad / len(tg),
           "capped": int(sum(c["capped"] for c in cls)), "no_data": int(sum(c["no_data"] for c in cls))}
    c = pd.DataFrame([{k: v for k, v in x.items() if k != "win"} for x in cls])
    out["no_pre_print_share"] = float((c.pre_prints == 0).mean())
    out["stale_share"] = float(c.stale.mean())
    out["no_through_print_share"] = float(((c.through_prints == 0) & ~c.no_data).mean())
    out["instant_share"] = float((c.first_through_s < 1).mean())
    out["first_through_s_quantiles"] = {q: float(c.first_through_s.quantile(q)) for q in (0.1, 0.25, 0.5, 0.75, 0.9)}
    out["last_through_s_quantiles"] = {q: float(c.last_through_s.quantile(q)) for q in (0.1, 0.25, 0.5, 0.75, 0.9)}
    live = (c.live_mark_first / tg.mark.to_numpy() - 1) * 1e4
    out["live_mark_vs_hourly_bp"] = {"mean": float(live.mean()), "mean_abs": float(live.abs().mean()),
                                     "n": int(live.notna().sum())}
    out["curve_kept"] = curve(rows, tg, cls)
    out["curve_kept_or_immediate"] = curve(rows, tg, cls, ("kept", "immediate"))
    out["split"] = {lat: split(rows, tg, cls, lat) for lat in (0, PRIMARY_S, 30)}
    days = out["curve_kept"][PRIMARY_S]["recovery"].get("days", 0)
    out["primary"] = {"latency_s": PRIMARY_S, "split": out["split"][PRIMARY_S],
                      "recovery_kept": out["curve_kept"][PRIMARY_S]["recovery"],
                      "recovery_kept_or_immediate": out["curve_kept_or_immediate"][PRIMARY_S]["recovery"],
                      "verdict": verdict(out["bad_share"], days)}
    pd.concat([tg.reset_index(drop=True), c], axis=1).to_csv(res / "targets.csv", index=False, lineterminator="\n")
    (res / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out["primary"], indent=1, default=float))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "run", "targets"])
    a = ap.parse_args()
    if a.cmd == "fetch":
        fetch()
    elif a.cmd == "run":
        run()
    else:
        _, tg = load_targets()
        print(len(tg), tg.kraken.nunique(), tg.t.nunique())
