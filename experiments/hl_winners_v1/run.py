"""R560 hl_winners_v1: what the accounts that make money on Hyperliquid hold and do (WIN1). A description, see
PREREG.md. Verifies the frozen PREREG and every pinned input, then writes results/part_a.csv, part_b_picks.csv,
part_b_classes.csv and run.log.

usage: python experiments/hl_winners_v1/run.py
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from lab.prereg import sha256_file, verify  # noqa: E402

HL = ROOT / "experiments" / "copylead_data" / "hyperliquid"
OUT = HERE / "results"
LB_DAYS = ["2026-10-19", "2026-10-20", "2026-10-21", "2026-10-22", "2026-10-26", "2026-11-03", "2026-11-04",
           "2026-11-05", "2026-11-06"]
BOOK_HOURS = {"2026-10-19": "2026-10-19T10:00:00Z", "2026-10-22": "2026-10-22T02:00:00Z",
              "2026-11-03": "2026-11-03T22:00:00Z", "2026-11-06": "2026-11-06T01:00:00Z"}
PAIRS = [("2026-10-19", "2026-10-22"), ("2026-11-03", "2026-11-06"), ("2026-10-19", "2026-11-06")]
CLASSES = ["idle", "T<1", "1<=T<10", "10<=T<100", "T>=100"]
FEE_HIGH, FEE_LOW = 0.00045, -0.00003           # Hyperliquid fee page, read 2026-12-16 (PREREG B3)
LINES = []


def say(*a):
    s = " ".join(str(x) for x in a)
    LINES.append(s)
    print(s, flush=True)


def check_inputs():
    prereg = HERE / "PREREG.md"
    say("PREREG sha256", verify(prereg))
    pins = re.findall(r"^\| (experiments/\S+) \| ([0-9a-f]{64}) \|$", prereg.read_text(), flags=re.M)
    assert len(pins) >= 10, f"expected the pinned table, got {len(pins)} rows"
    for path, sha in pins:
        got = sha256_file(ROOT / path)
        if got != sha:
            raise SystemExit(f"input changed: {path} {got} != {sha}")
    say("inputs verified:", len(pins))
    return {p for p, _ in pins}


def read(path):
    return pd.read_csv(path, float_precision="round_trip")


def classify(t):
    t = np.asarray(t, dtype=float)
    out = np.select([t == 0, t < 1, t < 10, t < 100, t >= 100], CLASSES, default="nan")
    return pd.Series(out)


def spearman(x, y):
    return pd.Series(x).rank().corr(pd.Series(y).rank())


# ------------------------------------------------------------------ Part A

def part_a(lb19, lb06):
    a = lb19[lb19.accountValue >= 1e6].copy().reset_index(drop=True)
    a["T"] = a.month_vlm / a.accountValue
    a["cls"] = classify(a["T"]).values
    m = a.merge(lb06[["ethAddress", "allTime_pnl", "month_vlm", "accountValue"]].rename(
        columns={"allTime_pnl": "allTime_pnl_06", "month_vlm": "month_vlm_06", "accountValue": "av_06"}),
        on="ethAddress", how="left")
    m["found"] = m.allTime_pnl_06.notna()
    m["dpnl"] = m.allTime_pnl_06 - m.allTime_pnl
    m["roi"] = m.dpnl / m.accountValue
    f = m[m.found]
    pos_total = f.dpnl.clip(lower=0).sum()
    rows = []
    for c in CLASSES + ["all"]:
        g = m if c == "all" else m[m.cls == c]
        gf = g[g.found]
        rows.append({"class": c, "n": len(g), "missing": int((~g.found).sum()),
                     "share_win": (gf.dpnl > 0).mean(), "share_win_lb": (gf.dpnl > 0).sum() / len(g) if len(g) else np.nan,
                     "share_zero": (gf.dpnl == 0).mean(),
                     "sum_dpnl_musd": gf.dpnl.sum() / 1e6, "share_of_pos_dpnl": gf.dpnl.clip(lower=0).sum() / pos_total,
                     "roi_median": gf.roi.median(), "roi_mean": gf.roi.mean(), "roi_p10": gf.roi.quantile(0.1),
                     "roi_p90": gf.roi.quantile(0.9), "turnover_median": g["T"].median(),
                     "av_median_musd": g.accountValue.median() / 1e6})
    tab = pd.DataFrame(rows)
    say("\n== Part A: equity >= 1 M$ on 10-19; style T = month_vlm/AV on 10-19; outcome = allTime_pnl(11-06) - (10-19)")
    say(tab.to_string(index=False, float_format=lambda v: f"{v:.4g}"))

    say("\n-- persistence (found, not idle): prior = month_pnl(10-19)/AV(10-19)")
    pers = []
    for c in ["all"] + CLASSES[1:]:
        g = f[(f.cls != "idle") if c == "all" else (f.cls == c)]
        gm = m[(m.cls != "idle") if c == "all" else (m.cls == c)]            # with missing, counted as a loss
        won, lost = g[g.month_pnl > 0], g[g.month_pnl < 0]
        wm, lm = gm[gm.month_pnl > 0], gm[gm.month_pnl < 0]
        r = {"class": c, "n": len(g), "spearman": spearman(g.month_pnl / g.accountValue, g.roi),
             "p_win_won": (won.roi > 0).mean(), "n_won": len(won), "p_win_lost": (lost.roi > 0).mean(),
             "n_lost": len(lost), "p_win_won_lb": (wm.roi > 0).sum() / len(wm) if len(wm) else np.nan,
             "p_win_lost_lb": (lm.roi > 0).sum() / len(lm) if len(lm) else np.nan}
        r["gap"] = r["p_win_won"] - r["p_win_lost"]
        r["gap_lb"] = r["p_win_won_lb"] - r["p_win_lost_lb"]
        pers.append(r)
    pers = pd.DataFrame(pers)
    say(pers.to_string(index=False, float_format=lambda v: f"{v:.4g}"))

    idle = f[(f.cls == "idle") & (f.month_vlm_06 == 0)]
    moved = (idle.roi.abs() > 0.01).mean()
    say(f"\n-- sanity: idle on both dates n {len(idle)}; dpnl exactly 0: {(idle.dpnl == 0).mean():.4f}; "
        f"|roi| > 1%: {moved:.4f}" + ("  PART A UNRELIABLE" if moved > 0.10 else ""))
    return tab, pers, m


# ------------------------------------------------------------------ Part B

def book(rows):
    """Per-coin net notional N, net size S and mark px from snapshot rows (one pick, any of its accounts)."""
    if not len(rows):
        return pd.DataFrame(columns=["N", "S", "px"])
    r = rows.assign(sN=np.sign(rows.szi) * rows.positionValue, aS=rows.szi.abs())
    g = r.groupby("coin").agg(N=("sN", "sum"), S=("szi", "sum"), pv=("positionValue", "sum"), aS=("aS", "sum"))
    g["px"] = g.pv / g.aS
    return g[["N", "S", "px"]]


def book_stats(b):
    G = b.N.abs().sum()
    if G == 0:
        return {"G": 0.0, "net_share": np.nan, "coins": 0, "top_share": np.nan, "btceth_share": np.nan, "top_coin": "",
                "top_sign": 0}
    top = b.N.abs().idxmax()
    be = sum(abs(b.N.get(c, 0.0)) for c in ("BTC", "ETH"))
    return {"G": G, "net_share": b.N.sum() / G, "coins": int((b.S != 0).sum()), "top_share": b.N.abs().max() / G,
            "btceth_share": be / G, "top_coin": top, "top_sign": int(np.sign(b.N[top]))}


def kept(b1, b2):
    if not len(b1) or b1.N.abs().sum() == 0:
        return np.nan
    j = b1.join(b2[["S"]], rsuffix="2", how="left").fillna({"S2": 0.0})
    same = np.sign(j.S) == np.sign(j.S2)
    num = (np.minimum(j.S.abs(), j.S2.abs()) * same * j.px).sum()
    return num / (j.S.abs() * j.px).sum()


def snapshot(day):
    p = read(HL / "positions" / f"{day}.csv.gz")
    h = BOOK_HOURS[day]
    assert p.hour_utc.min() == h, (day, p.hour_utc.min())
    s = p[p.hour_utc == h]
    assert (s.kind == "snapshot").all() and (s.positionValue >= 0).all()
    acc = read(HL / "accounts" / f"{day}.csv.gz")
    return s, acc[acc.hour_utc == h]


def part_b(lb06, fund):
    picks = pd.read_csv(HL / "picks" / "2026-11-06.csv")
    snaps = {d: snapshot(d) for d in BOOK_HOURS}
    s06, a06 = snaps["2026-11-06"]
    lb = lb06.set_index("ethAddress")
    F = fund.groupby("address").usdc.sum()
    F3 = fund[fund.coin.astype(str).str.contains(":")].groupby("address").usdc.sum()
    hit = {}
    for d in LB_DAYS:
        path = HL / "leaderboard" / f"{d}.csv.gz"
        say(f"leaderboard {d} sha256 {sha256_file(path)}")
        x = pd.read_csv(path, usecols=["ethAddress", "day_pnl"])
        for addr, v in x[x.ethAddress.isin(picks.address)].itertuples(index=False):
            hit.setdefault(addr, []).append(v)
    rows = []
    for p in picks.itertuples(index=False):
        a = p.address
        b = book(s06[s06.address == a])
        st = book_stats(b)
        E = a06[a06.address == a].accountValue.sum() if (a06.address == a).any() else np.nan
        r = lb.loc[a]
        row = {"address": a, "list": p.list, "rank_month": p.rank_month, "rank_allTime": p.rank_allTime,
               "av_lb": r.accountValue, "month_pnl": r.month_pnl, "month_vlm": r.month_vlm, "allTime_pnl": r.allTime_pnl,
               "T": r.month_vlm / r.accountValue, "E": E, **st, "lev": st["G"] / E if E > 0 else np.nan,
               "U": s06[s06.address == a].unrealizedPnl.sum(), "F": F.get(a, 0.0), "F_hip3": F3.get(a, 0.0),
               "fee_high": FEE_HIGH * r.month_vlm, "fee_low": FEE_LOW * r.month_vlm}
        for d1, d2 in PAIRS:
            (x1, ac1), (x2, ac2) = snaps[d1], snaps[d2]
            ok = (ac1.address == a).any() and (ac2.address == a).any()
            row[f"kept_{d1[5:]}_{d2[5:]}"] = kept(book(x1[x1.address == a]), book(x2[x2.address == a])) if ok else np.nan
        v = np.array([x for x in hit.get(a, []) if pd.notna(x) and x != 0], dtype=float)
        row["hit_rate"] = (v > 0).mean() if len(v) else np.nan
        row["hit_n"] = len(v)
        rows.append(row)
    pb = pd.DataFrame(rows)
    pb["cls"] = classify(pb["T"]).values
    pb["maker_like"] = (pb["T"] >= 100) & (pb.net_share.abs() <= 0.25)
    return pb


def self_check(pb, s06, fund_raw):
    """One pick recomputed by a second route (plain loops over the raw rows)."""
    cand = pb[pb.G > 0].sort_values("month_pnl", ascending=False)
    with_kept = cand[cand["kept_10-19_11-06"].notna()]
    a = (with_kept if len(with_kept) else cand).address.iloc[0]
    per = {}
    for r in s06[s06.address == a].itertuples(index=False):
        per[r.coin] = per.get(r.coin, 0.0) + (r.positionValue if r.szi > 0 else -r.positionValue)
    G = sum(abs(v) for v in per.values())
    net = sum(per.values()) / G
    F = float(sum(float(u) for acc, u in zip(fund_raw.address, fund_raw.usdc) if acc == a))
    row = pb.set_index("address").loc[a]
    kx = np.nan
    if not np.isnan(row["kept_10-19_11-06"]):
        (x1, _), (x2, _) = snapshot("2026-10-19"), snapshot("2026-11-06")
        S1, S2, pv1 = {}, {}, {}
        for r in x1[x1.address == a].itertuples(index=False):
            S1[r.coin] = S1.get(r.coin, 0.0) + r.szi
            pv1[r.coin] = pv1.get(r.coin, 0.0) + r.positionValue
        A1 = {}
        for r in x1[x1.address == a].itertuples(index=False):
            A1[r.coin] = A1.get(r.coin, 0.0) + abs(r.szi)
        for r in x2[x2.address == a].itertuples(index=False):
            S2[r.coin] = S2.get(r.coin, 0.0) + r.szi
        num = den = 0.0
        for c, s1 in S1.items():
            px = pv1[c] / A1[c]
            s2 = S2.get(c, 0.0)
            if (s1 > 0) == (s2 > 0) and s2 != 0:
                num += min(abs(s1), abs(s2)) * px
            den += abs(s1) * px
        kx = num / den
    for name, x, y in (("G", G, row.G), ("net_share", net, row.net_share), ("F", F, row.F),
                       ("kept", kx, row["kept_10-19_11-06"])):
        if np.isnan(x) and np.isnan(y):
            continue
        if not np.isclose(x, y, rtol=1e-9, atol=1e-6):
            raise SystemExit(f"self-check failed for {a[:8]} {name}: {x} != {y}")
    say(f"self-check ok on {a[:6]}: G {G:.6g}, net share {net:.4f}, F {F:.6g}, kept 10-19->11-06 {kx:.4f}")


def classes_b(pb):
    pos_total = pb.month_pnl.clip(lower=0).sum()
    w = pb.month_pnl > 0
    pb = pb.assign(F_share=np.where(w, pb.F / pb.month_pnl, np.nan), U_share=np.where(w, pb.U / pb.month_pnl, np.nan))
    groups = [(c, pb.cls == c) for c in CLASSES] + [("T<10", pb["T"] < 10), ("maker_like", pb.maker_like),
                                                     ("flat_T>=100", (pb["T"] >= 100) & (pb.G == 0)),
                                                     ("all", pb.cls.notna())]
    rows = []
    for c, sel in groups:
        g = pb[sel]
        rows.append({"group": c, "n": len(g), "flat": int((g.G == 0).sum()), "sum_month_pnl_musd": g.month_pnl.sum() / 1e6,
                     "share_of_pos_month_pnl": g.month_pnl.clip(lower=0).sum() / pos_total,
                     "lev_med": g.lev.median(), "net_share_med": g.net_share.median(),
                     "abs_net_share_med": g.net_share.abs().median(), "coins_med": g.coins.median(),
                     "top_share_med": g.top_share.median(), "btceth_med": g.btceth_share.median(),
                     "F_share_med": g.F_share.median(), "U_share_med": g.U_share.median(),
                     "kept_1019_1106_med": g["kept_10-19_11-06"].median(), "kept_1103_1106_med": g["kept_11-03_11-06"].median(),
                     "hit_rate_med": g.hit_rate.median()})
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(exist_ok=True)
    pins = check_inputs()
    lb19 = read(HL / "leaderboard" / "2026-10-19.csv.gz")
    lb06 = read(HL / "leaderboard" / "2026-11-06.csv.gz")
    fund = read(HERE / "inputs" / "user_funding.csv.gz")
    assert "experiments/hl_winners_v1/inputs/user_funding.csv.gz" in pins

    tab, pers, _ = part_a(lb19, lb06)
    for d in ("2026-10-19", "2026-11-06"):
        s, _ = snapshot(d)
        btc = s[s.coin == "BTC"]
        say(f"BTC mark {BOOK_HOURS[d]}: {(btc.positionValue / btc.szi.abs()).median():.1f} (n rows {len(btc)})")

    say("\n== Part B: the 79 picks of 11-06")
    say(f"funding rows {len(fund)}, accounts with rows {fund.account.nunique()}, picks with rows "
        f"{fund.address.nunique()}, coins with ':' (HIP-3) {fund.coin.astype(str).str.contains(':').sum()}, "
        f"time range {pd.to_datetime(fund.time_ms.min(), unit='ms')} .. {pd.to_datetime(fund.time_ms.max(), unit='ms')}")
    pb = part_b(lb06, fund)
    s06, _ = snapshot("2026-11-06")
    self_check(pb, s06, fund)
    cb = classes_b(pb)
    say(cb.to_string(index=False, float_format=lambda v: f"{v:.4g}"))

    w = pb[pb.month_pnl > 0]
    say("\n-- B7 totals over the picks")
    say(f"sum month_pnl {pb.month_pnl.sum() / 1e6:.2f} M$; sum positive {w.month_pnl.sum() / 1e6:.2f} M$; "
        f"sum F (all picks) {pb.F.sum() / 1e6:.3f} M$ of which builder dexes {pb.F_hip3.sum() / 1e6:.3f} M$; sum F (picks with month_pnl > 0) {w.F.sum() / 1e6:.3f} M$ = "
        f"{w.F.sum() / w.month_pnl.sum():.4f} of their month_pnl; sum U {pb.U.sum() / 1e6:.2f} M$; "
        f"fee band {pb.fee_low.sum() / 1e6:.2f} .. {pb.fee_high.sum() / 1e6:.2f} M$ against sum |month_pnl| "
        f"{pb.month_pnl.abs().sum() / 1e6:.2f} M$")
    say("fee_high / |month_pnl| per pick: median "
        f"{(pb.fee_high / pb.month_pnl.abs()).median():.4f}, share above 0.5: {((pb.fee_high / pb.month_pnl.abs()) > 0.5).mean():.3f}")
    top = pb.sort_values("month_pnl", ascending=False).head(5)
    for _, r in top.iterrows():
        say(f"top {r.address[:6]}: month {r.month_pnl / 1e6:.2f} M$, AV {r.av_lb / 1e6:.1f} M$, class {r.cls}, T {r['T']:.3g}, "
            f"lev {r.lev:.3g}, net {r.net_share:.3g}, coins {r.coins}, top {r.top_coin} sign {r.top_sign} share "
            f"{r.top_share:.3g}, F {r.F / 1e6:.3f} M$, U {r.U / 1e6:.2f} M$, kept 10-19->11-06 {r['kept_10-19_11-06']:.3g}")
    ratio = pb.E / pb.av_lb
    say(f"\n-- cross-checks: E / leaderboard AV median {ratio.median():.4f}, min {ratio.min():.4f}, max {ratio.max():.4f}, "
        f"missing E {pb.E.isna().sum()}; picks with month_pnl > 0 and flat at 11-06 01:00: {int(((pb.month_pnl > 0) & (pb.G == 0)).sum())}")
    say(f"kept pairs present: " + ", ".join(f"{c} n {pb[c].notna().sum()}" for c in pb.columns if c.startswith("kept_")))

    tab.to_csv(OUT / "part_a.csv", index=False, lineterminator="\n")
    pers.to_csv(OUT / "part_a_persistence.csv", index=False, lineterminator="\n")
    pb.to_csv(OUT / "part_b_picks.csv", index=False, lineterminator="\n")
    cb.to_csv(OUT / "part_b_classes.csv", index=False, lineterminator="\n")
    (OUT / "run.log").write_text("\n".join(LINES) + "\nEXIT 0\n")


if __name__ == "__main__":
    main()
