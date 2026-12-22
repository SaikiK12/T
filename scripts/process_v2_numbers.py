"""Numbers for the research-process review of 2026-12-22 (`docs/reviews/process_v2_20261222.md`).

The owner asked: "Is our way of finding edges bad or wrong, and how should we proceed?" This script measures the
lab's own record so the answer rests on counts, not impressions. It reads only committed files (and `git log` for
the effort split). It reads no market data, no forward ledger before its date and no reserved sample.

Sections of the output (`docs/reviews/process_v2_20261222/numbers.json`):

- `verdicts`: rounds by registry verdict and by an effective verdict (the lane's FINDINGS "Verdict:" word when the
  append-only registry row was never updated), split by lane family, edge family, horizon, data type and venue.
  Horizon, data type and venue are keyword classes over each round's title, notes and linked method text: a
  heuristic, reported with its unclassified share.
- `cost`: cells of the 2026-11-17 lane scan with a known gross that was positive while the net was not, by lane and
  window; campaign-1 lanes' gross against cost from their FINDINGS (cited by file and line).
- `overfit`: a one-split version of Bailey, Borwein, Lopez de Prado and Zhu's probability of backtest overfitting on
  the lane-scan tables: how often the label that was best in sample ranks below the out-of-sample median.
- `trials`: `lab.registry.program_trials()` and the t a new result needs under Bonferroni, Holm and BHY (the three
  adjustments of Harvey, Liu and Zhu 2016), plus haircut Sharpe ratios for the lab's best-known results.
- `dsr`: the deflated Sharpe ratio (Bailey and Lopez de Prado 2014) of the "Sharpe 8.5" framework book and of R600's
  lead history cell, over a grid of trial counts and return moments.
- `holdout`: reads of the shared holdout (2025-07-01 on, `lab/config.py`) and of each reserved sample.
- `power`: days to 80% power by Sharpe, the minimum detectable Sharpe by sample length, R600's sealed quarter, and
  the power of a forward read whose expected t is 0.4-0.8.
- `sequential`: an anytime-valid one-sided e-process (normal mixture) with a kill rule, applied to R600's effect.
- `effort`: `git log --numstat` changes by path class and month (docs, lane code and results, forward evidence).
- `mechanisms`: how many rounds touched the mechanisms that paid (funding carry and basis, liquidity provision and
  house vaults, staking-token discounts) against pattern search.
- `cost_screen`: the break-even gross per trade by holding period at the lab's measured costs.

    python scripts/process_v2_numbers.py [--out DIR] [--no-git]

`tests/test_process_v2_numbers.py` checks the formulas on hand-computed cases.
"""
import argparse
import csv
import glob
import hashlib
import json
import math
import re
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import sys

from scipy.stats import norm

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from lab import inference  # noqa: E402  (psr and expected_max_sr: the lab's own Bailey-Lopez de Prado code)
OUT = ROOT / "docs" / "reviews" / "process_v2_20261222"
EULER_GAMMA = 0.5772156649015329
STAKE_BAR_BP_DAY = 1.52   # docs/reviews/yields_20261203.md
TBILL_BP_DAY = 1.13       # campaign/UNIT_RULES.md section 4 (3-month T-bill)

# ---------------------------------------------------------------------------------------------------------------
# Reading the record
# ---------------------------------------------------------------------------------------------------------------


def read_csv(path):
    """csv.DictReader rows. Never pandas here: pandas turns the verdict word NULL into a missing value."""
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


VERDICT_BOLD = re.compile(r"\*\*Verdict[^A-Za-z]{0,8}([A-Z][A-Z_]{2,})")
VERDICT_ANY = re.compile(r"[Vv]erdict[^A-Za-z]{0,8}([A-Z][A-Z_]{2,})")

BUCKETS = {
    "positive": {"CONFIRMED", "PASS", "REPLICATES", "GLT", "COST_OK", "EARNED", "ADOPTED"},
    "partial": {"PARTIAL", "WEAK", "GRID_WEAK", "PARTIAL_PROXY_ECONOMICS_ONLY", "MAKER_ROUTE", "INCONCLUSIVE",
                "INSUFFICIENT", "INCOMPLETE"},
    "negative": {"NULL", "FAIL", "BELOW_COST", "LEVER_NONE", "ARTIFACT", "NOT", "NOT_PRICED"},
    "data_pass": {"DATA_PASS"},
}


def bucket(word):
    for name, words in BUCKETS.items():
        if word in words:
            return name
    return "pending" if word in ("", "PENDING") else "other"


def findings_verdict(text):
    """First verdict word in the top 30 lines of a FINDINGS page ('**Verdict: NULL**' -> 'NULL'), else ''."""
    head = "\n".join(text.splitlines()[:30])
    m = VERDICT_BOLD.search(head) or VERDICT_ANY.search(head)
    return m.group(1) if m else ""


HORIZON = (  # first match wins, shortest horizon first
    ("seconds", r"sub-second|millisecond|\bms\b|\b\d+ ?s\b|seconds?\b|lead-?lag|latency|tick\b|book ?ticker"),
    ("intraday", r"\b\d+ ?m\b|minute|\b1m\b|\b\d+ ?h\b|hour|intraday|session|fixing|settlement hop|funding hop"),
    ("daily", r"\b1 ?d\b|\b24 ?h\b|daily|overnight|weekend|day\b|close"),
    ("multi_day", r"\b\d+ ?d\b|week|month|quarter|\bl(7|14|30)\b|carry|basis|hold to expiry|yield|vault|lending"),
)
DATA = (
    ("funding_basis", r"funding|carry|basis|premium index|dated future"),
    ("positioning", r"top.?trader|long.?short|positioning|open interest|\boi\b|crowd|top_vs_crowd"),
    ("trades_book", r"\btick|order ?book|book ?ticker|aggtrade|taker|imbalance|depth|\bquote|maker|spread|\bl2\b|flow"),
    ("options", r"option|straddle|implied vol|\biv\b|gamma|dvol|skew|vrp"),
    ("onchain_defi", r"on-?chain|vault|defi|lending|stak|\blst\b|wallet|whale|tvl|stablecoin|\bhlp\b|\bllp\b|usde"),
    ("events", r"unlock|listing|delist|announce|airdrop|macro|cpi|fomc|release|earnings|halving|expiry"),
    ("tradfi", r"stock|equit|\betf\b|\bcme\b|\bfx\b|gold|commodit|treasur|\bspx\b|\bqqq\b|nasdaq|xyz"),
    ("price_bars", r"kline|ohlc|\bbars?\b|price|momentum|trend|reversal|chart|candle|return|rsi|pattern|level"),
)
VENUES = ("binance", "bybit", "okx", "hyperliquid", "mexc", "kucoin", "dydx", "kraken", "deribit", "lighter",
          "bitfinex", "aster", "drift", "cme", "upbit", "bithumb", "bitget", "coinbase", "paradex", "polymarket")


def classify(text, table):
    t = text.lower()
    for name, pat in table:
        if re.search(pat, t):
            return name
    return "unclassified"


def classify_all(text, table):
    t = text.lower()
    return [name for name, pat in table if re.search(pat, t)] or ["unclassified"]


GATE_VENUE = re.compile(r"gate\.io|gateio|gate_hist|\bGate\b(?![ -]?\d)|\bgate(?=\+)|(?<=\+)gate\b")


def venues_of(text):
    """Venue names in a text. Gate the venue is told from 'gate 0/1/2' (the lab's funnel) by case and context."""
    t = text.lower()
    out = [v for v in VENUES if re.search(r"\b" + v + r"\b", t)]
    if GATE_VENUE.search(text):
        out.append("gate")
    if re.search(r"\bhl\b", t) and "hyperliquid" not in out:
        out.append("hyperliquid")
    return out or ["unnamed"]


def round_edge_families(edge_links, methods):
    """Round id -> set of edge families, through direct R items and through methods' result column."""
    fam_of_item = defaultdict(set)
    for r in edge_links:
        fam_of_item[r["item"]].add(r["family"])
    out = defaultdict(set)
    for item, fams in fam_of_item.items():
        if item.startswith("R"):
            out[item] |= fams
    for m in methods:
        fams = fam_of_item.get(m["id"])
        if not fams:
            continue
        for rid in re.findall(r"R\d{3,4}", m.get("rid", "") or ""):
            out[rid] |= fams
    return out


def method_text_of_round(methods):
    out = defaultdict(str)
    for m in methods:
        for rid in set(re.findall(r"R\d{3,4}", m.get("rid", "") or "")):
            out[rid] += " " + (m.get("method") or "")
    return out


def tally(pairs):
    """[(category, bucket)] -> {category: {bucket: n, 'n': n, 'positive_share': x}} sorted by n."""
    d = defaultdict(Counter)
    for cat, b in pairs:
        d[cat][b] += 1
    out = {}
    for cat, c in sorted(d.items(), key=lambda kv: -sum(kv[1].values())):
        n = sum(c.values())
        decided = n - c.get("pending", 0)
        out[cat] = dict(sorted(c.items()))
        out[cat]["n"] = n
        out[cat]["decided"] = decided
        out[cat]["positive_share_of_decided"] = round(c.get("positive", 0) / decided, 3) if decided else None
    return out


def verdict_section(root):
    rounds = read_csv(root / "registry/rounds.csv")
    methods = read_csv(root / "registry/methods.csv")
    lane_fam = {r["lane"]: r["family"] for r in read_csv(root / "registry/lane_families.csv")}
    edge_names = {r["id"]: r["family"] for r in read_csv(root / "registry/edge_families.csv")}
    edge_of = round_edge_families(read_csv(root / "registry/edge_map_links.csv"), methods)
    mtext = method_text_of_round(methods)
    fv_cache = {}

    def fv(path):
        if path not in fv_cache:
            f = root / path / "FINDINGS.md" if path else None
            fv_cache[path] = findings_verdict(f.read_text(encoding="utf-8")) if f and f.is_file() else ""
        return fv_cache[path]

    rows = []
    for r in rounds:
        reg = (r["verdict"] or "").strip()
        fword = fv(r["path"].strip().rstrip("/")) if r["path"].strip() else ""
        eff = fword if (fword and reg in ("", "PENDING")) else reg
        text = " ".join([r["lane"], r["title"], r["notes"], mtext.get(r["id"], "")])
        rows.append({
            "id": r["id"], "lane": r["lane"], "registry": bucket(reg), "effective": bucket(eff), "word": eff,
            "family": lane_fam.get(r["lane"], "unmapped"),
            "edge": sorted(edge_of.get(r["id"], [])) or ["unmapped"],
            "horizon": classify(text, HORIZON), "data": classify_all(text, DATA), "venues": venues_of(text),
        })
    out = {
        "rounds": len(rows),
        "registry_verdict": dict(Counter(r["verdict"] or "" for r in rounds).most_common()),
        "registry_status": dict(Counter(r["status"] for r in rounds).most_common()),
        "registry_bucket": dict(Counter(x["registry"] for x in rows).most_common()),
        "effective_bucket": dict(Counter(x["effective"] for x in rows).most_common()),
        "effective_word": dict(Counter(x["word"] or "PENDING" for x in rows).most_common()),
        "pending_rows_with_findings_verdict": sum(1 for x in rows if x["registry"] == "pending"
                                                  and x["effective"] != "pending"),
        "by_lane_family": tally((x["family"], x["effective"]) for x in rows),
        "by_edge_family": tally((f"{e} {edge_names.get(e, '')}".strip(), x["effective"]) for x in rows
                                for e in x["edge"]),
        "by_horizon": tally((x["horizon"], x["effective"]) for x in rows),
        "by_data_type": tally((d, x["effective"]) for x in rows for d in x["data"]),
        "by_venue": tally((v, x["effective"]) for x in rows for v in x["venues"]),
        "note": "effective = the lane FINDINGS verdict word where the registry row is still PENDING or empty; "
                "horizon/data/venue are keyword classes (multi-label for data and venue).",
    }
    return out, rows


# ---------------------------------------------------------------------------------------------------------------
# Gross against cost
# ---------------------------------------------------------------------------------------------------------------
IS_WINDOWS = {"discovery", "insample", "in_sample"}
OOS_WINDOWS = ("validation", "holdout", "known_holdout")


def fnum(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def cost_killed(cells):
    """Cells with a known gross: how many had gross > 0 and net <= 0 at 1x, and in which lanes."""
    known = [c for c in cells if fnum(c.get("gross_bp_day")) is not None and fnum(c.get("net_bp_day")) is not None]
    killed = [c for c in known if fnum(c["gross_bp_day"]) > 0 >= fnum(c["net_bp_day"])]
    pos_gross = [c for c in known if fnum(c["gross_bp_day"]) > 0]
    lanes_known = {c["lane"] for c in known}
    lanes_killed = Counter(c["lane"] for c in killed)
    be = sorted(fnum(c["gross_bp_day"]) / fnum(c["cost_bp_day"]) for c in known
                if fnum(c.get("cost_bp_day")) and fnum(c["cost_bp_day"]) > 0)
    cost_share = sorted(fnum(c["cost_bp_day"]) / fnum(c["gross_bp_day"]) for c in pos_gross
                        if fnum(c.get("cost_bp_day")) is not None)
    return {
        "cells_with_gross": len(known),
        "cells_gross_positive": len(pos_gross),
        "cells_gross_pos_net_nonpos": len(killed),
        "share_of_gross_positive_killed_by_cost": round(len(killed) / len(pos_gross), 3) if pos_gross else None,
        "oos_cells_killed": sum(1 for c in killed if c["window"] in OOS_WINDOWS),
        "lanes_with_gross": len(lanes_known),
        "lanes_with_a_killed_cell": len(lanes_killed),
        "killed_cells_by_lane": dict(lanes_killed.most_common()),
        "median_gross_over_cost": round(be[len(be) // 2], 3) if be else None,
        "median_cost_share_of_positive_gross": round(cost_share[len(cost_share) // 2], 3) if cost_share else None,
    }


# Campaign-1 lanes, gross against cost, read from their FINDINGS (file:line). Units as written there.
CAMPAIGN1 = [
    {"round": "R600", "lane": "a_wfcarry_v1", "unit": "%/yr at 2x", "gross_sign": "+", "net_2x": -2.94,
     "note": "lead cell: history +16.29, sealed -2.94 (excess -6.96)", "src": "experiments/a_wfcarry_v1/FINDINGS.md:26"},
    {"round": "R601", "lane": "a_cashbasis_v1", "unit": "%/yr", "gross_sign": "+", "net_1x": 6.29, "net_2x": 1.95,
     "net_3x": -2.40, "note": "lead cell sealed: positive at 1x, below T-bill at 2x",
     "src": "experiments/a_cashbasis_v1/FINDINGS.md:38-43"},
    {"round": "R651", "lane": "b_etffix_v1", "unit": "bp/day", "gross": 1.4, "net_2x": -20.6,
     "src": "experiments/b_etffix_v1/FINDINGS.md:3-4"},
    {"round": "R650", "lane": "b_liqflow_v1", "unit": "bp/trade", "gross": -0.1, "cost_1x": 7.7, "net_2x": -15.49,
     "src": "experiments/b_liqflow_v1/FINDINGS.md:5,45,50"},
    {"round": "R652", "lane": "b_liqlag_v1", "unit": "bp/leg", "gross": -3.6, "cost_1x": 10.9, "net_2x": -25.48,
     "src": "experiments/b_liqlag_v1/FINDINGS.md:6,46"},
    {"round": "R701", "lane": "c_leadlag_v1", "unit": "bp/trade", "gross": 0.35, "cost_1x": 11.0,
     "note": "0.2-0.5 bp left after 1 s against an 11 bp taker cost (mid 0.35)",
     "src": "experiments/c_leadlag_v1/FINDINGS.md:3; campaign/UNIT_RULES.md section 5"},
    {"round": "R750", "lane": "d_macro_release_v1", "unit": "bp/event", "gross": 27.4, "net_2x": 3.4,
     "note": "T1 continuation 2024-2026; same rule -28.6 gross in 2021-2023",
     "src": "experiments/d_macro_release_v1/FINDINGS.md:4-5"},
    {"round": "R751", "lane": "d_event_vol_v1", "unit": "bp/event", "gross": 3.8, "net_2x": -14.1,
     "src": "experiments/d_event_vol_v1/FINDINGS.md:3,23"},
    {"round": "R752", "lane": "d_defi_yield_v1", "unit": "%/yr", "gross": 3.47, "cash": 3.86,
     "note": "basket gross below the bill before any cost", "src": "experiments/d_defi_yield_v1/FINDINGS.md:10"},
]


def campaign1_summary(rows=CAMPAIGN1):
    gross_known = [r for r in rows if "gross" in r]
    pos = [r for r in gross_known if r["gross"] > 0]
    killed = [r for r in pos if (r.get("net_2x", 1) <= 0) or ("cost_1x" in r and r["gross"] <= r["cost_1x"])
              or ("cash" in r and r["gross"] <= r["cash"])]
    return {"lanes": len(rows), "gross_known": len(gross_known), "gross_positive": len(pos),
            "gross_positive_but_net_or_excess_nonpositive": len(killed),
            "rows": rows}


# ---------------------------------------------------------------------------------------------------------------
# Overfitting on the lab's own tables (one-split PBO)
# ---------------------------------------------------------------------------------------------------------------


def one_split_pbo(cells, min_labels=3):
    """For each (lane, table) with >= min_labels labels seen in sample and out of sample: the best in-sample label's
    relative OOS rank w = rank/(n+1) (1 = best). PBO = share of tables where w <= 0.5 (logit <= 0)."""
    groups = defaultdict(lambda: defaultdict(dict))
    for c in cells:
        v = fnum(c.get("net_bp_day"))
        if v is None:
            continue
        w = c["window"]
        if w in IS_WINDOWS:
            groups[(c["lane"], c["file"])][c["label"]].setdefault("is", v)
        elif w in OOS_WINDOWS:
            groups[(c["lane"], c["file"])][c["label"]].setdefault("oos", v)  # first OOS window: validation
    out = []
    for key, labels in groups.items():
        both = {k: d for k, d in labels.items() if "is" in d and "oos" in d}
        if len(both) < min_labels:
            continue
        best = max(both, key=lambda k: both[k]["is"])
        oos_sorted = sorted(both, key=lambda k: both[k]["oos"])
        rank = oos_sorted.index(best) + 1
        n = len(both)
        w = rank / (n + 1)
        out.append({"lane": key[0], "table": key[1], "labels": n, "best_is": best,
                    "best_is_net": round(both[best]["is"], 3), "best_oos_net": round(both[best]["oos"], 3),
                    "oos_rank_of_best": rank, "logit": round(math.log(w / (1 - w)), 3)})
    n = len(out)
    deg = [r["best_oos_net"] / r["best_is_net"] for r in out if r["best_is_net"] > 0]
    deg.sort()
    # Tables whose best label has the same in-sample and out-of-sample numbers are one book re-weighted by several
    # lanes (allocation, optimizer, sizing, dispersion gate); count it once.
    uniq = {}
    for r in out:
        uniq.setdefault((r["best_is_net"], r["best_oos_net"]), r)
    u = list(uniq.values())
    return {
        "tables_distinct_books": len(u),
        "pbo_distinct_books": round(sum(1 for r in u if r["logit"] <= 0) / len(u), 3) if u else None,
        "tables": n,
        "pbo": round(sum(1 for r in out if r["logit"] <= 0) / n, 3) if n else None,
        "best_is_oos_net_nonpositive_share": round(sum(1 for r in out if r["best_oos_net"] <= 0) / n, 3) if n else None,
        "median_oos_over_is_of_best": round(deg[len(deg) // 2], 3) if deg else None,
        "tables_detail": sorted(out, key=lambda r: r["logit"]),
    }


# ---------------------------------------------------------------------------------------------------------------
# Multiple testing (Harvey, Liu and Zhu 2016) and the deflated Sharpe ratio (Bailey and Lopez de Prado 2014)
# ---------------------------------------------------------------------------------------------------------------


def bonferroni_t(m, alpha=0.05, sides=1):
    return float(norm.isf(alpha / (sides * m)))


def holm_t(m, k, alpha=0.05, sides=1):
    """Threshold for the k-th smallest p of m tests (1-based) under Holm's step-down: p <= alpha / (m - k + 1)."""
    return float(norm.isf(alpha / (sides * (m - k + 1))))


def harmonic(m):
    return (math.log(m) + EULER_GAMMA + 1 / (2 * m) - 1 / (12 * m * m)) if m > 50 else sum(1 / i for i in
                                                                                             range(1, m + 1))


def bhy_t(m, k, alpha=0.05, sides=1):
    """Benjamini-Hochberg-Yekutieli step-up: the k-th smallest p passes if p <= k * alpha / (m * c(m))."""
    return float(norm.isf(k * alpha / (sides * m * harmonic(m))))


def haircut_sharpe(t_obs, years, m, sides=2):
    """HLZ's Bonferroni haircut: adjusted p = min(1, m p); haircut SR = t_adj / sqrt(years). Returns (SR, SR_adj,
    haircut share)."""
    p = sides * norm.sf(t_obs)
    p_adj = min(1.0, m * p)
    t_adj = float(norm.isf(p_adj / sides)) if p_adj < 1 else 0.0
    sr = t_obs / math.sqrt(years)
    sr_adj = max(t_adj, 0.0) / math.sqrt(years)
    return sr, sr_adj, (1 - sr_adj / sr) if sr > 0 else None


def deflated_sharpe(sr, t_obs, n_trials, var_sr=None, skew=0.0, kurt=3.0):
    """Deflated Sharpe ratio from summary numbers (per-period sr, t_obs observations), through lab.inference:
    SR0 = expected best of n_trials no-skill Sharpes with variance var_sr (default 1/T), DSR = PSR(sr, SR0)."""
    var = var_sr if var_sr is not None else 1.0 / t_obs
    sr0 = float(inference.expected_max_sr(n_trials, var))
    return {"sr0_per_period": sr0, "dsr": float(inference.psr(sr, sr0, t_obs, skew, kurt))}


# ---------------------------------------------------------------------------------------------------------------
# Power, time to decision and the anytime-valid e-process
# ---------------------------------------------------------------------------------------------------------------


def days_for_power(sr_annual, alpha=0.05, power=0.8, days_per_year=365):
    """iid normal: days so that a one-sided level-alpha t-test has the given power at an annual Sharpe."""
    z = norm.isf(alpha) + norm.ppf(power)
    return (z / sr_annual) ** 2 * days_per_year


def mde_sharpe(days, alpha=0.05, power=0.8, days_per_year=365):
    return (norm.isf(alpha) + norm.ppf(power)) / math.sqrt(days / days_per_year)


def power_at(expected_t, alpha=0.05):
    return float(norm.sf(norm.isf(alpha) - expected_t))


def e_value_onesided(s_n, n, sigma, tau):
    """Half-normal mixture e-process for H0: mu <= 0 on iid N(mu, sigma^2) observations, S_n their sum.
    E_n = 2 sqrt(s2/(s2+n t2)) exp(S^2 t2 / (2 s2 (s2+n t2))) Phi(S t / (s sqrt(s2+n t2))). E_0 = 1."""
    s2, t2 = sigma * sigma, tau * tau
    v = s2 + n * t2
    return 2 * math.sqrt(s2 / v) * math.exp(s_n * s_n * t2 / (2 * s2 * v)) * norm.cdf(s_n * tau / (sigma * math.sqrt(v)))


def days_to_e_threshold(delta, sigma, tau, alpha, max_days=20000):
    """Days until the e-value on the mean path (S_n = n delta) first reaches 1/alpha; None if never by max_days."""
    target = 1 / alpha
    for n in range(1, max_days + 1):
        if e_value_onesided(n * delta, n, sigma, tau) >= target:
            return n
    return None


def simulate_e_decisions(delta_true, sigma, tau, alpha, kill_delta, kill_alpha, horizon, paths=2000, seed=7):
    """Monte Carlo of the pass e-process (H0 mu <= 0) and the kill e-process (H0' mu >= kill_delta) on daily
    N(delta_true, sigma^2) paths. Returns pass / kill / undecided shares at the horizon and median days to each."""
    import numpy as np
    rng = np.random.default_rng(seed)
    x = rng.normal(delta_true, sigma, size=(paths, horizon))
    s = np.cumsum(x, axis=1)
    n = np.arange(1, horizon + 1)

    def logE(sums, tau_):
        v = sigma ** 2 + n * tau_ ** 2
        return (math.log(2) + 0.5 * np.log(sigma ** 2 / v) + sums ** 2 * tau_ ** 2 / (2 * sigma ** 2 * v)
                + norm.logcdf(sums * tau_ / (sigma * np.sqrt(v))))

    pass_hit = logE(s, tau) >= math.log(1 / alpha)
    kill_hit = logE(n * kill_delta - s, tau) >= math.log(1 / kill_alpha)
    first_pass = np.where(pass_hit.any(1), pass_hit.argmax(1) + 1, horizon + 1)
    first_kill = np.where(kill_hit.any(1), kill_hit.argmax(1) + 1, horizon + 1)
    passed = first_pass < first_kill
    killed = first_kill < first_pass
    out = {"paths": paths, "horizon_days": horizon, "pass_share": round(float(passed.mean()), 3),
           "kill_share": round(float(killed.mean()), 3),
           "undecided_share": round(float(1 - passed.mean() - killed.mean()), 3)}
    if passed.any():
        out["median_days_to_pass"] = int(np.median(first_pass[passed]))
    if killed.any():
        out["median_days_to_kill"] = int(np.median(first_kill[killed]))
    return out


# ---------------------------------------------------------------------------------------------------------------
# Holdout and reserved-sample reads
# ---------------------------------------------------------------------------------------------------------------


def reserved_reads(addenda_text):
    """Parse 'Reads used per sample: 2020 2/4, Gate 2/4, ...' from docs/GATES_ADDENDA.md."""
    m = re.search(r"Reads used per sample:\*\*\s*(.+?)(?:\.\s|\n\n)", addenda_text, re.S)
    if not m:
        return {}
    out = {}
    for name, used, budget in re.findall(r"([A-Za-z0-9\-]+) (\d)/(\d)", m.group(1).replace("\n", " ")):
        out[name] = {"used": int(used), "budget": int(budget)}
    return out


def holdout_reads(root, cells):
    lanes_scan = sorted({c["lane"] for c in cells if c["window"] in ("holdout", "known_holdout")})
    prereg_hold, prereg_2025h2, prereg_sealed = [], [], []
    for p in sorted(glob.glob(str(root / "experiments/*/PREREG.md"))):
        t = Path(p).read_text(encoding="utf-8", errors="replace")
        lane = Path(p).parent.name
        if re.search(r"holdout", t, re.I):
            prereg_hold.append(lane)
        if re.search(r"2025-07-01|>= ?2025-07|2025-07\.\.|2025H2|2025 H2", t):
            prereg_2025h2.append(lane)
        if re.search(r"2026-09-01", t):
            prereg_sealed.append(lane)
    addenda = (root / "docs/GATES_ADDENDA.md").read_text(encoding="utf-8")
    return {
        "shared_holdout_start": "2025-07-01 (lab/config.py:10)",
        "lane_scan_lanes_with_holdout_cells": len(lanes_scan),
        "prereg_mentioning_holdout": len(prereg_hold),
        "prereg_naming_2025_07_window": len(prereg_2025h2),
        "prereg_naming_2026_09_01": len(prereg_sealed),
        "prereg_naming_2026_09_01_lanes": prereg_sealed,
        "reserved_reads": reserved_reads(addenda),
        "reserved_candidates_per_batch": {"R286": 10, "R391": 1, "R392": 3, "R547": 1},
        "reserved_src": "docs/GATES_ADDENDA.md:21-32",
    }


# ---------------------------------------------------------------------------------------------------------------
# Effort from git history
# ---------------------------------------------------------------------------------------------------------------


def path_class(path):
    p = path.lower()
    if "/journal/" in p or p.startswith("paper_ledger/") or "forward_tick" in p or "/tickets" in p \
            or p.endswith("ledger.csv") or "december_reads" in p:
        return "forward_evidence"
    if p.startswith("experiments/") or p.startswith(("lab/", "scripts/", "engine/", "tests/", "registry/",
                                                     "templates/")):
        return "lanes_code_results"
    if p.startswith(("docs/", "research/")) or (p.endswith(".md") and "/" not in p):
        return "reviews_docs"
    return "other"


def git_effort(root):
    cmd = ["git", "-C", str(root), "log", "--numstat", "--no-renames", "--format=@@%H|%an|%ad", "--date=short",
           "HEAD"]
    txt = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=600).stdout
    files = defaultdict(Counter)       # month -> class -> file changes
    added = defaultdict(Counter)       # month -> class -> lines added (text files)
    commits = defaultdict(Counter)     # month -> dominant class -> commits
    human = defaultdict(Counter)       # the same, without bot authors (hourly journal writers)
    human_files = defaultdict(Counter)
    authors = Counter()
    month, cls_counts, author = None, Counter(), ""

    def flush():
        if month and cls_counts:
            top = cls_counts.most_common(1)[0][0]
            commits[month][top] += 1
            if "[bot]" not in author:
                human[month][top] += 1
                human_files[month].update(cls_counts)

    for line in txt.splitlines():
        if line.startswith("@@"):
            flush()
            _, author, day = line[2:].split("|", 2)
            month, cls_counts = day[:7], Counter()
            authors[author] += 1
            continue
        parts = line.split("\t")
        if len(parts) != 3 or month is None:
            continue
        a, _, path = parts
        c = path_class(path)
        cls_counts[c] += 1
        files[month][c] += 1
        if a.isdigit():
            added[month][c] += int(a)
    flush()
    tot_files, tot_commits, tot_human, tot_hfiles = Counter(), Counter(), Counter(), Counter()
    for m in files:
        tot_files.update(files[m])
        tot_commits.update(commits[m])
        tot_human.update(human[m])
        tot_hfiles.update(human_files[m])
    return {
        "commits_with_files": sum(tot_commits.values()),
        "commits_by_dominant_class": dict(tot_commits.most_common()),
        "file_changes_by_class": dict(tot_files.most_common()),
        "non_bot_commits_by_dominant_class": dict(tot_human.most_common()),
        "non_bot_file_changes_by_class": dict(tot_hfiles.most_common()),
        "by_month": {m: {"commits": dict(commits[m]), "non_bot_commits": dict(human[m]),
                         "file_changes": dict(files[m]), "non_bot_file_changes": dict(human_files[m]),
                         "lines_added": dict(added[m])} for m in sorted(files)},
        "authors": dict(authors.most_common(8)),
    }


TOOLS = {"deflated Sharpe": r"\bdsr\b|deflated", "PBO / CSCV": r"\bpbo\b|cscv|backtest overfitting",
         "SPA / reality check": r"\bspa\b|reality check|superior predictive", "online FDR": r"\blord|online fdr",
         "shrinkage": r"eb_shrink|shrink", "block bootstrap": r"block bootstrap|stationary bootstrap",
         "power / MDE": r"\bpower\b|minimum detectable|\bmde\b"}


def tool_usage(root):
    """How many frozen PREREGs name each of lab/inference.py's tools (a usage count, not a correctness check)."""
    pre = [Path(p).read_text(encoding="utf-8", errors="replace").lower()
           for p in glob.glob(str(root / "experiments/*/PREREG.md"))]
    return {"preregs": len(pre), **{k: sum(1 for t in pre if re.search(v, t)) for k, v in TOOLS.items()}}


def doc_counts(root):
    reviews = glob.glob(str(root / "docs/reviews/*.md"))
    lines = sum(len(Path(p).read_text(encoding="utf-8", errors="replace").splitlines()) for p in reviews)
    docs_all = [p for p in glob.glob(str(root / "docs/**/*.md"), recursive=True)]
    return {"review_docs": len(reviews), "review_lines": lines, "docs_md_files": len(docs_all),
            "experiments": len(glob.glob(str(root / "experiments/*/"))),
            "findings_pages": len(glob.glob(str(root / "experiments/*/FINDINGS.md")))}


# ---------------------------------------------------------------------------------------------------------------
# Mechanisms that paid
# ---------------------------------------------------------------------------------------------------------------
PAID_EDGE = {"P1", "P2", "P4"}            # funding carry, spot-perp carry and basis, liquidity provision
PATTERN_EDGE = {"B1", "B2", "B3", "B4", "M3"}  # price patterns, chart mining, model combination and ML


def mechanism_section(vrows):
    def has(x, fams):
        return any(e.split()[0] in fams for e in x["edge"])

    paid = [x for x in vrows if has(x, PAID_EDGE) or x["family"] in ("carry", "vaults") or "lst" in x["lane"]]
    pattern = [x for x in vrows if has(x, PATTERN_EDGE) or x["family"] in ("charts", "calendar")]
    return {
        "rounds": len(vrows),
        "paid_mechanism_rounds": len(paid),
        "paid_mechanism_lanes": len({x["lane"] for x in paid}),
        "paid_mechanism_positive": sum(1 for x in paid if x["effective"] == "positive"),
        "pattern_rounds": len(pattern),
        "pattern_lanes": len({x["lane"] for x in pattern}),
        "pattern_positive": sum(1 for x in pattern if x["effective"] == "positive"),
        "definition": "paid = edge family P1/P2/P4, lane family carry or vaults, or an LST lane; pattern = edge "
                      "family B1-B4 or M3, or lane family charts or calendar (a round can be in both)",
    }


# ---------------------------------------------------------------------------------------------------------------
# Cost-first screen
# ---------------------------------------------------------------------------------------------------------------


def required_gross_bp(round_trip_cost_bp, hold_days, bar_bp_day=STAKE_BAR_BP_DAY):
    """Gross per round trip (bp of traded notional) that just clears the cost and the stake's daily bar over the
    hold."""
    return round_trip_cost_bp + bar_bp_day * hold_days


def cost_screen():
    costs = {"taker_rt_bp": 11.0, "maker_rt_bp": 4.0}  # R701 taker 11 bp; maker about 2 bp a side (assumption)
    classes = [("1 s lead-lag", 1 / 86400), ("5 min flow", 5 / 1440), ("1 h pattern", 1 / 24), ("4 h event", 1 / 6),
               ("1 day cross-section", 1), ("1 week rotation", 7), ("30 day carry", 30), ("90 day basis", 90)]
    rows = []
    for name, h in classes:
        rows.append({"class": name, "hold_days": round(h, 6),
                     "required_gross_taker_bp": round(required_gross_bp(costs["taker_rt_bp"], h), 2),
                     "required_gross_maker_bp": round(required_gross_bp(costs["maker_rt_bp"], h), 2),
                     "required_gross_taker_3x_bp": round(required_gross_bp(3 * costs["taker_rt_bp"], h), 2),
                     "trades_per_year": round(365 / h, 1)})
    return {"costs": costs, "bar_bp_day": STAKE_BAR_BP_DAY, "rows": rows,
            "src": "taker 11 bp: campaign/UNIT_RULES.md section 5 (R701); bar: docs/reviews/yields_20261203.md"}


# ---------------------------------------------------------------------------------------------------------------
# Ranked bets: the arithmetic is code; the inputs are the reviewer's judgment, anchored on the base rates above
# ---------------------------------------------------------------------------------------------------------------
STAKE_EUR = 20000
# (bet, tried before?, mechanism 1-5, net %/yr on the stake if real, P(real), data 1-5, cost 1-5 (5 = negligible),
#  capacity at 2k-50k EUR 1-5, days to a decision, weeks of work)
BETS = [
    ("Collateral yield under carry and vault margin (edge family V1)", "never", 5, 3.0, 0.8, 4, 5, 5, 30, 1),
    ("HLP/LLP house-vault deposit, tail-sized, e-process kill rule", "forward R446/R447", 4, 5.0, 0.45, 4, 5, 5, 120, 1),
    ("LST discount passive quotes widened to more tokens and venues", "R553/R555", 4, 3.0, 0.4, 4, 4, 3, 120, 1),
    ("Run the frozen R702 (zero-maker-fee hedged quotes) and R700", "frozen, not run", 3, 5.0, 0.15, 4, 4, 3, 30, 1),
    ("Design-gap carry: new pooled forward lane over all pairs, e-process", "R507-R525 single pairs; R535 WEAK", 4,
     4.0, 0.3, 5, 3, 4, 60, 2),
    ("Deribit weekly put-write / covered call at fixed delta", "never as a book (P5 straddles NULL)", 4, 4.0, 0.25, 4,
     3, 4, 720, 2),
    ("Regime-gated carry (hold only when funding is high), one reserved batch", "partly (R600/R601 ungated)", 4, 3.0,
     0.3, 4, 3, 4, 1, 2),
    ("TradFi-linked perps against their underlying (R2)", "R451 forward", 3, 3.0, 0.2, 4, 3, 3, 180, 2),
    ("Leveraged-token rebalance flows (scheduled, forced)", "never", 4, 1.5, 0.15, 2, 2, 3, 90, 2),
    ("DEX liquidation keeper or backstop liquidity", "never", 4, 3.0, 0.1, 2, 3, 2, 90, 4),
    ("Cross-exchange spot arbitrage with transfers", "never as a round", 3, 1.0, 0.1, 3, 2, 2, 30, 2),
]


def ev_per_week(net_pct, p_real, weeks, stake=STAKE_EUR):
    """Expected EUR per year of net gain per week of work: stake x net x P(real) / weeks."""
    return stake * net_pct / 100 * p_real / weeks


def bets_section():
    rows = []
    for b in BETS:
        name, tried, mech, net, pr, data, cost, cap, days, weeks = b
        rows.append({"bet": name, "tried": tried, "mechanism": mech, "net_pct_yr_if_real": net, "p_real": pr,
                     "data": data, "cost": cost, "capacity": cap, "days_to_decision": days, "weeks": weeks,
                     "ev_eur_per_year_per_week": round(ev_per_week(net, pr, weeks))})
    rows.sort(key=lambda r: -r["ev_eur_per_year_per_week"])
    return {"stake_eur": STAKE_EUR, "rows": rows,
            "excluded": ["Prediction markets: Polymarket is geo-blocked for French residents (capacity 0 for the "
                         "owner); not verified in this unit"]}


# ---------------------------------------------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------------------------------------------


def trials_section(root):
    from lab import registry
    total = registry.program_trials(str(root / "registry/rounds.csv"))
    rounds = read_csv(root / "registry/rounds.csv")
    tr = sorted(((int(r["trials"]), r["id"], r["lane"]) for r in rounds if r["trials"].strip()), reverse=True)
    mines = [x for x in tr if x[0] >= 100000]
    ex_mines = total - sum(x[0] for x in mines)
    m_variants = {"program_trials": total, "excluding_grid_mines_ge_100k": ex_mines,
                  "rounds_with_trials": len(tr), "decisions_distinct_lanes": len({r["lane"] for r in rounds})}
    thresholds = {}
    for name, m in m_variants.items():
        thresholds[name] = {"m": m,
                            "bonferroni_t_1s_05": round(bonferroni_t(m), 2),
                            "holm_t_1s_05_rank14": round(holm_t(m, 14), 2),
                            "bhy_t_1s_05_rank14": round(bhy_t(m, 14), 2),
                            "hlz_bonferroni_t_2s_05": round(bonferroni_t(m, 0.05, 2), 2),
                            "hlz_bhy_t_2s_01_rank14": round(bhy_t(m, 14, 0.01, 2), 2)}
    named = [  # (label, t, days, source)
        ("book B one-shot holdout (R198/R216)", 2.7, 457, "docs/reviews/lane_scan_20261117.md:39-41"),
        ("R600 lead cell, history 2x", 5.05, 2038, "experiments/a_wfcarry_v1/FINDINGS.md:26"),
        ("R601 lead cell, history 2x", 6.81, 2038, "experiments/a_cashbasis_v1/FINDINGS.md:29"),
        ("framework equal-weight 4 books, NW t", 10.2, 274, "docs/reviews/framework_20261123.md:25"),
    ]
    haircuts = []
    for label, t, days, src in named:
        row = {"result": label, "t": t, "days": days, "src": src}
        for name, m in m_variants.items():
            sr, sr_adj, hc = haircut_sharpe(t, days / 365, m)
            row[f"haircut_{name}"] = round(hc, 3)
            row["sharpe_from_t"] = round(sr, 2)
        haircuts.append(row)
    top5 = tr[:5]
    return {"program_trials": total, "top5": [{"trials": a, "id": b, "lane": c} for a, b, c in top5],
            "top5_share": round(sum(x[0] for x in top5) / total, 4), "grid_mines_ge_100k": len(mines),
            "median_trials_per_round": tr[len(tr) // 2][0], "m_variants": m_variants, "thresholds": thresholds,
            "haircuts": haircuts}


def cross_cell_var(cells, days, lo=0.5, hi=2.0, min_cells=30):
    """Variance of annual Sharpe across lane-scan cells whose sample is within [lo, hi] x days long (the trials'
    dispersion at a comparable length); all cells if fewer than min_cells qualify."""
    pairs = [(fnum(c.get("sharpe")), fnum(c.get("days"))) for c in cells]
    pairs = [(s, d) for s, d in pairs if s is not None and abs(s) < 20]
    band = [s for s, d in pairs if d is not None and lo * days <= d <= hi * days]
    use = band if len(band) >= min_cells else [s for s, _ in pairs]
    mu = sum(use) / len(use)
    return sum((s - mu) ** 2 for s in use) / (len(use) - 1), len(use)


def by_year_t(values):
    """t of the mean of yearly returns (one observation per year): the evidence counted in regimes, not days."""
    n = len(values)
    mu = sum(values) / n
    sd = math.sqrt(sum((v - mu) ** 2 for v in values) / (n - 1))
    return {"years": n, "mean": round(mu, 2), "sd": round(sd, 2), "t": round(mu / (sd / math.sqrt(n)), 2),
            "share_top2": round(sum(sorted(values)[-2:]) / sum(values), 3)}


BY_YEAR = {  # 2x net %/yr, 2021 (from Feb) .. 2026 (to Aug); sealed quarter excluded
    "R600 lead L30 K10": ([15.5, 2.6, 14.0, 39.4, 8.0, 19.2], "experiments/a_wfcarry_v1/FINDINGS.md:37-44"),
    "R601 lead L30 K10": ([41.9, 0.1, 21.8, 68.9, 12.4, 10.3], "experiments/a_cashbasis_v1/FINDINGS.md:46-53"),
}


def dsr_section(cells, trials):
    var_all, n_all = cross_cell_var(cells, 1, lo=0, hi=1e9)
    out = {"cross_cell_sharpe_var_annual_all": round(var_all, 3), "cells_used_all": n_all, "cases": [],
           "by_year": {k: dict(by_year_t(v), src=src) for k, (v, src) in BY_YEAR.items()}}
    cases = [("framework equal-weight, Sharpe 8.5, 274 days", 8.5, 274),
             ("R600 lead cell history, NW t 5.05 over 2,038 days", 5.05 / math.sqrt(2038 / 365), 2038),
             ("book B holdout, t 2.7 over 457 days", 2.7 / math.sqrt(457 / 365), 457)]
    ns = [("4 books", 4), ("R525 pairs", 12), ("R275 grid", 560),
          ("ex-mines", trials["m_variants"]["excluding_grid_mines_ge_100k"]),
          ("program", trials["program_trials"])]
    moments = [("normal", 0.0, 3.0), ("skew -1, kurt 10", -1.0, 10.0), ("skew -2, kurt 20", -2.0, 20.0)]
    for label, sr_ann, days in cases:
        sr = sr_ann / math.sqrt(365)
        var_band, n_band = cross_cell_var(cells, days)
        out[f"cross_cell_var_band_{days}d"] = {"var_annual": round(var_band, 3), "cells": n_band}
        for vname, var in (("null 1/T", 1 / days), ("lab cross-cell, similar length", var_band / 365)):
            for nname, n in ns:
                for mname, sk, ku in moments:
                    d = deflated_sharpe(sr, days, n, var, sk, ku)
                    out["cases"].append({"case": label, "var": vname, "n": nname, "n_trials": n, "moments": mname,
                                         "sr0_annual": round(d["sr0_per_period"] * math.sqrt(365), 2),
                                         "dsr": round(d["dsr"], 4)})
    return out


def power_section():
    rows = [{"sharpe": s, "days_80pct_1s05": round(days_for_power(s)), "days_80pct_1s_0083": round(
        days_for_power(s, alpha=0.05 / 6))} for s in (0.5, 1, 1.5, 2, 3, 5)]
    mde = [{"days": d, "mde_sharpe_1s05": round(mde_sharpe(d), 2)} for d in (30, 60, 91, 180, 365, 730)]
    # R600: 1.2 bp/day excess, 91 days, alpha 0.05/6 one-sided, 80% at about 910 days (FINDINGS.md:110-111)
    z = norm.isf(0.05 / 6) + norm.ppf(0.8)
    sigma = 1.2 * math.sqrt(910) / z
    r600 = {"delta_bp_day": 1.2, "alpha": round(0.05 / 6, 4), "days_80pct": 910,
            "implied_sigma_bp_day": round(sigma, 2),
            "power_at_91_days": round(power_at(1.2 * math.sqrt(91) / sigma, 0.05 / 6), 3),
            "src": "experiments/a_wfcarry_v1/FINDINGS.md:110-111"}
    fwd = [{"expected_t": t, "power_1s05": round(power_at(t), 3), "power_1s025": round(power_at(t, 0.025), 3)}
           for t in (0.4, 0.6, 0.8, 1.2, 2.0)]
    return {"days_for_80pct_power": rows, "mde_by_days": mde, "r600_sealed_quarter": r600,
            "forward_read_power": fwd}


def sequential_section(sigma):
    delta = 1.2
    out = {"sigma_bp_day": round(sigma, 2), "delta_bp_day": delta, "tau": delta, "alpha_pass": 0.05,
           "alpha_kill": 0.10}
    out["days_mean_path_single_lane"] = days_to_e_threshold(delta, sigma, delta, 0.05)
    out["days_mean_path_10_lanes_pooled"] = days_to_e_threshold(delta, sigma / math.sqrt(10), delta, 0.05)
    out["mc_true_delta_single"] = simulate_e_decisions(delta, sigma, delta, 0.05, delta, 0.10, 1095)
    out["mc_true_zero_single"] = simulate_e_decisions(0.0, sigma, delta, 0.05, delta, 0.10, 1095)
    out["mc_true_delta_10_pooled"] = simulate_e_decisions(delta, sigma / math.sqrt(10), delta, 0.05, delta, 0.10, 365)
    out["mc_true_zero_10_pooled"] = simulate_e_decisions(0.0, sigma / math.sqrt(10), delta, 0.05, delta, 0.10, 365)
    return out


def build(root=ROOT, with_git=True):
    root = Path(root)
    cells = read_csv(root / "docs/reviews/lane_scan_20261117/cells.csv")
    summary = json.loads((root / "docs/reviews/lane_scan_20261117/summary.json").read_text())
    verdicts, vrows = verdict_section(root)
    trials = trials_section(root)
    power = power_section()
    out = {
        "meta": {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "script": "scripts/process_v2_numbers.py",
                 "inputs_sha256": {p: sha256(root / p) for p in (
                     "registry/rounds.csv", "registry/methods.csv", "registry/lane_families.csv",
                     "registry/edge_families.csv", "registry/edge_map_links.csv",
                     "docs/reviews/lane_scan_20261117/cells.csv", "docs/reviews/lane_scan_20261117/summary.json",
                     "docs/GATES.md", "docs/GATES_ADDENDA.md")}},
        "verdicts": verdicts,
        "cost": {"lane_scan_summary": summary, "lane_scan": cost_killed(cells), "campaign1": campaign1_summary()},
        "overfit": one_split_pbo(cells),
        "trials": trials,
        "dsr": dsr_section(cells, trials),
        "holdout": holdout_reads(root, cells),
        "power": power,
        "sequential": sequential_section(power["r600_sealed_quarter"]["implied_sigma_bp_day"]),
        "mechanisms": mechanism_section(vrows),
        "cost_screen": cost_screen(),
        "docs": doc_counts(root),
        "tool_usage": tool_usage(root),
        "bets": bets_section(),
    }
    if with_git:
        out["effort"] = git_effort(root)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--no-git", action="store_true", help="skip the git-log effort split")
    a = ap.parse_args(argv)
    res = build(ROOT, with_git=not a.no_git)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "numbers.json").write_text(json.dumps(res, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    print(f"wrote {out / 'numbers.json'}")


if __name__ == "__main__":
    main()
