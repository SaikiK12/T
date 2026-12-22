"""Post-run diagnostics of R601 a_cashbasis_v1 (written after the run; they decide nothing and change no verdict).

1. By calendar year: the 2x net and excess of every decided-universe cell of both books (results/daily.csv).
2. The lead cells' sealed window by month.
3. Stale holds: trades open across 30 or more days on which a leg did not trade (results/pairs.csv `unobserved`),
   per book, universe and cell, with their 2x P&L. lab.xfund_v2's dead exit reads a leg's last trading day in the
   whole file, so a ticker that stops trading and is later reused keeps the old pair open across the gap (R600).
4. Book A's history by spot venue (lead cell): where the money came from.

Writes experiments/a_cashbasis_v1/results/post_checks.json.

usage: python scripts/check_a_cashbasis_post.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import run_a_wfcarry as R  # noqa: E402
from scripts import run_a_cashbasis as C  # noqa: E402

OUT = C.OUT


def by_year(daily):
    d = daily[daily.universe == "all"].copy()
    d["year"] = np.where(pd.to_datetime(d.date).dt.date >= R.SEAL0, "sealed",
                         pd.to_datetime(d.date).dt.year.astype(str))
    days = sorted(d.day.unique())
    tb = pd.Series(R.tbill_daily(R.TBILL, days), index=days)
    d["excess2x"] = d.net2x - d.day.map(tb)
    g = d.groupby(["book", "cell", "year"]).agg(days=("day", "size"), net2x_pct_yr=("net2x", "mean"),
                                                 excess2x_pct_yr=("excess2x", "mean"))
    g[["net2x_pct_yr", "excess2x_pct_yr"]] *= 365 * 100
    return g.reset_index()


def main():
    daily = pd.read_csv(OUT / "daily.csv")
    trades = pd.read_csv(OUT / "pairs.csv")
    rep = json.loads((OUT / "report.json").read_text())
    res = {"note": "post-run diagnostics; they decide nothing", "by_year": by_year(daily).to_dict("records")}
    months = []
    for book in ("A", "B"):
        lead = rep["books"][book]["lead_cell"]
        d = daily[(daily.book == book) & (daily.universe == "all") & (daily.cell == lead)
                  & (pd.to_datetime(daily.date).dt.date >= R.SEAL0)]
        m = d.assign(m=d.date.str[:7]).groupby("m").agg(days=("day", "size"), net2x_pct_yr=("net2x", "mean"),
                                                         held_mean=("held", "mean"))
        m["net2x_pct_yr"] *= 365 * 100
        months += m.reset_index().assign(book=book, cell=lead).to_dict("records")
    res["lead_sealed_by_month"] = months
    t = trades.copy()
    t["net2x_units"] = t.price_pnl + t.funding_pnl - 2 * t.cost1
    s = t[t.unobserved >= 30]
    res["stale_holds_by_cell"] = s.groupby(["book", "universe", "cell"]).agg(
        trades=("asset", "size"), net2x_units=("net2x_units", "sum")).reset_index().to_dict("records")
    res["worst_stale_holds"] = s.sort_values("net2x_units").head(10)[
        ["book", "universe", "cell", "asset", "long", "short", "entry_date", "exit_date", "reason", "unobserved",
         "net2x_units"]].to_dict("records")
    lead = rep["books"]["A"]["lead_cell"]
    a = t[(t.book == "A") & (t.universe == "all") & (t.cell == lead)].copy()
    a["window"] = np.where(pd.to_datetime(a.entry_date).dt.date >= R.SEAL0, "sealed", "history")
    a["spot_venue"] = a.long_venue
    a["days"] = a.exit_day - a.entry_day
    res["a_lead_by_spot_venue"] = a.groupby(["window", "spot_venue"]).agg(
        trades=("asset", "size"), pair_days=("days", "sum"), funding_units=("funding_pnl", "sum"),
        price_units=("price_pnl", "sum"), net2x_units=("net2x_units", "sum")).reset_index().to_dict("records")
    res["a_lead_by_perp_venue"] = a.groupby(["window", "short_venue"]).agg(
        trades=("asset", "size"), net2x_units=("net2x_units", "sum")).reset_index().sort_values(
        ["window", "net2x_units"], ascending=[True, False]).to_dict("records")
    (OUT / "post_checks.json").write_text(json.dumps(R.clean(res), indent=2) + "\n")
    print(json.dumps(R.clean(res), indent=1)[:8000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
