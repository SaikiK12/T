"""R556 pendle_hazard_v1: the durable-failure rate per coin-year of the tokens Pendle's Ethereum stablecoin PTs pay in.

A Gate 0 measurement (experiments/pendle_hazard_v1/PREREG.md once frozen). No money verdict.

usage (from the repo root): python scripts/run_pendle_hazard.py probe | run [--lane DIR]
  probe   before the freeze: fetch DefiLlama's keyless coins API daily chart for every population token into
          results/probe/ and print only structure and counts, never a price or a date.
  run     once, after the freeze: the failure rule of R550 (imported from scripts/run_stable_failure.py, L106) on
          each token's price series, against two references (its own running peak, and $1).
"""
import csv
import hashlib
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_stable_failure as r550  # noqa: E402  (the failure rule, intervals and h*, reused by import)

LANE = ROOT / "experiments" / "pendle_hazard_v1"
R550_BOOK, R550_ALL = 0.0269, 0.126   # experiments/stable_failure_v1/FINDINGS.md section 3 (main readings)
UNIVERSE_SHA = "d5ad4111e32a656f9d960aa5cea9818150dee95999609ffebe1e02c1d83b557f"   # R551's universe.csv
CHART = "https://coins.llama.fi/chart/ethereum:{addr}?start={start}&span=500&period=1d&searchWidth=600"
PROBE_START = date(2022, 11, 1)
CHUNKS = 3                      # 3 x 500 days: 2022-11-01 to about 2026-12-10, covering END
END = r550.END                  # 2026-12-01, not counted
THR = r550.FAIL_PX              # 0.90
MED_DAYS = 7                    # the peak reference: running max of the trailing 7-day median of quotes
SCALE_LO, SCALE_HI = 0.5, 2.0   # par reading only: a first quote outside this is not dollar-scaled (L103 anchor)
EVM = re.compile(r"0x[0-9a-f]{40}")
# The four issuers whose positions lost money in R551 (experiments/pendle_pt_fix_v1/FINDINGS.md, priced losses)
LOSERS = {"0x5c5b196abe0d54485975d1ec29617d42d9198326": "sdeUSD (Elixir)",
          "0x15700b564ca08d9439c58ca5053166e8317aa138": "deUSD (Elixir)",
          "0x19ebd191f7a24ece672ba13a302212b5ef7f35cb": "yUSD (YieldFi)",
          "0x2e3c5e514eef46727de1fe44618027a9b70d92fc": "vyUSD (YieldFi)",
          "0xe868084cf08f3c3db11f4b73a95473762d9463f7": "YU (Yala)",
          "0xe2fc85bfb48c4cf147921fbe110cf92ef9f26f94": "xUSD (Stream)"}
POPS = {"E": "yield_token", "A": "asset_addr"}   # E: the token the SY holds and pays out; A: the SY's accounting asset


def day_of(ts):
    """A chart timestamp (near 00:00 UTC, 23:5x or 00:0x) to its nearest UTC day."""
    return datetime.fromtimestamp(int(ts) + 43200, timezone.utc).date()


def population(universe_rows, role):
    """{address: {symbol, issuer, listed (first market's creation day), last_expiry, n_markets}} for one role."""
    out = {}
    for r in universe_rows:
        a = r[role].lower()
        if not EVM.fullmatch(a):
            raise SystemExit(f"address not 0x + 40 hex in {role}: {a!r}")
        c = date.fromisoformat(r["created_utc"][:10])
        x = date.fromisoformat(r["expiry_utc"][:10])
        sym = r["yield_symbol"] if role == "yield_token" else (r["asset"] if r["asset_addr"].lower() == r["yield_token"].lower() else "")
        t = out.setdefault(a, {"symbol": sym, "issuers": Counter(), "listed": c, "last_expiry": x, "n_markets": 0})
        t["issuers"][r["issuer"]] += 1
        t["listed"], t["last_expiry"] = min(t["listed"], c), max(t["last_expiry"], x)
        t["n_markets"] += 1
        t["symbol"] = t["symbol"] or sym
    for t in out.values():
        t["issuer"] = sorted(t["issuers"].items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        del t["issuers"]
    return out


def parse_chart(bodies):
    """{day: price} from the chunk bodies of one token; later points override earlier ones on the same day. A price
    that is not a finite positive number is not a quote."""
    px, meta = {}, {}
    for b in bodies:
        for k, v in ((b or {}).get("coins") or {}).items():
            meta = {"symbol": v.get("symbol"), "decimals": v.get("decimals"), "confidence": v.get("confidence")}
            for p in v.get("prices") or []:
                x = p.get("price")
                if isinstance(x, (int, float)) and math.isfinite(x) and x > 0:
                    px[day_of(p["timestamp"])] = float(x)
    return px, meta


def peak_normalise(px, start):
    """Each quote divided by the running max, from `start`, of the trailing 7-calendar-day median of quotes (quotes
    before start enter the medians, not the max). Causal: day d uses quotes up to d only."""
    days = sorted(px)
    out, peak, lo = {}, None, 0
    for i, d in enumerate(days):
        while days[lo] < d - timedelta(days=MED_DAYS - 1):
            lo += 1
        med = statistics.median(px[s] for s in days[lo:i + 1])
        if d < start:
            continue
        peak = med if peak is None else max(peak, med)
        out[d] = px[d] / peak
    return out


def token_record(addr, tok, px, ref, end=END):
    """R550's coin_record on one token: entry is the listing day (passed as a one-row supply), the price is either
    normalised by the peak reference or raw against $1 ('par')."""
    coin = {"id": addr, "symbol": tok["symbol"], "gecko_id": addr}
    start = tok["listed"]
    series = peak_normalise(px, start) if ref == "peak" else px
    rec = r550.coin_record(coin, {start: r550.ENTRY_USD}, series, r550.ENTRY_USD, THR, end=end)
    rec["issuer"], rec["n_markets"], rec["last_expiry"] = tok["issuer"], tok["n_markets"], tok["last_expiry"]
    rec["priced"] = int(bool(px))
    return rec


def first_quote_scale(px, start):
    q = [px[d] for d in sorted(px) if d >= start]
    return q[0] if q else None


def estimate(recs):
    e = r550.estimate(recs)
    for reading in ("main", "carry"):
        e[reading]["issuer_boot95"] = r550.cluster_boot(recs, key="issuer", reading=reading)
        e[reading]["n_failing_coins"] = sum(1 for r in recs if r["measured"] and r[f"fail_{reading}"])
    return e


def place(x, band):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return "below" if x < band[0] else ("above" if x > band[1] else "inside")


def compute(universe_rows, prices):
    """prices: {address: ({day: price}, meta)}. Returns token rows and the summary."""
    s = {"cells": {}, "coverage": {}, "losers": {}}
    band = [min(r550.h_table(r550.BAR).values()), max(r550.h_table(r550.BAR).values())]
    rows_out = []
    for pop, role in POPS.items():
        toks = population(universe_rows, role)
        cov = {"listed": len(toks), "priced": 0, "judged_peak": 0, "unjudged": [], "not_dollar_scaled": []}
        recs = {"peak": [], "par": [], "live": []}
        for a in sorted(toks):
            t = toks[a]
            px, meta = prices.get(a, ({}, {}))
            t["symbol"] = t["symbol"] or (meta.get("symbol") or a[:10])
            cov["priced"] += int(bool(px))
            rp = token_record(a, t, px, "peak")
            recs["peak"].append(rp)
            live_end = min(END, t["last_expiry"] + timedelta(days=1))
            recs["live"].append(token_record(a, t, px, "peak", end=live_end))
            sc = first_quote_scale(px, t["listed"])
            if sc is not None and not (SCALE_LO <= sc <= SCALE_HI):
                cov["not_dollar_scaled"].append(f"{t['symbol']}:{a}")
            else:
                recs["par"].append(token_record(a, t, px, "par"))
            if rp["measured"]:
                cov["judged_peak"] += 1
            else:
                nq = sum(1 for d in px if t["listed"] <= d < END)
                why = "no price" if not px else ("no quote in window" if nq == 0 else ("one quote" if nq == 1 else "constant"))
                cov["unjudged"].append(f"{t['symbol']}:{a}:{why}")
                cov.setdefault("unjudged_by_reason", Counter())[why] += 1
            rows_out.append({"population": pop, "address": a, "symbol": t["symbol"], "issuer": t["issuer"],
                             "n_markets": t["n_markets"], "listed": t["listed"], "last_expiry": t["last_expiry"],
                             "priced": int(bool(px)), "llama_symbol": meta.get("symbol", ""),
                             "confidence": meta.get("confidence", ""), "first_quote_scale": sc,
                             **{f"peak_{k}": rp[k] for k in ("measured", "first_quote", "last_quote", "years_main",
                                                             "years_carry", "fail_main", "fail_day_main", "fail_carry",
                                                             "fail_day_carry", "censor", "unquoted_years")}})
            if a in LOSERS:
                s["losers"].setdefault(LOSERS[a], {})[pop] = {"priced": int(bool(px)), "measured": rp["measured"],
                                                              "fail_main": rp["fail_main"], "fail_day_main": str(rp["fail_day_main"]),
                                                              "fail_carry": rp["fail_carry"], "fail_day_carry": str(rp["fail_day_carry"]),
                                                              "censor": rp["censor"]}
        for ref in ("peak", "par", "live"):
            entered = [r for r in recs[ref] if r["entry"]]
            e = estimate(entered)
            for reading in ("main", "carry"):
                e[reading]["word"] = place(e[reading]["rate"], band)
            s["cells"][f"{pop}_{ref}"] = {"n": len(entered), **e,
                                          "failed_main": sorted(f"{r['symbol']}:{r['fail_day_main']}" for r in entered if r["measured"] and r["fail_main"]),
                                          "failed_carry": sorted(f"{r['symbol']}:{r['fail_day_carry']}" for r in entered if r["measured"] and r["fail_carry"])}
            if ref == "peak":
                s.setdefault("by_year", {})[pop] = r550.by_year(entered)
        s["coverage"][pop] = cov
    for loser, v in s["losers"].items():
        for pop in POPS:
            v.setdefault(pop, "not in this population")
    s["h_star_band"], s["h_star_bar"], s["h_star_cash"] = band, r550.h_table(r550.BAR), r550.h_table(r550.CASH)
    prim = s["cells"]["E_peak"]["main"]["rate"]
    s["primary"] = {"cell": "E_peak main", "rate": prim, "above_r550_book_2.69pct": (prim > R550_BOOK) if prim == prim else None,
                    "vs_r550_all_12.6pct": (("below" if prim < R550_ALL else "above") if prim == prim else None),
                    "translation_bp_day": {f"L{l}": (prim * l / 365 * 1e4 if prim == prim else None) for l in (0.5, 0.75, 0.97)}}
    return rows_out, s


def probe_digest(probe_dir):
    return r550.probe_digest(probe_dir)


def load_universe(lane):
    p = lane / "universe.csv"
    if hashlib.sha256(p.read_bytes()).hexdigest() != UNIVERSE_SHA:
        raise SystemExit("universe.csv is not R551's (sha256 differs)")
    return list(csv.DictReader(open(p)))


def load_prices(probe, addrs):
    out = {}
    for a in addrs:
        files = sorted(probe.glob(f"{a}_*.json"))
        if len(files) != CHUNKS:
            raise SystemExit(f"{a}: {len(files)} chunk files, {CHUNKS} expected (probe incomplete)")
        out[a] = parse_chart([json.loads(f.read_text()) for f in files])
    return out


def run(lane=LANE):
    from lab.prereg import verify
    prereg = lane / "PREREG.md"
    if not prereg.exists():
        raise SystemExit("R556 is not frozen: PREREG.md does not exist")
    verify(prereg)
    from run_pendle_pt import check_hashes
    pairs = check_hashes(prereg)
    hashed = {(ROOT / p).resolve() for p, _ in pairs}
    need = [ROOT / "scripts" / "run_pendle_hazard.py", ROOT / "scripts" / "run_stable_failure.py"]
    missing = [str(x) for x in need if x.resolve() not in hashed]
    if missing:
        raise SystemExit(f"the PREREG's Inputs table does not hash {missing}")
    probe = lane / "results" / "probe"
    m = re.search(r"Probe sha256: `([0-9a-f]{64})`", prereg.read_text(encoding="utf-8"))
    if not m or probe_digest(probe) != m.group(1):
        raise SystemExit("the probe differs from the one hashed at the freeze (or the PREREG names none)")
    uni = load_universe(lane)
    addrs = sorted({r[c].lower() for r in uni for c in POPS.values()})
    rows_out, s = compute(uni, load_prices(probe, addrs))
    return write(lane, rows_out, s)


def write(lane, rows_out, s):
    res = lane / "results"
    res.mkdir(parents=True, exist_ok=True)
    with open(res / "tokens.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows_out)
    with open(res / "by_year.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["population", "year", "coin_years", "failures_main", "rate_main", "failed"],
                           lineterminator="\n")
        w.writeheader()
        for pop, rows in s["by_year"].items():
            for r in rows:
                w.writerow({"population": pop, **r})
    (res / "summary.json").write_text(json.dumps(r550.clean(s), indent=1, default=str, allow_nan=False))
    print(json.dumps({"primary": r550.clean(s["primary"])}, default=str))
    return s


def probe(lane=LANE, get=None):
    """Fetch every chart chunk into results/probe/ and print only counts and structure."""
    from run_pendle_pt import get_json
    get = get or get_json
    uni = load_universe(lane)
    addrs = sorted({r[c].lower() for r in uni for c in POPS.values()})
    out = lane / "results" / "probe"
    out.mkdir(parents=True, exist_ok=True)
    failed, nonempty = [], 0
    for i, a in enumerate(addrs):
        got = 0
        for k in range(CHUNKS):
            st_day = PROBE_START + timedelta(days=500 * k)
            f = out / f"{a}_{k}.json"
            if not f.exists():
                ts = int(datetime(st_day.year, st_day.month, st_day.day, tzinfo=timezone.utc).timestamp())
                st, b = get(CHART.format(addr=a, start=ts))
                if st != 200:
                    failed.append((a, k, st))
                    continue
                f.write_text(json.dumps(b, sort_keys=True))
            got += bool((json.loads(f.read_text()).get("coins") or {}))
        nonempty += got > 0
        if i % 25 == 0:
            print(f"{i}/{len(addrs)} tokens", flush=True)
    print(f"{len(addrs)} tokens; {nonempty} with any price; {len(failed)} failed requests {failed[:10]}")
    print(f"probe sha256 {probe_digest(out)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    lane = LANE
    if "--lane" in a:
        i = a.index("--lane")
        lane = Path(a[i + 1]).resolve()
        a = a[:i] + a[i + 2:]
    if a == ["probe"]:
        probe(lane)
    elif a == ["run"]:
        run(lane)
    else:
        print(__doc__)
