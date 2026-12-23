#!/usr/bin/env python3
"""R576 rulebook_v1: for each decision of somebody who holds a strategy, does the best published rule beat "never change
anything"? 212 published stock strategies (Open Source Asset Pricing, October 2026 release), months after publication.

Six decisions: how big (volatility), hold or not (own past), stop after a loss, retire for good, share the money, which
backtest to trust. In each one the rule with the largest gain in the first window (live months to 2012-12) is read once
in the second (2013-01 to 2025-12). Everything a rule uses at month t was known at the end of month t - 1.

usage: python scripts/run_rulebook.py run  --data DIR --regions DIR --out DIR     the frozen test (needs PREREG.sha256)
       python scripts/run_rulebook.py power --data DIR              standard errors on months BEFORE publication only
       python scripts/run_rulebook.py worlds                        made-up worlds with a known answer
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PREREG = ROOT / "experiments" / "rulebook_v1" / "PREREG.md"

VERSIONS = {"no_micro": "PredictorAltPorts_LiqScreen_ME_gt_NYSE20pct.parquet", "original": "PredictorLSretWide.parquet",
            "value_weighted": "PredictorAltPorts_LiqScreen_VWforce.parquet"}
FIRST, SECOND = (0, 2013 * 12), (2013 * 12, 2026 * 12)     # windows [first month, end), as year * 12 + month - 1
BESIDE = {"2013_2019": (2013 * 12, 2020 * 12), "2020_2025": (2020 * 12, 2026 * 12)}
COST = 0.002                      # charge per unit of long-short exposure changed (10 bp on each leg)
CAP = 2.0                         # no rule holds more than twice the static size
MIN_IN, MIN_LIVE = 60, 36         # months in sample; live months in a window
REPS, BLOCK, SEED = 2000, 12, 20261222
SMALL = 0.05                      # a gain of yearly Sharpe too small to be worth a rule
Y = math.sqrt(12)


# ---- data ----------------------------------------------------------------------------------------------------------
def check_inputs(prereg, folders):
    """Every file named in inputs.json is the one that was hashed before the freeze."""
    for name, digest in json.loads((Path(prereg).parent / "inputs.json").read_text())["sha256"].items():
        kind, file = name.split("/", 1)
        if hashlib.sha256((Path(folders[kind]) / file).read_bytes()).hexdigest() != digest:
            raise ValueError(f"{name} is not the file that was frozen")


def month_number(dates):
    d = pd.to_datetime(pd.Series(dates))
    return (d.dt.year * 12 + d.dt.month - 1).to_numpy()


def load(folder, version="no_micro"):
    """[strategy dict]: name, pub, m (month numbers), r (monthly returns, decimal), and the data category."""
    folder = Path(folder)
    doc = pd.read_csv(folder / "SignalDoc.csv")
    doc = doc[doc["Cat.Signal"] == "Predictor"].set_index("Acronym")
    raw = pd.read_parquet(folder / VERSIONS[version])
    if version == "original":
        wide = raw.set_index(month_number(raw["date"])).drop(columns="date")
    else:
        raw = raw[raw["port"] == "LS"]
        wide = raw.assign(m=month_number(raw["date"])).pivot(index="m", columns="signalname", values="ret")
    out = []
    for name in sorted(wide.columns):
        s = wide[name].dropna()
        s = s[s.index >= int(doc.loc[name, "SampleStartYear"]) * 12]
        if len(s):
            out.append(dict(name=name, pub=int(doc.loc[name, "Year"]), end=int(doc.loc[name, "SampleEndYear"]),
                            cat=str(doc.loc[name, "Cat.Data"]), m=s.index.to_numpy(), r=s.to_numpy() / 100))
    return out


REGIONS = ("Europe", "Japan", "Asia_Pacific_ex_Japan", "Emerging")


def load_regions(folder, last=202609):
    """The same five factors (size, value, profit, investment, momentum) in four regions, Kenneth French's library; every
    one is called published at the end of 1999."""
    out = []
    for region in REGIONS:
        for file in ("5_Factors", "MOM_Factor"):
            head, rows = None, []
            for line in (Path(folder) / f"{region}_{file}.csv").read_text(errors="ignore").splitlines():
                cells = [c.strip() for c in line.split(",")]
                if head is None and len(cells) > 1 and cells[0] == "":
                    head = cells
                elif len(cells[0]) == 6 and cells[0].isdigit() and int(cells[0]) <= last:
                    rows.append([float(c) for c in cells])
            a = np.array(rows)
            for k, name in enumerate(head):
                if name in ("SMB", "HML", "RMW", "CMA", "WML"):
                    ok = a[:, k] > -99
                    out.append(dict(name=f"{region} {name}", pub=1999, end=1999, cat="Regions", r=a[ok, k] / 100,
                                    m=((a[ok, 0] // 100) * 12 + a[ok, 0] % 100 - 1).astype(int)))
    return out


def prepare(raw):
    """Add what is known when a strategy goes live (January after publication); drop short or losing records."""
    out = []
    for s in raw:
        ins = s["m"] < (s["end"] + 1) * 12
        n1, n0 = int(ins.sum()), int((s["m"] < (s["pub"] + 1) * 12).sum())
        if n1 < MIN_IN:
            continue
        x = s["r"][:n1]
        mu, sd = x.mean(), x.std(ddof=1)
        if mu <= 0 or sd <= 0 or n0 >= len(s["r"]):
            continue
        out.append(dict(s, n1=n1, n0=n0, mu=mu, sd=sd, t=mu / sd * math.sqrt(n1)))
    return out


# ---- windows of the past ------------------------------------------------------------------------------------------
def past_sum(r, j):
    """Sum of the j months before t, for t = 0..len(r) - 1 (nan when there are fewer than j)."""
    c = np.concatenate([[0.0], np.cumsum(r)])
    out = np.full(len(r), np.nan)
    t = np.arange(j, len(r))
    out[t] = c[t] - c[t - j]
    return out


def past_sd(r, j):
    a, b = past_sum(r, j), past_sum(r * r, j)
    return np.sqrt(np.maximum(b - a * a / j, 0) / (j - 1))


def keep(w):
    """No record yet: stay at the static size."""
    return np.where(np.isfinite(w), w, 1.0)


# ---- decision 1: how big ------------------------------------------------------------------------------------------
def by_vol(j, p):
    def f(s):
        sd = past_sd(s["r"], j)
        ref = np.nanmedian(sd[:s["n1"]])
        with np.errstate(divide="ignore", invalid="ignore"):
            return keep(np.minimum((ref / sd) ** p, CAP))
    return f


# ---- decision 2: hold or not, from its own past -------------------------------------------------------------------
def on_past(j):
    return lambda s: keep(np.where(np.isnan(past_sum(s["r"], j)), np.nan, (past_sum(s["r"], j) > 0) * 1.0))


def sign_past(j):
    return lambda s: keep(np.sign(past_sum(s["r"], j)))


def gupta_kelly(j):
    """Gupta and Kelly 2019: min(max(sum of j months / yearly volatility, -2), 2); volatility of 36 months for j under 12,
    of 120 months otherwise (36 while there are fewer)."""
    def f(s):
        sd = past_sd(s["r"], 36)
        if j >= 12:
            sd = np.where(np.isnan(past_sd(s["r"], 120)), sd, past_sd(s["r"], 120))
        return keep(np.clip(past_sum(s["r"], j) / (sd * Y), -CAP, CAP))
    return f


def speed(s):
    """Goulding, Harvey and Mazzoleni 2024 (equations 8 to 10), signs of 12 and 2 months. Both up: +1. Both down: -1.
    They disagree: mean / mean square of the past months in that same state, over the same ratio C of the months where
    they agree, between -1 and 1. Averages over all months before (60 at least, and C above zero, else 0)."""
    r, a, b = s["r"], past_sum(s["r"], 12), past_sum(s["r"], 2)
    state = np.where(np.isnan(a), -1, 2 * (a > 0) + (b > 0))          # 3 up, 0 down, 2 correction, 1 rebound
    w = np.ones(len(r))
    n, x, q = np.zeros(4), np.zeros(4), np.zeros(4)
    for t in range(len(r)):
        k = state[t]
        if k < 0:
            continue
        if k in (0, 3):
            w[t] = 1.0 if k == 3 else -1.0
        else:
            c = (x[3] - x[0]) / (q[3] + q[0]) if n[3] + n[0] else 0.0
            w[t] = np.clip(x[k] / q[k] / c, -1, 1) if n.sum() >= 60 and n[k] and c > 0 else 0.0
        n[k], x[k], q[k] = n[k] + 1, x[k] + r[t], q[k] + r[t] ** 2
    return w


def forget(half):
    """Mean with a half-life, started at the in-sample mean, over the in-sample mean; between 0 and 2."""
    def f(s):
        a = 1 - 0.5 ** (1 / half)
        w, b = np.ones(len(s["r"])), s["mu"]
        for t in range(s["n1"], len(w)):
            w[t] = b / s["mu"]
            b += a * (s["r"][t] - b)
        return np.clip(w, 0, CAP)
    return f


# ---- decision 3: stop after a loss --------------------------------------------------------------------------------
def stop_sum(s):
    """Out when the last 12 months lost more than one yearly volatility; back when the last 3 months gained."""
    a, b, w, out = past_sum(s["r"], 12), past_sum(s["r"], 3), np.ones(len(s["r"])), False
    for t in range(s["n0"], len(w)):
        out = not b[t] > 0 if out else a[t] < -s["sd"] * Y
        w[t] = 0.0 if out else 1.0
    return w


def stop_fall(s):
    """Out for 6 months when the fall from the top since the last entry passes 1.5 yearly volatilities."""
    w, e, top, wait = np.ones(len(s["r"])), 0.0, 0.0, 0
    for t in range(s["n0"], len(w)):
        if wait:
            w[t], wait = 0.0, wait - 1
            if not wait:
                e = top = 0.0
            continue
        if top - e > 1.5 * s["sd"] * Y:
            w[t], wait = 0.0, 5
            continue
        e += s["r"][t]
        top = max(top, e)
    return w


def grossman_zhou(s):
    """Size = 1 - (fall from the top) / (3 yearly volatilities), never below zero; the fall of the unscaled strategy."""
    w, e, top = np.ones(len(s["r"])), 0.0, 0.0
    for t in range(s["n0"], len(w)):
        w[t] = max(0.0, 1 - (top - e) / (3 * s["sd"] * Y))
        e += s["r"][t]
        top = max(top, e)
    return w


def stop_month(s):
    """Out for one month after a month worse than two monthly volatilities (last 36 months, that month left out)."""
    sd, w = past_sd(s["r"], 36), np.ones(len(s["r"]))
    bad = s["r"][:-1] < -2 * sd[:-1]
    w[1:][bad] = 0.0
    return w


# ---- decision 4: retire for good ----------------------------------------------------------------------------------
def gone_after(w, t):
    w[t:] = 0.0
    return w


def retire_mean(j):
    """For good, the first time the last j months (all live) have lost."""
    def f(s):
        w, a = np.ones(len(s["r"])), past_sum(s["r"], j)
        for t in range(s["n0"] + j, len(w)):
            if a[t] < 0:
                return gone_after(w, t)
        return w
    return f


def retire_t(s):
    """For good, after 36 live months, the first time the live record has t < -1."""
    w = np.ones(len(s["r"]))
    for t in range(s["n0"] + 36, len(w)):
        x = s["r"][s["n0"]:t]
        if x.mean() / x.std(ddof=1) * math.sqrt(len(x)) < -1:
            return gone_after(w, t)
    return w


def retire_penance(s):
    """Bailey and Lopez de Prado 2015: for good when the fall from the top passes (1.645 sd)^2 / (4 mean), the largest
    loss that luck leaves in one month out of twenty when the in-sample mean is true."""
    w, e, top, limit = np.ones(len(s["r"])), 0.0, 0.0, (1.645 * s["sd"]) ** 2 / (4 * s["mu"])
    for t in range(s["n0"], len(w)):
        if top - e > limit:
            return gone_after(w, t)
        e += s["r"][t]
        top = max(top, e)
    return w


def retire_cusum(s):
    """Page's alarm: S = max(0, S + (half the in-sample mean - r) / sd); for good when S passes 8."""
    w, q = np.ones(len(s["r"])), 0.0
    for t in range(s["n0"], len(w)):
        q = max(0.0, q + (s["mu"] / 2 - s["r"][t]) / s["sd"])
        if q > 8:
            return gone_after(w, t + 1)
    return w


RULES = {
    "size": {"vol12": by_vol(12, 1), "var12": by_vol(12, 2), "vol36": by_vol(36, 1), "var36": by_vol(36, 2)},
    "hold": {**{f"past{j}": on_past(j) for j in (1, 3, 6, 12, 24, 36, 60, 120)}, "sign12": sign_past(12),
             "gk1": gupta_kelly(1), "gk12": gupta_kelly(12), "speed": speed, "forget24": forget(24), "forget60": forget(60)},
    "stop": {"sum12": stop_sum, "fall": stop_fall, "grossman_zhou": grossman_zhou, "month": stop_month},
    "retire": {"mean36": retire_mean(36), "mean60": retire_mean(60), "live_t": retire_t, "penance": retire_penance,
               "cusum": retire_cusum},
}


# ---- a policy learned from all strategies together, refitted every January ----------------------------------------
def features(s):
    """(X, y) with one line per month: past 1, 12, 36, 120 months in units of the volatility of 36 months, volatility
    of 12 months over 36; y is the month's return in the same unit."""
    r, sd = s["r"], past_sd(s["r"], 36)
    with np.errstate(divide="ignore", invalid="ignore"):
        x = np.column_stack([np.ones(len(r))] + [past_sum(r, j) / j / sd for j in (1, 12, 36, 120)] + [past_sd(r, 12) / sd])
        return x, r / sd


def learned(strats):
    """{name: weight}: forecast of the pooled regression over its mean in the training months, between 0 and 2."""
    data = [(s, *features(s)) for s in strats]
    out = {s["name"]: np.ones(len(s["r"])) for s in strats}
    last = max(s["m"][-1] for s in strats) // 12
    for year in range(min(s["pub"] for s in strats) + 1, last + 1):
        xs, ys = [], []
        for s, x, y in data:
            if s["pub"] < year:
                k = (s["m"] < year * 12) & np.isfinite(x).all(1) & np.isfinite(y)
                xs.append(x[k]), ys.append(y[k])
        x, y = np.vstack(xs), np.concatenate(ys)
        if len(y) < 1000:
            continue
        b = np.linalg.lstsq(x, y, rcond=None)[0]
        base = (x @ b).mean()
        for s, x, _ in data:
            k = (s["m"] // 12 == year) & np.isfinite(x).all(1)
            if s["pub"] < year and base > 0:
                out[s["name"]][k] = np.clip(x[k] @ b / base, 0, CAP)
    return out


# ---- one strategy under one rule ----------------------------------------------------------------------------------
def net(s, w, cost=COST, holding=0.0):
    """Live monthly returns after the charge on every change of size (entry included) and a charge for holding."""
    w = w[s["n0"]:]
    return w * s["r"][s["n0"]:] - cost * np.abs(np.diff(w, prepend=0.0)) - holding * np.abs(w)


def grid(strats, series):
    """(months, matrix months x strategies) of live returns, nan outside."""
    lo, hi = min(s["m"][s["n0"]] for s in strats), max(s["m"][-1] for s in strats)
    x = np.full((hi - lo + 1, len(strats)), np.nan)
    for k, (s, v) in enumerate(zip(strats, series)):
        x[s["m"][s["n0"]:] - lo, k] = v
    return np.arange(lo, hi + 1), x


def draws(n, reps=REPS, block=BLOCK, seed=SEED):
    """How many times each of n months is drawn: stationary bootstrap (blocks of geometric length, mean `block`)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((reps, n), dtype=np.float64)
    for b in range(reps):
        new = rng.random(n) < 1 / block
        new[0] = True
        start = np.where(new, rng.integers(0, n, n), 0)
        pos = np.arange(n)
        first = np.maximum.accumulate(np.where(new, pos, 0))
        np.add.at(out[b], (start[first] + pos - first) % n, 1)
    return out


def sharpe(x, count=None):
    """Yearly Sharpe of each column, months weighted by `count` (rows of draws); a book always in cash gives 0."""
    count = np.ones((1, len(x))) if count is None else count
    ok = np.isfinite(x)
    v = np.where(ok, x, 0.0)
    n, a, b = count @ ok, count @ v, count @ (v * v)
    with np.errstate(divide="ignore", invalid="ignore"):
        mean = a / n
        var = np.maximum(b / n - mean ** 2, 0) * n / (n - 1)
        out = mean / np.sqrt(var) * Y
    out = np.where(var <= 1e-18, 0.0, out)
    return np.where(n >= 12, out, np.nan)


def mean_gain(rule, static, count=None):
    """Mean over strategies of (Sharpe under the rule - Sharpe of the static one)."""
    return np.nanmean(sharpe(rule, count) - sharpe(static, count), axis=1)


def judge(actual, boot, months):
    """The error is half the width of the middle 68% of the draws: a draw that repeats a few months of a short life gives
    absurd Sharpe ratios, which a standard deviation would take at face value. It rests on few blocks of a year, hence
    Student's law with one degree of freedom less than their number."""
    lo, hi = np.nanquantile(boot, [0.158655, 0.841345])
    se = float(hi - lo) / 2
    t = float(actual) / se if se > 0 else 0.0
    law = stats.t(months / BLOCK - 1)
    return dict(gain=float(actual), se=se, t=t, p=float(law.sf(t)), high=float(actual + law.ppf(0.95) * se))


def without_a_year(gain, months):
    """The smallest gain when one calendar year is left out, and that year: does a single year carry the result?"""
    years = np.unique(months // 12)
    g = gain(np.array([(months // 12 != y) * 1.0 for y in years]))
    i = int(np.argmin(np.where(np.isfinite(g), g, np.inf)))
    return dict(least=float(g[i]), least_without=int(years[i]))


def window(months, w):
    return (months >= w[0]) & (months < w[1])


def contest(strats, when, cost=COST, holding=0.0, extra=None, rules=RULES):
    """{decision: {rule: judged gain}} in one window, for the four decisions about one strategy."""
    static = grid(strats, [net(s, np.ones(len(s["r"])), cost, holding) for s in strats])
    k = window(static[0], when)
    base = static[1][k]
    use = np.isfinite(base).sum(0) >= MIN_LIVE
    base, first = base[:, use], np.isfinite(base[:, use]).any(1).argmax()
    base, months = base[first:], static[0][k][first:]
    count = draws(len(base))
    out = {}
    for d, group in {**rules, **(extra or {})}.items():
        for name, f in group.items():
            w = [f[s["name"]] if isinstance(f, dict) else f(s) for s in strats]
            x = grid(strats, [net(s, v, cost, holding) for s, v in zip(strats, w)])[1][k][first:, use]
            j = judge(mean_gain(x, base)[0], mean_gain(x, base, count), len(base))
            j.update(without_a_year(lambda c: mean_gain(x, base, c), months))
            j["better"] = float(np.mean(sharpe(x)[0] > sharpe(base)[0]))
            held = np.concatenate([v[s["n0"]:][window(s["m"][s["n0"]:], when)] for s, v, u in zip(strats, w, use) if u])
            j["size"], j["acts"] = float(np.abs(held).mean()), float((np.abs(held - 1) > 0.05).mean())
            out.setdefault(d, {})[name] = j
    out["_static"] = dict(sharpe=float(np.nanmean(sharpe(base))), strategies=int(use.sum()),
                          months=int(np.isfinite(base).sum()))
    return out


# ---- decision 5: share the money ----------------------------------------------------------------------------------
def shares(rule, z, t_in, pred):
    """Shares of risk (sum 1) from z (past months x live strategies, unit volatility, nan where missing)."""
    n = z.shape[1]
    even = np.full(n, 1 / n)
    if rule == "equal":
        w = even
    elif rule == "in_sample_t":
        w = np.maximum(t_in, 0)
    elif rule in ("winners1", "winners12"):
        a = np.nanmean(z[-int(rule[7:]):], axis=0)
        w = (a >= np.nanmedian(a)) * 1.0
    elif rule == "past60":
        w = np.maximum(np.nanmean(z[-60:], axis=0), 0)
    elif rule == "shrunk":
        w = np.maximum(james_stein(z[-120:]), 0)
    elif rule == "min_variance":
        w = np.maximum(np.linalg.solve(shrunk_cov(z[-120:]), np.ones(n)), 0)
    elif rule == "mean_variance":
        w = np.maximum(np.linalg.solve(shrunk_cov(z[-120:]), james_stein(z[-120:])), 0)
    elif rule == "hedge":
        x = np.nan_to_num(z[-600:])
        g = 0.1 * (0.99 ** np.arange(len(x))[::-1] @ x)
        w = np.exp(g - g.max())
    elif rule == "learned":
        w = np.maximum(pred, 0)
    w = np.nan_to_num(w)
    return w / w.sum() if w.sum() > 0 else even


ALLOC = ("in_sample_t", "winners1", "winners12", "past60", "shrunk", "min_variance", "mean_variance", "hedge", "learned")


def james_stein(z):
    """Means drawn towards their common mean, by the share of their spread that is noise (positive part)."""
    n = np.isfinite(z).sum(0)
    m = np.nanmean(z, axis=0)
    noise = np.nanvar(z, axis=0, ddof=1) / n
    c = m.mean()
    spread = np.sum((m - c) ** 2) / max(len(m) - 3, 1)
    return c + max(0.0, 1 - noise.mean() / spread) * (m - c) if spread > 0 else m


def shrunk_cov(z):
    """Ledoit and Wolf (2004) towards a multiple of the identity, missing months set to the mean."""
    x = np.where(np.isfinite(z), z, np.nanmean(z, axis=0))
    x = x - x.mean(0)
    n, p = x.shape
    s = x.T @ x / n
    mu = np.trace(s) / p
    d2 = ((s - mu * np.eye(p)) ** 2).sum() / p
    b2 = min((((x * x).sum(1) ** 2).sum() - n * (s * s).sum()) / p / n ** 2, d2)   # sum over months of |x x' - s|^2
    return b2 / d2 * mu * np.eye(p) + (d2 - b2) / d2 * s


def books(strats, policy=None, cost=COST, start=1990 * 12, rules=("equal",) + ALLOC):
    """(months, {rule: monthly net return of one unit of shared risk}); live strategies only, sized by their last 60 months."""
    lo, hi = min(s["m"][0] for s in strats), max(s["m"][-1] for s in strats)
    r = np.full((hi - lo + 1, len(strats)), np.nan)
    p = np.full_like(r, np.nan)
    for k, s in enumerate(strats):
        r[s["m"] - lo, k] = s["r"]
        if policy:
            p[s["m"] - lo, k] = policy[s["name"]]
    pub = np.array([(s["pub"] + 1) * 12 for s in strats])
    t_in = np.array([s["t"] for s in strats])
    months = np.arange(start, hi + 1)
    out = {k: np.zeros(len(months)) for k in rules}
    held = {k: np.zeros(len(strats)) for k in rules}
    for i, m in enumerate(months):
        past = r[:m - lo]
        live = np.flatnonzero((pub <= m) & np.isfinite(r[m - lo]) & (np.isfinite(past[-60:]).sum(0) >= 48))
        sd = np.nanstd(past[-60:][:, live], axis=0, ddof=1)
        z = past[:, live] / sd
        for k in rules:
            w = np.zeros(len(strats))
            w[live] = shares(k, z, t_in[live], p[m - lo, live]) / sd
            out[k][i] = np.nansum(w[live] * r[m - lo, live]) - cost * np.abs(w - held[k]).sum()
            held[k] = w
    return months, out


def share_contest(months, b, when):
    k = window(months, when)
    count, base, out = draws(int(k.sum())), b["equal"][k][:, None], {}
    for n in ALLOC:
        gain = lambda c=None: mean_gain(b[n][k][:, None], base, c)
        out[n] = {**judge(gain()[0], gain(count), count.shape[1]), **without_a_year(gain, months[k])}
        out[n]["sharpe"] = float(sharpe(b[n][k][:, None])[0, 0])
    out["_static"] = float(sharpe(base)[0, 0])
    return out


# ---- decision 6: which backtest to trust --------------------------------------------------------------------------
def marks(s):
    """What is known about a strategy the day it goes live."""
    r, n1, n0 = s["r"], s["n1"], s["n0"]
    sr = lambda x: x.mean() / x.std(ddof=1) if len(x) >= 24 else np.nan
    return dict(t=s["t"], sharpe=s["mu"] / s["sd"], last60=sr(r[n1 - 60:n1]), to_live=sr(r[:n0]), after_sample=sr(r[n1:n0]),
                accounting=float(s["cat"] == "Accounting"), price=float(s["cat"] == "Price"))


TRUST = ("t", "sharpe", "last60", "to_live", "after_sample", "accounting", "price")


def against_others(x):
    """Each month's return in units of its own volatility over the window, less the mean of all strategies live in that
    same month: a strategy that went live in a good decade gets no credit for the decade."""
    z = x / np.nanstd(x, axis=0, ddof=1)
    return z - np.nanmean(z, axis=1, keepdims=True)


def mean_by_strategy(e, count=None):
    """Yearly mean of each column, months weighted by `count`."""
    count, ok = np.ones((1, len(e))) if count is None else count, np.isfinite(e)
    n = count @ ok
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(n >= 12, count @ np.where(ok, e, 0.0) / n * Y, np.nan)


def trust_contest(strats, when, cost=COST):
    """Gain = mean over the best third by a mark, less the mean over all, of what each strategy earned above the others
    in the same months (yearly Sharpe)."""
    static = grid(strats, [net(s, np.ones(len(s["r"])), cost) for s in strats])
    k = window(static[0], when)
    x = static[1][k]
    use = np.isfinite(x).sum(0) >= MIN_LIVE
    x, table = x[:, use], pd.DataFrame([marks(s) for s, u in zip(strats, use) if u])
    first = np.isfinite(x).any(1).argmax()
    e, months, out = against_others(x[first:]), static[0][k][first:], {}
    count = draws(len(e))
    for name in TRUST:
        v = table[name].fillna(table[name].min() - 1).to_numpy()
        top = v > 0 if name in ("accounting", "price") else v >= np.sort(v)[-max(1, round(len(v) / 3))]

        def gain(c=None):
            a = mean_by_strategy(e, c)
            return np.nanmean(a[:, top], axis=1) - np.nanmean(a, axis=1)
        out[name] = {**judge(gain()[0], gain(count), count.shape[1]), **without_a_year(gain, months)}
        out[name]["kept"] = int(top.sum())
    return out


def haircut(strats, lo, hi):
    """Mean live return over mean in-sample return (ratio of sums, both in in-sample volatilities), months lo <= m < hi."""
    a = [(s["r"][(s["m"] >= max(lo, (s["pub"] + 1) * 12)) & (s["m"] < hi)].mean() / s["sd"], s["mu"] / s["sd"])
         for s in strats if ((s["m"] >= max(lo, (s["pub"] + 1) * 12)) & (s["m"] < hi)).sum() >= MIN_LIVE]
    live, ins = np.array(a).T
    return dict(share=float(live.sum() / ins.sum()), sharpe_in=float(ins.mean() * Y), sharpe_live=float(live.mean() * Y),
                above_zero=float((live > 0).mean()), strategies=len(a))


# ---- the test -----------------------------------------------------------------------------------------------------
def holm(ps, alpha=0.05):
    """{name: True when it passes Holm's step-down at alpha}."""
    order, out, alive = sorted(ps, key=ps.get), {}, True
    for i, k in enumerate(order):
        alive = alive and ps[k] <= alpha / (len(ps) - i)
        out[k] = alive
    return out


def both_windows(strats, cost=COST, holding=0.0, beside=False):
    policy = learned(strats)
    months, b = books(strats, policy, cost)
    out = {}
    for name, when in {"first": FIRST, "second": SECOND, **(BESIDE if beside else {})}.items():
        c = contest(strats, when, cost, holding, extra={"hold": {**RULES["hold"], "learned": policy}})
        c["share"] = share_contest(months, b, when)
        c["trust"] = trust_contest(strats, when, cost)
        out[name] = c
    return out


DECISIONS = ("size", "hold", "stop", "retire", "share", "trust")


def pick(group):
    """The rule with the largest gain; None when every rule lost."""
    best = max((k for k in group if k[0] != "_"), key=lambda k: group[k]["gain"])
    return best if group[best]["gain"] > 0 else None


def verdicts(res):
    """Pick in the first window, judge once in the second. A gain of 0.05 ruled out is no gain worth having, even when it
    is above zero."""
    name = {d: pick(res["first"][d]) for d in DECISIONS}
    read = {d: res["second"][d][n] for d, n in name.items() if n}
    ok = holm({d: read[d]["p"] if d in read else 1.0 for d in DECISIONS})
    word = {d: "NO RULE" if d not in read else "STATIC STAYS" if read[d]["high"] <= SMALL else "RULE WINS" if ok[d] else "OPEN"
            for d in DECISIONS}
    return {d: dict(rule=name[d], word=word[d], first=res["first"][d].get(name[d]), second=read.get(d)) for d in DECISIONS}


def table(res):
    lines = []
    for d in DECISIONS:
        for k in res["first"][d]:
            if k[0] != "_":
                a, b = res["first"][d][k], res["second"][d][k]
                lines.append(f"{d:7s} {k:14s} first {a['gain']:+.3f} (t {a['t']:+.1f})   second {b['gain']:+.3f} "
                             f"(t {b['t']:+.1f}, se {b['se']:.3f}, {b['least']:+.3f} without {b['least_without']}"
                             + (f", acts {b['acts']:.0%}" if "acts" in b else "") + ")" + "".join(
                                 f"   {n} {res[n][d][k]['gain']:+.3f} (t {res[n][d][k]['t']:+.1f})" for n in BESIDE if n in res))
    return "\n".join(lines)


# ---- made-up worlds -----------------------------------------------------------------------------------------------
def world(kind, seed, n=200, first=1965, last=2025):
    """Strategies with ten shared sources, fat tails, volatility that moves, and a known truth about the mean.
    flat: constant; null: the same for all, no shared source; half: halved at publication; momentum: a slow part
    (half-life 12 months, 0.33 of a monthly volatility: an autocorrelation of 0.10 from one month to the next, the size
    Gupta and Kelly 2019 measured) on a halved mean; weak: the same at 0.20 (autocorrelation 0.04); dead: a third stop at
    publication, the rest go on."""
    rng = np.random.default_rng(seed)
    T = (last - first + 1) * 12
    logv = np.zeros((T, 11))
    for t in range(1, T):
        logv[t] = 0.95 * logv[t - 1] + rng.normal(0, 0.12, 11)
    f = rng.standard_t(5, (T, 10)) / math.sqrt(5 / 3) * np.exp(logv[:, :10])
    out = []
    for i in range(n):
        load_ = rng.normal(0, 1, 10) * (rng.random(10) < 0.3) * (kind != "null")
        e = rng.standard_t(5, T) / math.sqrt(5 / 3) * np.exp(logv[:, 10])
        x = f @ load_ + e
        x = x / x.std()
        pub = int(rng.integers(1985, 2017))
        end = pub - int(rng.integers(2, 7))
        mu = np.full(T, 0.1 if kind == "null" else max(0.05, rng.normal(0.2, 0.08)))
        live = (pub + 1 - first) * 12
        if kind in ("half", "momentum", "weak"):
            mu[live:] /= 2
        if kind == "dead" and i % 3 == 0:
            mu[live:] = 0
        if kind in ("momentum", "weak"):
            size, a, slow = 0.33 if kind == "momentum" else 0.20, 0.5 ** (1 / 12), np.zeros(T)
            for t in range(1, T):
                slow[t] = a * slow[t - 1] + rng.normal(0, size * math.sqrt(1 - a * a))
            mu = mu + slow
        out.append(dict(name=f"s{i:03d}", pub=pub, end=end, cat="Accounting" if i % 2 else "Price",
                        m=np.arange(first * 12, first * 12 + T), r=0.03 * (x + mu)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("run", "power", "worlds"))
    ap.add_argument("--data"), ap.add_argument("--out"), ap.add_argument("--worlds", type=int, default=20)
    ap.add_argument("--kind", default="flat"), ap.add_argument("--regions")
    a = ap.parse_args(argv)
    if a.command == "worlds":
        words = {d: {} for d in DECISIONS}
        for seed in range(a.worlds):
            res = both_windows(prepare(world(a.kind, seed)))
            v = verdicts(res)
            if a.out:
                with open(a.out, "a") as f:
                    f.write(json.dumps(dict(kind=a.kind, seed=seed, res=res)) + "\n")
            for d in DECISIONS:
                words[d][v[d]["word"]] = words[d].get(v[d]["word"], 0) + 1
            print(a.kind, seed, {d: (v[d]["rule"], v[d]["word"], v[d]["second"] and round(v[d]["second"]["gain"], 3))
                                 for d in DECISIONS}, flush=True)
        print(a.kind, words)
        return 0
    if a.command == "power":
        before = []                # the months before publication, moved so that the same windows cut them
        for s in prepare(load(a.data)):
            k = s["n0"]
            before.append(dict(s, r=s["r"][:k], m=s["m"][:k]))
        lo, half = 1977 * 12, []
        for s in before:
            k = s["m"] >= lo
            if k.sum() >= MIN_LIVE and (~k).sum() >= 24:
                n0 = int((~k).sum())
                half.append(dict(s, n0=n0, n1=min(n0, s["n1"])))
        for name, when in {"1977 to 1989": (lo, 1990 * 12), "1990 to publication": (1990 * 12, 2026 * 12)}.items():
            c = contest(half, when)
            print("window", name, c["_static"]["strategies"], "strategies")
            early = [dict(s, pub=1976) for s in half]                   # live from 1977, every month before its paper
            c["share"], c["trust"] = share_contest(*books(early, start=lo), when), trust_contest(half, when)
            for d in DECISIONS:
                print(f"  {d}: standard error of the gain " + ", ".join(f"{k} {v['se']:.3f}" for k, v in c[d].items() if k[0] != "_"))
        return 0
    from lab.prereg import verify
    print("PREREG", verify(PREREG))
    check_inputs(PREREG, {"osap": a.data, "french": a.regions})
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    result = {}
    for version in VERSIONS:
        strats = prepare(load(a.data, version))
        res = both_windows(strats, beside=True)
        result[version] = dict(contest=res, verdict=verdicts(res), strategies=len(strats),
                               haircut={k: haircut(strats, lo * 12, hi * 12) for k, (lo, hi) in
                                        {"to_2012": (1900, 2013), "2013_2019": (2013, 2020), "2020_2025": (2020, 2026),
                                         "all": (1900, 2026)}.items()})
        print("\n=====", version, len(strats), "strategies\n" + table(res))
        print({d: (v["rule"], v["word"]) for d, v in result[version]["verdict"].items()}, flush=True)
    strats = prepare(load(a.data))
    for name, kw in {"free": dict(cost=0.0), "dear": dict(cost=0.005), "holding": dict(holding=0.002)}.items():
        res = both_windows(strats, **kw)
        result[name] = dict(contest=res, verdict=verdicts(res))
        print("\n=====", name, {d: (v["rule"], v["word"], v["second"] and round(v["second"]["gain"], 3))
                                for d, v in result[name]["verdict"].items()}, flush=True)
    strats = prepare(load_regions(a.regions))
    live = (2000 * 12, 2027 * 12)
    policy = learned(strats)
    c = contest(strats, live, extra={"hold": {**RULES["hold"], "learned": policy}})
    c["share"] = share_contest(*books(strats, policy, start=live[0]), live)
    result["regions"] = c
    print("\n===== regions, 2000 to 2026:", len(strats), "strategies, static", round(c["_static"]["sharpe"], 3))
    for d in ("size", "hold", "stop", "retire", "share"):
        print(d, ", ".join(f"{k} {v['gain']:+.3f} (t {v['t']:+.1f})" for k, v in c[d].items() if k[0] != "_"))
    (out / "decision.json").write_text(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
