"""Independent checks of material equations and claims from the economic / market-structure / practitioner schools
(ATLAS-E unit, 2026-12-22). Descriptive only: no trading rule is scored, no round is registered.

Each check recomputes a published equation or claim by a route the source does not use (simulation, root finding, a
hand-computed textbook case, or the lab's own data), and records the gap:

1. kyle       Kyle (1985) single auction: lambda = sigma_v / (2 sigma_u), beta = sigma_u / sigma_v. Checked by simulating
              the insider's order flow and running the market maker's regression lambda = Cov(v, y) / Var(y), and by a
              grid search for the insider's best response beta = 1 / (2 lambda).
2. gm         Glosten-Milgrom (1985) sequential trade quotes by Bayes' rule; known answers from Hasbrouck, Securities
              Trading: Principles and Procedures (draft 13c, 2022), ch. 13 problems 13.2-13.3 (ask 102.34 and 102.55);
              spread = mu (v_high - v_low) at an even prior; Monte Carlo check that the quotes break even.
3. hmrw       He-Manela-Ross-von Wachter Corollary 2 (clamped funding, r < iota): F/S = kappa / (kappa + gamma - r),
              checked by root finding on the funding rule; the band where funding is pinned at iota; on data, the share
              of Hyperliquid hourly settlements below / at / above the iota floor by year (rows before 2026-10-01).
4. impact     Concave (square-root type) impact, Toth et al. (2011) Delta = Y sigma sqrt(Q / V): exponent of aggregate
              1-minute impact on Binance USD-M aggTrades (discovery-era days 2023-08..2024-01 only). No metaorder ids
              are held, so this tests concavity of aggregate impact, not the metaorder law itself.
5. carry_skew Brunnermeier-Nagel-Pedersen (2008): carry earns a premium with negative skewness, larger for higher carry.
              Skewness of the lab's pre-cost daily pair series (experiments/a_carrypool_fwd/power/pair_daily.csv.gz,
              dates before 2026-10-01 only) and its cross-pair rank correlation with mean funding.
6. flaw       Grinold's fundamental law IR = IC sqrt(N) and Ding's (2010) generalisation with time-varying IC,
              IR = IC_bar sqrt(N) / sqrt(1 + N sd_IC^2) (derived here), by simulation.
7. lvr        Milionis-Moallemi-Roughgarden-Zhang eq. (19): a constant-product pool loses sigma^2 / 8 of its value per
              unit time to arbitrageurs (LVR); checked by simulating discrete arbitrage on a GBM path.
8. bcs        Budish-Cramton-Shim (2015) eq. (4), k = 1: the sniping spread solves
              lam_invest s/2 = lam_jump Pr(J > s/2) E[J - s/2 | J > s/2], independent of the number of firms N;
              root found with N kept in the equation (exponential jumps), and Duffie's (2010) available-capital share
              1 - q + q/k.

Outputs docs/reviews/method_atlas_econ_20261222/checks.json (+ hl_floor.csv, impact.csv, carry_skew.csv).

usage: python scripts/atlas_econ_checks.py [--out DIR] [--quick]
"""
import argparse
import io
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CUT = "2026-10-01"                      # every Kraken/Binance/Gate/HL all-coin window reserved from here (radar denylist)
CUT_MS = 1790812800000                  # 2026-10-01T00:00:00Z in ms
HL_IOTA_8H = 1e-4                       # Hyperliquid interest term, 0.01% per 8 h
HL_GAMMA_8H = 5e-4                      # clamp half-width, 0.05% per 8 h
IMPACT_DAYS = ("2023-08-22", "2023-11-27", "2024-01-12")   # R701 discovery era; its holdout starts 2025-07-01
IMPACT_SYMBOLS = ("SOLUSDT", "DOGEUSDT", "LINKUSDT")


# 1. Kyle -------------------------------------------------------------------------------------------------------------
def kyle_equilibrium(sigma_v, sigma_u):
    """Single-auction Kyle equilibrium: (beta, lambda) with x = beta (v - p0), p = p0 + lambda y."""
    return sigma_u / sigma_v, sigma_v / (2.0 * sigma_u)


def kyle_check(sigma_v=2.0, sigma_u=5.0, n=400_000, seed=0):
    beta, lam = kyle_equilibrium(sigma_v, sigma_u)
    rng = np.random.default_rng(seed)
    v = rng.normal(0.0, sigma_v, n)
    u = rng.normal(0.0, sigma_u, n)
    y = beta * v + u
    lam_hat = float(np.cov(v, y)[0, 1] / np.var(y, ddof=1))          # market maker's regression of value on flow
    # insider best response to lam: maximise E[x (v - lam (x + u))] = beta sigma_v^2 - lam beta^2 sigma_v^2 over beta
    grid = np.linspace(0.01, 3.0 * beta, 30001)
    profit = grid * sigma_v ** 2 - lam * grid ** 2 * sigma_v ** 2
    beta_br = float(grid[np.argmax(profit)])
    return {"beta": beta, "lambda": lam, "lambda_regression": lam_hat, "lambda_rel_err": abs(lam_hat / lam - 1),
            "beta_best_response": beta_br, "beta_rel_err": abs(beta_br / beta - 1),
            "insider_profit_per_trade": float(np.mean((beta * v) * (v - lam * y))),
            "insider_profit_theory": sigma_v * sigma_u / 2.0}


# 2. Glosten-Milgrom --------------------------------------------------------------------------------------------------
def gm_quotes(v_low, v_high, p_high, mu, p_buy_uninformed=0.5):
    """Break-even ask and bid when a share mu of traders knows the value and the rest buy with prob p_buy_uninformed."""
    p_low = 1.0 - p_high
    u = 1.0 - mu
    buy_high = p_high * (u * p_buy_uninformed + mu)
    buy_low = p_low * u * p_buy_uninformed
    sell_high = p_high * u * (1.0 - p_buy_uninformed)
    sell_low = p_low * (u * (1.0 - p_buy_uninformed) + mu)
    ask = (buy_high * v_high + buy_low * v_low) / (buy_high + buy_low)
    bid = (sell_high * v_high + sell_low * v_low) / (sell_high + sell_low)
    return ask, bid


def gm_check(n=400_000, seed=1):
    ask1, _ = gm_quotes(100.0, 110.0, 0.2, 0.1)                       # Hasbrouck STPP problem 13.2
    ask2, _ = gm_quotes(100.0, 110.0, 0.2, 0.1, p_buy_uninformed=0.3)  # problem 13.3
    a, b = gm_quotes(99.0, 101.0, 0.5, 0.25)
    rng = np.random.default_rng(seed)                                  # Monte Carlo: dealer's mean P&L per trade
    v = np.where(rng.random(n) < 0.2, 110.0, 100.0)
    informed = rng.random(n) < 0.1
    buy = np.where(informed, v == 110.0, rng.random(n) < 0.5)
    ask, bid = gm_quotes(100.0, 110.0, 0.2, 0.1)
    pnl = np.where(buy, ask - v, v - bid)
    return {"ask_13_2": ask1, "ask_13_2_published": 102.34, "ask_13_3": ask2, "ask_13_3_published": 102.55,
            "spread_even_prior": a - b, "spread_theory_mu_dv": 0.25 * 2.0,
            "dealer_mean_pnl_per_trade": float(pnl.mean()), "dealer_pnl_se": float(pnl.std(ddof=1) / math.sqrt(n))}


# 3. HMRW band and the Hyperliquid floor ------------------------------------------------------------------------------
def clamp(x, lo, hi):
    return np.minimum(np.maximum(x, lo), hi)


def funding_rule(p, kappa=1.0, gamma=HL_GAMMA_8H, iota=HL_IOTA_8H):
    """Funding per 8 h for relative premium p = (F - S)/F: kappa p + clamp(iota - kappa p, -gamma, gamma)."""
    return kappa * p + clamp(iota - kappa * p, -gamma, gamma)


def hmrw_premium(r, kappa=1.0, gamma=HL_GAMMA_8H, iota=HL_IOTA_8H):
    """No-arbitrage premium solving funding_rule(p) = r by bisection (r != iota), and the band when r == iota."""
    if abs(r - iota) < 1e-15:
        return ((iota - gamma) / kappa, (iota + gamma) / kappa)
    lo, hi = -1.0, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if funding_rule(mid, kappa, gamma, iota) < r:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def hmrw_check(r_annual=0.04, kappa=1.0):
    r8 = r_annual / (365.0 * 3.0)
    p = hmrw_premium(r8, kappa)
    f_over_s_root = 1.0 / (1.0 - p)
    f_over_s_corollary = kappa / (kappa + HL_GAMMA_8H - r8)
    band = hmrw_premium(HL_IOTA_8H, kappa)
    return {"r_per_8h": r8, "premium_root": p, "premium_corollary": (r8 - HL_GAMMA_8H) / kappa,
            "F_over_S_root": f_over_s_root, "F_over_S_corollary": f_over_s_corollary,
            "F_over_S_abs_err": abs(f_over_s_root - f_over_s_corollary),
            "floor_band_premium_per_8h": list(band), "floor_bp_per_day": HL_IOTA_8H * 3 * 1e4,
            "cash_bp_per_day_at_r": r8 * 3 * 1e4}


def classify_hl_hours(rate_per_hour, tol=1e-12):
    """-1 below the iota floor, 0 exactly at it (premium inside the clamp band), +1 above it."""
    floor = HL_IOTA_8H / 8.0
    r = np.asarray(rate_per_hour, dtype=float)
    return np.where(np.abs(r - floor) <= tol, 0, np.where(r < floor, -1, 1))


def hl_floor_footprint(fund_dir, max_files=None):
    """Share of Hyperliquid main-dex hourly settlements below / at / above the floor, by year, rows before CUT only."""
    import pyarrow.dataset as ds
    files = sorted(p for p in Path(fund_dir).glob("*.parquet") if "_" not in p.stem)   # main dex only (no abcd_ HIP-3)
    if max_files:
        files = files[:max_files]
    parts = []
    for f in files:
        t = ds.dataset(f).to_table(filter=ds.field("t") < CUT_MS, columns=["t", "rate_per_hour", "interval_h"])
        d = t.to_pandas()
        d = d[d["interval_h"] == 1.0]
        if len(d):
            parts.append(pd.DataFrame({"month": pd.to_datetime(d["t"], unit="ms", utc=True).dt.strftime("%Y-%m").values,
                                       "cls": classify_hl_hours(d["rate_per_hour"].values)}))
    a = pd.concat(parts, ignore_index=True)
    assert a["month"].max() < CUT[:7]
    agg = dict(n="size", below=lambda s: float((s == -1).mean()), at_floor=lambda s: float((s == 0).mean()),
               above=lambda s: float((s == 1).mean()))
    a["year"] = a["month"].str[:4].astype(int)
    return a.groupby("year")["cls"].agg(**agg).reset_index(), a.groupby("month")["cls"].agg(**agg).reset_index(), len(files)


# 4. Aggregate impact on Binance aggTrades ----------------------------------------------------------------------------
def minute_bins(df, minutes=1):
    """Signed USD flow Q and log return per bin from aggTrades (is_buyer_maker true = seller-initiated)."""
    t = df["transact_time"].to_numpy() // (60_000 * minutes)
    px = df["price"].to_numpy(float)
    usd = px * df["quantity"].to_numpy(float)
    sgn = np.where(df["is_buyer_maker"].astype(str).str.lower().to_numpy() == "true", -1.0, 1.0)
    g = pd.DataFrame({"t": t, "q": sgn * usd, "v": usd, "px": px}).groupby("t")
    out = pd.DataFrame({"Q": g["q"].sum(), "V": g["v"].sum(), "last": g["px"].last()})
    out["ret"] = np.log(out["last"]).diff()
    return out.dropna()


def impact_exponent(bins, n_buckets=10, top=5):
    """Fit E[ret sign(Q)] = c |q|^delta over the top `top` of `n_buckets` |q| quantile buckets, q = Q / daily volume,
    with ret in units of daily sigma. Returns (delta, Y at the median of the fitted buckets, bucket table)."""
    day_v = bins["V"].sum()
    sigma_day = bins["ret"].std(ddof=1) * math.sqrt(len(bins))
    q = (bins["Q"] / day_v).to_numpy()
    resp = (bins["ret"].to_numpy() * np.sign(q)) / sigma_day
    aq = np.abs(q)
    edges = np.quantile(aq, np.linspace(0, 1, n_buckets + 1))
    rows = []
    for i in range(n_buckets):
        m = (aq >= edges[i]) & (aq <= edges[i + 1]) if i == n_buckets - 1 else (aq >= edges[i]) & (aq < edges[i + 1])
        if m.sum() > 5:
            rows.append((float(np.mean(aq[m])), float(np.mean(resp[m])), int(m.sum())))
    tab = pd.DataFrame(rows, columns=["abs_q", "resp_sigma", "n"])
    fit = tab.tail(top)
    fit = fit[fit["resp_sigma"] > 0]
    if len(fit) < 3:
        return float("nan"), float("nan"), tab
    delta, logc = np.polyfit(np.log(fit["abs_q"]), np.log(fit["resp_sigma"]), 1)
    y_mid = float(np.median(fit["resp_sigma"] / np.sqrt(fit["abs_q"])))
    return float(delta), y_mid, tab


def read_aggtrades(path):
    with zipfile.ZipFile(path) as z:
        name = z.namelist()[0]
        return pd.read_csv(io.BytesIO(z.read(name)),
                           usecols=["price", "quantity", "transact_time", "is_buyer_maker"])


def impact_check(tick_dir, symbols=IMPACT_SYMBOLS, days=IMPACT_DAYS):
    rows = []
    for s in symbols:
        for d in days:
            assert d < "2025-07-01", "only R701 discovery-era days"
            p = Path(tick_dir) / s / f"{s}-aggTrades-{d}.zip"
            if not p.exists():
                continue
            for mins in (1, 5):
                b = minute_bins(read_aggtrades(p), mins)
                delta, y_mid, _ = impact_exponent(b)
                rows.append({"symbol": s, "day": d, "minutes": mins, "bins": len(b), "delta": delta, "Y_mid": y_mid})
    return pd.DataFrame(rows)


# 5. Carry-crash skewness ---------------------------------------------------------------------------------------------
def skew_kurt(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    m = x.mean()
    s = x.std(ddof=0)
    return float(np.mean((x - m) ** 3) / s ** 3), float(np.mean((x - m) ** 4) / s ** 4 - 3.0)


def cut_pair_daily(df):
    out = df[df["date"].astype(str) < CUT].copy()
    assert out["date"].astype(str).max() < CUT
    return out


def carry_skew_check(path, min_days=200):
    d = cut_pair_daily(pd.read_csv(path))
    d = d[d["held"] > 0]
    rows = []
    for pair, g in d.groupby("pair"):
        if len(g) < min_days:
            continue
        sk, ku = skew_kurt(g["gross_bp"])
        wk = g.assign(w=pd.to_datetime(g["date"]).dt.to_period("W")).groupby("w")["gross_bp"].sum()
        skw, _ = skew_kurt(wk)
        worst5 = float(g["gross_bp"][g["gross_bp"] <= g["gross_bp"].quantile(0.05)].sum())
        total = float(g["gross_bp"].sum())
        rows.append({"pair": pair, "days": len(g), "first": g["date"].min(), "last": g["date"].max(),
                     "mean_funding_bp": g["funding_bp"].mean(), "mean_gross_bp": g["gross_bp"].mean(),
                     "skew_daily": sk, "exkurt_daily": ku, "skew_weekly": skw,
                     "worst_day_bp": float(g["gross_bp"].min()),
                     "worst_day": str(g.loc[g["gross_bp"].idxmin(), "date"]),
                     "worst5pct_days_sum_bp": worst5, "total_bp": total,
                     "worst5pct_share_of_total": -worst5 / total if total > 0 else float("nan")})
    t = pd.DataFrame(rows).sort_values("mean_funding_bp", ascending=False)
    rho = float(pd.Series(t["mean_funding_bp"].values).corr(pd.Series(t["skew_daily"].values), method="spearman"))
    return t, rho


# 6. Fundamental law --------------------------------------------------------------------------------------------------
def flaw_ir(ic_mean, n_assets, ic_sd=0.0, periods=8000, seed=2):
    """Simulated IR of a book long z_i (unit forecasts) when realised returns load IC_t on the forecast."""
    rng = np.random.default_rng(seed)
    ic_t = ic_mean + ic_sd * rng.standard_normal(periods)
    z = rng.standard_normal((periods, n_assets))
    e = rng.standard_normal((periods, n_assets))
    r = ic_t[:, None] * z + np.sqrt(np.clip(1 - ic_t[:, None] ** 2, 0, None)) * e
    pnl = (z * r).sum(axis=1)
    return float(pnl.mean() / pnl.std(ddof=1))


def flaw_theory(ic_mean, n_assets, ic_sd=0.0):
    return ic_mean * math.sqrt(n_assets) / math.sqrt(1.0 + n_assets * ic_sd ** 2)


def flaw_check(quick=False):
    per = 3000 if quick else 8000
    cases = [(0.05, 1, 0.0), (0.05, 100, 0.0), (0.02, 400, 0.0), (0.05, 100, 0.05), (0.02, 400, 0.03)]
    out = []
    for ic, n, sd in cases:
        out.append({"ic": ic, "n": n, "ic_sd": sd, "ir_sim": flaw_ir(ic, n, sd, periods=max(per, 400_000 // n)),
                    "ir_theory": flaw_theory(ic, n, sd), "ir_grinold": ic * math.sqrt(n)})
    return out


# 7. LVR ----------------------------------------------------------------------------------------------------------------
def lvr_sim(sigma_day=0.05, steps=1440, paths=400, seed=3):
    """Mean loss-versus-rebalancing of a constant-product pool, per day, as a share of pool value (bp)."""
    rng = np.random.default_rng(seed)
    dt = 1.0 / steps
    loss = np.zeros(paths)
    p = np.ones(paths)
    for _ in range(steps):
        p_new = p * np.exp(sigma_day * math.sqrt(dt) * rng.standard_normal(paths) - 0.5 * sigma_day ** 2 * dt)
        # pool with L = 1 holds x = 1/sqrt(P) risky, y = sqrt(P) cash; V = 2 sqrt(P). The rebalancing portfolio holds
        # the same x at the start of the step; LVR increment = x (P_new - P) - (V(P_new) - V(P)).
        x = 1.0 / np.sqrt(p)
        loss += x * (p_new - p) - (2 * np.sqrt(p_new) - 2 * np.sqrt(p))
        p = p_new
    v0 = 2.0
    return float(loss.mean() / v0 * 1e4), float(loss.std(ddof=1) / math.sqrt(paths) / v0 * 1e4)


# 8. Budish-Cramton-Shim and Duffie -------------------------------------------------------------------------------------
def bcs_spread(lam_invest, lam_jump, jump_mean, n_firms):
    """Root of eq. (4), k = 1, exponential jumps: Pr(J > x) E[J - x | J > x] = mu exp(-x / mu)."""
    def f(s):
        snipe = lam_jump * jump_mean * math.exp(-s / (2 * jump_mean))
        return lam_invest * s / 2 - snipe * (n_firms - 1) / n_firms - snipe / n_firms
    lo, hi = 0.0, 1.0
    while f(hi) < 0:
        hi *= 2
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    return 0.5 * (lo + hi)


def duffie_available(q, k):
    """Share of investors able to absorb a shock at once: the attentive 1 - q plus the 1/k of the inattentive."""
    return 1.0 - q + q / k


def run(out, quick=False):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    res = {"cut": CUT, "kyle": kyle_check(n=60_000 if quick else 400_000), "gm": gm_check(n=60_000 if quick else 400_000),
           "hmrw": hmrw_check(), "flaw": flaw_check(quick)}
    m, se = lvr_sim(paths=100 if quick else 400, steps=480 if quick else 1440)
    res["lvr"] = {"sigma_day": 0.05, "lvr_bp_day_sim": m, "se": se, "lvr_bp_day_theory": 0.05 ** 2 / 8 * 1e4}
    res["bcs"] = {"spread_N": {str(n): bcs_spread(10.0, 1.0, 1.0, n) for n in (2, 5, 50, 500)},
                  "duffie_available_q0.8_k32": duffie_available(0.8, 32)}
    fund = ROOT / "data" / "allvenue_funding" / "hyperliquid" / "funding"
    if fund.exists():
        g, gm_, nfiles = hl_floor_footprint(fund, max_files=40 if quick else None)
        g.to_csv(out / "hl_floor.csv", index=False)
        gm_.to_csv(out / "hl_floor_monthly.csv", index=False)
        res["hl_floor"] = {"files": nfiles, "by_year": g.to_dict(orient="records")}
    tick = ROOT / "data" / "binance_um_tick" / "aggTrades"
    if tick.exists():
        t = impact_check(tick, symbols=IMPACT_SYMBOLS[:1] if quick else IMPACT_SYMBOLS)
        t.to_csv(out / "impact.csv", index=False)
        res["impact"] = {"rows": len(t), "delta_median_1m": float(t[t.minutes == 1]["delta"].median()),
                         "delta_median_5m": float(t[t.minutes == 5]["delta"].median()),
                         "Y_median_1m": float(t[t.minutes == 1]["Y_mid"].median())}
    pdaily = ROOT / "experiments" / "a_carrypool_fwd" / "power" / "pair_daily.csv.gz"
    if pdaily.exists():
        t, rho = carry_skew_check(pdaily)
        t.to_csv(out / "carry_skew.csv", index=False)
        res["carry_skew"] = {"pairs": len(t), "spearman_mean_funding_vs_skew": rho,
                             "pairs_negative_daily_skew": int((t["skew_daily"] < 0).sum()),
                             "kraken_hl": t[t["pair"] == "kraken>hyperliquid"].to_dict(orient="records")}
    (out / "checks.json").write_text(json.dumps(res, indent=1, default=float))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "docs" / "reviews" / "method_atlas_econ_20261222"))
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    res = run(a.out, a.quick)
    print(json.dumps(res, indent=1, default=float)[:6000])


if __name__ == "__main__":
    main()
