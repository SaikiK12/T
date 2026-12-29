"""After R1439's read: its rule at a steady 300 ms on Bitcoin, 1 April to 31 August 2026. These days were opened by R1437 for another question (orders far from the price, ten lots); this rule was never replayed on them.
Written before the look: about +1 dollar a day, 8 chances in 10 to be above zero.  usage: python experiments/people_patient_v1/results/spring.py [SECONDS of copy]"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R / "scripts"), str(R)]
import run_people_fwd as w  # noqa: E402

g, n = w.g, w.n; JOBS = [(c, d, f, R / "data/binance_ms3") for c, f in (("BTC", g.AUTUMN), ("ETH", g.DATA)) for d in g.SPRING]


def one(j):
    c, d, folder, _ = j; x, b, m = n.day(c, d, folder); o = {"coin": c, "day": d, "people": x[x.kind == "RPI"].usd.sum(), "nomark": n.holes(c, d, folder)}
    f = g.play(x, b, m); o["price 0 to 1 s old"] = g.money(f, b, m)[0]; o["n"] = len(f)
    for a in (300, 500, 1000): f = w.play(x, b, w.fair(j, x, b, m, a)); o[f"{a} ms"] = g.money(f, b, m)[0]; o["n"] = len(f) if a == 300 else o["n"]
    o["300 ms, hedge at 5 bp"] = g.money(w.play(x, b, w.fair(j, x, b, m)), b, m, hedge=5.0)[0]; return o


if __name__ == "__main__":
    full = w.ticks(JOBS, float(sys.argv[1])) if len(sys.argv) > 1 else sum(len(z[2]) for z in map(w.missing, JOBS)) == 0
    with ProcessPoolExecutor(3) as p: a = pd.DataFrame(p.map(one, JOBS, chunksize=6))
    for name, q in (("Bitcoin", a[a.coin == "BTC"].set_index("day").drop(columns="coin")), ("Ether (already in the table by age, April to December together)", a[a.coin == "ETH"].set_index("day").drop(columns="coin")), ("Both", a.drop(columns="coin").groupby("day").sum())):
        print(f"== {name}, 1 April to 31 August 2026, {len(q)} days, copy of Binance {'whole' if full else 'NOT WHOLE'}, {q.n.sum()} services at 300 ms, people {q.people.mean() / 1e6:.1f} million dollars a day, days without a mark for over an hour {(q.nomark > 60).sum()}")
        for k in [k for k in q if k not in ("people", "nomark", "n")]: v = q[k]; print(f"{k}: {v.mean():+.2f} dollars a day, t {g.stat(v)[1]:+.2f}, days won {(v > 0).mean():.0%}, worst {v.min():+.1f}, best {v.max():+.1f}, without the five best {(v.sum() - v.nlargest(5).sum()) / len(v):+.2f} | by month " + " ".join(f"{x:+.0f}" for x in v.groupby(v.index.str[:7]).sum()))
