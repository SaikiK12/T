"""The lab's periodic table of edges (MENDELEEV, 2026-12-23): rows = who pays and why, columns = where.

Mendeleev sorted the known elements by their properties and read the empty cells as elements not yet found. This
script does the same with the registry:
- every method in `registry/methods.csv` gets a mechanism (who pays, why they keep paying) and a location (where the
  money is earned), by ordered rules that are written below and reviewable: a manual override, then a precise keyword
  in the method's own text, then the method's curated EDGE_MAP family (`registry/edge_map_links.csv`), then a broad
  keyword, then a fallback. The rule that fired is stored next to the class;
- every round in `registry/rounds.csv` gets an outcome by a fixed rule (PASS = CONFIRMED or a gate-0/forward PASS;
  FAIL = NULL or FAIL; PARTIAL; OPEN = not decided) and the cells of the methods that link it in their `rid` column,
  or, when no method links it, the cells of its own title (with the lane's family in `registry/lane_families.csv`
  as the default);
- rows and columns get base rates: passes over decided rounds (PARTIAL counts as a non-pass), with Jeffreys 95%
  intervals;
- `research/discovery/edge_candidates.csv` (hand-written candidates from the holes) is scored:
  prior (row and column posterior means) x expected size / test cost x access, with `lab.power.mde` for the planned
  sample.

Outputs (generated, never edited by hand): `research/discovery/edge_table.csv` (one row per method),
`research/discovery/edge_rounds.csv` (one row per round) and the view `research/discovery/edge_table.md`.

    python scripts/edge_table.py            # rewrite the three generated files
    python scripts/edge_table.py --check    # exit 1 if a committed file is stale
    python scripts/edge_table.py probe      # network: free-API probes, writes docs/reviews/edge_table_20261223/probes.json
    python scripts/edge_table.py probe2     # network: round-2 probes (MENDELEEV2), docs/reviews/edge_table_round2_20261223/probes.json
"""
import argparse
import csv
import hashlib
import io
import json
import math
import re
import sys
import time
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

MECHS = OrderedDict([
    ("financing", "Financing premium (leveraged longs pay funding, borrowers pay interest)"),
    ("liquidity", "Liquidity-provision premium (takers pay the spread)"),
    ("insurance", "Insurance and backstop premium"),
    ("forced", "Forced flow (rebalances, liquidations, unlocks, expiries, listings)"),
    ("design", "Rule and design artefact (funding formula, index, oracle, clamp, fees)"),
    ("segment", "Segmentation (regulation, geography, chain, KYC)"),
    ("incentive", "Incentive programme (points, rebates, emissions)"),
    ("protocol", "Protocol cash flow (staking, revenue share)"),
    ("time", "Liquidity-for-time premium (queues, cooldowns, lock-ups)"),
    ("collateral", "Collateral transformation"),
    ("info", "Information and speed"),
    ("behaviour", "Behavioural"),
    ("classic", "Classic risk premia (trend, value, size)"),
    ("credit", "Credit and depeg premium"),
    ("none", "No payer: multiplier, tool or infrastructure"),
])

LOCS = OrderedDict([
    ("cex_perp", "CEX perps"),
    ("dex_perp", "DEX perps"),
    ("cex_spot", "CEX spot"),
    ("dex_spot", "DEX spot, AMMs"),
    ("lending", "Lending, money markets"),
    ("lst", "LSTs, LRTs, restaking"),
    ("stable", "Stablecoins, synthetic dollars"),
    ("options", "Options, volatility"),
    ("dated", "Dated futures, term structure"),
    ("rwa", "Tokenized stocks, RWAs, commodities"),
    ("etp", "Crypto ETPs and ETFs"),
    ("bridge", "Bridges, wrapped assets"),
    ("launch", "Launchpads, airdrops, points"),
    ("vault", "Vaults, structured products"),
    ("tradfi", "TradFi (CME, equities, FX)"),
])

I = re.IGNORECASE
# Precise mechanism keywords, read in the method's own text before its EDGE_MAP family (first match wins).
MECH_PRECISE = [
    ("credit", re.compile(r"depeg|de-peg|\bcredit\b|bad debt|insolven", I)),
    ("time", re.compile(r"unbond|cool-?down|withdrawal queue|redemption (queue|delay)|exit queue|lock-?up"
                        r"|redemption value|\b(LST|BNSOL|stETH|wstETH|staked)\b[^.;]{0,60}\bdiscount|\bdiscount\b[^.;]{0,60}\b(LST|BNSOL|stETH)", I)),
    ("incentive", re.compile(r"points? (program|programme|farming)|airdrop farm|\brebates?\b|\bemissions?\b|referral"
                             r"|\bincentives?\b|liquidity mining|\bbonus|promotion|\bpromo\b|first transfer", I)),
    ("insurance", re.compile(r"\bHLP\b|\bLLP\b|\bJLP\b|\bGLP\b|house vault|liquidity vault|\bLVR\b|insurance fund|backstop|variance risk premium"
                             r"|\bVRP\b|short (vol|volatility|straddle|strangle|gamma)|sell(ing)? (options|vol\b|volatility|puts"
                             r"|straddles?|strangles?)|straddle|tail premi", I)),
    ("protocol", re.compile(r"\bstak(ed|er|ers|ing)\b|\bLSTs?\b|\bLRTs?\b|restak|revenue share|fee share", I)),
    ("segment", re.compile(r"\bEEA\b|\bKYC\b|regulated|segmentation|kimchi|\bMiCA\b|Kraken\b[^.;]{0,80}(Hyperliquid|\bHL\b)"
                           r"|(Hyperliquid|\bHL\b)[^.;]{0,80}\bKraken", I)),
    ("design", re.compile(r"\bclamp|oracle|mark price|index (construction|composition)|funding (formula|cap|floor)"
                          r"|interest(-rate)? (component|term)|tick size|design gap|funding-design|premium-only|floorless"
                          r"|\bfloored\b", I)),
]
# Broad mechanism keywords, read after the family default.
MECH_BROAD = [
    ("forced", re.compile(r"liquidat|cascade|squeeze|unlock|expir|fixing|rebalanc|index (inclusion|deletion|roll)"
                          r"|delist|listing|buyback|month-end|quarter-end|creation|redemption", I)),
    ("classic", re.compile(r"momentum|trend|value (factor|premium)|size (factor|premium)|small-cap|low[- ]vol"
                           r"|betting against beta|\bfactor|TSMOM", I)),
    ("info", re.compile(r"lead-lag|latency|news|sentiment|social|whale|wallet|order flow|imbalance|alternative data"
                        r"|announce|macro|\bCPI\b|FOMC|release|attention|wikipedia", I)),
    ("behaviour", re.compile(r"reversal|support|resistance|chart|pattern|technical|indicator|\bRSI\b|MACD|weekend"
                             r"|calendar|session|day-of-week|hour-of-day|overreact|round number|lottery|crowd|retail"
                             r"|positioning|long/short", I)),
    ("liquidity", re.compile(r"market[- ]mak|maker|passive|limit order|quote|spread capture", I)),
    ("financing", re.compile(r"funding|carry|basis|borrow|lending|interest|cash-and-carry|financing", I)),
    ("collateral", re.compile(r"collateral|haircut|cross-margin", I)),
    ("none", re.compile(r"sizing|leverage|\bstops?\b|kelly|allocat|portfolio|ensemble|combination|machine learning"
                        r"|\bML\b|regime|execution|\bcosts?\b|slippage|engine|audit|validation|prop firm|recorder|monitor", I)),
]
# EDGE_MAP family -> mechanism (registry/edge_families.csv "payer" column, mapped by hand once here).
FAMILY_MECH = {
    "P1": "financing", "P2": "financing", "P3": "behaviour", "P4": "liquidity", "P5": "insurance", "P6": "classic",
    "B1": "behaviour", "B2": "classic", "B3": "behaviour", "B4": "behaviour", "F1": "info", "F2": "behaviour",
    "F3": "forced", "F4": "info", "E1": "design", "E2": "forced", "E3": "forced", "E4": "forced", "E5": "forced",
    "E6": "info", "L1": "info", "L2": "info", "L3": "info", "R1": "segment", "R2": "segment", "R3": "liquidity",
    "M1": "none", "M2": "none", "M3": "none", "M4": "none", "V1": "incentive", "X0": "none",
}
# Lane family (registry/lane_families.csv) -> mechanism, for rounds that no method links.
LANE_MECH = {
    "carry": "financing", "carry_tradfi": "financing", "settle": "design", "events": "forced", "flow": "behaviour",
    "xsec": "classic", "charts": "behaviour", "calendar": "behaviour", "options": "insurance", "micro": "info",
    "vaults": "insurance", "portfolio": "none", "reserved": "financing", "infra": "none",
}
LOC_RULES = [
    ("lending", re.compile(r"\blending|borrow rate|\bAave\b|Compound v|Morpho|money market|Kamino|supply rate|utili[sz]ation", I)),
    ("vault", re.compile(r"\bHLP\b|\bLLP\b|\bJLP\b|\bGLP\b|vault|structured product|\bDOVs?\b", I)),
    ("lst", re.compile(r"\bstak(ed|er|ers|ing)\b|\bLSTs?\b|\bLRTs?\b|restak|stETH|wstETH|BNSOL|jitoSOL|mSOL|weETH|rETH|cbETH|ezETH"
                       r"|kHYPE|unbond", I)),
    ("stable", re.compile(r"stablecoin|\bUSDe\b|sUSDe|Ethena|depeg|synthetic dollar|sDAI|\bUSDS\b|\bDAI\b|FDUSD", I)),
    ("etp", re.compile(r"\bETPs?\b|\bETFs?\b|\bETNs?\b|Xetra|21Shares|CoinShares|WisdomTree|\bIBIT\b|GBTC", I)),
    ("rwa", re.compile(r"tokeni[sz]ed|xStocks?|\bRWAs?\b|trade\.xyz|\bxyz\b|equity perp|stock perp|PAXG|XAUT|\bgold\b"
                       r"|silver|commodit|NATGAS|natural gas|crude|\boil\b|TSLA|NVDA", I)),
    ("options", re.compile(r"\boptions? (flow|market|chain|expir\w*|premium|vol\w*|price\w*|book|vault)|\bputs?\b|call options?"
                           r"|implied vol|\bIV\b|straddle|strangle|(?-i:DVOL)|\bskew\b|(dealer|short|long) gamma|gamma exposure|variance risk"
                           r"|\bVRP\b|0DTE|\bGEX\b"
                           r"|vanna|dealer", I)),
    ("bridge", re.compile(r"\bbridge|wrapped|WBTC|cbBTC|tBTC|LBTC|cross-chain", I)),
    ("launch", re.compile(r"launchpad|airdrop|\bTGE\b|pre-?market|pre-?launch|points? (program|programme)", I)),
    ("dated", re.compile(r"\bdated\b|quarterl|expir|term structure|calendar spread|delivery futures", I)),
    ("tradfi", re.compile(r"\bCME\b|equit|\bstocks?\b|\bFX\b|forex|treasur|\bTLT\b|\bVIX\b|S&P|Nasdaq|\bbonds?\b|SPY\b", I)),
    ("dex_spot", re.compile(r"\bAMMs?\b|Uniswap|(?-i:Curve)|Raydium|Orca|DEX spot|concentrated liquidity|\bMEV\b|sandwich", I)),
    ("dex_perp", re.compile(r"Hyperliquid|\bHL\b|HIP-3|Lighter|dYdX|Drift|\bGMX\b|Orderly|Extended|Pacifica|Aster"
                            r"|Paradex|Vertex|perp DEX", I)),
    ("cex_spot", re.compile(r"\bspot\b", I)),
    ("cex_perp", re.compile(r"perp|funding|Binance|Bybit|\bOKX\b|Kraken|\bGate\b|KuCoin|MEXC|Bitget|Bitfinex|futures"
                            r"|open interest|liquidat", I)),
]
# Manual overrides: id -> (mechanism, location, reason). Kept short; each one is a judgement a reader can dispute.
OVERRIDES = {
    "M553": ("segment", "cex_perp", "CARRY_KHL: SIZING R871 puts the gain in Kraken's level (+7.51) not HL's design (+0.14)"),
    "M556": ("segment", "cex_perp", "CARRY_KHL on two EEA-regulated venues: a segmentation test by construction"),
    "M557": ("forced", "dex_perp", "R516 listing phase: the young contract's one-sided flow before arbitrage capital arrives"),
    "M1100": ("classic", "cex_spot", "R800 time-series momentum on Bitstamp spot history"),
    "M581": ("forced", "dex_perp", "R570 young contracts: same listing-phase cell as R516 (M557)"),
    # Round 2 (MENDELEEV2, 2026-12-23): the day's rounds R872/R876/R884/R885/R893/R894/R895 checked cell by cell.
    "M1214": ("segment", "cex_perp", "R895 H-SHORT: the discount is Kraken's perp funding; 'CME' only names a short venue"),
    "M1215": ("segment", "cex_perp", "R895 event DiD on Kraken-minus-HL funding: the money is Kraken's perp, HL is the reference"),
    "M1216": ("segment", "cex_perp", "R895 positioning on Kraken's perp accounts: HL is the reference"),
    "M1217": ("segment", "cex_perp", "R895 compression of Kraken's perp gap: HL is the reference"),
    "M1213": ("forced", "lst", "R885 label: points-season-end exit is a dated one-sided flow (round 1 put K05 there); fallback fired"),
    "M1218": ("time", "lst", "R885 alarm on redeemable discounts: the payer is the seller who will not wait (liquidity for time)"),
    "M1220": ("time", "lst", "R885 LRT exit discount over the EigenLayer delay: liquidity for time, not protocol yield"),
    "M1243": ("time", "lst", "R885 discount on the stated wait (term structure of waiting); 'credit' only names a risk"),
    "M1210": ("protocol", "lst", "R872 S-A: the payer is staking issuance; 'unbond' names a cost, not the payer"),
    "M1221": ("protocol", "lst", "R872 bonded S-A: the lockup is charged as a cost; the payer is staking issuance"),
    "M1223": ("protocol", "dex_perp", "R872 T3: staking yield passed through to Hyperliquid funding; the money is in HL perps"),
    "M1224": ("forced", "dex_perp", "R876 wind-down = governance delisting: positions forced out at the oracle; 'oracle' fired first"),
    "M1225": ("forced", "dex_perp", "R876 capture rule on the forced settlement (a delisting deadline)"),
    "M1226": ("forced", "dex_perp", "R876 funding inside the forced wind-down window, not ordinary financing"),
    "M1245": ("forced", "dex_perp", "R876 governance wind-down convergence: a delisting deadline"),
    "M1190": ("protocol", "cex_perp", "R893 H-STAKE: stakers' hedges on Kraken's perp funding; the money is the perp gap, not an LST"),
    "M1191": ("protocol", "cex_perp", "R893 native-yield placebo on Kraken-minus-HL perp funding"),
    "M1192": ("protocol", "cex_perp", "R893 within-coin staking changes on Kraken-minus-HL perp funding"),
    "M1193": ("protocol", "cex_perp", "R893 large-short test on Kraken perp accounts"),
    "M1194": ("protocol", "cex_perp", "R893 cross-venue placebo on CEX perp funding"),
    "M1104": ("design", "cex_perp", "R894 H-INDEX: index-vs-flow split of Kraken's perp premium; spot is the reference G"),
    "M1106": ("design", "cex_perp", "R894 selector on Kraken's measured index bias (a design term)"),
    "M1107": ("design", "cex_perp", "R894 monthly index/flow split of Kraken's perp funding; 'dated' is the methodology dates"),
    "M1198": ("protocol", "lst", "R884 S2: liquidation is S2's risk, the payer is staking yield; 'liquidat' fired first"),
    # Round-2 rows registered from research/discovery/edge_candidates.csv keep their candidate's cell.
    "M1260": ("segment", "cex_perp", "K25: the money is Kraken's perp gap; HL is the reference leg"),
    "M1262": ("protocol", "dex_perp", "K26: stakers' hedges depress HL perp funding; the staking leg is not traded"),
    "M1263": ("segment", "cex_perp", "K34: Bitstamp's perps are the CEX leg; HL is the reference"),
    "M1264": ("protocol", "dex_perp", "K28: issuance pass-through into HL funding; 'funding' fired first"),
    "M1265": ("protocol", "lst", "K27: staked governance tokens; 'AAVE' is a token here, not the lending market"),
    # POINTS (2026-12-23): points programmes pay traders in future tokens (dilution); classify() reads financing/none.
    "M1244": ("incentive", "launch", "R921 points-season base rate: the payer is future token holders through dilution"),
    "M1303": ("incentive", "launch", "R921 T1 frame test of the points base rate"),
    "M1304": ("incentive", "launch", "R921 equal-cost points book and the best programme's share"),
    "M1305": ("incentive", "launch", "R921 points crowding by TGE cohort"),
}
# Round-level overrides: round id -> (cells, reason), for a round whose linked methods include a label that the
# round did not test (one registry row per lane folder carries every label of the lane).
ROUND_OVERRIDES = {
    "R885": ("time|lst", "R885's verdict is T1-T4 on the price of waiting; the M1213 label (R889) described 3 season ends, no test"),
    "R872": ("protocol|lst", "R872's verdict is T1 and T2, hedged staking (R884's cell); the T3 label (M1223) is descriptive"),
}
# The day's rounds (2026-12-23 waves 8-10): the view reports how they moved each row's and column's rate.
DAY_ROUNDS = ("R872", "R876", "R884", "R885", "R893", "R894", "R895")
ROUND_FINDINGS_HEAD = 8   # lines of a FINDINGS file read for a verdict word
OUTCOME_WORD = {"PASS": "PASS", "CONFIRMED": "PASS", "FAIL": "FAIL", "NULL": "FAIL", "REVERSED": "FAIL",
                "PARTIAL": "PARTIAL"}
# Best measured net bp/day after costs, by cell, with its source (hand-entered from cited lines).
BEST = [
    ("segment", "cex_perp", 3.97, "R510 CARRY_KHL forward look 1, net after measured costs (t 2.96)",
     "docs/reviews/campaign_state_20261222.md:20"),
    ("insurance", "vault", 2.9, "HLP + LLP 2026 to 11-10, in sample (HLP: 700 of 925 bp in one fortnight)",
     "docs/reviews/campaign_state_20261222.md:23"),
    ("protocol", "lst", 2.89, "R884 ETH-SOL hedged staking at 2x, gate 0 (2026-01..09 only 0.48)",
     "docs/reviews/yield_triangle_20261223.md:51"),
    ("forced", "dex_perp", 1.81, "R516 listing-phase carry, first half of book days (second half +0.33): dried up",
     "experiments/xfund_listing_v1/FINDINGS.md:45"),
    ("classic", "cex_spot", 3.6, "R573 trend, seen years 2020-2026, net (t 1.97); R800 7.4 over hold in 2013-2019",
     "registry/rounds.csv R573 notes; experiments/big_trend_v1/FINDINGS.md:7"),
    ("time", "lst", 0.92, "R553 BNSOL/SOL passive quote, in sample (+0.47 with partial fills)",
     "experiments/lst_discount_v1/FINDINGS.md:23"),
]
CAND_FIELDS = ["id", "name", "mechanism", "location", "origin", "who_pays", "why_keep_paying", "friction", "access",
               "data", "test", "size_bp_day", "test_cost", "sigma_bp", "n_planned", "deff", "novelty", "prior_art",
               "probe", "dedupe", "unit", "registry_dup", "registered", "round"]

OUT_TABLE = ROOT / "research" / "discovery" / "edge_table.csv"
OUT_ROUNDS = ROOT / "research" / "discovery" / "edge_rounds.csv"
OUT_VIEW = ROOT / "research" / "discovery" / "edge_table.md"
CANDIDATES = ROOT / "research" / "discovery" / "edge_candidates.csv"
PROBES = ROOT / "docs" / "reviews" / "edge_table_20261223" / "probes.json"
RID = re.compile(r"\bR(\d{3,4})\b")
RID_OUTCOME = re.compile(r"\bR(\d{3,4})\b[ :]+(?:T\d [^ ]* )?\(?(PASS|FAIL|NULL|REVERSED|PARTIAL|CONFIRMED)\b")


def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def jeffreys(k, n, level=0.95):
    """Jeffreys interval for k passes in n (Brown, Cai and DasGupta 2001): Beta(k+1/2, n-k+1/2) quantiles,
    lower bound 0 when k = 0 and upper bound 1 when k = n."""
    from scipy.stats import beta
    if n <= 0:
        return 0.0, 1.0
    a = (1 - level) / 2
    lo = 0.0 if k == 0 else float(beta.ppf(a, k + 0.5, n - k + 0.5))
    hi = 1.0 if k == n else float(beta.ppf(1 - a, k + 0.5, n - k + 0.5))
    return lo, hi


def posterior_mean(k, n):
    return (k + 0.5) / (n + 1.0)


def shrunk_rate(k, n, p0, m=10.0):
    """Pass rate shrunk toward the lab-wide rate p0 with m pseudo-rounds: (k + m p0) / (n + m). A row with one
    decided round would otherwise rank first on a Jeffreys posterior mean of 0.75."""
    return (k + m * p0) / (n + m)


def classify(text, family=None, lane_family=None, override=None):
    """Return (mechanism, rule) for one method or round text."""
    if override:
        return override, "override"
    for mech, rx in MECH_PRECISE:
        m = rx.search(text)
        if m:
            return mech, f"keyword:{m.group(0).strip()[:24]}"
    if family and family in FAMILY_MECH:
        return FAMILY_MECH[family], f"family:{family}"
    for mech, rx in MECH_BROAD:
        m = rx.search(text)
        if m:
            return mech, f"keyword:{m.group(0).strip()[:24]}"
    if lane_family and lane_family in LANE_MECH:
        return LANE_MECH[lane_family], f"lane:{lane_family}"
    return "none", "fallback"


def locate(text, override=None):
    """Return (primary location, secondary location or '', rule)."""
    hits = []
    for loc, rx in LOC_RULES:
        m = rx.search(text)
        if m and loc not in hits:
            hits.append((loc, m.group(0).strip()[:20]))
    if override:
        second = next((h for h, _ in hits if h != override), "")
        return override, second, "override"
    if not hits:
        return "cex_perp", "", "default:core venue"
    second = hits[1][0] if len(hits) > 1 else ""
    return hits[0][0], second, f"keyword:{hits[0][1]}"


def round_outcome(row, rid_votes=(), findings_line=None):
    """Outcome of one round and the rule that set it. Order: the registry row, the methods' rid annotations,
    then the lane's FINDINGS headline (the registry is append-only and lags)."""
    v, notes = row.get("verdict", ""), " ".join(row.get("notes", "").split())
    if v == "CONFIRMED":
        return "PASS", "registry CONFIRMED"
    if re.search(r"Frozen (verdict )?PASS|Gate-0 PASS|gate 0 PASS|PASS \(gate 0", notes):
        return "PASS", "registry notes: frozen gate-0 PASS"
    if v == "NULL":
        return "FAIL", "registry NULL"
    if re.match(r"FAIL\b", notes):
        return "FAIL", "registry notes: FAIL"
    if v == "PARTIAL":
        return "PARTIAL", "registry PARTIAL"
    votes = [OUTCOME_WORD[w] for w in rid_votes]
    if votes:
        for o in ("FAIL", "PARTIAL", "PASS"):   # the most cautious annotation wins
            if o in votes:
                return o, "methods rid annotation"
    if findings_line:
        m = re.search(r"\b(PASS|FAIL|NULL|REVERSED|PARTIAL|CONFIRMED)\b", findings_line)
        if m:
            return OUTCOME_WORD[m.group(1)], "FINDINGS headline"
    return "OPEN", f"{row.get('status', '')}/{v}".lower()


def findings_headline(root, path):
    f = root / path / "FINDINGS.md" if path else None
    if not f or not f.exists():
        return None
    lines = [ln for ln in f.read_text(encoding="utf-8").splitlines()[:ROUND_FINDINGS_HEAD] if ln.strip()]
    for ln in lines:
        low = ln.lower()
        if ("verdict" in low or ln.startswith("#") or ln.startswith("**")) and not re.search(r"needs|P\(|\bif\b", ln):
            if re.search(r"\b(PASS|FAIL|NULL|REVERSED|PARTIAL|CONFIRMED)\b", ln):
                return ln.strip()[:160]
    return None


def build(root=ROOT):
    """Classify methods and rounds; return (table rows, round rows, view text)."""
    root = Path(root)
    methods = read_csv(root / "registry" / "methods.csv")
    rounds = read_csv(root / "registry" / "rounds.csv")
    fam = {r["item"]: r["family"] for r in read_csv(root / "registry" / "edge_map_links.csv")}
    lane_fam = {}
    lf = root / "registry" / "lane_families.csv"
    if lf.exists():
        lane_fam = {r["lane"]: r["family"] for r in read_csv(lf)}
    table, links, votes = [], defaultdict(set), defaultdict(list)
    for m in methods:
        ov = OVERRIDES.get(m["id"])
        text = f"{m['method']} {m['data_held']}"
        mech, mrule = classify(m["method"], fam.get(m["id"]), override=ov[0] if ov else None)
        loc, loc2, lrule = locate(text, override=ov[1] if ov else None)
        rids = sorted({f"R{x}" for x in RID.findall(m["rid"])})
        for x in rids:
            links[x].add(m["id"])
        for x, w in RID_OUTCOME.findall(m["rid"]):
            votes[f"R{x}"].append(w)
        table.append(OrderedDict([
            ("id", m["id"]), ("mechanism", mech), ("location", loc), ("location2", loc2), ("mech_rule", mrule),
            ("loc_rule", lrule), ("override", ov[2] if ov else ""), ("status", m["status"]),
            ("family", fam.get(m["id"], "")), ("rounds", " ".join(rids))]))
    by_id = {t["id"]: t for t in table}
    per_path = Counter(r["path"].strip() for r in rounds)
    round_rows = []
    for r in rounds:
        path = r["path"].strip()
        head = findings_headline(root, path) if per_path[path] == 1 and path else None
        out, orule = round_outcome(r, votes.get(r["id"], ()), head)
        ms = sorted(links.get(r["id"], ()), key=lambda s: int(s[1:]))
        if r["id"] in ROUND_OVERRIDES:
            cells = sorted(tuple(c.split("|")) for c in ROUND_OVERRIDES[r["id"]][0].split())
            via = "override: " + ROUND_OVERRIDES[r["id"]][1]
        elif ms:
            cells = sorted({(by_id[x]["mechanism"], by_id[x]["location"]) for x in ms})
            via = "methods " + " ".join(ms)
        else:
            text = f"{r['lane']} {r['title']}"
            mech, _ = classify(text, lane_family=lane_fam.get(r["lane"]))
            loc, _, _ = locate(text + " " + r["notes"][:200])
            cells, via = [(mech, loc)], "own title"
        round_rows.append(OrderedDict([
            ("id", r["id"]), ("lane", r["lane"]), ("outcome", out), ("outcome_rule", orule),
            ("mechanisms", " ".join(sorted({c[0] for c in cells}))), ("locations", " ".join(sorted({c[1] for c in cells}))),
            ("cells", " ".join(f"{a}|{b}" for a, b in cells)), ("via", via)]))
    return table, round_rows, render(table, round_rows, read_candidates(root))


def rates(round_rows, key):
    """Counts per row (key='mechanism') or column (key='location'): each round counted once per class it touches."""
    out = defaultdict(Counter)
    for r in round_rows:
        classes = {c.split("|")[0 if key == "mechanism" else 1] for c in r["cells"].split()}
        for c in classes:
            out[c][r["outcome"]] += 1
    return out


def cell_counts(table, round_rows):
    mcount = Counter((t["mechanism"], t["location"]) for t in table)
    rc = defaultdict(Counter)
    for r in round_rows:
        for c in r["cells"].split():
            a, b = c.split("|")
            rc[(a, b)][r["outcome"]] += 1
    return mcount, rc


def fmt_rate(c):
    k, n = c["PASS"], c["PASS"] + c["FAIL"] + c["PARTIAL"]
    if n == 0:
        return k, n, "–", "–"
    lo, hi = jeffreys(k, n)
    return k, n, f"{k / n:.0%}", f"{lo:.0%}–{hi:.0%}"


def half_rate(c):
    """Sensitivity (round 2): a PARTIAL counts as half a pass, (PASS + PARTIAL / 2) / decided; None if none decided."""
    n = c["PASS"] + c["FAIL"] + c["PARTIAL"]
    return (c["PASS"] + 0.5 * c["PARTIAL"]) / n if n else None


def fmt_pct(x):
    return "–" if x is None else f"{x:.0%}"


def day_delta(round_rows, key, day=DAY_ROUNDS):
    """Per row (key='mechanism') or column (key='location'): counts without the day's rounds and with them."""
    before = rates([r for r in round_rows if r["id"] not in day], key)
    after = rates(round_rows, key)
    day_rounds = defaultdict(list)
    for r in round_rows:
        if r["id"] in day:
            for c in {c.split("|")[0 if key == "mechanism" else 1] for c in r["cells"].split()}:
                day_rounds[c].append(f"{r['id']} {r['outcome']}")
    return before, after, day_rounds


def strict_rate(c):
    n = c["PASS"] + c["FAIL"] + c["PARTIAL"]
    return c["PASS"] / n if n else None


def best_by(key):
    out = {}
    for mech, loc, v, label, src in BEST:
        k = mech if key == "mechanism" else loc
        if k not in out or v > out[k][0]:
            out[k] = (v, label, src)
    return out


def read_candidates(root=ROOT):
    p = Path(root) / "research" / "discovery" / "edge_candidates.csv"
    return read_csv(p) if p.exists() else []


def score_candidates(cands, row_rates, col_rates, p0):
    """prior x size / cost x access, prior = mean of the row and column pass rates shrunk toward p0."""
    from lab import power
    out = []
    for c in cands:
        rk = row_rates.get(c["mechanism"], Counter())
        ck = col_rates.get(c["location"], Counter())
        pr = shrunk_rate(rk["PASS"], rk["PASS"] + rk["FAIL"] + rk["PARTIAL"], p0)
        pc = shrunk_rate(ck["PASS"], ck["PASS"] + ck["FAIL"] + ck["PARTIAL"], p0)
        prior = (pr + pc) / 2
        size, cost, acc = float(c["size_bp_day"]), float(c["test_cost"]), float(c["access"])
        mde = power.mde(float(c["sigma_bp"]), int(c["n_planned"]), deff=float(c["deff"]))
        out.append(dict(c, prior=round(prior, 3), score=round(score(prior, size, cost, acc), 3), mde=round(mde, 2)))
    return sorted(out, key=lambda d: -d["score"])


def score(prior, size, cost, access):
    return prior * size / cost * access


def render(table, round_rows, cands):
    rr, cr = rates(round_rows, "mechanism"), rates(round_rows, "location")
    mcount, rc = cell_counts(table, round_rows)
    bm, bl = best_by("mechanism"), best_by("location")
    oc = Counter(r["outcome"] for r in round_rows)
    rules = Counter(t["mech_rule"].split(":")[0] for t in table)
    lrules = Counter(t["loc_rule"].split(":")[0] for t in table)
    L = ["# Edge table: who pays (rows) x where (columns)", "",
         "Generated by `python scripts/edge_table.py` from `registry/methods.csv`, `registry/rounds.csv`, "
         "`registry/edge_map_links.csv`, `registry/lane_families.csv` and `research/discovery/edge_candidates.csv`. "
         "Do not edit by hand. The reading is in [the review](../../docs/reviews/edge_table_20261223.md).", "",
         f"- {len(table)} methods, {len(round_rows)} rounds: PASS {oc['PASS']}, PARTIAL {oc['PARTIAL']}, "
         f"FAIL {oc['FAIL']}, OPEN {oc['OPEN']}.",
         "- PASS = CONFIRMED, a frozen gate-0 PASS, or a PASS in the methods' rid annotation or the FINDINGS headline "
         "when the registry row lags; FAIL = NULL, FAIL or REVERSED; PARTIAL counts as a non-pass in every rate.",
         "- Rate = PASS / (PASS + PARTIAL + FAIL), Jeffreys 95% interval. A round linked from several cells counts "
         "once in each.",
         f"- Mechanism rules used: {', '.join(f'{k} {v}' for k, v in rules.most_common())}. Location rules: "
         f"{', '.join(f'{k} {v}' for k, v in lrules.most_common())}.", "",
         "## Rows: who pays", "",
         "| Mechanism | Methods | Rounds decided | PASS | PARTIAL | FAIL | Rate | Jeffreys 95% | Rate, PARTIAL = 1/2 "
         "| Best net bp/day (source) |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    mrow = Counter(t["mechanism"] for t in table)
    for k, label in MECHS.items():
        c = rr.get(k, Counter())
        kk, n, rate, ci = fmt_rate(c)
        b = bm.get(k)
        L.append(f"| {label} | {mrow[k]} | {n} | {kk} | {c['PARTIAL']} | {c['FAIL']} | {rate} | {ci} | "
                 f"{fmt_pct(half_rate(c))} | "
                 + (f"{b[0]:+.2f}: {b[1]} (`{b[2]}`)" if b else "none measured") + " |")
    L += ["", "## Columns: where", "",
          "| Location | Methods | Rounds decided | PASS | PARTIAL | FAIL | Rate | Jeffreys 95% | Rate, PARTIAL = 1/2 "
          "| Best net bp/day |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    mcol = Counter(t["location"] for t in table)
    for k, label in LOCS.items():
        c = cr.get(k, Counter())
        kk, n, rate, ci = fmt_rate(c)
        b = bl.get(k)
        L.append(f"| {label} | {mcol[k]} | {n} | {kk} | {c['PARTIAL']} | {c['FAIL']} | {rate} | {ci} | "
                 f"{fmt_pct(half_rate(c))} | "
                 + (f"{b[0]:+.2f}" if b else "–") + " |")
    for key, labels, title in (("mechanism", MECHS, "row"), ("location", LOCS, "column")):
        before, after, day = day_delta(round_rows, key)
        L += ["", f"## The day's rounds ({', '.join(DAY_ROUNDS)}): how they moved each {title}", "",
              f"Before = the same table without the day's rounds; after = with them. Strict rate counts PARTIAL as a "
              f"non-pass; the sensitivity counts it as half a pass. Only {title}s the day's rounds touch are listed.", "",
              f"| {title.capitalize()} | Day's rounds | Before PASS/decided | Before rate | After PASS/decided | After rate "
              "| Change (pp) | Before, PARTIAL = 1/2 | After, PARTIAL = 1/2 | Change (pp) |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for k, label in labels.items():
            if k not in day:
                continue
            b, a = before.get(k, Counter()), after.get(k, Counter())
            nb, na = sum(b[o] for o in ("PASS", "PARTIAL", "FAIL")), sum(a[o] for o in ("PASS", "PARTIAL", "FAIL"))
            sb, sa, hb, ha = strict_rate(b), strict_rate(a), half_rate(b), half_rate(a)
            ch = "–" if sb is None else f"{100 * (sa - sb):+.1f}"
            chh = "–" if hb is None else f"{100 * (ha - hb):+.1f}"
            L.append(f"| {label} | {', '.join(day[k])} | {b['PASS']}/{nb} | {fmt_pct(sb)} | {a['PASS']}/{na} | "
                     f"{fmt_pct(sa)} | {ch} | {fmt_pct(hb)} | {fmt_pct(ha)} | {chh} |")
    keys = list(LOCS)
    L += ["", "## The table", "",
          "Each cell: methods / rounds PASS of decided. `·` = empty cell (no method). Column codes: "
          + ", ".join(f"`{k}` {v}" for k, v in LOCS.items()) + ".", "",
          "| Mechanism | " + " | ".join(f"`{k}`" for k in keys) + " |", "|---|" + "---|" * len(keys)]
    for m in MECHS:
        cells = []
        for loc in keys:
            n_m = mcount.get((m, loc), 0)
            c = rc.get((m, loc), Counter())
            dec = c["PASS"] + c["FAIL"] + c["PARTIAL"]
            if n_m == 0 and dec == 0:
                cells.append("·")
            else:
                cells.append(f"{n_m} / {c['PASS']} of {dec}")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    L += ["", "## Cells, with methods and rounds", ""]
    rounds_by_cell = defaultdict(list)
    for r in round_rows:
        for c in r["cells"].split():
            rounds_by_cell[tuple(c.split("|"))].append(r)
    meth_by_cell = defaultdict(list)
    for t in table:
        meth_by_cell[(t["mechanism"], t["location"])].append(t)
    for m in MECHS:
        for loc in keys:
            ms, rs = meth_by_cell.get((m, loc), []), rounds_by_cell.get((m, loc), [])
            if not ms and not rs:
                continue
            st = Counter(t["status"] for t in ms)
            best = [b for b in BEST if b[0] == m and b[1] == loc]
            L.append(f"- **{m} x {LOCS[loc]}**: {len(ms)} methods ("
                     + ", ".join(f"{k} {v}" for k, v in st.most_common()) + "): "
                     + " ".join(t["id"] for t in ms[:40]) + (" …" if len(ms) > 40 else "")
                     + (f". Rounds: " + " ".join(f"{r['id']} {r['outcome']}" for r in rs[:30])
                        + (" …" if len(rs) > 30 else "") if rs else ". No round.")
                     + (f" Best: {best[0][2]:+.2f} bp/day, {best[0][3]} (`{best[0][4]}`)." if best else ""))
    if cands:
        p0 = oc["PASS"] / max(1, oc["PASS"] + oc["FAIL"] + oc["PARTIAL"])
        sc = score_candidates(cands, rr, cr, p0)
        L += ["", "## Candidates from the holes, ranked", "",
              f"score = prior x size / test cost x access; prior = mean of the row and column pass rates, each shrunk "
              f"toward the lab-wide rate {p0:.3f} with 10 pseudo-rounds; MDE = `lab.power.mde(sigma, n, deff)` at "
              "one-sided 5% and 80% power, in the unit given.", "",
              "| Rank | Id | Round | Candidate | Cell | Prior | Size bp/day | Cost | Access | Score | MDE (unit) | Novelty | Duplicate of | Row |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for i, c in enumerate(sc, 1):
            L.append(f"| {i} | {c['id']} | {c.get('round') or '1'} | {c['name']} | {c['mechanism']} x {c['location']} | {c['prior']:.3f} | "
                     f"{float(c['size_bp_day']):.2f} | {c['test_cost']} | {c['access']} | {c['score']:.3f} | "
                     f"{c['mde']:.2f} ({c.get('unit', 'bp/day')}) | {c['novelty']} | {c.get('registry_dup') or '–'} | "
                     f"{c.get('registered') or '–'} |")
    return "\n".join(L) + "\n"


def to_csv(rows):
    if not rows:
        return ""
    buf = io.StringIO()
    w = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


# ---- free-API probes (network; run once, results committed) ---------------------------------------------------
PROBE_LIST = [
    ("P01", "GET", "https://coins.llama.fi/chart/coingecko:staked-ether,coingecko:ethereum?start=1751328000&span=92&period=1d", None),
    ("P02", "GET", "https://coins.llama.fi/chart/coingecko:ethena-staked-usde,coingecko:ethena-usde?start=1735689600&span=60&period=1d", None),
    ("P03", "GET", "https://coins.llama.fi/chart/coingecko:renzo-restaked-eth,coingecko:ethereum?start=1713139200&span=30&period=1d", None),
    ("P04", "GET", "https://coins.llama.fi/chart/coingecko:lombard-staked-btc,coingecko:bitcoin?start=1743465600&span=60&period=1d", None),
    ("P05", "POST", "https://api.hyperliquid.xyz/info", {"type": "fundingHistory", "coin": "ETH", "startTime": 1756684800000, "endTime": 1756771200000}),
    ("P06", "POST", "https://api.hyperliquid.xyz/info", {"type": "fundingHistory", "coin": "xyz:TSLA", "startTime": 1788220800000, "endTime": 1788307200000}),
    ("P07", "GET", "https://api.kraken.com/0/public/AssetPairs", None),
    ("P08", "GET", "https://stablecoins.llama.fi/stablecoincharts/all?stablecoin=146", None),
    ("P09", "GET", "https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp=1756684800000&end_timestamp=1756771200000&resolution=3600", None),
    ("P10", "GET", "https://query1.finance.yahoo.com/v8/finance/chart/BTCE.DE?period1=1785542400&period2=1790553600&interval=1d", None),
    ("P11", "GET", "https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2026-09.zip.CHECKSUM", None),
    ("P12", "GET", "https://api.coingecko.com/api/v3/coins/categories/list", None),
    ("P13", "GET", "https://api-v2.pendle.finance/core/docs", None),
    ("P14", "GET", "https://coins.llama.fi/chart/coingecko:hyperliquid?start=1732838400&span=14&period=1d", None),
    ("P15", "GET", "https://coins.llama.fi/chart/coingecko:usd-coin?start=1678233600&span=7&period=1d", None),
    ("P16", "GET", "https://api.kraken.com/0/public/Trades?pair=USDTEUR&since=1738022400&count=1000", None),
]
CUTOFF_MS = 1790812800000   # 2026-10-01T00:00:00Z
# Held public data already in the pool (read-only links): hashed, not re-fetched.
HELD = [
    ("H01", "K06", "data/stake_hedge_20261223/staking_table.csv"),
    ("H02", "K11", "data/vaults_20261222/hlp_alltime.csv"),
    ("H03", "K11", "data/vaults_20261222/llp_daily_returns.csv"),
    ("H04", "K16", "data/defi_yields/panel.parquet"),
    ("H05", "K18", "data/convex_dvol_20261223/dvol_month_start.csv"),
    ("H06", "K10", "experiments/x_timing_v1/PREREG.md"),
    ("H07", "K24", "data/kraken_impact_20261223/fetch_log.jsonl"),
]


# Round 2 (MENDELEEV2): one free-API probe per round-2 candidate. kind selects the cutoff check of the summary:
# market rows are bounded before 2026-10-01 by the request itself; "static" bodies are contract lists or parameters.
PROBES2 = ROOT / "docs" / "reviews" / "edge_table_round2_20261223" / "probes.json"
PROBE2_LIST = [
    ("Q25", "GET", "https://futures.kraken.com/derivatives/api/v3/instruments", None, "static"),
    ("Q26", "POST", "https://api.hyperliquid.xyz/info", {"type": "fundingHistory", "coin": "ATOM", "startTime": 1788220800000, "endTime": 1788307200000}, "hl_funding"),
    ("Q27", "GET", "https://dydx-rest.publicnode.com/cosmos/staking/v1beta1/params", None, "static"),
    ("Q28", "GET", "https://cosmos-rest.publicnode.com/cosmos/mint/v1beta1/inflation", None, "static"),
    ("Q29", "GET", "https://coins.llama.fi/chart/coingecko:kelp-dao-restaked-eth,coingecko:ethereum?start=1775779200&span=30&period=1d", None, "llama_chart"),
    ("Q30", "POST", "https://api.hyperliquid.xyz/info", {"type": "meta"}, "hl_meta"),
    ("Q31", "GET", "https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-08.zip.CHECKSUM", None, "static"),
    ("Q32", "GET", "https://governance.aave.com/t/25535.json", None, "static"),
    ("Q33", "POST", "https://api.hyperliquid.xyz/info", {"type": "fundingHistory", "coin": "PUMP", "startTime": 1788220800000, "endTime": 1788307200000}, "hl_funding"),
    ("Q34", "GET", "https://www.bitstamp.net/api/v2/markets/", None, "static"),
    ("Q35", "GET", "https://futures.kraken.com/api/charts/v1/analytics/PF_SOLUSD/long-short-info?interval=86400&since=1788220800&to=1788393600", None, "kraken_analytics"),
    ("Q36", "GET", "https://api.kraken.com/0/public/AssetPairs?pair=JITOSOLSOL,LSETHETH,METHETH", None, "kraken_pairs"),
    ("Q37", "GET", "https://coins.llama.fi/chart/coingecko:renzo-restaked-eth,coingecko:ethereum?start=1785542400&span=30&period=1d", None, "llama_chart"),
    ("Q38", "POST", "https://api.hyperliquid.xyz/info", {"type": "fundingHistory", "coin": "HYPE", "startTime": 1788220800000, "endTime": 1788307200000}, "hl_funding"),
    ("Q39", "POST", "https://api.hyperliquid.xyz/info", {"type": "spotMeta"}, "hl_spotmeta"),
    ("Q40", "GET", "https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=ETH&start_timestamp=1785542400000&end_timestamp=1785628800000&resolution=3600", None, "dvol"),
]


def summarize2(kind, body):
    """Cutoff-checked summary of a round-2 probe body (never prints a price dated on or after 2026-10-01)."""
    try:
        js = json.loads(body)
    except Exception:
        js = None
    if kind == "hl_funding" and isinstance(js, list):
        return summarize("P05", body)
    if kind == "llama_chart" and js:
        return summarize("P01", body)
    if kind == "dvol" and js:
        return summarize("P09", body)
    if kind == "hl_meta" and js:
        uni = js.get("universe", [])
        dl = [u["name"] for u in uni if u.get("isDelisted")]
        return f"{len(uni)} perps in the main-dex universe, {len(dl)} flagged isDelisted (e.g. {dl[:8]}); static fact", True
    if kind == "hl_spotmeta" and js:
        toks = [t.get("name", "") for t in js.get("tokens", [])]
        lst = [t for t in toks if re.search(r"HYPE|ETH|SOL", t, I) and t not in ("HYPE", "ETH", "SOL")]
        return f"{len(toks)} spot tokens; HYPE/ETH/SOL derivatives listed: {lst[:12]}; static fact", True
    if kind == "kraken_pairs" and js:
        res = js.get("result", {})
        def tier(v, k):
            t = v.get(k) or []
            return f"{t[0][1]}%" if t else "not listed"
        parts = [f"{v.get('wsname')} {v.get('status')}: maker {tier(v, 'fees_maker')}, taker {tier(v, 'fees')}"
                 for v in res.values()]
        return f"{len(res)} LST/base spot pairs, first-tier fees: {'; '.join(parts)}; static fact", True
    if kind == "kraken_analytics" and js:
        ts = js.get("timestamp") or js.get("result", {}).get("timestamp") or []
        ok = all(int(t) * (1 if int(t) > 1e12 else 1000) < CUTOFF_MS for t in ts) if ts else None
        return f"{len(ts)} daily long-short points, keys {sorted(js)[:6]}", ok
    if kind == "static" and js is not None:
        if isinstance(js, dict) and "instruments" in js:
            ins = js["instruments"]
            pf = [i for i in ins if str(i.get("symbol", "")).startswith("PF_")]
            return f"{len(ins)} Kraken Futures instruments, {len(pf)} PF_ perpetuals; static contract list", True
        if isinstance(js, dict) and "params" in js:
            return f"chain staking params: {json.dumps(js['params'])[:150]}; static fact", True
        if isinstance(js, dict) and "inflation" in js:
            return f"chain mint inflation {js['inflation']}; protocol parameter, not a market row", True
        if isinstance(js, dict) and "post_stream" in js:
            return f"Aave governance topic '{js.get('title', '')[:80]}', created {js.get('created_at', '')[:10]}; static text", True
        if isinstance(js, list):
            perps = [m for m in js if "perp" in json.dumps(m).lower()]
            return f"{len(js)} Bitstamp markets, {len(perps)} mention perp; static market list", True
    text = body[:200].decode("utf-8", "replace") if isinstance(body, bytes) else str(body)[:200]
    return " ".join(text.split())[:160], True


def probe2(out=PROBES2):
    """Round-2 probes, same record format as probe(); throttled per host, failures recorded, not raised."""
    import urllib.request
    rec, last_host = [], {}
    for pid, method, url, payload, kind in PROBE2_LIST:
        host = url.split("/")[2]
        wait = 0.6 - (time.time() - last_host.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        data = json.dumps(payload).encode() if payload else None
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"Content-Type": "application/json", "User-Agent": "edge-table-probe/2"})
        t0 = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body, status = r.read(), r.status
        except Exception as e:
            body, status = str(e).encode(), getattr(e, "code", 0)
        last_host[host] = time.time()
        try:
            summ, before = summarize2(kind, body) if status == 200 else (body[:160].decode("utf-8", "replace"), None)
        except Exception as e:
            summ, before = f"summary failed: {e}", None
        rec.append({"probe": pid, "candidate": "K" + pid[1:], "method": method, "url": url, "payload": payload,
                    "fetched_utc": t0, "http": status, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                    "summary": summ, "rows_before_2026_10_01_only": before})
        print(pid, status, len(body), summ[:140])
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    return rec


def summarize(pid, body):
    """A short, cutoff-checked summary of a probe body (never prints prices after the cutoff)."""
    try:
        js = json.loads(body)
    except Exception:
        js = None
    if pid == "P10" and js:
        res = (js.get("chart", {}).get("result") or [{}])[0]
        ts = res.get("timestamp") or []
        return f"{len(ts)} daily ETP bars (BTCE.DE), last {time.strftime('%Y-%m-%d', time.gmtime(max(ts))) if ts else '-'}", all(t * 1000 < CUTOFF_MS for t in ts)
    if pid == "P16" and js:
        res = {k: v for k, v in js.get("result", {}).items() if k != "last"}
        ts = [float(t[2]) for v in res.values() for t in v]
        last = time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime(max(ts))) if ts else '-'
        return f"{len(ts)} trades from 2025-01-28, last {last}; errors {js.get('error')}", all(t * 1000 < CUTOFF_MS for t in ts)
    if pid in ("P01", "P02", "P03", "P04", "P14", "P15") and js:
        coins = js.get("coins", {})
        parts = []
        for k, v in coins.items():
            ts = [p["timestamp"] for p in v.get("prices", [])]
            parts.append(f"{k}: {len(ts)} daily points, last {time.strftime('%Y-%m-%d', time.gmtime(max(ts))) if ts else '-'}")
        return "; ".join(parts), all(max([p["timestamp"] for p in v.get("prices", [])] or [0]) * 1000 < CUTOFF_MS for v in coins.values())
    if pid in ("P05", "P06") and isinstance(js, list):
        ts = [x["time"] for x in js]
        return f"{len(js)} funding rows, last {time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime(max(ts) / 1000)) if ts else '-'}", all(t < CUTOFF_MS for t in ts)
    if pid == "P07" and js:
        res = js.get("result", {})
        n_margin = sum(1 for v in res.values() if v.get("leverage_sell"))
        return f"{len(res)} pairs, {n_margin} with short margin (leverage_sell non-empty); static fact", True
    if pid == "P08" and isinstance(js, list):
        before = [x for x in js if int(x["date"]) * 1000 < CUTOFF_MS]
        return f"{len(before)} daily supply points before 2026-10-01 (supply, not a price; later points not kept)", True
    if pid == "P09" and js:
        d = js.get("result", {}).get("data", [])
        return f"{len(d)} hourly DVOL rows, last {time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime(max(x[0] for x in d) / 1000)) if d else '-'}", all(x[0] < CUTOFF_MS for x in d)
    if pid == "P12" and isinstance(js, list):
        hits = [x["name"] for x in js if re.search(r"airdrop|unlock|launchpad", x.get("name", ""), I)]
        return f"{len(js)} categories; matching airdrop/launchpad: {hits[:6]}", True
    text = body[:200].decode("utf-8", "replace") if isinstance(body, bytes) else str(body)[:200]
    return " ".join(text.split())[:160], True


def probe(out=PROBES):
    import urllib.request
    rec, last_host = [], {}
    for pid, method, url, payload in PROBE_LIST:
        host = url.split("/")[2]
        wait = 0.6 - (time.time() - last_host.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        data = json.dumps(payload).encode() if payload else None
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"Content-Type": "application/json", "User-Agent": "edge-table-probe/1"})
        t0 = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body, status = r.read(), r.status
        except Exception as e:   # recorded, not raised: a failed probe is a finding
            body, status = str(e).encode(), getattr(e, "code", 0)
        last_host[host] = time.time()
        try:
            summ, before = summarize(pid, body) if status == 200 else (body[:160].decode("utf-8", "replace"), None)
        except Exception as e:
            summ, before = f"summary failed: {e}", None
        rec.append({"probe": pid, "method": method, "url": url, "payload": payload, "fetched_utc": t0,
                    "http": status, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                    "summary": summ, "rows_before_2026_10_01_only": before})
        print(pid, status, len(body), summ[:120])
    for hid, cand, rel in HELD:
        f = ROOT / rel
        body = f.read_bytes() if f.exists() else b""
        rec.append({"probe": hid, "method": "HELD", "url": rel, "candidate": cand,
                    "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "http": 200 if body else 0,
                    "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                    "summary": "held pool file (provenance in docs/provenance/); cut before 2026-10-01 by its fetcher",
                    "rows_before_2026_10_01_only": None})
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", nargs="?", default="build", choices=["build", "probe", "probe2"])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "probe":
        probe()
        return 0
    if args.cmd == "probe2":
        probe2()
        return 0
    table, round_rows, view = build()
    want = {OUT_TABLE: to_csv(table), OUT_ROUNDS: to_csv(round_rows), OUT_VIEW: view}
    if args.check:
        stale = [p for p, text in want.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        for p in stale:
            print(f"{p.relative_to(ROOT)} is stale: run python scripts/edge_table.py")
        if not stale:
            print("Edge table matches the registry.")
        return 1 if stale else 0
    for p, text in want.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        print(f"wrote {p.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
