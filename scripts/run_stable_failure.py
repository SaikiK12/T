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
# Known failures, by DefiLlama id (list metadata read 2026-12-09; no supply or price). Stream's xUSD, Elixir's sdeUSD
# and USD0++ are not in DefiLlama's stablecoin list: named in the coverage table as absent.
KNOWN = {"UST (Terra)": "3", "USDN (Neutrino)": "12", "deUSD (Elixir)": "210", "USD0 (Usual)": "195",
         "USR (Resolv)": "197", "USDX (Stables Labs)": "214"}
KNOWN_ABSENT = ["xUSD (Stream)", "sdeUSD (Elixir)", "USD0++ (Usual)"]
# The bound for a known failure the API cannot price: UST's price is a set zero (`finalRes["terrausd"] = 0`). Its run
# below 0.90 for 7 days starts by 2022-05-11 (docs/reviews/room_20261209/reader_ust_usdn.md: paper p.29 and a chart).
FAILURE_DATES = {"3": date(2022, 5, 11)}
EVM = re.compile(r"0x[0-9a-f]{40}")
HISTORY_KEYS = ("tokens", "totalCirculating", "history")
BAR, CASH = 1.52, 1.13
Y_RANGE, L_RANGE = (2.2, 2.8, 3.5), (0.5, 0.75, 0.97)


def h_star(y, l, bar=BAR):
    """Break-even failure rate per coin-year for a PT book promising y bp/day, losing l of face when the coin under a
    position fails (s = 1 per coin: a failure hits every open position on that coin)."""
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
    """{day: USD supply} from /stablecoin/{id}: the first non-empty list of dated rows among the known keys. A body
    with none of the known keys raises: a silent {} would drop the coin (second critic, 12 and 27). A body whose keys
    hold only empty lists gives {}, and `compute` lists the coin in `no_supply_history` (fourth critic, a11)."""
    rows = None
    for key in HISTORY_KEYS:
        if isinstance(body, dict) and isinstance(body.get(key), list):
            if rows is None or (not rows and body[key]):
                rows = body[key]
    if rows is None:   # a body in another shape: a format error, the run stops
        raise ValueError(f"no supply history in the coin body (keys {sorted(body)[:20] if isinstance(body, dict) else type(body)})")
    out = {}
    for r in rows or []:
        c = r.get("circulating") or r.get("totalCirculating") or {}
        v = c.get(peg) if isinstance(c, dict) else c
        if v is not None:
            out[_day(r["date"])] = float(v)
    return out


def parse_prices(body):
    """{gecko_id: {day: price}} from /stablecoinprices ([{date, prices: {gecko_id: price}}]). A price that is not a
    finite number is not a quote (fourth critic: NaN < 0.90 is False and would reset a run); they are counted."""
    out = defaultdict(dict)
    parse_prices.nonfinite = 0
    for r in body:
        d = _day(r["date"])
        for k, v in (r.get("prices") or {}).items():
            if v is None:
                continue
            v = float(v)
            if math.isfinite(v):
                out[k][d] = v
            else:
                parse_prices.nonfinite += 1
    return out


# ---------------------------------------------------------------- one coin
def constant(px):
    return len(px) > 1 and len(set(px.values())) == 1


def coin_record(coin, supply, px, entry=ENTRY_USD, thr=FAIL_PX, end=END, bound=False):
    """Exposure, failure and censoring of one coin under both readings. px is {day: price} or {}.

    Exposure counts only days with a quote (main reading) or a quote or a carried day (carry reading): a day with no
    quote is not survival (second critic, 10-11). Each reading stops at its own failure, dated to the run's start.
    A quote stop is a last quote more than STALE_DAYS before END: a failure if that quote is below the threshold,
    otherwise a censoring. `bound` counts a known failure the API cannot price (FAILURE_DATES) at its primary date.
    """
    rec = {"id": coin["id"], "symbol": coin["symbol"], "gecko_id": coin["gecko_id"], "entry": "", "exit_main": "",
           "years_main": 0.0, "years_carry": 0.0, "unquoted_years": 0.0, "fail_main": 0, "fail_carry": 0,
           "fail_day_main": "", "fail_day_carry": "", "censor": "", "measured": 0, "first_quote": "",
           "last_quote": "", "last_any_quote": max((d for d in px if d < end), default=""), "_days_main": []}
    start = next((d for d in sorted(supply) if supply[d] >= entry and d < end), None)
    if start is None:
        return rec
    rec["entry"] = start
    window = sorted(d for d in px if start <= d < end)
    rec["measured"] = int(len(window) >= 2 and not constant({d: px[d] for d in window}))   # constancy in the window
    if window:
        rec["first_quote"], rec["last_quote"] = window[0], window[-1]
    if not rec["measured"]:
        fd = FAILURE_DATES.get(coin["id"]) if bound else None
        if fd and start <= fd < end:      # the bound: a known failure counted at its primary date, exposure assumed
            yrs = (fd - start).days / 365.0
            rec.update(measured=1, fail_main=1, fail_carry=1, fail_day_main=fd, fail_day_carry=fd, exit_main=fd,
                       years_main=yrs, years_carry=yrs, censor="bound (primary date, assumed exposure)",
                       _days_main=[start + timedelta(days=i) for i in range((fd - start).days)])
        else:
            rec.update(exit_main=end, censor="unmeasured", unquoted_years=(end - start).days / 365.0)
        return rec
    last = window[-1]
    stop_quote = last if (end - last).days > STALE_DAYS else None
    for reading in ("main", "carry"):
        run, run_start, prev, carried, days = 0, None, None, 0, []
        d = start
        while d < end:
            p = px.get(d)
            if p is not None:
                prev, carried = p, 0
            elif reading == "carry" and prev is not None and carried < CARRY_DAYS:
                p, carried = prev, carried + 1
            if p is None:                       # no quote: not exposure, and the run breaks
                run, run_start = 0, None
            else:
                days.append(d)
                if p < thr:
                    run, run_start = run + 1, run_start or d
                    if run >= FAIL_DAYS:
                        rec[f"fail_{reading}"], rec[f"fail_day_{reading}"] = 1, run_start
                        break
                else:
                    run, run_start = 0, None
            d += timedelta(days=1)
        stop = rec[f"fail_day_{reading}"] or end
        if not rec[f"fail_{reading}"] and stop_quote is not None:
            stop = stop_quote
            if px[stop_quote] < thr:            # a quote stop below the threshold is a failure
                rec[f"fail_{reading}"], rec[f"fail_day_{reading}"] = 1, stop_quote
        keep_stop = not rec[f"fail_{reading}"] and stop == stop_quote   # a censoring quote stop is a survived day
        days = [x for x in days if x < stop or (x == stop and keep_stop)]
        rec[f"years_{reading}"] = len(days) / 365.0
        if reading == "main":
            rec["_days_main"], rec["exit_main"] = days, stop
            span = (stop - start).days + (1 if keep_stop else 0)
            rec["unquoted_years"] = max(0, span - len(days)) / 365.0
    if not rec["fail_main"] and stop_quote is not None:
        rec["censor"] = "quote stop at or above the threshold"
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
    yrs = sum(r[f"years_{reading}"] for r in recs if r["measured"])
    k = sum(r[f"fail_{reading}"] for r in recs if r["measured"])
    return k, yrs, (k / yrs if yrs else float("nan"))


def cluster_boot(recs, key="id", reading="main", b=B_BOOT, seed=SEED):
    """Percentile bootstrap over coins (the unit: DefiLlama names no issuer). With few failing coins it undercovers."""
    import numpy as np
    g = defaultdict(lambda: [0.0, 0])
    for r in recs:
        if r["measured"]:
            g[r[key]][0] += r[f"years_{reading}"]
            g[r[key]][1] += r[f"fail_{reading}"]
    if not g:
        return None
    a = np.array(list(g.values()))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), (b, len(a)))
    yrs, k = a[idx, 0].sum(axis=1), a[idx, 1].sum(axis=1)
    draws = k / np.where(yrs > 0, yrs, np.nan)
    if np.isnan(draws).all():
        return None
    return float(np.nanquantile(draws, 0.025)), float(np.nanquantile(draws, 0.975))


def estimate(recs):
    out = {}
    for reading in ("main", "carry"):
        k, yrs, r = rate(recs, reading)
        out[reading] = {"failures": k, "coin_years": yrs, "rate": r, "poisson95": poisson_exact(k, yrs),
                        "n_failing_coins": k,
                        "cluster95": cluster_boot(recs, reading=reading)}
    return out


def by_year(recs):
    """Coin-years (quoted days, main reading) and failures by calendar year."""
    rows = []
    years = sorted({d.year for r in recs if r["measured"] for d in r["_days_main"]} |
                   {r["fail_day_main"].year for r in recs if r["fail_main"]})
    for y in years:
        cy = sum(sum(1 for d in r["_days_main"] if d.year == y) for r in recs if r["measured"]) / 365.0
        fails = [r for r in recs if r["measured"] and r["fail_main"] and r["fail_day_main"].year == y]
        rows.append({"year": y, "coin_years": round(cy, 2), "failures_main": len(fails),
                     "rate_main": (len(fails) / cy) if cy else "",
                     "failed": ";".join(sorted(f"{r['symbol']}:{r['id']}" for r in fails))})
    return rows


# ---------------------------------------------------------------- the run
def load_book_addresses(path=LANE / "base_map.csv"):
    """The book class: the base coins of R549's type-0 accounting assets, by address (not symbol: 20 symbols repeat
    among DefiLlama's dollar coins). The row whose token calls itself Mock-USDG is a test token and is left out."""
    with open(path) as f:
        rows = list(csv.DictReader(f))
    out = {r["base_addr"].lower() for r in rows
           if r["base_addr"] and "mock" not in (r["asset"] + r["base_symbol"]).lower()}
    bad = sorted(a for a in out if not EVM.fullmatch(a))
    if bad:   # the book side in the same form as the coin side (fourth critic, a10)
        raise SystemExit(f"base addresses not in the form 0x + 40 hex: {bad[:5]}")
    return out


def compute(coins, supplies, prices, book, addresses=None, entry=ENTRY_USD, thr=FAIL_PX, bound=False, pegs=None):
    """`book` is a set of base addresses; `addresses` maps a coin id to its address (from its coin file); `pegs` maps
    every listed id to its peg, so a known failure listed under another peg says so."""
    addresses, pegs = addresses or {}, pegs or {}
    recs = []
    no_history = [c["id"] for c in coins if c["peg"] == "peggedUSD" and not supplies[c["id"]]]
    for c in coins:
        if c["peg"] != "peggedUSD":
            continue
        r = coin_record(c, supplies[c["id"]], prices.get(c["gecko_id"], {}) if c["gecko_id"] else {},
                        entry, thr, bound=bound)
        a = (addresses.get(c["id"]) or "").lower()
        r["address"] = a if EVM.fullmatch(a) else ""      # DefiLlama's field: '0x' + 40 hex, or another chain's form
        r["address_other"] = a if a and not r["address"] else ""
        r["book"] = int(bool(r["address"]) and r["address"] in book)
        recs.append(r)
    entered = [r for r in recs if r["entry"]]
    by_id = {r["id"]: r for r in recs}
    cover = {name: ({k: str(by_id[i][k]) for k in ("id", "symbol", "gecko_id", "entry", "measured", "first_quote",
                                                     "last_quote", "fail_main", "fail_day_main", "fail_carry",
                                                     "fail_day_carry", "censor")} if i in by_id
                   else (f"listed as {pegs[i]}, not peggedUSD" if i in pegs else "not listed"))
             for name, i in KNOWN.items()}
    cover.update({name: "not in DefiLlama's stablecoin list" for name in KNOWN_ABSENT})
    found = {r["address"] for r in recs if r["address"]}
    stale = sum(1 for r in entered if r["last_any_quote"] and (END - r["last_any_quote"]).days > STALE_DAYS)
    return recs, {
        "n_coins_peggedUSD": len(recs), "n_entered": len(entered),
        "no_supply_history": no_history, "n_address_not_evm": sum(1 for r in recs if r["address_other"]),
        "ust_bound_applied": any(r["censor"].startswith("bound") for r in recs),
        "n_no_gecko_id": sum(1 for r in recs if not r["gecko_id"]),
        "n_unmeasured": sum(1 for r in entered if not r["measured"]),
        "unmeasured_coin_years": sum(r["unquoted_years"] for r in entered if not r["measured"]),
        "unquoted_coin_years_measured_coins": sum(r["unquoted_years"] for r in entered if r["measured"]),
        "n_stale_quote_entered": stale, "known_failures": cover,
        "book_base_coins": len(book), "book_unmapped": sorted(book - found),
        "book_unmapped_share": (len(book - found) / len(book)) if book else None,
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
    pairs = check_hashes(prereg)
    hashed = {(ROOT / path).resolve() for path, _ in pairs}
    unhashed = [str(x) for x in (ROOT / "scripts" / "run_stable_failure.py", lane / "base_map.csv")
                if x.resolve() not in hashed]
    if unhashed:   # a frozen input the table forgot could change unseen (fifth critic, B3)
        raise SystemExit(f"the PREREG's Inputs table does not hash {unhashed}")
    probe = lane / "results" / "probe"
    m = re.search(r"Probe sha256: `([0-9a-f]{64})`", prereg.read_text(encoding="utf-8"))
    if not m or probe_digest(probe) != m.group(1):
        raise SystemExit("the probe differs from the one hashed at the freeze (or the PREREG names none)")
    listed = parse_list(json.loads((probe / "list.json").read_text()))
    pegs = {c["id"]: c["peg"] for c in listed}
    coins = [c for c in listed if c["peg"] == "peggedUSD"]
    missing = [c["id"] for c in coins if not (probe / f"coin_{c['id']}.json").exists()]
    if missing:   # a dropped coin would vanish from the rate (second critic, 12)
        raise SystemExit(f"{len(missing)} peggedUSD coins have no coin file: {missing[:20]}")
    gecko = [c["gecko_id"] for c in coins if c["gecko_id"]]
    if len(gecko) != len(set(gecko)):
        raise SystemExit("two dollar coins share a gecko_id: their prices cannot be told apart")
    bodies = {c["id"]: json.loads((probe / f"coin_{c['id']}.json").read_text()) for c in coins}
    supplies = {i: parse_supply(b) for i, b in bodies.items()}
    addresses = {i: (b.get("address") or "") if isinstance(b.get("address"), str) else "" for i, b in bodies.items()}
    prices = parse_prices(json.loads((probe / "prices.json").read_text()))
    book = load_book_addresses(lane / "base_map.csv")
    recs, s = compute(coins, supplies, prices, book, addresses, pegs=pegs)
    s["n_nonfinite_prices"] = parse_prices.nonfinite
    if s["book"]["n"] == 0 and not any(r["book"] for r in recs):
        raise SystemExit("no base address of the book matched a coin file's address: a format problem, not a result")
    s["sensitivity"] = {k: compute(coins, supplies, prices, book, addresses, v.get("entry", ENTRY_USD),
                                   v.get("px", FAIL_PX), pegs=pegs)[1] for k, v in SENS.items()}
    s["sensitivity"]["ust_bound"] = compute(coins, supplies, prices, book, addresses, bound=True, pegs=pegs)[1]
    s["h_star_bar"], s["h_star_cash"] = h_table(BAR), h_table(CASH)
    s["h_star_band"] = [min(s["h_star_bar"].values()), max(s["h_star_bar"].values())]
    res = lane / "results"
    rows = by_year([r for r in recs if r["entry"]])
    with open(res / "by_year.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["year"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    cols = [k for k in recs[0] if not k.startswith("_")]
    with open(res / "coins.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(recs)
    (res / "summary.json").write_text(json.dumps(clean(s), indent=1, default=str, allow_nan=False))
    print(json.dumps({k: s[k] for k in ("n_entered", "n_unmeasured", "n_stale_quote_entered")}, default=str))
    return s


def clean(x):
    """NaN and infinities become null, so summary.json is strict JSON (second critic, 25)."""
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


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
