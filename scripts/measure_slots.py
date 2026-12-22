"""SLOT1 (docs/reviews/open_questions.md): R275's carry rule with 3, 5, 10 and 20 slots, net per unit of capital and the
growth-optimal stake when venues can fail (scripts/stake_kelly.py). Seen windows, no new rule.

usage: python scripts/measure_slots.py pair A B OUT_DIR     (writes A+B.csv: day, net at 1x/2x/3x for each slot count)
       python scripts/measure_slots.py read OUT_DIR"""
import math
import sys
import tomllib
from pathlib import Path

import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import xfund_v2 as v2  # noqa: E402
from lab.events import clustered_t  # noqa: E402
from scripts import run_carry_band as rb  # noqa: E402
from scripts import stake_kelly as sk  # noqa: E402

SLOTS = (3, 5, 10, 20)


def daily(u, vset, slots=SLOTS):
    """Net per unit of book capital (two legs, 1x) by day: columns K<slots>_<cost>."""
    out, first = {}, v2.window_start(u, vset, 14)
    for k in slots:
        rows, _ = v2.replay(u, v2.Book(vset, 14, 0.05, k), first)
        for name, c in zip(("1x", "2x", "3x"), rb.COSTS):
            out[f"K{k}_{name}"] = v2.net(rows, k, c).to_numpy()
    return pd.DataFrame(out, index=pd.to_datetime(u.t0 + rows.day.to_numpy() * 86_400_000, unit="ms"))


def month_t(d):
    d = d.dropna()
    _, mu, t = clustered_t(d.to_numpy(), (d.index.year * 12 + d.index.month).to_numpy())
    return mu * 1e4, t, float(student.ppf(0.975, d.index.to_period("M").nunique() - 1))


def stake(net, venues, edge=1.0):
    """(growth-optimal share of wealth, its yearly growth over cash in %) for a book split evenly over two venues."""
    m, s = net.mean() * 365 * edge, net.std() * math.sqrt(365)
    lam = {v: sk.LAM_ADJUSTED.get(v, sk.LAM_VENUE["binance"]) for v in venues}
    phi, g = sk.best(1.0, m, s, lam, {v: 0.5 for v in venues}, sk.RECOVERY)
    return phi, 100 * (g - sk.R_CASH)


def main(argv):
    if argv[0] == "pair":
        a, b, out = argv[1:4]
        spec = tomllib.loads(rb.SPEC.read_text())
        spec["symbols"] = rb.SYMBOLS
        u = rb.loader.load(spec, v2, {a, b})
        daily(u, [u.names.index(a), u.names.index(b)]).to_csv(Path(out) / f"{a}+{b}.csv", index_label="date")
        return
    t = {f.stem: pd.read_csv(f, index_col="date", parse_dates=True) for f in sorted(Path(argv[1]).glob("*+*.csv"))}
    for c in ("2x", "3x"):
        print(f"\nnet at {c}, bp a day | sd a day | worst month bp | stake share at the measured edge, at half of it")
        for p, d in t.items():
            line = []
            for k in SLOTS:
                x = d[f"K{k}_{c}"]
                w = x.groupby(x.index.to_period("M")).sum().min() * 1e4
                line.append(f"K{k}: {x.mean() * 1e4:5.2f} |{x.std() * 1e4:4.0f} |{w:5.0f} | "
                            f"{stake(x, p.split('+'))[0]:.2f} {stake(x, p.split('+'), 0.5)[0]:.2f}")
            print(f"{p:20} {len(d):5} days  " + "   ".join(line))
        for k in (3, 5, 10):
            g = pd.concat({p: d[f"K{k}_{c}"] - d[f"K20_{c}"] for p, d in t.items()}, axis=1)
            mu, ts, crit = month_t(g.mean(axis=1))
            print(f"  K{k} - K20: {mu:+.2f} bp/day, t {ts:.2f} (needs {crit:.2f}), above 0 on {(g.mean() > 0).sum()} of "
                  f"{g.shape[1]} pairs; by year " + " ".join(f"{y}:{v * 1e4:+.1f}" for y, v in
                                                            g.mean(axis=1).groupby(g.index.year).mean().items()))


if __name__ == "__main__":
    main(sys.argv[1:])
