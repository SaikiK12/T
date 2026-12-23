"""Lane x_attention_v1 (R863): Wikipedia-pageview attention as a predictor of crypto returns (M937).
See experiments/x_attention_v1/PREREG.md.

Usage:
  python scripts/run_x_attention.py power   # before the freeze: pageviews + the `day` column of price files only
  python scripts/run_x_attention.py run     # after the freeze: verify(), one read (results/.read_started)
All price, kline and funding rows are filtered to < 2026-10-01 (and outside 2020, reserved) at read time.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import attention as at  # noqa: E402
from lab import prereg  # noqa: E402
from lab.convex import ols_cluster  # noqa: E402
from lab.e_tsmom import book, coin_inputs, eligible, max_drawdown, nw_ols_alpha, raw_weights  # noqa: E402

LANE = ROOT / "experiments" / "x_attention_v1"
OUT = LANE / "results"
WIKI = ROOT / "data" / "attention_wiki_20261223" / "views_daily.csv.gz"
PRICES = ROOT / "data" / "e_longhist"
KL = ROOT / "data" / "klines_1h"
FUND = ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet"
CUT, LAST = "2026-10-01", "2026-09-30"
ALTS = ["BNB", "XRP", "ADA", "DOGE", "TRX", "LINK", "BCH", "XLM", "LTC", "HBAR", "ETC", "ATOM", "ALGO", "XTZ", "NEO",
        "ZEC", "DASH"]  # R800's 18 alts minus VET (no English Wikipedia article)
FILES = {"BTC": "bitstamp_BTCUSD", "ETH": "coinbase_ETHUSD", **{c: f"binance_{c}USDT" for c in ALTS}}
COINS = list(FILES)
PERP = {"1x": 0.0006, "2x": 0.0012, "3x": 0.0018}
SPOT = {"1x": 0.0012, "2x": 0.0024, "3x": 0.0036}
BOOK_WINDOW = ("2021-05-01", LAST)
W1, W2 = ("2015-07-01", "2019-12-31"), ("2021-01-01", LAST)
CASH_BP = 1.13
TRIALS = 10
SD_ASSUMED = {"BTC": 0.10, "ETH": 0.13, "panel": 0.15}  # weekly return sd assumed for power (no price statistic)
RHO_E = 0.6  # assumed within-week correlation of coin return residuals (power only)


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_views():
    v = pd.read_csv(WIKI, dtype={"day": str})
    v["day"] = pd.to_datetime(v["day"])
    en = v[v["project"] == "en.wikipedia"].groupby(["coin", "day"])["views"].sum()
    ml = v[v["coin"].isin(["BTC", "ETH"])].groupby(["coin", "day"])["views"].sum()
    return en, ml


def zpanel(series_by_coin) -> pd.DataFrame:
    out = {}
    for c in series_by_coin.index.get_level_values(0).unique():
        w = at.weekly_views(series_by_coin.loc[c])
        out[c] = at.realtime_z(at.abnormal(w))
    return pd.DataFrame(out).sort_index()


def price_days(coin) -> pd.DatetimeIndex:
    t = pq.read_table(PRICES / f"{FILES[coin]}.parquet", columns=["day"],
                      filters=[[("day", "<", "2020-01-01")], [("day", ">=", "2021-01-01"), ("day", "<", CUT)]])
    return pd.DatetimeIndex(pd.to_datetime(t.column("day").to_pylist()))


def in_sample(weeks: pd.DatetimeIndex, days_avail: pd.DatetimeIndex, horizon: int) -> np.ndarray:
    ok = np.ones(len(weeks), bool)
    avail = set(days_avail)
    for k in (at.LAG_DAYS, at.LAG_DAYS + horizon):
        ok &= np.array([(w + pd.Timedelta(days=k)) in avail for w in weeks], dtype=bool)
    return ok


def power():
    en, _ = load_views()
    z = zpanel(en)
    rows, nweeks = {}, {}
    for c in COINS:
        if c not in z:
            continue
        zc = z[c].dropna()
        days = price_days(c)
        ok1 = in_sample(zc.index, days, 7)
        okr = in_sample(zc.index, days, 56) & in_sample(zc.index, days, 21)
        nweeks[c] = (int(ok1.sum()), int(okr.sum()))
    zz = z[[c for c in COINS if c in z]]
    corr = zz.corr(min_periods=52).to_numpy()
    rho_z = float(np.nanmean(corr[np.triu_indices_from(corr, 1)]))
    m_bar = float(zz.notna().sum(axis=1)[zz.notna().sum(axis=1) > 0].mean())
    ac = {l: float(np.nanmean([z[c].autocorr(l) for c in zz])) for l in range(1, 5)}
    n_btc, n_eth = nweeks["BTC"][0], nweeks["ETH"][0]
    n_pan = sum(v[0] for v in nweeks.values())
    n_pan_r = sum(v[1] for v in nweeks.values())
    deff = 1 + (m_bar - 1) * rho_z * RHO_E
    infl_rev = 1 + 2 * sum(ac[l] * (5 - l) / 5 for l in range(1, 5))
    k = 2.80  # z_{0.975} + z_{0.80}
    mde = {
        "H1a_BTC_1w": k * SD_ASSUMED["BTC"] / np.sqrt(n_btc),
        "H1b_ETH_1w": k * SD_ASSUMED["ETH"] / np.sqrt(n_eth),
        "H1c_panel_1w": k * SD_ASSUMED["panel"] * np.sqrt(deff / n_pan),
        "H2a_BTC_rev": k * SD_ASSUMED["BTC"] * np.sqrt(5 * infl_rev / nweeks["BTC"][1]),
        "H2b_ETH_rev": k * SD_ASSUMED["ETH"] * np.sqrt(5 * infl_rev / nweeks["ETH"][1]),
        "H2c_panel_rev": k * SD_ASSUMED["panel"] * np.sqrt(5 * infl_rev * deff / n_pan_r),
        "H1a_BTC_1w_sd16.6": k * 0.1664 / np.sqrt(n_btc),
    }
    # H3: alpha of a 50%-exposure long/flat book on the always-long book, daily, 2021-05..2026-09 (1,979 days),
    # residual sd = 0.5 x daily sd; daily sd of the 50/50 BTC+ETH book assumed 3.3% (power only)
    t_days = (pd.Timestamp(BOOK_WINDOW[1]) - pd.Timestamp(BOOK_WINDOW[0])).days + 1
    mde["H3_book_alpha_bp_day"] = k * 0.5 * 0.033 / np.sqrt(t_days) * 1e4
    res = {"computed_utc": now(), "n_weeks_1w": nweeks, "n_btc": n_btc, "n_eth": n_eth, "n_panel_1w": n_pan,
           "n_panel_rev": n_pan_r, "mean_coins_per_week": m_bar, "rho_z_pairwise": rho_z, "rho_e_assumed": RHO_E,
           "deff_panel": deff, "z_autocorr_mean": ac, "rev_overlap_inflation": infl_rev, "sd_assumed": SD_ASSUMED,
           "mde_slope_per_sd": mde, "book_days": t_days,
           "note": "pageviews and the day column of price files only; no return was read"}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


# ---------------------------------------------------------------- run (after the freeze) --------------------------
def load_closes() -> pd.DataFrame:
    filt = [[("day", "<", "2020-01-01")], [("day", ">=", "2021-01-01"), ("day", "<", CUT)]]
    cols = {}
    for c, f in FILES.items():
        df = pd.read_parquet(PRICES / f"{f}.parquet", columns=["day", "close"], filters=filt)
        assert df["day"].max() < CUT and not df["day"].str.startswith("2020").any()
        s = df.set_index("day")["close"].astype(float)
        s.index = pd.to_datetime(s.index)
        cols[c] = s
    x = pd.DataFrame(cols)
    return x.reindex(pd.date_range(x.index.min(), LAST, freq="D"))


def load_perp():
    lo = int(pd.Timestamp("2021-01-01", tz="UTC").timestamp() * 1000)
    hi = int(pd.Timestamp(CUT, tz="UTC").timestamp() * 1000)
    closes = {}
    for c in ("BTC", "ETH"):
        k = pd.read_parquet(KL / f"{c}USDT.parquet", columns=["t", "close"],
                            filters=[("t", ">=", lo), ("t", "<", hi)])
        assert k["t"].max() < hi
        k["ts"] = pd.to_datetime(k["t"], unit="ms")
        last = k[k["ts"].dt.hour == 23].copy()  # the 23:00 bar closes at 24:00 UTC = the daily close
        last["day"] = last["ts"].dt.normalize()
        closes[c] = last.set_index("day")["close"].astype(float)
    cl = pd.DataFrame(closes).reindex(pd.date_range("2021-01-01", LAST, freq="D"))
    h = pd.read_parquet(FUND, columns=["asset", "venue", "hour", "rate_per_hour", "guard"],
                        filters=[("venue", "==", "binance"), ("asset", "in", ["BTCUSDT", "ETHUSDT"]),
                                 ("hour", ">=", lo), ("hour", "<", hi)])
    assert h["hour"].max() < hi
    h = h[h["guard"] == "ref"].copy()
    h["day"] = pd.to_datetime(h["hour"], unit="ms").dt.normalize()
    f = h.groupby(["day", "asset"])["rate_per_hour"].sum().unstack().reindex(cl.index)
    f.columns = [c[:-4] for c in f.columns]
    return cl, f


def build_panel(z: pd.DataFrame, closes: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for c in COINS:
        if c not in z:
            continue
        zc = z[c].dropna()
        tg = at.targets(closes[c], zc.index)
        d = pd.DataFrame({"coin": c, "week": zc.index, "z": zc.to_numpy(), "r1": tg["r1"].to_numpy(),
                          "rrev": tg["rrev"].to_numpy()})
        rows.append(d)
    p = pd.concat(rows, ignore_index=True)
    return p


def ts_test(p, coin, y, lag, zcol="z"):
    d = p[(p["coin"] == coin)].dropna(subset=[zcol, y]).sort_values("week")
    r = at.ols_nw(d[y], d[zcol], lag)
    return {**r, "first": str(d["week"].min().date()), "last": str(d["week"].max().date())}


def panel_test(p, y, lag, fe=False):
    d = p.dropna(subset=["z", y]).sort_values("week").copy()
    if fe:
        d = d[d.groupby("week")["z"].transform("count") >= 3].copy()
        for col in ("z", y):
            d[col] = d[col] - d.groupby("week")[col].transform("mean")
    if lag == 0:
        r = ols_cluster(d[y], d["z"], d["week"].to_numpy())
    else:
        r = at.ols_dk(d[y], d["z"], d["week"].to_numpy(), lag)
    return {**r, "first": str(d["week"].min().date()), "last": str(d["week"].max().date()),
            "coins": int(d["coin"].nunique())}


def books(z, closes_perp, fund, closes_spot):
    """Daily books per coin and cost level; returns dict[(book, coin, impl, lvl)] -> DataFrame from lab.e_tsmom.book."""
    out = {}
    for impl, cl, costs, fd, (lo, hi) in (("perp", closes_perp, PERP, fund, BOOK_WINDOW),
                                          ("spot_w1", closes_spot[["BTC", "ETH"]], SPOT, None, W1)):
        r, sig, v = coin_inputs(cl)
        el_tr = eligible(r, sig, v)
        w_tr = raw_weights(sig, v, "BLEND_LF")
        days = cl.index
        for c in ("BTC", "ETH"):
            tw = at.daily_target_weight(z[c].dropna(), days)
            # lab.e_tsmom.book holds w_raw[d - 2] over day d: shift the day-d target back by 2
            w_att = tw.shift(-2).to_frame(c)
            el_att = (tw.notna() & r[c].notna()).to_frame(c)
            w_all = pd.DataFrame(1.0, index=days, columns=[c])
            el_all = r[[c]].notna()
            for lvl, cost in costs.items():
                f = fd[[c]] if fd is not None else None
                for name, w, el in (("attention", w_att, el_att), ("always_long", w_all, el_all),
                                    ("trend_R800", w_tr[[c]], el_tr[[c]])):
                    if impl == "spot_w1" and name == "trend_R800":
                        continue
                    b = book(r[[c]], w, el, cost, f)
                    out[(name, c, impl, lvl)] = b.loc[lo:hi]
    return out


def profile(net: pd.Series) -> dict:
    m = (1.0 + net).groupby(net.index.to_period("M")).prod() - 1.0
    g = at.gain_profile(m)
    return {"mean_bp_day": float(net.mean() * 1e4), "sharpe_ann": float(net.mean() / net.std() * np.sqrt(365)),
            "maxdd": max_drawdown(net.values), **g}


def run():
    sha = prereg.verify(LANE / "PREREG.md")
    OUT.mkdir(parents=True, exist_ok=True)
    flag = OUT / ".read_started"
    if flag.exists():
        raise SystemExit("results/.read_started exists: the one read of this lane was already made")
    flag.write_text(now() + "\n")
    en, ml = load_views()
    z = zpanel(en)
    zml = zpanel(ml)
    closes = load_closes()
    p = build_panel(z, closes)
    p = p.merge(zml.stack().rename("z_ml").reset_index().rename(columns={"level_0": "week", "level_1": "coin"}),
                on=["week", "coin"], how="left")
    p.to_csv(OUT / "panel.csv.gz", index=False, float_format="%.6g")
    tests = {}
    tests["H1a_BTC_1w"] = ts_test(p, "BTC", "r1", 4)
    tests["H1b_ETH_1w"] = ts_test(p, "ETH", "r1", 4)
    tests["H1c_panel_1w"] = panel_test(p, "r1", 0)
    tests["H2a_BTC_rev"] = ts_test(p, "BTC", "rrev", 8)
    tests["H2b_ETH_rev"] = ts_test(p, "ETH", "rrev", 8)
    tests["H2c_panel_rev"] = panel_test(p, "rrev", 8)
    tests["S1_panel_weekFE_1w"] = panel_test(p, "r1", 0, fe=True)
    tests["S2a_BTC_ml_1w"] = ts_test(p, "BTC", "r1", 4, "z_ml")
    tests["S2b_ETH_ml_1w"] = ts_test(p, "ETH", "r1", 4, "z_ml")
    # descriptive (not trials): sub-windows and the DK cross-check of H1c
    desc = {}
    for wn, (lo, hi) in (("W1", W1), ("W2", W2)):
        q = p[(p["week"] >= lo) & (p["week"] <= hi)]
        desc[f"BTC_1w_{wn}"] = ts_test(q, "BTC", "r1", 4)
        desc[f"ETH_1w_{wn}"] = ts_test(q, "ETH", "r1", 4)
        desc[f"panel_1w_{wn}"] = panel_test(q, "r1", 0)
        desc[f"panel_rev_{wn}"] = panel_test(q, "rrev", 8)
    desc["H1c_dk_lag4"] = panel_test(p, "r1", 4)
    q = p[p["week"] >= "2026-01-01"]
    desc["panel_1w_2026"] = panel_test(q, "r1", 0)
    # books
    closes_perp, fund = load_perp()
    bk = books(z, closes_perp, fund, closes)
    prof = []
    comb = {}
    for (name, c, impl, lvl), b in bk.items():
        prof.append({"book": name, "coin": c, "impl": impl, "cost": lvl, "exposure": float(b["exposure"].mean()),
                     "funding_bp_day": float(b["funding"].mean() * 1e4), "cost_bp_day": float(b["cost"].mean() * 1e4),
                     **profile(b["net"])})
        comb.setdefault((name, impl, lvl), []).append(b["net"])
    for (name, impl, lvl), parts in comb.items():
        net = pd.concat(parts, axis=1).mean(axis=1)
        comb[(name, impl, lvl)] = net
        prof.append({"book": name, "coin": "BTC+ETH", "impl": impl, "cost": lvl, **profile(net)})
    prof = pd.DataFrame(prof)
    prof.to_csv(OUT / "books.csv", index=False, float_format="%.6g")
    h3 = {}
    for lvl in PERP:
        a_net, l_net, t_net = (comb[("attention", "perp", lvl)], comb[("always_long", "perp", lvl)],
                               comb[("trend_R800", "perp", lvl)])
        alpha, t_alpha, beta = nw_ols_alpha(a_net.values, l_net.values, 10)
        a2, t2, b2 = nw_ols_alpha(a_net.values, t_net.values, 10)
        diff = (a_net - t_net)
        from lab.stats import newey_west_t
        n_, m_, t_d = newey_west_t(diff.values, 10)
        h3[lvl] = {"alpha_bp_day_on_long": alpha * 1e4, "t_alpha": t_alpha, "beta": beta,
                   "alpha_bp_day_on_trend": a2 * 1e4, "t_alpha_trend": t2, "mean_bp_day": float(a_net.mean() * 1e4),
                   "minus_trend_bp_day": m_ * 1e4, "t_minus_trend": t_d, "days": int(len(a_net))}
    pd.DataFrame({f"{k[0]}_{k[2]}": v for k, v in comb.items() if k[1] == "perp"}).to_csv(
        OUT / "daily_perp_books.csv.gz", float_format="%.6g")
    # second-source price check: Binance perp daily closes vs e_longhist (Bitstamp BTC, Coinbase ETH), weekly returns
    chk = {}
    for c in ("BTC", "ETH"):
        a = np.log(closes_perp[c]).diff(7).loc["2021-01-08":LAST:7]
        b = np.log(closes[c]).diff(7).reindex(a.index)
        ok = a.notna() & b.notna()
        chk[c] = {"weeks": int(ok.sum()), "corr": float(np.corrcoef(a[ok], b[ok])[0, 1]),
                  "mean_abs_diff_bp": float((a[ok] - b[ok]).abs().mean() * 1e4)}
    bar = 2.81  # lane Bonferroni, 10 trials, two-sided 5%
    v = {}
    for k_, r_ in tests.items():
        sign = -1 if k_.startswith("H2") else 1
        v[k_] = "SUPPORTED" if sign * r_["t_b"] >= 2.0 else ("REVERSED" if sign * r_["t_b"] <= -2.0 else "NULL")
    h3v = "SUPPORTED" if (h3["2x"]["t_alpha"] >= 2.0 and h3["2x"]["mean_bp_day"] > CASH_BP) else "NULL"
    primary = [k_ for k_ in tests if k_.startswith("H")]
    lane = ("PASS0" if any(v[k_] == "SUPPORTED" and abs(tests[k_]["t_b"]) >= bar for k_ in primary if k_.startswith("H1"))
            and h3v == "SUPPORTED" else ("PARTIAL" if any(v[k_] == "SUPPORTED" for k_ in primary) or h3v ==
                                         "SUPPORTED" else "NULL0"))
    dec = {"lane": "x_attention_v1", "round": "R863", "prereg_sha256": sha, "run_utc": now(), "trials": TRIALS,
           "lane_bonferroni_t": bar, "tests": tests, "verdicts": v, "H3": h3, "H3_verdict": h3v, "descriptive": desc,
           "price_check": chk, "lane_verdict": lane,
           "panel_rows": {"r1": int(p.dropna(subset=["z", "r1"]).shape[0]),
                          "rrev": int(p.dropna(subset=["z", "rrev"]).shape[0])}}
    (OUT / "decision.json").write_text(json.dumps(dec, indent=1, default=float) + "\n")
    print(json.dumps({k_: {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in r_.items()}
                      for k_, r_ in tests.items()}, indent=1))
    print(json.dumps(h3, indent=1, default=float))
    print("verdicts", v, "H3", h3v, "lane", lane)
    print(json.dumps(chk))


if __name__ == "__main__":
    {"power": power, "run": run}[sys.argv[1]]()
