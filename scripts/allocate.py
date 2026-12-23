"""Bayesian allocator report (brick 4 of the adaptive meta-strategy; lab/allocator.py). Information, not orders.

Two commands:
- `rates` (network, run by hand): EURUSD daily volatility from Yahoo EURUSD=X (lab.markets, history before
  2026-10-01), ESTR from the ECB data portal and the Livret A rate from service-public.gouv.fr ->
  research/allocator/external_rates.json. Not run by the workflow.
- `run` (offline): reads research/allocator/population.csv, the committed in-sample series it names, the review CSVs
  and external_rates.json, then writes research/allocator/<YYYY-MM-DD>.md (at most 90 lines, French summary first)
  and research/allocator/allocation.json.

Inputs are published reads only. The forward journals of R509, R446/R447 and R620 are never opened; in-sample series
are cut before their venues' reserved periods (research/discovery/radar/denylist.csv). The owner's real P&L ledger
(--ledger) must live outside the repository; only the decision word (CONTINUE/STOP) and the e-value are written.

usage: python scripts/allocate.py run [--stake EUR ...] [--owner-checks path.json] [--ledger path] [--S 20000]
       python scripts/allocate.py rates
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import html
import importlib.util
import json
import math
import re
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import allocator as al  # noqa: E402
from lab import allocv4 as v4  # noqa: E402
from lab import gate, liquidation, tbill  # noqa: E402

OUT = ROOT / "research" / "allocator"
POP = OUT / "population.csv"
RATES = OUT / "external_rates.json"
CHECKS_EXAMPLE = OUT / "owner_checks.example.json"
SEED = 20261222
STAKES = (2000.0, 50000.0)
STAKE_BAR_BP = 1.52          # docs/reviews/yields_20261203.md:14
LAB_HURDLE_BP = 1.13         # docs/reviews/yields_20261203.md:8
TBILL_DISCOUNT = 4.34        # lab/tbill.py:11 (2026-12-21)
FLAT_TAX = 0.314             # docs/archive/december_decision_20261125.md:20
ADJ_STAKE = 0.446 + 0.067    # docs/reviews/carry_audit_20261222.md:69 and :68 (fixed quantity, 01:18 decisions)
R510_NET, R510_DAYS = 3.97, 30   # experiments/xfund_eea_fast/FINDINGS.md:19
R509_SD = 18.0               # docs/reviews/pending_power_20261222/next_looks.csv:2 (pre-freeze sd)
CRASH_CARRY_BP = 22.71       # docs/reviews/vaults_repro_20261222/crash_days.csv:4 (A4 12-pair book, 2025-10-11)
CRASH_LLP_BP = 534.84        # docs/reviews/vaults_repro_20261222/crash_days.csv:4
STRESS_DAYS = (dt.date(2026, 11, 19) - dt.date(2023, 6, 1)).days + 1   # docs/archive/stake_dhl_20261123.md:16
BASKET = {"down": 0.242, "up": 0.209}                                    # docs/archive/stake_dhl_20261123.md:19
CRASH_WICK = 0.438   # Kraken mark low on 2025-10-10, mean over R509's 126 coins (docs/archive/stake_dhl_20261123.md:205-206)
ORDERLY_RT_BP = 42.0          # round trip per coin (experiments/a_orderly_clamp_fwd/PREREG.md:47-50)
ORDERLY_READ_COST = 0.467     # the round trip over the 90-day look (history_orderly_extended.json cost_bp_day)
ORDERLY_SE90 = 0.204          # se of the 90-day mean (experiments/a_orderly_clamp_fwd/PREREG.md:185)
DEX_VENUE = (4, 86.81793327122467)   # docs/reviews/vault_hazard_20261222/hazard.csv:8 (events, venue-years)
DEX_SEV = [0.0, 0.0, 0.95, 1.0]      # docs/reviews/vault_hazard_20261222/severity.csv:4
DRAIN = (7, 58.207164391461966)      # docs/reviews/vault_hazard_20261222/hazard.csv:2
DRAIN_SEV = [0.0, 0.017, 0.053, 0.063, 0.088, 0.089, 0.362]   # docs/reviews/vault_hazard_20261222/severity.csv:2
CEX_VENUE = (4, 4 / 0.015)   # docs/archive/december_decision_20261125.md:218-219: 4 failures, ~1.5% a venue-year
CEX_SEV = [0.25]             # the same lines: nominal recovery near 75%
HAZ_LOHI = {"dex": (0.015737743865445013, 0.10543350528791563), "drain": (0.0564417752735705, 0.2258848019808491),
            "cex": (0.008, 0.027)}   # hazard.csv:8, hazard.csv:2 (Garwood 90%), december_decision_20261125.md:219
LEVER_GRID = (1.0, 1.25, 1.5, 2.0, 3.0, 5.0)
CHECKS = {"kraken_eea_derivatives_access": "CARRY_KHL", "leverage_cap_10x_pcca": "CARRY_KHL",
          "money_losable_half_at_once": "CARRY_KHL", "kraken_auto_earn_accrues_while_posted": "MARGIN_YIELD_KRAKEN",
          "hl_pm_idle_usdc_earns_as_margin": "MARGIN_YIELD_HL", "lighter_llp_deposit_access": "VAULT_LLP",
          "hlp_deposit_access": "VAULT_HLP", "orderly_extended_access_france": "ORDERLY_CLAMP"}


# ---- inputs --------------------------------------------------------------------------------------------------------

def load_population():
    with open(POP, newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def fnum(x):
    return float(x) if x not in (None, "", "-") else None


def series_carry():
    d = pd.read_csv(ROOT / "experiments/xfund_eea_v1/results/daily.csv", parse_dates=["date"])
    d = d[d.date < "2026-10-01"]            # Kraken and Hyperliquid reserved from 2026-10-01 (denylist.csv:2, :7)
    return d.net_1x.to_numpy() / al.BP


def series_llp():
    d = pd.read_csv(ROOT / "experiments/dexvault_v1/results/gate0/llp_periods.csv", parse_dates=["day"])
    d = d[(d.day >= "2026-01-01") & (d.day < "2026-11-11")]
    return d["return"].to_numpy() / al.BP


def series_hlp():
    d = pd.read_csv(ROOT / "experiments/dexvault_v1/results/gate0/hlp_periods.csv", parse_dates=["day"])
    d = d[(d.day >= "2026-01-01") & (d.day < "2026-11-11")]
    out = []
    for r, n in zip(d["return"], d["days"]):
        k = max(1, int(round(n)))
        out += [r / n / al.BP] * k        # a period's return spread over its days; blocks of 14 keep its variance
    return np.array(out)


def levbook_tail():
    """Pareto tail index of single-coin daily adverse moves from R602's liquidation counts (B1, iso_daily, history,
    1x cost): a leg at leverage L with the levbook's 1% maintenance is liquidated by a move of 1/L - 0.01."""
    d = pd.read_csv(ROOT / "experiments/a_levbook_v1/results/leverage.csv")
    d = d[(d.book == "B1") & (d.policy == "iso_daily") & (d.window == "history") & (d.cost_x == 1)]
    d = d[d.variant != "sized"]
    xs, fs = [], []
    for _, r in d.iterrows():
        L = float(r.variant)
        xs.append(liquidation.flat_liq_move(1.0 / L, 0.01))
        fs.append(r.liquidations / (r.days * r.held_mean * 2))
    return al.tail_index(xs, fs), list(zip(xs, fs))


def r510_gate():
    """lab.gate.go_real() recomputed on R510's 30 published daily nets (fund - cost + price, bp of the book;
    docs/reviews/december_reads/R510_look1_table.txt, window 2026-11-20..2026-12-19), not copied from FINDINGS."""
    rows = []
    for line in (ROOT / "docs/reviews/december_reads/R510_look1_table.txt").read_text().splitlines():
        m = re.search(r"^(2026-\d\d-\d\d) .*fund\s+(-?[\d.]+) cost\s+(-?[\d.]+) price\s+(-?[\d.]+)", line)
        if m and "2026-11-20" <= m.group(1) <= "2026-12-19":
            rows.append((float(m.group(2)) - float(m.group(3)) + float(m.group(4))) * al.BP)
    res = gate.go_real(rows)
    return {"n": res["n"], "mean_bp": res["mean"] / al.BP, "hit": res["hit"], "worst_pct": 100 * res["worst"],
            "pass": res["pass"]}


def load_checks(path):
    checks = {k: False for k in CHECKS}
    if path:
        given = json.loads(Path(path).read_text())
        unknown = set(given) - set(checks)
        if unknown:
            raise SystemExit(f"unknown owner checks: {sorted(unknown)}")
        checks.update({k: bool(v) for k, v in given.items()})
    return checks


def outside_repo(path):
    p = Path(path).resolve()
    if p == ROOT or ROOT in p.parents:
        raise SystemExit("the ledger is personal data: keep it outside the repository")
    return p


# ---- model ---------------------------------------------------------------------------------------------------------

def posteriors(pop, beta=None, level="whole"):
    """{id: (m, v, prior_m, prior_v)} in bp/day of the capital given to the book at 1x. level: CARRY_KHL's
    in-sample input (carry_level; 'whole' = population.csv, the v1-v3 input)."""
    out = {}
    for k in ("CARRY_KHL", "VAULT_LLP", "VAULT_HLP", "ORDERLY_CLAMP"):
        r = pop[k]
        b, lo, hi = (fnum(r["beta"]), fnum(r["beta_lo"]), fnum(r["beta_hi"]))
        if beta is not None:
            lo, hi, b = lo + beta - b, hi + beta - b, beta
        eff, se = fnum(r["is_effect"]), fnum(r["is_se"])
        if k == "CARRY_KHL" and level != "whole":
            eff, se = carry_level(pop, level)[:2]
        m0, v0 = al.shrinkage_prior(eff, se, b, lo, hi, fnum(r["tau"]))
        obs = [(fnum(r["fwd_mean"]), fnum(r["fwd_se"]))] if fnum(r["fwd_mean"]) is not None else []
        m, v = al.normal_update(m0, v0, obs)
        if k == "ORDERLY_CLAMP":       # gross per unit notional of one leg -> a year's net on capital at 1x (x 1/2)
            m, v, m0, v0 = orderly_capital(m, v) + orderly_capital(m0, v0)
        out[k] = (m, v, m0, v0)
    return out


def orderly_capital(m_gross, v_gross):
    """R620's gross gap per unit notional of one leg -> net on capital at 1x over a one-year hold: (gross - round
    trip / 365) x L/2 at L = 1 (experiments/a_orderly_clamp_fwd/PREREG.md:148). The prior shrinks the gross, not the
    fixed cost, as R620's own outside view does (PREREG.md:213-214)."""
    return (m_gross - ORDERLY_RT_BP / al.DAYS) / 2, v_gross / 4


def orderly_gross(m_cap, v_cap):
    return 2 * m_cap + ORDERLY_RT_BP / al.DAYS, 4 * v_cap


def build(pop, post, checks, rates, stake_eur, hazard="central", yields=None):
    """Books and shocks for one run. yields: None = from the owner checks; else a dict of overrides."""
    alpha, _ = levbook_tail()
    fx_last = rates["eurusd"]["last_close"]
    y_k = yields["kraken"] if yields else checks["kraken_auto_earn_accrues_while_posted"]
    y_h = yields["hl"] if yields else checks["hl_pm_idle_usdc_earns_as_margin"]
    carry_yield = 0.0
    if y_k:
        carry_yield += 0.5 * fnum(pop["MARGIN_YIELD_KRAKEN"]["is_effect"]) / 100 / al.DAYS / al.BP
    hl_yield = 0.5 * fnum(pop["MARGIN_YIELD_HL"]["is_effect"]) / 100 / al.DAYS / al.BP if y_h else 0.0
    gate = {k: pop[k]["go_real_pass"] == "y" and all(checks[c] for c, row in CHECKS.items()
                                                     if row == k and c != "leverage_cap_10x_pcca")
            for k in ("CARRY_KHL", "VAULT_LLP", "VAULT_HLP", "ORDERLY_CLAMP")}
    books = [
        al.Book("CARRY_KHL", *post["CARRY_KHL"][:2], noise=series_carry(), noise_block=10, levered=True,
                leverage_grid=LEVER_GRID, mm=(0.05, liquidation.hl_maintenance_rate(3)), venue_share=(0.5, 0.5),
                liq_extra=(0.0023 + 0.0012) / 2, crash_bp=CRASH_CARRY_BP, yield_bp=carry_yield,
                real_ok=gate["CARRY_KHL"]),
        al.Book("VAULT_LLP", *post["VAULT_LLP"][:2], noise=series_llp(), noise_block=10,
                crash_bp=CRASH_LLP_BP, real_ok=gate["VAULT_LLP"]),
        al.Book("VAULT_HLP", *post["VAULT_HLP"][:2], noise=series_hlp(), noise_block=14, real_ok=gate["VAULT_HLP"]),
        al.Book("ORDERLY_CLAMP", *post["ORDERLY_CLAMP"][:2], noise_sum_sd=al.ar1_sum_sd(0.996, 0.587, al.DAYS) / 2,
                levered=True, leverage_grid=(1.0, 2.0, 3.0), mm=(0.05, 0.05), venue_share=(0.5, 0.5),
                liq_extra=0.0021, crash_bp=CRASH_CARRY_BP, real_ok=gate["ORDERLY_CLAMP"]),
    ]
    def fixed(key):   # hazard low/high: the rate at its interval bound instead of a posterior draw
        return None if hazard == "central" else HAZ_LOHI[key][0 if hazard == "low" else 1]
    shocks = [
        al.Shock("hyperliquid_failure", *DEX_VENUE, DEX_SEV, {"CARRY_KHL": 0.5, "VAULT_HLP": 1.0}, fixed("dex")),
        al.Shock("kraken_failure", *CEX_VENUE, CEX_SEV, {"CARRY_KHL": 0.5}, fixed("cex")),
        al.Shock("lighter_failure", *DEX_VENUE, DEX_SEV, {"VAULT_LLP": 1.0}, fixed("dex")),
        al.Shock("orderly_failure", *DEX_VENUE, DEX_SEV, {"ORDERLY_CLAMP": 0.5}, fixed("dex")),
        al.Shock("extended_failure", *DEX_VENUE, DEX_SEV, {"ORDERLY_CLAMP": 0.5}, fixed("dex")),
        al.Shock("llp_drain", *DRAIN, DRAIN_SEV, {"VAULT_LLP": 1.0}, fixed("drain")),
        al.Shock("hlp_drain", *DRAIN, DRAIN_SEV, {"VAULT_HLP": 1.0}, fixed("drain")),
    ]
    yrs = STRESS_DAYS / al.DAYS
    crash = {"events": 1, "exposure_years": yrs}
    if hazard != "central":
        from scipy import stats
        crash["rate"] = float(stats.gamma.ppf(0.05 if hazard == "low" else 0.95, 1.5, scale=1 / yrs))
    basket = {"events": 1, "days": STRESS_DAYS, "alpha": alpha, **BASKET, "crash_down": CRASH_WICK,
              "crash_up": BASKET["up"]}
    usd_on_hl_needed = 2 * 10_000 / (fx_last * stake_eur)   # carry weight whose Hyperliquid half exceeds $10k
    return books, shocks, crash, basket, hl_yield, usd_on_hl_needed


def run_alloc(pop, post, checks, rates, stake_eur, gated, S, hazard="central", yields=None, cap=None, posts=None):
    books, shocks, crash, basket, hl_yield, w_hl10k = build(pop, post, checks, rates, stake_eur, hazard, yields)
    fx_sd = rates["eurusd"]["daily_sd"] * math.sqrt(rates["eurusd"]["days_per_year"])
    base = al.scenario_base(books, shocks, crash, basket, S=S, seed=SEED, fx_sd_annual=fx_sd)
    cash = al.DAYS * tbill.daily_from_discount(TBILL_DISCOUNT)
    cap = cap or (10.0 if checks["leverage_cap_10x_pcca"] else 2.0)
    kw = dict(c=0.10, venue_caps={"VAULT_LLP": 0.20, "VAULT_HLP": 0.20}, hl_cap=0.50,
              hl_share={"CARRY_KHL": 0.5, "VAULT_HLP": 1.0}, gated=gated, leverage_cap=cap, posteriors=posts)
    best = al.allocate(books, base, cash, **kw)
    if hl_yield and best["w"][0] >= w_hl10k:     # the HL yield needs > $10k on the HL account
        books[0].yield_bp += hl_yield
        alt = al.allocate(books, base, cash, **kw)
        if alt["w"][0] >= w_hl10k and alt["info"]["growth"] > best["info"]["growth"]:
            best = alt
    best["ids"] = [b.id for b in books]
    best["cash"] = cash
    best["base"] = base
    return best


def summarize(best, stake_eur, rates):
    eur_cash = rates["eur_cash"]["livret_a_pct"] / 100
    fr = al.fractional(best, best["cash"])
    out = {}
    for f, st in fr.items():
        e = al.eur_stats(best["R"], st["w"], best["cash"], best["base"]["fx"], eur_cash)
        excess = st["mean"] - best["cash"]
        out[str(f)] = {"weights": {i: round(float(w), 4) for i, w in zip(best["ids"], st["w"])},
                       "leverage": best["leverage"], "exp_bp_day": st["mean"] / al.DAYS / al.BP,
                       "excess_bp_day": excess / al.DAYS / al.BP, "eur_yr": st["mean"] * stake_eur,
                       "eur_yr_over_cash": excess * stake_eur, "cvar95_pct": 100 * st["cvar95"],
                       "one_in_20_loss_pct": 100 * st["var95"], "p_loss20": st["p_loss20"],
                       "eur_base": {"exp_eur_yr": e["mean"] * stake_eur, "cvar95_pct": 100 * e["cvar95"],
                                    "one_in_20_loss_pct": 100 * e["var95"],
                                    "exp_over_eur_cash_eur_yr": (e["mean"] - eur_cash) * stake_eur}}
    return out


def calendar(pop, post, checks, rates, S, runner=None, summarize_fn=None):
    """Pre-committed decision calendar: each pending read's outcomes, probability and the paper allocation after.
    runner(posteriors) -> best replaces the legacy 2k paper run (v2); summarize_fn(best) adds a 'v2' field."""
    rows = []
    m, v = post["CARRY_KHL"][:2]
    # R509 look 1: 90-day NW t of net_book >= 2.5 (sd 18), FAIL if mean <= 0; its first 30 days are R510's
    crit = 2.5 * R509_SD / math.sqrt(90)
    outs = al.read_outcomes(m + ADJ_STAKE, v, 60, R509_SD, booked_sum=R510_NET * R510_DAYS, n_total=90,
                            pass_mean=crit, fail_mean=0.0)
    for name, (p, ex, se) in outs.items():
        mm_, vv = al.normal_update(m, v, [(ex - ADJ_STAKE, se)])
        rows.append(("2027-02-17", "R509 look 1 (90 d)", "CARRY_KHL", name, p, ex, {"CARRY_KHL": (mm_, vv)}))
    # R446 gate 1 at 90 days, per vault: EARNED if 1x excess >= 3 points over the 4% hurdle and NW t >= 2
    hurdle = 4.0 / 100 / al.DAYS / al.BP
    for k, sd in (("VAULT_LLP", 8.0328), ("VAULT_HLP", 146.0907 / math.sqrt(14))):   # summary.csv:10 and :3
        mk, vk = post[k][:2]
        crit = hurdle + max(3.0 / 100 / al.DAYS / al.BP, 2.0 * sd / math.sqrt(90))
        for name, (p, ex, se) in al.read_outcomes(mk, vk, 90, sd, pass_mean=crit, fail_mean=hurdle).items():
            rows.append(("2027-02-08", f"R446 gate 1 (90 d), {k[6:]}", k, name, p, ex,
                         {k: al.normal_update(mk, vk, [(ex, se)])}))
    # R620 look 90: t >= 1.6449 at 1x cost (PREREG.md:144), se 0.204 per leg notional (PREREG.md:185); the read's
    # net is the gross minus the round trip over 90 days, so the PASS bar on the gross is 1.6449 x 0.204 + 0.467
    mg, vg = orderly_gross(*post["ORDERLY_CLAMP"][:2])
    outs = al.read_outcomes(mg, vg, 90, ORDERLY_SE90 * math.sqrt(90),
                            pass_mean=1.6449 * ORDERLY_SE90 + ORDERLY_READ_COST, fail_mean=None)
    for name, (p, ex, se_) in outs.items():
        label = "NULL" if name == "NOT YET" else name
        rows.append(("2027-03-23", "R620 look 90", "ORDERLY_CLAMP", label, p, ex - ORDERLY_READ_COST,
                     {"ORDERLY_CLAMP": orderly_capital(*al.normal_update(mg, vg, [(ex, se_)]))}))
    res = []
    for date, read, k, name, p, ex, upd in rows:
        best = (run_alloc(pop, post, checks, rates, STAKES[0], gated=False, S=S, posts=upd) if runner is None
                else runner(upd))
        res.append({"date": date, "read": read, "row": k, "outcome": name, "prob": p, "read_mean_bp": ex,
                    "posterior_m": upd[k][0], "posterior_s": math.sqrt(upd[k][1]),
                    "paper_weights": {i: round(float(w), 4) for i, w in zip(best["ids"], best["w"])},
                    "leverage": best["leverage"],
                    "exp_bp_day": best["info"]["mean"] / al.DAYS / al.BP, "cvar95_pct": 100 * best["info"]["cvar95"]})
        if summarize_fn is not None:
            res[-1]["v2"] = summarize_fn(best)
    return res


# ---- report --------------------------------------------------------------------------------------------------------

def fmt_w(w, lev):
    parts = [f"{k} {100 * v:.0f}%" + (f" @{lev[k]:g}x" if k in ("CARRY_KHL", "ORDERLY_CLAMP") and v > 0 else "")
             for k, v in w.items() if v > 0.0005]
    return ", ".join(parts) or "cash 100%"


def run(args):
    pop = load_population()
    rates = json.loads(RATES.read_text())
    checks = load_checks(args.owner_checks)
    S = args.S
    post = posteriors(pop)
    cash_bp = tbill.daily_from_discount(TBILL_DISCOUNT) / al.BP
    eur_cash_bp = rates["eur_cash"]["livret_a_pct"] / 100 / al.DAYS / al.BP
    table = []
    for k, (m, v, m0, v0) in post.items():
        table.append({"id": k, "prior_m": m0, "prior_s": math.sqrt(v0), "m": m, "s": math.sqrt(v),
                      "p_gt_cash": al.p_above(m, v, cash_bp), "p_gt_lab_hurdle": al.p_above(m, v, LAB_HURDLE_BP),
                      "p_gt_bar": al.p_above(m, v, STAKE_BAR_BP)})
    alpha, pts = levbook_tail()
    now = {}
    for stake in sorted(set(STAKES) | set(args.stake or [])):
        paper = run_alloc(pop, post, checks, rates, stake, gated=False, S=S)
        real = run_alloc(pop, post, checks, rates, stake, gated=True, S=S)
        rck, lam = al.rck_weights(paper["R"], paper["cash"], ub=np.array([1, .2, .2, 1.0]))
        now[str(int(stake))] = {"paper": summarize(paper, stake, rates), "real": summarize(real, stake, rates),
                                "rck_weights": {i: round(float(w), 4) for i, w in zip(paper["ids"], rck)},
                                "rck_lambda": lam}
    sens = {}
    for b in (0.18, 0.30, 0.50):
        p2 = posteriors(pop, beta=b)
        best = run_alloc(pop, p2, checks, rates, STAKES[0], gated=False, S=S)
        sens[f"beta {b:.2f}"] = (best, {k: p2[k][0] for k in p2})
    for hz in ("low", "high"):
        sens[f"hazard {hz}"] = (run_alloc(pop, post, checks, rates, STAKES[0], gated=False, S=S, hazard=hz), None)
    sens["leverage 1x (the mapping's rule)"] = (run_alloc(pop, post, checks, rates, STAKES[0], gated=False, S=S,
                                                          cap=1.0), None)
    owner = {}
    done = {k: True for k in checks}
    no_yield = {**done, "leverage_cap_10x_pcca": False, "kraken_auto_earn_accrues_while_posted": False,
                "hl_pm_idle_usdc_earns_as_margin": False}
    for label, ch, stake, cap in (("checks done, 1x (mapping), no yield", no_yield, 2000.0, 1.0),
                                  ("checks done, 1x (mapping), Kraken Auto Earn accrues",
                                   {**no_yield, "kraken_auto_earn_accrues_while_posted": True}, 2000.0, 1.0)):
        owner[label] = summarize(run_alloc(pop, post, ch, rates, stake, gated=True, S=S, cap=cap), stake,
                                 rates)["1.0"]
    for label, ch, stake in (("checks done, cap 2x, no yield", no_yield, 2000.0),
                             ("+ 10x cap (PCCA)", {**done, "kraken_auto_earn_accrues_while_posted": False,
                                                   "hl_pm_idle_usdc_earns_as_margin": False}, 2000.0),
                             ("+ Kraken Auto Earn accrues", {**done, "hl_pm_idle_usdc_earns_as_margin": False}, 2000.0),
                             ("+ HL portfolio margin, 50k", done, 50000.0)):
        best = run_alloc(pop, post, ch, rates, stake, gated=True, S=S)
        owner[label] = summarize(best, stake, rates)["1.0"]
    cal = calendar(pop, post, checks, rates, S)
    stop = None
    if args.ledger:
        led = pd.read_csv(outside_repo(args.ledger))
        stop = al.stop_rule(led["pnl"].to_numpy(float), float(args.ledger_stake or STAKES[0]),
                            hurdle_bp=eur_cash_bp)
    today = dt.date.today().isoformat()
    js = {"generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "seed": SEED, "S": S,
          "cash_bp_day": cash_bp, "eur_cash_bp_day": eur_cash_bp, "stake_bar_bp_day": STAKE_BAR_BP,
          "owner_checks": checks, "r510_go_real": r510_gate(), "tail_index_levbook": alpha, "levbook_points": pts, "posterior": table,
          "now": now, "calendar": cal,
          "sensitivity": {k: {"weights": {i: round(float(w), 4) for i, w in zip(b["ids"], b["w"])},
                              "leverage": b["leverage"], "exp_bp_day": b["info"]["mean"] / al.DAYS / al.BP,
                              "cvar95_pct": 100 * b["info"]["cvar95"], "posterior_m": pm}
                          for k, (b, pm) in sens.items()},
          "owner_check_outcomes": owner, "stop_rule": stop}
    (OUT / "allocation.json").write_text(json.dumps(js, indent=1, default=float) + "\n")
    (OUT / f"{today}.md").write_text(report(js, today, rates))
    print(f"wrote research/allocator/{today}.md and allocation.json")


def report(js, today, rates):
    P = {r["id"]: r for r in js["posterior"]}
    n2, n50 = js["now"]["2000"], js["now"]["50000"]
    c = P["CARRY_KHL"]
    pk = n2["paper"]["1.0"]
    L = [f"# Allocateur bayésien, sortie du {today} (information, pas des ordres)", "",
         "## Résumé en français",
         f"- **Argent réel maintenant : 100 % cash.** Seul CARRY_KHL a passé `lab.gate.go_real()` (R510), mais ses "
         f"contrôles propriétaire sont en attente ({sum(js['owner_checks'].values())}/{len(js['owner_checks'])} faits). "
         f"`go_real()` recalculé sur les 30 nets publiés : {'PASS' if js['r510_go_real']['pass'] else 'FAIL'} "
         f"(moyenne {js['r510_go_real']['mean_bp']:.2f} pb, {100 * js['r510_go_real']['hit']:.0f} % de jours positifs, "
         f"pire jour {js['r510_go_real']['worst_pct']:.2f} %).",
         f"- **A posteriori, le carry Kraken + Hyperliquid vaut {c['m']:.2f} ± {c['s']:.2f} pb/jour** pour une mise "
         f"réelle à 1x : P(> cash {js['cash_bp_day']:.2f}) = {c['p_gt_cash']:.2f}, P(> barre 1,52) = {c['p_gt_bar']:.2f}.",
         f"- **Portefeuille papier (Kelly sous CVaR 10 %) :** {fmt_w(pk['weights'], pk['leverage'])} ; "
         f"{pk['exp_bp_day']:.2f} pb/jour, {pk['eur_yr']:.0f} €/an sur 2 000 € ({pk['eur_yr_over_cash']:+.0f} € sur le "
         f"T-bill), CVaR95 {pk['cvar95_pct']:.1f} %, perte 1 an sur 20 {pk['one_in_20_loss_pct']:.1f} %. "
         f"Demi-Kelly : {fmt_w(n2['paper']['0.5']['weights'], pk['leverage'])}.",
         f"- **En base euro**, le change EUR/USD ({100 * rates['eurusd']['annual_sd']:.1f} %/an) porte la CVaR du "
         f"Kelly plein à {pk['eur_base']['cvar95_pct']:.1f} % ; le Livret A ({rates['eur_cash']['livret_a_pct']} %) "
         "est le cash de référence en euros.",
         "- **Vaults et Orderly : poids réel 0** tant que R446/R447 (2027-02-08) et R620 (2027-03-23) n'ont pas lu ; "
         "le calendrier ci-dessous dit d'avance ce que chaque issue change.",
         "- Le barème formel reste celui de `docs/archive/december_decision_20261125.md` ; les désaccords sont listés.", "",
         "## Posterior (bp/day of the capital given to the book, at 1x; empirical-Bayes prior, then published reads)",
         "| Book | Prior m ± s | Posterior m | s | P(mu > cash) | P(mu > 1.13) | P(mu > bar 1.52) |", "|---|---|---|---|---|---|---|"]
    for r in js["posterior"]:
        L.append(f"| {r['id']} | {r['prior_m']:.2f} ± {r['prior_s']:.2f} | {r['m']:.2f} | {r['s']:.2f} | "
                 f"{r['p_gt_cash']:.2f} | {r['p_gt_lab_hurdle']:.2f} | {r['p_gt_bar']:.2f} |")
    L += [f"Cash = 3-month bill {js['cash_bp_day']:.3f} bp/day (lab.tbill at 4.34% discount); EUR cash "
          f"{js['eur_cash_bp_day']:.3f} (Livret A {rates['eur_cash']['livret_a_pct']}%). ORDERLY in capital units "
          "(net x L/2 at L = 1).", "",
          "## Allocation now (S = %d, seed %d; CVaR95 <= 10%%, P(loss >= 20%%) <= 5%%, vault venue <= 20%%, "
          "Hyperliquid <= 50%%)" % (js["S"], js["seed"]),
          "Losses are signed (negative = a gain in the bad tail). Paper = no gate, owner checks at their default.",
          "| Stake | Kind | Kelly | Weights | bp/day | €/yr | € over bill | CVaR95 | 1-in-20 loss | EUR base: €/yr, CVaR95 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for stake, blk in (("2k", n2), ("50k", n50)):
        for kind in ("real", "paper"):
            for f, name in (("1.0", "full"), ("0.5", "1/2"), ("0.25", "1/4")):
                s = blk[kind][f]
                if kind == "real" and f != "1.0":
                    continue
                e = s["eur_base"]
                L.append(f"| {stake} | {kind} | {name} | {fmt_w(s['weights'], s['leverage'])} | {s['exp_bp_day']:.2f} | "
                         f"{s['eur_yr']:.0f} | {s['eur_yr_over_cash']:+.0f} | {s['cvar95_pct']:.1f}% | "
                         f"{s['one_in_20_loss_pct']:.1f}% | {e['exp_eur_yr']:.0f}, {e['cvar95_pct']:.1f}% |")
    L += [f"Cross-check, Busseti-Ryu-Boyd risk-constrained Kelly (lambda {n2['rck_lambda']:.1f}, 2k paper): "
          f"{fmt_w(n2['rck_weights'], pk['leverage'])}.", "",
          "## Decision calendar (pre-computed; paper allocation on 2k after each outcome)",
          "| Date | Read | Outcome | P | Read mean | Posterior m ± s | Allocation after | bp/day |",
          "|---|---|---|---|---|---|---|---|"]
    for r in js["calendar"]:
        L.append(f"| {r['date']} | {r['read']} | {r['outcome']} | {r['prob']:.2f} | {r['read_mean_bp']:.2f} | "
                 f"{r['posterior_m']:.2f} ± {r['posterior_s']:.2f} | {fmt_w(r['paper_weights'], r['leverage'])} | "
                 f"{r['exp_bp_day']:.2f} |")
    L += ["R527-30 (~2026-12-25) reads the same Kraken + Hyperliquid book on overlapping days: no update (mapping "
          "12-15 point 4). R509's 180-day look (~2027-05-18) follows a NOT YET; R620's look 180 follows its look 90.", "",
          "## Sensitivity (2k, paper)", "| Case | Weights | bp/day | CVaR95 | CARRY_KHL m |", "|---|---|---|---|---|"]
    for k, s in js["sensitivity"].items():
        pm = s["posterior_m"]["CARRY_KHL"] if s["posterior_m"] else c["m"]
        L.append(f"| {k} | {fmt_w(s['weights'], s['leverage'])} | {s['exp_bp_day']:.2f} | {s['cvar95_pct']:.1f}% | "
                 f"{pm:.2f} |")
    L += ["| Owner checks (real) | Weights | bp/day | CVaR95 | € over bill |", "|---|---|---|---|---|"]
    for k, s in js["owner_check_outcomes"].items():
        L.append(f"| {k} | {fmt_w(s['weights'], s['leverage'])} | {s['exp_bp_day']:.2f} | {s['cvar95_pct']:.1f}% | "
                 f"{s['eur_yr_over_cash']:+.0f} |")
    w50 = n50["paper"]["1.0"]["weights"]["CARRY_KHL"]
    lev = pk["leverage"]["CARRY_KHL"]
    L += ["", "## Against the money mapping (`docs/archive/december_decision_20261125.md`; the mapping rules)",
          f"- Agree: real money today is 0 until the owner's Kraken EEA access is confirmed (§2 R510 row, 12-09 point 4); "
          "Kraken + Hyperliquid only; vaults and R620 get no money on their reads alone.",
          f"- {'DISAGREE' if lev > 1 else 'Agree'}: leverage {lev:g}x on the carry (mapping: 1x on both accounts, §3 as "
          "tightened 2026-12-22).",
          f"- DISAGREE on size: paper Kelly puts {100 * w50:.0f}% of 50k ({w50 * 50000:,.0f} €) in the carry; the mapping "
          "caps stake 1 at min($2,000, €2,000) (12-15 point 3) and needs a forward edge >= 5%/yr after decay to scale (§1).",
          f"- Level: the posterior mean {c['m']:.2f} is {'below' if c['m'] < STAKE_BAR_BP else 'above'} the 1.52 bar "
          f"with P {c['p_gt_bar']:.2f}; the mapping prices stake 1 as a calibration (11-26c), the allocator sizes on "
          "expected log growth over the bill net of tails. Compatible, different reasons.",
          "- Stops: the allocator adds the e-process (STOP when 'mean excess <= 0' gains evidence) to the mapping's 25% "
          "loss stop, R509's -3% kill switch and its two-month +0.5% rule; none replaces them."]
    if js["stop_rule"]:
        L.append(f"- Owner ledger: **{js['stop_rule']['decision']}** (e-value {js['stop_rule']['e_value']:.3g}).")
    L.append("")
    return "\n".join(L)


# ---- v2: the wave-5 hooks as defaults (ALLOCATOR2, docs/reviews/allocator_v2_20261223.md) ------------------------
STAKES_V2 = (2000.0, 10000.0, 25000.0, 50000.0)
TAIL_SUMMARY = ROOT / "docs/reviews/tail_evt_20261222/summary.json"
CAPACITY_SUMMARY = ROOT / "docs/reviews/kraken_capacity_20261223/summary.json"
TRANSFERS = OUT / "transfer_costs.json"
ALARMS = ROOT / "research" / "discovery" / "radar" / "alarms.json"
R510_NETTED = 4.72 - 3.66     # experiments/xfund_eea_fast/FINDINGS.md:18-19 (funding - fund_book): costs m already nets
# Transfer-cost default: one Hyperliquid withdrawal and one Kraken USDC withdrawal a week (REBALANCE replaces it with
# research/allocator/transfer_costs.json). Kraken: support.kraken.com/articles/360000767986, 'USDC - Arbitrum One'
# fee 1.00 USDC (minimum 4.00), fetched 2026-12-23T02:54:00Z, sha256 45a31070937633d49e4fb1135f15e037e61874d3b2f4b
# 247e2de295f56346eb6. Hyperliquid: 1 USDC assumed (its bridge withdrawal fee); not stated on the two docs pages read
# (for-developers/api/bridge2 sha256 ef632603..., trading/fees sha256 b086a412..., 2026-12-23T02:54Z).
DEFAULT_TRANSFERS = {"usd_per_week": 2.0, "source": "default: 1 Hyperliquid withdrawal (1 USDC, assumed) + 1 Kraken "
                     "USDC withdrawal on Arbitrum One (1.00 USDC, support.kraken.com 360000767986) a week"}
LIVRET_A_CAP, LDDS_CAP = 22_950.0, 12_000.0     # scripts/eur_base.py:51-52 (service-public F2365, F2368)
LEP, LEP_CAP = 0.025, 10_000.0                  # scripts/eur_base.py:53 (F2367; RFR <= 23,028 EUR for one part)
MMF_TER = 0.0010                                # scripts/eur_base.py:54 (an assumption there)
KRAKEN_USDC_SHARE = 0.30   # scripts/eur_base.py:56: the USDC buffer's share of the Kraken account (the rest EUR margin)
DECAY_DAYS = 3.9 * 365.25 / 12   # population.csv half_life_months of CARRY_KHL (a sensitivity, never the default)
DECAY_BOOK_DAYS = 6.1 * 365.25 / 12   # experiments/x_segment_v1/results/posthoc.json (SEGMENT, PR #142): R508's net at
                                      # 2x, 14.25 -> 3.61 bp/day Jan..Sep 2026 (a sensitivity, never the default)
# ---- v3 (ALLOCATOR3, docs/reviews/allocator_v3_20261223.md) ----
SIZING_RUNNER = ROOT / "scripts" / "run_x_sizing.py"                       # SIZING's code (cond_tail, liq_dist)
SIZING_ACCOUNTS = ROOT / "experiments" / "x_sizing_v1" / "results" / "accounts_daily.csv"   # its mixed accounts
# v4.1 (ALLOCATOR4B): the netted tail's default input. SIZING2 (R928) rebuilt R871's account paths on all 297 seen days
# with real prices; SIZING's file above has R = X = 0 on its first 175 days (122 priced, kept as the 'summer' stress)
SIZING2_ACCOUNTS = ROOT / "experiments" / "x_sizing_v2" / "results" / "accounts_daily.csv"
SUMMER_ROW = "stress, summer 2026 regime: netted tail on the 122 priced days 2026-06-01..09-30 (v4's default fit)"
VENUE_REVIEW = ROOT / "docs" / "reviews" / "venue_hazard_20261223" / "summary.json"      # scripts/venue_hazard_classes.py
VENUE_C3 = ROOT / "docs" / "reviews" / "venue_hazard_c3_20261223" / "summary.json"   # venue_hazard_classes.py c3 (VENUEHAZ2)
VENUE_HL_C3 = {"review": "hyperliquid", "c3all": "hyperliquid_c3_all"}   # Hyperliquid's input by mode (c4: ALLOCATOR3)
NETTED_GRID = tuple(float(x) for x in np.exp(np.linspace(math.log(0.005), math.log(1.0), 160)))
VENUE_SHOCK_KEY = {"kraken_failure": "kraken", "hyperliquid_failure": "hyperliquid", "lighter_failure": "dex_other",
                   "orderly_failure": "dex_other", "extended_failure": "dex_other"}
_NETTED = {}
# ---- v4 (ALLOCATOR4, docs/reviews/allocator_v4_20261223.md; lab/allocv4.py) ----
REF_DATE = dt.date(2026, 12, 23)       # day 0 of the decay models' time axis (fixed, so reruns reproduce)
IS_WINDOW = ("2025-12-08", "2026-11-15")    # R508's 343 published book days (experiments/xfund_eea_v1/FINDINGS.md:15)
REGIME_START = "2026-06-02"            # Kraken's PF_ funding formula change (R920 kraken_history, R923 STEPDECAY)
SEEN_END = "2026-09-30"                # last seen day (Kraken and Hyperliquid reserved from 2026-10-01)
R510_WINDOW = ("2026-11-20", "2026-12-19")  # R510 look 1 (docs/reviews/december_reads/R510_look1_table.txt)
R509_NEW = ("2026-12-20", "2027-02-17")     # the 60 days R509's look 1 adds to R510's 30 (calendar)
MONTH = 365.25 / 12
MIX_HALF_LIFE = (5.1 + 6.1) / 2 * MONTH   # STEPDECAY R923 post hoc 5.1 months, SEGMENT R883 6.1 months
MIX_PRIOR_F = 0.5                      # prior P(no decay); R510's marginal likelihood sets the posterior odds
FREEZE_DAYS, BAND_S = 28, 0.6          # Binance 2026-10-29: withdrawals fully back ~4 weeks later; REBALANCE band s
EUEU_POSTHOC = ROOT / "experiments" / "x_eueu_v1" / "results" / "posthoc.json"   # R924 post hoc (EUEU)
DAILY_R508 = ROOT / "experiments" / "xfund_eea_v1" / "results" / "daily.csv"


def days_from_ref(a, b):
    """A window of dates [a, b] (inclusive) as days from REF_DATE: (a - ref, b - ref + 1)."""
    f = dt.date.fromisoformat
    return float((f(a) - REF_DATE).days), float((f(b) - REF_DATE).days + 1)


def carry_daily(start=None, path=None):
    """R508's daily net_1x (bp/day of two-leg capital) from `start` to the last seen day, streamed: the file is sorted
    by date and reading stops at the first row on or after 2026-10-01 (nothing later is parsed)."""
    out = []
    with open(path or DAILY_R508, newline="") as fh:
        rd = csv.DictReader(fh)
        for r in rd:
            if r["date"] >= "2026-10-01":
                break
            if start is None or r["date"] >= start:
                out.append(float(r["net_1x"]) / al.BP)
    return np.array(out)


def carry_level(pop, level="whole"):
    """CARRY_KHL's in-sample level input: (effect, se, (first, last day), label). 'whole' = population.csv (R508's
    343 published days, se = mean / iid t, shrink_pairs.csv:9); 'current' = R508's daily net from 2026-06-02 to
    2026-09-30, se = sd / sqrt(n) (the same iid convention)."""
    r = pop["CARRY_KHL"]
    if level == "whole":
        return fnum(r["is_effect"]), fnum(r["is_se"]), IS_WINDOW, "whole window (R508 published, 343 days)"
    if level != "current":
        raise ValueError(level)
    x = carry_daily(REGIME_START)
    return float(x.mean()), float(x.std(ddof=1) / math.sqrt(len(x))), (REGIME_START, SEEN_END), \
        f"current regime ({REGIME_START}..{SEEN_END}, {len(x)} days)"


def carry_mix(pop, level="whole", prior_f=MIX_PRIOR_F, half_life=MIX_HALF_LIFE, extra=None):
    """M1313: BMA of 'no decay' and 'half-life H' for CARRY_KHL (lab.allocv4.decay_mixture) on the level input,
    the forward read R510 (population.csv fwd_mean / fwd_se) and `extra` reads [(mean, se, (first, last))]."""
    r = pop["CARRY_KHL"]
    eff, se, win, _ = carry_level(pop, level)
    obs = [(fnum(r["fwd_mean"]), fnum(r["fwd_se"]), days_from_ref(*R510_WINDOW))]
    obs += [(x, s, days_from_ref(*w)) for x, s, w in (extra or [])]
    prior = (fnum(r["beta"]), fnum(r["beta_lo"]), fnum(r["beta_hi"]), fnum(r["tau"]))
    return v4.decay_mixture(eff, se, days_from_ref(*win), obs, prior, half_life, prior_f)


def v2_options(args):
    """The hooks as explicit options; the defaults switch every hook on. --legacy bypasses all of them."""
    o = {"tail": getattr(args, "tail", "netted"), "capacity": not getattr(args, "no_capacity", False),
         "eur": not getattr(args, "usd_base", False), "radar": not getattr(args, "no_radar", False),
         "lep": bool(getattr(args, "lep", False)), "decay": None, "venue": getattr(args, "venue_inputs", "review"),
         # v4 (ALLOCATOR4): level input, decay mixture (None = v3's no decay), netted-tail fit, information options
         "level": getattr(args, "level", "whole"), "tail_fit": getattr(args, "tail_fit", "priced"),
         "decay_mix": None if getattr(args, "no_decay_mix", False) else MIX_PRIOR_F, "mix_half_life": MIX_HALF_LIFE,
         "capacity_mult": 1.0, "eu": None, "freeze": None}
    pop = load_population()
    blk = getattr(args, "block", None)
    o["block"] = int(blk) if blk else int(math.ceil(fnum(pop["CARRY_KHL"]["episode_life_days"])))
    o["usd_share"] = {k: fnum(pop[k]["usd_share"]) for k in ("CARRY_KHL", "VAULT_LLP", "VAULT_HLP", "ORDERLY_CLAMP")}
    if getattr(args, "no_transfer_costs", False):
        o["transfers"] = None
    else:
        p = Path(args.transfer_costs) if getattr(args, "transfer_costs", None) else TRANSFERS
        o["transfers"] = json.loads(p.read_text()) if p.exists() else dict(DEFAULT_TRANSFERS)
        o["transfers"].setdefault("source", str(p))
    o["radar_caps"] = radar_caps_now() if o["radar"] else {}
    return o


def radar_caps_now(path=None, now=None):
    """lab.allocator.radar_caps on research/discovery/radar/alarms.json; missing or unparsable -> {}."""
    try:
        alarms = json.loads(Path(path or ALARMS).read_text())
    except (OSError, ValueError):
        return {}
    pop = load_population()
    attached = {k: r["attach_to"] for k, r in pop.items() if r.get("attach_to")}
    return al.radar_caps(alarms, now or dt.datetime.now(dt.timezone.utc), attached=attached)


def tail_hook(mode="evt"):
    """TAILEVT hook: the basket tail fitted to the conditional EVT model's average daily exceedance frequencies of
    the Kraken long (down moves) and the Hyperliquid short (up moves), docs/reviews/tail_evt_20261222/summary.json
    hook.grid_freq, moves >= 15%. mode 'evt' (default): each side its own tail index and scale (al.side_tail), the
    fit that matches the realized exceedances on both sides (allocate.py tails); 'evt1': TAILEVT's proposal,
    lab.tail_evt.allocator_basket, the heavier side's index on both sides. The crash keys stay the caller's."""
    from lab import tail_evt
    d = json.loads(TAIL_SUMMARY.read_text())
    g = d["hook"]["grid_freq"]
    one = tail_evt.allocator_basket(d["grid_x"], g["kraken"]["down"], g["hyperliquid"]["up"], STRESS_DAYS)
    if mode == "evt1":
        return one
    a_dn, x_dn = al.side_tail(d["grid_x"], g["kraken"]["down"], STRESS_DAYS)
    a_up, x_up = al.side_tail(d["grid_x"], g["hyperliquid"]["up"], STRESS_DAYS)
    return {"events": 1, "days": STRESS_DAYS, "alpha": min(a_dn, a_up), "alpha_down": a_dn, "alpha_up": a_up,
            "down": x_dn, "up": x_up}


def capacity_table(mult=1.0):
    """CAPACITY's calibrated main case (costs x1, taker): {leverage: [(stake_eur, drag bp/day of the stake)]} from
    docs/reviews/kraken_capacity_20261223/summary.json capacity_calibrated (class thin_calibrated_R510). mult 2 or 3:
    the same table at costs x2 / x3 (a sensitivity)."""
    rows = json.loads(CAPACITY_SUMMARY.read_text())["capacity_calibrated"]["rows"]
    return {r["lev"]: [(x["stake_eur"], x["drag_bp_day"]) for x in r["rows"]] for r in rows
            if r["mult"] == mult and r["maker"] == 0.0 and r.get("class") == "thin_calibrated_R510"}


def ladder_spec(rates, lep=False):
    """The French cash ladder after tax (lab.eur_base.cash_ladder order): Livret A and LDDS tax-free to their caps,
    LEP if eligible, then a euro money-market fund at ESTR minus fees after the 31.4% PFU."""
    la = rates["eur_cash"]["livret_a_pct"] / 100
    lad = [("lep", LEP, 0.0, LEP_CAP)] if lep else []      # the first rung when eligible (highest after-tax rate)
    lad += [("livret_a", la, 0.0, LIVRET_A_CAP), ("ldds", la, 0.0, LDDS_CAP)]
    return lad + [("mmf", rates["eur_cash"]["estr_pct"] / 100 - MMF_TER, FLAT_TAX, None)]


def _sizing_runner():
    spec = importlib.util.spec_from_file_location("run_x_sizing", SIZING_RUNNER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def netted_accounts(path=None, fit="v3"):
    """M1103 netted account tail (SIZING, experiments/x_sizing_v1 Step 0): the mixed Kraken and Hyperliquid accounts'
    daily (R, X) per unit of gross notional from SIZING's committed accounts_daily.csv, streamed and stopped at the
    first row on or after 2026-10-01 (nothing later is parsed), each fitted by SIZING's own conditional EVT
    (scripts/run_x_sizing.py cond_tail: AR(1)-GARCH(1,1), GPD on standardized excursions) and tabulated on
    NETTED_GRID as a daily exceedance frequency. net_share: the Kraken account's daily net long share of gross
    (2 longs - open) / 20 slots, for the crash floor. Cached per path and fit.
    fit 'v3' (allocator v3, ALLOCATOR3): every row of SIZING's file. fit 'summer' (v4's default, now the stress row
    'summer 2026 regime'): SIZING's hourly candles (data/tail_evt_20261222) start in 2026-06, and account_paths fills
    the earlier hours backwards, so R = X = 0 on every day before the first priced day (175 of 297); the GARCH filters
    and one pooled GPD (M1315) use its 122 priced days 2026-06-01..09-30 only. fit 'priced' (v4.1 default): the same
    M1315 fit on SIZING2's file (R928, 297 priced days, none zero-filled). net_share keeps every row (positions are
    known on every day; only prices were missing)."""
    if fit == "priced":
        return netted_priced(path)
    if fit == "summer":
        return netted_priced(path or SIZING_ACCOUNTS)
    if fit != "v3":
        raise ValueError(fit)
    p = Path(path or SIZING_ACCOUNTS)
    if str(p) in _NETTED:
        return _NETTED[str(p)]
    cols = ("R_kraken", "X_kraken", "R_hl", "X_hl", "kraken_longs", "open")
    rows, dates = [], []
    with open(p, newline="") as fh:
        rd = csv.reader(fh)
        h = next(rd)
        ix = [h.index(c) for c in cols]
        for row in rd:
            if row[h.index("date")] >= "2026-10-01":
                break                                   # sorted by date: no reserved row is parsed
            dates.append(row[h.index("date")])
            rows.append([float(row[i]) for i in ix])
    a = np.array(rows, float)
    rx = _sizing_runner()
    p_k, fit_k = rx.cond_tail(a[:, 0], a[:, 1])
    p_h, fit_h = rx.cond_tail(a[:, 2], a[:, 3])
    out = {"events": 1, "x": list(NETTED_GRID), "f_kraken": [p_k(x) for x in NETTED_GRID],
           "f_hl": [p_h(x) for x in NETTED_GRID], "net_share": list((2 * a[:, 4] - a[:, 5]) / rx.SLOTS),
           "source": str(p.relative_to(ROOT)) if ROOT in p.parents else str(p), "window": [dates[0], dates[-1]],
           "days": len(dates), "x99": {"kraken": float(np.quantile(a[:, 1], 0.99)), "hl": float(np.quantile(a[:, 3], 0.99))},
           "fit": {"kraken": {k: v for k, v in fit_k.items() if k != "garch"}, "hl": {k: v for k, v in fit_h.items()
                                                                                      if k != "garch"}},
           "p_liq_per_year": {str(L): {"kraken": 365 * p_k(d[0]), "hl": 365 * p_h(d[1])}
                              for L in (1.0, 1.5, 2.0, 3.0) for d in [al.mixed_liq_moves(L, 0.05,
                                                                                         liquidation.hl_maintenance_rate(3))]}}
    _NETTED[str(p)] = out
    return out


def netted_priced(path=None):
    """M1315: netted_accounts' tail on the priced days only, one GPD on the two accounts' pooled standardized
    excursions (lab.allocv4.pooled_tail with SIZING's lab.tail_evt pieces). Default input (v4.1): SIZING2's file
    (297 priced days); v4 read SIZING's (122 priced days, the 'summer' fit). 'rows' holds the priced
    (R_k, X_k, R_h, X_h) for the transfer-freeze stress (not written to allocation.json)."""
    from lab import tail_evt
    p = Path(path or SIZING2_ACCOUNTS)
    key = str(p) + "#priced"
    if key in _NETTED:
        return _NETTED[key]
    cols = ("R_kraken", "X_kraken", "R_hl", "X_hl", "kraken_longs", "open")
    rows, dates = [], []
    with open(p, newline="") as fh:
        rd = csv.reader(fh)
        h = next(rd)
        ix = [h.index(c) for c in cols]
        for row in rd:
            if row[h.index("date")] >= "2026-10-01":
                break                                   # sorted by date: no reserved row is parsed
            dates.append(row[h.index("date")])
            rows.append([float(row[i]) for i in ix])
    a = np.array(rows, float)
    i0 = v4.first_priced(a[:, 0], a[:, 2])
    b = a[i0:]
    (p_k, p_h), tm, fits = v4.pooled_tail([(b[:, 0], b[:, 1]), (b[:, 2], b[:, 3])], tail_evt.fit_garch,
                                          tail_evt.garch_filter, tail_evt.TailModel)
    mm_h = liquidation.hl_maintenance_rate(3)
    out = {"events": 1, "x": list(NETTED_GRID), "f_kraken": [p_k(x) for x in NETTED_GRID],
           "f_hl": [p_h(x) for x in NETTED_GRID], "net_share": list((2 * a[:, 4] - a[:, 5]) / 20.0),
           "source": str(p.relative_to(ROOT)) if ROOT in p.parents else str(p), "window": [dates[i0], dates[-1]],
           "days": len(b), "zero_filled_days_dropped": i0, "fit_kind": "priced days, pooled GPD (M1315)",
           "x99": {"kraken": float(np.quantile(b[:, 1], 0.99)), "hl": float(np.quantile(b[:, 3], 0.99))},
           "fit": {"pooled_gpd": {"xi": float(tm.xi), "beta": float(tm.beta), "u": float(tm.u), "k": int(tm.k),
                                  "n": int(tm.n)}, "garch": {"kraken": fits[0], "hl": fits[1]}},
           "p_liq_per_year": {str(L): {"kraken": 365 * p_k(d[0]), "hl": 365 * p_h(d[1])}
                              for L in (1.0, 1.5, 2.0, 3.0) for d in [al.mixed_liq_moves(L, 0.05, mm_h)]},
           "rows": b[:, :4]}
    _NETTED[key] = out
    return out


def freeze_loss(acc, base, carry, L, start="band", days=FREEZE_DAYS, seed=SEED + 5):
    """M1314: a T-day withdrawal freeze on one venue in every scenario, so no margin transfer moves between the
    two mixed accounts. Each scenario takes a circular T-day window of the priced account days (both accounts on the
    same days, lab.allocv4.window_paths) and one extra day from the fitted tail on a random day of the window
    (lab.allocator.annual_max_from_freq at T days, the scenario's own rate multiplier is not used). An account is
    liquidated when Y = max_t (X_t - C_{t-1} / (1 + mm)) reaches its start distance: REBALANCE's band edge s x the
    centre distance ('band', the moment the rule needs a transfer) or the centre ('centre'). Returns the loss per
    scenario (fraction of the carry's capital, M1103's liquidation loss) and the probabilities."""
    rng = np.random.default_rng(seed)
    S = base["S"]
    r = np.asarray(acc["rows"], float)
    starts = rng.integers(0, len(r), S)
    tail_day = rng.integers(0, days, S)
    mk = al.annual_max_from_freq(acc["x"], acc["f_kraken"], rng, S, days)
    mh = al.annual_max_from_freq(acc["x"], acc["f_hl"], rng, S, days)
    d_k, d_h = al.mixed_liq_moves(L, carry.mm[0], carry.mm[1])
    if start == "band":
        d_k, d_h = v4.band_start(d_k, BAND_S), v4.band_start(d_h, BAND_S)
    xk, ck = v4.window_paths(r[:, 0], r[:, 1], starts, days)
    xh, ch = v4.window_paths(r[:, 2], r[:, 3], starts, days)
    yk = v4.freeze_excursion(xk, ck, carry.mm[0], mk, tail_day)
    yh = v4.freeze_excursion(xh, ch, carry.mm[1], mh, tail_day)
    lk, lh = yk >= d_k, yh >= d_h
    loss = (lk * v4.netted_liq_loss(L, carry.mm[0], d_k, carry.liq_extra, carry.venue_share[0])
            + lh * v4.netted_liq_loss(L, carry.mm[1], d_h, carry.liq_extra, carry.venue_share[1]))
    return loss, {"start": start, "days": days, "leverage": L, "d_start": {"kraken": d_k, "hl": d_h},
                  "p_liq_kraken_account": float(lk.mean()), "p_liq_hl_account": float(lh.mean()),
                  "p_liq_any": float((lk | lh).mean()), "y99": {"kraken": float(np.quantile(yk, 0.99)),
                                                                "hl": float(np.quantile(yh, 0.99))},
                  "mean_loss_pct_of_carry": 100 * float(loss.mean())}


def venue_inputs(mode="review"):
    """Venue-failure shocks {key: ((events, venue_years), severities, (garwood90 lo, hi))} for the keys of
    VENUE_SHOCK_KEY. 'v2': the values of allocator v1/v2 (CEX_VENUE, DEX_VENUE, ...); 'c4': the class inputs of
    docs/reviews/venue_hazard_20261223.md (summary.json allocator_inputs; Hyperliquid at C4, ALLOCATOR3's v3 default);
    'review' (default): the same with Hyperliquid at C3 perp DEXs + bridges (docs/reviews/venue_hazard_c3_20261223.md);
    'c3all': Hyperliquid at C3 pooled over every family, spot AMMs and lenders included (a sensitivity)."""
    if mode == "v2":
        dex = (DEX_VENUE, DEX_SEV, HAZ_LOHI["dex"])
        return {"kraken": (CEX_VENUE, CEX_SEV, HAZ_LOHI["cex"]), "hyperliquid": dex, "dex_other": dex}
    js = dict(json.loads(VENUE_REVIEW.read_text())["allocator_inputs"])
    if mode in VENUE_HL_C3:
        js["hyperliquid"] = json.loads(VENUE_C3.read_text())["allocator_inputs"][VENUE_HL_C3[mode]]
    elif mode != "c4":
        raise ValueError(mode)
    return {k: ((v["events"], v["venue_years"]), v["severities"], tuple(v["garwood90"])) for k, v in js.items()}


def build_v2(pop, post, checks, rates, stake_eur, o, hazard="central"):
    books, shocks, crash, basket, hl_yield, w_hl10k = build(pop, post, checks, rates, stake_eur, hazard)
    if o["tail"] in ("evt", "evt1", "netted"):
        basket = {**basket, **tail_hook("evt" if o["tail"] == "netted" else o["tail"])}
    if o["tail"] == "netted":     # CARRY_KHL from its netted accounts; the basket stays for ORDERLY_CLAMP
        basket["accounts"] = netted_accounts(fit=o.get("tail_fit", "v3"))
        books[0].netted = True
    if o.get("venue", "v2") != "v2":
        vi = venue_inputs(o["venue"])
        new = []
        for sh in shocks:
            key = VENUE_SHOCK_KEY.get(sh.name)
            if key:
                (ev, yrs), sev, lohi = vi[key]
                rate = None if hazard == "central" else lohi[0 if hazard == "low" else 1]
                sh = al.Shock(sh.name, ev, yrs, list(sev), dict(sh.hits), rate)
            new.append(sh)
        shocks = new
    if o.get("eu") is not None:   # EU-EU information rows: the Hyperliquid leg moved to a C1b venue (lab.eueu, R924)
        from lab import eueu
        (ev, yrs), sev, _ = venue_inputs(o["venue"] if o.get("venue", "v2") != "v2" else "review")["kraken"]
        shocks = eueu.eu_shocks(shocks, al.Shock, "CARRY_KHL", ((ev, yrs), list(sev)))
    books[0].noise_block = o["block"]
    if o["eur"] and checks["kraken_auto_earn_accrues_while_posted"]:
        # EUR margin on Kraken: the USDC Auto Earn accrues on the USDC buffer only
        k = 0.5 * fnum(pop["MARGIN_YIELD_KRAKEN"]["is_effect"]) / 100 / al.DAYS / al.BP
        books[0].yield_bp -= k * (1.0 - KRAKEN_USDC_SHARE)
    return books, shocks, crash, basket, hl_yield, w_hl10k


def run_alloc_v2(pop, post, checks, rates, stake_eur, gated, S, o, posts=None, cap=None, hazard="central"):
    """One v2 allocation: EUR after tax against the ladder (o['eur']), the EVT tail, the size-dependent cost and the
    transfer cost of CARRY_KHL evaluated at its own capital (fixed point on w x stake, at most 4 passes), the
    radar caps and the episode-life bootstrap block."""
    books, shocks, crash, basket, hl_yield, w_hl10k = build_v2(pop, post, checks, rates, stake_eur, o, hazard)
    fx_sd = rates["eurusd"]["daily_sd"] * math.sqrt(rates["eurusd"]["days_per_year"])
    base = al.scenario_base(books, shocks, crash, basket, S=S, seed=SEED, fx_sd_annual=fx_sd)
    ladder = ladder_spec(rates, o["lep"])
    if o["eur"]:
        from lab import eur_base as eb
        cash = eb.cash_ladder(stake_eur, ladder)[0]
        u = [o["usd_share"][b.id] for b in books]
        transform = lambda R: al.eur_after_tax(R, base["fx"], u, FLAT_TAX)  # noqa: E731
    else:
        cash, transform = al.DAYS * tbill.daily_from_discount(TBILL_DISCOUNT), None
    cap = cap or (10.0 if checks["leverage_cap_10x_pcca"] else 2.0)
    caps = {"VAULT_LLP": 0.20, "VAULT_HLP": 0.20}
    caps.update({k: v for k, v in o["radar_caps"].items() if k in {b.id for b in books}})
    kw = dict(c=0.10, venue_caps=caps, hl_cap=0.50, hl_share={"CARRY_KHL": 0.5, "VAULT_HLP": 1.0}, gated=gated,
              leverage_cap=cap, transform=transform)
    posts = posts or {}
    table = capacity_table(o.get("capacity_mult", 1.0)) if o["capacity"] else None
    tc = al.transfer_cost_fn(o["transfers"], rates["eurusd"]["last_close"]) if o["transfers"] else None
    mix = None
    if o.get("decay_mix") is not None:   # M1313: per scenario, draw the model (u_mix) then the level (the book's z)
        extra = None
        if "CARRY_KHL" in posts:         # a calendar outcome: the read it adds, recovered from the normal update
            x, se = v4.implied_obs(books[0].m, books[0].v, *posts["CARRY_KHL"])
            extra = [(x, se, R509_NEW)]
        mix = carry_mix(pop, o.get("level", "whole"), o["decay_mix"], o.get("mix_half_life", MIX_HALF_LIFE), extra)
        u_mix = np.random.default_rng(SEED + 4).random(S)    # its own stream: the base draws are unchanged

    def mean_at(capital):
        def f(b, L):
            if b.id != "CARRY_KHL":
                return posts.get(b.id)
            m, v = posts.get("CARRY_KHL", (b.m, b.v))
            if mix is not None:
                m, v = v4.mixture_draw(base["z"][b.id], u_mix, mix["components"], mix["weights"]), 0.0
            elif o["decay"]:
                m = m * al.decay_factor(o["decay"])
            if o.get("eu") is not None:   # EU-EU information rows: the level scaled by the seen share (R924)
                m, v = m * o["eu"], v * o["eu"] ** 2
            if table:
                m = al.size_adjusted_mean(m, R510_NETTED, al.grid_cost(table, capital, L), L)
            if tc:
                m = m - tc(capital, L) / L
            return m, v
        return f

    frac, passes = 1.0, 0
    for passes in range(1, 5):
        capital = max(frac, 0.05) * stake_eur
        best = al.allocate(books, base, cash, mean_fn=mean_at(capital), **kw)
        new = float(best["w"][0])
        if not (table or tc) or abs(new - frac) < 0.005:
            break
        frac = new
    if hl_yield and best["w"][0] >= w_hl10k:     # the HL yield needs > $10k on the HL account
        books[0].yield_bp += hl_yield
        alt = al.allocate(books, base, cash, mean_fn=mean_at(capital), **kw)
        if alt["w"][0] >= w_hl10k and alt["info"]["growth"] > best["info"]["growth"]:
            best = alt
    adjusted = table or tc or o["decay"] or mix is not None or o.get("eu") is not None
    best.update(ids=[b.id for b in books], cash=cash, base=base, capital_eur=capital, passes=passes,
                ladder=ladder, eur=o["eur"], mix=mix,
                carry_m_at_1x=float(np.mean(mean_at(capital)(books[0], 1.0)[0])) if adjusted else books[0].m)
    if o.get("freeze"):    # M1314 stress at the chosen weights and leverages (the allocation itself is unchanged)
        lev, f_ = best["leverage"], mean_at(capital)
        cols = []
        for bk in books:
            mv = f_(bk, lev[bk.id])
            cols.append(al.book_returns(bk, base, lev[bk.id], *(mv if mv is not None else (None, None))))
        Ru = np.column_stack(cols)
        T_ = transform or (lambda R: R)  # noqa: E731
        acc = basket.get("accounts")
        acc = acc if acc and "rows" in acc else netted_priced()
        runs = {}
        for start in ("band", "centre"):
            loss, info = freeze_loss(acc, base, books[0], lev["CARRY_KHL"], start)
            Rf = Ru.copy()
            Rf[:, 0] = np.maximum(Rf[:, 0] - loss, -1.0)
            runs[start] = (T_(Rf), info)
        best["freeze"] = {"R_check_max_abs": float(np.abs(T_(Ru) - best["R"]).max()), "runs": runs}
    return best


def summarize_v2(best, stake_eur):
    """Owner figures of one v2 allocation (full and half Kelly): EUR/yr after tax, the ladder alone, the 1-in-20
    loss, CVaR95, P(beat the ladder over one year). The cash left sits in the ladder at its own blended rate."""
    from lab import eur_base as eb
    lad = best["ladder"]
    alone = eb.cash_ladder(stake_eur, lad)[0] if best["eur"] else best["cash"]
    out = {}
    for f in (1.0, 0.5):
        w = best["w"] * f
        left = (1.0 - w.sum()) * stake_eur
        r_left = (eb.cash_ladder(left, lad)[0] if left > 0 else 0.0) if best["eur"] else best["cash"]
        rp = best["R"] @ w + (1.0 - w.sum()) * r_left
        loss = -rp
        out[str(f)] = {"weights": {i: round(float(x), 4) for i, x in zip(best["ids"], w)},
                       "leverage": best["leverage"], "eur_yr": float(rp.mean() * stake_eur),
                       "ladder_eur_yr": float(alone * stake_eur), "over_ladder_eur_yr": float((rp.mean() - alone) * stake_eur),
                       "one_in_20_loss_pct": 100 * float(np.quantile(loss, 0.95)),
                       "one_in_20_loss_eur": float(np.quantile(loss, 0.95) * stake_eur),
                       "one_in_100_loss_pct": 100 * float(np.quantile(loss, 0.99)),
                       "one_in_100_loss_eur": float(np.quantile(loss, 0.99) * stake_eur),
                       "cvar95_pct": 100 * al._cvar(loss), "p_beat_ladder": float((rp > alone).mean()),
                       "p_loss20": float((loss >= 0.20).mean()), "carry_capital_eur": float(best["capital_eur"]),
                       "carry_m_at_1x_bp_day": float(best["carry_m_at_1x"]), "passes": best["passes"]}
    return out


def tails(_args):
    """Hook 1 reconciliation (offline, needs data/tail_evt_20261222): why the v1 Pareto tail is too thin at 1 day
    but heavier at one year. Realized basket exceedances (852 out-of-sample days to 2026-09-30) against each tail's
    expected count, and CARRY_KHL alone in the allocator's scenarios (with its venue shocks and crash days) at 1, 1.5
    and 2x. Writes docs/reviews/allocator_v2_20261223/tails.json."""
    import pyarrow.parquet as pq
    d = json.loads(TAIL_SUMMARY.read_text())
    tails_ = {"current": {"alpha": d["alloc_alpha"], "down": BASKET["down"], "up": BASKET["up"]},
              "evt1": tail_hook("evt1"), "evt": tail_hook("evt")}
    p0 = 1.5 / STRESS_DAYS
    t_cut = (dt.date(2026, 10, 1) - dt.date(1970, 1, 1)).days       # filter at read time: rows < 2026-10-01 only
    f = pq.read_table(ROOT / "data/tail_evt_20261222/derived/forecasts_k1.parquet", columns=["t", "side", "x", "venue"],
                      filters=[("kind", "==", "basket"), ("t", "<", t_cut)]).to_pandas()
    legs = {"kraken_long": ("kraken", "down", 0.05), "hl_short": ("hyperliquid", "up", liquidation.hl_maintenance_rate(3))}
    out = {"p0": p0, "tails": tails_, "window": [str(dt.date(1970, 1, 1) + dt.timedelta(days=int(f.t.min()))),
                                                 str(dt.date(1970, 1, 1) + dt.timedelta(days=int(f.t.max())))],
           "exceedances": [], "one_year": []}
    gx = d["grid_x"]
    for leg, (venue, side, mm) in legs.items():
        x = f[(f.venue == venue) & (f.side == side)].x.to_numpy()
        n = len(x)
        sgn = +1 if side == "down" else -1
        for thr in (0.10, 0.15, 0.20, 0.30) + tuple(round(al.account_liq_move(L, mm, sgn), 4) for L in (1.5, 2.0)):
            row = {"leg": leg, "x": thr, "days": n, "observed": int((x >= thr).sum())}
            for name, tl in tails_.items():
                a = tl.get("alpha_" + side, tl["alpha"])
                row["expected_" + name] = n * p0 * (thr / tl[side]) ** -a
            gf = d["hook"]["grid_freq"][venue][side]
            row["expected_conditional_evt"] = n * gf[gx.index(thr)] if thr in gx else None
            out["exceedances"].append(row)
    pop = load_population()
    post = posteriors(pop)
    rates = json.loads(RATES.read_text())
    books, shocks, crash, b0, *_ = build(pop, post, load_checks(None), rates, 2000.0)
    carry = books[0]
    variants = [("current", b0, shocks, True), ("current, no venue shocks", b0, [], True),
                ("current, no bootstrap noise", b0, shocks, False),
                ("current, no crash floor", {**b0, "crash_down": 0.0, "crash_up": 0.0}, shocks, True),
                ("current, p0 fixed at its mean", {**b0, "events": 1.5e6 - 0.5, "days": STRESS_DAYS * 1e6}, shocks, True),
                ("evt1 (TAILEVT one index)", {**b0, **tails_["evt1"]}, shocks, True),
                ("evt (one index per side)", {**b0, **tails_["evt"]}, shocks, True)]
    for name, bk, shk, noise in variants:
        bb = al.Book(**{**carry.__dict__, "noise": carry.noise if noise else None, "noise_sum_sd": None})
        base = al.scenario_base([bb], shk, crash, bk, S=20_000, seed=SEED)
        for L in (1.0, 1.5, 2.0):
            r = al.book_returns(bb, base, L)
            xl, xs = al.account_liq_move(L, bb.mm[0], +1), al.account_liq_move(L, bb.mm[1], -1)
            out["one_year"].append({"tail": name, "L": L, "mean_pct": 100 * float(r.mean()),
                                    "one_in_20_loss_pct": 100 * float(np.quantile(-r, 0.95)),
                                    "p_liq_long": float((base["move_down"] >= xl).mean()),
                                    "p_liq_short": float((base["move_up"] >= xs).mean()),
                                    "short_liq_loss_pct": 100 * bb.venue_share[1] * L * (bb.mm[1] * (1 + xs) + bb.liq_extra),
                                    "x_liq_long": xl, "x_liq_short": xs})
    dest = ROOT / "docs/reviews/allocator_v2_20261223"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "tails.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(out["window"], {k: {kk: round(vv, 4) for kk, vv in v.items() if isinstance(vv, float)} for k, v in tails_.items()})
    for r in out["exceedances"]:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    for r in out["one_year"]:
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k not in ("x_liq_long",)})


def run_v2(args):
    o = v2_options(args)
    pop = load_population()
    rates = json.loads(RATES.read_text())
    checks = load_checks(args.owner_checks)
    S = args.S
    post = posteriors(pop, level=o["level"])
    cash_bp = tbill.daily_from_discount(TBILL_DISCOUNT) / al.BP
    table = [{"id": k, "prior_m": m0, "prior_s": math.sqrt(v0), "m": m, "s": math.sqrt(v),
              "p_gt_cash": al.p_above(m, v, cash_bp), "p_gt_lab_hurdle": al.p_above(m, v, LAB_HURDLE_BP),
              "p_gt_bar": al.p_above(m, v, STAKE_BAR_BP)} for k, (m, v, m0, v0) in post.items()]
    levels = []                     # v4 task 1: the level inputs side by side (posterior after R510, no decay)
    for lv in ("whole", "current"):
        eff, se, win, label = carry_level(pop, lv)
        m, v, m0, v0 = posteriors(pop, level=lv)["CARRY_KHL"]
        mx = carry_mix(pop, lv, MIX_PRIOR_F, MIX_HALF_LIFE)
        levels.append({"level": lv, "label": label, "window": list(win), "is_effect": eff, "is_se": se,
                       "prior_m": m0, "prior_s": math.sqrt(v0), "m": m, "s": math.sqrt(v),
                       "mix_weights": mx["weights"], "mix_m": mx["m"], "mix_s": math.sqrt(mx["v"])})
    seen = carry_daily()
    levels.append({"level": "seen_whole", "label": "R508 daily net 2025-12-08..2026-09-30 (seen rows, reference)",
                   "is_effect": float(seen.mean()), "is_se": float(seen.std(ddof=1) / math.sqrt(len(seen))),
                   "days": int(len(seen))})
    mix_default = carry_mix(pop, o["level"], o["decay_mix"], o["mix_half_life"]) if o["decay_mix"] is not None \
        else None
    done = {k: True for k in checks}
    owner = []
    for stake in sorted(set(STAKES_V2) | set(args.stake or [])):
        for case, ch, gated in (("a", checks, False), ("b", done, True)):
            best = run_alloc_v2(pop, post, ch, rates, stake, gated, S, o)
            owner.append({"stake_eur": stake, "case": case, "gated": gated, **summarize_v2(best, stake)})
    ref = 10000.0
    summ = lambda b: summarize_v2(b, ref)["1.0"]  # noqa: E731
    cal = calendar(pop, post, checks, rates, S, runner=lambda upd: run_alloc_v2(pop, post, checks, rates, ref, False,
                                                                                 S, o, posts=upd), summarize_fn=summ)
    sens = {}
    eu_share = json.loads(EUEU_POSTHOC.read_text())["whole_book_share"]["kraken_onetrading"]["2x"]["share_kept"]
    for label, change in (("v3 default (no decay, whole-window level, v3 tail fit on 297 days)",
                           {"decay_mix": None, "tail_fit": "v3", "level": "whole"}),
                          (SUMMER_ROW, {"tail_fit": "summer"}),
                          ("no decay, v4.1 tail (the v3 level model)", {"decay_mix": None}),
                          ("decay certain: half-life 5.6 months (prior P(no decay) 0)", {"decay_mix": 0.0}),
                          ("decay prior P(no decay) 0.25", {"decay_mix": 0.25}),
                          ("level: current regime (R508 net from 2026-06-02), mixture", {"level": "current"}),
                          ("level: current regime, no decay", {"level": "current", "decay_mix": None}),
                          ("netted tail: v3 fit (297 days, 175 zero-filled)", {"tail_fit": "v3"}),
                          (f"info, not allocatable: EU-EU Kraken + One Trading both C1b, seen income (x{eu_share:.3f})",
                           {"eu": eu_share}),
                          (f"info, not allocatable: EU-EU, half the seen income (x{eu_share / 2:.3f})",
                           {"eu": eu_share / 2}),
                          ("tail: current (legacy Pareto)", {"tail": "current"}), ("no capacity drag", {"capacity": False}),
                          ("no transfer costs", {"transfers": None}), ("bootstrap block 10 d (legacy)", {"block": 10}),
                          ("USD base before tax, T-bill cash", {"eur": False}),
                          ("CARRY_KHL mean decays, half-life 3.9 months (Kraken-long part)",
                           {"decay": DECAY_DAYS, "decay_mix": None}),
                          ("CARRY_KHL mean decays, half-life 6.1 months (R508 two-direction book at 2x)",
                           {"decay": DECAY_BOOK_DAYS, "decay_mix": None}),
                          ("tail: evt (v2 per-side one-direction basket)", {"tail": "evt"}),
                          ("venue inputs: v2 (CEX 4 / 266.7 venue-years, sev 0.25; DEX 4 / 86.8)", {"venue": "v2"}),
                          ("venue inputs: Hyperliquid C4 (ALLOCATOR3, 4 / 86.1 venue-years)", {"venue": "c4"}),
                          ("venue inputs: Hyperliquid C3 pooled with spot AMMs and lenders (1 / 100.9)", {"venue": "c3all"}),
                          ("hazard low (venue Garwood 90% lower bounds)", {"_hazard": "low"}),
                          ("hazard high (venue Garwood 90% upper bounds)", {"_hazard": "high"})):
        if change.get("tail") == o["tail"] or change.get("venue") == o["venue"]:
            continue                                     # the default already
        hz = change.pop("_hazard", "central")
        lv = change.get("level", o["level"])
        p_ = post if lv == o["level"] else posteriors(pop, level=lv)
        sens[label] = summ(run_alloc_v2(pop, p_, checks, rates, ref, False, S, {**o, **change}, hazard=hz))
    # v4 task 3: a 28-day withdrawal freeze at the default's 10k weights and leverage (M1314)
    fz = run_alloc_v2(pop, post, checks, rates, ref, False, S, {**o, "freeze": True})
    base_row = summarize_v2(fz, ref)["1.0"]
    freeze = {"days": FREEZE_DAYS, "band_s": BAND_S, "stake_eur": ref, "R_check_max_abs": fz["freeze"]["R_check_max_abs"],
              "no_freeze": {k: base_row[k] for k in ("weights", "leverage", "eur_yr", "one_in_20_loss_pct",
                                                      "one_in_100_loss_pct", "one_in_100_loss_eur")}}
    for start, (Rf, info) in fz["freeze"]["runs"].items():
        row = summarize_v2({**fz, "R": Rf}, ref)["1.0"]
        freeze[start] = {**info, **{k: row[k] for k in ("eur_yr", "one_in_20_loss_pct", "one_in_100_loss_pct",
                                                        "one_in_100_loss_eur")},
                         "extra_one_in_100_pts": row["one_in_100_loss_pct"] - base_row["one_in_100_loss_pct"],
                         "extra_one_in_100_eur": row["one_in_100_loss_eur"] - base_row["one_in_100_loss_eur"],
                         "eur_yr_lost": base_row["eur_yr"] - row["eur_yr"]}
    # THINHIST (R925) capacity label: 50k at CAPACITY's costs x2, next to the 50k default row
    cap50 = summarize_v2(run_alloc_v2(pop, post, checks, rates, 50000.0, False, S, {**o, "capacity_mult": 2.0}),
                         50000.0)["1.0"]
    stop = None
    if args.ledger:
        led = pd.read_csv(outside_repo(args.ledger))
        stop = al.stop_rule(led["pnl"].to_numpy(float), float(args.ledger_stake or STAKES[0]),
                            hurdle_bp=rates["eur_cash"]["livret_a_pct"] / 100 / al.DAYS / al.BP)
    net = netted_accounts(fit=o["tail_fit"]) if o["tail"] == "netted" else None
    hooks = {"tail": o["tail"], "tail_basket": tail_hook("evt" if o["tail"] == "netted" else o["tail"])
             if o["tail"] != "current" else None,
             "netted_accounts": {k: v for k, v in net.items() if k not in ("x", "f_kraken", "f_hl", "net_share")}
             if net else None,
             "venue_inputs": {"mode": o["venue"], **{k: {"events": v[0][0], "venue_years": v[0][1], "severities": v[1],
                                                         "garwood90": v[2]} for k, v in venue_inputs(o["venue"]).items()}},
             "capacity": capacity_table() if o["capacity"] else None, "r510_netted_bp_day": R510_NETTED,
             "transfers": o["transfers"], "eur_after_tax": o["eur"], "pfu": FLAT_TAX, "usd_share": o["usd_share"],
             "ladder": ladder_spec(rates, o["lep"]), "bootstrap_block_days": o["block"], "radar": o["radar"],
             "radar_caps": o["radar_caps"], "level": o["level"], "tail_fit": o["tail_fit"],
             "decay_mix_prior_no_decay": o["decay_mix"], "mix_half_life_days": o["mix_half_life"]}
    if net:
        hooks["netted_accounts"].pop("rows", None)
        # v4.1: the fit behind the stress row 'summer 2026 regime' (M1315 on SIZING's 122 priced days)
        hooks["netted_accounts_summer"] = {k: v for k, v in netted_accounts(fit="summer").items()
                                           if k not in ("x", "f_kraken", "f_hl", "net_share", "rows")}
    today = dt.date.today().isoformat()
    js = {"schema": "allocator/3", "model": "v4", "generated_utc": dt.datetime.now(dt.timezone.utc).strftime(
          "%Y-%m-%dT%H:%M:%SZ"), "seed": SEED, "S": S, "hooks": hooks, "owner_checks": checks,
          "r510_go_real": r510_gate(), "posterior": table, "owner_table": owner, "calendar_stake_eur": ref,
          "calendar": cal, "sensitivity_10k_paper": sens, "stop_rule": stop,
          "v4": {"ref_date": REF_DATE.isoformat(), "level_inputs": levels,
                 "decay_mixture": {"prior_no_decay": o["decay_mix"], "half_life_days": o["mix_half_life"],
                                   "weights": mix_default["weights"], "m": mix_default["m"],
                                   "s": math.sqrt(mix_default["v"]),
                                   "components": [{k: c[k] for k in ("m", "v", "log_ml", "prior_m", "prior_v",
                                                                     "factor", "half_life_days")}
                                                  for c in mix_default["components"]]} if mix_default else None,
                 "transfer_freeze": freeze, "eu_seen_share": eu_share,
                 "capacity_50k_costs_x2": {k: cap50[k] for k in ("weights", "leverage", "eur_yr", "over_ladder_eur_yr",
                                                                 "one_in_100_loss_pct", "p_beat_ladder",
                                                                 "carry_m_at_1x_bp_day")}}}
    out = Path(args.out_dir) if args.out_dir else OUT
    out.mkdir(parents=True, exist_ok=True)
    (out / "allocation.json").write_text(json.dumps(js, indent=1, default=float) + "\n")
    (out / f"{today}.md").write_text(report_v2(js, today))
    print(f"wrote {out}/{today}.md and allocation.json")


def fmt_w2(w, lev):
    parts = [f"{k.replace('VAULT_', '').replace('_CLAMP', '')} {100 * v:.0f}%" +
             (f" @{lev[k]:g}x" if k in ("CARRY_KHL", "ORDERLY_CLAMP") else "") for k, v in w.items() if v > 0.0005]
    return ", ".join(parts) or "cash 100%"


def report_v2(js, today):
    P = {r["id"]: r for r in js["posterior"]}
    c = P["CARRY_KHL"]
    rows = {(r["stake_eur"], r["case"]): r for r in js["owner_table"]}
    a10, b10 = rows[(10000.0, "a")]["1.0"], rows[(10000.0, "b")]["1.0"]
    h = js["hooks"]
    v4x = js.get("v4")
    L = [f"# Allocateur bayésien {js.get('model', 'v3' if js['schema'] == 'allocator/3' else 'v2')}, sortie du "
         f"{today} (information, pas des ordres)", "",
         "## Résumé pour le propriétaire",
         f"- **Argent réel aujourd'hui : 100 % cash** (Livret A puis LDDS). Contrôles propriétaire faits : "
         f"{sum(js['owner_checks'].values())}/{len(js['owner_checks'])}.",
         f"- Tout est compté **en euros, après la flat tax de 31,4 %**, contre l'échelle Livret A / LDDS / fonds "
         f"monétaire. Le carry Kraken + Hyperliquid vaut a posteriori {c['m']:.2f} ± {c['s']:.2f} pb/jour avant coûts de "
         "taille et de virements.",
         f"- **Sur 10 000 € (papier, contrôles d'aujourd'hui) :** {fmt_w2(a10['weights'], a10['leverage'])} ; "
         f"{a10['eur_yr']:.0f} €/an après impôt contre {a10['ladder_eur_yr']:.0f} € pour l'échelle seule "
         f"({a10['over_ladder_eur_yr']:+.0f} €), perte 1 année sur 20 {a10['one_in_20_loss_pct']:.1f} %, "
         f"P(battre l'échelle) {100 * a10['p_beat_ladder']:.0f} %.",
         f"- **Si tous les contrôles passent (10 000 €, seul CARRY_KHL autorisé) :** "
         f"{fmt_w2(b10['weights'], b10['leverage'])} ; {b10['over_ladder_eur_yr']:+.0f} €/an sur l'échelle.",
         (f"- Les virements entre comptes coûtent par défaut {h['transfers']['usd_per_week']} $ par semaine "
          "(frais de retrait publics) : à 2 000 € c'est l'essentiel du gain. Le tableau de REBALANCE remplacera ce défaut."
          if "usd_per_week" in h["transfers"] else
          "- Les virements entre comptes suivent le tableau de REBALANCE (`research/allocator/transfer_costs.json`, "
          "règle de bande vérifiée chaque jour) ; à 2 000 € ils coûtent "
          + ", ".join(f"{r['bp_day']:.2f} pb/jour à {r['leverage']:g}x"
                      for r in sorted(h["transfers"].get("rows", []), key=lambda r: r["leverage"])
                      if r.get("stake_eur") == 2000)
          + ".")]
    if v4x:
        dm, fz = v4x["decay_mixture"], v4x["transfer_freeze"]
        if dm:
            L.append(f"- **v4 : le niveau du carry suit un mélange** « pas de déclin » / « demi-vie "
                     f"{dm['half_life_days'] / MONTH:.1f} mois », à poids {100 * dm['weights'][0]:.0f} % / "
                     f"{100 * dm['weights'][1]:.0f} % après la lecture R510 (a priori 50/50) : "
                     f"{dm['m']:.2f} ± {dm['s']:.2f} pb/jour sur l'année qui vient.")
        L.append("- La moitié qui paie (97 % du gain de R508, pièces sous 100 k$ par jour) n'a **aucune preuve hors de "
                 "2026** : THINHIST (R925) n'a pas pu reconstruire son funding ; sa seule preuve hors échantillon est "
                 "le livre papier R510 (30 jours).")
        b = fz["band"]
        L.append(f"- **Gel des retraits de {fz['days']} jours** (comme Binance fin 2026), à 10 000 € : perte 1 année "
                 f"sur 100 {fz['no_freeze']['one_in_100_loss_pct']:.1f} % -> {b['one_in_100_loss_pct']:.1f} % "
                 f"({b['extra_one_in_100_eur']:+.0f} €) ; liquidation du compte Hyperliquid si Kraken gèle "
                 f"{100 * b['p_liq_hl_account']:.1f} %, du compte Kraken si Hyperliquid gèle "
                 f"{100 * b['p_liq_kraken_account']:.1f} %.")
        st, na_ = js["sensitivity_10k_paper"].get(SUMMER_ROW), h.get("netted_accounts")
        if st and na_:
            L.append(f"- **v4.1 : la queue de risque du carry** vient des {na_['days']} jours avec de vrais prix "
                     f"({na_['window'][0]}..{na_['window'][1]}, SIZING2 R928). Scénario de stress « été 2026 » (la "
                     f"queue des 122 jours de juin à septembre, celle de v4) : {fmt_w2(st['weights'], st['leverage'])}, "
                     f"{st['over_ladder_eur_yr']:+.0f} €/an sur l'échelle, perte 1 année sur 100 "
                     f"{st['one_in_100_loss_pct']:.1f} %.")
    L += ["", "## Owner table (EUR after the 31.4%% PFU; paper; S %d, seed %d)" % (js["S"], js["seed"]),
         "(a) today's owner checks, ungated paper; (b) all owner checks pass, gated (only go_real passes may hold).",
         "| Stake | Case | Weights | €/yr after tax | Ladder alone | Over ladder | 1-in-20 loss | 1-in-100 loss | P(beat ladder) | Half Kelly over ladder |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for (stake, case), r in sorted(rows.items()):
        f1, f2 = r["1.0"], r["0.5"]
        L.append(f"| {stake / 1000:g}k | {case} | {fmt_w2(f1['weights'], f1['leverage'])} | {f1['eur_yr']:.0f} | "
                 f"{f1['ladder_eur_yr']:.0f} | {f1['over_ladder_eur_yr']:+.0f} | {f1['one_in_20_loss_pct']:.1f}% "
                 f"({f1['one_in_20_loss_eur']:.0f} €) | {f1.get('one_in_100_loss_pct', float('nan')):.1f}% "
                 f"({f1.get('one_in_100_loss_eur', float('nan')):.0f} €) | {100 * f1['p_beat_ladder']:.0f}% | "
                 f"{f2['over_ladder_eur_yr']:+.0f} |")
    L += ["", "## Decision calendar (paper allocation on 10k after each outcome, case a)",
          "| Date | Read | Outcome | P | Posterior m ± s | Allocation after | Over ladder €/yr |", "|---|---|---|---|---|---|---|",
          "| 2027-01-08 | R754 first event (macro monitor) | any | 1 | - | no change: R754 has no row here | - |"]
    for r in js["calendar"]:
        v = r["v2"]
        L.append(f"| {r['date']} | {r['read']} | {r['outcome']} | {r['prob']:.2f} | {r['posterior_m']:.2f} ± "
                 f"{r['posterior_s']:.2f} | {fmt_w2(v['weights'], v['leverage'])} | {v['over_ladder_eur_yr']:+.0f} |")
    L += ["", "## Sensitivity (10k, case a): one hook off at a time",
          "| Case | Weights | Over ladder €/yr | 1-in-20 loss | 1-in-100 loss | P(beat ladder) |",
          "|---|---|---|---|---|---|"]
    for k, s in js["sensitivity_10k_paper"].items():
        L.append(f"| {k} | {fmt_w2(s['weights'], s['leverage'])} | {s['over_ladder_eur_yr']:+.0f} | "
                 f"{s['one_in_20_loss_pct']:.1f}% | {s.get('one_in_100_loss_pct', float('nan')):.1f}% | "
                 f"{100 * s['p_beat_ladder']:.0f}% |")
    if v4x:
        lv = {x["level"]: x for x in v4x["level_inputs"]}
        L += ["", "Level inputs (CARRY_KHL, bp/day of two-leg capital at 1x; posterior after R510): " + "; ".join(
            f"{lv[k]['label']}: IS {lv[k]['is_effect']:.2f} ± {lv[k]['is_se']:.2f}, no decay {lv[k]['m']:.2f} ± "
            f"{lv[k]['s']:.2f}, mixture {lv[k]['mix_m']:.2f} ± {lv[k]['mix_s']:.2f} (weights "
            f"{lv[k]['mix_weights'][0]:.2f}/{lv[k]['mix_weights'][1]:.2f})" for k in ("whole", "current"))
            + f"; reference, seen daily rows to 2026-09-30: {lv['seen_whole']['is_effect']:.2f} ± "
            f"{lv['seen_whole']['is_se']:.2f} ({lv['seen_whole']['days']} days)."]
        fz = v4x["transfer_freeze"]
        b, c_ = fz["band"], fz["centre"]
        L.append(f"Transfer freeze (M1314, {fz['days']} days, no transfer, at {fmt_w2(fz['no_freeze']['weights'], fz['no_freeze']['leverage'])}): "
                 f"start at REBALANCE's band edge (s {fz['band_s']}; distances Kraken {100 * b['d_start']['kraken']:.1f}% / "
                 f"HL {100 * b['d_start']['hl']:.1f}%): P(liq) Kraken account {100 * b['p_liq_kraken_account']:.2f}%, "
                 f"HL account {100 * b['p_liq_hl_account']:.2f}%, 1-in-100 loss {fz['no_freeze']['one_in_100_loss_pct']:.2f}% "
                 f"-> {b['one_in_100_loss_pct']:.2f}% ({b['extra_one_in_100_pts']:+.2f} pts, {b['extra_one_in_100_eur']:+.0f} EUR); "
                 f"centre start: P(liq) {100 * c_['p_liq_kraken_account']:.2f}% / {100 * c_['p_liq_hl_account']:.2f}%, "
                 f"1-in-100 {c_['extra_one_in_100_pts']:+.2f} pts.")
        cp = v4x["capacity_50k_costs_x2"]
        a50 = rows[(50000.0, "a")]["1.0"]
        L.append(f"Capacity at 50k (THINHIST R925: a leg is 2.4% of a thin coin's daily volume): CAPACITY costs x2 "
                 f"{fmt_w2(cp['weights'], cp['leverage'])}, {cp['over_ladder_eur_yr']:+.0f} EUR/yr over the ladder "
                 f"(default {a50['over_ladder_eur_yr']:+.0f}), 1-in-100 {cp['one_in_100_loss_pct']:.1f}%.")
    tb = h["tail_basket"] or {}
    na = h.get("netted_accounts")
    if na:
        pl = na["p_liq_per_year"]
        L += ["", "CARRY_KHL tail (M1103, netted accounts from %s, %s..%s, %d days): daily adverse excursion p99 "
              "Kraken %.1f%% / Hyperliquid %.1f%%; model liquidations a year at 1 / 1.5 / 2 / 3x: Kraken %s, "
              "Hyperliquid %s; crash years apply the %.1f%% wick to a sampled day's net exposure. Venue inputs: %s "
              "(Kraken %g events / %.1f venue-years, Hyperliquid %g / %.1f)." % (
                  na["source"], na["window"][0], na["window"][1], na["days"], 100 * na["x99"]["kraken"],
                  100 * na["x99"]["hl"], " / ".join(f"{pl[k]['kraken']:.2g}" for k in ("1.0", "1.5", "2.0", "3.0")),
                  " / ".join(f"{pl[k]['hl']:.2g}" for k in ("1.0", "1.5", "2.0", "3.0")), 100 * CRASH_WICK,
                  h["venue_inputs"]["mode"], h["venue_inputs"]["kraken"]["events"],
                  h["venue_inputs"]["kraken"]["venue_years"], h["venue_inputs"]["hyperliquid"]["events"],
                  h["venue_inputs"]["hyperliquid"]["venue_years"])]
        su = h.get("netted_accounts_summer")
        if su and h.get("tail_fit") != "summer":
            ps = su["p_liq_per_year"]
            L[-1] += (" Stress row 'summer 2026 regime' (%s, %s..%s, %d days, pooled xi %.2f): Kraken %s, "
                      "Hyperliquid %s." % (su["source"], su["window"][0], su["window"][1], su["days"],
                                           su["fit"]["pooled_gpd"]["xi"],
                                           " / ".join(f"{ps[k]['kraken']:.2g}" for k in ("1.0", "1.5", "2.0", "3.0")),
                                           " / ".join(f"{ps[k]['hl']:.2g}" for k in ("1.0", "1.5", "2.0", "3.0"))))
    L += ["", "Hooks: TAILEVT tail '%s' (alpha down %.2f / up %.2f, x0 down %.3f / up %.3f), CAPACITY drag at the "
          "carry's own capital, transfer costs (%s), EURBASE EUR after tax with the French ladder (CARRY_KHL USD share "
          "%.2f, h = 0), EDGESURVIVAL bootstrap block %d d, ANNOUNCE radar caps %s. `run --legacy` reproduces the v1 "
          "output. Review: docs/reviews/allocator_v2_20261223.md." % (
              h["tail"], tb.get("alpha_down", tb.get("alpha", float("nan"))),
              tb.get("alpha_up", tb.get("alpha", float("nan"))), tb.get("down", float("nan")), tb.get("up", float("nan")),
              (h["transfers"] or {}).get("source", "off"), h["usd_share"]["CARRY_KHL"], h["bootstrap_block_days"],
              h["radar_caps"] or "none")]
    if js["stop_rule"]:
        L.append(f"- Owner ledger: **{js['stop_rule']['decision']}** (e-value {js['stop_rule']['e_value']:.3g}).")
    L.append("")
    return "\n".join(L)


# ---- rates (network) -----------------------------------------------------------------------------------------------

def rates(_args):
    from lab import markets
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    df = markets.fetch("EURUSD=X", start="2015-01-01", refresh=True)
    local = df.index.tz_convert(df.attrs.get("tz") or "Europe/London").date
    s = df["close"].copy()
    s.index = pd.to_datetime(local)
    hist = s[s.index < "2026-10-01"]
    r = np.log(hist).diff().dropna()
    r = r[r.index >= "2021-01-01"]
    estr_url = "https://data-api.ecb.europa.eu/service/data/EST/B.EU000A2X2A25.WT?lastNObservations=5&format=csvdata"
    req = urllib.request.Request(estr_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as f:
        rows = list(csv.DictReader(f.read().decode().splitlines()))
    estr = rows[-1]
    la_url = "https://www.service-public.gouv.fr/particuliers/vosdroits/F2365"
    req = urllib.request.Request(la_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as f:
        page = f.read()
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page.decode("utf-8", "ignore"))))
    quote = re.search(r"Le taux d.int[ée]r[êe]t annuel du livret A est de ([0-9],[0-9]+) ?%", text)
    checked = re.search(r"V[ée]rifi[ée] le ([0-9]{2} \w+ [0-9]{4})", text)
    period = re.search(r"pour la p[ée]riode du (.{5,30}?20[0-9]{2} au .{5,30}?20[0-9]{2})", text)
    out = {"fetched_utc": now,
           "eurusd": {"source": "Yahoo EURUSD=X via lab.markets.fetch", "window": "2021-01-01..2026-09-30 (bar dates, "
                      "exchange time zone)", "n_returns": int(len(r)), "daily_sd": float(r.std()),
                      "days_per_year": 260, "annual_sd": float(r.std() * math.sqrt(260)),
                      "last_close": float(s.iloc[-1]), "last_date": str(s.index[-1].date())},
           "eur_cash": {"livret_a_pct": float(quote.group(1).replace(",", ".")), "livret_a_source": la_url,
                        "livret_a_checked": checked.group(1) if checked else None,
                        "livret_a_period": period.group(1) if period else None,
                        "livret_a_page_sha256": hashlib.sha256(page).hexdigest(),
                        "estr_pct": float(estr["OBS_VALUE"]), "estr_date": estr["TIME_PERIOD"], "estr_source": estr_url,
                        "estr_after_flat_tax_pct": float(estr["OBS_VALUE"]) * (1 - FLAT_TAX), "flat_tax": FLAT_TAX}}
    RATES.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


def run_barbell(args):
    """M934, the owner's barbell (SIZING, experiments/x_sizing_v1 R874): core = the EUR ladder after tax, sleeve =
    CARRY_KHL alone at --barbell-leverage in the v2 scenarios (EUR after tax, the same hooks as run), sized by
    lab.allocator.barbell_weight so that its 99% one-year loss is at most the core's yearly interest. The carry mean
    is evaluated at the sleeve's own capital (fixed point, at most 6 passes). Paper only. Writes barbell.json."""
    o = v2_options(args)
    pop = load_population()
    rates = json.loads(RATES.read_text())
    checks = load_checks(args.owner_checks)
    post = posteriors(pop, level=o["level"])
    mix = carry_mix(pop, o["level"], o["decay_mix"], o["mix_half_life"]) if o.get("decay_mix") is not None else None
    u_mix = np.random.default_rng(SEED + 4).random(args.S)     # the same model draws as run_alloc_v2
    L = float(args.barbell_leverage)
    ladder = ladder_spec(rates, o["lep"])
    core = lambda a: al.ladder_interest(a, ladder)  # noqa: E731
    table = capacity_table() if o["capacity"] else None
    tc = al.transfer_cost_fn(o["transfers"], rates["eurusd"]["last_close"]) if o["transfers"] else None
    rows = []
    for stake in sorted(set(STAKES_V2) | set(args.stake or [])):
        books, shocks, crash, basket, *_ = build_v2(pop, post, checks, rates, stake, o)
        fx_sd = rates["eurusd"]["daily_sd"] * math.sqrt(rates["eurusd"]["days_per_year"])
        base = al.scenario_base(books, shocks, crash, basket, S=args.S, seed=SEED, fx_sd_annual=fx_sd)
        carry = books[0]
        w, passes = 0.10, 0
        for passes in range(1, 7):
            m, vv = carry.m, carry.v
            if mix is not None:
                m, vv = v4.mixture_draw(base["z"][carry.id], u_mix, mix["components"], mix["weights"]), 0.0
            if table:
                m = al.size_adjusted_mean(m, R510_NETTED, al.grid_cost(table, max(w, 0.01) * stake, L), L)
            if tc:
                m = m - tc(max(w, 0.01) * stake, L) / L
            r = al.book_returns(carry, base, L, m, vv)
            R = al.eur_after_tax(r[:, None], base["fx"], [o["usd_share"]["CARRY_KHL"]], FLAT_TAX)[:, 0] if o["eur"] \
                else r
            q99 = float(np.quantile(-R, 0.99))
            new = al.barbell_weight(q99, stake, core)
            done = abs(new - w) < 0.002
            w = new
            if done:
                break
        rows.append({"stake_eur": stake, "leverage": L, "q99_sleeve": q99, "q95_sleeve": float(np.quantile(-R, 0.95)),
                     "carry_m_at_1x_bp_day": float(np.mean(m)), "passes": passes,
                     **al.barbell_stats(R, w, stake, core)})
    js = {"schema": "barbell/1", "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
          "seed": SEED, "S": args.S, "sleeve": "CARRY_KHL", "leverage": L, "ladder": ladder, "rule":
          "w x stake x q99(sleeve, 1 y) <= after-tax interest of the core (1 - w) x stake", "rows": rows,
          "source": "experiments/x_sizing_v1 (R874); lab.allocator.barbell_weight / barbell_stats"}
    out = Path(args.out_dir) if args.out_dir else OUT
    out.mkdir(parents=True, exist_ok=True)
    (out / "barbell.json").write_text(json.dumps(js, indent=1, default=float) + "\n")
    for x in rows:
        print(f"{x['stake_eur']:>8,.0f} EUR  sleeve {100 * x['w']:5.1f}% @{L:g}x  q99 {100 * x['q99_sleeve']:5.1f}%  "
              f"EUR/yr {x['eur_yr']:8.1f} (ladder {x['ladder_alone_eur']:7.1f}, +{x['over_ladder_eur_yr']:6.1f})  "
              f"P(loss) {100 * x['p_loss_1y']:4.1f}%  1-in-20 {x['one_in_20_loss_eur']:7.1f}  "
              f"1-in-100 {x['one_in_100_loss_eur']:7.1f}  P(beat) {100 * x['p_beat_ladder']:4.1f}%")
    print(f"wrote {out}/barbell.json")
    return js


def run_cmd(args):
    global OUT
    if getattr(args, "barbell", False):
        return run_barbell(args)
    if args.legacy:
        if args.out_dir:
            OUT = Path(args.out_dir)
            OUT.mkdir(parents=True, exist_ok=True)
        return run(args)
    return run_v2(args)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--stake", type=float, nargs="*", help="stake(s) in EUR; 2k, 10k, 25k and 50k are always reported "
                   "(2k and 50k with --legacy)")
    r.add_argument("--owner-checks", help="JSON of owner checks (research/allocator/owner_checks.example.json)")
    r.add_argument("--ledger", help="owner's daily P&L CSV (columns date,pnl in EUR), outside the repository")
    r.add_argument("--ledger-stake", type=float, help="the real stake behind the ledger, EUR (default 2000)")
    r.add_argument("--S", type=int, default=20_000)
    r.add_argument("--out-dir", help="output folder (default research/allocator)")
    r.add_argument("--legacy", action="store_true", help="the v1 allocator of 2026-12-22, no hook (USD, T-bill cash)")
    r.add_argument("--tail", choices=("netted", "evt", "evt1", "current"), default="netted",
                   help="CARRY_KHL tail: netted = M1103's two mixed accounts, each with SIZING's conditional EVT and "
                   "its own liquidation distance (default, v3); evt = the v2 per-side one-direction basket; evt1 = "
                   "TAILEVT's one-index hook; current = the v1 Pareto")
    r.add_argument("--venue-inputs", choices=("review", "c4", "c3all", "v2"), default="review",
                   help="venue-failure hazards: review = docs/reviews/venue_hazard_20261223.md classes (default, v3); "
                   "v2 = the old CEX/DEX values")
    r.add_argument("--no-capacity", action="store_true", help="CAPACITY hook off (size-free carry mean)")
    r.add_argument("--transfer-costs", help="transfer-cost table (default research/allocator/transfer_costs.json "
                   "when present, else 2 USD a week)")
    r.add_argument("--no-transfer-costs", action="store_true", help="transfer costs off")
    r.add_argument("--usd-base", action="store_true", help="EURBASE hook off: USD before tax, T-bill cash")
    r.add_argument("--lep", action="store_true", help="the owner is LEP-eligible (2.5%% tax-free to 10,000 EUR)")
    r.add_argument("--block", type=int, help="bootstrap block of CARRY_KHL in days (default: its episode life)")
    r.add_argument("--no-radar", action="store_true", help="ANNOUNCE hook off (no radar caps)")
    r.add_argument("--level", choices=("whole", "current"), default="whole",
                   help="CARRY_KHL level input: whole = R508's published window (default); current = R508's daily "
                   "net from 2026-06-02 to 2026-09-30 (v4)")
    r.add_argument("--tail-fit", choices=("priced", "summer", "v3"), default="priced",
                   help="netted tail fit. priced (v4.1 default) = one pooled GPD on the priced days (M1315) of SIZING2's "
                   "experiments/x_sizing_v2/results/accounts_daily.csv, 297 days 2025-12-08..2026-09-30. Why the "
                   "switch (2026-12-23 evening): v4 fitted the same model on SIZING's file, whose first 175 days have no "
                   "price (R = X = 0); SIZING2 (R928) rebuilt all 297 days with real prices, and its 297-day fit is "
                   "about 40 times lighter at 2x than the 122 summer days. summer = v4's fit, the 122 priced days "
                   "2026-06-01..09-30 of experiments/x_sizing_v1 (the stress row 'summer 2026 regime'). v3 = every row "
                   "of x_sizing_v1's file, 175 of them zero-filled (allocator v3)")
    r.add_argument("--no-decay-mix", action="store_true",
                   help="v3's level model (no decay) instead of the v4 default BMA of no decay / half-life 5.6 "
                   "months (M1313)")
    r.add_argument("--barbell", action="store_true", help="M934 barbell only: ladder core + CARRY_KHL sleeve sized so "
                   "its 99%% one-year loss <= the core's yearly interest (writes barbell.json; run's outputs untouched)")
    r.add_argument("--barbell-leverage", type=float, default=1.5,
                   help="sleeve leverage (default 1.5 = T3's half Kelly at the 3x venue cap, x_sizing_v1)")
    r.set_defaults(fn=run_cmd)
    sub.add_parser("rates").set_defaults(fn=rates)
    sub.add_parser("tails").set_defaults(fn=tails)
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
