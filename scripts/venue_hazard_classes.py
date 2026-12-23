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

    python scripts/venue_hazard_classes.py      # -> docs/reviews/venue_hazard_20261223/{classes.csv,summary.json}
"""
from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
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


if __name__ == "__main__":
    main()
