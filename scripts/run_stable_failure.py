"""R550 stable_failure_v1: the loss rate of dollar stablecoins per coin-year, from DefiLlama's free stablecoin API.

A Gate 0 measurement (experiments/stable_failure_v1/PREREG.md once frozen; DRAFT.md before). No verdict.

usage (from the repo root): python scripts/run_stable_failure.py probe | run
  probe   before the freeze: fetch the three endpoints into results/probe/ and print only their structure (keys,
          types, lengths), never a value. The probe's responses become the run's frozen data (hashed at the freeze).
  run     once, after the freeze: compute from the probed responses; writes results/coins.csv, by_year.csv and
          summary.json.
"""
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))      # so the command runs from a shell without PYTHONPATH (L102)
LANE = ROOT / "experiments" / "stable_failure_v1"
BASE = "https://stablecoins.llama.fi"
LIST, COIN, PRICES = BASE + "/stablecoins", BASE + "/stablecoin/{id}", BASE + "/stablecoinprices"

# The rule (frozen with the PREREG)
ENTRY_USD, FAIL_PX, FAIL_DAYS, CARRY_DAYS = 10e6, 0.90, 7, 7
END = date(2026, 12, 1)
STALE_DAYS = 30
B_BOOT, SEED = 10_000, 550
SENS = {"entry_1m": {"entry": 1e6}, "threshold_095": {"px": 0.95}}
KNOWN = ["xusd", "deusd", "sdeusd", "usd0", "usr", "usdx", "ust", "ustc", "usdn"]   # symbols, case-folded
BAR, CASH = 1.52, 1.13
Y_RANGE, L_RANGE = (2.2, 2.8, 3.5), (0.5, 0.75, 0.97)


def h_star(y, l, bar=BAR):
    """Break-even failure rate per issuer-year for a PT book promising y bp/day, losing l of face (s = 1)."""
    return 365.0 * (y - bar) / (1e4 * l)


# ---------------------------------------------------------------- parsing (structure checked by the probe)
def _day(t):
    if isinstance(t, (int, float)) or (isinstance(t, str) and t.isdigit()):
        return datetime.fromtimestamp(int(t), timezone.utc).date()
    return date.fromisoformat(str(t)[:10])


def parse_list(body):
    """[{id, symbol, name, gecko_id, peg, mech}] from /stablecoins."""
    assets = body["peggedAssets"] if isinstance(body, dict) else body
    return [{"id": str(a.get("id")), "symbol": str(a.get("symbol") or ""), "name": str(a.get("name") or ""),
             "gecko_id": a.get("gecko_id") or "", "peg": a.get("pegType") or "", "mech": a.get("pegMechanism") or ""}
            for a in assets]


def parse_supply(body, peg="peggedUSD"):
    """{day: USD supply} from /stablecoin/{id}: the first list of dated rows that carries circulating[peg]."""
    rows = None
    for key in ("tokens", "totalCirculating", "history"):
        if isinstance(body, dict) and isinstance(body.get(key), list):
            rows = body[key]
            break
    out = {}
    for r in rows or []:
        c = r.get("circulating") or r.get("totalCirculating") or {}
        v = c.get(peg) if isinstance(c, dict) else c
        if v is not None:
            out[_day(r["date"])] = float(v)
    return out


def parse_prices(body):
    """{gecko_id: {day: price}} from /stablecoinprices ([{date, prices: {gecko_id: price}}])."""
    out = defaultdict(dict)
    for r in body:
        d = _day(r["date"])
        for k, v in (r.get("prices") or {}).items():
            if v is not None:
                out[k][d] = float(v)
    return out


# ---------------------------------------------------------------- one coin
def constant(px):
    return len(px) > 1 and len(set(px.values())) == 1


def coin_record(coin, supply, px, entry=ENTRY_USD, thr=FAIL_PX, end=END):
    """Exposure, failure and censoring of one coin under both readings. px is {day: price} or {}."""
    rec = {"id": coin["id"], "symbol": coin["symbol"], "gecko_id": coin["gecko_id"], "entry": "", "exit": "",
           "years": 0.0, "fail_main": 0, "fail_carry": 0, "fail_day_main": "", "fail_day_carry": "",
           "censor": "", "measured": int(bool(px) and not constant(px)), "last_quote": ""}
    start = next((d for d in sorted(supply) if supply[d] >= entry and d < end), None)
    if start is None:
        return rec
    rec["entry"] = start
    if not rec["measured"]:
        rec.update(exit=end, years=(end - start).days / 365.0, censor="unmeasured")
        return rec
    days = [d for d in sorted(px) if start <= d < end]
    last = max(days) if days else None
    rec["last_quote"] = last or ""
    for reading in ("main", "carry"):
        run, run_start, prev = 0, None, None
        d = start
        while d < end:
            p = px.get(d)
            if p is None and reading == "carry" and prev is not None and prev[1] <= CARRY_DAYS:
                p, prev = prev[0], (prev[0], prev[1] + 1)
            elif p is not None:
                prev = (p, 1)
            if p is not None and p < thr:
                run, run_start = run + 1, run_start or d
                if run >= FAIL_DAYS:
                    rec[f"fail_{reading}"], rec[f"fail_day_{reading}"] = 1, run_start
                    break
            else:
                run, run_start = 0, None
            d += timedelta(days=1)
    stop = rec["fail_day_main"] or end
    if not rec["fail_main"] and last is not None and (end - last).days > STALE_DAYS:
        if px[last] < thr:   # a quote stop below the threshold is a failure
            rec.update(fail_main=1, fail_day_main=last)
            rec.update(fail_carry=1, fail_day_carry=rec["fail_day_carry"] or last)
        else:
            rec["censor"] = "quote stop at or above the threshold"
        stop = last
    rec["exit"] = stop
    rec["years"] = max(0, (stop - start).days) / 365.0
    return rec


# ---------------------------------------------------------------- statistics
def poisson_exact(k, t, a=0.05):
    """Exact (Garwood) interval for a rate of k events over t coin-years: an exposure, not k successes in n trials."""
    from scipy.stats import chi2
    if not t:
        return None
    lo = 0.0 if k == 0 else chi2.ppf(a / 2, 2 * k) / 2 / t
    hi = chi2.ppf(1 - a / 2, 2 * k + 2) / 2 / t
    return float(lo), float(hi)


def rate(recs, reading="main"):
    yrs = sum(r["years"] for r in recs if r["measured"])
    k = sum(r[f"fail_{reading}"] for r in recs if r["measured"])
    return k, yrs, (k / yrs if yrs else float("nan"))


def cluster_boot(recs, key="issuer", reading="main", b=B_BOOT, seed=SEED):
    import numpy as np
    g = defaultdict(lambda: [0.0, 0])
    for r in recs:
        if r["measured"]:
            g[r[key]][0] += r["years"]
            g[r[key]][1] += r[f"fail_{reading}"]
    if not g:
        return None
    a = np.array(list(g.values()))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), (b, len(a)))
    yrs, k = a[idx, 0].sum(axis=1), a[idx, 1].sum(axis=1)
    draws = k / np.where(yrs > 0, yrs, np.nan)
    return float(np.nanquantile(draws, 0.025)), float(np.nanquantile(draws, 0.975))


def estimate(recs):
    out = {}
    for reading in ("main", "carry"):
        k, yrs, r = rate(recs, reading)
        out[reading] = {"failures": k, "coin_years": yrs, "rate": r, "poisson95": poisson_exact(k, yrs),
                        "cluster95": cluster_boot(recs, reading=reading)}
    return out


def by_year(recs):
    rows = []
    years = sorted({y for r in recs if r["entry"] for y in range(r["entry"].year, (r["exit"] or END).year + 1)})
    for y in years:
        a, z = date(y, 1, 1), date(y + 1, 1, 1)
        cy, fails, iss = 0.0, 0, Counter()
        for r in recs:
            if not (r["entry"] and r["measured"]):
                continue
            lo, hi = max(r["entry"], a), min(r["exit"] or END, z)
            cy += max(0, (hi - lo).days) / 365.0
            if r["fail_main"] and a <= r["fail_day_main"] < z:
                fails += 1
                iss[r["issuer"]] += 1
        rows.append({"year": y, "coin_years": round(cy, 2), "failures_main": fails,
                     "rate_main": (fails / cy) if cy else "",
                     "largest_issuer_share": (max(iss.values()) / fails) if fails else 0.0,
                     "largest_issuer": iss.most_common(1)[0][0] if fails else ""})
    return rows


# ---------------------------------------------------------------- the run
def load_book_symbols(path=LANE / "base_map.csv"):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    return {r["base_symbol"].lower(): r["issuer"] for r in rows} | {r["asset"].lower(): r["issuer"] for r in rows}


def compute(coins, supplies, prices, book, entry=ENTRY_USD, thr=FAIL_PX):
    recs = []
    for c in coins:
        if c["peg"] != "peggedUSD":
            continue
        r = coin_record(c, supplies.get(c["id"], {}), prices.get(c["gecko_id"], {}) if c["gecko_id"] else {},
                        entry, thr)
        sym = c["symbol"].lower()
        r["book"] = int(sym in book)
        r["issuer"] = book.get(sym, "llama:" + c["id"])
        recs.append(r)
    entered = [r for r in recs if r["entry"]]
    syms = defaultdict(list)
    for r in recs:
        syms[r["symbol"].lower()].append(r)
    cover = {k: [{"id": r["id"], "entered": bool(r["entry"]), "measured": r["measured"], "fail_main": r["fail_main"],
                  "fail_day": str(r["fail_day_main"])} for r in syms.get(k, [])] for k in KNOWN}
    stale = sum(1 for r in entered if r["last_quote"] and (END - r["last_quote"]).days > STALE_DAYS)
    return recs, {
        "n_coins_peggedUSD": len(recs), "n_entered": len(entered),
        "n_unmeasured": sum(1 for r in entered if not r["measured"]),
        "unmeasured_share_of_coin_years": (sum(r["years"] for r in entered if not r["measured"]) /
                                           sum(r["years"] for r in entered)) if entered else None,
        "n_stale_quote": stale, "known_failures": cover,
        "book": {"n": sum(1 for r in entered if r["book"]), **estimate([r for r in entered if r["book"]])},
        "all": {"n": len(entered), **estimate(entered)},
    }


def h_table(bar):
    return {f"Y{y}_L{l}": h_star(y, l, bar) for y in Y_RANGE for l in L_RANGE}


def run(lane=LANE):
    from lab.prereg import verify
    prereg = lane / "PREREG.md"
    if not prereg.exists():
        raise SystemExit("R550 is not frozen: experiments/stable_failure_v1/PREREG.md does not exist")
    verify(prereg)
    sys.path.insert(0, str(ROOT / "scripts"))
    from run_pendle_pt import check_hashes
    check_hashes(prereg)
    probe = lane / "results" / "probe"
    m = re.search(r"Probe sha256: `([0-9a-f]{64})`", prereg.read_text(encoding="utf-8"))
    if not m or probe_digest(probe) != m.group(1):
        raise SystemExit("the probe differs from the one hashed at the freeze (or the PREREG names none)")
    coins = parse_list(json.loads((probe / "list.json").read_text()))
    supplies = {p.stem.split("_", 1)[1]: parse_supply(json.loads(p.read_text())) for p in probe.glob("coin_*.json")}
    prices = parse_prices(json.loads((probe / "prices.json").read_text()))
    book = load_book_symbols(lane / "base_map.csv")
    recs, s = compute(coins, supplies, prices, book)
    s["sensitivity"] = {k: compute(coins, supplies, prices, book, v.get("entry", ENTRY_USD), v.get("px", FAIL_PX))[1]
                        for k, v in SENS.items()}
    s["h_star_bar"], s["h_star_cash"] = h_table(BAR), h_table(CASH)
    res = lane / "results"
    rows = by_year([r for r in recs if r["entry"]])
    with open(res / "by_year.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["year"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(res / "coins.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(recs[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(recs)
    (res / "summary.json").write_text(json.dumps(s, indent=1, default=str))
    print(json.dumps({k: s[k] for k in ("n_entered", "n_unmeasured", "n_stale_quote")}, default=str))
    return s


def probe_digest(probe_dir):
    """One sha256 over the probe's files (name and bytes, sorted): the probe is too large to commit, so the PREREG
    records this digest and `run` refuses a probe that differs."""
    h = hashlib.sha256()
    for p in sorted(Path(probe_dir).glob("*.json")):
        h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()


def shape(x, depth=0):
    """The structure of a JSON value, never a value."""
    if isinstance(x, dict):
        return {k: shape(v, depth + 1) for k, v in list(x.items())[:12]} if depth < 3 else "dict"
    if isinstance(x, list):
        return [f"list[{len(x)}]", shape(x[0], depth + 1) if x else None]
    return type(x).__name__


def probe(lane=LANE, get=None):
    """Fetch every response the run needs into results/probe/ and print only their structure."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from run_pendle_pt import get_json
    get = get or get_json
    out = lane / "results" / "probe"
    out.mkdir(parents=True, exist_ok=True)
    st, body = get(LIST)
    assert st == 200, f"list: {st}"
    (out / "list.json").write_text(json.dumps(body))
    print("list:", json.dumps(shape(body))[:1500])
    coins = [c for c in parse_list(body) if c["peg"] == "peggedUSD"]
    failed = []
    for i, c in enumerate(coins):
        f = out / f"coin_{c['id']}.json"
        if f.exists():
            continue
        st, b = get(COIN.format(id=c["id"]))
        if st == 200:
            f.write_text(json.dumps(b))
        else:
            failed.append((c["id"], st))
        if i == 0:
            print("coin:", json.dumps(shape(b))[:1500])
    if failed:   # a 429 is never cached: run probe again until this is empty, before the freeze
        print(f"{len(failed)} coin requests failed (run probe again): {failed[:20]}")
    st, body = get(PRICES)
    assert st == 200, f"prices: {st}"
    (out / "prices.json").write_text(json.dumps(body))
    print("prices:", json.dumps(shape(body))[:800])
    print(f"{len(coins)} peggedUSD coins; probe sha256 {probe_digest(out)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["probe"]:
        probe()
    elif a == ["run"]:
        run()
    else:
        print(__doc__)
