"""Post-run diagnostics for lane x_convex_v1 (R881). Written after the run; they cannot change the verdict.

Rebuilds the BTC+ETH spot books with the runner's own functions (no second primary read: the verdict is in
results/decision.json) and writes results/diagnostics.csv (P minus F by calendar year and with boom years left out),
results/daily_D_2x.csv (daily nets) and results/range_source_check.csv (BTC monthly range, Bitstamp vs Coinbase).

Usage: python scripts/diag_x_convex.py
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import convex  # noqa: E402
from lab.e_tsmom import DELAY, HORIZONS, book, coin_inputs, eligible, raw_weights  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402

spec = importlib.util.spec_from_file_location("rx", ROOT / "scripts" / "run_x_convex.py")
rx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rx)


def main():
    out = rx.OUT
    assert (out / "decision.json").exists(), "run scripts/run_x_convex.py first"
    close, high, low = rx.load_ohlc()
    r, sig, v = coin_inputs(close)
    coins = ["BTC", "ETH"]
    ntr = pd.DataFrame({c: convex.turtle_n(high[c].values, low[c].values, close[c].values) for c in coins},
                       index=close.index)
    okn = ntr.notna()
    ok = v[coins].notna() & okn & close[coins].notna()
    for L in HORIZONS:
        ok &= sig[L][coins].notna()
    held = eligible(r[coins], {L: sig[L][coins] for L in HORIZONS}, v[coins]) & okn.shift(DELAY, fill_value=False)
    kp = {L: pd.DataFrame({c: convex.pyramid_units(close[c].values, sig[L][c].values, ntr[c].values, ok[c].values)
                           for c in coins}, index=close.index) for L in HORIZONS}
    w_p = (v[coins] * sum(kp[L] / 4.0 for L in HORIZONS) / 3.0).where(ok, 0.0).fillna(0.0)
    w_f0 = (v[coins] * sum((kp[L] >= 1).astype(float) for L in HORIZONS) / 3.0).where(ok, 0.0).fillna(0.0)
    idx = close.index
    mask = rx.in_windows(idx, rx.WINDOWS["WHOLE"])
    c = convex.exposure_scale(w_p, w_f0, held, DELAY, mask)
    scales = json.loads((out / "decision.json").read_text())["scales"]["WHOLE"]["F"]
    assert all(abs(c[k] - scales[k]) < 1e-12 for k in coins), "scales differ from the run"
    bp = book(r[coins], w_p, held, rx.SPOT["2x"])
    bf = book(r[coins], w_f0 * c, held, rx.SPOT["2x"])
    m = mask & (bp["n"].values > 0)
    d = (bp["net"] - bf["net"]).loc[m]
    rows = []
    for y, g in d.groupby(d.index.year):
        n, mu, t = newey_west_t(g.values, rx.LAG)
        rows.append({"cut": f"year {y}", "days": n, "delta_bp": 1e4 * mu, "nw_t": t,
                     "P_bp": 1e4 * bp.loc[g.index, "net"].mean(), "F_bp": 1e4 * bf.loc[g.index, "net"].mean()})
    for drop in ([2013], [2017], [2013, 2017], [2013, 2017, 2021, 2024]):
        g = d[~d.index.year.isin(drop)]
        n, mu, t = newey_west_t(g.values, rx.LAG)
        rows.append({"cut": "WHOLE without " + "+".join(map(str, drop)), "days": n, "delta_bp": 1e4 * mu, "nw_t": t})
    # top-month concentration of the difference
    md = convex.month_returns(bp["net"].loc[m]) - convex.month_returns(bf["net"].loc[m])
    top = md.sort_values(ascending=False)
    rows.append({"cut": "share of summed monthly P-F from its best 10 months", "days": len(md),
                 "delta_bp": float(top.iloc[:10].sum() / md.sum())})
    diag = pd.DataFrame(rows)
    diag.to_csv(out / "diagnostics.csv", index=False, float_format="%.6g")
    pd.DataFrame({"P_net": bp["net"], "F_net": bf["net"], "n": bp["n"]}).loc[m].to_csv(
        out / "daily_D_2x.csv", float_format="%.8g", index_label="day")

    # second source for the monthly range: Coinbase BTC-USD against Bitstamp, 2021-04..2026-09
    filt = [[("day", ">=", "2021-03-01"), ("day", "<", rx.CUT)]]
    cb = pd.read_parquet(rx.DATA / "coinbase_BTCUSD.parquet", columns=["day", "high", "low", "close"], filters=filt)
    cb = cb.set_index(pd.to_datetime(cb["day"]))
    mon = pd.read_csv(out / "m935_months.csv")
    chk = []
    for _, row in mon[mon.coin == "BTC"].iterrows():
        ms = pd.Timestamp(row["month"] + "-01")
        days = pd.date_range(ms, ms + pd.offsets.MonthEnd(0), freq="D")
        prev = ms - pd.Timedelta(days=1)
        if prev not in cb.index or not days.isin(cb.index).all():
            continue
        s0 = cb.at[prev, "close"]
        rng = (max(s0, cb.loc[days, "high"].max()) - min(s0, cb.loc[days, "low"].min())) / s0
        chk.append({"month": row["month"], "range_bitstamp": row["range"], "range_coinbase": rng})
    chk = pd.DataFrame(chk)
    chk["abs_diff"] = (chk.range_bitstamp - chk.range_coinbase).abs()
    chk.to_csv(out / "range_source_check.csv", index=False, float_format="%.6g")
    print(diag.round(3).to_string(index=False))
    print("range check months", len(chk), "median abs diff", chk.abs_diff.median(), "max", chk.abs_diff.max(),
          "mean bitstamp", chk.range_bitstamp.mean(), "mean coinbase", chk.range_coinbase.mean())


if __name__ == "__main__":
    main()
