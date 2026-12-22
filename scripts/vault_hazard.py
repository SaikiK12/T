"""Drain hazard of perp-DEX house vaults and LP pools, measured on a pool-year denominator (VAULTHAZARD unit,
2026-12-22). A descriptive risk estimate; no lane is registered.

Question (docs/reviews/vaults_repro_20261222.md sec. 4): what a deposit in HLP or LLP keeps depends on the yearly
chance of a drain, which that review could only assume. This script measures it.

- Denominator: every perp-DEX liquidity-provider pool or house vault with a public TVL history on DefiLlama
  (https://api.llama.fi/protocols, https://api.llama.fi/protocol/<slug>), pool-years with TVL >= $10M (and >= $1M),
  2021-01-01 .. 2026-11-10.
- Numerator: drains, a loss to depositors of at least 5% of the pool's value within 7 days from an exploit, oracle
  manipulation, bad debt or a liquidation cascade, a venue failure or a governance action. Withdrawals are not drains.
  Share prices where they exist (data/vaults_20261222), else DefiLlama's hack list and post-mortems (events.csv).
- Fit: Garwood (exact Poisson) 90% intervals; Jeffreys posterior Gamma(k + 0.5, pool-years) for the Monte Carlo of a
  deposit's annual loss (HLP only, LLP only, half and half with independent or fully correlated drains) plus a
  separate venue-failure line.

The cut: R446 (HLP, LLP) and R447 (LLP) score days from 2026-11-11, so nothing at or after 2026-11-11 00:00 UTC is
written or printed. Each protocol answer is parsed in memory and cut; only the kept TVL points are saved, never a
current TVL, APR or token balance. The raw body's sha256 and the count of dropped points are logged.

usage:
  python scripts/vault_hazard.py fetch [--only-meta] [--limit N]   # resumable, 1 request a second
  python scripts/vault_hazard.py fit [--draws 200000] [--seed 20261222]
"""
import argparse
import csv
import hashlib
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATA = ROOT / "data" / "vault_hazard_20261222"
OUT = ROOT / "docs" / "reviews" / "vault_hazard_20261222"
VAULTS = ROOT / "data" / "vaults_20261222"

CUT_S = int(datetime(2026, 11, 11, tzinfo=timezone.utc).timestamp())   # first reserved instant (R446/R447 day 1)
START_S = int(datetime(2021, 1, 1, tzinfo=timezone.utc).timestamp())
LLAMA = "https://api.llama.fi"
UA = {"User-Agent": "Mozilla/5.0 (research; T lab VAULTHAZARD)", "Accept": "application/json"}
THROTTLE_S = 1.0
META_KEEP = ("id", "name", "slug", "category", "chains", "parentProtocol", "listedAt", "url", "audits", "forkedFrom")

# Design class of each DefiLlama protocol that matters here (this unit's reading of the protocol's docs/methodology):
#   house  - a protocol vault that market-makes or liquidates for the venue (depositors own its P&L)
#   pool   - a liquidity pool that is the traders' counterparty (GLP style) or lends their leverage
#   venue  - an order book or margin venue: depositors are traders or lenders; their risk is the venue-failure line
# A protocol's DefiLlama TVL is used as the pool's size; for some pool designs it also counts traders' collateral
# (Gains, Ostium, Synthetix), so their pool-years are an upper bound and their hazard a lower bound.
POOLS = {
    "hyperliquid-hlp": ("HLP", "house"), "lighter-llp": ("Lighter LLP", "house"),
    "gmx-v1-evm": ("GMX v1 GLP", "pool"), "gmx-evm": ("GMX v2 GM/GLV", "pool"), "gmx-solana": ("GMX Solana GM", "pool"),
    "jupiter-perpetual-exchange": ("Jupiter JLP", "pool"), "gains-network": ("Gains gDAI/gUSDC/gETH", "pool"),
    "mux-perps": ("MUX MLP", "pool"), "ostium": ("Ostium OLP", "pool"), "level-perps": ("Level LLP (BNB/Arb)", "pool"),
    "kiloex": ("KiloEx vault", "pool"), "mummy-finance": ("Mummy MMY LP", "pool"), "vela-exchange": ("Vela VLP", "pool"),
    "hmx": ("HMX HLP", "pool"), "typus-perp": ("Typus TLP", "pool"), "wasabi-perps": ("Wasabi vaults", "pool"),
    "arcus-perps": ("Arcus Perps pool", "pool"), "mars-perps": ("Mars perps vault", "pool"),
    "aftermath-aflp": ("Aftermath afLP", "pool"), "synthetix-v3": ("Synthetix v3 LP", "pool"),
    "synthetix-v1+v2": ("Synthetix v2 debt pool", "pool"), "perennial-v1": ("Perennial v1 makers", "pool"),
    "perennial-v2": ("Perennial v2 makers", "pool"), "polynomial-trade": ("Polynomial LP", "pool"),
    "pika": ("Pika vault", "pool"), "pika-v4": ("Pika v4 vault", "pool"), "gambit-trade": ("Gambit vault", "pool"),
    "gambit-financial": ("Gambit Financial", "pool"), "tigris": ("Tigris vault", "pool"),
    "kinetix-derivatives": ("Kinetix KLP", "pool"), "kinetix-derivatives-v2": ("Kinetix v2 KLP", "pool"),
    "metavault-derivatives-v2": ("Metavault MVLP", "pool"), "mycelium-perpetual-swaps": ("Mycelium MLP", "pool"),
    "unidex-perp": ("UniDex vault", "pool"), "holdstation-defutures": ("Holdstation vault", "pool"),
    "myx-finance": ("MYX MLP", "pool"), "adrena-protocol": ("Adrena ALP", "pool"), "flashtrade": ("Flash FLP", "pool"),
    "sudo-perps": ("Sudo SLP", "pool"), "elfi-protocol": ("ELFi pool", "pool"), "derivio": ("Derivio pool", "pool"),
    "velar-perps": ("Velar perps pool", "pool"), "filament-v1": ("Filament pool", "pool"),
    "filament-beta": ("Filament beta pool", "pool"), "dtx-derivatives": ("DTX pool", "pool"),
    "fwx-derivatives": ("FWX pool", "pool"), "bmx-classic-perps": ("BMX BLT", "pool"),
    "bmx-freestyle": ("BMX Freestyle vault", "pool"), "el-dorado-exchange": ("El Dorado ELP", "pool"),
    "krav": ("KRAV vault", "pool"), "logx-v1": ("LogX v1 LLP", "pool"), "logx-v2": ("LogX v2 LLP", "pool"),
    "morphex-v1-perps": ("Morphex MLP", "pool"), "morphex-v2": ("Morphex v2 pool", "pool"),
    "navigator": ("Navigator pool", "pool"), "sharwa.finance": ("Sharwa lending pool", "pool"),
    "dydx-v3": ("dYdX v3", "venue"), "dydx-v4": ("dYdX v4 (MegaVault inside)", "venue"),
    "drift-trade": ("Drift (vaults, insurance inside)", "venue"), "mango-markets-v3": ("Mango v3", "venue"),
    "mango-markets-v4-perps": ("Mango v4 perps", "venue"), "vertex-perps": ("Vertex", "venue"),
    "perpetual-protocol": ("Perpetual Protocol", "venue"), "zeta": ("Zeta", "venue"), "cypher": ("Cypher", "venue"),
    "injective-perps": ("Injective perps", "venue"), "bluefin-pro": ("Bluefin Pro", "venue"),
    "bluefin-legacy": ("Bluefin legacy", "venue"), "aevo-perps": ("Aevo", "venue"),
    "extended-perps": ("Extended", "venue"), "rabbitx": ("RabbitX", "venue"), "zkx": ("ZKX", "venue"),
    "bsx-exchange": ("BSX", "venue"), "vest-markets": ("Vest", "venue"), "derive-v2": ("Derive v2", "venue"),
    "satori-perp": ("Satori", "venue"), "derivadex": ("DerivaDEX", "venue"), "nado-perps": ("Nado", "venue"),
    "lighter-robinhood-perps": ("Lighter Robinhood", "venue"), "aftermath-perps": ("Aftermath perps", "venue"),
    "futureswap": ("Futureswap pool", "pool"), "synfutures-v3": ("SynFutures v3 oAMM LP", "pool"),
    "surf-protocol": ("Surf vault", "pool"), "reya-perps": ("Reya passive pool", "pool"),
    "storm-trade": ("Storm vault", "pool"), "moonlander": ("Moonlander pool", "pool"),
    "fulcrom-perps": ("Fulcrom FLP", "pool"), "equation-v1": ("Equation v1 pool", "pool"), "afx-lp": ("AFX LP", "pool"),
    "madmex": ("Madmex MLP", "pool"), "levana-perps": ("Levana LP", "pool"), "ktx-perps": ("KTX KLP", "pool"),
    "satoshi-perps": ("Satoshi Perps pool", "pool"), "quickperps": ("QuickPerps QLP", "pool"),
    "cyberperp": ("Cyberperp pool", "pool"), "parcl-v3": ("Parcl v3 LP", "pool"),
    "apex-pro": ("ApeX Pro", "venue"), "apex-omni": ("ApeX Omni", "venue"), "ethereal-dex": ("Ethereal", "venue"),
    "01": ("01 Exchange", "venue"), "decibel": ("Decibel", "venue"), "bfx-(blast-futures)": ("BFX", "venue"),
    "blitz-perps": ("Blitz", "venue"), "phoenix-perp": ("Phoenix perps", "venue"), "risex": ("RISEx", "venue"),
    "zo-perps": ("ZO", "venue"), "bulk": ("BULK", "venue"), "antarctic": ("Antarctic", "venue"),
}
# Protocols above $1M that are not perp-DEX LP pools or house vaults (synthetics, options, rate swaps, leveraged
# tokens, lending-based margin) or whose design this unit could not read in time are left out and listed in
# denominator.csv with kind 'excluded'.


# --------------------------------------------------------------------------------------------------------- fetch
def _get(url, tries=4):
    """GET with backoff on 429/5xx; returns raw bytes."""
    delay = 2.0
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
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


def _log(entry):
    path = DATA / "fetch_log.json"
    log = json.loads(path.read_text()) if path.exists() else []
    log.append(entry)
    path.write_text(json.dumps(log, indent=1))


def fetch_meta():
    """The protocol list, trimmed to static fields (no TVL, no market cap, no change figures)."""
    raw = _get(f"{LLAMA}/protocols")
    rows = json.loads(raw)
    keep = [{k: p.get(k) for k in META_KEEP} for p in rows]
    (DATA / "protocols_meta.json").write_text(json.dumps(keep, indent=0))
    _log({"url": f"{LLAMA}/protocols", "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
          "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "kept": len(keep),
          "note": "static fields only; current tvl/mcap/change fields dropped unread"})
    return keep


def cut_tvl(series):
    """Keep TVL points dated before the cut; returns (kept rows, dropped count)."""
    kept, dropped = [], 0
    for pt in series or []:
        d = int(float(pt.get("date", 0)))
        if d >= CUT_S:
            dropped += 1
            continue
        kept.append((d, float(pt.get("totalLiquidityUSD") or 0.0)))
    return kept, dropped


def fetch_protocol(slug, lock=None):
    """One protocol's TVL history (total, cut), hallmarks before the cut and the methodology text. Resumable."""
    tvl_path = DATA / "tvl" / f"{slug}.csv"
    if tvl_path.exists():
        return "cached"
    raw = _get(f"{LLAMA}/protocol/{slug}")
    body = json.loads(raw)
    kept, dropped = cut_tvl(body.get("tvl"))
    tvl_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = tvl_path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ts_s", "tvl_usd"])
        w.writerows(kept)
    hall = []
    for h in body.get("hallmarks") or []:
        try:
            if int(float(h[0])) < CUT_S:
                hall.append([int(float(h[0])), str(h[1])])
        except (TypeError, ValueError, IndexError):
            continue
    info = {"slug": slug, "name": body.get("name"), "category": body.get("category"),
            "parentProtocol": body.get("parentProtocol"), "methodology": body.get("methodology"),
            "hallmarks": hall, "misrepresentedTokens": body.get("misrepresentedTokens")}
    (DATA / "info").mkdir(parents=True, exist_ok=True)
    (DATA / "info" / f"{slug}.json").write_text(json.dumps(info, indent=1))
    tmp.replace(tvl_path)                            # the csv is the resume marker: written last
    entry = {"url": f"{LLAMA}/protocol/{slug}", "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "kept": len(kept), "dropped": dropped}
    if lock is None:
        _log(entry)
    else:
        with lock:
            _log(entry)
    return "fetched"


def candidates(meta):
    """Slugs to fetch: every DefiLlama 'Derivatives' protocol plus named vault/pool protocols in other categories."""
    pat = re.compile(r"\b(HLP|LLP|GLP|JLP|MLP|ALP|OLP|GLV|MegaVault|gTrade|Gains|vault|perp|perps|perpetual)\b", re.I)
    out = []
    for p in meta:
        cat = p.get("category") or ""
        if cat == "Derivatives" or (cat in ("Yield", "Insurance", "Services", "Yield Aggregator", "Liquidity manager",
                                            "Options Vault", "Dexs", "Dexes") and pat.search(p.get("name") or "")):
            out.append(p["slug"])
    return sorted(set(out))


def cmd_fetch(args):
    DATA.mkdir(parents=True, exist_ok=True)
    meta_path = DATA / "protocols_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else fetch_meta()
    if args.only_meta:
        print(len(meta), "protocols in the list;", len(candidates(meta)), "candidates")
        return
    known = [s for s in POOLS if s in {p["slug"] for p in meta}]
    slugs = args.slugs or (known + [s for s in candidates(meta) if s not in set(known)])
    if args.limit:
        slugs = slugs[: args.limit]
    todo = [s for s in slugs if not (DATA / "tvl" / f"{s}.csv").exists()]
    import threading
    from concurrent.futures import ThreadPoolExecutor
    lock = threading.Lock()

    def one(s):
        try:
            fetch_protocol(s, lock)
        except Exception as e:                       # noqa: BLE001 - logged and skipped, resumable
            with lock:
                _log({"url": f"{LLAMA}/protocol/{s}", "error": repr(e)[:200],
                      "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")})

    t_end = time.time() + args.budget_s
    with ThreadPoolExecutor(max_workers=3) as ex:    # requests start at most once a second (THROTTLE_S)
        for s in todo:
            if time.time() > t_end:
                break
            ex.submit(one, s)
            time.sleep(THROTTLE_S)
    left = sum(1 for s in slugs if not (DATA / "tvl" / f"{s}.csv").exists())
    print(f"{len(slugs)} slugs, {len(todo)} to fetch at start, {left} left")


# ------------------------------------------------------------------------------------------------ pure functions
def pool_years(ts_s, tvl, threshold, start_s=START_S, end_s=CUT_S, max_gap_days=7.0):
    """Years a pool spent at or above `threshold`: each point covers the time to the next point (at most
    `max_gap_days`, so a hole in the history is not counted), clipped to [start_s, end_s)."""
    t = np.asarray(ts_s, dtype=float)
    v = np.asarray(tvl, dtype=float)
    if len(t) == 0:
        return 0.0
    o = np.argsort(t)
    t, v = t[o], v[o]
    nxt = np.append(t[1:], end_s)
    seg_end = np.minimum(nxt, t + max_gap_days * 86400.0)
    lo = np.clip(t, start_s, end_s)
    hi = np.clip(seg_end, start_s, end_s)
    dur = np.where(v >= threshold, np.maximum(hi - lo, 0.0), 0.0)
    return float(dur.sum() / 86400.0 / 365.25)


def garwood(k, exposure=1.0, conf=0.90):
    """Exact (Garwood) Poisson interval for k events in `exposure` units: chi2(a/2, 2k)/2 and chi2(1-a/2, 2k+2)/2."""
    from scipy.stats import chi2
    a = 1.0 - conf
    lo = 0.0 if k == 0 else chi2.ppf(a / 2.0, 2 * k) / 2.0
    hi = chi2.ppf(1.0 - a / 2.0, 2 * k + 2) / 2.0
    return lo / exposure, hi / exposure


def drain_episodes(ts_s, price, threshold=0.05, window_days=7.0):
    """Episodes where a share price loses at least `threshold` within `window_days`: for every stamp, the worst later
    price inside the window against it. Overlapping windows merge. Returns [(start_ts, worst_ts, worst_return)]."""
    t = np.asarray(ts_s, dtype=float)
    p = np.asarray(price, dtype=float)
    hits = []
    for i in range(len(t)):
        j = np.where((t > t[i]) & (t <= t[i] + window_days * 86400.0 + 1.0))[0]
        if len(j) == 0:
            continue
        r = p[j] / p[i] - 1.0
        m = int(np.argmin(r))
        if r[m] <= -threshold:
            hits.append((t[i], t[j[m]], float(r[m])))
    out = []
    for s, w, r in hits:
        if out and s <= out[-1][1]:
            if r < out[-1][2]:
                out[-1] = (out[-1][0], w, r)
            continue
        out.append((s, w, r))
    return out


def classify_move(tvl_change, share_change, threshold=0.05):
    """A drop in a pool's value is a drain only when the depositors' share price fell by `threshold`; a TVL drop with
    the share price intact is a withdrawal (or a market move of the pool's assets for unhedged pools)."""
    if share_change is not None and not (isinstance(share_change, float) and math.isnan(share_change)) \
            and share_change <= -threshold:
        return "drain"
    if tvl_change <= -threshold:
        return "withdrawal"
    return "none"


def _year_loss(rng, n, k, exposure, sev):
    """Predictive annual loss fraction: hazard ~ Gamma(k + 0.5, exposure), N ~ Poisson, severities resampled."""
    lam = rng.gamma(k + 0.5, 1.0 / exposure, size=n)
    cnt = rng.poisson(lam)
    m = int(cnt.max()) if n else 0
    if m == 0:
        return np.zeros(n)
    s = np.asarray(sev, dtype=float)[rng.integers(0, len(sev), size=(n, m))]
    keep = np.arange(m)[None, :] < cnt[:, None]
    return 1.0 - np.prod(np.where(keep, 1.0 - s, 1.0), axis=1)


def simulate_option(seed, n, drain, venue, option="single"):
    """Annual loss of a deposit (fraction). drain/venue = (events, exposure_years, severities). option: 'single'
    (one vault; also the half-and-half book with fully correlated drains), 'half_indep' (two vaults on two venues,
    drains and venue failures independent)."""
    rng = np.random.default_rng(seed)

    def one():
        ld = _year_loss(rng, n, *drain)
        lv = _year_loss(rng, n, *venue) if venue else np.zeros(n)
        return 1.0 - (1.0 - ld) * (1.0 - lv)
    if option == "single":
        return one()
    if option == "half_indep":
        return 0.5 * one() + 0.5 * one()
    raise ValueError(option)


# --------------------------------------------------------------------------------------------------------- fit
HACKS = VAULTS / "llama_hacks.json"
# Hack-list events on perp-DEX pools or venues, 2021-01-01 .. 2026-11-10 (DefiLlama names; 53 name matches read, these
# are the ones on a protocol in POOLS). line: 'pool' = pool-level drain line, 'venue' = venue-failure line.
# final_frac: the loss left to depositors after returns, from the hack list's returnedFunds/description; None = not known.
HACK_EVENTS = [
    ("Drift Trade", "2022-05-11", "drift-trade", "venue", "bad debt (risk-parameter abuse in the LUNA crash)",
     0.0, "yes: shortfall covered, $14.5M returned (hack list)"),
    ("GMX V1 EVM", "2022-09-18", "gmx-v1-evm", "pool", "oracle manipulation (AVAX)", None, "not known"),
    ("Mango Markets V3", "2022-10-11", "mango-markets-v3", "venue", "oracle manipulation, bad debt", None,
     "partly (DAO settlement; not verified here)"),
    ("Level Perps", "2023-05-01", "level-perps", "pool", "exploit of referral rewards (LVL, not the pool)", 0.0,
     "pool not hit"),
    ("El Dorado Exchange", "2023-05-30", "el-dorado-exchange", "pool", "oracle manipulation", None, "mostly returned"),
    ("Cypher", "2023-08-07", "cypher", "venue", "price manipulation", None, "not known"),
    ("dYdX V3", "2023-11-18", "dydx-v3", "venue", "manipulation; insurance fund paid", 0.0, "depositors not hit"),
    ("Levana Perps", "2023-12-27", "levana-perps", "pool", "stale oracle (13 days, 12-13..12-26)", None, "not known"),
    ("KiloEx", "2025-04-14", "kiloex", "pool", "oracle manipulation", "returned", "90% returned in days"),
    ("GMX V1 EVM", "2025-07-09", "gmx-v1-evm", "pool", "exploit (reentrancy)", "returned",
     "$40M returned 07-12, attacker kept a bounty"),
    ("Typus Perp", "2025-10-15", "typus-perp", "pool", "oracle misconfiguration (exploit)", None, "not known"),
    ("Mars Perps", "2025-12-14", "mars-perps", "pool", "funding-rate arbitrage", None, "not known"),
    ("FutureSwap", "2025-12-16", "futureswap", "pool", "governance attack (flash-loan vote)", None, "not known"),
    ("FutureSwap", "2026-01-10", "futureswap", "pool", "exploit (collateral accounting)", None, "not known"),
    ("Velar Perps", "2026-02-19", "velar-perps", "pool", "oracle timing", None, "not known"),
    ("Drift Trade", "2026-04-01", "drift-trade", "venue", "venue failure (admin takeover, fake collateral)", None,
     "not known"),
    ("Wasabi Perps", "2026-04-30", "wasabi-perps", "pool", "exploit (deployer key)", None, "not known"),
    ("Ostium", "2026-07-15", "ostium", "pool", "exploit (oracle signing key compromised)", None, "not known"),
    ("FlashTrade", "2026-07-21", "flashtrade", "pool", "exploit (SDK validation)", None, "not known"),
    ("AFX Bridge", "2026-07-22", "afx-lp", "venue", "venue failure (bridge validator keys)", None, "not known"),
    ("RISEx", "2026-08-03", "risex", "venue", "misconfigured withdrawal permission", 0.0,
     "yes: XLP depositors compensated from fees (hack list)"),
    ("Arcus Perps", "2026-11-10", "arcus-perps", "pool", "exploit (subaccount accounting)", 0.0,
     "yes: fully returned (hack list)"),
]


# Recovery outcomes read in post-mortems (web search/web_fetch 2026-12-22). (name, day) -> (final rule, text, source).
# final rule: a float = final loss fraction; ("recovered", x) = loss at the event x (1 - x).
RECOVERY = {
    ("GMX V1 EVM", "2025-07-09"): (0.0, "yes: about $44M distributed as GLV incl. $2M from the DAO treasury",
                                   "https://www.theblock.co/news/ecosystems/2025-08-14-gmx-44-million-compensation-plan-366890 "
                                   "(search snippet; page 403); https://gov.gmx.io/t/glp-distribution-plan-of-action/4703"),
    ("Mango Markets V3", "2022-10-11"): (0.0, "largely: $67M returned by the attacker, DAO voted 42M USDC for v3 "
                                         "depositor reimbursements (pro-rata rate not verified)",
                                         "https://dailyhodl.com/2022/10/21/mango-dao-unanimously-approves-42000000-"
                                         "reimbursement-proposal/ (search snippet)"),
    ("Ostium", "2026-07-15"): (("recovered", 649967.55 / 23752746.0),
                               "partly: 649,968 USDC recovered pays losses <= 1,000 USDC in full; larger holders get "
                               "pro-rata recoveries, not guaranteed",
                               "https://docs.ostium.com/legal/olp-recovery-plan-terms (fetched 2026-12-22, sec. 4.3, 5.2, 9.1)"),
    ("Drift Trade", "2026-04-01"): (("recovered", 0.010421), "no: recovery token redeemable for 0.0104 USDT per $ of loss "
                                    "on 2026-12-15; relaunch wound down",
                                    "https://cryptoslate.com/drifts-comeback-fails-as-victims-of-its-285-million-hack-"
                                    "face-one-cent-on-the-dollar/ (fetched 2026-12-22)"),
    ("AFX Bridge", "2026-07-22"): (None, "not known: 30% bounty offered for a 70% return",
                                   "https://cryptobriefing.com/afx-trade-exploiter-white-hat-deal/ (search snippet)"),
}


def load_tvl(slug):
    p = DATA / "tvl" / f"{slug}.csv"
    if not p.exists():
        return pd.DataFrame(columns=["ts_s", "tvl_usd"])
    d = pd.read_csv(p)
    return d[d.ts_s < CUT_S].sort_values("ts_s")


def hlp_series():
    """HLP size: DefiLlama from its first point; before that HLP's own account value (vaultDetails allTime steps)."""
    ll = load_tvl("hyperliquid-hlp")
    own = pd.read_csv(VAULTS / "hlp_alltime.csv")
    own = pd.DataFrame({"ts_s": own.ts_ms // 1000, "tvl_usd": own.account_value})
    first = ll.ts_s.min() if len(ll) else CUT_S
    return pd.concat([own[own.ts_s < first], ll]).sort_values("ts_s")


def llp_prices():
    d = pd.read_csv(VAULTS / "llp_share_prices.csv")
    return d[d.ts_ms < CUT_S * 1000]


def tvl_before(slug, ts):
    d = hlp_series() if slug == "hyperliquid-hlp" else load_tvl(slug)
    b = d[d.ts_s < ts]
    return float(b.tvl_usd.iloc[-1]) if len(b) else float("nan")


def denominator(meta):
    """Per protocol: kind, first date, pool-years at >= $10M and >= $1M; LLP from its share-price history."""
    rows = []
    names = {p["slug"]: p for p in meta}
    for f in sorted((DATA / "tvl").glob("*.csv")):
        s = f.stem
        d = hlp_series() if s == "hyperliquid-hlp" else load_tvl(s)
        if d.empty or d.tvl_usd.max() < 1e6:
            continue
        gap = 15.0 if s == "hyperliquid-hlp" else 7.0          # HLP's own history before 2024-12 is 14-day steps
        kind = POOLS.get(s, ("", "excluded"))[1]
        row = {"slug": s, "name": names.get(s, {}).get("name"), "category": names.get(s, {}).get("category"),
               "kind": kind, "label": POOLS.get(s, ("",))[0],
               "max_tvl_musd": round(float(d.tvl_usd.max()) / 1e6, 2),
               "py_10m": pool_years(d.ts_s, d.tvl_usd, 1e7, max_gap_days=gap),
               "py_1m": pool_years(d.ts_s, d.tvl_usd, 1e6, max_gap_days=gap)}
        rows.append(row)
    # LLP: DefiLlama starts 2026-10-21; its share price starts 2025-01-17. Size before 10-21 is not in any saved
    # source, so LLP is counted from its first share price on the stated assumption that it held >= $10M.
    lp = llp_prices()
    t0 = int(lp.ts_ms.min() // 1000)
    for r in rows:
        if r["slug"] == "lighter-llp":
            llama_first = int(load_tvl("lighter-llp").ts_s.min())
            extra = (llama_first - t0) / 86400.0 / 365.25
            r["py_10m"] += extra
            r["py_1m"] += extra
            r["note"] = f"+{extra:.2f} y before DefiLlama's first point, assumed >= $10M"
    return pd.DataFrame(rows)


def build_events(den):
    """Event table: hack-list events (loss fraction = amount / TVL before) plus share-price episodes."""
    hacks = json.loads(HACKS.read_text())
    rows = []
    for name, day, slug, line, cause, final, whole in HACK_EVENTS:
        t_day = int(pd.Timestamp(day, tz="UTC").timestamp())
        h = [x for x in hacks if x["name"] == name and abs(int(x["date"]) - t_day) < 86400]
        if not h:
            raise SystemExit(f"hack-list event not found: {name} {day}")
        h = h[0]
        amt = float(h.get("amount") or 0.0)
        ret = float(h.get("returnedFunds") or 0.0)
        tv = tvl_before(slug, int(h["date"]))
        gross = min(1.0, amt / tv) if tv and tv > 0 else float("nan")
        src2 = ""
        if (name, day) in RECOVERY:
            final, whole, src2 = RECOVERY[(name, day)]
        if final == "returned":
            fin = max(0.0, (amt - ret) / tv)
        elif final is None:
            fin = gross
        elif isinstance(final, tuple):
            fin = gross * (1.0 - final[1])
        else:
            fin = float(final)
        rows.append({"date": day, "slug": slug, "pool": POOLS[slug][0], "line": line, "cause": cause,
                     "source": "DefiLlama hack list (api.llama.fi/hacks, fetched 2026-12-22, data/vaults_20261222/"
                               "llama_hacks.json): " + (h.get("classification") or "") + "; " +
                               (h.get("technique") or ""),
                     "loss_usd": amt, "returned_usd": ret, "tvl_before_usd": tv, "loss_frac": gross,
                     "final_frac": fin, "final_known": final is not None, "made_whole": whole,
                     "recovery_source": src2})
    # LLP share price (Lighter API pool_info, data/vaults_20261222/llp_share_prices.csv): 7-day episodes
    lp = llp_prices()
    for s, w, r in drain_episodes(lp.ts_ms / 1000.0, lp.share_price, 0.05, 7.0):
        day = pd.Timestamp(w, unit="s").strftime("%Y-%m-%d")
        rows.append({"date": day, "slug": "lighter-llp", "pool": "Lighter LLP", "line": "pool",
                     "cause": "liquidation cascade (crash day; LLP market-making and backstop losses)",
                     "source": "Lighter API share prices (data/vaults_20261222/llp_share_prices.csv)",
                     "loss_usd": float("nan"), "returned_usd": 0.0, "tvl_before_usd": float("nan"),
                     "loss_frac": -r, "final_frac": -r, "final_known": True,
                     "made_whole": "no reimbursement; recovered from later earnings"})
    # HLP's JELLY step (2025-03-12 -> 03-26): positive, listed as a non-drain
    hs = pd.read_csv(ROOT / "docs" / "reviews" / "vaults_repro_20261222" / "hlp_steps.csv")
    hs["end"] = pd.to_datetime(hs.end, format="mixed", utc=True)
    j = hs[(hs.end >= pd.Timestamp("2025-03-26", tz="UTC")) & (hs.end < pd.Timestamp("2025-03-28", tz="UTC"))]
    if len(j):
        rows.append({"date": "2025-03-26", "slug": "hyperliquid-hlp", "pool": "HLP", "line": "none",
                     "cause": "JELLY squeeze; validators delisted the market (governance action)",
                     "source": "HL vaultDetails allTime step (docs/reviews/vaults_repro_20261222/hlp_steps.csv)",
                     "loss_usd": float("nan"), "returned_usd": 0.0, "tvl_before_usd": float(j.a0.iloc[0]),
                     "loss_frac": -float(j.simple.iloc[0]), "final_frac": -float(j.simple.iloc[0]),
                     "final_known": True, "made_whole": "no loss: step +%.2f%%" % (100 * float(j.simple.iloc[0]))})
    ev = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    ev["tvl_ge_10m"] = (ev.tvl_before_usd >= 1e7) | ((ev.slug == "lighter-llp") & ev.tvl_before_usd.isna())
    ev["tvl_ge_1m"] = (ev.tvl_before_usd >= 1e6) | ((ev.slug == "lighter-llp") & ev.tvl_before_usd.isna())
    ev["drain"] = (ev.line != "none") & (ev.loss_frac >= 0.05)
    return ev


def hlp_withdrawal_screen():
    """HLP steps (>= $10M): account value down >= 5% with the step return above -5% is a withdrawal."""
    hs = pd.read_csv(ROOT / "docs" / "reviews" / "vaults_repro_20261222" / "hlp_steps.csv")
    hs["end"] = pd.to_datetime(hs.end, format="mixed", utc=True)
    hs = hs[hs.a0 >= 1e7]
    a1 = hs.a0 + hs.dpnl + hs.flow
    tv_ch = a1 / hs.a0 - 1.0
    cls = [classify_move(float(a), float(b)) for a, b in zip(tv_ch, hs.simple)]
    return pd.DataFrame({"end": hs.end.dt.strftime("%Y-%m-%d"), "tvl_change": tv_ch, "share_return": hs.simple,
                         "class": cls})


def hedged_screen():
    """7-day losses of the vaults review's hedged pool books (GM ETH-USDC hedged with ETH, JLP with SOL/ETH/BTC):
    a loss there is the pool's own P&L after the market hedge (traders' wins, hedge error, or a drain)."""
    rows = []
    for name in ("hedged_G", "hedged_J"):
        d = pd.read_csv(ROOT / "docs" / "reviews" / "vaults_repro_20261222" / f"{name}.csv", parse_dates=["day"])
        d = d[d.day <= "2026-11-10"]
        nav = (1.0 + d.net).cumprod()
        ts = (d.day.astype("int64") // 10**9).values
        eps = drain_episodes(ts, nav.values, 0.05, 7.0)
        worst = float((nav.shift(-7) / nav - 1.0).min())
        rows.append({"book": name, "first": d.day.min().strftime("%Y-%m-%d"), "last": d.day.max().strftime("%Y-%m-%d"),
                     "worst_7d": worst, "episodes": "; ".join(
                         f"{pd.Timestamp(a, unit='s'):%Y-%m-%d}..{pd.Timestamp(b, unit='s'):%Y-%m-%d} {100 * r:.2f}%"
                         for a, b, r in eps)})
    return pd.DataFrame(rows)


def cause_group(cause):
    c = cause.lower()
    if "venue failure" in c:
        return "venue failure"
    if "governance" in c:
        return "governance"
    if "liquidation" in c or "bad debt" in c:
        return "bad debt / liquidation cascade"
    if "oracle" in c and "key" not in c:
        return "oracle manipulation"
    return "exploit"


STAKES = (2000, 50000)
FIXED_EUR = {2000: 12.0, 50000: 60.0}            # vaults review sec. 4 (EUR->USDC round trip 0.1% + transfers)
TAIL_BUDGET = 0.20                               # keep the 1-in-20-year loss under 20% of the stake


def in_sample_excess():
    """2026 to 11-10 in-sample excess over the T-bill (bp/day) from the vaults review's summary.csv, and the T-bill
    leg recomputed with scripts/vault_repro.tbill (lab.tbill.daily_from_discount, one-day lag)."""
    from scripts import vault_repro
    s = pd.read_csv(ROOT / "docs" / "reviews" / "vaults_repro_20261222" / "summary.csv")
    w = s[s.window == "2026 to 11-10"].set_index("vault")
    hlp, llp = float(w.loc["HLP (14-day steps)", "excess_bp_day"]), float(w.loc["LLP", "excess_bp_day"])
    _, tb = vault_repro.tbill()
    tb26 = float(tb.loc["2026-01-01":"2026-11-10"].mean() * 1e4)
    return {"HLP only": hlp, "LLP only": llp, "half and half": 0.5 * (hlp + llp)}, tb26


def _option_row(case, opt, loss, excess_bp, tb_bp):
    el = float(loss.mean())
    q95 = float(np.quantile(loss, 0.95))
    el_bp = el * 1e4 / 365.0
    row = {"case": case, "option": opt, "expected_loss_pct_yr": 100 * el, "expected_loss_bp_day": el_bp,
           "one_in_20_pct": 100 * q95, "one_in_100_pct": 100 * float(np.quantile(loss, 0.99)),
           "p_any_loss_pct": 100 * float((loss > 0).mean()), "p_loss_ge_20_pct": 100 * float((loss >= 0.2).mean()),
           "excess_in_sample_bp_day": excess_bp, "tbill_bp_day": tb_bp,
           "max_deposit_share_for_20pct": min(1.0, TAIL_BUDGET / q95) if q95 > 0 else 1.0}
    for st in STAKES:
        fx = FIXED_EUR[st] / st * 1e4 / 365.0
        net = excess_bp - el_bp - fx
        row[f"net_excess_bp_day_{st // 1000}k"] = net
        row[f"eur_yr_over_cash_{st // 1000}k"] = net * 365.0 / 1e4 * st
        row[f"eur_yr_total_{st // 1000}k"] = (net + tb_bp) * 365.0 / 1e4 * st
        row[f"one_in_20_eur_{st // 1000}k"] = q95 * st
    return row


def cmd_fit(args):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = json.loads((DATA / "protocols_meta.json").read_text())
    parent = {p["slug"]: (p.get("parentProtocol") or p["slug"]) for p in meta}
    den = denominator(meta)
    den.to_csv(OUT / "denominator.csv", index=False)
    pools = den[den.kind.isin(["pool", "house"])]
    allv = den[den.kind.isin(["pool", "house", "venue"])].copy()
    allv["parent"] = allv.slug.map(lambda s: parent.get(s, s))
    py = {t: float(pools[f"py_{t}"].sum()) for t in ("10m", "1m")}
    vy = {t: float(allv.groupby("parent")[f"py_{t}"].max().sum()) for t in ("10m", "1m")}
    vy_sum = {t: float(allv[f"py_{t}"].sum()) for t in ("10m", "1m")}
    n_pools = {t: int((pools[f"py_{t}"] > 0).sum()) for t in ("10m", "1m")}
    print(f"denominator: {n_pools['10m']} pools/vaults >= $10M, {py['10m']:.1f} pool-years; "
          f"{n_pools['1m']} >= $1M, {py['1m']:.1f} pool-years; venue-years (max per parent) {vy['10m']:.1f} / "
          f"{vy['1m']:.1f} (sum {vy_sum['10m']:.1f} / {vy_sum['1m']:.1f})")
    by_year = []
    for yr in range(2021, 2027):
        lo = int(pd.Timestamp(f"{yr}-01-01", tz="UTC").timestamp())
        hi = min(CUT_S, int(pd.Timestamp(f"{yr + 1}-01-01", tz="UTC").timestamp()))
        tot = 0.0
        for s in pools.slug:
            d = hlp_series() if s == "hyperliquid-hlp" else load_tvl(s)
            tot += pool_years(d.ts_s, d.tvl_usd, 1e7, lo, hi, 15.0 if s == "hyperliquid-hlp" else 7.0)
        by_year.append({"year": yr, "pool_years_10m_measured": round(tot, 2)})
    pd.DataFrame(by_year).to_csv(OUT / "pool_years_by_year.csv", index=False)
    print(pd.DataFrame(by_year).to_string(index=False))

    ev = build_events(den)
    ev["group"] = ev.cause.map(cause_group)
    ev.to_csv(OUT / "events.csv", index=False)
    hz = []
    for t, py_t, vy_t, flag in (("10m", py["10m"], vy["10m"], "tvl_ge_10m"), ("1m", py["1m"], vy["1m"], "tvl_ge_1m")):
        pe_t = ev[(ev.line == "pool") & ev.drain & ev[flag]]
        ve_t = ev[(ev.line == "venue") & ev.drain & ev[flag]]
        sets = [("all drains", pe_t), ("large (>= 20% at the event)", pe_t[pe_t.loss_frac >= 0.20]),
                ("large after returns (final >= 20%)", pe_t[pe_t.final_frac >= 0.20])]
        sets += [(f"cause: {g}", pe_t[pe_t.group == g]) for g in sorted(pe_t.group.unique())]
        for lab_, sub in sets:
            lo, hi = garwood(len(sub), py_t)
            hz.append({"threshold": t, "line": "pool drain", "set": lab_, "events": len(sub), "exposure_years": py_t,
                       "rate_per_year": len(sub) / py_t, "garwood90_lo": lo, "garwood90_hi": hi})
        lo, hi = garwood(len(ve_t), vy_t)
        hz.append({"threshold": t, "line": "venue failure", "set": "all", "events": len(ve_t),
                   "exposure_years": vy_t, "rate_per_year": len(ve_t) / vy_t, "garwood90_lo": lo, "garwood90_hi": hi})
    hz = pd.DataFrame(hz)
    hz.to_csv(OUT / "hazard.csv", index=False)
    print(hz.to_string(index=False, float_format=lambda x: f"{x:.4f}"))

    pe = ev[(ev.line == "pool") & ev.drain & ev.tvl_ge_10m]
    ve = ev[(ev.line == "venue") & ev.drain & ev.tvl_ge_10m]
    sev_final, sev_gross = pe.final_frac.clip(upper=1.0).tolist(), pe.loss_frac.clip(upper=1.0).tolist()
    vsev = ve.final_frac.clip(upper=1.0).tolist()
    rng = np.random.default_rng(args.seed)
    bs = []
    for name, sev in (("pool drain, final", sev_final), ("pool drain, at the event", sev_gross),
                      ("venue failure, final", vsev)):
        s = np.asarray(sev)
        boot = s[rng.integers(0, len(s), size=(5000, len(s)))].mean(axis=1)
        bs.append({"set": name, "n": len(s), "mean": s.mean(), "median": float(np.median(s)), "max": s.max(),
                   "boot90_mean_lo": float(np.quantile(boot, 0.05)), "boot90_mean_hi": float(np.quantile(boot, 0.95)),
                   "values": " ".join(f"{x:.3f}" for x in sorted(s))})
    pd.DataFrame(bs).to_csv(OUT / "severity.csv", index=False)
    print(pd.DataFrame(bs).to_string(index=False, float_format=lambda x: f"{x:.3f}"))

    excess, tb26 = in_sample_excess()
    drain_main = (len(pe), py["10m"], sev_final)
    venue_main = (len(ve), vy["10m"], vsev)
    llp_py = float(den.loc[den.slug == "lighter-llp", "py_10m"].iloc[0])
    hlp_py = float(den.loc[den.slug == "hyperliquid-hlp", "py_10m"].iloc[0])
    llp_own = ev[(ev.slug == "lighter-llp") & ev.drain]
    cases = {"pooled hazard, final losses": (drain_main, venue_main),
             "pooled hazard, losses at the event (no recovery)": ((len(pe), py["10m"], sev_gross), venue_main)}
    opts = []
    for case, (dr, vn_) in cases.items():
        single = simulate_option(args.seed, args.draws, dr, vn_, "single")
        indep = simulate_option(args.seed + 1, args.draws, dr, vn_, "half_indep")
        for opt, loss in (("HLP only", single), ("LLP only", single), ("half and half, drains independent", indep),
                          ("half and half, drains fully correlated", single)):
            key = "half and half" if opt.startswith("half") else opt
            opts.append(_option_row(case, opt, loss, excess[key], tb26))
    own = {"LLP only": ((len(llp_own), llp_py, llp_own.final_frac.tolist()), venue_main),
           "HLP only": ((0, hlp_py, sev_final), venue_main)}
    for opt, (dr, vn_) in own.items():
        loss = simulate_option(args.seed + 2, args.draws, dr, vn_, "single")
        opts.append(_option_row("own record (vault's own drains and pool-years)", opt, loss, excess[opt], tb26))
    loss_v = simulate_option(args.seed + 3, args.draws, (0, 1e9, [0.0]), venue_main, "single")
    opts.append(_option_row("venue failure line alone", "any one venue", loss_v, 0.0, tb26))
    op = pd.DataFrame(opts)
    op.to_csv(OUT / "options.csv", index=False)
    cols = ["case", "option", "expected_loss_pct_yr", "one_in_20_pct", "one_in_100_pct", "p_loss_ge_20_pct",
            "p_any_loss_pct", "net_excess_bp_day_2k",
            "eur_yr_over_cash_2k", "eur_yr_over_cash_50k", "max_deposit_share_for_20pct"]
    pd.set_option("display.width", 250)
    print(op[cols].to_string(index=False, float_format=lambda x: f"{x:.3f}"))

    qs, els = [], []                              # severity uncertainty: bootstrap the drain severities
    s = np.asarray(sev_final)
    for b in range(200):
        sb = s[rng.integers(0, len(s), size=len(s))]
        lb = simulate_option(args.seed + 10 + b, 20000, (len(pe), py["10m"], sb), venue_main, "single")
        qs.append(np.quantile(lb, 0.95))
        els.append(lb.mean())
    unc = {"one_in_20_boot90": [float(np.quantile(qs, 0.05)), float(np.quantile(qs, 0.95))],
           "expected_loss_boot90": [float(np.quantile(els, 0.05)), float(np.quantile(els, 0.95))]}
    print("severity bootstrap (single vault, pooled, final):", json.dumps(unc))
    hsc = hedged_screen()
    hsc.to_csv(OUT / "hedged_screen.csv", index=False)
    print(hsc.to_string(index=False))
    scr = hlp_withdrawal_screen()
    scr.to_csv(OUT / "hlp_withdrawal_screen.csv", index=False)
    summary = {"pool_years": py, "venue_years_max_per_parent": vy, "venue_years_sum": vy_sum, "pools": n_pools,
               "events_pool_10m": len(pe), "events_venue_10m": len(ve), "tbill_bp_day_2026": tb26,
               "excess_in_sample_bp_day": excess, "severity_uncertainty": unc,
               "hlp_screen": scr["class"].value_counts().to_dict(), "seed": args.seed, "draws": args.draws}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
    print(json.dumps({k: summary[k] for k in ("pool_years", "venue_years_max_per_parent", "pools",
                                              "events_pool_10m", "events_venue_10m", "tbill_bp_day_2026",
                                              "hlp_screen")}, default=float))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("fit")
    g.add_argument("--draws", type=int, default=200000)
    g.add_argument("--seed", type=int, default=20261222)
    g.set_defaults(func=cmd_fit)
    f = sub.add_parser("fetch")
    f.add_argument("--only-meta", action="store_true")
    f.add_argument("--limit", type=int, default=0)
    f.add_argument("--slugs", nargs="*", default=None)
    f.add_argument("--budget-s", type=float, default=780.0, help="stop submitting after this many seconds")
    f.set_defaults(func=cmd_fetch)
    args = ap.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
