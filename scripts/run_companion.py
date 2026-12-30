"""R1442: once a strategy pays, which second one should be held with it? Three ways to choose the companion, on published strategies.
Protocol: experiments/companion_v1/PREREG.md.

usage: python scripts/run_companion.py learn     American strategies (Open Source Asset Pricing), read before the page
       python scripts/run_companion.py read      the same choices outside America (Global Factor Data), once"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
KNOWN, AFTER, LEAST = 60, 36, .3                 # months known, months after, yearly Sharpe that makes a strategy worth holding
WAYS = ("opposite", "covers", "together", "alone best", "random")


def cell(x, n=KNOWN, least=LEAST):
    """x: months x strategies, no gap. For each strategy that paid over the first n months: its companion by each way, both held at the
    same past swing. Returns the mean over strategies of the yearly Sharpe afterwards, of the link before and after, and of the bad months."""
    p, f = x[:n], x[n:]; s = p.std(0, ddof=1); use = np.isfinite(s) & (s > 0); p, f = p[:, use] / s[use], f[:, use] / s[use]
    m, c = p.mean(0), np.corrcoef(p.T); good = np.flatnonzero(m * 12 ** .5 > least); out = []
    if len(good) < 10: return None
    year = lambda v: v.mean(0) / v.std(0, ddof=1) * 12 ** .5
    for i in good:
        j = good[good != i]; bad = p[:, i] <= np.quantile(p[:, i], .1); low = f[:, i] <= np.quantile(f[:, i], .1)
        pick = {"opposite": j[c[i, j].argmin()], "covers": j[p[bad][:, j].mean(0).argmax()], "together": j[((m[i] + m[j]) / np.sqrt(2 + 2 * c[i, j])).argmax()], "alone best": j[m[j].argmax()]}
        after = lambda k: np.corrcoef(f[:, i], f[:, k])[0, 1]
        r = {w: (year(f[:, i] + f[:, k]), (f[low, i].mean() + f[low, k].mean()) / 2, c[i, k], after(k)) for w, k in pick.items()}
        both = f[:, [i]] + f[:, j]; r["random"] = (year(both).mean(), (f[low, i].mean() + f[low][:, j].mean()) / 2, c[i, j].mean(), np.mean([after(k) for k in j]))
        r["one"] = (year(f[:, i]), f[low, i].mean(), np.nan, np.nan); r["all"] = (year(f[:, good].sum(1)), f[low][:, good].mean(), np.nan, np.nan); out.append(r)
    return pd.DataFrame({w: np.mean([r[w] for r in out], axis=0) for w in out[0]}, index=["sharpe", "bad months", "link before", "link after"]).assign(n=len(good))


def cells(tables, years):
    """tables: {place: months x strategies, index year * 12 + month - 1}. One cell a place and a start."""
    out = {}
    for place, t in tables.items():
        for y in years:
            w = t[(t.index >= y * 12) & (t.index < y * 12 + KNOWN + AFTER)]
            if len(w) < KNOWN + AFTER: continue
            r = cell(w.dropna(axis=1).to_numpy(float))
            if r is not None: out[place, y] = r
    return out


def judge(got):
    """The four contrasts of the page. Places read in the same years count as one observation: t over the starts."""
    s = pd.DataFrame({k: v.loc["sharpe"] for k, v in got.items()}).T; y = s.groupby(level=1).mean(); lines, words = [], {}
    for name, a, b, yes, no in (("A", "together", "opposite", "GOOD FIRST", "OPPOSITE FIRST"), ("B", "opposite", "random", "OPPOSITE BEATS CHANCE", "OPPOSITE HURTS"), ("C", "all", "together", "HOLD ALL", "HOLD THE PAIR"), ("D", "together", "alone best", "THE LINK HELPS", "THE LINK MISLEADS")):
        d = y[a] - y[b]; t = d.mean() / (d.std(ddof=1) / len(d) ** .5); words[name] = yes if t >= 2.5 else no if t <= -2.5 else "UNDECIDED"
        lines.append(f"{name}: {a} less {b}: {d.mean():+.2f} of yearly Sharpe (t {t:+.2f}, {len(d)} starts, {(d > 0).sum()} above zero) -> {words[name]}")
    a = sum(got.values()) / len(got)
    return "\n".join([f"{len(got)} cells, {len(y)} starts, {a.n.mean():.0f} strategies a cell", a.drop(columns="n").round(2).to_string(), *lines, "by start, Sharpe after:", y.drop(columns="n").round(2).to_string()]), words


def america():
    x = pd.read_parquet(ROOT / "data/osap_202610/PredictorLSretWide.parquet"); d = pd.to_datetime(x["date"]); x = x.drop(columns="date"); x.index = d.dt.year * 12 + d.dt.month - 1
    return {"America": x}


def main(what):
    if what == "learn":
        print(judge(cells(america(), range(1965, 2018, 3)))[0]); return
    import freeze_lane
    lane = ROOT / "experiments/companion_v1"; done = lane / "results/read.txt"
    if done.exists(): raise SystemExit("already read")
    if (lane / "PREREG.sha256").read_text().split()[0] != freeze_lane.sha(lane / "PREREG.md"): raise SystemExit("page changed")
    import run_world_rules as W
    t = W.load(ROOT / "data/jkp_202612"); t.pop(W.HOME)
    text, words = judge(cells(t, range(1988, 2018, 3))); done.write_text(text + "\n" + json.dumps(words) + "\n"); print(text, words)


if __name__ == "__main__":
    main(sys.argv[1])
