"""Venue-failure hazard by class (ALLOCATOR3, docs/reviews/venue_hazard_20261223.md). Descriptive; no lane, no id.

Classes (the brief): C1 an EU/US-regulated CEX more than 10 years old; C2 other CEXs; C3 a DEX with over two years
and over $1B TVL; C4 other DEXs. An event is a failure or hack that cost customers money at the event (customers'
claims frozen or cut); hacks the venue covered at once are listed with severity 0 and not counted as events.

- CEX: the room's top-20 count (docs/reviews/room_20261203/reader_venue_failures.md Q2: Mt. Gox, Bitfinex, BTC-e, FTX
  over 20 venues x the years since 2013), split by class from the member table CEX_MEMBERS (launch dates, regulator;
  tag [K]: public record, not re-fetched in this session). Severity = share of the claim lost, 'event' (within the
  year) and 'final' (nominal, claim currency).
- DEX: the derivatives venues of docs/reviews/vault_hazard_20261222 (DefiLlama TVL histories in
  data/vault_hazard_20261222/tvl, streamed and stopped at the first point on or after 2026-10-01; pool-years at
  TVL >= $10M by scripts/vault_hazard.py pool_years) split into C3 (TVL >= $1B and at least two years since the
  venue's first TVL point) and C4 (the rest). Events: the four venue failures of that review (events.csv, line
  'venue', loss >= 20% at the event, TVL >= $10M), each classed by the venue's state at the event.
- Garwood (exact Poisson) 90% intervals; the allocator draws the rate from Gamma(events + 0.5, venue-years).

C3 (VENUEHAZ2, docs/reviews/venue_hazard_c3_20261223.md): the C3 denominator and numerator from DefiLlama. A venue
enters C3 on the first day it held at least $1B TVL and was at least two years past its first TVL point, and stays in
until 2026-09-30 (or the end of its history); the strict variant counts only the days at or above $1B. Perp DEXs,
spot AMMs / lenders / CDPs / liquid staking, and bridges are kept apart. Events are DefiLlama hacks (rows before
2026-10-01) at a venue while it was in C3, plus listed incidents that are not hacks (C3_INCIDENTS).

    python scripts/venue_hazard_classes.py      # -> docs/reviews/venue_hazard_20261223/{classes.csv,summary.json}
    python scripts/venue_hazard_classes.py c3-fetch [--budget-s 840]   # -> data/venue_hazard_c3_20261223 (resumable)
    python scripts/venue_hazard_classes.py c3   # -> docs/reviews/venue_hazard_c3_20261223/{venues,events,classes}.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import importlib.util
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "reviews" / "venue_hazard_20261223"
VH = ROOT / "docs" / "reviews" / "vault_hazard_20261222"
TVL = ROOT / "data" / "vault_hazard_20261222" / "tvl"
CUT = dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc)
CUT_S = int(CUT.timestamp())
START = dt.date(2013, 1, 1)          # the room's count starts in 2013 (reader Q2)
END = dt.date(2026, 10, 1)
TOP_SLOTS = 20                       # top-20 venues at the time (reader Q2)
READER = "docs/reviews/room_20261203/reader_venue_failures.md"

# EU/US-regulated CEXs in the top 20 at some time: (venue, customer service start, regulator today) [K]
CEX_MEMBERS = [
    ("Bitstamp", dt.date(2011, 8, 1), "Luxembourg payment institution (CSSF), NYDFS BitLicense, MiCA"),
    ("Coinbase", dt.date(2012, 10, 1), "US: state money transmitter licences, NYDFS; SEC-listed; MiCA (Luxembourg)"),
    ("Kraken", dt.date(2013, 9, 10), "US FinCEN MSB and state licences; EU MiCA CASP (Ireland), MiFID (Cyprus)"),
    ("Gemini", dt.date(2015, 10, 25), "NYDFS trust company; MiCA (Malta)"),
]
# events and covered incidents: (date, venue, class at the event, cost customers money, sev event, sev final, source)
CEX_EVENTS = [
    ("2014-02-28", "Mt. Gox", "C2", True, 1.0, 0.0, f"{READER}:23 [S]; trustee site www.mtgox.com fetched (repayments "
     "running, deadlines extended to 2027-10-31) [P]; final share in claim terms not found: 0 assumed as the reader"),
    ("2016-08-02", "Bitfinex", "C2", True, 0.36067, 0.0, f"{READER}:24 [S]: 36.067% haircut, BFX tokens redeemed at $1"),
    ("2017-07-26", "BTC-e", "C2", True, 1.0, 1.0, f"{READER}:25 [S]: funds seized, about 0% recovered"),
    ("2022-11-11", "FTX", "C2", True, 1.0, 0.0, f"{READER}:31 [S]: plan pays 100% + interest of petition-date claims; "
     "Kroll site HTTP 403 in this session"),
    ("2015-01-04", "Bitstamp", "C2", False, 0.0, 0.0, "hot-wallet hack covered by the venue [K]"),
    ("2019-05-07", "Binance", "C2", False, 0.0, 0.0, f"{READER}:29 [P snippet]: SAFU covered in full"),
    ("2020-09-26", "KuCoin", "C2", False, 0.0, 0.0, f"{READER}:30 [S]: 84% recovered, rest from insurance"),
    ("2025-02-21", "Bybit", "C2", False, 0.0, 0.0, "about $1.5B ETH stolen; customer balances covered [K]"),
]
OUTSIDE_TOP20 = [("2019-01-15", "QuadrigaCX", 1.0, 0.869, f"{READER}:26 [S] (13.1% paid)"),
                 ("2019-01-14", "Cryptopia", 1.0, None, f"{READER}:27 [S]"),
                 ("2018-09-14", "Zaif", 1.0, None, f"{READER}:28 [S] (partial)"),
                 ("2021-04-21", "Thodex", 1.0, 1.0, f"{READER}:33 [S]")]


def _years(a, b):
    return max(0.0, (b - a).days / 365.25)


def _vh():
    spec = importlib.util.spec_from_file_location("vault_hazard", ROOT / "scripts" / "vault_hazard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_tvl(slug):
    """(ts_s, tvl) points before 2026-10-01; the CSV is streamed and stops at the first point on or after the cut
    (points are written in time order by scripts/vault_hazard.py)."""
    t, v = [], []
    p = TVL / f"{slug}.csv"
    if not p.exists():
        return np.array(t), np.array(v)
    with open(p, newline="") as fh:
        rd = csv.reader(fh)
        next(rd)
        for row in rd:
            ts = int(float(row[0]))
            if ts >= CUT_S:
                break
            t.append(ts)
            v.append(float(row[1]))
    return np.array(t, float), np.array(v, float)


def cls_row(name, events, years, sev_event, sev_final, vh, note=""):
    lo, hi = vh.garwood(events, years) if years > 0 else (0.0, float("inf"))
    return {"class": name, "venue_years": years, "events": events, "rate": events / years if years else None,
            "jeffreys_mean": (events + 0.5) / years if years else None, "garwood90": [lo, hi],
            "severities_event": sev_event, "severities_final": sev_final,
            "mean_event": float(np.mean(sev_event)) if sev_event else None,
            "mean_final": float(np.mean(sev_final)) if sev_final else None, "note": note}


def main():
    vh = _vh()
    OUT.mkdir(parents=True, exist_ok=True)
    # ---- CEX ----
    c1_years = {v: _years(max(START, s.replace(year=s.year + 10)), END) for v, s, _ in CEX_MEMBERS}
    reg_years = {v: _years(max(START, s), END) for v, s, _ in CEX_MEMBERS}
    top_years = TOP_SLOTS * _years(START, END)
    ev = [e for e in CEX_EVENTS if e[3]]
    c2_sev_e, c2_sev_f = [e[4] for e in ev if e[2] == "C2"], [e[5] for e in ev if e[2] == "C2"]
    rows = [cls_row("C1 EU/US-regulated CEX > 10 years", 0, sum(c1_years.values()), [], [], vh,
                    "members from their 10th year: " + ", ".join(f"{k} {v:.2f}" for k, v in c1_years.items())),
            cls_row("C1b EU/US-regulated CEX, any age (top 20)", 0, sum(reg_years.values()), [], [], vh,
                    "the same venues since 2013 or launch; superset of C1 (allocator input for Kraken)"),
            cls_row("C2 other CEXs (top 20)", len(c2_sev_e), top_years - sum(reg_years.values()), c2_sev_e, c2_sev_f, vh,
                    "20 slots x 2013-01..2026-09 minus the regulated venues' years"),
            cls_row("all top-20 CEX (v2 input: 4 / 266.7)", len(ev), top_years, c2_sev_e, c2_sev_f, vh, "")]
    # ---- DEX ----
    den = list(csv.DictReader(open(VH / "denominator.csv", newline="")))
    venues = [r for r in den if r["kind"] in ("venue", "pool", "house")]
    y3 = 0.0
    per = []
    for r in venues:
        t, v = read_tvl(r["slug"])
        if not len(t):
            continue
        age_ok = t >= t.min() + 2 * 365.25 * 86400
        a = vh.pool_years(t[age_ok], v[age_ok], 1e9, end_s=CUT_S) if age_ok.any() else 0.0
        y3 += a
        if a > 0 or v.max() >= 1e9:
            per.append({"slug": r["slug"], "kind": r["kind"], "years_c3": a, "max_tvl_musd_before_cut": float(v.max()) / 1e6})
    # C4 = the review's venue-years at TVL >= $10M (max per parent, hazard.csv:8) minus the C3 years
    vy10 = next(float(h["exposure_years"]) for h in csv.DictReader(open(VH / "hazard.csv", newline=""))
                if h["threshold"] == "10m" and h["line"] == "venue failure")
    y4 = vy10 - y3
    devents = []
    for e in csv.DictReader(open(VH / "events.csv", newline="")):
        if e["line"] == "venue" and float(e["loss_frac"] or 0) >= 0.20 and e["tvl_ge_10m"] == "True":
            t, v = read_tvl(e["slug"])
            ts = dt.datetime.fromisoformat(e["date"]).replace(tzinfo=dt.timezone.utc).timestamp()
            old = len(t) and ts - t.min() >= 2 * 365.25 * 86400
            big = float(e["tvl_before_usd"] or 0) >= 1e9
            devents.append({"date": e["date"], "venue": e["slug"], "class": "C3" if (old and big) else "C4",
                            "sev_event": float(e["loss_frac"]), "sev_final": float(e["final_frac"]),
                            "tvl_before_musd": float(e["tvl_before_usd"] or 0) / 1e6, "cause": e["cause"]})
    for c, yrs, label in (("C3", y3, "C3 DEX > 2 years and TVL >= $1B"), ("C4", y4, "C4 other DEXs (TVL >= $10M)")):
        es = [d for d in devents if d["class"] == c]
        rows.append(cls_row(label, len(es), yrs, [d["sev_event"] for d in es], [d["sev_final"] for d in es], vh,
                            "C3: every venue, pool or house slug of vault_hazard_20261222 (TVL rows < 2026-10-01); "
                            "C4: that review's 86.8 venue-years (hazard.csv:8) minus C3"))
    by = {r["class"][:3].strip(): r for r in rows}
    c1b, c4 = by["C1b"], by["C4"]
    cex_sev = sorted(c2_sev_f)        # no event in C1: the loss share given a failure comes from C2's final losses
    inputs = {
        "kraken": {"class": "C1 (estimated on C1b)", "events": c1b["events"], "venue_years": c1b["venue_years"],
                   "severities": cex_sev, "garwood90": c1b["garwood90"],
                   "why": "EU/US-regulated, customer service since 2013-09 (C1 from 2023-09); C1 alone has "
                          f"{by['C1']['venue_years']:.1f} venue-years, so its rate would be the prior's"},
        "hyperliquid": {"class": "C4 (formally C3 on age)", "events": c4["events"], "venue_years": c4["venue_years"],
                        "severities": c4["severities_final"], "garwood90": c4["garwood90"],
                        "why": "validator-signed bridge, validator vote settled JELLY, ADL; C3 has "
                               f"{by['C3']['venue_years']:.2f} venue-years and no data on HL's bridge TVL"},
        "dex_other": {"class": "C4", "events": c4["events"], "venue_years": c4["venue_years"],
                      "severities": c4["severities_final"], "garwood90": c4["garwood90"],
                      "why": "Lighter, Orderly, Extended: under two years or under $1B"}}
    with open(OUT / "classes.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["class", "venue_years", "events", "rate", "jeffreys_mean", "garwood90_lo", "garwood90_hi",
                    "mean_sev_event", "mean_sev_final", "note"])
        for r in rows:
            w.writerow([r["class"], f"{r['venue_years']:.3f}", r["events"], "" if r["rate"] is None else f"{r['rate']:.5f}",
                        f"{r['jeffreys_mean']:.5f}", f"{r['garwood90'][0]:.5f}", f"{r['garwood90'][1]:.5f}",
                        "" if r["mean_event"] is None else f"{r['mean_event']:.3f}",
                        "" if r["mean_final"] is None else f"{r['mean_final']:.3f}", r["note"]])
    js = {"generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "cut": "2026-10-01",
          "classes": rows, "cex_members": [{"venue": v, "since": str(s), "regulator": g} for v, s, g in CEX_MEMBERS],
          "cex_events": [dict(zip(("date", "venue", "class", "customer_loss", "sev_event", "sev_final", "source"), e))
                         for e in CEX_EVENTS],
          "cex_outside_top20": [dict(zip(("date", "venue", "sev_event", "sev_final", "source"), e)) for e in OUTSIDE_TOP20],
          "dex_events": devents, "dex_venues": per, "allocator_inputs": inputs,
          "v2_inputs": {"cex": [4, 4 / 0.015, [0.25]], "dex": [4, 86.81793327122467, [0.0, 0.0, 0.95, 1.0]]}}
    (OUT / "summary.json").write_text(json.dumps(js, indent=1, default=float) + "\n")
    for r in rows:
        print(f"{r['class']:<45} {r['venue_years']:8.2f} vy  {r['events']} ev  Jeffreys {r['jeffreys_mean']:.4f}  "
              f"G90 [{r['garwood90'][0]:.4f}, {r['garwood90'][1]:.4f}]  sev final {r['mean_final']}")
    print(json.dumps(devents, indent=0))


# ============================================================== C3 from DefiLlama (VENUEHAZ2, 2026-12-23) ==========
C3_DATA = ROOT / "data" / "venue_hazard_c3_20261223"
C3_OUT = ROOT / "docs" / "reviews" / "venue_hazard_c3_20261223"
META = ROOT / "data" / "vault_hazard_20261222" / "protocols_meta.json"   # static fields only (VAULTHAZARD, 2026-12-22)
LLAMA = "https://api.llama.fi"
UA = {"User-Agent": "Mozilla/5.0 (research; T lab VENUEHAZ2)", "Accept": "application/json"}
THROTTLE_S = 0.55                    # at most 2 requests a second (UNIT_RULES sec. 2)
MIN_TVL, MIN_AGE_Y = 1e9, 2.0
YEAR_S = 365.25 * 86400
# (api slug, label, family). Parents where DefiLlama has one (the venue as its depositors see it, one row per parent,
# as hazard.csv:8 counted 'max per parent'); family: perp = perp DEX and its house vault / pool, spot = spot AMM,
# lender, CDP or liquid staking, bridge = a bridge that holds deposits. The list is the public record of large venues
# [K]; hacked venues outside it are added by c3-fetch from the hack list (numerator completeness).
C3_NAMED = [
    ("hyperliquid", "Hyperliquid (all products; age)", "perp"), ("hyperliquid-bridge", "Hyperliquid bridge (USDC)", "perp"),
    ("hyperliquid-hlp", "Hyperliquid HLP", "perp"), ("dydx", "dYdX (v3 + v4)", "perp"), ("gmx", "GMX (v1 + v2)", "perp"),
    ("synthetix", "Synthetix", "perp"), ("jupiter-perpetual-exchange", "Jupiter perps (JLP)", "perp"),
    ("drift-trade", "Drift", "perp"), ("gains-network", "Gains", "perp"), ("mango-markets", "Mango", "perp"),
    ("aster-perps", "Aster perps", "perp"),
    ("uniswap", "Uniswap", "spot"), ("curve-finance", "Curve", "spot"), ("balancer", "Balancer", "spot"),
    ("aave", "Aave", "spot"), ("compound-finance", "Compound", "spot"), ("maker", "MakerDAO / Sky", "spot"),
    ("lido", "Lido", "spot"), ("pancakeswap", "PancakeSwap", "spot"), ("sushi", "SushiSwap", "spot"),
    ("justlend", "JustLend", "spot"), ("venus-finance", "Venus", "spot"), ("rocket-pool", "Rocket Pool", "spot"),
    ("spark", "Spark", "spot"), ("morpho", "Morpho", "spot"), ("kamino-finance", "Kamino", "spot"),
    ("raydium", "Raydium", "spot"), ("liquity", "Liquity", "spot"), ("benqi", "Benqi", "spot"), ("orca", "Orca", "spot"),
    ("aero-protocol", "Aerodrome", "spot"), ("jito", "Jito", "spot"), ("marinade-finance", "Marinade", "spot"),
    ("fluid", "Fluid", "spot"), ("euler", "Euler", "spot"), ("cream-finance", "Cream", "spot"),
    ("radiant", "Radiant", "spot"), ("abracadabra", "Abracadabra", "spot"), ("alpaca-finance", "Alpaca", "spot"),
    ("anchor", "Anchor (Terra)", "spot"), ("trader-joe", "Trader Joe / LFJ", "spot"), ("quickswap", "QuickSwap", "spot"),
    ("thorchain-dex", "THORChain", "spot"), ("osmosis-dex", "Osmosis", "spot"), ("bancor", "Bancor", "spot"),
    ("marginfi", "marginfi", "spot"), ("geist-finance", "Geist", "spot"), ("frax-finance", "Frax", "spot"),
    ("binance-staked-eth", "Binance staked ETH", "spot"), ("ether.fi-stake", "ether.fi stake", "spot"),
    ("meteora", "Meteora", "spot"), ("cetus", "Cetus", "spot"), ("sun", "SUN (SunSwap)", "spot"),
    ("spookyswap", "SpookySwap", "spot"), ("velodrome-v2", "Velodrome v2", "spot"), ("camelot", "Camelot", "spot"),
    ("kyberswap", "KyberSwap", "spot"), ("dodo", "DODO", "spot"), ("astroport-classic", "Astroport classic", "spot"),
    ("save-protocol", "Save (Solend)", "spot"),
    ("multichain", "Multichain", "bridge"), ("ronin-bridge", "Ronin bridge", "bridge"), ("portal", "Wormhole Portal", "bridge"),
    ("wbtc", "WBTC", "bridge"), ("polygon-bridge", "Polygon PoS bridge", "bridge"), ("arbitrum-bridge", "Arbitrum bridge", "bridge"),
    ("optimism-bridge", "Optimism bridge", "bridge"), ("base-bridge", "Base bridge", "bridge"),
    ("avalanche-core-bridge", "Avalanche bridge", "bridge"), ("stargate-finance", "Stargate", "bridge"),
    ("axelar-network", "Axelar", "bridge"), ("synapse", "Synapse", "bridge"), ("orbit-bridge", "Orbit bridge", "bridge"),
    ("nomad", "Nomad", "bridge"), ("across", "Across", "bridge"), ("hop-protocol", "Hop", "bridge"),
    ("terra-bridge", "Terra bridge", "bridge"), ("layerzero", "LayerZero", "bridge"),
]
FAMILY_OF_CATEGORY = {"Derivatives": "perp", "Synthetics": "perp", "Dexs": "spot", "Lending": "spot", "CDP": "spot",
                      "Liquid Staking": "spot", "Bridge": "bridge", "Canonical Bridge": "bridge",
                      "Cross Chain Bridge": "bridge"}
HACK_MIN_USD = 1e6                   # hacked venues at or above this amount get their TVL history checked


def c3_cut(series):
    """TVL points dated before 2026-10-01 from a DefiLlama 'tvl' list; returns (kept [(ts_s, usd)], dropped count).
    The API has no end-date parameter: the body is parsed in memory and nothing at or after the cut is kept."""
    kept, dropped = [], 0
    for pt in series or []:
        d = int(float(pt.get("date", 0)))
        if d >= CUT_S:
            dropped += 1
            continue
        kept.append((d, float(pt.get("totalLiquidityUSD") or 0.0)))
    kept.sort()
    return kept, dropped


def c3_entry(ts_s, tvl, min_tvl=MIN_TVL, min_age_y=MIN_AGE_Y, first_s=None):
    """First time (s) a venue holds >= min_tvl at least min_age_y years after its first point (first_s, default the
    first point of the series); None if never before the cut."""
    t, v = np.asarray(ts_s, float), np.asarray(tvl, float)
    if not len(t):
        return None
    t0 = float(t.min()) if first_s is None else float(first_s)
    ok = (v >= min_tvl) & (t >= t0 + min_age_y * YEAR_S) & (t < CUT_S)
    return float(t[ok].min()) if ok.any() else None


def c3_exposure(ts_s, tvl, entry_s, end_s=CUT_S, gap_days=7.0):
    """Venue-years in C3 from entry_s to the end of the history (last point + gap_days) or end_s, whichever is first:
    the class is absorbing (the brief: from the first qualifying day through 2026-09-30)."""
    if entry_s is None or not len(ts_s):
        return 0.0
    last = min(float(np.max(ts_s)) + gap_days * 86400.0, end_s)
    return max(0.0, (last - entry_s) / YEAR_S)


def c3_exposure_strict(vh, ts_s, tvl, first_s=None, min_tvl=MIN_TVL, min_age_y=MIN_AGE_Y):
    """Venue-years at or above min_tvl and at least min_age_y old (ALLOCATOR3's definition, pool_years)."""
    t, v = np.asarray(ts_s, float), np.asarray(tvl, float)
    if not len(t):
        return 0.0
    t0 = float(t.min()) if first_s is None else float(first_s)
    m = t >= t0 + min_age_y * YEAR_S
    return vh.pool_years(t[m], v[m], min_tvl, start_s=0, end_s=CUT_S) if m.any() else 0.0


def tvl_before(ts_s, tvl, at_s):
    """The last TVL point strictly before at_s (0 if none)."""
    t, v = np.asarray(ts_s, float), np.asarray(tvl, float)
    m = t < at_s
    return float(v[m][np.argmax(t[m])]) if m.any() else 0.0


def severity(amount, returned, tvl_usd, compensated=0.0):
    """Share of the hit system's deposits lost after returns and compensation, in [0, 1] (0 when tvl is 0)."""
    if not tvl_usd:
        return 0.0
    return float(min(1.0, max(0.0, (float(amount or 0) - float(returned or 0) - float(compensated or 0)) / tvl_usd)))


def _get(url, tries=4):
    delay = 2.0
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(delay)
                delay *= 2
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if i < tries - 1:
                time.sleep(delay)
                delay *= 2
                continue
            raise
    raise RuntimeError(url)


def _c3_log(entry):
    p = C3_DATA / "fetch_log.json"
    log = json.loads(p.read_text()) if p.exists() else []
    log.append(entry)
    p.write_text(json.dumps(log, indent=1) + "\n")


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def c3_fetch_hacks():
    p = C3_DATA / "hacks.json"
    if p.exists():
        return json.loads(p.read_text())
    raw = _get(f"{LLAMA}/hacks")
    rows = json.loads(raw)
    kept = [r for r in rows if int(r.get("date") or 0) < CUT_S]
    p.write_text(json.dumps(kept, indent=0) + "\n")
    _c3_log({"url": f"{LLAMA}/hacks", "fetched_utc": _now(), "sha256": hashlib.sha256(raw).hexdigest(),
             "bytes": len(raw), "kept": len(kept), "dropped": len(rows) - len(kept),
             "note": "rows dated on or after 2026-10-01 dropped in memory, never written"})
    return kept


def c3_fetch_protocol(slug):
    """One protocol's (or parent's) total TVL history cut before 2026-10-01, plus static facts. Resumable."""
    path = C3_DATA / "tvl" / f"{slug}.csv"
    if path.exists():
        return "cached"
    url = f"{LLAMA}/protocol/{slug}"
    try:
        raw = _get(url)
    except urllib.error.HTTPError as e:
        _c3_log({"url": url, "fetched_utc": _now(), "error": f"HTTP {e.code}"})
        return f"HTTP {e.code}"
    body = json.loads(raw)
    kept, dropped = c3_cut(body.get("tvl"))
    path.parent.mkdir(parents=True, exist_ok=True)
    hall = [[int(float(h[0])), str(h[1])] for h in (body.get("hallmarks") or [])
            if isinstance(h, (list, tuple)) and len(h) > 1 and str(h[0]).replace(".", "").isdigit() and float(h[0]) < CUT_S]
    info = {"slug": slug, "name": body.get("name"), "category": body.get("category"),
            "isParentProtocol": body.get("isParentProtocol"), "parentProtocol": body.get("parentProtocol"),
            "otherProtocols": body.get("otherProtocols"), "hallmarks": hall}
    (C3_DATA / "info").mkdir(parents=True, exist_ok=True)
    (C3_DATA / "info" / f"{slug}.json").write_text(json.dumps(info, indent=1) + "\n")
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["ts_s", "tvl_usd"])
        w.writerows(kept)
    tmp.replace(path)
    _c3_log({"url": url, "fetched_utc": _now(), "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
             "kept": len(kept), "dropped": dropped})
    return "fetched"


def c3_meta():
    meta = json.loads(META.read_text())
    by_id = {str(p["id"]): p for p in meta}
    return meta, by_id


def c3_hack_targets(hacks, by_id):
    """(api slug, family) for each hacked venue at or above HACK_MIN_USD: its parent when it has one."""
    out = {}
    for h in hacks:
        p = by_id.get(str(h.get("defillamaId") or ""))
        if not p or float(h.get("amount") or 0) < HACK_MIN_USD:
            continue
        par = p.get("parentProtocol")
        slug = par.split("#", 1)[1] if par else p["slug"]
        out.setdefault(slug, FAMILY_OF_CATEGORY.get(p.get("category"), "other"))
    return out


def cmd_c3_fetch(args):
    (C3_DATA / "tvl").mkdir(parents=True, exist_ok=True)
    hacks = c3_fetch_hacks()
    _, by_id = c3_meta()
    todo = [s for s, _, _ in C3_NAMED] + sorted(s for s in c3_hack_targets(hacks, by_id) if s not in {x[0] for x in C3_NAMED})
    t_end = time.time() + args.budget_s
    for s in todo:
        if time.time() > t_end:
            break
        status = c3_fetch_protocol(s)
        if status != "cached":
            time.sleep(THROTTLE_S)
    left = sum(1 for s in todo if not (C3_DATA / "tvl" / f"{s}.csv").exists())
    print(f"{len(todo)} slugs, {left} without a TVL file (errors are in fetch_log.json)")


def read_c3(slug, folder=None):
    """(ts_s, tvl) before 2026-10-01 from a cut CSV (streamed, stops at the first point on or after the cut)."""
    p = (folder or (C3_DATA / "tvl")) / f"{slug}.csv"
    t, v = [], []
    if not p.exists():
        return np.array(t, float), np.array(v, float)
    with open(p, newline="") as fh:
        rd = csv.reader(fh)
        next(rd)
        for row in rd:
            ts = int(float(row[0]))
            if ts >= CUT_S:
                break
            t.append(ts)
            v.append(float(row[1]))
    return np.array(t, float), np.array(v, float)


FAMILY_OF_CATEGORY["Liquid Restaking"] = "spot"
# parents the API refused (HTTP 400): the venue is measured on its main child
C3_FALLBACK = {"maker": "sky-lending", "venus-finance": "venus-core-pool", "kamino-finance": "kamino-lend",
               "marinade-finance": "marinade-liquid-staking", "trader-joe": "joe-dex", "kelp-dao": "kelp",
               "prisma": "prismalst", "thala-labs": "thalaswap"}
# hack rows without a DefiLlama id at a listed venue (matched by name)
C3_HACK_NAMES = {"MakerDAO": "sky-lending", "Venus Protocol": "venus-core-pool", "Balancer": "balancer",
                 "PancakeSwap": "pancakeswap"}
# Hyperliquid: one venue, the USDC in its bridge (all traders' collateral, HLP included), aged from the first point
# of any Hyperliquid product; its other rows are the same venue and are not counted again
HL_VENUE, HL_AGE_FROM, HL_SAME = "hyperliquid-bridge", "hyperliquid", ("hyperliquid", "hyperliquid-hlp")
# Reading of each counted C3 event (date, venue) -> (what was hit, final share lost or None = the DefiLlama net
# share, source). hit: deposits = the venue's depositors (traders' collateral, LPs, lenders); house = only an LP or
# house vault / insurance fund; users = users' wallets or approvals outside the venue's deposits (not counted);
# covered = paid back at once (not counted, as ALLOCATOR3).
_DL = "DefiLlama hack list net of returnedFunds (recoveries not in the list are not applied: conservative)"
C3_READING = {
    ("2021-09-29", "compound-finance"): ("treasury", 0.0, "Proposal 062 COMP distribution bug: protocol-owned COMP "
                                         "over-paid as rewards; suppliers' assets untouched [K]"),
    ("2022-08-09", "curve-finance"): ("users", 0.0, "front-end DNS hijack; returnedFunds = amount"),
    ("2023-07-30", "curve-finance"): ("deposits", None, "Vyper re-entrancy, LPs of four ETH pools; " + _DL),
    ("2023-08-27", "balancer"): ("deposits", None, "boosted-pool rate manipulation; " + _DL),
    ("2023-09-19", "balancer"): ("users", 0.0, "front-end compromise (users' approvals), not pool deposits"),
    ("2023-12-11", "venus-core-pool"): ("deposits", None, "oracle misconfiguration; who paid not read: " + _DL),
    ("2025-03-29", "venus-core-pool"): ("deposits", None, "donation attack, lenders' bad debt; " + _DL),
    ("2025-11-03", "balancer"): ("deposits", None, "v2 composable stable pools rounding; " + _DL),
    ("2025-11-21", "aero-protocol"): ("users", 0.0, "front-end DNS hijack"),
    ("2026-03-02", "curve-finance"): ("deposits", None, "LlamaLend donation attack; " + _DL),
    ("2026-03-06", "solv-protocol"): ("deposits", None, "SolvBTC infinite mint; " + _DL),
    ("2026-03-12", "aave"): ("covered", 0.0, "oracle misconfiguration; returnedFunds = amount"),
    ("2026-03-15", "venus-core-pool"): ("deposits", None, "donation attack; " + _DL),
    ("2026-04-01", "drift-trade"): ("deposits", 0.9501568134415587, "admin takeover by proxy-upgrade hijack, traders' "
                                    "collateral; final share docs/reviews/vault_hazard_20261222/events.csv:21 [P]"),
    ("2026-04-18", "kelp"): ("deposits", None, "rsETH cross-chain message spoofing; " + _DL),
    ("2026-05-31", "fluid"): ("deposits", None, "key compromise; who paid not read: " + _DL),
    ("2026-06-10", "raydium"): ("deposits", None, "AMM infinite mint; " + _DL),
    ("2026-08-30", "balancer"): ("deposits", None, "v1 rounding; " + _DL),
    ("2026-09-09", "balancer"): ("deposits", None, "v1 swap logic; " + _DL),
}
VENUE_ALIAS = {"drift": "drift-trade"}          # the perp venue, not Drift's parent (which adds its LST dSOL)
FAMILY_OVERRIDE = {"kelp": "spot"}              # liquid restaking: a liquid-staking token
FAIL_SEV = 0.20                                 # a 'failure' as in C4 (vault_hazard_20261222 venue line)
FAILURE_NAMES = set()                           # failures below 20% of the series' TVL by reading (none in the base run)
MULTICHAIN_LAUNCH = "2020-07-20"                # Anyswap mainnet [K]; robustness row only
# incidents that are not on the hack list but are C3 events of the class (house-only at Hyperliquid)
C3_INCIDENTS = [
    {"date": "2025-03-26", "venue": HL_VENUE, "hit": "house", "amount": 0.0, "returned": 0.0, "final": 0.0,
     "name": "Hyperliquid JELLY (validator vote delisted JELLY; HLP took the short; longs refunded by the Foundation)",
     "source": "docs/reviews/venue_hazard_20261223.md (JELLY, wiki page sha256 6a50e340...) [P]"},
]


def _venue_series(slug):
    t, v = read_c3(slug)
    if not len(t):
        t, v = read_c3(slug, TVL)              # VAULTHAZARD's cached derivatives (streamed, cut at 2026-10-01)
    return t, v


def c3_venues(meta, hacks):
    """{venue slug: {label, family, source}}: the named list, every VAULTHAZARD derivatives series (perp
    completeness) and every hacked venue at or above HACK_MIN_USD; children of a listed parent are dropped."""
    by_slug = {p["slug"]: p for p in meta}
    _, by_id = c3_meta()
    ven = {}
    for s, lab, fam in C3_NAMED:
        s2 = s if (C3_DATA / "tvl" / f"{s}.csv").exists() else C3_FALLBACK.get(s, s)
        ven[s2] = {"label": lab, "family": fam, "source": "named [K]"}
    for p in sorted(TVL.glob("*.csv")):
        ven.setdefault(p.stem, {"label": by_slug.get(p.stem, {}).get("name", p.stem), "family": "perp",
                                "source": "vault_hazard_20261222 derivatives"})
    for s, fam in c3_hack_targets(hacks, by_id).items():
        s2 = s if (C3_DATA / "tvl" / f"{s}.csv").exists() else C3_FALLBACK.get(s, s)
        s2 = VENUE_ALIAS.get(s2, s2)
        if any(p.get("category") == "CEX" for p in meta if p["slug"] == s2 or p.get("parentProtocol") == "parent#" + s2):
            continue                                     # exchanges are C1/C2 (the CEX part of this script)
        ven.setdefault(s2, {"label": by_slug.get(s2, {}).get("name", s2), "family": FAMILY_OVERRIDE.get(s2, fam),
                            "source": "hack list"})
    parents = {s for s in ven}
    for s in list(ven):
        par = (by_slug.get(s) or {}).get("parentProtocol")
        if par and par.split("#", 1)[1] in parents and s not in (HL_VENUE,):
            ven.pop(s)                                   # the parent row already holds it
    for s in HL_SAME:
        ven.pop(s, None)
    return ven


def _hack_venue(h, by_id, ven):
    p = by_id.get(str(h.get("defillamaId") or ""))
    if p is None:
        s = C3_HACK_NAMES.get(h.get("name"))
        return (s, s) if s in ven else (None, None)
    par = p.get("parentProtocol")
    cand = [par.split("#", 1)[1] if par else None, p["slug"]]
    cand = [VENUE_ALIAS.get(C3_FALLBACK.get(c, c), C3_FALLBACK.get(c, c)) for c in cand if c]
    if p["slug"] in HL_SAME or (par or "").endswith("#hyperliquid"):
        return HL_VENUE, p["slug"]
    for c in cand:
        if c in ven:
            return c, p["slug"]
    return None, None


def cmd_c3(_args):
    vh = _vh()
    C3_OUT.mkdir(parents=True, exist_ok=True)
    meta, by_id = c3_meta()
    hacks = json.loads((C3_DATA / "hacks.json").read_text())
    ven = c3_venues(meta, hacks)
    rows = {}
    for s, d in ven.items():
        t, v = _venue_series(s)
        if not len(t):
            continue
        first = float(t.min())
        if s == HL_VENUE:
            ta, _ = _venue_series(HL_AGE_FROM)
            first = float(min(first, ta.min())) if len(ta) else first
        e = c3_entry(t, v, first_s=first)
        rows[s] = {**d, "slug": s, "first": dt.datetime.fromtimestamp(first, dt.timezone.utc).date().isoformat(),
                   "max_tvl_musd": float(v.max()) / 1e6, "entry": None if e is None else
                   dt.datetime.fromtimestamp(e, dt.timezone.utc).date().isoformat(), "entry_s": e,
                   "end_s": min(float(t.max()) + 7 * 86400.0, CUT_S),
                   "years": c3_exposure(t, v, e), "years_strict": c3_exposure_strict(vh, t, v, first_s=first)}
    # ---- events: hack rows (and listed incidents) at a venue while it was in C3
    ev = []
    for h in hacks:
        s, child = _hack_venue(h, by_id, rows)
        if s is None or rows[s]["entry_s"] is None:
            continue
        ts = int(h["date"])
        r = rows[s]
        if not (r["entry_s"] <= ts < r["end_s"]):
            continue
        tv, vv = _venue_series(s)
        tc, vc = _venue_series(child) if child and child != s else (tv, vv)
        if not len(tc):
            tc, vc = tv, vv
        tvl_v, tvl_c = tvl_before(tv, vv, ts), tvl_before(tc, vc, ts)
        day = dt.datetime.fromtimestamp(ts, dt.timezone.utc).date().isoformat()
        hit, final, src = C3_READING.get((day, s), ("unread", None, ""))
        net = severity(h.get("amount"), h.get("returnedFunds"), tvl_c)
        ev.append({"date": day, "venue": s, "family": r["family"], "name": h.get("name"), "child": child,
                   "amount_musd": float(h.get("amount") or 0) / 1e6, "returned_musd": float(h.get("returnedFunds") or 0) / 1e6,
                   "tvl_hit_musd": tvl_c / 1e6, "tvl_venue_musd": tvl_v / 1e6, "strict_in_c3": tvl_v >= MIN_TVL,
                   "sev_event": net, "sev_final": net if final is None else final, "hit": hit,
                   "classification": h.get("classification"), "technique": h.get("technique"),
                   "bridge_hack": h.get("bridgeHack"), "source": src or "DefiLlama hack list (api.llama.fi/hacks)"})
    for inc in C3_INCIDENTS:
        r = rows.get(inc["venue"])
        ts = dt.datetime.fromisoformat(inc["date"]).replace(tzinfo=dt.timezone.utc).timestamp()
        if r and r["entry_s"] is not None and r["entry_s"] <= ts < r["end_s"]:
            tv, vv = _venue_series(inc["venue"])
            ev.append({"date": inc["date"], "venue": inc["venue"], "family": r["family"], "name": inc["name"],
                       "child": inc["venue"], "amount_musd": 0.0, "returned_musd": 0.0,
                       "tvl_hit_musd": tvl_before(tv, vv, ts) / 1e6, "tvl_venue_musd": tvl_before(tv, vv, ts) / 1e6,
                       "strict_in_c3": tvl_before(tv, vv, ts) >= MIN_TVL, "sev_event": 0.0, "sev_final": inc["final"],
                       "hit": inc["hit"], "classification": "incident", "technique": "", "bridge_hack": False,
                       "source": inc["source"]})
    ev.sort(key=lambda e: (e["date"], e["venue"]))
    for e in ev:                                         # a failed venue leaves the risk set at its failure
        if e["hit"] == "deposits" and e["sev_event"] >= FAIL_SEV:
            r = rows[e["venue"]]
            fts = dt.datetime.fromisoformat(e["date"]).replace(tzinfo=dt.timezone.utc).timestamp()
            if fts < r["end_s"]:
                r["end_s"] = fts
                r["years"] = max(0.0, (fts - r["entry_s"]) / YEAR_S)
    # ---- classes
    cls = []
    for fam in ("perp", "spot", "bridge", "perp+bridge", "perp+spot", "perp+spot+bridge"):
        fams = fam.split("+")
        for strict in (False, True):
            yrs = sum(r["years_strict" if strict else "years"] for r in rows.values() if r["family"] in fams)
            for scope, hits in (("deposits", ("deposits",)), ("deposits+house", ("deposits", "house"))):
                es = [e for e in ev if e["family"] in fams and e["hit"] in hits and (e["strict_in_c3"] or not strict)]
                k = len(es)
                lo, hi = vh.garwood(k, yrs) if yrs > 0 else (0.0, float("inf"))
                big = [e for e in es if e["sev_event"] >= FAIL_SEV or e["name"] in FAILURE_NAMES]
                cls.append({"family": fam, "definition": "strict" if strict else "absorbing", "events_hit": scope,
                            "failures_ge_20pct": len(big), "failure_list": [f"{e['date']} {e['venue']}" for e in big],
                            "venue_years": yrs, "venues": sum(1 for r in rows.values() if r["family"] in fams and
                                                              r["years_strict" if strict else "years"] > 0),
                            "events": k, "rate": k / yrs if yrs else None, "jeffreys_mean": (k + 0.5) / yrs if yrs else None,
                            "garwood90": [lo, hi], "severities_final": [e["sev_final"] for e in es],
                            "mean_sev_final": float(np.mean([e["sev_final"] for e in es])) if es else None,
                            "event_list": [f"{e['date']} {e['venue']}" for e in es]})
    # ---- robustness: Multichain aged from Anyswap's launch (DefiLlama's history starts 2021-09-25)
    t, v = _venue_series("multichain")
    launch = dt.datetime.fromisoformat(MULTICHAIN_LAUNCH).replace(tzinfo=dt.timezone.utc).timestamp()
    e_m = c3_entry(t, v, first_s=launch)
    f_m = dt.datetime(2023, 7, 7, tzinfo=dt.timezone.utc).timestamp()
    pb = next(c for c in cls if c["family"] == "perp+bridge" and c["definition"] == "absorbing" and c["events_hit"] == "deposits")
    robust = {"multichain_entry": None if e_m is None else dt.datetime.fromtimestamp(e_m, dt.timezone.utc).date().isoformat(),
              "multichain_years_to_failure": 0.0 if e_m is None else (f_m - e_m) / YEAR_S,
              "multichain_tvl_before_musd": tvl_before(t, v, f_m) / 1e6,
              "events": pb["failures_ge_20pct"] + (1 if e_m is not None and e_m < f_m else 0),
              "venue_years": pb["venue_years"] - rows.get("multichain", {}).get("years", 0.0) +
              (0.0 if e_m is None else (f_m - e_m) / YEAR_S),
              "source": "Anyswap mainnet 2020-07 [K]; 2023-07-07 MPC drain ($126M, hack list, Validator Key "
                        "Compromised) and the end of operations 2023-07-14 [K]: final share for the drained routes "
                        "taken as 1.0 [K]; the hack list's amount / TVL is 9.6%"}
    # ---- outputs
    keys = ("slug", "label", "family", "source", "first", "max_tvl_musd", "entry", "years", "years_strict")
    with open(C3_OUT / "venues.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(keys)
        for r in sorted(rows.values(), key=lambda r: (r["family"], -r["years"], r["slug"])):
            if r["max_tvl_musd"] >= MIN_TVL / 1e6:
                w.writerow([f"{r[k]:.4f}" if isinstance(r[k], float) else ("" if r[k] is None else r[k]) for k in keys])
    ek = ("date", "venue", "family", "name", "child", "amount_musd", "returned_musd", "tvl_hit_musd", "tvl_venue_musd",
          "strict_in_c3", "sev_event", "sev_final", "hit", "classification", "technique", "bridge_hack", "source")
    with open(C3_OUT / "events.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(ek)
        for e in ev:
            w.writerow([f"{e[k]:.4f}" if isinstance(e[k], float) else e[k] for k in ek])
    with open(C3_OUT / "classes.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["family", "definition", "events_hit", "venues", "venue_years", "events", "failures_ge_20pct", "rate",
                    "jeffreys_mean",
                    "garwood90_lo", "garwood90_hi", "mean_sev_final", "events_listed"])
        for c in cls:
            w.writerow([c["family"], c["definition"], c["events_hit"], c["venues"], f"{c['venue_years']:.3f}", c["events"],
                        c["failures_ge_20pct"],
                        "" if c["rate"] is None else f"{c['rate']:.5f}", f"{c['jeffreys_mean']:.5f}",
                        f"{c['garwood90'][0]:.5f}", f"{c['garwood90'][1]:.5f}",
                        "" if c["mean_sev_final"] is None else f"{c['mean_sev_final']:.3f}", "; ".join(c["event_list"])])
    hl = rows.get(HL_VENUE, {})
    js = {"generated_utc": _now(), "cut": "2026-10-01", "min_tvl_usd": MIN_TVL, "min_age_years": MIN_AGE_Y,
          "venues_checked": len(rows), "venues_c3": sum(1 for r in rows.values() if r["years"] > 0),
          "hyperliquid": {k: hl.get(k) for k in ("first", "max_tvl_musd", "entry", "years", "years_strict")},
          "classes": cls, "events": ev, "robust_multichain": robust,
          "allocator_inputs": c3_allocator_inputs(cls, vh, robust)}
    (C3_OUT / "summary.json").write_text(json.dumps(js, indent=1, default=float) + "\n")
    for c in cls:
        print(f"{c['family']:<10} {c['definition']:<9} {c['events_hit']:<15} {c['venues']:3d} venues "
              f"{c['venue_years']:7.2f} vy {c['events']} ev ({c['failures_ge_20pct']} >=20%)  Jeffreys {c['jeffreys_mean']:.4f}  "
              f"G90 [{c['garwood90'][0]:.4f}, {c['garwood90'][1]:.4f}]  sev {c['mean_sev_final']}")
    print("HL", js["hyperliquid"])
    print("robust", robust)
    print(json.dumps(js["allocator_inputs"], indent=0, default=float))
    for e in ev:
        print(e["date"], e["venue"], e["family"], e["name"], f"{e['amount_musd']:.1f}M", f"ret {e['returned_musd']:.1f}",
              f"hit-tvl {e['tvl_hit_musd']:.0f}M venue {e['tvl_venue_musd']:.0f}M", f"sev {e['sev_event']:.4f}",
              e["hit"], e["strict_in_c3"], e["technique"])


def c3_allocator_inputs(cls, vh, robust):
    """Hyperliquid's carry-leg input (docs/reviews/venue_hazard_c3_20261223.md). Rate: failures (depositors' funds, at
    least 20% at the event, as C4) of the C3 families that share Hyperliquid's failure modes, perp DEXs (oracle,
    liquidations, admin keys) and bridges (validator signatures), on the brief's absorbing definition. Severity: the
    final shares of every DEX venue failure since 2021 (vault_hazard_20261222, the C3 one included), since C3 holds one.
    'hyperliquid_c3_all' pools every C3 family (the optimistic sensitivity row); 'robust' adds Multichain dated from
    its launch."""
    def pick(fam):
        return next(c for c in cls if c["family"] == fam and c["definition"] == "absorbing" and c["events_hit"] == "deposits")
    dex_sev = sorted(e["sev_final"] for e in json.loads((OUT / "summary.json").read_text())["dex_events"])
    out = {}
    for key, fam in (("hyperliquid", "perp+bridge"), ("hyperliquid_c3_all", "perp+spot+bridge"),
                     ("hyperliquid_c3_perp", "perp")):
        c = pick(fam)
        k = c["failures_ge_20pct"]
        out[key] = {"class": f"C3 {fam}, failures >= 20% at the event (absorbing)", "events": k,
                    "venue_years": c["venue_years"], "severities": dex_sev,
                    "garwood90": list(vh.garwood(k, c["venue_years"])), "failures": c["failure_list"]}
    out["hyperliquid_multichain_launch"] = {"class": "C3 perp+bridge with Multichain aged from its launch [K]",
                                            "events": robust["events"], "venue_years": robust["venue_years"],
                                            "severities": dex_sev,
                                            "garwood90": list(vh.garwood(robust["events"], robust["venue_years"]))}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    f = sub.add_parser("c3-fetch")
    f.add_argument("--budget-s", type=float, default=840.0)
    sub.add_parser("c3")
    a = ap.parse_args()
    if a.cmd == "c3-fetch":
        cmd_c3_fetch(a)
    elif a.cmd == "c3":
        cmd_c3(a)
    else:
        main()
