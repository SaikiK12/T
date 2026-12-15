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
K_B, BAR_B = 0.67, 0.95             # (b): own dollars per notional dollar (assumed); bar, % of notional a year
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
    """Daily funding, %/yr, from complete UTC days before CUT; returns (series, dropped days by year)."""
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
    return (g.rate[ok] * 365 * 100).rename("f"), g.index[~ok].year.value_counts().to_dict()


def borrow(name):
    d = pd.read_csv(ROOT / "data" / "borrow_rates" / f"{name}.csv", parse_dates=["date"])
    d["date"] = d.date.dt.tz_localize("UTC")
    return d.drop_duplicates("date", keep="last").set_index("date")


def raw_frame(coin, venue):
    f, dropped = funding_days(FUND[(coin, venue)], venue)
    usdc, usdt, cp = borrow("aave_usdc"), borrow("aave_usdt"), borrow(COIN_POOL[coin])
    bfx = borrow("bfx_fusd")
    raw = pd.concat({"f": f, "r": usdc.borrow_apy, "s_usdc": usdc.supply_apy, "r_usdt": usdt.borrow_apy,
                     "s": cp.supply_apy, "r_coin": cp.borrow_apy, "r_bfx": bfx.close * 365 * 100}, axis=1)
    return raw[raw.index < CUT], dropped


def derive_a(raw):
    """(a) on the one day set where every column has a value; %/yr."""
    x = raw.dropna().copy()
    c = COST_RT / (1 + M)                            # 20 bp of S a year, per borrowed dollar
    x["A"] = (x.f + x.s) / (1 + M) - x.r             # gross
    x["A_net"] = x.A - c
    x["A_net_2x"], x["A_net_3x"] = x.A - 2 * c, x.A - 3 * c
    x["A_usdt_net"] = (x.f + x.s) / (1 + M) - x.r_usdt - c
    x["A_bfx_net"] = (x.f + x.s) / (1 + M) - x.r_bfx - c
    x["A_s0_net"] = x.f / (1 + M) - x.r - c
    x["R0"] = (x.f + x.s - COST_RT) / (1 + M)
    x["Rb"] = (1 + B) * (x.f + x.s - COST_RT) / (1 + M) - B * x.r
    return x


def derive_b(raw):
    """(b) on the days where funding, the coin's borrow rate and the USDC supply rate have a value; n in % a day."""
    x = raw[["f", "r_coin", "s_usdc"]].dropna().copy()
    x["n_b"] = (-x.f - x.r_coin + x.s_usdc) / 365
    x["event_day"] = (x.f < 0) & (x.n_b > 0)
    return x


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
    rows, ev_rows, months = [], [], []
    for (coin, venue) in FUND:
        raw, dropped = raw_frame(coin, venue)
        x, xb = derive_a(raw), derive_b(raw)
        if venue == "hl":
            x26 = x[x.index.year == 2026]
            for mth, g in x26.groupby(x26.index.month):
                months.append({"coin": coin, "venue": venue, "month": f"2026-{mth:02d}", "days": len(g),
                               "A_net": g.A_net.mean()})
        ev = events(xb.n_b, xb.event_day)
        for y, g in x.groupby(x.index.year):
            gb = xb[xb.index.year == y]
            ey = [(s, c) for d, s, c in ev if d.year == y]
            net_b = sum(s - COST_RT for s, _ in ey)  # % of notional in the year, perfect foresight
            r0, rb = g.R0.mean(), g.Rb.mean()
            rows.append({"coin": coin, "venue": venue, "year": y, "days": len(g), "first": g.index.min().date(),
                         "last": g.index.max().date(), "dropped_funding_days": dropped.get(y, 0),
                         "f": g.f.mean(), "neg_f_share": (g.f < 0).mean(), "s": g.s.mean(), "r_usdc": g.r.mean(),
                         "r_usdt": g.r_usdt.mean(), "r_bfx": g.r_bfx.mean(), "r_coin": g.r_coin.mean(),
                         "A_gross": g.A.mean(), "A_net": g.A_net.mean(), "A_net_2x": g.A_net_2x.mean(),
                         "A_net_3x": g.A_net_3x.mean(), "A_usdt_net": g.A_usdt_net.mean(),
                         "A_bfx_net": g.A_bfx_net.mean(), "A_s0_net": g.A_s0_net.mean(),
                         "R0_pct": r0, "Rb_pct": rb, "R0_bp_day": bp(r0), "Rb_bp_day": bp(rb),
                         "R0_eur_day_2000": bp(r0) * 0.2, "Rb_eur_day_2000": bp(rb) * 0.2, "cash_bp_day": CASH_BP,
                         "breakeven_A_cash": (4.13 - r0) / B, "breakeven_A_stake": (5.55 - r0) / B,
                         "days_b": len(gb), "event_days_b": int(gb.event_day.sum()), "events_b": len(ey),
                         "events_b_censored": sum(1 for _, c in ey if c), "net_b_pct_notional": net_b,
                         "net_b_bp_day_own": bp(net_b / K_B)})
        ev_rows += [{"coin": coin, "venue": venue, "start": d.date(), "sum_pct": s, "censored": c} for d, s, c in ev]
    t = pd.DataFrame(rows)
    for (coin, venue) in FUND:                       # no silent verdict on a missing year
        for y in (2025, 2026):
            if not ((t.coin == coin) & (t.venue == venue) & (t.year == y)).any():
                raise SystemExit(f"no {y} row for {coin}/{venue}")
    (EXP / "results").mkdir(exist_ok=True)
    t.to_csv(EXP / "results" / "by_year.csv", index=False, lineterminator="\n", float_format="%.4f")
    pd.DataFrame(months).to_csv(EXP / "results" / "by_month.csv", index=False, lineterminator="\n", float_format="%.4f")
    pd.DataFrame(ev_rows, columns=["coin", "venue", "start", "sum_pct", "censored"]).to_csv(
        EXP / "results" / "events_b.csv", index=False, lineterminator="\n", float_format="%.4f")
    pd.set_option("display.width", 250)
    cols = ["coin", "venue", "year", "days", "dropped_funding_days", "f", "neg_f_share", "s", "r_usdc", "A_gross",
            "A_net", "A_net_2x", "A_net_3x", "A_s0_net", "A_usdt_net", "A_bfx_net", "R0_pct", "Rb_pct", "R0_bp_day",
            "Rb_bp_day", "R0_eur_day_2000", "Rb_eur_day_2000", "breakeven_A_cash", "breakeven_A_stake",
            "event_days_b", "events_b", "events_b_censored", "net_b_pct_notional", "net_b_bp_day_own"]
    print(t[cols].round(3).to_string(index=False))
    y26 = t[t.year == 2026]
    if y26[y26.venue == "hl"].empty:
        raise SystemExit("no 2026 Hyperliquid rows")
    a_alive = bool((y26[y26.venue == "hl"].A_net >= BAR_A).any())          # decided on Hyperliquid; Binance reported
    b_closed = bool((t[t.year.isin([2025, 2026])].net_b_pct_notional < BAR_B).all())
    b_count_under = bool((t[t.year.isin([2025, 2026])].events_b < EVENTS_MIN).all())
    print(f"\n(a) 2026 A_net by series: {dict(zip(y26.coin + '/' + y26.venue, y26.A_net.round(3)))}; bar {BAR_A}"
          " (decided on hl)")
    print(f"(a) {'ALIVE' if a_alive else 'CLOSED for the 2026 regime'}")
    print(f"(b) {'CLOSED' if b_closed else 'ALIVE (upper bound)'} (yearly perfect-foresight net must stay under "
          f"{BAR_B}% of notional in every series, 2025 and 2026)")
    print(f"(b) reported: every series under {EVENTS_MIN} events in 2025 and 2026: {b_count_under}")


if __name__ == "__main__":
    main()
