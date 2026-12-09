"""R554 pendle_exit2_v1: a second exit price for R551's PT positions whose exit had no price (experiments/pendle_exit2_v1).

R551 (pendle_pt_fix_v1, OPEN) valued each PT at expiry + 1 h as ratio / I x p / 10^k, p being DefiLlama's price of
the yield token the PT redeems to. 29 of its 203 book exits had no p: reading 1 put them at 0, reading 2 at the
accounting value A_exit x exchangeRate / I, or par when the asset had no price either (11 of them).

The second source (independent of Pendle's API and of DefiLlama's price of the yield token): an executable sale quote
of the yield token on Ethereum DEX pools, read on chain at R551's own exit block.
- Pools: GeckoTerminal's list of the token's pools (`/networks/eth/tokens/{token}/pools`, page 1, today's list).
- Quoted pool types: Uniswap v3 (QuoterV2 `quoteExactInputSingle` at the block), Uniswap v2 and its Sushiswap fork
  (`getReserves` and the 0.3% constant-product formula), Curve (`get_dy` for each other coin). Every other pool type
  (Uniswap v4, Fluid, Balancer, ...) is not quoted: a blind zone, written in the PREREG.
- Size: the yield tokens whose accounting value is SIZE_USD at a $1 asset, q = SIZE_USD / (I x 10^k / ratio), from
  R551's own reads (no new price).
- Value of the quote: the tokens out x DefiLlama's price of the token out at the exit time (R549's `price_at`); a
  token out with no price gives no quote. Per pool, p_dex = value / q, USD per whole yield token.
- The second price is the best p_dex among the pools (what a holder selling SIZE_USD through an aggregator could get).
- V_new = ratio / I x p_dex / 10^k, exactly R551's formula with p replaced.

The readings (R549's names, so R549's own `summarise` and `decide` read them unchanged):
- v1 (reading 1 with the second price): DefiLlama's price where R551 had one, else the second price, else 0.
- v2 (reading 2 with the second price): DefiLlama's where R551 had one, else the second price, else R551's reading 2.

Calibration: the same quote is read on every priced book exit, and compared with DefiLlama's price there. The gates
(any one withholds the verdict, the frozen rule's verdict kept as `verdict_rule`):
- a new exit price with E = V / A0 outside [1e-6, 10] (a unit, not a value);
- the calibration's median |p_dex / p_llama - 1| above CAL_TOL, or fewer than CAL_MIN priced exits quoted.

usage (from the repo root): python scripts/run_pendle_exit2.py run | resume
"""
import csv
import json
import math
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_pendle_pt as rp  # noqa: E402

LANE = ROOT / "experiments" / "pendle_exit2_v1"
R551 = ROOT / "experiments" / "pendle_pt_fix_v1"
GT = "https://api.geckoterminal.com/api/v2/networks/eth/tokens/{a}/pools?page=1"
GT_PAUSE = 2.2                 # GeckoTerminal's public limit is 30 calls a minute
QUOTER_V2 = "0x61ffe014ba17989e743c5f6cb21bf9697530b21e"   # Uniswap v3 QuoterV2, Ethereum
SEL_TOKEN0, SEL_TOKEN1, SEL_FEE = "0x0dfe1681", "0xd21220a7", "0xddca3f43"
SEL_RESERVES = "0x0902f1ac"
SEL_QUOTE_V3 = "0xc6a5026a"    # quoteExactInputSingle((address,address,uint256,uint24,uint160))
SEL_COINS_U, SEL_COINS_I = "0xc6610657", "0x23746eb8"     # coins(uint256), coins(int128)
SEL_DY_I, SEL_DY_U = "0x5e0d443f", "0x556d6e9f"           # get_dy(int128,int128,uint256), get_dy(uint256,...)
DEX_V3 = {"uniswap_v3"}
DEX_V2 = {"uniswap_v2", "sushiswap"}
DEX_CURVE = {"curve"}
SIZE_USD = 1000.0
MAX_COINS = 8
E_SANE = (1e-6, 10.0)
ANCHOR_INDEX_ONLY = (0.1, 10.0)   # p_dex / accounting price for a unit R551 chose by the index alone (critic 3)
CAL_TOL, CAL_MIN = 0.02, 10
FLOATS = ("implied", "tvl", "a0", "index", "ratio", "p_yield", "a_exit", "v1", "v2", "exchange_rate", "py_stored")


def word(x):
    return f"{x:064x}"


def addr_word(a):
    return a[2:].lower().rjust(64, "0")


def as_addr(hexstr):
    h = (hexstr or "0x")[2:]
    return ("0x" + h[-40:]).lower() if len(h) >= 40 else None


# ---------------------------------------------------------------- R551's records
def load_r551(path=R551 / "results" / "markets.csv"):
    """R551's markets.csv typed as R549's `summarise` reads it (the totals reproduce R551's to the last digit)."""
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if r["entry_ts"] != "":
            r["entry_ts"] = int(r["entry_ts"])
        for c in FLOATS:
            if c in r:
                r[c] = float(r[c]) if r[c] not in ("", None) else None
        r["v1"] = r["v1"] or 0.0
    return rows


def load_universe(path=R551 / "universe.csv"):
    with open(path) as f:
        return {u["market"]: u for u in csv.DictReader(f)}


# ---------------------------------------------------------------- the pools
def pools(token, get):
    """(address, dex) of the token's pools on GeckoTerminal's first page, or None when the list does not answer."""
    status, body = get(GT.format(a=token.lower()))
    if status != 200 or not isinstance(body, dict):
        return None
    out = []
    for p in body.get("data") or []:
        try:
            out.append((p["attributes"]["address"].lower(), p["relationships"]["dex"]["data"]["id"]))
        except (KeyError, TypeError, AttributeError):
            continue
    return out


def call(to, data, block, get):
    r = rp.eth_call(to, data, block, get)
    return r if r not in (None, "0x") else None


def quote_v3(pool, tok, amt, block, get):
    t0, t1 = as_addr(call(pool, SEL_TOKEN0, block, get)), as_addr(call(pool, SEL_TOKEN1, block, get))
    fee = rp.uint(call(pool, SEL_FEE, block, get))
    if not (t0 and t1) or fee is None or tok not in (t0, t1):
        return []
    out_tok = t1 if tok == t0 else t0
    data = SEL_QUOTE_V3 + addr_word(tok) + addr_word(out_tok) + word(amt) + word(fee) + word(0)
    v = rp.uint(call(QUOTER_V2, data, block, get))
    return [(out_tok, v)] if v else []


def quote_v2(pool, tok, amt, block, get):
    t0, t1 = as_addr(call(pool, SEL_TOKEN0, block, get)), as_addr(call(pool, SEL_TOKEN1, block, get))
    res = call(pool, SEL_RESERVES, block, get)
    if not (t0 and t1 and res) or tok not in (t0, t1) or len(res) < 2 + 128:
        return []
    r0, r1 = int(res[2:66], 16), int(res[66:130], 16)
    r_in, r_out, out_tok = (r0, r1, t1) if tok == t0 else (r1, r0, t0)
    if r_in == 0 or r_out == 0:
        return []
    v = amt * 997 * r_out // (r_in * 1000 + amt * 997)
    return [(out_tok, v)] if v else []


def quote_curve(pool, tok, amt, block, get):
    coins = []
    for i in range(MAX_COINS):
        c = as_addr(call(pool, SEL_COINS_U + word(i), block, get)) or as_addr(call(pool, SEL_COINS_I + word(i),
                                                                                    block, get))
        if not c or int(c, 16) == 0:
            break
        coins.append(c)
    if tok not in coins:
        return []
    i = coins.index(tok)
    out = []
    for j, c in enumerate(coins):
        if j == i:
            continue
        v = rp.uint(call(pool, SEL_DY_I + word(i) + word(j) + word(amt), block, get))
        if not v:
            v = rp.uint(call(pool, SEL_DY_U + word(i) + word(j) + word(amt), block, get))
        if v:
            out.append((c, v))
    return out


QUOTERS = [(DEX_V3, quote_v3), (DEX_V2, quote_v2), (DEX_CURVE, quote_curve)]


def size_tokens(r):
    """Whole yield tokens worth SIZE_USD at their accounting value with a $1 asset: SIZE_USD / (I x 10^k / ratio)."""
    k = int(r.get("units_k") or 0)
    acct = r["index"] * 10 ** k / r["ratio"]
    return SIZE_USD / acct if acct > 0 else None


def second_price(r, u, get):
    """{p_dex, pool, dex, out_token, n_pools, n_quoted, how}: the best executable USD price of one whole yield token
    at R551's exit block, over the quoted pools."""
    out = {"p_dex": None, "pool": "", "dex": "", "out_token": "", "n_pools": 0, "n_quoted": 0, "how": "",
           "p_median": None, "dexes": [], "acct": None, "anchor": None}
    tok = (u.get("yield_token") or "").lower()
    if not tok or r.get("index") in (None, 0.0) or r.get("ratio") in (None, 0.0) or r.get("block") in ("", None):
        out["how"] = "no yield token, index, ratio or block in R551"
        return out
    block, ts = int(r["block"]), int(r["exit_ts"])
    dec = rp.decimals(tok, get)
    q = size_tokens(r)
    if dec is None or not q:
        out["how"] = "no decimals or size"
        return out
    amt = int(q * 10 ** dec)
    out["acct"] = SIZE_USD / q
    ps = pools(tok, get)
    if ps is None:
        out["how"] = "pool list did not answer"
        return out
    out["n_pools"] = len(ps)
    out["dexes"] = [d for _, d in ps]
    best, allp = None, []
    for addr, dex in ps:
        fn = next((f for types, f in QUOTERS if dex in types), None)
        if fn is None or len(addr) != 42:
            continue
        for out_tok, raw_out in fn(addr, tok, amt, block, get):
            d_out, p_out = rp.decimals(out_tok, get), rp.price_at(out_tok, ts, get)
            if d_out is None or p_out is None or raw_out <= 0:
                continue
            out["n_quoted"] += 1
            p = raw_out / 10 ** d_out * p_out / (amt / 10 ** dec)
            allp.append(p)
            if best is None or p > best[0]:
                best = (p, addr, dex, out_tok)
    if best is None:
        out["how"] = "no quoted pool" if out["n_pools"] else "no pool listed"
        return out
    out["anchor"] = best[0] / out["acct"]
    if str(r.get("units_how", "")).startswith("index") and not (ANCHOR_INDEX_ONLY[0] <= out["anchor"]
                                                                 <= ANCHOR_INDEX_ONLY[1]):
        out["how"] = "unit unresolved (index-only unit, quote off its accounting price)"
        return out
    out.update(p_dex=best[0], pool=best[1], dex=best[2], out_token=best[3], how="dex quote",
               p_median=statistics.median(allp))
    return out


def v_of(r, p):
    """R551's value of one PT at exit with the yield-token price p: ratio / I x p / 10^k."""
    return r["ratio"] / r["index"] * p / 10 ** int(r.get("units_k") or 0)


def e_of(r, v):
    return v / (r["a0"] if r["a0"] else 1.0)


# ---------------------------------------------------------------- the readings and the gates
def readings(recs, second):
    """Records with v1, v2 replaced by the readings with the second price (`second`: market -> second_price dict)."""
    out = []
    for r in recs:
        x = dict(r)
        x["v1_r551"], x["v2_r551"] = r["v1"], r["v2"]
        s = second.get(r["market"])
        x["exit2_how"], x["p_dex"], x["v_dex"] = "", None, None
        if rp.in_book(r) and r["exit_status"] == "no price":
            x["exit2_how"] = s["how"] if s else "not asked"
            if s and s["p_dex"] is not None:
                x["p_dex"] = s["p_dex"]
                x["v_dex"] = x["v1"] = x["v2"] = v_of(r, s["p_dex"])
            else:
                x["v1"] = 0.0
        out.append(x)
    return out


def calibration(recs, second):
    """Priced book exits with a quote: (market, p_llama, p_dex, p_dex / p_llama - 1)."""
    rows = []
    for r in recs:
        s = second.get(r["market"])
        if rp.in_book(r) and r["exit_status"] != "no price" and s and s["p_dex"] is not None and r.get("p_yield"):
            rows.append((r["market"], r["p_yield"], s["p_dex"], s["p_dex"] / r["p_yield"] - 1.0))
    return rows


def gates(new, cal):
    why = []
    bad = [x["market"] for x in new if x["v_dex"] is not None and not E_SANE[0] <= e_of(x, x["v_dex"]) <= E_SANE[1]]
    if bad:
        why.append(f"{len(bad)} new exit prices read a unit-sized E")
    if len(cal) < CAL_MIN:
        why.append(f"only {len(cal)} priced exits quoted (calibration needs {CAL_MIN})")
    elif statistics.median(abs(c[3]) for c in cal) > CAL_TOL:
        why.append(f"the quote misses DefiLlama by a median {statistics.median(abs(c[3]) for c in cal):.3f}")
    return why, bad


# ---------------------------------------------------------------- the run
def get_paced(get):
    """Paced and strict: a failed request stops the run for `resume`, so a transient error never reads as "no quote".

    Passes: a 200; GeckoTerminal's 404 (a token it does not list); an eth_call that answers an error whose message
    says "revert" (a pool that did not exist yet, a quoter that reverts on an empty pool). Everything else stops.
    """
    def g(url, data=None, **kw):
        if url.startswith("https://api.geckoterminal.com"):
            time.sleep(GT_PAUSE)
        status, body = get(url, data=data, **kw)
        if url.startswith("https://api.geckoterminal.com") and status == 404:
            return status, body
        bad = status != 200
        if url == rp.RPC:
            if not isinstance(body, dict) or ("error" not in body and "result" not in body):
                bad = True
            elif "error" in body:
                bad = bad or "revert" not in str((body.get("error") or {}).get("message", "")).lower()
        if bad:
            raise SystemExit(f"request failed ({status}) on {url[:70]}: run `resume` later")
        return status, body
    return g


def compute(lane, get):
    res = lane / "results"
    recs, uni = load_r551(), load_universe()
    book = [r for r in recs if rp.in_book(r)]
    second = {}
    for i, r in enumerate(book):
        second[r["market"]] = second_price(r, uni[r["market"]], get)
        if i % 20 == 0:
            print(f"{i}/{len(book)} {r['asset']}", flush=True)
    new = readings(recs, second)
    cal = calibration(recs, second)
    out, rows = rp.summarise(new)
    nb = [x for x in new if rp.in_book(x) and x["exit_status"] == "no price"]
    why, bad = gates(nb, cal)
    out["verdict_rule"] = out["verdict"]
    if why:
        out["verdict"] = "WITHHELD (" + "; ".join(why) + ")"
    out["exit2"] = {
        "n_unpriced_r551": len(nb), "n_priced_now": sum(x["v_dex"] is not None for x in nb),
        "n_still_unpriced": sum(x["v_dex"] is None for x in nb),
        "how_counts": dict(Counter(x["exit2_how"] for x in nb)),
        "n_par_default_r551": sum(1 for x in nb if x["a_exit"] is None),
        "n_par_default_priced_now": sum(1 for x in nb if x["a_exit"] is None and x["v_dex"] is not None),
        "unit_suspect": bad,
        "calibration_n": len(cal), "calibration_priced_book": sum(1 for r in book if r["exit_status"] != "no price"),
        "calibration_median_abs": statistics.median(abs(c[3]) for c in cal) if cal else None,
        "calibration_share_within_1pct": (sum(abs(c[3]) <= 0.01 for c in cal) / len(cal)) if cal else None,
        "calibration_worst": sorted(cal, key=lambda c: -abs(c[3]))[:8],
        "y_r551_1x": {"v1": -14.358867354949322, "v2": 0.8382423063487114},
        "dex_census_book": dict(Counter(d for s in second.values() for d in s["dexes"])),
        "dex_census_29": dict(Counter(d for x in nb for d in second[x["market"]]["dexes"])),
        "n_pool_list_404": sum(1 for s in second.values() if s["how"] == "pool list did not answer"),
        "y_median_pool_v2": median_sensitivity(recs, second),
        "y_filter_v2": rp.y_bp([p for p in out_positions(new) if p["flag"] == "filter"]),
        "y_flag_bound_v2": rp.y_bp([p for p in out_positions(new) if p["flag"] == "flag bound"]),
    }
    cols = ["market", "asset", "issuer", "expiry_utc", "flagged", "entry_how", "a0", "a_exit", "index", "units_k",
            "units_how", "v1_r551", "v2_r551", "exit2_how", "p_dex", "v_dex", "v1", "v2"]
    with open(res / "exit2.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols + ["pool", "dex", "out_token", "n_pools", "n_quoted",
                                                "acct", "anchor", "p_median"],
                           extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for x in nb:
            w.writerow({**x, **{k: second[x["market"]][k] for k in ("pool", "dex", "out_token", "n_pools",
                                                                      "n_quoted", "acct", "anchor",
                                                                      "p_median")}})
    with open(res / "calibration.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["market", "p_llama", "p_dex", "rel"])
        w.writerows(cal)
    with open(res / "by_year.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (res / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out.get(k) for k in ("verdict", "verdict_rule", "y_book_1x", "threshold_v1", "null_low_v2")},
                     default=str))
    print(json.dumps({k: out["exit2"][k] for k in ("n_priced_now", "n_still_unpriced", "calibration_n",
                                                   "calibration_median_abs")}, default=str))
    return out


def median_sensitivity(recs, second):
    """Reading 2' with the median quoted pool in place of the best (a sensitivity; it does not decide)."""
    med = {m: dict(s, p_dex=s["p_median"]) for m, s in second.items()}
    return rp.y_bp([rp.position(r, (r["entry_ts"], r["implied"]), r["a0"], r["v2"], 1)
                    for r in readings(recs, med) if rp.in_book(r)])


def out_positions(new):
    return [dict(rp.position(r, (r["entry_ts"], r["implied"]), r["a0"], r["v2"], 1), flag=r["entry_how"])
            for r in new if rp.in_book(r)]


def fast_get(url, data=None, **kw):
    """R549's fetch with a 0.1 s pause (its 0.5 s would take two hours over ~15,000 calls); GeckoTerminal is paced
    separately at GT_PAUSE."""
    return rp.get_json(url, data=data, pause=0.1, **kw)


def run(lane=LANE, resume=False, get=fast_get):
    prereg = lane / "PREREG.md"
    if not prereg.exists():
        raise SystemExit("R554 is not frozen: experiments/pendle_exit2_v1/PREREG.md does not exist")
    from lab.prereg import verify
    verify(prereg)
    rp.check_hashes(prereg)
    res = lane / "results"
    if resume:
        if not (res / ".read_started").exists() or (res / "summary.json").exists():
            raise SystemExit("resume continues a started run that has no summary yet")
    else:
        rp.start_read(res)
    return compute(lane, rp.cached(get_paced(get), res / "raw"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["run"]:
        run()
    elif a == ["resume"]:
        run(resume=True)
    else:
        print(__doc__)
