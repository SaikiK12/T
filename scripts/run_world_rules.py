#!/usr/bin/env python3
"""R580 world_rules_v1: which backtest to believe and how to share the money, read once outside America.

The rules are those R576 picked on American strategies (its code is imported, never edited), plus one mark it could not try: the
record in the other markets before the paper. Data: Theis Jensen, Bryan Kelly, Lasse Pedersen, Global Factor Data.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import warnings
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_rulebook as R  # noqa: E402

PREREG = ROOT / "experiments" / "world_rules_v1" / "PREREG.md"
ZIP, PAPERS, THEMES = "all_countries_vw_cap.zip", "factor_details.xlsx", "cluster_labels.csv"
HOME = "USA"
BLOCKS = {
    HOME: "usa",
    "Europe": "gbr deu fra nld swe che esp ita dnk bel fin nor aut irl prt",
    "Japan": "jpn",
    "Asia-Pacific": "aus hkg sgp nzl",
    "Canada": "can",
    "Emerging Asia": "chn ind kor twn mys tha idn phl",
    "Other emerging": "bra zaf tur mex chl pol grc sau are qat kwt egy col per arg isr rus hun cze",
}
ABROAD = tuple(b for b in BLOCKS if b != HOME)
WHEN, BEFORE = (2013 * 12, 2026 * 12), (1990 * 12, 2013 * 12)      # the read, and the years beside it: [first month, end)
STOCKS, PLACES = 5, 3            # the authors' own floors: stocks on each side, countries in a region
RECORD = 60                      # months a record needs before it is a mark
FEWEST = 9                       # strategies a block needs before a rule chooses among them
SHARE = "mean_variance"          # R576's pick
READS = ("abroad", "trust", "share")
FAMILY = READS[:2]               # the reads that get a word, in their order; `share` is printed without one (PREREG 5)
WIDER = {"trust": 1.2, "abroad": 1.2, "share": 1.8}   # the true error of the months over the redrawn one, on made-up worlds (PREREG 5)


# ---- data ----------------------------------------------------------------------------------------------------------
def papers(path):
    """{factor: (year of the paper, first and last year of its sample)}; a factor without a paper is left out."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(path)
    words = ["".join(t.text or "" for t in s.iter(ns + "t")) for s in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(ns + "si")]
    out = {}
    for row in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(ns + "row"):
        cell = {}
        for c in row.findall(ns + "c"):
            v = c.find(ns + "v")
            if v is not None:
                cell[re.match("[A-Z]+", c.get("r")).group()] = words[int(v.text)] if c.get("t") == "s" else v.text
        year, span = re.search(r"\((\d{4})\)", cell.get("G", "")), re.search(r"(\d{4})\s*-\s*(\d{4})", cell.get("J", ""))
        if cell.get("D") and year and span:
            out[cell["D"]] = (int(year[1]), int(span[1]), int(span[2]))
    return out


def load(folder, returns=True):
    """{block: table of monthly returns, months x factors}: countries weighted by the stocks the factor holds there. Without
    `returns` the column is not even read: 1 says that the factor exists there in that month."""
    z = zipfile.ZipFile(Path(folder) / ZIP)
    d = pd.read_csv(z.open(z.namelist()[0]), usecols=["location", "name", "n_stocks", "n_stocks_min", "date"] + ["ret"] * returns)
    d = d if returns else d.assign(ret=1.0)
    d = d[(d["n_stocks_min"] >= STOCKS) & d["ret"].notna()]
    d["m"] = d["date"].str[:4].astype(int) * 12 + d["date"].str[5:7].astype(int) - 1
    out = {}
    for block, places in BLOCKS.items():
        x = d[d["location"].isin(places.split())]
        g = x.assign(v=x["ret"] * x["n_stocks"]).groupby(["m", "name"]).agg(v=("v", "sum"), n=("n_stocks", "sum"), k=("ret", "size"))
        g = g[g["k"] >= min(PLACES, len(places.split()))]
        out[block] = (g["v"] / g["n"]).unstack()
    return out


def strategies(tables, paper):
    """{block: [strategy]} in the shape of R576. The mark t comes from America over the paper's own sample; a strategy
    goes live in the January after its paper; those that did not gain in their own sample are dropped everywhere."""
    out = {b: [] for b in tables}
    for name, (pub, first, last) in sorted(paper.items()):
        if name not in tables[HOME]:
            continue
        home = tables[HOME][name].dropna()
        ins = home[(home.index >= first * 12) & (home.index < (last + 1) * 12)]
        if len(ins) < R.MIN_IN or ins.mean() <= 0:
            continue
        mu, sd = float(ins.mean()), float(ins.std(ddof=1))
        for block, table in tables.items():
            if name not in table:
                continue
            s = table[name].dropna()
            s = s[s.index >= first * 12] if block == HOME else s        # abroad every month before the paper is a record
            m, n0 = s.index.to_numpy(), int((s.index < (pub + 1) * 12).sum())
            if n0 < len(m):
                out[block].append(dict(name=name, pub=pub, end=last, cat="", m=m, r=s.to_numpy(), n0=n0, mu=mu, sd=sd,
                                       t=mu / sd * math.sqrt(len(ins))))
    return out


# ---- marks and gains -----------------------------------------------------------------------------------------------
def live(strats, when):
    """(months x strategies in the window, nan when not live; the strategies with 36 live months)."""
    x = np.full((when[1] - when[0], len(strats)), np.nan)
    for k, s in enumerate(strats):
        m, r = s["m"][s["n0"]:], s["r"][s["n0"]:]
        ok = (m >= when[0]) & (m < when[1])
        x[m[ok] - when[0], k] = r[ok]
    use = np.isfinite(x).sum(0) >= R.MIN_LIVE
    return x[:, use], [s for s, u in zip(strats, use) if u]


def record_elsewhere(world, block, name, pub):
    """t of a factor in the other foreign blocks before it went live: each block in units of its own volatility, averaged."""
    z = []
    for other in ABROAD:
        s = next((s for s in world[other] if s["name"] == name), None) if other != block else None
        if s is not None:
            r = pd.Series(s["r"], s["m"])
            r = r[r.index < (pub + 1) * 12]
            if len(r) >= 12:
                z.append(r / r.std(ddof=1))
    if not z:
        return np.nan
    x = pd.concat(z, axis=1).mean(axis=1)
    return float(x.mean() / x.std(ddof=1) * math.sqrt(len(x))) if len(x) >= RECORD else np.nan


def best(v):
    """True for the best third by the mark."""
    return v >= np.sort(v)[-max(1, round(len(v) / 3))]


def ladder(v):
    """Normal scores of the ranks, in the unit where the best third stands 1 above the mean of all."""
    z = R.stats.norm.ppf((R.stats.rankdata(v) - 0.5) / len(v))
    return (z - z.mean()) / (z[best(v)].mean() - z.mean())


def step(v):
    """The best third against all, in the same unit."""
    top = best(v)
    return (top - top.mean()) / (1 - top.mean())


def sorted_by(x, mark, names, theme, scale=ladder):
    """What the best third by the mark earns above all marked strategies, a year: slope of the yearly mean (each strategy
    against the others live, in units of its own volatility) on `scale` of the mark. `gain(count)` gives it for month weights;
    `parts(count)` gives {theme: its part of the distance to the line}: what the slope owes to the choice of these themes."""
    known = np.isfinite(mark)
    e, d = R.against_others(x[:, known]), scale(mark[known])
    w = d / (d @ d)
    label = np.array([theme.get(n, "none") for n, k in zip(names, known) if k])

    def means(count):
        a = R.mean_by_strategy(e, count)
        return np.where(np.isfinite(a), a, np.nanmean(a, axis=1, keepdims=True))

    def gain(count=None):
        return means(count) @ w

    def parts(count=None):
        a = means(count)
        u = w * (a - a.mean(1, keepdims=True) - (a @ w)[:, None] * d)
        return {t: u[:, label == t].sum(1) for t in np.unique(label)}
    return gain, parts, len(d)


def shared(strats, when, cost):
    """{rule: monthly return of the shared book in the window, nan before the first month with nine live strategies}."""
    lo, hi = min(s["m"][0] for s in strats), max(s["m"][-1] for s in strats)
    known, pub = np.zeros((hi - lo + 1, len(strats)), bool), np.array([(s["pub"] + 1) * 12 for s in strats])
    for k, s in enumerate(strats):
        known[s["m"] - lo, k] = True
    start = next((m for m in range(max(1990 * 12, lo), hi + 1)
                  if ((pub <= m) & known[m - lo] & (known[max(m - lo - 60, 0):m - lo].sum(0) >= 48)).sum() >= FEWEST), None)
    out = {k: np.full((when[1] - when[0], 1), np.nan) for k in ("equal", SHARE)}
    if start is not None:
        months, b = R.books(strats, cost=cost, start=start, rules=tuple(out))
        k = R.window(months, when)
        for name in out:
            out[name][months[k] - when[0], 0] = b[name][k]
    return out


def gains(world, when, theme, cost=R.COST, scale=ladder):
    """{read: {block: (gain, parts by theme, strategies)}}; no charge at all (None) leaves the shared book out."""
    out = {k: {} for k in READS}
    for block, strats in world.items():
        x, used = live(strats, when)
        if len(used) < FEWEST:
            continue
        names = [s["name"] for s in used]
        out["trust"][block] = sorted_by(x, np.array([s["t"] for s in used]), names, theme, scale)
        if block != HOME:
            mark = np.array([record_elsewhere(world, block, s["name"], s["pub"]) for s in used])
            out["abroad"][block] = sorted_by(x, mark, names, theme, scale)
        b = shared(strats, when, cost) if cost is not None else {"equal": np.array([np.nan])}
        if np.isfinite(b["equal"]).sum() >= R.MIN_LIVE:
            out["share"][block] = ((lambda count=None, a=b[SHARE], e=b["equal"]: R.mean_gain(a, e, count)), None, len(used))
    return out


def average(blocks, themes):
    """The mean over blocks of a function of the month weights, and of its parts, one row per theme of the list: abroad and at
    home must show the same rows, a theme absent from every block counting for nothing."""
    def parts(count=None):
        each = [p(count) for _, p, _ in blocks]
        nothing = np.zeros(1 if count is None else len(count))
        return np.array([sum((p.get(t, nothing) for p in each), nothing) / len(blocks) for t in themes])
    return (lambda count=None: np.mean([g(count) for g, _, _ in blocks], axis=0)), parts


def both_ways(gain, parts, count, wider):
    """Covariance of the gains (one row each) if other months AND other themes had been drawn: months + themes - what both of
    them count (Colin Cameron, Jonah Gelbach, Douglas Miller 2011; Samuel Thompson 2011). The themes add nothing when they
    differ by no more than their own months explain."""
    now, drawn = np.array([p()[:, 0] for p in parts]), np.array([p(count) for p in parts])          # gains x themes (x draws)
    k = now.shape[1]
    months = wider ** 2 * np.atleast_2d(np.cov([g(count) for g in gain]))
    twice = wider ** 2 * sum(np.atleast_2d(np.cov(drawn[:, t])) for t in range(k))
    size, axis = np.linalg.eigh(now @ now.T * k / (k - 1) - twice)
    return months + axis * np.maximum(size, 0) @ axis.T


def judged(gain, var, months):
    """R576's judgement: Student's law with one degree of freedom less than the blocks of a year."""
    law, se = R.stats.t(months / R.BLOCK - 1), math.sqrt(var)
    return dict(gain=float(gain), se=se, t=float(gain / se), p=float(law.sf(gain / se)), high=float(gain + law.ppf(0.95) * se))


def judge(world, when, theme, cost=R.COST, scale=ladder):
    """{read: result}. The gain is the mean of the foreign blocks, the same redrawn months for all. `fresh` takes out what the
    American gain of the same months, already read by R576, would announce: gain abroad less b x gain at home, never more
    than the gain itself."""
    n = when[1] - when[0]
    count, months, out = R.draws(n), np.arange(*when), {}
    for name, group in gains(world, when, theme, cost, scale).items():
        there = [v for b, v in group.items() if b != HOME]
        if not there:
            continue
        mean = lambda c=None, there=there: np.mean([v[0](c) for v in there], axis=0)
        if name == "share":
            var = (WIDER[name] * R.judge(mean()[0], mean(count), n)["se"]) ** 2
        else:
            themes = sorted(set().union(*(v[1]() for v in group.values())))
            pairs = [average(there, themes)] + ([average([group[HOME]], themes)] if HOME in group else [])
            cov = both_ways(*zip(*pairs), count, WIDER[name])
            var = cov[0, 0]
        j = dict(judged(mean()[0], var, n), **R.without_a_year(mean, months))
        j["blocks"] = {b: dict(gain=float(v[0]()[0]), strategies=v[2]) for b, v in group.items()}
        if name in FAMILY and HOME in group:
            home = group[HOME][0]()[0]
            j["b"] = max(float(cov[0, 1] / cov[1, 1]), 0.0)
            b = j["b"] if home > 0 else 0.0
            j["fresh"] = judged(j["gain"] - b * home, var - 2 * b * cov[0, 1] + b * b * cov[1, 1], n)
        out[name] = j
    return out


def without_a_theme(world, when, theme):
    """{theme: {read: gain when its strategies are left out and the others ranked again}}."""
    out = {}
    for t in sorted({theme.get(s["name"], "none") for strats in world.values() for s in strats}):
        rest = {b: [s for s in strats if theme.get(s["name"], "none") != t] for b, strats in world.items()}
        out[t] = {k: float(np.mean([v[0]()[0] for b, v in g.items() if b != HOME])) for k, g in gains(rest, when, theme, None).items() if g}
    return out


def verdicts(res):
    """In a fixed order, each at 5%: `trust` can win only if `abroad` has, so one false win in twenty is the most the two
    can give together. RULE WINS: the fresh part passes (the gain itself where nothing was seen at home). STATIC STAYS: a
    gain of 0.05 or more is ruled out. OPEN: neither."""
    out, open_to = {}, True
    for k in FAMILY:
        open_to = open_to and res[k].get("fresh", res[k])["p"] < 0.05
        out[k] = "RULE WINS" if open_to else "STATIC STAYS" if res[k]["high"] <= R.SMALL else "OPEN"
    return out


def what_is_left(world, when):
    """Beside the reads: yearly Sharpe live in each block over the American one in the paper's sample, same strategies."""
    out = {}
    for block, strats in world.items():
        x, used = live(strats, when)
        if len(used) < FEWEST:
            continue
        now, then = R.sharpe(x)[0], np.array([s["mu"] / s["sd"] * R.Y for s in used])
        slope, start = np.polyfit(then, now, 1)
        out[block] = dict(strategies=len(used), then=float(then.mean()), now=float(np.nanmean(now)), share=float(np.nanmean(now) / then.mean()),
                          raw=float(np.nanmean(x, axis=0).sum() / sum(s["mu"] for s in used)), above_zero=float((now > 0).mean()),
                          slope=float(slope), start=float(start))
    return out


def by_theme(world, when, theme):
    """Beside the reads: mean yearly Sharpe of each theme's live factors, mean of the foreign blocks, with its plain t."""
    rows = {}
    for block in ABROAD:
        x, used = live(world[block], when)
        z = pd.DataFrame(x / np.nanstd(x, axis=0, ddof=1), columns=[theme.get(s["name"], "none") for s in used])
        for name, y in z.T.groupby(level=0).mean().T.items():
            rows.setdefault(name, []).append(y)
    out = {}
    for name, series in sorted(rows.items()):
        y = pd.concat(series, axis=1).mean(axis=1).dropna()
        out[name] = dict(sharpe=float(y.mean() * R.Y), t=float(y.mean() / y.std(ddof=1) * math.sqrt(len(y))), blocks=len(series))
    return out


def who(world, when, theme):
    """{theme: factors of the best third by the American t, all factors} in Europe, to see whether one theme is the third."""
    used = live(world["Europe"], when)[1]
    top = best(np.array([s["t"] for s in used]))
    names = [theme.get(s["name"], "none") for s in used]
    return {t: (sum(1 for n, k in zip(names, top) if n == t and k), names.count(t)) for t in sorted(set(names))}


# ---- made-up worlds ------------------------------------------------------------------------------------------------
def shape(folder):
    """What the files say without a return: which factor exists where and when, its paper, its theme."""
    theme = dict(pd.read_csv(Path(folder) / THEMES)[["characteristic", "cluster"]].itertuples(index=False))
    return load(folder, returns=False), papers(Path(folder) / PAPERS), theme


def made_up(seed, form, kept=0.5, other=0.125, spread=0.25, rho=0.34):
    """Returns with a known truth, in the real shape. Yearly Sharpe of a factor before its paper: 0.30 on average, `spread`
    between factors, the same in every block; after it 0.15, plus `kept` of its distance to the others, plus `other` between
    factors that no record could announce. Ten shared sources as uneven as among R576's American strategies; blocks share
    `rho` of the variance of every source (0.34 between regions on Kenneth French's factors); the factors of one theme share
    0.4 of the variance of their loads and of their record, half of what no record announces."""
    here, paper, theme = form
    rng, names = np.random.default_rng(seed), sorted(k for k in paper if k in here[HOME])
    label, c = np.unique([theme.get(k, "none") for k in names], return_inverse=True)
    n, lo, hi = len(names), min(t.index[0] for t in here.values()), max(t.index[-1] for t in here.values())
    T, months = hi - lo + 1, np.arange(lo, hi + 1)
    mix = lambda part: math.sqrt(part) * rng.standard_normal(len(label))[c] + math.sqrt(1 - part) * rng.standard_normal(n)
    fat = lambda k: rng.standard_t(5, (T, k)) / math.sqrt(5 / 3)
    size = np.array([.22, .18, .09, .06, .05, .04, .03, .03, .02, .02])
    loads, own = np.array([math.sqrt(v) * mix(0.4) for v in size]), math.sqrt(1 - size.sum())
    f, e, before, extra = fat(10), fat(n), mix(0.4), mix(0.5)
    live_from = np.array([(paper[k][0] + 1) * 12 for k in names])
    mean = np.where(months[:, None] < live_from, 0.30 + spread * before, 0.15 + kept * spread * before + other * extra) / R.Y
    tables = {}
    for b, t in here.items():
        x = (math.sqrt(rho) * f + math.sqrt(1 - rho) * fat(10)) @ loads + own * (math.sqrt(rho) * e + math.sqrt(1 - rho) * fat(n))
        x = pd.DataFrame(0.03 * (x / x.std(0) + mean), months, names)
        tables[b] = x.where(t.reindex(index=months, columns=names).notna()).loc[t.index[0]:t.index[-1]]
    return tables, {k: paper[k] for k in names}


# ---- the test ------------------------------------------------------------------------------------------------------
def show(res, words=None):
    for k, r in res.items():
        f = r.get("fresh")
        print(f"{k:7s} {(words or {}).get(k, ''):12s} abroad {r['gain']:+.3f} (se {r['se']:.3f}, t {r['t']:+.1f}, at most {r['high']:+.3f}, "
              f"{r['least']:+.3f} without {r['least_without']})"
              + (f"   fresh {f['gain']:+.3f} (t {f['t']:+.1f}, p {f['p']:.4f}, b {r['b']:.2f})" if f else f"   p {r['p']:.4f}")
              + "   " + ", ".join(f"{b} {v['gain']:+.2f} [{v['strategies']}]" for b, v in r["blocks"].items()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("run", "count", "worlds"))
    ap.add_argument("--data", default=str(ROOT / "data" / "jkp_202612")), ap.add_argument("--out")
    ap.add_argument("--worlds", type=int, default=20), ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--kept", type=float, default=0.5), ap.add_argument("--other", type=float, default=0.125)
    ap.add_argument("--step", action="store_true", help="made-up worlds judged on the best third itself, not on the ladder")
    a = ap.parse_args(argv)
    warnings.filterwarnings("ignore", "Mean of empty slice|Degrees of freedom|invalid value|divide by zero")
    if a.command != "run":                                  # neither reads a return
        form = shape(a.data)
        if a.command == "count":
            made = strategies(*made_up(0, form))
            for when in (WHEN, BEFORE):
                print({b: (len(s), len(live(s, when)[1])) for b, s in made.items()})
        for seed in range(a.first, a.first + a.worlds) if a.command == "worlds" else ():
            res = judge(strategies(*made_up(seed, form, a.kept, a.other)), WHEN, form[2], None, step if a.step else ladder)
            print(json.dumps(dict(seed=seed, kept=a.kept, other=a.other, words=verdicts(res), res=res)), flush=True)
        return 0
    from lab.prereg import verify
    print("PREREG", verify(PREREG))
    R.check_inputs(PREREG, {"jkp": a.data})
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)                 # one read: a second one stops here
    theme = dict(pd.read_csv(Path(a.data) / THEMES)[["characteristic", "cluster"]].itertuples(index=False))
    world = strategies(load(a.data), papers(Path(a.data) / PAPERS))
    res = {"read": judge(world, WHEN, theme)}
    words = verdicts(res["read"])
    show(res["read"], words)
    for name, args in {"best_third": (WHEN, theme, None, step), "to_2012": (BEFORE, theme), "2013_2019": ((2013 * 12, 2020 * 12), theme),
                       "2020_2025": ((2020 * 12, 2026 * 12), theme), "free": (WHEN, theme, 0.0), "dear": (WHEN, theme, 0.005)}.items():
        print("\n" + name)
        res[name] = judge(world, *args)
        show(res[name])
    beside = dict(without_a_theme=without_a_theme(world, WHEN, theme), third=who(world, WHEN, theme),
                  left={k: what_is_left(world, w) for k, w in {"to_2012": BEFORE, "since_2013": WHEN}.items()},
                  themes={k: by_theme(world, w, theme) for k, w in {"to_2012": BEFORE, "since_2013": WHEN}.items()})
    print("\nwithout a theme", *(f"\n  {t:22s} {v}" for t, v in beside["without_a_theme"].items()))
    print("\nbest third by the American t, of all:", beside["third"])
    for k in ("to_2012", "since_2013"):
        print("\nwhat is left,", k, *(f"\n  {b:15s} {x}" for b, x in beside["left"][k].items()))
        print("\nthemes abroad,", k, *(f"\n  {n:22s} {x['sharpe']:+.2f} (t {x['t']:+.1f})" for n, x in beside["themes"][k].items()))
    (out / "decision.json").write_text(json.dumps(dict(words=words, contests=res, **beside), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
