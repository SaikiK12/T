"""M582: do option hedges sold as cheap or free beat holding less stock and more cash?

Cboe publishes the daily value of rule-based option strategies on the S&P 500 (total return, no trading cost):
PPUT buys a 5% out-of-the-money put each month, PPUT3M a 3-month one, CLL a collar, CLLZ a zero-cost put spread collar,
VXTH 30-delta VIX calls, PUT and WPUT sell at-the-money puts, BXM and BXMD
sell calls, RXM is the risk reversal (sell a put, buy a call), CNDR and BFLY sell the wings. Each is compared, month by
month, with a mix of the S&P 500 (dividends from Shiller) and Treasury bills (Fama-French) that has the same beta.
A hedge is worth its price only when it returns more than that mix.

usage: python scripts/measure_option_benchmarks.py DIR   (DIR holds <NAME>.csv from cdn-api.cboe.com, ff.csv, shiller.xls)
"""
import sys
import pathlib
import numpy as np
import pandas as pd

END = "2026-09-30"
NAMES = ["PPUT", "PPUT3M", "CLL", "CLLZ", "VXTH", "RXM", "PUT", "WPUT", "BXM", "BXMD", "CNDR", "BFLY"]


def index(d, name):
    f = pd.read_csv(d / f"{name}.csv")
    c = "CLOSE" if "CLOSE" in f else f.columns[1]
    s = pd.Series(pd.to_numeric(f[c], errors="coerce").values, index=pd.to_datetime(f.iloc[:, 0])).dropna()
    return s[~s.index.duplicated()].sort_index()[:END]


def hac(y, x, lags=3):
    """OLS of y on a constant and x with Newey-West errors: alpha, t(alpha), beta."""
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    u = (y - X @ b)[:, None] * X
    S = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        S += (1 - k / (lags + 1)) * (g + g.T)
    A = np.linalg.inv(X.T @ X)
    V = A @ S @ A
    return b[0], b[0] / np.sqrt(V[0, 0]), b[1]


def dd(r):
    w = np.r_[1, np.cumprod(1 + r)]
    return (w / np.maximum.accumulate(w) - 1).min()


def main(d):
    ff = pd.read_csv(d / "ff.csv", skiprows=4).dropna()
    ff.index = pd.to_datetime(ff.iloc[:, 0].astype(int).astype(str))
    ff = ff[:END].astype(float) / 100
    rf = (1 + ff["RF"]).resample("ME").prod() - 1
    mkt = (1 + ff["Mkt-RF"] + ff["RF"]).resample("ME").prod() - 1
    sh = pd.read_excel(d / "shiller.xls", sheet_name="Data", skiprows=7)
    sh = sh[pd.to_numeric(sh["Date"], errors="coerce").notna()]
    ym = sh["Date"].astype(float)
    sh.index = pd.to_datetime(dict(year=ym.astype(int), month=((ym % 1) * 100).round().astype(int), day=1)) + pd.offsets.MonthEnd(0)
    dy = (pd.to_numeric(sh["D"], errors="coerce") / pd.to_numeric(sh["P"], errors="coerce") / 12)
    spx = index(d, "SPX").resample("ME").last()
    sp = (spx.pct_change() + dy.reindex(spx.index).ffill()).dropna()
    print("S&P 500 with dividends against the Fama-French market, correlation", round(sp.corr(mkt), 4))
    out = []
    for n in NAMES:
        r = index(d, n).resample("ME").last().pct_change().dropna()
        for a, b in (("1986", "2007-12"), ("2008", "2013-12"), ("2014", END), ("2020", END)):
            z = pd.concat([r, sp, rf], axis=1, keys=list("rsf")).dropna()[a:b]
            if len(z) < 60:
                continue
            al, t, be = hac((z.r - z.f).values, (z.s - z.f).values)
            mix = z.f + be * (z.s - z.f)
            ann = lambda q: (1 + q).prod() ** (12 / len(q)) - 1
            out.append((n, f"{z.index[0]:%Y-%m}..{z.index[-1]:%Y-%m}", len(z), 100 * ann(z.r), 100 * ann(z.s), be, 100 * ann(mix),
                        1200 * al, t, 100 * dd(z.r.values), 100 * dd(mix.values), z.r.skew(), 100 * z.r.min()))
    t = pd.DataFrame(out, columns="index window months ret_yr sp500_yr beta same_beta_mix_yr alpha_yr t max_dd mix_max_dd skew worst_month".split())
    pd.set_option("display.width", 250)
    print(t.round(2).to_string(index=False))


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
