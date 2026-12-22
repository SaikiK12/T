"""Reproduce the lab's house-vault yields (HLP, LLP about 3 bp a day in 2026) from the raw public series that
scripts/fetch_vault_nav.py saved, and measure tails, drawdowns, the excess over the T-bill, co-movement with the
funding-carry books and a haircut model (VAULTS unit, 2026-12-22; docs/reviews/vaults_repro_20261222.md).

Nothing after 2026-11-10 is read (R446/R447 score from 2026-11-11, R449 from 2026-11-12). Inputs:
- data/vaults_20261222/ (fresh pulls, cut at 2026-11-11 00:00 UTC);
- second sources, read with git from the lab's recorder branches at commits fetched before the cut:
  claude/okx-xperp-data 55a0b58 (R446's gate-0 commit: HLP snapshot fetched 2026-11-10 20:30 UTC, LLP share prices)
  and claude/hl-vaults-data ed333fff (HLP allTime fetched 2026-11-10 23:12 UTC);
- DTB3: experiments/a_wfcarry_v1/inputs/tbill_dtb3_20261221.csv (FRED vintage 2026-12-21), checked against DGS3MO
  in data/defi_yields/dgs3mo.csv;
- carry books: experiments/xfund_eea_v1/results/daily.csv (A1, Kraken + Hyperliquid, R508's in-sample book) and
  experiments/gap_breadth_v1/results/pair_daily_net_1x.csv (A4, 12 pairs, R525).

Writes docs/reviews/vaults_repro_20261222/*.csv and prints the tables the review quotes.

usage: python scripts/vault_repro.py
"""
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import stats, vault_nav as vn  # noqa: E402
from lab.tbill import coupon_equivalent  # noqa: E402

DATA = ROOT / "data" / "vaults_20261222"
OUT = ROOT / "docs" / "reviews" / "vaults_repro_20261222"
LAST = pd.Timestamp("2026-11-10")                     # last unreserved day (inclusive)
CUT_MS = int(pd.Timestamp("2026-11-11", tz="UTC").timestamp() * 1000)
OKX_DATA, OKX_HLP_SNAP = "55a0b58ef5b8d388ff86e7fcc2f58239591b93e2", "vaults/hlp/snap/1794342630245.csv"
HLV_DATA, HLV_HLP = "ed333fffd", "hist/dfc2/0xdfc24b077bc1425ad1dea75bcb6f8158e10df303.csv"
TBILL = ROOT / "experiments" / "a_wfcarry_v1" / "inputs" / "tbill_dtb3_20261221.csv"
A1 = ROOT / "experiments" / "xfund_eea_v1" / "results" / "daily.csv"
A4 = ROOT / "experiments" / "gap_breadth_v1" / "results" / "pair_daily_net_1x.csv"
TOKENS = {"JLP": "llama_jlp.csv", "GM ETH-USDC": "llama_gm_eth_usdc.csv", "GM BTC-USDC": "llama_gm_btc_usdc.csv",
          "gDAI (gTrade)": "llama_gdai_arb.csv", "MLP (MUX)": "llama_mlp_arb.csv", "GLP (GMX v1)": "llama_glp_arb.csv"}
WINDOWS = {"2026 to 11-10": ("2026-01-01", "2026-11-10"), "2026 to 11-09 (lab)": ("2026-01-01", "2026-11-09"), "12m to 2026-09-30": ("2025-10-01", "2026-09-30"),
           "2025": ("2025-01-01", "2025-12-31"), "2024": ("2024-01-01", "2024-12-31"),
           "all to 11-10": ("2000-01-01", "2026-11-10")}
TAIL_DAYS = ["2025-03-26", "2025-03-27", "2025-10-10", "2025-10-11", "2026-02-03", "2026-02-05"]


def git_csv(commit, path):
    raw = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{path}"], check=True, capture_output=True).stdout
    return pd.read_csv(io.BytesIO(raw))


def day_of_stamp(ts):
    """UTC day whose close a stamp marks: the stamp rounded to the nearest midnight, minus one day."""
    return (ts.dt.round("D") - pd.Timedelta(days=1)).dt.tz_localize(None)


def daily_from_prices(df, tcol, unit, pcol):
    t = pd.to_datetime(df[tcol], unit=unit, utc=True)
    s = pd.Series(df[pcol].astype(float).values, index=day_of_stamp(t)).groupby(level=0).last().sort_index()
    s = s[s.index <= LAST]
    r = vn.share_price_returns(s)
    gap = pd.Series(s.index, index=s.index).diff().dt.days.iloc[1:]
    return s, r, gap


def tbill():
    q = pd.read_csv(TBILL, parse_dates=["observation_date"]).set_index("observation_date")["DTB3"]
    q = pd.to_numeric(q, errors="coerce")
    days = pd.date_range("2022-01-01", LAST, freq="D")
    return q, vn.tbill_daily_series(q, days, lag_days=1)


def tbill_check(q):
    """DTB3's coupon equivalent against DGS3MO (constant-maturity, bond-equivalent) on common days."""
    g = pd.read_csv(ROOT / "data" / "defi_yields" / "dgs3mo.csv", parse_dates=["date"]).set_index("date")["dgs3mo"]
    g = pd.to_numeric(g, errors="coerce")
    j = pd.concat([q.dropna().map(coupon_equivalent), g], axis=1, join="inner").dropna()
    j = j[(j.index >= "2023-01-01") & (j.index <= LAST)]
    d = j.iloc[:, 0] - j.iloc[:, 1]
    return {"days": len(j), "mean_diff_pts": float(d.mean()), "mean_abs_diff_pts": float(d.abs().mean()),
            "dtb3_ce_mean": float(j.iloc[:, 0].mean()), "dgs3mo_mean": float(j.iloc[:, 1].mean())}


def daily_stats(r, tb, lo, hi, lag=10):
    """Stats of a daily return series booked on days in [lo, hi]: bp/day = sum / calendar days."""
    x = r[(r.index >= lo) & (r.index <= hi)]
    if len(x) < 5:
        return None
    last = x.index[-1]
    cal = pd.date_range(max(pd.Timestamp(lo), x.index[0]), last, freq="D")
    tbd = tb.reindex(cal)
    full = x.reindex(cal)
    exc = full - tbd
    n, mu, t = stats.newey_west_t(exc.values, lag)
    nav = (1 + x).cumprod()
    nav = pd.concat([pd.Series([1.0], index=[x.index[0] - pd.Timedelta(days=1)]), nav])
    dd = vn.drawdown_stats(nav)
    return {"from": str(cal[0].date()), "to": str(last.date()), "days": len(cal), "obs": len(x),
            "bp_day": 1e4 * x.sum() / len(cal), "pct_yr_compound": 100 * (float(nav.iloc[-1]) ** (365 / len(cal)) - 1),
            "tbill_bp_day": 1e4 * float(tbd.mean()), "excess_bp_day": 1e4 * (x.sum() - tbd[full.notna()].sum()) / len(cal),
            "nw_t_excess": t, "sd_bp": 1e4 * float(x.std(ddof=1)), "pos_share": float((x > 0).mean()),
            "worst_bp": 1e4 * float(x.min()), "worst_day": str(x.idxmin().date()), "max_dd_pct": 100 * dd["max_dd"],
            "dd_trough": str(pd.Timestamp(dd["trough"]).date()),
            "longest_underwater_days": dd["longest_underwater_days"]}


def hlp_steps():
    """HLP steps from the fresh allTime window, then the 2026-10-28 -> 2026-11-10 stub from the lab's month window."""
    a = pd.read_csv(DATA / "hlp_alltime.csv")
    a["t"] = pd.to_datetime(a.ts_ms, unit="ms", utc=True)
    st = vn.pnl_step_returns(a.account_value.values, a.pnl.values)
    st.index = a.t.iloc[1:].values
    st["start"] = a.t.iloc[:-1].values
    snap = git_csv(OKX_DATA, OKX_HLP_SNAP)
    m = snap[snap.window == "month"].sort_values("ts")
    m = m[m.ts < CUT_MS]
    t0 = a.ts_ms.iloc[-1]
    s0 = m[m.ts <= t0].iloc[-1]
    s1 = m.iloc[-1]
    stub = vn.pnl_step_returns([s0.account_value, s1.account_value], [s0.pnl, s1.pnl])
    stub.index = [pd.Timestamp(int(s1.ts), unit="ms", tz="UTC")]
    stub["start"] = [pd.Timestamp(int(s0.ts), unit="ms", tz="UTC")]
    stub["source"] = "lab month window (55a0b58)"
    st["source"] = "fresh allTime"
    st = st[st.simple.notna()]                          # the vault's first point has account value 0
    out = pd.concat([st, stub])
    out["days"] = (pd.Series(pd.to_datetime(out.index, utc=True), index=out.index) - pd.to_datetime(out.start, utc=True)).dt.total_seconds() / 86400
    out.index.name = "end"
    return out, a, snap, m


def hlp_crosscheck(a, snap):
    """Fresh allTime points against the lab's two earlier fetches of the same window (same timestamps)."""
    rows = []
    for name, df in (("okx-xperp 55a0b58 (2026-11-10 20:30)", snap[snap.window == "allTime"]),
                     ("hl-vaults ed333fff (2026-11-10 23:12)", git_csv(HLV_DATA, HLV_HLP))):
        tcol = "ts" if "ts" in df.columns else df.columns[0]
        j = a.merge(df.rename(columns={tcol: "ts_ms"}), on="ts_ms", suffixes=("", "_lab"))
        avc = [c for c in j.columns if c.startswith("account_value_lab")] or [c for c in j.columns if "account" in c and c != "account_value"]
        pc = [c for c in j.columns if c.startswith("pnl_lab")] or [c for c in j.columns if "pnl" in c and c != "pnl"]
        rows.append({"second_source": name, "common_points": len(j),
                     "max_abs_rel_diff_av": float((j[avc[0]] / j.account_value.replace(0, np.nan) - 1).abs().max()),
                     "max_abs_diff_pnl_usd": float((j[pc[0]] - j.pnl).abs().max())})
    return pd.DataFrame(rows)


def hlp_window_stats(st, tb, lo, hi):
    """HLP over steps ending in [lo, hi]: the lab's convention (sum of simple step returns / days spanned)."""
    end_day = pd.to_datetime(st.index, utc=True).tz_localize(None).normalize()
    x = st[(end_day >= lo) & (end_day <= hi)]
    if len(x) < 2:
        return None
    start = pd.to_datetime(x.start.iloc[0], utc=True).tz_localize(None)
    end = pd.to_datetime(x.index[-1], utc=True).tz_localize(None)
    days = (end - start).total_seconds() / 86400
    tbs = tb.reindex(pd.date_range(start.normalize(), end.normalize(), freq="D")).mean()
    nav = pd.Series(np.cumprod(1 + x.simple.values), index=pd.to_datetime(x.index, utc=True).tz_localize(None))
    nav = pd.concat([pd.Series([1.0], index=[start]), nav])
    dd = vn.drawdown_stats(nav)
    w = x.simple.idxmin()
    return {"from": str(start.date()), "to": str(end.date()), "days": round(days, 1), "obs": len(x),
            "bp_day": 1e4 * x.simple.sum() / days, "bp_day_dietz": 1e4 * x.dietz.sum() / days,
            "pct_yr_compound": 100 * (float(nav.iloc[-1]) ** (365 / days) - 1), "tbill_bp_day": 1e4 * tbs,
            "excess_bp_day": 1e4 * x.simple.sum() / days - 1e4 * tbs,
            "nw_t_excess": stats.newey_west_t((x.simple - tbs * x.days).values, 4)[2],
            "sd_bp": 1e4 * float(x.simple.std(ddof=1)), "pos_share": float((x.simple > 0).mean()),
            "worst_bp": 1e4 * float(x.simple.min()), "worst_day": str(pd.Timestamp(w).date()),
            "max_dd_pct": 100 * dd["max_dd"], "dd_trough": str(pd.Timestamp(dd["trough"]).date()),
            "longest_underwater_days": dd["longest_underwater_days"]}


# Haircut model (assumptions in docs/reviews/vaults_repro_20261222.md section 4; counts from data/vaults_20261222/
# llama_hacks.json, DefiLlama's dated hack list). Hazards are per deposit-year; losses are fractions of the deposit.
SCEN = {"low": {"drain": 0.02, "drain_lgd": 0.38, "venue": 0.005, "venue_lgd": 0.5},
        "mid": {"drain": 0.033, "drain_lgd": 0.38, "venue": 0.02, "venue_lgd": 0.5},
        "high": {"drain": 0.10, "drain_lgd": 0.5, "venue": 0.04, "venue_lgd": 1.0}}
STAKES_EUR = (2000, 50000)
FIXED_EUR = {2000: 12.0, 50000: 60.0}   # assumed yearly fixed cost: EUR->USDC round trip 0.1% + transfers (section 4)


def haircut_table(summ, roll):
    """Expected net excess and the 1-in-20-year loss per vault book, scenario and stake."""
    out = []
    books = {"HLP": ("HLP (14-day steps)", "HLP"), "LLP": ("LLP", "LLP"), "HLP+LLP half each": (None, None)}
    for book, (vname, rname) in books.items():
        for win in ("2026 to 11-10", "12m to 2026-09-30"):
            if vname:
                row = summ[(summ.vault == vname) & (summ.window == win)].iloc[0]
                exc, tb_ = row.excess_bp_day, row.tbill_bp_day
                worst_dd = row.max_dd_pct / 100
            else:
                a = summ[(summ.vault == "HLP (14-day steps)") & (summ.window == win)].iloc[0]
                b = summ[(summ.vault == "LLP") & (summ.window == win)].iloc[0]
                exc, tb_ = (a.excess_bp_day + b.excess_bp_day) / 2, (a.tbill_bp_day + b.tbill_bp_day) / 2
                worst_dd = (a.max_dd_pct + b.max_dd_pct) / 200
            for sc, z in SCEN.items():
                lam = z["drain"] + z["venue"]
                el = vn.expected_haircut(z["drain"], z["drain_lgd"]) + vn.expected_haircut(z["venue"], z["venue_lgd"])
                losses = [z["drain_lgd"]] * int(round(1000 * z["drain"])) + [z["venue_lgd"]] * int(round(1000 * z["venue"]))
                q_event = vn.annual_loss_quantile(lam, losses, 0.95)
                loss20 = max(q_event, -worst_dd)
                net_bp = exc - 1e4 * el / 365
                for stake in STAKES_EUR:
                    out.append({"book": book, "window": win, "scenario": sc, "stake_eur": stake,
                                "excess_bp_day_in_sample": exc, "tbill_bp_day": tb_, "haircut_bp_day": 1e4 * el / 365,
                                "fixed_cost_bp_day": 1e4 * FIXED_EUR[stake] / stake / 365,
                                "net_excess_bp_day": net_bp - 1e4 * FIXED_EUR[stake] / stake / 365,
                                "net_total_bp_day": net_bp + tb_ - 1e4 * FIXED_EUR[stake] / stake / 365,
                                "eur_per_yr_net_total": stake * (net_bp + tb_) / 1e4 * 365 - FIXED_EUR[stake],
                                "eur_per_yr_over_cash": stake * net_bp / 1e4 * 365 - FIXED_EUR[stake],
                                "one_in_20_loss_pct": 100 * loss20, "one_in_20_loss_eur": stake * loss20,
                                "p_event_per_yr_pct": 100 * (1 - np.exp(-lam)),
                                "loss_driver": "drain/venue event" if q_event >= -worst_dd else "market drawdown"})
    return pd.DataFrame(out)


def power_table(daily, st):
    """What a forward read can detect: MDE (one-sided 5%, 80% power) at 90/180/365 days and the anytime crossing day,
    for LLP's daily series (2026 sd and full-window sd) and HLP at 14-day steps."""
    from lab import power as pw
    from lab.anytime_v2 import long_run_sd
    rows = []
    llp = daily["LLP"]
    for lab_, x in (("LLP 2026 sd", llp[llp.index >= "2026-01-01"]), ("LLP all sd (crash days inside)", llp)):
        sd, lr = float(x.std(ddof=1)), long_run_sd(x.values)
        for n in (90, 180, 365):
            rows.append({"series": lab_, "days": n, "sd_bp": 1e4 * sd, "lr_sd_bp": 1e4 * lr,
                         "mde_bp_day": 1e4 * pw.mde(lr, n), "excess_2026_bp": 1.98,
                         "anytime_day_at_1p3bp": pw.anytime_median_day(1.3e-4, lr, horizon=1095)})
    h = st[st.source == "fresh allTime"]
    h26 = h[pd.to_datetime(h.index, utc=True) >= pd.Timestamp("2025-01-01", tz="UTC")]
    sd_day = float((h26.simple / h26.days).std(ddof=1)) * np.sqrt(14)       # per-day sd implied by 14-day steps
    for n in (90, 180, 365):
        rows.append({"series": "HLP (14-day steps, 2025-26)", "days": n, "sd_bp": 1e4 * sd_day, "lr_sd_bp": 1e4 * sd_day,
                     "mde_bp_day": 1e4 * pw.mde(sd_day, n), "excess_2026_bp": 1.84,
                     "anytime_day_at_1p3bp": pw.anytime_median_day(1.3e-4, sd_day, horizon=1095)})
    return pd.DataFrame(rows)


def ekill_table(daily, tb, delta_bp=0.62):
    """Descriptive, on seen in-sample days only: when would process v2's two e-processes (lab.anytime_v2.monitor) have
    crossed on LLP's daily excess over the T-bill, from several start dates? Pass: mean <= 0 rejected at E >= 20.
    Kill: mean >= delta rejected at E >= 10, fed delta - x (delta = the mid haircut, 0.62 bp a day)."""
    from lab.anytime_v2 import monitor
    x = (daily["LLP"] - tb.reindex(daily["LLP"].index)).dropna()
    rows = []
    for start in ("2025-04-01", "2025-07-01", "2025-10-01", "2026-01-01"):
        y = x[x.index >= start]
        ps = monitor(y.values, threshold=20.0)
        ks = monitor((delta_bp / 1e4 - y).values, threshold=10.0)
        day = lambda k: str(y.index[k - 1].date()) if k else "not crossed"   # noqa: E731
        rows.append({"start": start, "days_to_11_10": len(y), "pass_day_n": ps["first_cross"], "pass_date": day(ps["first_cross"]),
                     "kill_day_n": ks["first_cross"], "kill_date": day(ks["first_cross"]),
                     "mean_excess_bp": 1e4 * float(y.mean()), "loss_on_2025_10_11_bp": 1e4 * float(x.get(pd.Timestamp("2025-10-11"), np.nan))
                     if start <= "2025-10-11" else np.nan})
    return pd.DataFrame(rows)


HL_POOL = ROOT / "data" / "allvenue_funding" / "hyperliquid"
R449_DAILY = ROOT / "experiments" / "jlphedge_v1" / "results" / "gate0" / "daily.csv"


def hl_daily(coin):
    """Hyperliquid daily close (bar opened at D 00:00 UTC closes day D) and the funding a short receives on day D
    (sum of hourly rates stamped in D), both cut at LAST."""
    b = pd.read_parquet(HL_POOL / "bars" / f"{coin}.parquet")
    close = pd.Series(b.close.values, index=pd.to_datetime(b.t, unit="ms").dt.normalize())
    f = pd.read_parquet(HL_POOL / "funding" / f"{coin}.parquet")
    fd = pd.Series(f.rate_per_hour.values * f.interval_h.values, index=pd.to_datetime(f.t, unit="ms").dt.normalize())
    fd = fd.groupby(level=0).sum()
    return close[close.index <= LAST], fd[fd.index <= LAST]


def hedged_book(pool_r, coins, window=60, min_obs=40, hedge_cost=6e-4, pool_rt=0.003, cmult=1.0):
    """Independent re-implementation of R449's idea (not its code): pool token short the perps on Hyperliquid with
    rolling OLS slopes on the previous `window` days (clipped 0-1), margin 1:1, so capital = 1 + sum(beta)."""
    px = pd.DataFrame({c: hl_daily(c)[0] for c in coins})
    fu = pd.DataFrame({c: hl_daily(c)[1] for c in coins})
    r = px.pct_change()
    df = pd.concat([pool_r.rename("pool"), r], axis=1).dropna()
    days, out, prev = df.index, [], np.zeros(len(coins))
    for k in range(len(days)):
        hist = df.iloc[max(0, k - window):k]
        if len(hist) < min_obs:
            continue
        X, y = hist[coins].values, hist["pool"].values
        X1 = np.column_stack([np.ones(len(X)), X])
        beta = np.clip(np.linalg.lstsq(X1, y, rcond=None)[0][1:], 0.0, 1.0)
        d = days[k]
        row = df.iloc[k]
        fund = np.array([fu[c].get(d, 0.0) for c in coins])
        cost = cmult * (hedge_cost * np.abs(beta - prev).sum() + pool_rt / 365.0)
        cap = 1.0 + beta.sum()
        net = (row["pool"] - beta @ row[coins].values + beta @ fund - cost) / cap
        out.append({"day": d, "net": net, "pool": row["pool"] / cap, "hedge": -(beta @ row[coins].values) / cap,
                    "funding": (beta @ fund) / cap, "capital": cap})
        prev = beta
    return pd.DataFrame(out).set_index("day")


def hedged_table(daily, tb):
    lab = pd.read_csv(R449_DAILY, parse_dates=["day"])
    rows = []
    for book, name, coins in (("G", "GM ETH-USDC", ["ETH"]), ("J", "JLP", ["SOL", "ETH", "BTC"])):
        mine = hedged_book(daily[name], coins)
        mine.to_csv(OUT / f"hedged_{book}.csv")
        theirs = lab[lab.book == book].set_index("day")
        for wname, (lo, hi) in (("2026 to 11-10", ("2026-01-01", "2026-11-10")), ("12m to 2026-09-30", ("2025-10-01", "2026-09-30")),
                                ("all", ("2000-01-01", "2026-11-10"))):
            m = mine[(mine.index >= lo) & (mine.index <= hi)].net
            t = theirs[(theirs.index >= lo) & (theirs.index <= hi)].net
            j = pd.concat([m.rename("m"), t.rename("t")], axis=1).dropna()
            rows.append({"book": f"{book} {name} hedged", "window": wname, "days_mine": len(m), "days_lab": len(t),
                         "mine_bp_day": 1e4 * m.mean(), "lab_bp_day": 1e4 * t.mean(), "common_days": len(j),
                         "daily_corr": j.m.corr(j.t), "mean_abs_diff_bp": 1e4 * (j.m - j.t).abs().mean(),
                         "mine_excess_bp": 1e4 * (m - tb.reindex(m.index)).mean(),
                         "mine_nw_t_excess": stats.newey_west_t((m - tb.reindex(m.index)).values, 10)[2]})
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    q, tb = tbill()
    tcheck = tbill_check(q)
    print("T-bill check (DTB3 coupon-equivalent vs DGS3MO):", json.dumps(tcheck))
    res, daily = [], {}
    # HLP
    st, a, snap, m = hlp_steps()
    st.to_csv(OUT / "hlp_steps.csv")
    xc = hlp_crosscheck(a, snap)
    xc.to_csv(OUT / "hlp_crosscheck.csv", index=False)
    print(xc.to_string(index=False))
    la = snap[snap.window == "allTime"].sort_values("ts")
    la = la[la.ts < CUT_MS]
    lst = vn.pnl_step_returns(la.account_value.values, la.pnl.values)
    lst.index = pd.to_datetime(la.ts.iloc[1:].values, unit="ms", utc=True)
    lst["start"] = pd.to_datetime(la.ts.iloc[:-1].values, unit="ms", utc=True)
    lst = lst[lst.simple.notna()]
    lst["days"] = (pd.Series(lst.index, index=lst.index) - lst.start).dt.total_seconds() / 86400
    lst["source"] = "lab allTime (55a0b58)"
    s_lab = hlp_window_stats(lst, tb, "2026-01-01", "2026-11-10")
    res.append({"vault": "HLP lab grid (55a0b58 allTime)", "window": "2026 to 11-10", **s_lab})
    print("HLP on the lab's own grid: last steps", lst.tail(3)[["start", "simple", "days"]].to_string())
    for wname, (lo, hi) in WINDOWS.items():
        s = hlp_window_stats(st, tb, lo, hi)
        if s:
            res.append({"vault": "HLP (14-day steps)", "window": wname, **s})
        s2 = hlp_window_stats(st[st.source == "fresh allTime"], tb, lo, hi)
        if s2 and wname == "2026 to 11-10":
            res.append({"vault": "HLP fresh only (to 10-28)", "window": wname, **s2})
    # HLP daily over the lab month window (2026-10-11..11-10), descriptive only
    mm = m.copy()
    mm["t"] = pd.to_datetime(mm.ts, unit="ms", utc=True)
    md = vn.pnl_step_returns(mm.account_value.values, mm.pnl.values)
    md.index = day_of_stamp(mm.t.iloc[1:].reset_index(drop=True)).values
    hlp_d = md.simple.groupby(level=0).sum()
    daily["HLP (month window)"] = hlp_d
    # LLP
    lp = pd.read_csv(DATA / "llp_share_prices.csv")
    lps, lpr, lgap = daily_from_prices(lp, "ts_ms", "ms", "share_price")
    daily["LLP"] = lpr
    llp_api = pd.read_csv(DATA / "llp_daily_returns.csv")
    llp_api.index = day_of_stamp(pd.to_datetime(llp_api.ts_ms, unit="ms", utc=True))
    j = pd.concat([lpr.rename("ratio"), llp_api.daily_return.astype(float).rename("api")], axis=1).dropna()
    files = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "--name-only", OKX_DATA, "vaults/llp/share_prices/"],
                           check=True, capture_output=True, text=True).stdout.split()
    lab = pd.concat([git_csv(OKX_DATA, f) for f in files[::20]])
    jl = lp.merge(lab, on=None, left_on="ts_ms", right_on="ts", suffixes=("", "_lab"))
    llp_check = {"sample_files": len(files[::20]), "common_stamps": len(jl),
                 "max_abs_rel_diff": float((jl.share_price_lab.astype(float) / jl.share_price.astype(float) - 1).abs().max())}
    print("LLP second source (R446 gate-0 commit 55a0b58):", json.dumps(llp_check))
    print(f"LLP: share-price ratio vs API daily_return on {len(j)} days: max |diff| {np.abs(j.ratio - j.api).max():.2e}"
          f" (api/ratio median {np.median(j.api / j.ratio.replace(0, np.nan)):.4f})")
    for wname, (lo, hi) in WINDOWS.items():
        s = daily_stats(lpr, tb, lo, hi)
        if s:
            res.append({"vault": "LLP", "window": wname, **s})
    # tokens
    gaps = {"LLP": int((lgap > 1).sum())}
    for name, f in TOKENS.items():
        df = pd.read_csv(DATA / f)
        s, r, gap = daily_from_prices(df, "ts_s", "s", "price")
        r = r[gap.reindex(r.index).fillna(1) <= 3]       # a step over a gap above 3 days is dropped (GLP)
        daily[name] = r
        gaps[name] = int((gap > 1).sum())
        for wname, (lo, hi) in WINDOWS.items():
            st_ = daily_stats(r, tb, lo, hi)
            if st_:
                res.append({"vault": name, "window": wname, **st_})
    # JLP second source (GeckoTerminal close of the JLP/USDC pool)
    gt = pd.read_csv(DATA / "gt_jlp_usdc.csv")
    gts = pd.Series(gt.close.values, index=pd.to_datetime(gt.ts_s, unit="s").dt.normalize())
    ll = pd.read_csv(DATA / "llama_jlp.csv")
    lls, _, _ = daily_from_prices(ll, "ts_s", "s", "price")
    jj = pd.concat([lls.rename("llama"), gts.rename("gecko")], axis=1).dropna()
    rel = jj.llama / jj.gecko - 1
    gr, lr = gts.pct_change().dropna(), lls.pct_change().dropna()
    cmp_ = pd.concat([lr.rename("l"), gr.rename("g")], axis=1).dropna()
    jlp_check = {"days": len(jj), "median_rel_diff": float(rel.median()), "max_abs_rel_diff": float(rel.abs().max()),
                 "llama_bp_day": 1e4 * float(cmp_.l.mean()), "gecko_bp_day": 1e4 * float(cmp_.g.mean()),
                 "daily_corr": float(cmp_.l.corr(cmp_.g)), "from": str(jj.index[0].date()), "to": str(jj.index[-1].date())}
    print("JLP second source:", json.dumps(jlp_check))
    summ = pd.DataFrame(res)
    summ.to_csv(OUT / "summary.csv", index=False)
    cols = ["vault", "window", "from", "to", "days", "bp_day", "tbill_bp_day", "excess_bp_day", "nw_t_excess",
            "pct_yr_compound", "sd_bp", "worst_bp", "worst_day", "max_dd_pct", "longest_underwater_days"]
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", "{:.2f}".format):
        print(summ[cols].to_string(index=False))
    # tails
    tails = []
    for name, r in daily.items():
        for d in TAIL_DAYS:
            v = r.get(pd.Timestamp(d))
            tails.append({"vault": name, "day": d, "ret_bp": None if v is None or pd.isna(v) else 1e4 * float(v)})
    for _, row in st.iterrows():
        s0, e0 = pd.to_datetime(row.start, utc=True), pd.to_datetime(row.name, utc=True)
        for d in ("2025-03-26", "2025-10-10", "2026-02-03"):
            if s0 <= pd.Timestamp(d, tz="UTC") < e0:
                tails.append({"vault": "HLP step", "day": f"{d} in {s0:%m-%d %H:%M}->{e0:%m-%d %H:%M}",
                              "ret_bp": 1e4 * row.simple})
    tails = pd.DataFrame(tails)
    tails.to_csv(OUT / "tails.csv", index=False)
    print(tails.pivot_table(index="vault", columns="day", values="ret_bp", aggfunc="first").round(1).to_string())
    # co-movement with the carry books
    a1 = pd.read_csv(A1, parse_dates=["date"]).set_index("date")["net_1x"]
    a4 = pd.read_csv(A4, parse_dates=["day"]).set_index("day").mean(axis=1, skipna=True)
    a1, a4 = a1[a1.index <= LAST], a4[a4.index <= LAST]
    print(f"A1 mean net_1x {1e4 * a1.mean():.2f} bp/day over {a1.index[0].date()}..{a1.index[-1].date()}; "
          f"A4 mean {1e4 * a4.mean():.2f} bp/day over {a4.index[0].date()}..{a4.index[-1].date()}")
    co = []
    for name in ["LLP", "JLP", "GM ETH-USDC", "GM BTC-USDC", "gDAI (gTrade)", "MLP (MUX)"]:
        r = daily[name]
        for bname, b in (("A1 Kraken+HL", a1), ("A4 12 pairs", a4)):
            jn = pd.concat([r.rename("v"), b.rename("b")], axis=1).dropna()
            if len(jn) < 30:
                continue
            mo = jn.resample("MS").sum()
            mo = mo[jn.resample("MS").count().v >= 20]
            lo5 = jn.b <= jn.b.quantile(0.05)
            vlo5 = jn.v <= jn.v.quantile(0.05)
            co.append({"vault": name, "book": bname, "days": len(jn), "from": str(jn.index[0].date()),
                       "to": str(jn.index[-1].date()), "daily_corr": jn.v.corr(jn.b),
                       "daily_spearman": jn.v.corr(jn.b, method="spearman"), "months": len(mo),
                       "monthly_corr": mo.v.corr(mo.b) if len(mo) > 3 else np.nan,
                       "vault_bp_on_book_worst5pct": 1e4 * jn.v[lo5].mean(),
                       "book_bp_on_vault_worst5pct": 1e4 * jn.b[vlo5].mean(),
                       "vault_bp_all": 1e4 * jn.v.mean(), "book_bp_all": 1e4 * jn.b.mean(),
                       "both_in_worst5pct_days": int((lo5 & vlo5).sum()), "expected_if_indep": 0.05 * 0.05 * len(jn)})
    co = pd.DataFrame(co)
    co.to_csv(OUT / "comove.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", "{:.3f}".format):
        print(co.to_string(index=False))
    crash = []
    for d in ["2025-03-26", "2025-10-10", "2025-10-11", "2026-02-03", "2026-02-05"]:
        crash.append({"day": d, "A4_bp": 1e4 * a4.get(pd.Timestamp(d), np.nan), "A1_bp": 1e4 * a1.get(pd.Timestamp(d), np.nan),
                      **{f"{k}_bp": 1e4 * daily[k].get(pd.Timestamp(d), np.nan) for k in ("LLP", "JLP", "GM ETH-USDC")}})
    crash = pd.DataFrame(crash)
    crash.to_csv(OUT / "crash_days.csv", index=False)
    print(crash.round(1).to_string(index=False))
    # rolling 365-day returns (for the 1-in-20 model)
    roll = {}
    for name in ["LLP", "JLP", "GM ETH-USDC", "GM BTC-USDC", "gDAI (gTrade)", "MLP (MUX)"]:
        r = daily[name]
        lg = np.log1p(r).reindex(pd.date_range(r.index[0], r.index[-1], freq="D")).fillna(0.0)
        y = np.expm1(lg.rolling(365).sum()).dropna()
        roll[name] = {"windows": len(y), "p05_pct": 100 * float(y.quantile(0.05)), "min_pct": 100 * float(y.min()),
                      "median_pct": 100 * float(y.median()), "min_end": str(y.idxmin().date())}
    hl = st[st.source == "fresh allTime"]
    hnav = pd.Series(np.cumprod(1 + hl.simple.values), index=pd.to_datetime(hl.index, utc=True).tz_localize(None))
    hy = []
    for t in hnav.index:
        prev = hnav[hnav.index <= t - pd.Timedelta(days=365)]
        if len(prev):
            hy.append(hnav[t] / prev.iloc[-1] - 1)
    hy = pd.Series(hy)
    roll["HLP"] = {"windows": len(hy), "p05_pct": 100 * float(hy.quantile(0.05)), "min_pct": 100 * float(hy.min()),
                   "median_pct": 100 * float(hy.median()), "min_end": ""}
    roll = pd.DataFrame(roll).T
    roll.to_csv(OUT / "rolling_365d.csv")
    print(roll.to_string())
    # HLP at its own resolution: carry summed over each HLP step
    hco = []
    for bname, b in (("A1 Kraken+HL", a1), ("A4 12 pairs", a4)):
        rows = []
        for end, row in st.iterrows():
            s0 = pd.to_datetime(row.start, utc=True).tz_localize(None).normalize() + pd.Timedelta(days=1)
            e0 = pd.to_datetime(end, utc=True).tz_localize(None).normalize()
            seg = b[(b.index >= s0) & (b.index <= e0)]
            if len(seg) >= 0.8 * max(1, (e0 - s0).days + 1):
                rows.append((row.simple, seg.sum(), str(e0.date())))
        if len(rows) > 5:
            v, c, d = map(np.array, zip(*rows))
            hco.append({"vault": "HLP (steps)", "book": bname, "steps": len(v), "corr": float(np.corrcoef(v, c)[0, 1]),
                        "spearman": float(pd.Series(v).corr(pd.Series(c), method="spearman")),
                        "book_bp_in_hlp_worst3": [round(1e4 * x, 1) for x in c[np.argsort(v)[:3]]],
                        "hlp_bp_in_book_worst3": [round(1e4 * x, 1) for x in v[np.argsort(c)[:3]]],
                        "worst3_dates": list(d[np.argsort(c)[:3]])})
    hco = pd.DataFrame(hco)
    hco.to_csv(OUT / "comove_hlp_steps.csv", index=False)
    print(hco.to_string(index=False))
    hc = haircut_table(summ, roll)
    hc.to_csv(OUT / "haircut.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", "{:.2f}".format):
        print(hc.to_string(index=False))
    pw = power_table(daily, st)
    pw.to_csv(OUT / "power.csv", index=False)
    print(pw.to_string(index=False))
    mix = []
    for bname, b, lo, hi in (("A1 Kraken+HL", a1, "2025-12-08", "2026-11-10"), ("A4 12 pairs", a4, "2025-01-17", "2026-09-30"),
                             ("A4 12 pairs", a4, "2026-01-01", "2026-09-30")):
        jn = pd.concat([daily["LLP"].rename("v"), b.rename("b")], axis=1).dropna()
        jn = jn[(jn.index >= lo) & (jn.index <= hi)]
        for w in (0.0, 0.25, 0.5, 1.0):
            x = w * jn.v + (1 - w) * jn.b
            nav = (1 + x).cumprod()
            mix.append({"book": bname, "from": lo, "to": hi, "days": len(x), "llp_weight": w, "bp_day": 1e4 * x.mean(),
                        "sd_bp": 1e4 * x.std(ddof=1), "sharpe_ann": float(x.mean() / x.std(ddof=1) * np.sqrt(365)),
                        "worst_bp": 1e4 * x.min(), "worst_day": str(x.idxmin().date()),
                        "max_dd_pct": 100 * vn.drawdown_stats(nav)["max_dd"]})
    mix = pd.DataFrame(mix)
    mix.to_csv(OUT / "mix_llp_carry.csv", index=False)
    with pd.option_context("display.width", 250, "display.float_format", "{:.2f}".format):
        print(mix.to_string(index=False))
    hg = hedged_table(daily, tb)
    hg.to_csv(OUT / "hedged_vs_r449.csv", index=False)
    with pd.option_context("display.width", 250, "display.float_format", "{:.3f}".format):
        print(hg.to_string(index=False))
    ek = ekill_table(daily, tb)
    ek.to_csv(OUT / "ekill_llp.csv", index=False)
    print(ek.to_string(index=False))
    meta = {"tbill_check": tcheck, "jlp_second_source": jlp_check, "llp_second_source": llp_check, "gaps_over_1d": gaps,
            "hlp_stub": st[st.source != "fresh allTime"].reset_index().astype(str).to_dict("records")}
    (OUT / "checks.json").write_text(json.dumps(meta, indent=1, default=str) + "\n")
    print(json.dumps(meta["hlp_stub"], indent=0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
