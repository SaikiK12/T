"""EUR-base hurdle and currency implementation for a French resident (EURBASE, 2026-12-23; lab/eur_base.py).

Information, not orders. No round id: implementation finance and a desk check, not an edge test.

Two commands:
- `fetch` (network, run by hand): SOFR (New York Fed API) and ESTR (ECB data portal) from 2025-12-01, Orderly's
  PERP_EURUSD_USDC settled funding from its listing to 2026-09-30 23:59:59 UTC (EURUSD is not in R620's basket), and
  contract SPECS only (Kraken PF_EURUSD instrument, Orderly market info, Hyperliquid HIP-3 xyz/km metas, Hyperliquid
  spot tokens) -> data/eur_base_20261223/ (provenance: docs/provenance/eur_base_20261223.json).
- `run` (offline): FX-perp funding paid by a long EURUSD hedge before 2026-10-01 (Kraken PF_EURUSD, Hyperliquid
  xyz:EUR and km:EUR, Deribit EURC_USDC-PERPETUAL from data/allvenue_funding with a pyarrow filter t < 2026-10-01 at
  read time; Orderly from the fetch), against the CIP cost SOFR - ESTR on the same days; the after-tax EUR hurdle
  table for 2k and 50k; the allocator's books in EUR base with a hedge ratio chosen jointly with the weights
  (lab.eur_base.allocate_eur on scripts/allocate.py's scenarios) -> docs/reviews/eur_base_20261223/summary.json.

usage: python scripts/eur_base.py fetch
       python scripts/eur_base.py run [--S 20000]
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import io
import json
import math
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import allocator as al  # noqa: E402
from lab import eur_base as eb  # noqa: E402
from lab import tbill  # noqa: E402

DATA = ROOT / "data" / "eur_base_20261223"
OUT = ROOT / "docs" / "reviews" / "eur_base_20261223"
POOL = ROOT / "data" / "allvenue_funding"
CUT = pd.Timestamp("2026-10-01", tz="UTC")
CUT_MS = int(CUT.value // 10 ** 6)
UA = {"User-Agent": "Mozilla/5.0 (lab EURBASE desk check)"}
STAKES = (2000.0, 50000.0)
TBILL_DISCOUNT = 4.34        # lab/tbill.py:11 (13-week bill, 2026-12-21)
LIVRET_A = 0.017             # service-public F2365 (1 Aug 2026 - 31 Jan 2027), cap 22,950
LIVRET_A_CAP = 22_950.0
LDDS, LDDS_CAP = 0.017, 12_000.0    # service-public F2368
LEP, LEP_CAP = 0.025, 10_000.0      # service-public F2367, RFR <= 23,028 EUR for one part (metropole, 2026)
MMF_TER = 0.0010             # assumption: a euro money-market fund's fees, not a quoted fund
BASIS = (0.0, -0.0020)       # cross-currency basis on the EUR leg: 0 and -20 bp (not measured here)
KRAKEN_BUFFER = 0.30         # USD buffer as a share of the Kraken account: 20% of its notional at 1.5x account leverage
SPREAD_HALF_BP = 1.0         # assumption: half-spread per side on a EURUSD perp (not measured: prices reserved)
FEES_BP = {"kraken": 5.0,    # support.kraken.com fees-for-derivatives-trading-eea, tier 1 taker 0.05%
           "hl_xyz": 0.9,    # hyperliquid docs/trading/fees: growth mode all-in taker 0.0045%-0.009%
           "orderly": 5.0,   # scripts/radar.py FEE['orderly'] (builder-set; base taker 3 bp)
           "deribit": 5.0}   # assumption (not read)
FX_SERIES = {"kraken": ("kraken/funding/PF_EURUSD.parquet", "Kraken PF_EURUSD"),
             "hl_xyz": ("hyperliquid/funding/xyz_EUR.parquet", "Hyperliquid xyz:EUR (HIP-3)"),
             "hl_km": ("hyperliquid/funding/km_EUR.parquet", "Hyperliquid km:EUR (HIP-3, now delisted)"),
             "deribit": ("deribit/funding/EURC_USDC-PERPETUAL.parquet", "Deribit EURC_USDC-PERPETUAL")}


# ---- fetch ---------------------------------------------------------------------------------------------------------

def get(url, data=None, pause=0.6):
    req = urllib.request.Request(url, data=data, headers={**UA, **({"Content-Type": "application/json"} if data else {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    time.sleep(pause)
    return body


def hl(payload):
    return json.loads(get("https://api.hyperliquid.xyz/info", json.dumps(payload).encode()))


def fetch(_args):
    raw = DATA / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    today = time.strftime("%Y-%m-%d", time.gmtime())
    sofr_url = ("https://markets.newyorkfed.org/api/rates/secured/sofr/search.json?startDate=2025-12-01"
                f"&endDate={today}")
    b = get(sofr_url)
    (raw / "sofr.json").write_bytes(b)
    rows = sorted((x["effectiveDate"], float(x["percentRate"])) for x in json.loads(b)["refRates"])
    pd.DataFrame(rows, columns=["date", "pct"]).to_csv(DATA / "sofr.csv", index=False)
    estr_url = "https://data-api.ecb.europa.eu/service/data/EST/B.EU000A2X2A25.WT?startPeriod=2025-12-01&format=csvdata"
    b = get(estr_url)
    (raw / "estr.csv").write_bytes(b)
    e = pd.read_csv(io.BytesIO(b))
    if not {"TIME_PERIOD", "OBS_VALUE"} <= set(e.columns):
        raise SystemExit("ECB answer is not the ESTR CSV")
    e[["TIME_PERIOD", "OBS_VALUE"]].rename(columns={"TIME_PERIOD": "date", "OBS_VALUE": "pct"}).to_csv(
        DATA / "estr.csv", index=False)
    info = json.loads(get("https://api-evm.orderly.org/v1/public/info/PERP_EURUSD_USDC"))
    (raw / "orderly_info_PERP_EURUSD_USDC.json").write_text(json.dumps(info, indent=1))
    mkt = json.loads(get("https://api-evm.orderly.org/v1/public/futures/PERP_EURUSD_USDC"))   # not a reserved series
    (raw / "orderly_futures_PERP_EURUSD_USDC.json").write_text(json.dumps(mkt, indent=1))
    start = int(info["data"]["created_time"])
    fund = []
    for page in range(1, 21):
        url = ("https://api-evm.orderly.org/v1/public/funding_rate_history?symbol=PERP_EURUSD_USDC"
               f"&start_t={start}&end_t={CUT_MS - 1}&page={page}&size=500")
        d = json.loads(get(url))
        (raw / f"orderly_funding_page{page}.json").write_text(json.dumps(d))
        got = [(int(x["funding_rate_timestamp"]), float(x["funding_rate"])) for x in d["data"]["rows"]]
        fund += got
        if len(got) < 500:
            break
    f = pd.DataFrame(sorted(set(fund)), columns=["t", "rate"])
    f = f[f.t < CUT_MS]
    n = float(info["data"]["funding_period"])
    f["interval_h"] = n
    f["rate_per_hour"] = f.rate / n
    f.to_csv(DATA / "orderly_eurusd_funding.csv", index=False)
    kr = json.loads(get("https://futures.kraken.com/derivatives/api/v3/instruments"))
    spec = {"fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "kraken_PF_EURUSD": [x for x in kr["instruments"] if x.get("symbol") == "PF_EURUSD"],
            "orderly_PERP_EURUSD_USDC": info["data"], "orderly_PERP_EURUSD_USDC_market": mkt["data"]}
    dexs = hl({"type": "perpDexs"})
    spec["hl_perp_dexs"] = [d["name"] for d in dexs if d]
    for dex in ("xyz", "km"):
        m = hl({"type": "meta", "dex": dex})
        spec[f"hl_{dex}"] = {"collateralToken": m.get("collateralToken"),
                             "universe": [u for u in m["universe"] if u["name"].split(":")[-1] in ("EUR", "GBP", "JPY")],
                             "marginTables": [t for t in m.get("marginTables", []) if t[0] == 50]}
    sm = hl({"type": "spotMeta"})
    names = {t["index"]: t["name"] for t in sm["tokens"]}
    eur_tok = [t for t in sm["tokens"] if "EUR" in t["name"].upper()]
    spec["hl_spot_eur_tokens"] = eur_tok
    spec["hl_spot_pairs_with_eur_token"] = [u["name"] for u in sm["universe"]
                                            if any("EUR" in names[i].upper() for i in u["tokens"])]
    spec["hl_spot_quote_index0"] = names.get(0)
    (DATA / "specs.json").write_text(json.dumps(spec, indent=1))
    print(f"SOFR {len(rows)} days, ESTR {len(e)} days, Orderly EURUSD {len(f)} settlements "
          f"{pd.to_datetime(f.t.min(), unit='ms')}..{pd.to_datetime(f.t.max(), unit='ms')}")


# ---- run -----------------------------------------------------------------------------------------------------------

def load_rates():
    s = pd.read_csv(DATA / "sofr.csv", parse_dates=["date"]).set_index("date").pct
    e = pd.read_csv(DATA / "estr.csv", parse_dates=["date"]).set_index("date").pct
    return s, e


def fx_funding():
    """{key: hourly frame (dt, rate_per_hour)} of each FX perp, rows t < 2026-10-01 only."""
    out = {}
    for k, (rel, _) in FX_SERIES.items():
        d = pq.read_table(POOL / rel, columns=["t", "rate_per_hour"], filters=[("t", "<", CUT_MS)]).to_pandas()
        if len(d):
            out[k] = d
    o = pd.read_csv(DATA / "orderly_eurusd_funding.csv")
    assert (o.t < CUT_MS).all()
    out["orderly"] = o[["t", "rate_per_hour", "interval_h"]]
    for k, d in out.items():
        d["dt"] = pd.to_datetime(d.t, unit="ms", utc=True)
    return out


def funding_stats(d, sofr, estr):
    """Funding paid by a LONG (bp/day of notional) and the CIP cost SOFR - ESTR over the same days."""
    hours = d.get("interval_h", pd.Series(1.0, index=d.index)).astype(float)
    paid = d.rate_per_hour * hours                         # settled amount per print, + when longs pay
    day = d.dt.dt.floor("D")
    daily = paid.groupby(day).sum()
    n = len(daily)
    m = float(daily.mean()) / eb.BP
    se = float(daily.std(ddof=1)) / math.sqrt(n) / eb.BP
    per_hour = d.rate_per_hour / eb.BP * 24                 # bp/day if every hour paid this hour's rate
    lo, hi = per_hour.quantile([0.01, 0.99])
    trimmed = float(per_hour.clip(lo, hi).mean())
    month = daily.groupby(daily.index.strftime("%Y-%m")).mean() / eb.BP
    idx = daily.index.tz_localize(None)
    diff = (sofr.reindex(idx, method="ffill") - estr.reindex(idx, method="ffill")).dropna()
    cip_bp = float(diff.mean()) / 100 / eb.DAYS / eb.BP
    return {"first": str(d.dt.min()), "last": str(d.dt.max()), "days": n, "prints": int(len(d)),
            "mean_bp_day": m, "se_bp_day": se, "t": m / se if se else None,
            "median_bp_day": float(per_hour.median()), "trimmed_bp_day": trimmed,
            "share_hours_long_pays": float((d.rate_per_hour > 0).mean()),
            "share_hours_zero": float((d.rate_per_hour == 0).mean()),
            "month_min": float(month.min()), "month_max": float(month.max()),
            "annual_pct": m * eb.DAYS * eb.BP * 100, "cip_sofr_minus_estr_pct": float(diff.mean()),
            "cip_bp_day": cip_bp, "funding_minus_cip_bp_day": m - cip_bp}


def hurdle_table(r_sofr, r_estr, r_bill, fx_sd):
    """After-tax EUR return (annual) of each risk-free choice, and the 1-in-20 loss of the unhedged bill."""
    rng = np.random.default_rng(20261223)
    s = np.exp(fx_sd * rng.standard_normal(200_000) - 0.5 * fx_sd ** 2) - 1.0
    unhedged = eb.after_tax((1 + r_bill) * (1 + s) - 1)
    mmf = r_estr - MMF_TER
    rows = [
        ("Livret A", LIVRET_A, 0.0, LIVRET_A, "22,950 EUR cap; anyone; tax-free", None),
        ("LDDS", LDDS, 0.0, LDDS, "12,000 EUR cap; French tax domicile; tax-free", None),
        ("LEP", LEP, 0.0, LEP, "10,000 EUR cap; RFR <= 23,028 EUR (1 part); tax-free", None),
        ("ESTR money-market fund", mmf, eb.PFU, mmf * (1 - eb.PFU), f"ESTR {100 * r_estr:.3f}% - {100 * MMF_TER:.2f}% fees",
         None),
        ("USD T-bill hedged (CIP, basis 0)", eb.hedged_bill(r_bill, r_sofr, r_estr, 0.0), eb.PFU,
         eb.hedged_bill(r_bill, r_sofr, r_estr, 0.0) * (1 - eb.PFU), "3-month forward priced off SOFR and ESTR", None),
        ("USD T-bill hedged (CIP, basis -20 bp)", eb.hedged_bill(r_bill, r_sofr, r_estr, BASIS[1]), eb.PFU,
         eb.hedged_bill(r_bill, r_sofr, r_estr, BASIS[1]) * (1 - eb.PFU), "basis not measured", None),
        ("USD T-bill unhedged (E[s] = 0)", r_bill, eb.PFU, float(unhedged.mean()), "EUR/USD sd "
         f"{100 * fx_sd:.1f}%/yr", float(-np.quantile(unhedged, 0.05))),
        ("USD T-bill unhedged (UIP: E[s] = CIP points)", r_bill + eb.forward_points(r_sofr, r_estr), eb.PFU,
         None, "same as hedged in expectation, with the FX risk", None),
    ]
    out = []
    for name, gross, tax, net, note, loss in rows:
        out.append({"product": name, "gross_pct": 100 * gross, "tax": tax,
                    "after_tax_pct": None if net is None else 100 * net, "note": note,
                    "one_in_20_loss_pct": None if loss is None else 100 * loss,
                    "eur_yr_2k": None if net is None else net * 2000,
                    "eur_yr_50k": None if net is None else net * 50000})
    return out


def load_allocate():
    spec = importlib.util.spec_from_file_location("allocate_script", ROOT / "scripts" / "allocate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def implementations(c_xyz, c_orderly_band, cip_c):
    """(label, name, usd_share per book, hedge carry c per book, hedge grid, drift). Books: CARRY_KHL, VAULT_LLP,
    VAULT_HLP, ORDERLY_CLAMP. EUR margin on Kraken leaves the Hyperliquid half (0.5) of CARRY_KHL in USD; the hedge
    ratio h is a share of each book's USD capital. drift 0 = random-walk EUR/USD; cip_c = uncovered interest parity."""
    grid = (0.0, 0.25, 0.5, 0.75, 1.0)
    u_b = [0.5, 1.0, 1.0, 1.0]
    return [
        ("A", "all USDC, unhedged", [1.0, 1.0, 1.0, 1.0], [0.0] * 4, (0.0,), 0.0),
        ("B", "EUR margin on Kraken, HL half unhedged", u_b, [0.0] * 4, (0.0,), 0.0),
        ("B2", "B with a USD buffer of 20% of the Kraken notional (no interest on uncovered losses)",
         [0.5 + 0.5 * KRAKEN_BUFFER, 1.0, 1.0, 1.0], [0.0] * 4, (0.0,), 0.0),
        ("C", "B + long xyz:EUR on Hyperliquid (measured funding + fees)", u_b, [c_xyz] * 4, grid, 0.0),
        ("D", "B + long EURUSD at the CIP cost (forward-equivalent)", u_b, [cip_c] * 4, grid, 0.0),
        ("E", "B + long Orderly EURUSD, zero funding in its band (fees + spread)", u_b, [c_orderly_band] * 4, grid,
         0.0),
        ("G", "D under UIP (E[s] = CIP points)", u_b, [cip_c] * 4, grid, cip_c),
        ("H", "C under UIP (E[s] = CIP points)", u_b, [c_xyz] * 4, grid, cip_c),
    ]


def run(args):
    sofr, estr = load_rates()
    alloc = load_allocate()
    rates = json.loads((ROOT / "research" / "allocator" / "external_rates.json").read_text())
    fx_sd = rates["eurusd"]["daily_sd"] * math.sqrt(rates["eurusd"]["days_per_year"])
    r_sofr, r_estr = sofr.iloc[-1] / 100, estr.iloc[-1] / 100
    r_bill = tbill.coupon_equivalent(TBILL_DISCOUNT) / 100
    cip_c = eb.forward_points(r_sofr, r_estr)                        # one-year carry of a USD->EUR forward hedge
    fund = {k: funding_stats(d, sofr, estr) for k, d in fx_funding().items()}
    for k, st in fund.items():
        fee = FEES_BP["hl_xyz"] if k.startswith("hl") else FEES_BP.get(k, 5.0)
        st["fee_bp_side"] = fee
        st["hedge_carry_pct_1x_2x_3x"] = [100 * eb.perp_hedge_carry(st["mean_bp_day"], fee_bp=x * fee,
                                                                    spread_bp=x * SPREAD_HALF_BP) for x in (1, 2, 3)]
    # hedge carries per unit notional over a year at 1x costs (fees and half-spread on one round trip)
    live = {k: fund[k]["hedge_carry_pct_1x_2x_3x"][0] / 100 for k in ("kraken", "hl_xyz", "orderly")}
    c_band = eb.perp_hedge_carry(0.0, fee_bp=FEES_BP["orderly"], spread_bp=SPREAD_HALF_BP)
    live["orderly_band_zero_funding"] = c_band
    hurdle = hurdle_table(r_sofr, r_estr, r_bill, fx_sd)
    ladder = [("livret_a", LIVRET_A, 0.0, LIVRET_A_CAP), ("ldds", LDDS, 0.0, LDDS_CAP),
              ("mmf", r_estr - MMF_TER, eb.PFU, None)]
    pop = alloc.load_population()
    post = alloc.posteriors(pop)
    checks = alloc.load_checks(None)
    strat = []
    for k, (m, v, _, _) in post.items():
        sd = math.sqrt(v)
        u = 0.5 if k == "CARRY_KHL" else 1.0
        row = {"id": k, "m": m, "s": sd, "usd_share_eur_margin": u,
               "usd_excess_over_bill": m - eb.bp_day(r_bill)}
        for name, cost_bp, h in (("unhedged", 0.0, 0.0), ("hedged_xyz", -eb.bp_day(live["hl_xyz"]), 1.0),
                                 ("hedged_orderly_band", -eb.bp_day(c_band), 1.0),
                                 ("hedged_cip", -eb.bp_day(cip_c), 1.0)):
            mu_eur = m - h * u * cost_bp
            for cash_name, cash in (("livret_a", LIVRET_A), ("mmf_after_tax", (r_estr - MMF_TER) * (1 - eb.PFU))):
                ex = (1 - eb.PFU) * mu_eur - eb.bp_day(cash)
                row[f"{name}_after_tax_excess_vs_{cash_name}"] = ex
                row[f"{name}_p_gt_{cash_name}"] = eb.p_above((1 - eb.PFU) * mu_eur, (1 - eb.PFU) * sd, eb.bp_day(cash))
        strat.append(row)
    impl = []
    for stake in STAKES:
        cash_rate, placed = eb.cash_ladder(stake, ladder)
        books, shocks, crash, basket, _, _ = alloc.build(pop, post, checks, rates, stake)
        base = al.scenario_base(books, shocks, crash, basket, S=args.S, seed=alloc.SEED, fx_sd_annual=fx_sd)
        s = base["fx"]
        kw = dict(c=0.10, ub=np.array([1.0, 0.20, 0.20, 1.0]), A=np.array([[0.5, 0.0, 1.0, 0.0]]), b=np.array([0.5]))
        for label, name, u, c, grid, drift in implementations(live["hl_xyz"], c_band, cip_c):
            best = None
            for lev in (1.0, 1.25, 1.5, 2.0):
                R = np.column_stack([al.book_returns(b, base, lev if b.id == "CARRY_KHL" else 1.0) for b in books])
                bh, rows = eb.allocate_eur(R, s, u, c, cash_rate, hedge_grid=grid, tax=eb.PFU, drift=drift, **kw)
                if best is None or bh["stats"]["growth"] > best[0]["stats"]["growth"] + 1e-12:
                    best = (bh, rows, lev, R)
            bh, rows, lev, R = best
            st = bh["stats"]
            pre = eb.eur_matrix(R, s, u, [bh["h"]] * 4, c, tax=None, drift=drift)
            pre_rp = cash_rate + (pre - cash_rate) @ bh["w"]      # risky books before tax, cash after (tax-free)
            # the optimiser prices cash at the stake's ladder rate; the report puts the cash left over in the ladder
            # (the carry's money leaves the money-market fund first) and compares with the whole stake in it
            left = (1.0 - bh["w"].sum()) * stake
            risky_eur = float((bh["R"] @ bh["w"]).mean()) * stake
            cash_left = eb.cash_ladder(left, ladder)[0] * left
            hedge_cost = -bh["h"] * float(np.dot(np.asarray(u) * bh["w"], c)) * stake
            impl.append({"stake": stake, "label": label, "implementation": name, "leverage": lev, "h": bh["h"],
                         "weights": {b.id: round(float(w), 4) for b, w in zip(books, bh["w"])},
                         "after_tax_eur_yr": risky_eur + cash_left, "cash_after_tax_eur_yr": cash_rate * stake,
                         "over_cash_eur_yr": risky_eur + cash_left - cash_rate * stake,
                         "hedge_cost_eur_yr_pre_tax": hedge_cost, "hedge_notional_eur": bh["h"] * float(
                             np.dot(u, bh["w"])) * stake,
                         "one_in_20_loss_pct": 100 * st["var95"], "one_in_20_loss_eur": st["var95"] * stake,
                         "cvar95_pct": 100 * st["cvar95"], "p_loss20": st["p_loss20"],
                         "pre_tax_eur_yr": float(pre_rp.mean()) * stake,
                         "growth_by_h": {str(r["h"]): r["stats"]["growth"] for r in rows},
                         "by_h": {str(r["h"]): {"w_carry": float(r["w"][0]), "after_tax_eur_yr": r["stats"]["mean"] * stake,
                                                "one_in_20_loss_pct": 100 * r["stats"]["var95"],
                                                "cvar95_pct": 100 * r["stats"]["cvar95"]} for r in rows},
                         "cash_ladder": [(n, a, 100 * r) for n, a, r in placed]})
    js = {"generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "S": args.S, "seed": alloc.SEED,
          "rates": {"sofr_pct": 100 * r_sofr, "sofr_date": str(sofr.index[-1].date()), "estr_pct": 100 * r_estr,
                    "estr_date": str(estr.index[-1].date()), "tbill_discount_pct": TBILL_DISCOUNT,
                    "tbill_coupon_equiv_pct": 100 * r_bill, "fx_sd_annual": fx_sd,
                    "cip_points_1y_pct": 100 * cip_c, "pfu": eb.PFU},
          "fx_perp_funding": fund, "hedge_carry_live_1x": live, "hurdle": hurdle, "strategies": strat,
          "implementations": impl}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(js, indent=1, default=float))
    print(json.dumps({"rates": js["rates"], "live": live}, indent=1))
    for k, st in fund.items():
        print(k, {x: (round(y, 3) if isinstance(y, float) else y) for x, y in st.items()})
    for r in hurdle:
        print(r)
    for r in strat:
        print({x: (round(y, 3) if isinstance(y, float) else y) for x, y in r.items()})
    for r in impl:
        print({x: (round(y, 4) if isinstance(y, float) else y) for x, y in r.items() if x != "cash_ladder"})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch").set_defaults(fn=fetch)
    r = sub.add_parser("run")
    r.add_argument("--S", type=int, default=20_000)
    r.set_defaults(fn=run)
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
