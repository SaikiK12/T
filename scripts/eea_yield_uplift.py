"""Collateral yield on an R510-type carry book (Kraken EEA long + Hyperliquid short), from official terms
(EEAYIELD unit, 2026-12-22; docs/reviews/eea_yield_20261222.md).

The terms themselves are a desk check (docs/reviews/eea_yield_20261222/terms.csv, quoted and dated). This script
does the arithmetic and the public rate series:
- Hyperliquid's live lending reserve (POST api.hyperliquid.xyz/info {"type": "allBorrowLendReserveStates"}), checked
  against the documented rule supply = borrow rate x utilization x (1 - 10% protocol share);
- OKX's public USDC Simple Earn lending-rate history (GET /api/v5/finance/savings/lending-rate-history), hourly,
  saved as daily means;
- the sUSDe reference APY already in data/defi_yields (DefiLlama pool 66985a81, Ethena's rate, which Deribit passes
  on to USDe holders at 95%);
- the uplift table: bp a day of stake = funding at 1x x leverage + APY / 365 x the half of the stake on each venue
  (lab.funding_math.collateral_carry_bp), compared with cash (1.13) and the stake's bar (1.52).

usage: python scripts/eea_yield_uplift.py [--fetch]
  --fetch  refresh the HL snapshot and the OKX history from the public APIs (about 1 minute, 2 requests a second);
           without it the committed inputs are read.
"""
import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.funding_math import collateral_carry_bp  # noqa: E402

OUT = ROOT / "docs" / "reviews" / "eea_yield_20261222"
HL_SNAP = OUT / "hl_borrowlend_snapshot.json"
OKX_DAILY = OUT / "okx_usdc_lending_daily.csv"
DEFI = ROOT / "data" / "defi_yields" / "panel.parquet"
SUSDE_POOL = "66985a81-9c51-46ca-9977-42b4fe7bc6df"

CASH_BP = 1.13       # 3-month T-bill, bp a day (UNIT_RULES section 4)
BAR_BP = 1.52        # the stake's break-even with venue failure (docs/reviews/yields_20261203.md:14)
FUND_SEEN = 3.66     # R510 look 1 fund_book, bp of two-leg capital a day at 1x (experiments/xfund_eea_fast/FINDINGS.md)
FUND_EXPECTED = 1.8  # the FINDINGS' expected level after shrinkage (6.6%/yr at 1x)
LEG_SHARE = 0.5      # R509/R510: 1x on each leg, one leg per venue, net over 2 x 20 slots -> half the stake per venue
HL_PROTOCOL_SHARE = 0.10  # "The protocol retains 10% of borrowed interest" (HL docs, trading/portfolio-margin)
LEVERAGES = (1.0, 1.5, 2.0, 3.0)


def hl_supply_rate(borrow_apy: float, utilization: float, protocol_share: float = HL_PROTOCOL_SHARE) -> float:
    """Supplier APY on HyperCore: interest paid by borrowers, shared over all supply, less the protocol's share."""
    if not 0.0 <= utilization <= 1.0 or not 0.0 <= protocol_share < 1.0:
        raise ValueError("utilization in [0, 1] and protocol share in [0, 1)")
    return borrow_apy * utilization * (1.0 - protocol_share)


def hl_borrow_rate(utilization: float) -> float:
    """Documented stablecoin borrow APY: 0.05 + 4.75 x max(0, utilization - 0.8)."""
    return 0.05 + 4.75 * max(0.0, utilization - 0.8)


def book_row(fund_bp_1x: float, leverage: float, apy_long_venue: float, apy_short_venue: float,
             earning_share_long: float = 1.0, earning_share_short: float = 1.0) -> dict:
    """bp a day of stake for a two-leg book with half the stake on each venue. The funding scales with leverage; the
    yield accrues on the posted balance, so it does not. earning_share is the part of a venue's half that earns
    while it backs positions (1 = all of it, 0 = none, as when only idle balances earn)."""
    if leverage <= 0:
        raise ValueError("leverage > 0")
    y = (collateral_carry_bp(apy_long_venue, LEG_SHARE * earning_share_long)
         + collateral_carry_bp(apy_short_venue, LEG_SHARE * earning_share_short))
    book = fund_bp_1x * leverage + y
    return {"yield_bp": y, "book_bp": book, "excess_cash_bp": book - CASH_BP, "excess_bar_bp": book - BAR_BP}


def _post(url: str, body: dict) -> object:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def _get(url: str) -> object:
    req = urllib.request.Request(url, headers={"User-Agent": "lab-desk-check/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_hl_snapshot() -> None:
    reserves = _post("https://api.hyperliquid.xyz/info", {"type": "allBorrowLendReserveStates"})
    meta = _post("https://api.hyperliquid.xyz/info", {"type": "spotMeta"})
    names = {str(t["index"]): t["name"] for t in meta["tokens"]}
    HL_SNAP.write_text(json.dumps({
        "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "request": 'POST https://api.hyperliquid.xyz/info {"type":"allBorrowLendReserveStates"}',
        "token_names_from_spotMeta": {str(i): names.get(str(i)) for i, _ in reserves},
        "reserves": reserves}, indent=1))


def okx_daily(rows: list) -> pd.DataFrame:
    """Hourly OKX lending-rate rows -> daily means (UTC) of `lendingRate` (paid to lenders) and `rate` (market)."""
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df["ts"].astype("int64"), unit="ms", utc=True)
    df["date"] = df["ts"].dt.strftime("%Y-%m-%d")
    for c in ("lendingRate", "rate"):
        df[c] = df[c].astype(float)
    g = df.groupby("date").agg(lending_rate=("lendingRate", "mean"), market_rate=("rate", "mean"),
                               hours=("lendingRate", "size")).reset_index()
    return g


def fetch_okx_history(days: int = 400) -> None:
    rows, after = [], None
    stop = int((time.time() - days * 86400) * 1000)
    for _ in range(int(days * 24 / 100) + 5):
        url = "https://www.okx.com/api/v5/finance/savings/lending-rate-history?ccy=USDC&limit=100"
        if after:
            url += f"&after={after}"
        d = _get(url)
        page = d.get("data", [])
        if not page:
            break
        rows += page
        after = min(int(r["ts"]) for r in page)
        if after < stop:
            break
        time.sleep(0.5)
    g = okx_daily(rows)
    g = g[g.hours >= 20]                          # drop the partial first and last days
    g.to_csv(OKX_DAILY, index=False, float_format="%.6f")


def rates_summary() -> pd.DataFrame:
    out = []
    snap = json.loads(HL_SNAP.read_text())
    for idx, s in snap["reserves"]:
        u, b, sup = float(s["utilization"]), float(s["borrowYearlyRate"]), float(s["supplyYearlyRate"])
        out.append({"series": f"hl_supply_{snap['token_names_from_spotMeta'].get(str(idx))}", "window": snap["fetched_utc"],
                    "apy": sup, "check": hl_supply_rate(b, u), "note": f"borrow {b} utilization {u:.4f} (formula {hl_borrow_rate(u):.4f})"})
    okx = pd.read_csv(OKX_DAILY)
    okx["month"] = okx.date.str[:7]
    for label, sub in (("last 30 d", okx.tail(30)), ("last 365 d", okx.tail(365))):
        out.append({"series": "okx_usdc_simple_earn_lending", "window": f"{label} to {okx.date.iloc[-1]}",
                    "apy": sub.lending_rate.mean(), "check": None, "note": f"market rate {sub.market_rate.mean():.4f}"})
    m = okx.groupby("month").lending_rate.mean()
    out.append({"series": "okx_usdc_simple_earn_lending", "window": f"monthly min {m.idxmin()} / max {m.idxmax()}",
                "apy": m.min(), "check": m.max(), "note": "check column holds the max monthly mean"})
    p = pd.read_parquet(DEFI)
    p = p[p.pool == SUSDE_POOL].copy()
    p["date"] = pd.to_datetime(p.date)
    for y in (2024, 2025, 2026):
        sub = p[p.date.dt.year == y]
        out.append({"series": "susde_apy_defillama", "window": f"{y} ({sub.date.min():%m-%d}..{sub.date.max():%m-%d})",
                    "apy": sub.apy.mean() / 100, "check": None, "note": "Deribit pays USDe holders Ethena's APR x 0.95"})
    last = p[p.date > p.date.max() - pd.Timedelta(days=30)]
    out.append({"series": "susde_apy_defillama", "window": f"last 30 d to {p.date.max():%Y-%m-%d}",
                "apy": last.apy.mean() / 100, "check": None, "note": "x 0.95 Deribit fee"})
    return pd.DataFrame(out)


def uplift_table(rates: pd.DataFrame) -> pd.DataFrame:
    hl = float(rates.loc[rates.series == "hl_supply_USDC", "apy"].iloc[0])
    susde30 = float(rates.loc[(rates.series == "susde_apy_defillama") & rates.window.str.startswith("last 30"), "apy"].iloc[0])
    # (name, long-venue APY, short-venue APY, long earning share, short earning share, status of the weakest link)
    combos = [
        ("R510 as run: Kraken USD/EUR + HL USDC, no yield", 0.0, 0.0, 1.0, 1.0, "VERIFIED"),
        ("Kraken USDC Auto Earn 4.25% (if it backs futures)", 0.0425, 0.0, 1.0, 1.0, "PARTLY"),
        ("HL portfolio margin USDC supply, all of the HL half earns", 0.0, hl, 1.0, 1.0, "PARTLY"),
        ("HL portfolio margin USDC supply, margin in use earns nothing", 0.0, hl, 1.0, 0.0, "PARTLY"),
        ("Kraken USDC Auto Earn + HL supply (both hold)", 0.0425, hl, 1.0, 1.0, "PARTLY"),
        ("Upper bound: Kraken USDG 18 m Fixed 6.15% + HL 3.6% (kink max; not collateral today)", 0.0615,
         hl_supply_rate(hl_borrow_rate(0.8), 0.8), 1.0, 1.0, "UNVERIFIED"),
        ("Deribit USDe long leg (Ethena 30 d x 0.95) + HL supply", susde30 * 0.95, hl, 1.0, 1.0, "PARTLY"),
    ]
    rows = []
    for name, ya, yb, sa, sb, status in combos:
        for fund_label, fund in (("seen 3.66", FUND_SEEN), ("expected 1.8", FUND_EXPECTED)):
            for lev in LEVERAGES:
                r = book_row(fund, lev, ya, yb, sa, sb)
                rows.append({"combination": name, "status": status, "apy_long_venue": ya, "apy_short_venue": yb,
                             "fund_level": fund_label, "leverage": lev, **r})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.fetch:
        fetch_hl_snapshot()
        fetch_okx_history()
    rates = rates_summary()
    rates.to_csv(OUT / "rates_summary.csv", index=False, float_format="%.6f")
    up = uplift_table(rates)
    up.to_csv(OUT / "uplift.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 200)
    print(rates.to_string(index=False))
    show = up[up.leverage.isin([1.0, 1.5, 2.0])]
    print(show.pivot_table(index=["combination", "fund_level"], columns="leverage",
                           values="excess_cash_bp", sort=False).round(2).to_string())
    print(up.drop_duplicates("combination")[["combination", "yield_bp"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
