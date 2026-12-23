#!/usr/bin/env python3
"""R577 market_rule_v1: how to hold the stock market: always, or by one of eight rules made from published ones?

Daily returns of the whole market over the Treasury bill, Kenneth French's library: United States since 1926, Europe,
Japan and Asia-Pacific without Japan since 1990. The rule chosen on the United States before 2000 is read once where it
was not chosen: United States from 2000 (the rule remembers 1926 to 1999), the three others from their second year.

usage: python scripts/run_market_rule.py run --data DIR --out DIR   the frozen test (needs PREREG.sha256)
       python scripts/run_market_rule.py worlds                     made-up markets with a known answer
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from run_rulebook import SMALL, check_inputs, draws, judge, pick, without_a_year  # noqa: E402

PREREG = ROOT / "experiments" / "market_rule_v1" / "PREREG.md"
FILES = {"United States": "F-F_Research_Data_Factors_daily.csv", "Europe": "Europe_5_Factors_Daily.csv",
         "Japan": "Japan_5_Factors_Daily.csv", "Asia-Pacific": "Asia_Pacific_ex_Japan_5_Factors_Daily.csv"}
COST = 0.001                     # charge per unit of exposure changed
SPREAD = 0.01                    # a year, over the bill, on what is borrowed above one
LAST = 202609                    # last month read
SPLIT = 200001
DAYS = 252


def load(folder, name):
    """(dates yyyymmdd, excess market return, bill), decimals, up to LAST."""
    rows, head = [], None
    for line in (Path(folder) / FILES[name]).read_text(errors="ignore").splitlines():
        if head is None and "Mkt-RF" in line:
            head = [c.strip() for c in line.split(",")]
        elif re.match(r"^\s*\d{8}\s*,", line):
            rows.append([float(c) for c in line.split(",")])
    a = np.array(rows)
    a = a[a[:, 0] // 100 <= LAST]
    e, f = a[:, head.index("Mkt-RF")], a[:, head.index("RF")]
    if (e < -99).any() or (f < -99).any():
        raise ValueError(f"{name}: missing days")
    return a[:, 0].astype(int), e / 100, f / 100


def month_ends(d):
    """Position of the last trading day of every month (the last, unfinished, month included)."""
    m = d // 100
    return np.flatnonzero(np.append(m[1:] != m[:-1], True))


def monthly(e, f, ends):
    """Months' total returns of the market and of the bill."""
    cut = np.concatenate([[0], ends + 1])
    g = lambda x: np.array([np.prod(1 + x[a:b]) - 1 for a, b in zip(cut[:-1], cut[1:])])
    return g(e + f), g(f)


# ---- rules: exposure decided at the close of each month-end, from what is known then --------------------------------
def realised(e, ends, days=21):
    return np.array([np.sqrt(np.mean(e[max(0, i - days + 1):i + 1] ** 2)) for i in ends])


def so_far(x, how):
    return np.array([how(x[:i + 1]) for i in range(len(x))])


def vol(e, f, ends):
    """No more than one: usual volatility so far / volatility of the last 21 days."""
    v = realised(e, ends)
    return np.minimum(1.0, so_far(v, np.median) / v)


def variance(e, f, ends):
    """Moreira and Muir 2017: mean variance so far / variance of the last 21 days, no more than 1.5."""
    v = realised(e, ends) ** 2
    return np.minimum(1.5, so_far(v, np.mean) / v)


def faber(e, f, ends, n=10):
    """Faber 2007: in when the index (dividends in) closes above the mean of its last 10 month-ends."""
    x = np.cumprod(1 + monthly(e, f, ends)[0])
    return np.array([1.0 if i < n - 1 or x[i] > x[i - n + 1:i + 1].mean() else 0.0 for i in range(len(x))])


def ahead(r, b, n):
    """1 where the last n months beat the bill (1 while there are fewer)."""
    a, c = np.concatenate([[0], np.cumsum(np.log1p(r))]), np.concatenate([[0], np.cumsum(np.log1p(b))])
    return np.array([1.0 if i < n - 1 or a[i + 1] - a[i + 1 - n] > c[i + 1] - c[i + 1 - n] else 0.0 for i in range(len(r))])


def momentum(e, f, ends):
    """Moskowitz, Ooi and Pedersen 2012, held long only: in when the last 12 months beat the bill."""
    return ahead(*monthly(e, f, ends), 12)


def two_speeds(e, f, ends):
    """Goulding, Harvey and Mazzoleni 2023: half on the sign of 12 months, half on the sign of 1 month (long only)."""
    r = monthly(e, f, ends)
    return (ahead(*r, 12) + ahead(*r, 1)) / 2


def cushion(e, f, ends):
    """Grossman and Zhou 1993: 1 - (fall of the market from its top) / 50%, never below zero."""
    x = np.cumprod(1 + e + f)
    fall = 1 - x / np.maximum.accumulate(x)
    return np.maximum(0.0, 1 - fall[ends] / 0.5)


def faber_vol(e, f, ends):
    return faber(e, f, ends) * vol(e, f, ends)


def daily_average(e, f, n=200):
    """Gayed and Bilello 2016: in while the index closes above the mean of its last 200 days, looked at every day."""
    x = np.cumprod(1 + e + f)
    c = np.concatenate([[0.0], np.cumsum(x)])
    out = np.ones(len(x))
    i = np.arange(n - 1, len(x))
    out[i] = x[i] > (c[i + 1] - c[i + 1 - n]) / n
    return out


MONTHLY = {"vol": vol, "variance": variance, "faber": faber, "momentum": momentum, "two_speeds": two_speeds,
           "cushion": cushion, "faber_vol": faber_vol}
RULES = list(MONTHLY) + ["average200"]


def exposure(rule, e, f, d):
    """Exposure held each day: decided at a close, held from the next day."""
    if rule == "hold":
        return np.ones(len(e))
    if rule == "average200":
        w = daily_average(e, f)
    else:
        ends = month_ends(d)
        level = MONTHLY[rule](e, f, ends)
        which = np.searchsorted(ends, np.arange(len(e)))              # month of each day
        w = np.where(which > 0, level[np.maximum(which - 1, 0)], 1.0)
        return w
    return np.concatenate([[1.0], w[:-1]])


def net(rule, e, f, d, cost=COST, size=1.0, spread=SPREAD):
    """Daily excess return: exposure x market excess, less the charge on every change, less `spread` a year on what is
    borrowed above one."""
    w = size * exposure(rule, e, f, d)
    return w * e - cost * np.abs(np.diff(w, prepend=w[0])) - np.maximum(w - 1, 0) * spread / DAYS


# ---- reading ------------------------------------------------------------------------------------------------------
def sums(x, d, months):
    """Per month of `months`: number of days, sum and sum of squares."""
    pos = {m: i for i, m in enumerate(months)}
    k = np.array([pos.get(m, -1) for m in d // 100])
    out = np.zeros((3, len(months)))
    for a, v in enumerate((np.ones(len(x)), x, x * x)):
        np.add.at(out[a], k[k >= 0], v[k >= 0])
    return out


def sharpe(s, count):
    n, a, b = (count @ s.T).T
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(n > 250, a / n / np.sqrt(b / n - (a / n) ** 2) * math.sqrt(DAYS), np.nan)


def contest(markets, first, last, cost=COST, rules=RULES):
    """{rule: judged gain}: mean over markets of (Sharpe of the rule - Sharpe of holding), from month `first` (one per
    market) to `last`. Every rule has seen all the earlier days of its market; the first 12 months of a market only
    start the rules."""
    begin = {n: max(first[n], sorted(set(d // 100))[12]) for n, (d, e, f) in markets.items()}
    start = min(begin.values())
    months = np.array([y * 100 + k for y in range(start // 100, last // 100 + 1) for k in range(1, 13) if start <= y * 100 + k <= last])
    data = {n: {r: sums(net(r, e, f, d, cost)[d // 100 >= begin[n]], d[d // 100 >= begin[n]], months) for r in ["hold", *rules]}
            for n, (d, e, f) in markets.items()}
    count, one, out = draws(len(months)), np.ones((1, len(months))), {}
    for r in rules:
        gain = lambda c: np.nanmean([sharpe(v[r], c) - sharpe(v["hold"], c) for v in data.values()], axis=0)
        out[r] = {**judge(gain(one)[0], gain(count), len(months)), **without_a_year(gain, (months // 100) * 12 + months % 100 - 1)}
        out[r]["by_market"] = {n: float(sharpe(v[r], one)[0] - sharpe(v["hold"], one)[0]) for n, v in data.items()}
        out[r]["held"] = {n: float(exposure(r, e, f, d)[d // 100 >= begin[n]].mean()) for n, (d, e, f) in markets.items()}
    out["_hold"] = {n: float(sharpe(v["hold"], one)[0]) for n, v in data.items()}
    return out


def from_month(markets, us, rest):
    return {n: us if n == "United States" else rest for n in markets}


def decide(markets, cost=COST):
    first = contest({"United States": markets["United States"]}, {"United States": 0}, SPLIT - 1, cost)
    second = contest(markets, from_month(markets, SPLIT, 0), LAST, cost)
    name = pick(first)
    return dict(pick=name, word=word(second[name]) if name else "NO RULE", first=first, second=second)


def word(s):
    return "HOLDING STAYS" if s["high"] <= SMALL else "RULE WINS" if s["p"] <= 0.05 else "OPEN"


def describe(rule, e, f, d, lo, hi, **kw):
    """Yearly growth, volatility, deepest fall, share of days up and mean a day (bp) of cash + the rule's excess."""
    k = (d // 100 >= lo) & (d // 100 <= hi)
    x = net(rule, e, f, d, **kw)[k] + f[k]
    v = np.cumprod(1 + x)
    n = len(set(d[k] // 100)) / 12                                    # years
    a = 1e4 / 365.25 / n                                              # a sum over the window -> bp per calendar day
    month = np.array([np.prod(1 + g) - 1 for g in np.split(x, np.flatnonzero(np.diff(d[k] // 100)) + 1)])
    gains = np.sort(month)[::-1]
    return dict(growth=float(v[-1] ** (1 / n) - 1), cash=float(np.prod(1 + f[k]) ** (1 / n) - 1), vol=float(x.std() * math.sqrt(DAYS)),
                fall=float((1 - v / np.maximum.accumulate(np.concatenate([[1.0], v]))[1:]).max()), bp=float(x.sum() * a),
                bp_over_bill=float((x - f[k]).sum() * a), se_bp=float(x.std() * math.sqrt(len(x)) * a), days_up=float((x > 0).mean()),
                skew_month=float(((month - month.mean()) ** 3).mean() / month.std() ** 3), best_month=float(gains[0]),
                worst_month=float(gains[-1]), months_up=float((month > 0).mean()), years=round(n, 1))


# ---- made-up markets ----------------------------------------------------------------------------------------------
def world(kind, seed):
    """Four markets with a shared part, moving volatility and fat tails; premium 6% a year. fair: the premium moves with
    the variance, so nothing beats holding; plain: constant premium, so that holding less in wild times is worth
    something; trend: plain and a slow part of the mean (half-life 8 months, yearly size 15%)."""
    rng = np.random.default_rng(seed)
    days = [y * 10000 + m * 100 + k for y in range(1926, 2027) for m in range(1, 13) for k in range(1, 22)]
    d = np.array([x for x in days if 19260700 < x < 20260999])
    T, h = len(d), np.zeros(len(d))
    for t in range(1, T):
        h[t] = 0.99 * h[t - 1] + rng.normal(0, 0.08)
    shared = rng.standard_t(4, T) / math.sqrt(2)
    out = {}
    for name in FILES:
        x = (0.8 * shared + 0.6 * rng.standard_t(4, T) / math.sqrt(2)) * np.exp(h) * 0.16 / math.sqrt(DAYS) / math.exp(0.16)
        mu = 0.06 / DAYS * (np.exp(2 * h) / np.exp(2 * h).mean() if kind == "fair" else np.ones(T))
        if kind == "trend":
            a, slow = 0.5 ** (1 / 168), np.zeros(T)
            z = rng.normal(0, 0.15 / DAYS * math.sqrt(1 - a * a), T)
            for t in range(1, T):
                slow[t] = a * slow[t - 1] + z[t]
            mu += slow
        k = d >= (0 if name == "United States" else 19900700)
        out[name] = (d[k], (x + mu)[k], np.full(int(k.sum()), 0.03 / DAYS))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("run", "worlds"))
    ap.add_argument("--data"), ap.add_argument("--out"), ap.add_argument("--worlds", type=int, default=20)
    ap.add_argument("--kind", default="fair")
    a = ap.parse_args(argv)
    if a.command == "worlds":
        words = {}
        for seed in range(a.worlds):
            r = decide(world(a.kind, seed))
            words[r["word"]] = words.get(r["word"], 0) + 1
            print(a.kind, seed, r["pick"], r["word"],
                  {k: round(r["second"][r["pick"]][k], 3) for k in ("gain", "se")} if r["pick"] else {}, flush=True)
            if a.out:
                with open(a.out, "a") as f:
                    f.write(json.dumps(dict(kind=a.kind, seed=seed, res=r)) + "\n")
        print(a.kind, words)
        return 0
    from lab.prereg import verify
    print("PREREG", verify(PREREG))
    check_inputs(PREREG, {"french": a.data})
    markets = {n: load(a.data, n) for n in FILES}
    res = decide(markets)
    print("chosen on the United States 1927-1999:", res["pick"], "->", res["word"])
    show = lambda y: " ".join(f"{n[:6]} {v:+.2f}" for n, v in y["by_market"].items())
    for r in RULES:
        x, y = res["first"][r], res["second"][r]
        print(f"{r:11s} first {x['gain']:+.3f} (t {x['t']:+.1f})  second {y['gain']:+.3f} (t {y['t']:+.1f}, se {y['se']:.3f}, "
              f"{y['least']:+.3f} without {y['least_without']})  {show(y)}  held {np.mean(list(y['held'].values())):.0%}")
    print("holding:", res["first"]["_hold"], res["second"]["_hold"])
    for name, (lo, hi) in {"1991_1999": (0, 199912), "2000_2012": (SPLIT, 201212), "2013_2026": (201301, LAST), "2000_2026": (SPLIT, LAST)}.items():
        part = {n: m for n, m in markets.items() if n != "United States"} if lo == 0 else markets
        res[name] = contest(part, {n: lo for n in part}, hi)
        print(name, ", ".join(f"{r} {res[name][r]['gain']:+.2f} (t {res[name][r]['t']:+.1f})" for r in RULES))
    res["free"], res["dear"] = decide(markets, 0.0), decide(markets, 0.003)
    print("free", res["free"]["pick"], res["free"]["word"], "| dear", res["dear"]["pick"], res["dear"]["word"])
    res["books"] = {}
    for n, m in markets.items():
        lo = sorted(set(m[0] // 100))[12]
        windows = {"all": (lo, LAST), "from_1991_07": (199107, LAST), "from_2000": (SPLIT, LAST), "from_2013": (201301, LAST)}
        for lab, (x, y) in windows.items():
            for rule in ("hold", *RULES):
                res["books"][f"{n}|{rule}|{lab}"] = describe(rule, m[1], m[2], m[0], x, y)
            for rule in ("hold", "average200", "faber"):
                res["books"][f"{n}|2x {rule}|{lab}"] = describe(rule, m[1], m[2], m[0], x, y, size=2.0)
    for k, b in res["books"].items():
        print(f"{k:42s} growth {b['growth']:+.1%} bill {b['cash']:.1%} vol {b['vol']:.1%} fall {b['fall']:.0%} over the bill "
              f"{b['bp_over_bill']:+.2f} bp a calendar day (se {b['se_bp']:.2f}) days up {b['days_up']:.0%} months up {b['months_up']:.0%} "
              f"skew {b['skew_month']:+.1f} best {b['best_month']:+.0%} worst {b['worst_month']:+.0%}")
    four = [res["books"][f"{n}|hold|from_1991_07"]["bp_over_bill"] for n in FILES]
    print("holding since July 1991, mean of the four markets, over the bill:", round(float(np.mean(four)), 2), "bp a calendar day")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "decision.json").write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
