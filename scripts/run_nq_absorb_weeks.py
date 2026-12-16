"""R559 nq_absorb_conf_v1 (experiments/nq_absorb_conf_v1/PREREG.md): R558's absorption fade on nine 2026 NQ weeks
never read by the lab, and a walk-forward optimisation of its knobs.

The detection, trade and cell code is R558's runner (`scripts/run_nq_absorb.py`, sha pinned in the PREREG),
imported unchanged. This wrapper only: loads each week, splits it by instrument (a contract switch inside a week
makes separate segments, so no trade spans two contracts), sets R558's WARMUP to 12 h after each segment's first
trade, pools events over weeks, and decides.

Confirmation (primary): R558's primary cell (W 10 s, 99th percentile), all events, 15 minutes, MNQ 1x: n >= 20, net
>= 0.5 bp, net t with errors clustered by day >= 2.24, and a sign flip of whole days on the net (null: break-even)
p <= 0.0125; PROMISING if at least 3 of the other 5 band cells
have net > 0 at 15 minutes, FRAGILE if fewer.
Optimisation (secondary, walk-forward): 54 configurations (6 cells x 3 horizons x 3 side sets), the best net t (n >=
20) on the first five weeks is read once on the last four: VALIDATES if net >= 0.5 bp, day-clustered t >= 1.96 and
the day-blocked flip p on the net <= 0.025.

usage: python scripts/run_nq_absorb_weeks.py [--count-only]
"""
import argparse
import hashlib
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

_spec = importlib.util.spec_from_file_location("rna", ROOT / "scripts" / "run_nq_absorb.py")
rna = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rna)

EXP = ROOT / "experiments" / "nq_absorb_conf_v1"
PRE = EXP / "PREREG.md"
DATA = ROOT / "data" / "databento" / "nq_tbbo"
WEEKS = ("2026-01-05", "2026-02-02", "2026-03-02", "2026-04-13", "2026-05-11",
         "2026-06-22", "2026-07-20", "2026-08-17", "2026-09-28")   # 2026-10-26 dropped: PREREG, budget
TRAIN = WEEKS[:5]
H = 15
SIDES = ("all", "long", "short")
BAR_NET_BP, T_MIN, P_DAY, N_MIN, ROBUST_MIN = 0.5, 2.24, 0.0125, 20, 3
VAL_T, VAL_P = 1.96, 0.025
FLIPS, SEED = 20000, 559
MIN_SEG_TRADES = 1000         # a contract segment with fewer prints is dropped (a stray print of another contract)
P_WEEK = 0.05                 # exact sign flip of whole weeks (2^9 = 512 patterns), a co-requirement of the gate
NS_LO, NS_HI = 1.7e18, 2.0e18  # 2023-11 .. 2033-05 in ns: a guard against a parser returning us or ms


def week_file(monday):
    end = (pd.Timestamp(monday) + pd.Timedelta(days=5)).strftime("%Y-%m-%d")
    return DATA / f"GLBX.MDP3_NQ.v.0_tbbo_{monday}T000000Z_{end}T000000Z.csv.zst"


def segments(raw):
    """Split one week's raw tbbo frame by instrument_id into time-ordered segments, each prepared by R558's prep()."""
    out = []
    for iid, g in raw.groupby("instrument_id", sort=False):
        if len(g) < MIN_SEG_TRADES:
            continue
        d = rna.prep(g.drop(columns="instrument_id"))
        if len(d) < MIN_SEG_TRADES:                       # prep drops prints with no aggressor side
            continue
        if not d.ns.between(NS_LO, NS_HI).all():
            raise SystemExit(f"instrument {iid}: timestamps are not nanoseconds since 1970 (pandas parsed another unit)")
        out.append((int(iid), d))
    return sorted(out, key=lambda x: x[1].ns.iloc[0])


def load_week(monday):
    raw = pd.read_csv(week_file(monday), compression="zstd",
                      usecols=["ts_event", "instrument_id", "side", "price", "size", "bid_px_00", "ask_px_00",
                               "bid_sz_00", "ask_sz_00"])
    return segments(raw)


def segment_events(d, win, pct, with_nodes=False, with_trades=True):
    """R558's events and trades on one segment, with WARMUP 12 h after the segment's first print."""
    rna.WARMUP = pd.Timestamp(int(d.ns.iloc[0]), tz="UTC") + pd.Timedelta(hours=12)
    ev, q = rna.events(d, win, pct)
    if with_trades:
        ev = pd.concat([ev, rna.trade(d, ev)], axis=1)
    ev["q"] = q
    if with_nodes:
        ev["at_hvn"], ev["hvn_dist_ticks"] = rna.hvn_flags(d, ev)
    return ev


def day_flip_p(x, day, two_sided=False, flips=FLIPS, seed=SEED):
    """p of mean(x) under random signs drawn per day (all trades of a day flip together), one-sided by default."""
    x = np.asarray(x, float)
    if len(x) < 2:
        return np.nan
    codes, uniq = pd.factorize(pd.Series(day))
    s = np.random.default_rng(seed).choice((-1.0, 1.0), size=(flips, len(uniq)))
    sums = s @ np.bincount(codes, weights=x, minlength=len(uniq))
    m, obs = sums / len(x), x.mean()
    hit = (np.abs(m) >= abs(obs) - 1e-12) if two_sided else (m >= obs - 1e-12)
    return float((1 + hit.sum()) / (flips + 1))


def week_flip_p(x, week):
    """Exact one-sided p of the summed x under every sign pattern of whole weeks (the observed pattern included)."""
    x = np.asarray(x, float)
    if len(x) < 2:
        return np.nan
    codes, uniq = pd.factorize(pd.Series(week))
    sums = np.bincount(codes, weights=x, minlength=len(uniq))
    w = len(uniq)
    signs = 1.0 - 2.0 * ((np.arange(2 ** w)[:, None] >> np.arange(w)) & 1)
    return float(((signs @ sums) >= sums.sum() - 1e-9).mean())


def side_mask(ev, side):
    return {"all": ev.dirn != 0, "long": ev.dirn == 1, "short": ev.dirn == -1}[side]


def measure(ev, h, side="all", k=1):
    """R558's cell() at MNQ fees and k x cost, plus the day-blocked flips (net: the gate; gross: reported) and the
    day-clustered net t."""
    g = ev[side_mask(ev, side).values]
    c = rna.cell(g, h, rna.FEE_PTS["MNQ"], k)
    g = g[g[f"ok_{h}"]]
    bp = 1e4 / g.mid_in.values
    gross = g[f"gross_{h}"].values * bp
    net = (g[f"gross_{h}"].values - k * (g[f"gross_{h}"].values - g[f"touch_{h}"].values)
           - k * rna.FEE_PTS["MNQ"]) * bp
    day = pd.to_datetime(g.entry_ns.values, utc=True).date
    c["day_flip_p"] = day_flip_p(net, day)
    c["day_flip_p_gross"] = day_flip_p(gross, day)
    c["week_flip_p"] = week_flip_p(net, g.week.values) if "week" in g else np.nan
    c["weeks"] = g.week.nunique() if "week" in g else np.nan
    se = rna.day_se(net, day)
    c["net_t_day"] = (net.mean() / se) if len(net) > 1 and se > 0 else np.nan
    c["days"] = len(set(day))
    return c


def decide(prim, votes):
    """prim: (n, net_bp, day-clustered net t, day flip p on the net, week flip p on the net) for the primary at 15
    minutes; votes: band cells with net > 0. A NaN t (no events) reads NULL."""
    n, net, t, p, pw = prim
    if n >= N_MIN and net >= BAR_NET_BP and t >= T_MIN and p <= P_DAY and pw <= P_WEEK:
        return "PROMISING" if votes >= ROBUST_MIN else "FRAGILE"
    if net <= 0 or not t >= 1.0:
        return "NULL"
    return "WEAK"


def select(train):
    """train: rows (win_s, pct, h, side, n, net_bp, net_t_day). The configuration with the largest day-clustered net
    t among n >= N_MIN; ties go to the earlier row. None if no row qualifies."""
    ok = [r for r in train if r["n"] >= N_MIN and np.isfinite(r["net_t_day"])]
    if not ok:
        return None
    best = ok[0]
    for r in ok[1:]:
        if r["net_t_day"] > best["net_t_day"]:
            best = r
    return best


def validates(c):
    return bool(c["n"] >= N_MIN and c["net_bp"] >= BAR_NET_BP and c["net_t_day"] >= VAL_T and c["day_flip_p"] <= VAL_P)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pinned():
    """{path: sha256} from the PREREG's table rows whose last cell is a 64-hex hash."""
    out = {}
    for line in PRE.read_text().splitlines():
        if line.startswith("|"):
            cells = [c.strip(" `") for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and len(cells[-1]) == 64 and all(ch in "0123456789abcdef" for ch in cells[-1]):
                out[cells[0]] = cells[-1]
    return out


def needed():
    return [f"scripts/{Path(__file__).name}", "scripts/run_nq_absorb.py", "tests/test_run_nq_absorb_weeks.py"] + \
        [str(week_file(w).relative_to(ROOT)) for w in WEEKS]


def check_pins():
    pins = pinned()
    for rel in needed():
        if pins.get(rel) != sha(ROOT / rel):
            raise SystemExit(f"sha256 differs from the PREREG: {rel}")


def summarise(ev):
    """Every cell x part x horizon x side (x cost 1-3 on all weeks), plus at/off an HVN node for the primary."""
    rows = []
    for win, pct in rna.FAMILY:
        e = ev[(ev.win_s == win) & (ev.pct == pct)]
        for part, m in (("all_weeks", e.week.notna()), ("train", e.week.isin(TRAIN)), ("validate", ~e.week.isin(TRAIN))):
            for h in rna.HORIZONS:
                for side in SIDES:
                    for k in (1, 2, 3):
                        if k > 1 and part != "all_weeks":
                            continue
                        rows.append({"win_s": win, "pct": pct, "part": part, "horizon_min": h, "side": side,
                                     "cost_x": k, **measure(e[m.values], h, side, k)})
    p = ev[(ev.win_s == rna.PRIMARY[0]) & (ev.pct == rna.PRIMARY[1])]
    for name, m in (("at_hvn", p.at_hvn.astype(bool)), ("off_hvn", ~p.at_hvn.astype(bool))):
        rows.append({"win_s": rna.PRIMARY[0], "pct": rna.PRIMARY[1], "part": "all_weeks", "horizon_min": H,
                     "side": name, "cost_x": 1, **measure(p[m.values], H)})
    return pd.DataFrame(rows)


def breakdown(ev):
    """The primary at 15 minutes, all events, MNQ 1x: tables by week and by day, the best week's and best day's share of
    the summed net, the number of weeks with a positive mean, and the gate's numbers with the best week left out."""
    p = ev[(ev.win_s == rna.PRIMARY[0]) & (ev.pct == rna.PRIMARY[1])]
    g = p[p[f"ok_{H}"].astype(bool)].copy()
    info = {k: np.nan for k in ("total_net_sum", "best_week", "best_week_share", "best_day", "best_day_share",
                                "weeks_positive", "without_best_week_n", "without_best_week_net_bp",
                                "without_best_week_t_day")}
    if g.empty:
        return pd.DataFrame(), pd.DataFrame(), info
    g["net"] = (g[f"touch_{H}"] - rna.FEE_PTS["MNQ"]) * 1e4 / g.mid_in
    g["gross"] = g[f"gross_{H}"] * 1e4 / g.mid_in
    g["day"] = pd.to_datetime(g.entry_ns, utc=True).dt.date.astype(str)
    agg = dict(n=("net", "size"), net_bp=("net", "mean"), net_sum=("net", "sum"), gross_bp=("gross", "mean"))
    by_week = g.groupby("week").agg(days=("day", "nunique"), **agg).reset_index()
    by_day = g.groupby(["week", "day"]).agg(**agg).reset_index()
    total = float(g.net.sum())
    bw, bd = by_week.loc[by_week.net_sum.idxmax()], by_day.loc[by_day.net_sum.idxmax()]
    rest = measure(p[(p.week != bw.week).values], H)
    info.update({"total_net_sum": total, "best_week": bw.week, "best_day": bd.day,
                 "best_week_share": float(bw.net_sum) / total if total > 0 else np.nan,
                 "best_day_share": float(bd.net_sum) / total if total > 0 else np.nan,
                 "weeks_positive": int((by_week.net_bp > 0).sum()), "without_best_week_n": rest["n"],
                 "without_best_week_net_bp": rest["net_bp"], "without_best_week_t_day": rest["net_t_day"]})
    return by_week, by_day, info


def verdicts(s):
    """(confirmation verdict, band votes, primary row, chosen training row or None, its validation row or None)."""
    a1 = s[(s.part == "all_weeks") & (s.cost_x == 1) & (s.side == "all") & (s.horizon_min == H)]
    is_p = (a1.win_s == rna.PRIMARY[0]) & (a1.pct == rna.PRIMARY[1])
    pr = a1[is_p].iloc[0]
    votes = int((a1[~is_p].net_bp > 0).sum())
    v = decide((int(pr.n), float(pr.net_bp), float(pr.net_t_day), float(pr.day_flip_p), float(pr.week_flip_p)), votes)
    best = select(s[(s.part == "train") & (s.cost_x == 1)].to_dict("records"))
    if best is None:
        return v, votes, pr, None, None
    va = s[(s.part == "validate") & (s.cost_x == 1) & (s.win_s == best["win_s"]) & (s.pct == best["pct"])
           & (s.horizon_min == best["horizon_min"]) & (s.side == best["side"])].iloc[0]
    return v, votes, pr, best, va


def run_all(count_only=False):
    rows = []
    for w in WEEKS:
        segs = load_week(w)
        for iid, d in segs:
            for win, pct in rna.FAMILY:
                ev = segment_events(d, win, pct, with_nodes=(not count_only and (win, pct) == rna.PRIMARY),
                                    with_trades=not count_only)
                ev["week"], ev["instrument_id"], ev["win_s"], ev["pct"] = w, iid, win, pct
                rows.append(ev)
        print(f"week {w}: segments {[(i, len(d)) for i, d in segs]}", flush=True)
    return pd.concat(rows, ignore_index=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--count-only", action="store_true")
    a = ap.parse_args(argv)
    if a.count_only:
        if (EXP / "PREREG.sha256").exists():
            raise SystemExit("frozen: --count-only is a pre-freeze design step")
        ev = run_all(count_only=True)
        print(ev.groupby(["win_s", "pct"]).size().to_string())
        p = ev[(ev.win_s == rna.PRIMARY[0]) & (ev.pct == rna.PRIMARY[1])]
        print(p.groupby("week").size().to_string())
        return
    prereg.verify(PRE)
    check_pins()
    ev = run_all()
    (EXP / "results").mkdir(exist_ok=True)
    ev.to_csv(EXP / "results" / "events.csv", index=False, lineterminator="\n", float_format="%.6f")
    s = summarise(ev)
    s.to_csv(EXP / "results" / "summary.csv", index=False, lineterminator="\n", float_format="%.4f")
    v, votes, pr, best, va = verdicts(s)
    by_week, by_day, info = breakdown(ev)
    by_week.to_csv(EXP / "results" / "by_week.csv", index=False, lineterminator="\n", float_format="%.4f")
    by_day.to_csv(EXP / "results" / "by_day.csv", index=False, lineterminator="\n", float_format="%.4f")
    pd.set_option("display.width", 250)
    print(by_week.round(3).to_string(index=False))
    print(by_day.round(3).to_string(index=False))
    print("breakdown: " + ", ".join(f"{k} {v:.3f}" if isinstance(v, float) else f"{k} {v}" for k, v in info.items()))
    print(s[(s.part == "all_weeks") & (s.cost_x == 1) & (s.side == "all")].round(3).to_string(index=False))
    print(f"\nconfirmation (W {rna.PRIMARY[0]} s, pct {rna.PRIMARY[1]}, all, {H} min, MNQ 1x): n {int(pr.n)} "
          f"net {pr.net_bp:.3f} bp day-clustered t {pr.net_t_day:.2f} (iid {pr.net_t:.2f}) day-flip p on net "
          f"{pr.day_flip_p:.4f} (gross {pr.day_flip_p_gross:.4f}), week-flip p {pr.week_flip_p:.4f}, band {votes}/5 -> {v}")
    if best is None:
        print("optimisation: no configuration with n >= 20 on the training weeks")
        return
    print(f"optimisation: chosen on {TRAIN[0]}..{TRAIN[-1]}: W {best['win_s']} s pct {best['pct']} "
          f"{best['horizon_min']} min {best['side']} (train n {best['n']} net {best['net_bp']:.3f} day t "
          f"{best['net_t_day']:.2f}); validation n {int(va.n)} net {va.net_bp:.3f} bp day t {va.net_t_day:.2f} "
          f"day-flip p {va.day_flip_p:.4f} -> {'VALIDATES' if validates(va) else 'FAILS'}")

if __name__ == "__main__":
    main()
