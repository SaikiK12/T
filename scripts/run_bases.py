"""R1443: is a rule that rests on several bases more likely to go on winning? On published strategies outside America (A), and on the
lab's own tests, those that failed included (B, C). Protocol: experiments/bases_v1/PREREG.md.

usage: python scripts/run_bases.py learn     A's choices on American strategies, read before the page
       python scripts/run_bases.py read      A, B and C, once; then the chance given to each live lane"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
LANE = ROOT / "experiments/bases_v1"
KNOWN, AFTER, YEARS = 60, 36, range(1991, 2019, 3)
OUTSIDE, INSIDE = ["payer", "record", "elsewhere"], ["seen", "thick", "plain", "lately"]     # what does not come from the rule's own gains; what does


def tstat(v):
    return v.mean() / v.std() * v.count() ** .5


def cell(place, tables, first):
    """One place, one start: for each strategy the t of its 60 known months here, of its months before them here, of the same 60 months
    in the mean of the other places; their sum over the root of their number; what came after."""
    x = tables[place]; w = x[(x.index >= first) & (x.index < first + KNOWN + AFTER)].dropna(axis=1)
    if len(w) < KNOWN + AFTER or w.shape[1] < 30: return None
    p, f, past = w[:KNOWN], w[KNOWN:], x.loc[x.index < first, w.columns]
    others = [t.reindex(index=p.index, columns=w.columns) for k, t in tables.items() if k != place]
    others = [(o / o.std()).loc[:, o.count() == KNOWN].reindex(columns=w.columns) for o in others]
    away = pd.concat(others).groupby(level=0).mean() if others else p * np.nan
    d = pd.DataFrame({"own": tstat(p), "before": tstat(past).where(past.count() >= 36), "elsewhere": tstat(away)})
    b = d[["own", "before", "elsewhere"]]; d["several"] = b.sum(axis=1) / b.notna().sum(axis=1) ** .5; d["bases"] = (b >= 2).sum(axis=1)
    return d.assign(after=f.mean() / f.std(ddof=1) * 12 ** .5, win=(f.mean() > 0).astype(float), place=place, start=first // 12)


def third(d, by):
    return d.nlargest(len(d) // 3, by).after.mean()


def published(tables, years, leave=()):
    """A: in each cell the third with the best sum of bases, less the third with the best t of its own 60 months. t over the starts.
    `leave`: places that serve only as an elsewhere."""
    got = [c for p in tables if p not in leave for y in years if (c := cell(p, tables, y * 12)) is not None]; d = pd.concat(got)
    r = pd.DataFrame([{"start": g.start.iloc[0], "everything": g.after.mean(), **{k: third(g.fillna(0), k) for k in ("own", "before", "elsewhere", "several")}} for g in got]).groupby("start").mean()
    q = r.several - r.own; t = q.mean() / (q.std(ddof=1) / len(q) ** .5); word = "SEVERAL BEAT ONE" if t >= 2.5 else "ONE BEATS SEVERAL" if t <= -2.5 else "UNDECIDED"
    table = d.groupby("bases").agg(cases=("win", "size"), won_after=("win", "mean"), sharpe_after=("after", "mean")).round(2)
    return "\n".join([f"{len(got)} cells, {len(r)} starts, {len(d)} cases", "yearly Sharpe afterwards of the third chosen by: " + ", ".join(f"{k} {v:.2f}" for k, v in r.mean().items()),
                      f"A: several less own {q.mean():+.2f} (t {t:+.2f}, {(q > 0).sum()} starts of {len(q)}) -> {word}", "by number of bases with t of 2 or more:", table.to_string(), "by start:", r.round(2).to_string()]), word


def pages(folder=LANE):
    """The blind answers: a page read by both readers counts for their mean."""
    a = pd.read_csv(folder / "answers.csv").groupby("page").mean(numeric_only=True); a["count"], a["outside"], a["inside"] = a[OUTSIDE + INSIDE].sum(axis=1), a[OUTSIDE].sum(axis=1), a[INSIDE].sum(axis=1); return a


def link(x, y, given=None):
    """Rank correlation of x and y, held at the same rank of `given` when there is one."""
    r = pd.DataFrame({"x": x, "y": y} | ({} if given is None else {"g": given})).rank()
    c = r.corr().to_numpy()
    return c[0, 1] if given is None else (c[0, 1] - c[0, 2] * c[1, 2]) / ((1 - c[0, 2] ** 2) * (1 - c[1, 2] ** 2)) ** .5


def drawn(d, stat, n=2000, seed=1443):
    """Families x weeks drawn again, each with all its pages: two tests of a same week and family are not two proofs."""
    g = [x for _, x in d.groupby("group")]; r = np.random.default_rng(seed)
    return np.quantile([stat(pd.concat([g[i] for i in r.integers(0, len(g), len(g))])) for _ in range(n)], [.05, .95])


def curve(count, won):
    """Chance of a t of 2 or more as a function of the count: logistic, pulled towards the plain share by two made-up pages at each end."""
    x = np.r_[count, 0, 0, 7, 7].astype(float); y = np.r_[won, [won.mean()] * 4].astype(float); X = np.c_[np.ones(len(x)), x]; b = np.zeros(2)
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ b)); b += np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]), X.T @ (y - p))
    return lambda k: 1 / (1 + np.exp(-(b[0] + b[1] * np.asarray(k, float))))


def ours(folder=LANE, n=2000):
    a = pages(folder); o = pd.read_csv(folder / "outcomes.csv").set_index("page"); d = a.join(o, how="inner"); d["won"] = (d.t >= 2).astype(float); out, words = [], {}
    for name, stat, yes, no in (("B", lambda v: link(v["count"], v.t), "THE COUNT TELLS", "THE COUNT MISLEADS"), ("C", lambda v: link(v.outside, v.t, v.inside), "OUTSIDE BASES ADD", "OUTSIDE BASES MISLEAD")):
        low, up = drawn(d, stat, n); words[name] = yes if low > 0 else no if up < 0 else "UNDECIDED"; out.append(f"{name}: rank link {stat(d):+.2f} (bounds {low:+.2f} to {up:+.2f}) -> {words[name]}")
    d["three"] = pd.cut(d["count"], [-1, 2, 4, 7], labels=["0-2", "2.5-4", "4.5-7"])
    out += [f"{len(d)} tests, {d.group.nunique()} groups, {d.won.mean():.0%} with a t of 2 or more", d.groupby("three", observed=False).agg(tests=("won", "size"), won=("won", "mean"), middle_t=("t", "median")).round(2).to_string(),
            "each base alone (share with a t of 2 or more, with it and without; no word):"] + [f"  {b}: {d.won[d[b] >= .5].mean():.0%} of {(d[b] >= .5).sum()}, {d.won[d[b] < .5].mean():.0%} of {(d[b] < .5).sum()}" for b in OUTSIDE + INSIDE]
    p = curve(d["count"], d.won); live = a[~a.index.isin(o.index)]
    return "\n".join(out), words, pd.DataFrame({"count": live["count"], "chance": p(live["count"]).round(3)}).sort_index(), d


def main(what):
    import run_companion
    if what == "learn":
        print(published(run_companion.america(), range(1965, 2018, 3))[0]); return
    import freeze_lane
    import run_world_rules as W
    done = LANE / "results/read.txt"
    if done.exists(): raise SystemExit("already read")
    if (LANE / "PREREG.sha256").read_text().split()[0] != freeze_lane.sha(LANE / "PREREG.md"): raise SystemExit("page changed")
    text, a = published(W.load(ROOT / "data/jkp_202612"), YEARS, (W.HOME,)); more, words, live, _ = ours(); done.write_text("\n".join([text, "", more, json.dumps({"A": a} | words)]) + "\n"); live.to_csv(LANE / "results/live.csv"); print(done.read_text(), live.to_string())


if __name__ == "__main__":
    main(sys.argv[1])
