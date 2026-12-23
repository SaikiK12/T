"""Weekly discovery machine (RADAR2, wave 11, 2026-12-23): machinery changes, redeemable discounts, dYdX wind-downs.

Mounted as `scripts/radar.py machinery` (like `announce`), and runnable alone. Three steps, each fails soft:

- `machinery`: refetches CHANGELOG's sources (research/discovery/changelog_20261223.csv, through
  scripts/market_changelog.py get_source()), the governance feeds (Discourse latest.json of governance.aave.com,
  research.lido.fi, dydx.forum), DefiLlama's protocol and yield-pool lists, CoinGecko's derivatives-exchange list and
  Kraken's Futures instruments; hashes each one and diffs it against research/discovery/radar/machinery_state.json.
  Each new or changed item gets MENDELEEV's mechanism x location cell: CHANGELOG's own mechanism column for its rows,
  scripts/edge_table.py classify() and locate() for new feed items (imported, not copied). An item is a **new
  instance** when its payer row passes at least 20% of its decided rounds (research/discovery/edge_rounds.csv), no
  registry method names it, and the owner reaches both sides.
- `redeemable` (M1218, docs/reviews/price_of_waiting_20261223.md): executable quotes of 1 ETH into stETH (Curve),
  weETH (Curve), ezETH and rsETH (Balancer V2 queryBatchSwap) by eth_call on a free public RPC, the on-chain
  redemption rates, the stated wait W (Lido's withdrawal-time API; 7 days for the LRTs, the PREREG's definition), and
  WAITPRICE's frozen entry rule lab.waitprice.entry_signal(d, W, 0.679, cost, f, 0.593, 1.5) with f = 0 (Hyperliquid
  funding is reserved, research/discovery/radar/denylist.csv). Every quote passes radar.guard() first.
- `winddown` (docs/reviews/dydx_winddown_20261223.md): dYdX proposals in their voting period that move a clob pair to
  STATUS_FINAL_SETTLEMENT, and the markets they name. No book, no price.

Writes (default research/discovery/radar/, or --out DIR for a dry run): machinery_state.json, machinery.json (the run
record), the `machinery` and `redeemable` keys of alarms.json (schema radar-alarms/1; `strategies` is never touched,
so lab/allocator.py radar_caps() reads the same thing) and the French section "Nouvelles pistes de la semaine" at the
end of <YYYY-MM-DD>.md. At most 2 requests a second per host, 20 s timeouts. A monitor, not a test: no round id, no
lane, no decision, no order, no key.

usage: python scripts/radar.py machinery [--steps machinery,redeemable,winddown] [--budget 600] [--out DIR]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import edge_table  # noqa: E402  (MENDELEEV: classify(), locate(), rates(), MECHS)
import market_changelog as mc  # noqa: E402  (CHANGELOG: sources, get_source(), TAXONOMY)
from lab import waitprice as wp  # noqa: E402  (WAITPRICE: entry_signal(), capture_bp(), selector())

OUT = ROOT / "research" / "discovery" / "radar"
STATE_NAME, RUN_NAME, ALARMS_NAME = "machinery_state.json", "machinery.json", "alarms.json"
EDGE_ROUNDS = ROOT / "research" / "discovery" / "edge_rounds.csv"
METHODS = ROOT / "registry" / "methods.csv"
VENUES = OUT / "venues.csv"
SCHEMA = "radar-machinery/1"
MIN_GAP_S = 0.5           # at most 2 requests a second per host (shared with market_changelog's 1 s gap)
TIMEOUT_S = 20.0
NEW_DAYS = 7              # first run without state: an item dated within the last week is new
ROW_PASS_MIN = 0.20       # a new instance needs a payer row passing >= 20% of its decided rounds
POOL_TVL_MIN = 10e6       # yield pools tracked: TVL >= 10 M USD
PROTOCOL_TVL_MIN = 1e6    # protocols tracked: TVL >= 1 M USD (below that no ticket of the owner fits)
MAX_LIST = 25             # report lines per list

# CHANGELOG's mechanism terms (scripts/market_changelog.py TAXONOMY) -> MENDELEEV's row keys (scripts/edge_table.py).
TAX2MECH = {"financing": "financing", "liquidity provision": "liquidity", "insurance": "insurance",
            "forced flow": "forced", "rule artefact": "design", "segmentation": "segment", "incentive": "incentive",
            "protocol cash flow": "protocol", "liquidity-for-time": "time",
            "collateral transformation": "collateral", "credit and depeg": "credit",
            "information and speed": "info", "behavioural": "behaviour", "classic risk premia": "classic"}

FORUMS = {"aave": "https://governance.aave.com/latest.json", "lido": "https://research.lido.fi/latest.json",
          "dydx": "https://dydx.forum/latest.json"}
FORUM_CONTEXT = {"aave": ("Aave", "Aave lending market"), "lido": ("Lido", "Lido stETH"),
                 "dydx": ("dYdX", "dYdX perp DEX")}   # coverage fallback, location context (not the mechanism)
LLAMA_PROTOCOLS = "https://api.llama.fi/protocols"
LLAMA_POOLS = "https://yields.llama.fi/pools"
GECKO_DERIV = "https://api.coingecko.com/api/v3/derivatives/exchanges/list"
KRAKEN_INSTR = "https://futures.kraken.com/derivatives/api/v3/instruments"
DYDX_VOTING = ("https://dydx-rest.publicnode.com/cosmos/gov/v1/proposals"
               "?proposal_status=PROPOSAL_STATUS_VOTING_PERIOD&pagination.limit=100")
WATCH_CATEGORIES = {"Derivatives", "Liquid Staking", "Liquid Restaking", "Restaking", "Basis Trading", "Yield",
                    "RWA", "CDP", "Lending", "Synthetics", "Options", "Insurance", "Launchpad", "Yield Aggregator",
                    "Leveraged Farming", "Prediction Market", "Onchain Capital Allocator", "Risk Curators"}
KYC = re.compile(r"\b(?:KYC|permissioned|institutional[- ]only|accredited|qualified (?:investors?|purchasers?))\b",
                 re.I)
STOCKY = re.compile(r"equit|stock|pre-?ipo|xstock|tokeni[sz]ed", re.I)
GOV_TAGS = {"ARFC", "AIP", "TEMP", "CHECK", "LIP", "DIP", "DRC", "DCR", "ARC", "LGP", "EIP", "RFC", "TBC", "DAO",
            "FAQ", "USD", "ETH", "BTC", "USDC", "USDT", "WETH", "WBTC", "DAI", "EUR", "API", "TVL", "APY", "APR"}
COMMON_TOKENS = GOV_TAGS | {"USDS", "SOL", "STETH", "WSTETH", "BNB", "ARB", "OP", "EURC", "USDE"}

# ---- redeemable markets (M1218) ----
RPCS = ("https://ethereum-rpc.publicnode.com", "https://cloudflare-eth.com")
WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
BAL_VAULT = "0xBA12222222228d8Ba445958a75a0704d566BF2C8"
CHAINLINK_ETH_USD = "0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419"
LIDO_WAIT = "https://wq-api.lido.fi/v2/request-time/calculate?amount={amount}"
QUEUE_URL = mc.QUEUE_URL
GAS_URL = "https://api.growthepie.com/v1/metrics/chains/ethereum/txcosts.json"
TOKENS = {"stETH": "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84", "weETH": "0xCd5fE23C85820F7B72D0926FC9b05b43E359b7ee",
          "ezETH": "0xbf5495Efe5DB9ce00f80364C8B423567e58d2110", "rsETH": "0xA1290d69c65A6Fe4DF752f95823fae25cB99e5A7"}
# Exit markets WAITPRICE named (docs/reviews/price_of_waiting_20261223.md, M1218); pool ids verified on-chain
# 2026-12-23 (Curve coins(i), Balancer getPoolTokens). Buy side: 1 ETH (or WETH) in, tokens out.
MARKETS = (
    {"asset": "stETH", "venue": "curve", "kind": "curve", "pool": "0xDC24316b9AE028F1497c275EB9192a3Ea0f67022",
     "i": 0, "j": 1, "label": "Curve ETH/stETH"},
    {"asset": "stETH", "venue": "curve", "kind": "curve", "pool": "0x21E27a5E5513D6e65C4f830167390997aA84843a",
     "i": 0, "j": 1, "label": "Curve stETH-ng"},
    {"asset": "weETH", "venue": "curve", "kind": "curve", "pool": "0xDB74dfDD3BB46bE8Ce6C33dC9D82777BCFc3dEd5",
     "i": 0, "j": 1, "label": "Curve weETH/WETH-ng"},
    {"asset": "ezETH", "venue": "balancer", "kind": "balancer_v2",
     "pool": "0x596192bb6e41802428ac943d2f1476c1af25cc0e000000000000000000000659", "label": "Balancer V2 ezETH/WETH"},
    {"asset": "rsETH", "venue": "balancer", "kind": "balancer_v2",
     "pool": "0x58aadfb1afac0ad7fca1148f3cde6aedf5236b6d00000000000000000000067f", "label": "Balancer V2 rsETH/WETH"},
)
RATES = {"stETH": None,                                                     # rebasing: 1 stETH redeems 1 ETH
         "weETH": (TOKENS["weETH"], "getRate()"),                           # ether.fi
         "ezETH": ("0x387dBc0fB00b26fb085aa658527D5BE98302c84C", "getRate()"),  # Renzo rate provider
         "rsETH": ("0x349A73444b1a310BAe67ef67973022020d70020d", "rsETHPrice()")}  # Kelp LRTOracle
LRT_WAIT_DAYS = 7.0       # PREREG x_waitprice_v1 'LRT stated wait 7 days'; 14 = EigenLayer minimum delay (stress)
LRT_WAIT_STRESS = 14.0
HURDLE = 0.679            # bp/day of capital: Livret A 1.70% tax-free over (1 - 0.314) (PREREG T2)
HAZARD = 0.593            # bp/day of notional (PREREG T2)
K_CAPITAL = 1.5           # capital per notional: token + perp margin at L 2
FIXED_COST_BP = 12.0      # 2 x 5.5 bp perp + 1 bp DEX slippage
GAS_TX = 10               # transactions per trade, PREREG: 10 x median L1 tx over the ticket
TICKET_USD = 10_000.0
MIN_DEPTH = 10.0          # tokens of each side a pool must hold for its quote to count as executable


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- fetching (throttle shared with market_changelog)
class Budget(Exception):
    pass


DEADLINE = [None]


def _wait(host: str, gap: float = MIN_GAP_S) -> None:
    if DEADLINE[0] and time.monotonic() > DEADLINE[0]:
        raise Budget("time budget spent")
    w = gap - (time.monotonic() - mc._last.get(host, -1e9))
    if w > 0:
        time.sleep(w)
    mc._last[host] = time.monotonic()


def http(url: str, payload=None, tries: int = 2) -> tuple[int | str, bytes]:
    """GET (or POST JSON) with the shared per-host throttle; returns (status, body), never raises on HTTP errors."""
    host = urlparse(url).netloc
    status: int | str = "none"
    for i in range(tries):
        _wait(host)
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data, {"User-Agent": mc.UA, "Accept": "application/json, */*",
                                                 **({"Content-Type": "application/json"} if data else {})})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            status = e.code
            if e.code != 429 and e.code < 500:
                return status, b""
            time.sleep(10 * (i + 1) if e.code == 429 else 2)
        except Exception as e:  # network failure: recorded, never raised
            status = type(e).__name__
    return status, b""


def get_source(url: str):
    if DEADLINE[0] and time.monotonic() > DEADLINE[0]:
        raise Budget("time budget spent")
    return mc.get_source(url)


# ---------------------------------------------------------------- hashing and diffing (known answers in tests)
def body_text(body: bytes) -> tuple[str, str]:
    """(kind, normalised text) of a body: JSON re-dumped with sorted keys, HTML reduced to its visible text
    (radar_announce.page_text), anything else with whitespace collapsed."""
    import radar_announce
    s = body.decode("utf-8", errors="replace")
    try:
        return "json", json.dumps(json.loads(s), sort_keys=True, separators=(",", ":"))
    except ValueError:
        pass
    head = s[:2000].lower()
    if "<html" in head or "<!doctype html" in head:
        return "html", radar_announce.page_text(s)
    return "text", re.sub(r"\s+", " ", s).strip()


def page_entry(status, body: bytes, now: str) -> dict:
    ok = bool(body) and str(status).startswith("200")
    e = {"status": str(status), "fetched_utc": now, "bytes": len(body)}
    if ok:
        kind, text = body_text(body)
        e.update(sha256=mc.sha256(body), text_sha256=mc.sha256(text.encode()), kind=kind)
    return e


def page_status(prev: dict | None, cur: dict) -> str:
    """'error' (no body this week), 'baseline' (never hashed), 'same' or 'changed' (normalised text hash)."""
    if not cur.get("text_sha256"):
        return "error"
    if not prev or not prev.get("text_sha256"):
        return "baseline"
    return "same" if prev["text_sha256"] == cur["text_sha256"] else "changed"


def carry_page(prev: dict | None, cur: dict) -> dict:
    """State kept for a page: this week's entry, or last week's hashes when this week's fetch failed (so one
    failed week does not turn into a false 'changed' the week after)."""
    if cur.get("text_sha256") or not prev:
        return cur
    return {**prev, "last_error": cur["status"], "last_error_utc": cur["fetched_utc"]}


def new_items(prev_ids, items: list[dict], now: datetime, days: int = NEW_DAYS, since: datetime | None = None):
    """Items not in last week's id list; a dated item must also be dated after the previous run less one day (a
    Discourse topic bumped back into 'latest', or a protocol moved into a watched category, is not new). Without a
    previous list (first run), only items dated within `days`."""
    if prev_ids is None:
        lo = now - timedelta(days=days)
        return [it for it in items if it.get("date_dt") and it["date_dt"] >= lo]
    seen = set(prev_ids)
    lo = since - timedelta(days=1) if since else None
    return [it for it in items if it["id"] not in seen and not (lo and it.get("date_dt") and it["date_dt"] < lo)]


# ---------------------------------------------------------------- list parsers (malformed body -> ValueError)
def _dt(x):
    if x in (None, ""):
        return None
    if isinstance(x, (int, float)):
        return datetime.fromtimestamp(x / 1000 if x > 1e11 else x, tz=timezone.utc)
    try:
        return datetime.fromisoformat(str(x).replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def _json(body: bytes):
    if not body:
        raise ValueError("empty body")
    return json.loads(body.decode("utf-8", errors="replace"))


def parse_protocols(body: bytes) -> list[dict]:
    d = _json(body)
    if not isinstance(d, list):
        raise ValueError("DefiLlama protocols: not a list")
    out = []
    for p in d:
        if (not isinstance(p, dict) or not p.get("slug") or p.get("category") not in WATCH_CATEGORIES
                or not isinstance(p.get("tvl") or 0, (int, float)) or (p.get("tvl") or 0) < PROTOCOL_TVL_MIN):
            continue
        desc = str(p.get("description") or "")[:300]
        out.append({"id": p["slug"], "title": f"{p.get('name')} ({p.get('category')}; {', '.join(p.get('chains') or [])[:60]})",
                    "url": f"https://defillama.com/protocol/{p['slug']}", "date_dt": _dt(p.get("listedAt")),
                    "text": f"{p.get('name')}. {p.get('category')}. {desc}", "keys": [str(p.get("name") or ""), p["slug"]],
                    "reach": "none" if KYC.search(desc) else "both",
                    "reach_basis": "KYC or permissioned in the description" if KYC.search(desc)
                    else "assumed: non-custodial DeFi, hedge on Hyperliquid or Kraken"})
    return out


def _pool_keys(project: str, symbol: str) -> list[str]:
    toks = [t for t in re.split(r"[-_/ ]+", symbol or "") if len(t) >= 3 and t.upper() not in COMMON_TOKENS]
    return [project] + toks


def parse_pools(body: bytes) -> list[dict]:
    d = _json(body)
    rows = d.get("data") if isinstance(d, dict) else None
    if not isinstance(rows, list):
        raise ValueError("DefiLlama pools: no data list")
    out = []
    for p in rows:
        if not isinstance(p, dict) or not p.get("pool") or (p.get("tvlUsd") or 0) < POOL_TVL_MIN:
            continue
        meta = str(p.get("poolMeta") or "")
        out.append({"id": p["pool"], "title": f"{p.get('project')} {p.get('symbol')} on {p.get('chain')}"
                    f" (TVL {p['tvlUsd'] / 1e6:.0f} M USD{'; ' + meta if meta else ''})",
                    "url": f"https://defillama.com/yields/pool/{p['pool']}", "date_dt": None,
                    "text": f"{p.get('project')} {p.get('symbol')} {meta} {p.get('chain')} yield pool",
                    "keys": _pool_keys(str(p.get("project") or ""), str(p.get("symbol") or "")),
                    "reach": "none" if KYC.search(meta) else "both",
                    "reach_basis": "assumed: non-custodial DeFi pool"})
    return out


def _venue_access() -> dict:
    if not VENUES.exists():
        return {}
    with open(VENUES, newline="") as f:
        return {r["venue"].split()[0].lower(): r.get("france_eea_access", "") for r in csv.DictReader(f)}


def parse_gecko(body: bytes, access: dict | None = None) -> list[dict]:
    d = _json(body)
    if not isinstance(d, list):
        raise ValueError("CoinGecko derivatives list: not a list")
    access = access if access is not None else _venue_access()
    out = []
    for x in d:
        if not isinstance(x, dict) or not x.get("id"):
            continue
        acc = access.get(str(x.get("name") or "").split()[0].lower(), "")
        reach = "both" if acc.startswith("yes") else ("none" if acc.startswith("no") else "check")
        out.append({"id": x["id"], "title": f"{x.get('name')} (new derivatives venue on CoinGecko)",
                    "url": f"https://www.coingecko.com/en/exchanges/{x['id']}", "date_dt": None,
                    "text": f"{x.get('name')} perp futures derivatives exchange listing", "keys": [str(x.get("name") or ""), x["id"]],
                    "reach": reach, "reach_basis": f"venues.csv: {acc}" if acc else "not in venues.csv: terms unchecked"})
    return out


def parse_kraken(body: bytes) -> list[dict]:
    d = _json(body)
    ins = d.get("instruments") if isinstance(d, dict) else None
    if not isinstance(ins, list):
        raise ValueError("Kraken instruments: no instruments list")
    out = []
    for x in ins:
        sym = x.get("symbol") if isinstance(x, dict) else None
        if not sym or not x.get("tradeable", True) or not re.match(r"P[FI]_", sym):
            continue                                     # perps only: dated FF_/FI_ expiries roll every week
        cat = " ".join(str(x.get(k) or "") for k in ("category", "tags", "type"))
        base = re.sub(r"^(PF|PI|FF|FI)_|USD$|_\d+$", "", sym)
        stocky = bool(STOCKY.search(cat))
        out.append({"id": sym, "title": f"Kraken Futures {sym} ({cat.strip()[:60]})",
                    "url": "https://futures.kraken.com/trade/futures/" + sym, "date_dt": _dt(x.get("openingDate")),
                    "text": f"Kraken perp {sym} {cat} listing" + (" tokenized stock" if stocky else ""),
                    "keys": [base, base[:-1] if stocky and base.endswith("X") else base],
                    "reach": "check" if stocky else "both",
                    "reach_basis": "EEA eligibility of Kraken's stock perps unverified (CHANGELOG open question)"
                    if stocky else "Kraken EEA perp, hedge on Hyperliquid"})
    return out


_TICK = re.compile(r"\b[a-z]{0,3}[A-Z]{2,}[A-Za-z0-9]*\b")


def parse_discourse(forum: str, body: bytes) -> list[dict]:
    d = _json(body)
    topics = (d.get("topic_list") or {}).get("topics") if isinstance(d, dict) else None
    if not isinstance(topics, list):
        raise ValueError(f"{forum} forum: no topic_list")
    host = urlparse(FORUMS[forum]).netloc
    out = []
    for t in topics:
        if not isinstance(t, dict) or "id" not in t:
            continue
        title = str(t.get("title") or "")
        keys = [k for k in dict.fromkeys(_TICK.findall(title)) if k.upper() not in GOV_TAGS]
        name, context = FORUM_CONTEXT[forum]
        out.append({"id": f"{forum}:{t['id']}", "title": f"{forum} forum: {title[:140]}",
                    "url": f"https://{host}/t/{t.get('slug', 'topic')}/{t['id']}", "date_dt": _dt(t.get("created_at")),
                    "text": title, "loc_text": f"{title} {context}", "keys": keys or [name], "reach": "both",
                    "reach_basis": f"DeFi governance ({forum}): non-custodial"})
    return out


LISTS = {"defillama_protocols": (LLAMA_PROTOCOLS, parse_protocols),
         "defillama_pools": (LLAMA_POOLS, parse_pools),
         "coingecko_derivatives": (GECKO_DERIV, parse_gecko),
         "kraken_instruments": (KRAKEN_INSTR, parse_kraken)}
LISTS.update({f"forum_{k}": (u, (lambda b, k=k: parse_discourse(k, b))) for k, u in FORUMS.items()})


# ---------------------------------------------------------------- classification and the new-instance flag
def row_rates(round_rows) -> dict:
    """{mechanism: (passes, decided, rate or None)} from edge_rounds.csv rows (edge_table.rates, PARTIAL = non-pass)."""
    out = {}
    for mech, c in edge_table.rates(round_rows, "mechanism").items():
        n = c["PASS"] + c["PARTIAL"] + c["FAIL"]
        out[mech] = (c["PASS"], n, c["PASS"] / n if n else None)
    return out


def changelog_cell(row: dict) -> tuple[str, str, str]:
    """(mechanism, location, rule) of a CHANGELOG row: its first mechanism term, MENDELEEV's locate() on its text."""
    first = (row.get("mechanism") or "").split(";")[0].strip()
    mech = TAX2MECH.get(first, "none")
    loc, _, lrule = edge_table.locate(f"{row.get('venue', '')} {row.get('category', '')} {row.get('change', '')}")
    return mech, loc, f"changelog:{first or 'none'}; {lrule}"


def changelog_reach(text: str) -> str:
    t = (text or "").strip().lower()
    for word, out in (("both", "both"), ("mostly both", "both"), ("partial", "partial"), ("none", "none"),
                      ("one side", "one side"), ("hazard", "hazard")):
        if t.startswith(word):
            return out
    return "check"


def load_methods(path=METHODS) -> list[tuple[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return [(r["id"], f"{r.get('method', '')} {r.get('data_held', '')}") for r in csv.DictReader(f)]


def covered_by(keys, methods) -> list[str]:
    """Method ids whose text names any key as a whole word (case-insensitive; keys under 3 characters ignored)."""
    pats = [re.compile(r"(?<![A-Za-z0-9])" + re.escape(k) + r"(?![A-Za-z0-9])", re.I)
            for k in dict.fromkeys(k.strip() for k in keys) if len(k.strip()) >= 3]
    return [mid for mid, text in methods if any(p.search(text) for p in pats)]


def assess(item: dict, rates: dict, methods) -> dict:
    """Add the cell, the payer row's pass rate, the covering methods and the new-instance flag to an item."""
    if "mechanism" not in item:
        mech, mrule = edge_table.classify(item.get("text", ""))
        loc, _, lrule = edge_table.locate(item.get("loc_text") or item.get("text", ""))
        item.update(mechanism=mech, location=loc, cell_rule=f"{mrule}; {lrule}")
    k, n, r = rates.get(item["mechanism"], (0, 0, None))
    item["row_pass"] = f"{k}/{n}"
    item["row_rate"] = round(r, 3) if r is not None else None
    if "covered_by" not in item:
        item["covered_by"] = covered_by(item.get("keys", []), methods)[:8]
    reasons = []
    if r is None or r < ROW_PASS_MIN:
        reasons.append(f"payer row {item['mechanism']} {item['row_pass']} below {ROW_PASS_MIN:.0%}")
    if item["covered_by"]:
        reasons.append("covered by " + " ".join(item["covered_by"][:4]))
    if item.get("reach") != "both":
        reasons.append(f"reach {item.get('reach')}")
    item["new_instance"] = not reasons
    item["why_not"] = reasons
    return item


def _public(it: dict) -> dict:
    return {k: (v.strftime("%Y-%m-%dT%H:%M:%SZ") if isinstance(v, datetime) else v)
            for k, v in it.items() if k not in ("text", "loc_text")}


def run_machinery(prev: dict | None, now_dt: datetime, rates: dict, methods) -> tuple[dict, dict]:
    now = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    prev = prev or {}
    state = {"schema": SCHEMA, "run_utc": now, "pages": {}, "lists": {}}
    rec = {"run_utc": now, "pages": {"fetched": 0, "baseline": 0, "same": 0, "changed": 0, "error": 0},
           "changed": [], "new": [], "errors": [], "lists": {}}
    rows = mc.read_rows()
    by_url: dict[str, list[dict]] = {}
    for r in rows:
        if r["source_url"].startswith("http"):
            by_url.setdefault(r["source_url"].strip(), []).append(r)
    for url, crow in by_url.items():
        try:
            status, body, via = get_source(url)
        except Budget:
            rec["errors"].append({"source": url, "error": "time budget spent"})
            if url in prev.get("pages", {}):
                state["pages"][url] = prev["pages"][url]
            continue
        cur = page_entry(status, body, now)
        cur["read_url"] = via
        old = prev.get("pages", {}).get(url)
        st = page_status(old, cur)
        state["pages"][url] = carry_page(old, cur)
        rec["pages"]["fetched"] += 1
        rec["pages"][st] += 1
        if st == "error":
            rec["errors"].append({"source": url, "error": f"HTTP {status}"})
        if st != "changed":
            continue
        r0 = crow[0]
        mech, loc, rule = changelog_cell(r0)
        ids = sorted({i for r in crow for i in mc._ID.findall(f"{r['lab_coverage']} {r['candidate']}") if i.startswith("M")})
        covered = ids or (["CHANGELOG:" + r0["coverage_status"]] if r0["coverage_status"] in ("covered", "partial") else [])
        it = {"source": "changelog", "id": ",".join(r["cid"] for r in crow), "title": r0["change"][:140],
              "url": url, "sha256": cur.get("sha256", ""), "mechanism": mech, "location": loc, "cell_rule": rule,
              "covered_by": covered, "reach": changelog_reach(r0["owner_reach"]), "reach_basis": "CHANGELOG owner_reach"}
        rec["changed"].append(_public(assess(it, rates, methods)))
    for name, (url, parser) in LISTS.items():
        old = prev.get("lists", {}).get(name)
        try:
            status, body = http(url)
        except Budget:
            rec["errors"].append({"source": url, "error": "time budget spent"})
            if old:
                state["lists"][name] = old
            continue
        sha = mc.sha256(body) if body else ""
        try:
            if not str(status).startswith("200"):
                raise ValueError(f"HTTP {status}")
            items = parser(body)
        except ValueError as e:
            rec["errors"].append({"source": url, "error": str(e)[:160]})
            rec["lists"][name] = {"url": url, "status": str(status), "error": str(e)[:160]}
            if old:
                state["lists"][name] = old             # keep last week's ids: a bad week flags nothing next week
            continue
        fresh = new_items(old["ids"] if old else None, items, now_dt, since=_dt(prev.get("run_utc")))
        state["lists"][name] = {"url": url, "fetched_utc": now, "sha256": sha, "ids": sorted(it["id"] for it in items)}
        rec["lists"][name] = {"url": url, "status": str(status), "sha256": sha, "items": len(items), "new": len(fresh),
                              "baseline": old is None}
        for it in fresh:
            it.update(source=name, sha256=sha)
            rec["new"].append(_public(assess(it, rates, methods)))
    rec["new_instances"] = [x for x in rec["changed"] + rec["new"] if x["new_instance"]]
    return state, rec


# ---------------------------------------------------------------- redeemable-asset discounts (M1218)
def threshold_bp_day(wait_days: float, cost_bp: float, funding_bp_day: float = 0.0) -> float:
    """d/W above which lab.waitprice.entry_signal fires: hurdle x k + cost / W - f + h (bp per day of waiting)."""
    return HURDLE * K_CAPITAL + cost_bp / wait_days - funding_bp_day + HAZARD


def discount_check(q_tokens_per_eth: float, rate: float, wait_days: float, cost_bp: float,
                   funding_bp_day: float = 0.0) -> dict:
    """d = 1e4 (q x rate - 1) bp of notional (positive: the token is cheap), d/W, the frozen threshold and the level."""
    d = wp.capture_bp(q_tokens_per_eth, rate)
    thr = threshold_bp_day(wait_days, cost_bp, funding_bp_day)
    fire = wp.entry_signal(d, wait_days, HURDLE, cost_bp, funding_bp_day, HAZARD, K_CAPITAL)
    return {"d_bp": round(d, 2), "W_days": round(wait_days, 2), "d_over_W": round(d / wait_days, 3),
            "threshold_bp_day": round(thr, 3), "level": "ALARM" if fire else "OK"}


def gas_cost_bp(median_tx_usd: float, n_tx: int = GAS_TX, ticket_usd: float = TICKET_USD) -> float:
    return 1e4 * n_tx * median_tx_usd / ticket_usd


def _word(x: int) -> str:
    return "%064x" % x


def _addr(a: str) -> str:
    return "0" * 24 + a.lower().replace("0x", "").rjust(40, "0")


def enc_get_dy(i: int, j: int, dx: int) -> str:
    return wp.selector("get_dy(int128,int128,uint256)") + _word(i) + _word(j) + _word(dx)


QBS_SIG = "queryBatchSwap(uint8,(bytes32,uint256,uint256,uint256,bytes)[],address[],(address,bool,address,bool))"


def enc_query_batch_swap(pool_id: str, asset_in: str, asset_out: str, amount: int) -> str:
    """Balancer V2 Vault queryBatchSwap(GIVEN_IN, [one step], [asset_in, asset_out], funds), ABI-encoded."""
    pid = pool_id.lower().replace("0x", "").rjust(64, "0")
    head = _word(0) + _word(0xE0) + _word(0x1E0) + _addr("0x0") + _word(0) + _addr("0x0") + _word(0)
    swaps = _word(1) + _word(0x20) + pid + _word(0) + _word(1) + _word(amount) + _word(0xA0) + _word(0)
    assets = _word(2) + _addr(asset_in) + _addr(asset_out)
    return wp.selector(QBS_SIG) + head + swaps + assets


def _words(hexstr: str) -> list[int]:
    h = (hexstr or "").replace("0x", "")
    if not h or len(h) % 64:
        raise ValueError(f"bad ABI result ({len(h)} hex chars)")
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


def _signed(x: int) -> int:
    return x - (1 << 256) if x >= 1 << 255 else x


def dec_uint(hexstr: str) -> int:
    return _words(hexstr)[0]


def dec_int_array(hexstr: str) -> list[int]:
    w = _words(hexstr)
    off = w[0] // 32
    n = w[off]
    return [_signed(v) for v in w[off + 1:off + 1 + n]]


def dec_pool_tokens(hexstr: str) -> tuple[list[str], list[int]]:
    """Balancer getPoolTokens -> (token addresses lower case, balances)."""
    w = _words(hexstr)
    t0, b0 = w[0] // 32, w[1] // 32
    n = w[t0]
    toks = ["0x" + "%040x" % v for v in w[t0 + 1:t0 + 1 + n]]
    return toks, w[b0 + 1:b0 + 1 + w[b0]]


def rpc(calls: list[tuple[str, str]], block: str) -> list[dict]:
    """eth_call batch [(to, data)] at `block` (hex or 'latest'); tries each public RPC; [{'result'} or {'error'}]."""
    payload = [{"jsonrpc": "2.0", "id": i, "method": "eth_call", "params": [{"to": to, "data": data}, block]}
               for i, (to, data) in enumerate(calls)]
    last = None
    for url in RPCS:
        status, body = http(url, payload)
        try:
            res = _json(body)
            if isinstance(res, list):
                got = {r.get("id"): r for r in res}
                return [got.get(i, {"error": "missing"}) for i in range(len(calls))]
            last = f"HTTP {status}: {str(res)[:120]}"
        except ValueError as e:
            last = f"HTTP {status}: {e}"
    return [{"error": last or "no rpc"} for _ in calls]


def block_number() -> tuple[int | None, str]:
    for url in RPCS:
        status, body = http(url, {"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []})
        try:
            return int(_json(body)["result"], 16), url
        except (ValueError, KeyError, TypeError):
            continue
    return None, ""


def lido_wait_days(body: bytes, now_dt: datetime) -> float:
    """Days from now to Lido's stated finalization of a new withdrawal request (wq-api request-time/calculate)."""
    d = _json(body)
    at = _dt((d.get("requestInfo") or {}).get("finalizationAt"))
    if at is None:
        raise ValueError("Lido wait: no requestInfo.finalizationAt")
    return max((at - now_dt).total_seconds() / 86400.0, 0.0)


def queue_model_wait(body: bytes) -> tuple[str, float]:
    """(date, W) of validatorqueue's last row under WAITPRICE's frozen model max(exit_wait, 2) + 1."""
    rows = _json(body)
    last = max((r for r in rows if r.get("exit_wait") is not None), key=lambda r: r["date"])
    return last["date"], wp.predicted_wait_days(last["exit_wait"], lag_days=1.0, floor_days=2.0)


def gas_median_usd(body: bytes) -> tuple[str, float]:
    d = _json(body)["details"]["timeseries"]["daily"]
    if d["types"][:2] != ["unix", "usd"]:
        raise ValueError(f"growthepie: unexpected columns {d['types']}")
    ts, usd = d["data"][-1][:2]
    return datetime.fromtimestamp(ts / 1000, tz=timezone.utc).strftime("%Y-%m-%d"), float(usd)


def run_redeemable(now_dt: datetime, deny_rows=None) -> dict:
    import radar
    day = now_dt.strftime("%Y-%m-%d")
    rec = {"source": "scripts/radar.py machinery (redeemable, M1218)", "generated_utc": utc_now(),
           "rule": "lab.waitprice.entry_signal(d, W, 0.679, cost, f=0, 0.593, 1.5); cost = 12 bp + 10 x median "
                   "L1 tx over 10,000 USD", "funding_bp_day": 0.0,
           "funding_note": "f = 0: the PREREG's Hyperliquid ETH funding is reserved (denylist.csv); the alarm "
                           "fires only when the discount alone pays the hurdle", "inputs": {}, "markets": []}
    rows = deny_rows if deny_rows is not None else radar.load_denylist()
    blk, rpc_url = block_number()
    if blk is None:
        rec["level"] = "ERROR"
        rec["error"] = "no RPC answered eth_blockNumber"
        return rec
    tag = hex(blk)
    rec["inputs"]["block"] = {"number": blk, "rpc": rpc_url}
    # ETH/USD (Chainlink) for the ticket size and gas in bp
    eth_usd = None
    r = rpc([(CHAINLINK_ETH_USD, wp.selector("latestRoundData()"))], tag)[0]
    try:
        w = _words(r["result"])
        eth_usd = w[1] / 1e8
        rec["inputs"]["eth_usd"] = {"value": round(eth_usd, 2), "source": f"Chainlink ETH/USD {CHAINLINK_ETH_USD}",
                                    "updated_utc": datetime.fromtimestamp(w[3], tz=timezone.utc).isoformat()[:19] + "Z"}
    except (KeyError, ValueError, TypeError):
        rec["inputs"]["eth_usd"] = {"error": str(r.get("error"))[:120]}
    status, body = http(GAS_URL)
    try:
        gday, gusd = gas_median_usd(body)
        gas_bp = gas_cost_bp(gusd)
        rec["inputs"]["gas"] = {"median_tx_usd": round(gusd, 4), "day": gday, "gas_bp": round(gas_bp, 3),
                                "url": GAS_URL, "sha256": mc.sha256(body)}
    except (ValueError, KeyError, TypeError, IndexError) as e:
        gas_bp = gas_cost_bp(1.0)                              # fallback: 1 USD a transaction (stated)
        rec["inputs"]["gas"] = {"error": f"HTTP {status}: {str(e)[:100]}", "gas_bp": round(gas_bp, 3),
                                "fallback": "1 USD per transaction"}
    cost = FIXED_COST_BP + gas_bp
    rec["inputs"]["cost_bp"] = round(cost, 3)
    ticket_eth = TICKET_USD / eth_usd if eth_usd else 5.0
    # stated waits
    waits = {a: LRT_WAIT_DAYS for a in ("weETH", "ezETH", "rsETH")}
    status, body = http(LIDO_WAIT.format(amount=max(1, round(ticket_eth))))
    try:
        waits["stETH"] = lido_wait_days(body, now_dt)
        rec["inputs"]["lido_wait"] = {"W_days": round(waits["stETH"], 2), "url": LIDO_WAIT.format(amount=max(1, round(ticket_eth))),
                                      "sha256": mc.sha256(body)}
    except (ValueError, KeyError, TypeError) as e:
        rec["inputs"]["lido_wait"] = {"error": f"HTTP {status}: {str(e)[:100]}"}
    status, body = http(QUEUE_URL)
    try:
        qday, qw = queue_model_wait(body)
        stale = (now_dt.date() - datetime.fromisoformat(qday).date()).days
        rec["inputs"]["queue_model"] = {"last_row": qday, "W_days": round(qw, 2), "age_days": stale, "url": QUEUE_URL,
                                        "sha256": mc.sha256(body)}
        if "stETH" not in waits and stale <= 3:
            waits["stETH"] = qw
    except (ValueError, KeyError, TypeError) as e:
        rec["inputs"]["queue_model"] = {"error": f"HTTP {status}: {str(e)[:100]}"}
    # rates and quotes, one batch at one block
    calls, idx = [], {}
    for a, spec in RATES.items():
        if spec:
            idx[("rate", a)] = len(calls)
            calls.append((spec[0], wp.selector(spec[1])))
    one = 10 ** 18
    big = int(ticket_eth * 1e18)
    for m in MARKETS:
        try:
            radar.guard(m["venue"], m["asset"].upper(), day, day, "price", rows)
        except radar.Reserved as e:
            m["reserved"] = str(e)
            continue
        if m["kind"] == "curve":
            for tag_n, amt in (("q1", one), ("qt", big)):
                idx[(tag_n, m["label"])] = len(calls)
                calls.append((m["pool"], enc_get_dy(m["i"], m["j"], amt)))
        else:
            idx[("tokens", m["label"])] = len(calls)
            calls.append((BAL_VAULT, wp.selector("getPoolTokens(bytes32)") + m["pool"].replace("0x", "")))
            for tag_n, amt in (("q1", one), ("qt", big)):
                idx[(tag_n, m["label"])] = len(calls)
                calls.append((BAL_VAULT, enc_query_batch_swap(m["pool"], WETH, TOKENS[m["asset"]], amt)))
    res = []
    for k in range(0, len(calls), 10):
        res += rpc(calls[k:k + 10], tag)
    rates = {"stETH": 1.0}
    for a in RATES:
        if ("rate", a) in idx:
            try:
                rates[a] = dec_uint(res[idx[("rate", a)]]["result"]) / 1e18
            except (KeyError, ValueError, TypeError):
                rates[a] = None
    worst = "OK"
    for m in MARKETS:
        out = {"asset": m["asset"], "market": m["label"], "pool": m["pool"], "rate": rates.get(m["asset"]),
               "W_days": round(waits[m["asset"]], 2) if m["asset"] in waits else None}
        if m.get("reserved"):
            out.update(level="RESERVED", note=m["reserved"])
            rec["markets"].append(out)
            continue
        try:
            if m["kind"] == "curve":
                q1 = dec_uint(res[idx[("q1", m["label"])]]["result"]) / 1e18
                qt = dec_uint(res[idx[("qt", m["label"])]]["result"]) / 1e18 / ticket_eth
            else:
                toks, bals = dec_pool_tokens(res[idx[("tokens", m["label"])]]["result"])
                depth = {t: b / 1e18 for t, b in zip(toks, bals)}
                thin = [s for s, a in (("WETH", WETH), (m["asset"], TOKENS[m["asset"]]))
                        if depth.get(a.lower(), 0.0) < MIN_DEPTH]
                if thin:
                    out.update(level="NO_MARKET", note=f"pool holds under {MIN_DEPTH:.0f} of " + ", ".join(thin))
                    rec["markets"].append(out)
                    continue
                q1 = -dec_int_array(res[idx[("q1", m["label"])]]["result"])[1] / 1e18
                qt = -dec_int_array(res[idx[("qt", m["label"])]]["result"])[1] / 1e18 / ticket_eth
        except (KeyError, ValueError, TypeError, IndexError):
            err = next((res[idx[(t, m["label"])]].get("error") for t in ("tokens", "q1")
                        if (t, m["label"]) in idx and res[idx[(t, m["label"])]].get("error")), "undecodable result")
            out.update(level="NO_QUOTE", note=str(err)[:140])
            rec["markets"].append(out)
            continue
        if out["rate"] is None or out["W_days"] is None or not out["W_days"] > 0:
            out.update(level="NO_INPUT", q_tokens_per_eth=round(q1, 6),
                       note="no on-chain rate" if out["rate"] is None else "no stated wait")
            rec["markets"].append(out)
            continue
        chk = discount_check(q1, out["rate"], out["W_days"], cost)
        out.update(q_tokens_per_eth=round(q1, 6), q_ticket_per_eth=round(qt, 6),
                   d_ticket_bp=round(wp.capture_bp(qt, out["rate"]), 2), **chk)
        if m["asset"] != "stETH":
            out["d_over_W_at_14d"] = round(chk["d_bp"] / LRT_WAIT_STRESS, 3)
            out["threshold_at_14d"] = round(threshold_bp_day(LRT_WAIT_STRESS, cost), 3)
        if chk["level"] == "ALARM":
            worst = "ALARM"
        rec["markets"].append(out)
    rec["level"] = worst
    return rec


# ---------------------------------------------------------------- dYdX wind-downs in their voting period
def winddown_watch(proposals: list[dict]) -> list[dict]:
    """Voting-period proposals that set a clob pair to STATUS_FINAL_SETTLEMENT, with the markets they name
    (market-map tickers, else '-USD' names in the title and summary: the rule of scripts/winddown.py events())."""
    out = []
    for p in proposals:
        msgs = p.get("messages") or []
        fs = [m for m in msgs if str(m.get("@type", "")).endswith("MsgUpdateClobPair")
              and (m.get("clob_pair") or {}).get("status") == "STATUS_FINAL_SETTLEMENT"]
        title = str(p.get("title") or "")
        if not fs and not re.search(r"wind[\s-]?down|final settlement", title, re.I):
            continue
        mm = []
        for m in msgs:
            if str(m.get("@type", "")).endswith("MsgUpdateMarkets"):
                for u in m.get("update_markets") or []:
                    cp = ((u.get("ticker") or {}).get("currency_pair")) or {}
                    if cp.get("Base"):
                        mm.append(f'{cp["Base"].split(",")[0]}-{cp.get("Quote", "USD")}')
        tt = re.findall(r"\b([A-Z0-9]{1,20}-USD)\b", title + " " + str(p.get("summary") or ""))
        tickers = list(dict.fromkeys(mm if len(mm) >= len(fs) and mm else mm + tt))
        out.append({"id": str(p.get("id")), "title": title[:140], "status": p.get("status"),
                    "voting_end_utc": p.get("voting_end_time"), "clob_pairs_final_settlement": len(fs),
                    "markets": tickers, "url": f"https://www.mintscan.io/dydx/proposals/{p.get('id')}"})
    return out


def run_winddown() -> dict:
    status, body = http(DYDX_VOTING)
    rec = {"url": DYDX_VOTING, "status": str(status), "generated_utc": utc_now(), "records_books": False}
    try:
        props = _json(body).get("proposals")
        if not isinstance(props, list):
            raise ValueError("no proposals list")
    except (ValueError, AttributeError) as e:
        rec.update(level="ERROR", error=str(e)[:160], proposals=[])
        return rec
    rec.update(sha256=mc.sha256(body), in_voting=len(props), proposals=winddown_watch(props))
    rec["level"] = "REVIEW" if rec["proposals"] else "OK"
    return rec


# ---------------------------------------------------------------- report and alarms
def _fr(x, nd=2):
    return f"{x:+.{nd}f}".replace(".", ",") if isinstance(x, (int, float)) else "–"


def section(mach: dict | None, red: dict | None, wd: dict | None, rates: dict) -> list[str]:
    L = ["## Nouvelles pistes de la semaine (radar machinery, RADAR2)", ""]
    hi = [m for m, (_, _, r) in rates.items() if r is not None and r >= ROW_PASS_MIN]
    s = []
    if mach:
        p = mach["pages"]
        s.append(f"{p['fetched']} sources de CHANGELOG relues ({p['changed']} changées, {p['baseline']} en base, "
                 f"{p['error']} en erreur), {sum(v.get('new', 0) for v in mach['lists'].values())} nouveaux éléments "
                 f"dans les listes, **{len(mach['new_instances'])} nouvelle(s) piste(s)**")
    if red:
        al = [m for m in red.get("markets", []) if m.get("level") == "ALARM"]
        s.append(f"décotes des actifs rachetables : {'**ALARME** sur ' + ', '.join(m['asset'] for m in al) if al else 'pas d’alarme'}")
    if wd:
        s.append(f"dYdX : {len(wd.get('proposals', []))} vote(s) de fermeture en cours")
    L += ["**Résumé.** " + " ; ".join(s) + ". Une piste = un changement dont la ligne « qui paie » passe au moins "
          f"20 % de ses tests ({', '.join(hi)}), qu'aucune méthode du registre ne nomme, et dont vous atteignez les deux "
          "côtés. Ce n'est pas un résultat : c'est une idée à enregistrer puis tester. Rien ne passe d'ordre.", ""]
    if mach:
        L += ["### Nouvelles pistes", ""]
        if mach["new_instances"]:
            L += ["| Source | Élément | Cellule (qui paie × où) | Ligne | Accès | Lien (sha256) |", "|---|---|---|---|---|---|"]
            for x in mach["new_instances"][:MAX_LIST]:
                L.append(f"| {x['source']} | {x['title'][:90]} | {x['mechanism']} × {x['location']} | {x['row_pass']} | "
                         f"{x['reach']} | {x['url']} ({x.get('sha256', '')[:12]}) |")
        else:
            L.append("Aucune cette semaine.")
        touch = [x for x in mach["changed"] if not x["new_instance"]]
        if touch:
            L += ["", "Pages de CHANGELOG changées (pistes connues ou écartées) :"]
            for x in touch[:MAX_LIST]:
                L.append(f"- {x['id']} {x['title'][:80]} : {x['mechanism']} × {x['location']}; "
                         f"{'; '.join(x['why_not'])[:90]} ({x['url']}, {x.get('sha256', '')[:12]})")
        other = [x for x in mach["new"] if not x["new_instance"]]
        if other:
            L += ["", f"Autres nouveaux éléments ({len(other)}, les {min(len(other), MAX_LIST)} premiers) :"]
            for x in other[:MAX_LIST]:
                L.append(f"- {x['source']}: {x['title'][:80]} ({x['mechanism']} × {x['location']}; "
                         f"{'; '.join(x['why_not'])[:80]})")
        base = [k for k, v in mach["lists"].items() if v.get("baseline")]
        if base:
            L += ["", "Première lecture (base, rien de signalé hors éléments datés de la semaine) : " + ", ".join(base) + "."]
        L.append("")
    if red:
        L += ["### Alarme décote des actifs rachetables (M1218)", "",
              "d = 1e4 × (q × taux − 1) pb : q jetons reçus pour 1 ETH sur le marché, taux de rachat on-chain ; W = "
              "attente annoncée (Lido : son API ; LRT : 7 jours) ; seuil gelé de WAITPRICE avec f = 0.", "",
              "| Actif | Marché | q pour 1 ETH | Taux | d (pb) | W (j) | d/W (pb/j) | Seuil | Niveau |",
              "|---|---|---|---|---|---|---|---|---|"]
        for m in red.get("markets", []):
            L.append(f"| {m['asset']} | {m['market']} | {m.get('q_tokens_per_eth', '–')} | "
                     f"{round(m['rate'], 6) if m.get('rate') else '–'} | {_fr(m.get('d_bp'))} | {m.get('W_days', '–')} | "
                     f"{_fr(m.get('d_over_W'), 3)} | {m.get('threshold_bp_day', '–')} | {m['level']}"
                     f"{' (' + m['note'][:50] + ')' if m.get('note') else ''} |")
        inp = red.get("inputs", {})
        L.append(f"\nBloc {inp.get('block', {}).get('number', '–')} ({inp.get('block', {}).get('rpc', '')}); coût "
                 f"{inp.get('cost_bp', '–')} pb (gaz {inp.get('gas', {}).get('gas_bp', '–')} pb); ETH "
                 f"{inp.get('eth_usd', {}).get('value', '–')} USD ; file de sortie (validatorqueue) : dernière ligne "
                 f"{inp.get('queue_model', {}).get('last_row', '–')}. Sources : {LIDO_WAIT.split('?')[0]}, {GAS_URL}.")
        L.append("")
    if wd:
        L += ["### Fermetures de marchés dYdX en vote", ""]
        if wd.get("proposals"):
            L += ["| Proposition | Fin du vote | Marchés | Lien |", "|---|---|---|---|"]
            for p in wd["proposals"][:MAX_LIST]:
                L.append(f"| {p['id']} {p['title'][:60]} | {p['voting_end_utc']} | {', '.join(p['markets']) or '–'} | {p['url']} |")
        else:
            L.append(f"Aucune ({wd.get('in_voting', 0)} proposition(s) en vote ; {wd['url'].split('?')[0]}, "
                     f"{wd.get('sha256', '')[:12]}).")
        L.append("")
    errs = (mach or {}).get("errors", []) + ([{"source": "redeemable", "error": red["error"]}] if red and red.get("error") else [])
    if errs:
        L.append("Erreurs : " + "; ".join(f"{e['source'][:60]} {e['error'][:40]}" for e in errs[:12]) + ".")
    return L


MARK = "## Nouvelles pistes de la semaine"


def write_section(lines, path: Path) -> Path:
    """Append (or replace) this section at the end of the day's report."""
    if path.exists():
        old = path.read_text(encoding="utf-8")
        i = old.find(MARK)
        old = (old[:i] if i >= 0 else old).rstrip("\n")
        path.write_text(old + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    else:
        path.write_text(f"# Radar {path.stem}\n\nMonitor, not a test: no lane, no id. `scripts/radar.py machinery`.\n\n"
                        + "\n".join(lines) + "\n", encoding="utf-8")
    return path


def merge_alarms(path: Path, mach: dict | None, red: dict | None, wd: dict | None) -> bool:
    """Add or replace the 'machinery' and 'redeemable' keys of alarms.json (schema radar-alarms/1 only); the
    'strategies' key, which lab/allocator.py radar_caps() reads, is left as it is."""
    if not path.exists():
        log(f"{path}: missing, machinery keys not written")
        return False
    al = json.loads(path.read_text(encoding="utf-8"))
    if al.get("schema") != "radar-alarms/1":
        log(f"{path}: schema {al.get('schema')!r}, machinery keys not written")
        return False
    if mach is not None or wd is not None:
        m = {"source": "scripts/radar.py machinery", "generated_utc": utc_now(),
             "rule": f"new instance: payer row pass rate >= {ROW_PASS_MIN:.0%} (edge_rounds.csv), no registry method "
                     "names it, owner reaches both sides"}
        if mach is not None:
            m.update(level="REVIEW" if mach["new_instances"] else "OK", pages=mach["pages"],
                     new_instances=mach["new_instances"],
                     changed=[{k: x[k] for k in ("id", "url", "sha256", "mechanism", "location", "covered_by", "why_not")}
                              for x in mach["changed"]],
                     new_items=len(mach["new"]), errors=mach["errors"])
        if wd is not None:
            m["dydx_winddown"] = wd
        al["machinery"] = m
    if red is not None:
        al["redeemable"] = red
    path.write_text(json.dumps(al, indent=1, default=str) + "\n", encoding="utf-8")
    return True


def cmd_machinery(a) -> int:
    out = Path(a.out) if a.out else OUT
    out.mkdir(parents=True, exist_ok=True)
    steps = set(a.steps.split(","))
    DEADLINE[0] = time.monotonic() + a.budget
    now_dt = datetime.now(timezone.utc).replace(microsecond=0)
    day = a.name or now_dt.strftime("%Y-%m-%d")
    rates = row_rates(edge_table.read_csv(EDGE_ROUNDS))
    mach = red = wd = None
    if "machinery" in steps:
        prev_p = OUT / STATE_NAME
        prev = json.loads(prev_p.read_text(encoding="utf-8")) if prev_p.exists() else None
        state, mach = run_machinery(prev, now_dt, rates, load_methods())
        (out / STATE_NAME).write_text(json.dumps(state, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        log(f"machinery: {mach['pages']}, new items {len(mach['new'])}, new instances {len(mach['new_instances'])}, "
            f"errors {len(mach['errors'])}")
    if "redeemable" in steps:
        DEADLINE[0] = max(DEADLINE[0], time.monotonic() + 120)     # the alarm always gets its few requests
        red = run_redeemable(now_dt)
        log("redeemable: " + ", ".join(f"{m['asset']} {m['market']} {m['level']} d={m.get('d_bp')} W={m.get('W_days')}"
                                       for m in red.get("markets", [])) + f" ({red['level']})")
    if "winddown" in steps:
        DEADLINE[0] = max(DEADLINE[0], time.monotonic() + 60)
        wd = run_winddown()
        log(f"winddown: {wd.get('in_voting')} in voting, {len(wd.get('proposals', []))} wind-down(s) ({wd['level']})")
    run = {"run_utc": now_dt.strftime("%Y-%m-%dT%H:%M:%SZ"), "steps": sorted(steps), "row_rates": rates,
           "machinery": mach, "redeemable": red, "dydx_winddown": wd}
    (out / RUN_NAME).write_text(json.dumps(run, indent=1, default=str) + "\n", encoding="utf-8")
    alarms = out / ALARMS_NAME
    if a.out and not alarms.exists() and (OUT / ALARMS_NAME).exists():
        alarms.write_text((OUT / ALARMS_NAME).read_text(encoding="utf-8"), encoding="utf-8")
    merge_alarms(alarms, mach, red, wd)
    rep = out / f"{day}.md"
    if a.out and not rep.exists() and (OUT / f"{day}.md").exists():
        rep.write_text((OUT / f"{day}.md").read_text(encoding="utf-8"), encoding="utf-8")
    write_section(section(mach, red, wd, rates), rep)
    log(f"wrote {out / STATE_NAME if mach else ''} {out / RUN_NAME} {alarms} {rep}")
    return 0


def add_parser(sub):
    p = sub.add_parser("machinery", help="machinery changelog diff, redeemable discounts (M1218), dYdX wind-downs")
    p.add_argument("--steps", default="machinery,redeemable,winddown", help="comma list of steps")
    p.add_argument("--budget", type=float, default=600, help="seconds for the machinery requests")
    p.add_argument("--out", default="", help="write every output here instead of research/discovery/radar/ (dry run)")
    p.add_argument("--name", default="", help="report file stem (default: the run's UTC day)")
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    add_parser(sub)
    return cmd_machinery(ap.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
