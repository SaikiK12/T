"""Post-run diagnostics of R600 a_wfcarry_v1 (written after the run; they decide nothing and change no verdict).

1. By calendar year: the 2x net and excess of every `all` cell (from results/daily.csv).
2. Stale holds: trades that stayed open across 30 or more days on which a leg did not trade (results/pairs.csv
   `unobserved`), with their P&L. lab.xfund_v2's dead exit reads a leg's last trading day in the whole file, so a
   ticker that stops trading and is later reused for another asset keeps the old pair open across the gap.
3. The L7 cells without the one asset found that way (NUUSDT: NuCypher's perp on Binance and Gate in 2021-22, then a
   Nu Holdings stock perp under the same Gate ticker from 2026-10-19): the frozen rule re-run with that asset's rows
   removed from the sealed-window statistics, using run_a_wfcarry's own functions.
4. The lead cell's sealed window by month.

Writes experiments/a_wfcarry_v1/results/post_checks.json.

usage: python scripts/check_a_wfcarry_post.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import run_a_wfcarry as R  # noqa: E402

OUT = R.OUT
REUSED = ("NUUSDT",)


def by_year(daily):
    d = daily[daily.universe == "all"].copy()
    d["year"] = np.where(pd.to_datetime(d.date).dt.date >= R.SEAL0, "sealed", pd.to_datetime(d.date).dt.year.astype(str))
    tb = pd.Series(R.tbill_daily(R.TBILL, sorted(d.day.unique())), index=sorted(d.day.unique()))
    d["excess2x"] = d.net2x - d.day.map(tb)
    g = d.groupby(["cell", "year"]).agg(days=("day", "size"), net2x_pct_yr=("net2x", "mean"),
                                         excess2x_pct_yr=("excess2x", "mean"))
    g[["net2x_pct_yr", "excess2x_pct_yr"]] *= 365 * 100
    return g.reset_index()


def stale(trades):
    t = trades[trades.universe == "all"].copy()
    t["net2x_units"] = t.price_pnl + t.funding_pnl - 2 * t.cost1
    s = t[t.unobserved >= 30]
    return (s.groupby("cell").agg(trades=("asset", "size"), net2x_units=("net2x_units", "sum")).reset_index(),
            s.sort_values("net2x_units").head(10)[["cell", "asset", "long", "short", "entry_date", "exit_date",
                                                   "reason", "unobserved", "net2x_units"]])


def without_reused():
    fund, bars = R.load_panel()
    legs = R.build_legs(fund, bars)
    books = pd.concat([pd.read_parquet(p) for p in sorted(R.BOOKS.glob("*.parquet"))], ignore_index=True)
    cost, _ = R.leg_costs(legs, books)
    pi, pj = R.all_pairs(legs)
    days = R.rebalance_days(legs.nd)
    tables = R.build_tables(legs, cost, pi, pj, 7, days)
    out = []
    for k in R.SLOTS:
        daily, tr, cb = R.run_book(legs, cost, tables, 7, k)
        _, seal = R.windows(daily)
        tb = R.tbill_daily(R.TBILL, seal)
        for label, c in (("as run", cb), ("without " + ",".join(REUSED), cb[~cb.asset.isin(REUSED)])):
            g = c.groupby("day").agg(pnl=("pnl", "sum"), cost1=("cost1", "sum")).reindex(seal, fill_value=0.0)
            d = pd.DataFrame({"day": seal, "gross": g.pnl.to_numpy(), "cost1": g.cost1.to_numpy(),
                              "held": daily.set_index("day").held.reindex(seal).to_numpy()})
            s = R.window_stats(d, c, k, seal, tb, 2)
            out.append({"cell": R.cell_name(7, k), "rows": label, **s, "passes_frozen_gate": R.passes(s, 6)})
    return out


def main():
    daily = pd.read_csv(OUT / "daily.csv")
    trades = pd.read_csv(OUT / "pairs.csv")
    rep = json.loads((OUT / "report.json").read_text())
    lead = rep["lead_cell"]
    st, worst = stale(trades)
    d = daily[(daily.universe == "all") & (daily.cell == lead) & (pd.to_datetime(daily.date).dt.date >= R.SEAL0)]
    month = d.assign(m=d.date.str[:7]).groupby("m").agg(days=("day", "size"), net2x_pct_yr=("net2x", "mean"))
    month["net2x_pct_yr"] *= 365 * 100
    res = {"note": "post-run diagnostics; they decide nothing", "by_year": by_year(daily).to_dict("records"),
           "stale_holds_by_cell": st.to_dict("records"), "worst_stale_holds": worst.to_dict("records"),
           "lead_sealed_by_month": month.reset_index().to_dict("records"), "l7_without_reused_ticker": without_reused()}
    (OUT / "post_checks.json").write_text(json.dumps(R.clean(res), indent=2) + "\n")
    print(json.dumps(R.clean(res), indent=1)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
