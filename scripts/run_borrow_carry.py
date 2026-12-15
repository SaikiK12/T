"""R557 borrow_carry_v1 (experiments/borrow_carry_v1/PREREG.md): borrow-financed carry (AL2 a) and its reverse (AL2 b),
measured by year on held funding and the Aave v3 / Bitfinex borrow series. Verifies the frozen PREREG and the input
hashes, writes results/by_year.csv and results/events_b.csv, prints the decision. Run once.

usage: python scripts/run_borrow_carry.py
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

EXP = ROOT / "experiments" / "borrow_carry_v1"
PRE = EXP / "PREREG.md"
CUT = pd.Timestamp("2026-11-18", tz="UTC")
M, B, COST_RT, BAR_A, EVENTS_MIN = 1 / 3, 0.82, 0.20, 0.71, 50     # PREREG: m, b, round trip %, bar, events
CASH_BP = 4.13 / 365 * 100
FUND = {("BTC", "hl"): "data/hyperliquid/funding/BTC.parquet", ("ETH", "hl"): "data/hyperliquid/funding/ETH.parquet",
        ("BTC", "binance"): "data/fundingRate/BTCUSDT.parquet", ("ETH", "binance"): "data/fundingRate/ETHUSDT.parquet"}
COIN_POOL = {"BTC": "aave_wbtc", "ETH": "aave_weth"}


def pinned():
    """{path: sha256} from the PREREG's data table."""
    out = {}
    for line in PRE.read_text().splitlines():
        p = [c.strip() for c in line.strip("|").split("|")]
        if len(p) == 2 and p[0].startswith("data/") and len(p[1]) == 64:
            out[p[0]] = p[1]
    return out


def check_inputs():
    pins = pinned()
    if len(pins) != 9:
        raise SystemExit(f"expected 9 pinned inputs, found {len(pins)}")
    for rel, want in pins.items():
        got = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        if got != want:
            raise SystemExit(f"{rel}: sha256 {got} differs from the PREREG")


def funding_days(path, venue):
    """Daily funding, %/yr, from complete UTC days before CUT; returns (series, dropped day count)."""
    d = pd.read_parquet(ROOT / path).drop_duplicates("t", keep="last")
    t = d.t.astype("int64")
    if len(d) and not (t.between(10**12, 10**13).all()):
        raise SystemExit(f"{path}: t is not in ms")
    d["ts"] = pd.to_datetime(t, unit="ms", utc=True)
    d = d[d.ts < CUT]
    d["date"] = d.ts.dt.floor("D")
    if venue == "hl":
        d["hour"] = d.ts.dt.floor("h")
        d = d.drop_duplicates("hour", keep="last")
        g = d.groupby("date").agg(rate=("rate", "sum"), n=("hour", "nunique"))
        ok = g.n == 24
    else:
        g = d.groupby("date").agg(rate=("rate", "sum"), hours=("interval_h", "sum"))
        ok = g.hours == 24
    return (g.rate[ok] * 365 * 100).rename("f"), int((~ok).sum())


def borrow(name):
    d = pd.read_csv(ROOT / "data" / "borrow_rates" / f"{name}.csv", parse_dates=["date"])
    d["date"] = d.date.dt.tz_localize("UTC")
    return d.drop_duplicates("date", keep="last").set_index("date")


def frame(coin, venue):
    f, dropped = funding_days(FUND[(coin, venue)], venue)
    usdc, usdt, cp = borrow("aave_usdc"), borrow("aave_usdt"), borrow(COIN_POOL[coin])
    bfx = borrow("bfx_fusd")
    x = pd.concat({"f": f, "r": usdc.borrow_apy, "s_usdc": usdc.supply_apy, "r_usdt": usdt.borrow_apy,
                   "s": cp.supply_apy, "r_coin": cp.borrow_apy, "r_bfx": bfx.close * 365 * 100}, axis=1)
    x = x.dropna()                                   # one day set for every variant
    x["A"] = (x.f + x.s) / (1 + M) - x.r
    x["A_net"] = x.A - COST_RT / (1 + M)
    x["A_usdt_net"] = (x.f + x.s) / (1 + M) - x.r_usdt - COST_RT / (1 + M)
    x["A_bfx_net"] = (x.f + x.s) / (1 + M) - x.r_bfx - COST_RT / (1 + M)
    x["A_s0_net"] = x.f / (1 + M) - x.r - COST_RT / (1 + M)
    x["R0"] = (x.f + x.s - COST_RT) / (1 + M)
    x["Rb"] = (1 + B) * (x.f + x.s - COST_RT) / (1 + M) - B * x.r
    x["A_gross"] = x.A
    x["n_b"] = (-x.f - x.r_coin + x.s_usdc) / 365
    x["event_day"] = (x.f < 0) & (x.n_b > 0)
    return x, dropped


def events(n, ok=None, cost=COST_RT):
    """Runs of event days (ok, default n > 0) on consecutive calendar days whose summed n exceeds cost (perfect
    foresight): [(start, sum, censored)]. A missing day or a non-event day ends a run; a run open on the last day is
    kept and flagged censored."""
    ok = n > 0 if ok is None else ok
    out, start, tot, prev = [], None, 0.0, None
    for (d, v), good in zip(n.items(), ok):
        if start is not None and (not good or d - prev != pd.Timedelta(days=1)):
            if tot > cost:
                out.append((start, tot, False))
            start, tot = None, 0.0
        if good:
            start = d if start is None else start
            tot += v
        prev = d
    if start is not None and tot > cost:
        out.append((start, tot, True))
    return out


def bp(pct_yr):
    return pct_yr / 365 * 100


def main():
    prereg.verify(PRE)
    check_inputs()
    rows, ev_rows = [], []
    for (coin, venue) in FUND:
        x, dropped = frame(coin, venue)
        ev = events(x.n_b, x.event_day)
        for y, g in x.groupby(x.index.year):
            n_ev = sum(1 for d, _, _ in ev if d.year == y)
            n_cens = sum(1 for d, _, c in ev if d.year == y and c)
            rows.append({"coin": coin, "venue": venue, "year": y, "days": len(g), "first": g.index.min().date(),
                         "last": g.index.max().date(), "dropped_days_all_years": dropped,
                         "f": g.f.mean(), "neg_f_share": (g.f < 0).mean(), "s": g.s.mean(), "r_usdc": g.r.mean(),
                         "r_usdt": g.r_usdt.mean(), "r_bfx": g.r_bfx.mean(), "A": g.A.mean(), "A_net": g.A_net.mean(),
                         "A_usdt_net": g.A_usdt_net.mean(), "A_bfx_net": g.A_bfx_net.mean(),
                         "A_s0_net": g.A_s0_net.mean(), "A_gross": g.A_gross.mean(), "R0_pct": g.R0.mean(),
                         "Rb_pct": g.Rb.mean(),
                         "R0_bp_day": bp(g.R0.mean()), "Rb_bp_day": bp(g.Rb.mean()),
                         "Rb_eur_day_2000": bp(g.Rb.mean()) * 0.2, "cash_bp_day": CASH_BP,
                         "r_coin": g.r_coin.mean(), "event_days_b": int(g.event_day.sum()), "events_b": n_ev,
                         "events_b_censored": n_cens})
        ev_rows += [{"coin": coin, "venue": venue, "start": d.date(), "sum_pct": s, "censored": c} for d, s, c in ev]
    t = pd.DataFrame(rows)
    (EXP / "results").mkdir(exist_ok=True)
    t.to_csv(EXP / "results" / "by_year.csv", index=False, lineterminator="\n", float_format="%.4f")
    pd.DataFrame(ev_rows, columns=["coin", "venue", "start", "sum_pct", "censored"]).to_csv(
        EXP / "results" / "events_b.csv", index=False, lineterminator="\n", float_format="%.4f")
    pd.set_option("display.width", 250)
    cols = ["coin", "venue", "year", "days", "dropped_days_all_years", "f", "neg_f_share", "s", "r_usdc", "A_gross",
            "A_net", "A_s0_net", "A_usdt_net", "A_bfx_net", "R0_pct", "Rb_pct", "R0_bp_day", "Rb_bp_day",
            "Rb_eur_day_2000", "event_days_b", "events_b", "events_b_censored"]
    print(t[cols].round(3).to_string(index=False))
    y26 = t[t.year == 2026]
    a_alive = bool((y26[y26.venue == "hl"].A_net >= BAR_A).any())          # decided on Hyperliquid; Binance reported
    b_closed = all((t[(t.year == y)].events_b < EVENTS_MIN).all() for y in (2025, 2026))
    print(f"\n(a) 2026 A_net by series: {dict(zip(y26.coin + '/' + y26.venue, y26.A_net.round(3)))}; bar {BAR_A}"
          " (decided on hl)")
    print(f"(a) {'ALIVE' if a_alive else 'CLOSED for the 2026 regime'}")
    print(f"(b) {'CLOSED' if b_closed else 'ALIVE (upper bound)'} (events per year must stay under {EVENTS_MIN})")


if __name__ == "__main__":
    main()
