#!/usr/bin/env python3
"""R580, after the read (it decides nothing): is the gain more than the luck of how the marks fall on the factors, do the two
marks say the same thing, and what does a backtest's Sharpe leave later. Writes experiments/world_rules_v1/results/posthoc.json."""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_rulebook as R  # noqa: E402
import run_world_rules as W  # noqa: E402


def table(world, when, theme):
    """One row per factor and region: yearly gain over the others live (mean 0 in a region), yearly Sharpe, the marks."""
    rows = []
    for block, strats in world.items():
        x, used = W.live(strats, when)
        above, sharpe = R.mean_by_strategy(R.against_others(x))[0], R.sharpe(x)[0]
        for s, a, y in zip(used, above, sharpe):
            rows.append(dict(block=block, name=s["name"], theme=theme.get(s["name"], "none"), pub=s["pub"], above=a, sharpe=y, trust=s["t"], then=s["mu"] / s["sd"] * R.Y,
                             abroad=W.record_elsewhere(world, block, s["name"], s["pub"]) if block != W.HOME else np.nan))
    return pd.DataFrame(rows)


def gain(d, mark):
    """The runner's slope, mean of the foreign regions, from the table."""
    each = []
    for _, g in d[d["block"] != W.HOME].groupby("block"):
        g = g[g[mark].notna()]
        z = W.ladder(g[mark].to_numpy())
        each.append(z @ g["above"].to_numpy() / (z @ z))
    return float(np.mean(each))


def moved(d, mark, order, names):
    """The same marks on other factors: factor names[i] takes the mark of names[order[i]], the same in every region."""
    taken = dict(zip(names, np.asarray(names)[order]))
    m = d.set_index(["block", "name"])[mark]
    return d.assign(moved=[m.get((b, taken[n]), np.nan) for b, n in zip(d["block"], d["name"])])


def main():
    warnings.filterwarnings("ignore")
    data = ROOT / "data" / "jkp_202612"
    theme = dict(pd.read_csv(data / W.THEMES)[["characteristic", "cluster"]].itertuples(index=False))
    world, out, rng = W.strategies(W.load(data), W.papers(data / W.PAPERS)), {}, np.random.default_rng(580)
    for period, when in {"since_2013": W.WHEN, "to_2012": W.BEFORE}.items():
        d = table(world, when, theme)
        far = d[d["block"] != W.HOME]
        names = list(d.drop_duplicates("name").sort_values(["theme", "name"])["name"])          # cousins side by side
        res = {}
        for mark in ("abroad", "trust"):
            real = gain(d, mark)
            any_order = np.array([gain(moved(d, mark, rng.permutation(len(names)), names), "moved") for _ in range(1000)])
            turned = np.array([gain(moved(d, mark, np.roll(np.arange(len(names)), k), names), "moved") for k in range(1, len(names))])
            rank = far.groupby("block")[mark].rank(pct=True)
            thirds = [far[(rank > lo) & (rank <= lo + 1 / 3)].groupby("block")["sharpe"].mean().mean() for lo in (2 / 3, 1 / 3, 0)]
            res[mark] = dict(gain=real, shuffled_sd=any_order.std(), shuffled_above=int((any_order >= real).sum()), of=1000,
                             turned_sd=turned.std(), turned_mean=turned.mean(), turned_above=int((turned >= real).sum()), turns=len(turned),
                             live_sharpe_best_middle_worst_third=thirds)
        both = far[far["abroad"].notna()].copy()
        for mark in ("abroad", "trust"):
            both["z_" + mark] = both.groupby("block")[mark].transform(lambda v: W.ladder(v.to_numpy()))
        link, joint = [], []
        for _, g in both.groupby("block"):
            z = g[["z_abroad", "z_trust"]].to_numpy()
            link.append(np.corrcoef(z.T)[0, 1]), joint.append(np.linalg.lstsq(np.c_[np.ones(len(g)), z], g["above"], rcond=None)[0][1:])
        # each theme of factors drawn whole, with replacement: the error of the pair of slopes and of the line
        label, line, draws = sorted(far["theme"].unique()), [], []
        fit = lambda t: np.mean([np.polyfit(g["then"], g["sharpe"], 1) for _, g in t.groupby("block")], axis=0)
        slopes = lambda t: np.mean([np.linalg.lstsq(np.c_[np.ones(len(g)), g[["z_abroad", "z_trust"]]], g["above"], rcond=None)[0][1:]
                                    for _, g in t.groupby("block")], axis=0)
        for _ in range(1000):
            pick = rng.choice(label, len(label))
            line.append(fit(pd.concat([far[far["theme"] == t] for t in pick])))
            draws.append(slopes(pd.concat([both[both["theme"] == t] for t in pick])))
        home = d[d["block"] == W.HOME]
        res["both"] = dict(rank_link=float(np.mean(link)), together=np.mean(joint, axis=0).tolist(), se_themes=np.std(draws, axis=0).tolist())
        res["later_sharpe_line"] = dict(abroad_slope_start=fit(far).tolist(), se_themes=np.std(line, axis=0).tolist(),
                                        home_slope_start=np.polyfit(home["then"], home["sharpe"], 1).tolist(),
                                        then=dict(least=float(home["then"].min()), middle=float(home["then"].median()), most=float(home["then"].max())))
        res["by_age_of_paper"] = {k: {m: gain(d[sel], m) for m in ("abroad", "trust")} for k, sel in
                                  {"to 2000": d["pub"] <= 2000, "after 2000": d["pub"] > 2000}.items()}
        out[period] = res
    (ROOT / "experiments" / "world_rules_v1" / "results" / "posthoc.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
