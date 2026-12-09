"""R549 pendle_pt_v1: Ethereum stablecoin Pendle PTs held to maturity, failures included (experiments/pendle_pt_v1).

Subcommands:
  universe  before the freeze. Writes experiments/pendle_pt_v1/universe.csv from the census, the lists and the
            accounting file, plus PT.expiry() read on chain. Fixed fields only: no series, price or rate.
  run       after the freeze, once. Fetches the series and the exit reads, caches every response under
            results/raw/, computes, and writes results/ (markets.csv, by_year.csv, summary.json).
  resume    continues a run that stopped, from the cache. It is refused once results/summary.json exists.

The exit follows Pendle's own redemption code (PendleYieldToken.sol on main, read 2026-12-09):
- `_redeemPY` pays `assetToSy(index, amountPY)` with `index = _pyIndexCurrent()`;
- `_pyIndexCurrent` is `max(SY.exchangeRate(), _pyIndexStored)`;
- so one PT redeems to 1/I SY, I = max(exchangeRate, pyIndexStored) at the redemption block, and the index never
  falls: when the SY's rate falls, the PT holder bears it. SY then redeems to the yield token at previewRedeem.

Sources (keyless): Pendle `historical-data`, Blockscout `getblocknobytime`, the archive node eth.drpc.org, DefiLlama
`prices/historical`.
"""
import csv
import hashlib
import json
import math
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANE = ROOT / "experiments" / "pendle_pt_v1"
PENDLE = "https://api-v2.pendle.finance/core/v2/1/markets/{m}/historical-data?time_frame=day"
BLOCK = "https://eth.blockscout.com/api?module=block&action=getblocknobytime&timestamp={ts}&closest=before"
LLAMA = "https://coins.llama.fi/prices/historical/{ts}/ethereum:{a}?searchWidth=12h"
RPC = "https://eth.drpc.org"
SEL_EXCHANGE_RATE = "0x3ba0b9a9"
SEL_EXPIRY = "0xe184c9be"
SEL_PY_STORED = "0xd2a3584e"      # pyIndexStored()
SEL_PREVIEW_REDEEM = "0xcbe52ae3"  # previewRedeem(address,uint256)
SEL_PAUSED = "0x5c975abb"          # paused()
SEL_DECIMALS = "0x313ce567"        # decimals()

# The rule (frozen with the PREREG)
TVL_MIN, IMP_MIN, DTM_MIN = 2_500_000.0, 0.08, 30.0   # scripts/live_paper_trader.py:371
COST_1X = 0.005                    # 50 bp a position: the agent's Ethereum round trip, live_paper_trader.py:372
FLAG_IMPLIED, FLAG_DAYS = 0.08, 90
LOSS_EVENT = 0.9
BAR, CASH = 1.52, 1.13             # bp per capital-day: venue-risk break-even and cash (prove_best_edge.py:44-45)
EXP_LO = int(datetime(2023, 1, 1, tzinfo=timezone.utc).timestamp())
EXP_HI = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp())   # expiry < 2026-12-01
REDEEM_WAITS = (3600, 7 * 86400, 30 * 86400)   # first unpaused of these after expiry
B_BOOT, SEED, TRIM = 10_000, 549, 10
# outcomes known in kind before the freeze (Resolv's USR and wstUSR added in draft 3)
KNOWN = {"xusd", "deusd", "sdeusd", "usd0++", "usdx", "susdx", "usr", "wstusr"}
# One company under two labels, merged before the run from the labels and the yield tokens' own name() (2026-12-09):
# merging only makes clusters larger, which widens the null.
ALIASES = {"ethena (ethereal)": "ethena", "asymmetry": "asymmetry finance", "sky": "sky protocol",
           "frax finance": "frax", "token:sdeusd": "elixir", "token:stkwaethusdc.v1": "aave",
           "token:stkgho.v1": "aave", "token:aethusdg": "aave", "token:coreusdc": "upshift finance",
           "token:roy-jt-apyusd": "royco apyusd", "token:roy-st-apyusd": "royco apyusd",
           # after critic 2 (2026-12-09), from the yield tokens' name(): Concrete's "ct" vaults, MEV Capital's two
           "token:ctdefiusdt": "stable", "morpho (mev capital pt vault)": "midas"}
DAY = 86400.0


# ---------------------------------------------------------------- fetch layer
def get_json(url, tries=4, pause=0.5, data=None):
    """(status, body). A 4xx other than 429 comes back at once with its body (L099: read the body)."""
    delay, status, body = 3.0, 0, None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": "lab-research/1.0",
                                                                 "content-type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                status, body = r.status, json.loads(r.read())
            time.sleep(pause)
            return status, body
        except urllib.error.HTTPError as e:
            status = e.code
            try:
                body = json.loads(e.read())
            except ValueError:
                body = None
            if 400 <= e.code < 500 and e.code != 429:
                time.sleep(pause)
                return status, body
        except (OSError, ValueError):
            pass
        time.sleep(delay)
        delay *= 2
    return status, body


def cached(get, raw):
    """A get that keeps every 200 response in `raw`, so a resumed run re-reads it; anything else is asked again
    (critic 2: a transient 403 or 404 must not be frozen into the run)."""
    raw.mkdir(parents=True, exist_ok=True)

    def g(url, data=None, **kw):
        text = data.decode() if data else ""
        f = raw / (hashlib.sha256(f"{url}|{text}".encode()).hexdigest()[:32] + ".json")
        if f.exists():
            d = json.loads(f.read_text())
            return d["status"], d["body"]
        status, body = get(url, data=data, **kw)
        if status == 200:
            f.write_text(json.dumps({"url": url, "data": text, "status": status, "body": body}))
        return status, body
    return g


def eth_call(to, data, block, get=get_json):
    """Hex result of eth_call at `block` (an int, or 'latest'), or None (a revert or an error)."""
    tag = hex(block) if isinstance(block, int) else block
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                          "params": [{"to": to, "data": data}, tag]}).encode()
    status, body = get(RPC, data=payload)
    if status != 200 or not isinstance(body, dict) or "result" not in body:
        return None
    return body["result"]


def uint(hexstr):
    h = (hexstr or "0x")[2:66]
    return int(h, 16) if h else None


def block_at(ts, get=get_json):
    """The last block at or before unix time `ts`."""
    status, body = get(BLOCK.format(ts=int(ts)))
    try:
        return int(body["result"]["blockNumber"]) if status == 200 else None
    except (KeyError, TypeError, ValueError):
        return None


def exchange_rate_at(sy, block, get=get_json):
    v = uint(eth_call(sy, SEL_EXCHANGE_RATE, block, get))
    return v / 1e18 if v is not None else None


def py_index_stored_at(yt, block, get=get_json):
    v = uint(eth_call(yt, SEL_PY_STORED, block, get))
    return v / 1e18 if v is not None else None


def decimals(token, get=get_json):
    return uint(eth_call(token, SEL_DECIMALS, "latest", get))


def redeem_ratio(sy, token, block, sy_dec, token_dec, get=get_json):
    """Yield tokens per SY share at `block` (SY.previewRedeem), or None when it reverts."""
    data = SEL_PREVIEW_REDEEM + token[2:].lower().rjust(64, "0") + f"{10 ** sy_dec:064x}"
    v = uint(eth_call(sy, data, block, get))
    return v / 10 ** token_dec if v is not None else None


def is_paused(sy, block, get=get_json):
    """True only when the SY answers paused() with 1; an SY without paused() reverts and counts as not paused."""
    return uint(eth_call(sy, SEL_PAUSED, block, get)) == 1


def pt_expiry(pt, get=get_json):
    """PT.expiry() as a unix time (immutable, read at the latest block)."""
    return uint(eth_call(pt, SEL_EXPIRY, "latest", get))


def price_at(token, ts, get=get_json):
    """DefiLlama's USD price of an Ethereum token near unix time `ts` (within 12 h), or None."""
    if not token:
        return None
    status, body = get(LLAMA.format(ts=int(ts), a=token.lower()))
    if status != 200 or not isinstance(body, dict):
        return None
    c = (body.get("coins") or {}).get(f"ethereum:{token.lower()}")
    return float(c["price"]) if c and c.get("price") is not None else None


def history(market, get=get_json):
    """(status, message, rows, total): Pendle's daily series; rows are dicts with timestamp, impliedApy, tvl."""
    status, body = get(PENDLE.format(m=market))
    if status != 200:
        return status, (body or {}).get("message", "") if isinstance(body, dict) else "", [], 0
    body = body or {}
    rows = list(body.get("results") or [])
    return status, "", rows, int(body.get("total") or len(rows))


def iso_ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


# ---------------------------------------------------------------- universe (before the freeze)
UCOLS = ["market", "listed", "hist_status", "hist_message", "flagged", "asset", "class_source", "issuer",
         "issuer_source", "known_failure", "sy", "pt", "yt", "asset_type", "asset_addr", "yield_token",
         "yield_symbol", "expiry_ts", "expiry_utc", "created_utc", "dup_key", "dup_n"]


def build_universe(census, lists, accounting, out, get=get_json):
    sys.path.insert(0, str(ROOT / "scripts"))
    from pendle_census_summary import class_of_name, classify
    with open(census) as f, open(lists) as g, open(accounting) as h:
        rows, meta, stable_names = classify(list(csv.DictReader(f)), json.load(g))
        acc = {r["market"]: r for r in csv.DictReader(h)}
    proto = {}
    for m in meta.values():
        if m.get("protocol"):
            proto.setdefault(m["name"].lower(), m["protocol"])
    keep = []
    for r in rows:
        a = acc.get(r["market"], {})
        cls, source = r["class"], "census rule"
        if cls == "unclassed":   # no PT symbol: the same rule on the on-chain asset and yield-token symbols
            names = [n for n in (a.get("asset_symbol"), a.get("yield_symbol")) if n]
            cls = "stable" if any(class_of_name(n, stable_names) == "stable" for n in names) else "other"
            source = "accounting symbols"
            r["asset"] = a.get("yield_symbol") or a.get("asset_symbol") or ""
        if cls != "stable" or "test" in r["asset"].lower():
            continue
        pt = a.get("pt") or r["pt"]
        exp = pt_expiry(pt, get)
        if exp is None or not EXP_LO <= exp < EXP_HI:
            continue
        m = meta.get(r["market"])
        if m and m.get("protocol"):
            issuer, isrc = m["protocol"], "list protocol"
        elif r["asset"].lower() in proto:
            issuer, isrc = proto[r["asset"].lower()], "listed market of the same asset"
        else:
            issuer, isrc = "token:" + (a.get("yield_symbol") or r["asset"]).lower(), "yield token"
        keep.append({
            "market": r["market"], "listed": r["listed"], "hist_status": r["hist_status"],
            "hist_message": r["hist_message"][:60], "flagged": int(r["hist_status"] != "200"), "asset": r["asset"],
            "class_source": source, "issuer": ALIASES.get(issuer.strip().lower(), issuer.strip().lower()),
            "issuer_source": isrc + (" (alias)" if issuer.strip().lower() in ALIASES else ""),
            "known_failure": int(r["asset"].lower() in KNOWN), "sy": a.get("sy", ""), "pt": pt, "yt": a.get("yt", ""),
            "asset_type": a.get("asset_type", ""), "asset_addr": a.get("asset", ""),
            "yield_token": a.get("yield_token", ""), "yield_symbol": a.get("yield_symbol", ""), "expiry_ts": exp,
            "expiry_utc": datetime.fromtimestamp(exp, timezone.utc).strftime("%Y-%m-%d"),
            "created_utc": r["created_utc"],
            "dup_key": f"{r['asset'].lower()}|{datetime.fromtimestamp(exp, timezone.utc):%Y-%m-%d}"})
    merge_shared(keep)
    n = defaultdict(int)
    for k in keep:
        n[k["dup_key"]] += 1
    for k in keep:
        k["dup_n"] = n[k["dup_key"]]
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=UCOLS, lineterminator="\n")
        w.writeheader()
        w.writerows(keep)
    return keep


def merge_shared(keep):
    """One cluster for labels that share a yield token or a case-folded asset name (critic 2, B3): the label with the
    most markets names it. Mechanical, and it only makes clusters larger, which widens the null."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    first = {}
    for k in keep:
        find(k["issuer"])
        for key in ("tok:" + k["yield_token"].lower() if k["yield_token"] else None, "asset:" + k["asset"].lower()):
            if key is None:
                continue
            if key in first:
                parent[find(k["issuer"])] = find(first[key])
            else:
                first[key] = k["issuer"]
    size = defaultdict(int)
    for k in keep:
        size[k["issuer"]] += 1
    groups = defaultdict(list)
    for lab in size:
        groups[find(lab)].append(lab)
    name = {lab: max(g, key=lambda x: (size[x], x)) for g in groups.values() for lab in g}
    for k in keep:
        if name[k["issuer"]] != k["issuer"]:
            k["issuer"], k["issuer_source"] = name[k["issuer"]], k["issuer_source"] + " (merged: shared token or asset)"
    return keep


# ---------------------------------------------------------------- one market
def book_entry(u, rows, unread=False):
    """The book's entry (ts, implied, tvl, how) or None. One position per market: the first day the filter holds.

    A market flagged in the census, or whose history does not come back whole now (`unread`: not 200, or fewer rows
    than `total`), takes the bound instead (critic 2, B2): failing markets are the ones that error, so they must not
    leave the book silently.
    """
    exp = int(u["expiry_ts"])
    if not unread:
        for x in sorted(rows, key=lambda x: x["timestamp"]):
            t = iso_ts(x["timestamp"])
            imp, tvl = float(x.get("impliedApy") or 0.0), float(x.get("tvl") or 0.0)
            if tvl >= TVL_MIN and imp >= IMP_MIN and (exp - t) / DAY >= DTM_MIN:
                return t, imp, tvl, "filter"
    if int(u["flagged"]) or unread:
        t = max(exp - FLAG_DAYS * DAY, iso_ts(u["created_utc"]))
        if (exp - t) / DAY >= DTM_MIN:
            return int(t), FLAG_IMPLIED, None, "flag bound" if int(u["flagged"]) else "bound (history unread)"
    return None


def exit_value(u, get=get_json):
    """Value in USD of one PT redeemed after expiry, in two readings, with the reads behind it.

    v1 (the bound): ratio / I x yield-token price; 0 when previewRedeem reverts, the price is missing, or the SY is
    still paused 30 days after expiry. v2 (generous): the same when it exists, else the protocol's own accounting
    value A x exchangeRate / I.
    """
    exp, sy, yt, tok = int(u["expiry_ts"]), u["sy"], u["yt"], u["yield_token"]
    out = {"exit_status": "", "exit_ts": "", "block": "", "exchange_rate": "", "py_stored": "", "index": "",
           "ratio": "", "p_yield": "", "a_exit": "", "v1": 0.0, "v2": None}
    if not (sy and yt):
        out["exit_status"] = "no SY or YT"
        return out
    sy_dec, tok_dec = decimals(sy, get), decimals(tok, get) if tok else None
    for wait in REDEEM_WAITS:
        t = exp + wait
        b = block_at(t, get)
        if b is None:
            out["exit_status"] = "no block"
            return out
        er, st = exchange_rate_at(sy, b, get), py_index_stored_at(yt, b, get)
        # both reads, or no index (critic 2, B1): one alone is the rule draft 1 rejected, or a lower bound on I
        idx = max(er, st) if er is not None and st is not None else None
        a_t = price_at(u["asset_addr"], t, get)
        out.update(exit_ts=t, block=b, exchange_rate=er, py_stored=st, index=idx, a_exit=a_t)
        if er is not None:   # generous: with no stored index, I = exchangeRate, its lowest value
            out["v2"] = (a_t if a_t is not None else 1.0) * er / (idx or er)
        if is_paused(sy, b, get):
            out["exit_status"] = f"paused at +{wait // 3600}h"
            continue
        ratio = redeem_ratio(sy, tok, b, sy_dec, tok_dec, get) if (tok and sy_dec is not None and
                                                                   tok_dec is not None) else None
        p = price_at(tok, t, get)
        out.update(ratio=ratio, p_yield=p)
        if idx and ratio is not None and p is not None:
            out["v1"] = out["v2"] = ratio / idx * p
            out["exit_status"] = "ok" if wait == REDEEM_WAITS[0] else f"ok at +{wait // 3600}h"
        else:
            out["exit_status"] = ("no yield token" if not tok else "no index" if not idx else
                                  "previewRedeem reverts" if ratio is None else "no price")
        return out
    out["exit_status"] = "paused 30 days"
    return out


def position(u, entry, a0, v, k=1):
    """Return R, promised return R0 and face recovered E for one PT bought at `entry` and worth `v` USD at exit.

    The price uses the days to expiry; the capital is held to the exit read (+1 h, or +7 d or +30 d after a pause).
    """
    t, imp = entry[0], entry[1]
    tau = (int(u["expiry_ts"]) - t) / DAY
    days = (int(u["exit_ts"]) - t) / DAY if str(u.get("exit_ts", "")) not in ("", "None") else tau
    p0 = (1.0 + imp) ** (-tau / 365.0)
    c = 1.0 + k * COST_1X
    a = a0 if a0 else 1.0
    e = v / a
    return {"days": days, "p0": p0, "w": 1.0 / (p0 * c), "r": e / (p0 * c) - 1.0, "r0": 1.0 / (p0 * c) - 1.0,
            "loss": (1.0 - e) / (p0 * c), "e": e}


# ---------------------------------------------------------------- statistics
def y_bp(ps, key="r"):
    d = sum(p["days"] for p in ps)
    return 1e4 * sum(p[key] for p in ps) / d if d else float("nan")


def by_issuer(ps):
    g = defaultdict(list)
    for p in ps:
        g[p["issuer"]].append(p)
    return g


def boot(ps, b=B_BOOT, seed=SEED):
    """Cluster bootstrap by issuer of Y_book; the draws."""
    g = list(by_issuer(ps).values())
    rng = random.Random(seed)
    out = []
    for _ in range(b):
        draw = [p for _ in g for p in g[rng.randrange(len(g))]]
        out.append(y_bp(draw))
    return out


def quantile(xs, q):
    s = sorted(xs)
    i = q * (len(s) - 1)
    lo = math.floor(i)
    return s[lo] + (s[min(lo + 1, len(s) - 1)] - s[lo]) * (i - lo)


def leave_out(ps, n=2):
    """Y_book without the n issuers whose positions sum to the largest returns."""
    g = by_issuer(ps)
    top = sorted(g, key=lambda k: -sum(p["r"] for p in g[k]))[:n]
    return y_bp([p for p in ps if p["issuer"] not in top]), top


def top_trim(ps, n=TRIM):
    return y_bp(sorted(ps, key=lambda p: p["r"])[:-n] if len(ps) > n else [])


def two_sided_trim(ps, n=TRIM):
    s = sorted(ps, key=lambda p: p["r"])
    return y_bp(s[n:-n] if len(s) > 2 * n else [])


def null_model(ps):
    """The failure model fitted on the book: hit share s within a failed issuer, and the severities seen.

    A position is hit when E < 0.9. With no hit in the book, s = 0.5 and L ~ U(0.5, 0.99) (assumed).
    """
    g = by_issuer(ps)
    failed = [v for v in g.values() if any(p["e"] < LOSS_EVENT for p in v)]
    s = (sum(sum(p["e"] < LOSS_EVENT for p in v) / len(v) for v in failed) / len(failed)) if failed else 0.5
    sev = [1.0 - p["e"] for p in ps if p["e"] < LOSS_EVENT]
    return {"issuers": len(g), "failed_issuers": len(failed), "s": s, "severities": sev}


def null_draws(ps, b=B_BOOT, seed=SEED, target=BAR):
    """Y_book simulated under the null that the true yield is `target` (GATES.md gate 1: a threshold calibrated by
    simulation under a dependent null). The book's own positions, issuers, prices and days are kept; each issuer
    fails independently with probability q0, a failed issuer's positions are hit with probability s, and a hit loses
    a severity drawn from those seen (or U(0.5, 0.99)). q0 makes the expected yield equal `target`.
    When q0 > 1 (hits too sparse), s is set to 1 and q0 fitted again. Returns (draws, q0, model); draws is None
    when q0 still falls outside [0, 1], as when the promised yield is below `target`.
    """
    import numpy as np
    m = null_model(ps)
    if not ps:
        return None, None, m
    rng = np.random.default_rng(seed)
    iss = {k: i for i, k in enumerate(by_issuer(ps))}
    idx = np.array([iss[p["issuer"]] for p in ps])
    w = np.array([p["w"] for p in ps])
    d = sum(p["days"] for p in ps)
    r0 = sum(p["r0"] for p in ps)
    sev = np.array(m["severities"]) if m["severities"] else None
    mean_l = float(sev.mean()) if sev is not None else 0.745
    m["s_null"] = m["s"]
    q0 = (1e4 * r0 / d - target) / (1e4 * m["s"] * mean_l * w.sum() / d)
    if q0 > 1.0:   # hits too sparse to reach the bar even if every issuer failed (critic 2, B4): a failed issuer
        m["s_null"] = 1.0   # loses every position, the widest null of this family, and q0 is fitted again
        q0 = (1e4 * r0 / d - target) / (1e4 * mean_l * w.sum() / d)
    if not 0.0 <= q0 <= 1.0:
        return None, q0, m
    fail = rng.random((b, len(iss))) < q0
    hit = fail[:, idx] & (rng.random((b, len(ps))) < m["s_null"])
    lv = sev[rng.integers(0, len(sev), (b, len(ps)))] if sev is not None else rng.uniform(0.5, 0.99, (b, len(ps)))
    draws = 1e4 * (r0 - (hit * lv * w).sum(axis=1)) / d
    return [float(x) for x in draws], q0, m


def decide(y1, null1, y2, null2, top1, l2o1, y_prom):
    """The truth table in the PREREG. PROMISING on the bound reading (v1): above the null's 95th percentile, and the
    top-trimmed and leave-two-issuers-out yields at the bar. CLOSED on the generous reading (v2): below the null's
    5th percentile, or a promised yield (the book with no loss) below the bar. OPEN otherwise.
    """
    thr1 = quantile(null1, 0.95) if null1 else None
    low2 = quantile(null2, 0.05) if null2 else None
    if thr1 is not None and y1 > thr1 and top1 >= BAR and l2o1 >= BAR:
        return "PROMISING", thr1, low2
    if low2 is not None and y2 < low2:
        return "CLOSED", thr1, low2
    if y_prom < BAR:
        return "CLOSED (promised yield below the bar)", thr1, low2
    return "OPEN", thr1, low2


def face_stats(fs):
    """h, L and mean shortfall on face values F (USD per PT against a $1 face)."""
    if not fs:
        return {"n": 0, "h": None, "L": None, "shortfall": None}
    ev = [f for f in fs if f < LOSS_EVENT]
    return {"n": len(fs), "h": len(ev) / len(fs), "L": (sum(1 - f for f in ev) / len(ev)) if ev else 0.0,
            "shortfall": sum(max(0.0, 1 - f) for f in fs) / len(fs)}


def in_book(r):
    """A book position: an entry, on a token accounting asset (type 0). The 6 LP accounting assets (type 1) are out by
    rule (critic 2, B5): their value rides an AMM pool, not an issuer's peg. They stay in markets.csv."""
    return r["entry_ts"] != "" and str(r["asset_type"]) == "0"


def summarise(recs):
    """Everything the PREREG reports, from the per-market records."""
    s = {}
    book = [r for r in recs if in_book(r)]
    for reading in ("v1", "v2"):
        for k in (1, 2, 3):
            ps = [dict(position(r, (r["entry_ts"], r["implied"]), r["a0"], r[reading], k), issuer=r["issuer"],
                       market=r["market"], year=r["expiry_utc"][:4], known=int(r["known_failure"] or 0),
                       flag=r["entry_how"])
                  for r in book]
            s[f"{reading}_{k}x"] = ps
    ps1, ps2 = s["v1_1x"], s["v2_1x"]
    d1, d2 = boot(ps1), boot(ps2)
    n1, q1, m1 = null_draws(ps1)
    n2, q2, m2 = null_draws(ps2)
    l2o, top_issuers = leave_out(ps1)
    y1, y2 = y_bp(ps1), y_bp(ps2)
    verdict, thr1, low2 = decide(y1, n1, y2, n2, top_trim(ps1), l2o, y_bp(ps1, "r0"))
    ev = [p for p in ps1 if p["e"] < LOSS_EVENT]
    out = {
        "verdict": verdict, "n_positions": len(ps1), "n_issuers": len(by_issuer(ps1)),
        "n_flag_bound": sum(p["flag"] == "flag bound" for p in ps1),
        "n_history_unread": sum(p["flag"] == "bound (history unread)" for p in ps1),
        "n_lp_or_untyped_with_entry": sum(1 for r in recs if r["entry_ts"] != "" and not in_book(r)),
        "exit_status_counts": dict(sorted(Counter(r.get("exit_status", "") for r in book).items())),
        "n_a0_missing": sum(1 for r in book if r["a0"] is None),
        "n_index_above_rate": sum(1 for r in book if r.get("py_stored") not in ("", None) and
                                  r.get("exchange_rate") not in ("", None) and r["py_stored"] > r["exchange_rate"]),
        "stale_mark_check": [{"market": r["market"], "p_yield": r.get("p_yield"), "p_yield_7d": r["p_yield_7d"]}
                             for r in book if r.get("p_yield_7d") not in ("", None)],
        "y_book_1x": {"v1": y1, "v2": y2}, "threshold_v1": thr1, "null_low_v2": low2,
        "null_v1": {"q0": q1, "s": m1["s"], "s_null": m1.get("s_null"), "failed_issuers": m1["failed_issuers"],
                    "issuers": m1["issuers"], "n_severities": len(m1["severities"])},
        "null_v2": {"q0": q2, "s": m2["s"], "s_null": m2.get("s_null"), "failed_issuers": m2["failed_issuers"],
                    "issuers": m2["issuers"], "n_severities": len(m2["severities"])},
        "boot_v1": {q: quantile(d1, q) for q in (0.025, 0.05, 0.5, 0.95, 0.975)},
        "boot_v2": {q: quantile(d2, q) for q in (0.025, 0.05, 0.5, 0.95, 0.975)},
        "y_book_by_cost": {f"{r}_{k}x": y_bp(s[f"{r}_{k}x"]) for r in ("v1", "v2") for k in (1, 2, 3)},
        "y_promised_1x": y_bp(ps1, "r0"), "y_loss_1x_v1": y_bp(ps1, "loss"), "y_loss_1x_v2": y_bp(ps2, "loss"),
        "top_trim_v1": top_trim(ps1), "trim_both_v1": two_sided_trim(ps1), "leave_two_out_v1": l2o,
        "leave_two_out_issuers": top_issuers,
        "y_without_flag_bound_v1": y_bp([p for p in ps1 if p["flag"] == "filter"]),
        "y_without_known_v1": y_bp([p for p in ps1 if not p["known"]]),
        "i_bar": (sum(r["implied"] for r in book) / len(ps1)) if ps1 else None,
        "tau_bar_years": (sum(p["days"] for p in ps1) / len(ps1) / 365.0) if ps1 else None,
        "h_book_v1": (len(ev) / len(ps1)) if ps1 else None,
        "L_book_v1": (sum(1 - p["e"] for p in ev) / len(ev)) if ev else 0.0,
        "positions_readings_differ": sum(1 for r in book if r["v1"] != r["v2"]),
        "positions_v2_at_par": sum(1 for r in book if r.get("v2_par")),
        "universe": {"v1": face_stats([r["v1"] for r in recs if r["asset_type"] == "0"]),
                     "v2": face_stats([r["v2"] for r in recs if r["asset_type"] == "0" and r["v2"] is not None])},
        "cash_bp_day": CASH, "bar_bp_day": BAR,
    }
    years = sorted({p["year"] for p in ps1} | {r["expiry_utc"][:4] for r in recs})
    rows = []
    for yr in years:
        p1 = [p for p in ps1 if p["year"] == yr]
        p2 = [p for p in ps2 if p["year"] == yr]
        loss = defaultdict(float)
        for p in p1:
            loss[p["issuer"]] += max(0.0, p["loss"])
        tot = sum(loss.values())
        u = face_stats([r["v1"] for r in recs if r["expiry_utc"][:4] == yr and r["asset_type"] == "0"])
        rows.append({"year": yr, "n_book": len(p1), "y_v1": y_bp(p1), "y_v2": y_bp(p2),
                     "y_promised": y_bp(p1, "r0"), "y_loss_v1": y_bp(p1, "loss"),
                     "top_issuer_loss_share": (max(loss.values()) / tot) if tot > 0 else 0.0,
                     "top_issuer": max(loss, key=loss.get) if tot > 0 else "",
                     "n_universe": u["n"], "h_universe_v1": u["h"], "L_universe_v1": u["L"]})
    return out, rows


# ---------------------------------------------------------------- the run
MCOLS = ["market", "issuer", "asset", "known_failure", "listed", "flagged", "asset_type", "expiry_utc", "expiry_ts",
         "hist_status",
         "hist_rows", "hist_total", "entry_how", "entry_ts", "implied", "tvl", "a0", "exit_status", "exit_ts", "block",
         "exchange_rate", "py_stored", "index", "ratio", "p_yield", "a_exit", "v1", "v2", "v2_par", "p_yield_7d"]


def market_record(u, get):
    status, msg, rows, total = history(u["market"], get)
    entry = book_entry(u, rows, unread=status != 200 or len(rows) < max(total, 1))   # an empty history too
    rec = {k: u.get(k, "") for k in ("market", "issuer", "asset", "known_failure", "listed", "flagged", "asset_type",
                                     "expiry_utc", "expiry_ts")}
    rec.update(hist_status=status, hist_rows=len(rows), hist_total=total, entry_how="", entry_ts="", implied="",
               tvl="", a0="")
    if entry:
        rec.update(entry_ts=entry[0], implied=entry[1], tvl=entry[2] if entry[2] is not None else "",
                   entry_how=entry[3], a0=price_at(u["asset_addr"], entry[0], get))
    rec.update(exit_value(u, get))
    rec["p_yield_7d"] = ""
    a0 = rec["a0"] if rec["a0"] not in ("", None) else 1.0
    if entry and rec["exit_status"] == "ok" and rec["v1"] / a0 < LOSS_EVENT:   # a hit: is the +1 h mark stale?
        rec["p_yield_7d"] = price_at(u["yield_token"], int(rec["exit_ts"]) + 7 * 86400, get)
    return rec


def check_hashes(prereg):
    text = Path(prereg).read_text(encoding="utf-8")
    pairs = re.findall(r"\|\s*`([^`]+)`\s*\|\s*([0-9a-f]{64})\s*\|", text)
    if not pairs:
        raise SystemExit("no input hashes in the PREREG")
    for path, digest in pairs:
        got = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"{path} changed since the freeze: {got} != {digest}")
    return pairs


def start_read(res):
    res.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(res / ".read_started", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise SystemExit("results/.read_started exists: this lane runs once (use resume after a stop)")


def compute(lane, get):
    res = lane / "results"
    with open(lane / "universe.csv") as f:
        uni = list(csv.DictReader(f))
    recs = []
    for i, u in enumerate(uni):
        recs.append(market_record(u, get))
        if i % 25 == 0:
            print(f"{i}/{len(uni)} {u['market']} {u['asset']}", flush=True)
    for r in recs:
        r["a0"] = r["a0"] if r["a0"] not in ("", None) else None
        r["v2_par"] = int(r["v2"] is None)
        if r["v2"] is None:   # nothing on chain could be read: the generous reading keeps the promise, par
            r["v2"] = 1.0
    with open(res / "markets.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MCOLS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(recs)
    out, rows = summarise(recs)
    with open(res / "by_year.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (res / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out[k] for k in ("verdict", "n_positions", "y_book_1x", "threshold_v1", "null_low_v2")},
                     default=str))
    return out


def run(lane=LANE, resume=False, get=get_json):
    prereg = lane / "PREREG.md"
    if not prereg.exists():
        raise SystemExit("R549 is not frozen: experiments/pendle_pt_v1/PREREG.md does not exist (DRAFT.md is a draft)")
    from lab.prereg import verify
    verify(prereg)
    check_hashes(prereg)
    res = lane / "results"
    if resume:
        if not (res / ".read_started").exists() or (res / "summary.json").exists():
            raise SystemExit("resume continues a started run that has no summary yet")
    else:
        start_read(res)
    return compute(lane, cached(get, res / "raw"))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["universe"] and len(args) == 5:
        u = build_universe(Path(args[1]), Path(args[2]), Path(args[3]), Path(args[4]))
        print(f"universe: {len(u)} markets, {sum(int(x['flagged']) for x in u)} flagged, "
              f"{len({x['issuer'] for x in u})} issuers")
    elif args == ["run"]:
        run()
    elif args == ["resume"]:
        run(resume=True)
    else:
        print(__doc__)
