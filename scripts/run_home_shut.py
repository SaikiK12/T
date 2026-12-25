"""R1420: the main week-end bet (R1416) without the contracts whose home market trades while the bet is open, or whose outside price does not come back during it.
Protocol: experiments/home_shut_fwd/PREREG.md. Reads R530's journal once, on the week-ends of R1416's last word; fetches nothing.

usage: python scripts/run_home_shut.py design    the week-ends already read and the power beside R1416
       python scripts/run_home_shut.py look      the answer, once R1416 has written its last word"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_weekend_size as size                                                  # noqa: E402
import run_xyzbal_fwd2 as main                                                   # noqa: E402

LANE = ROOT / "experiments/home_shut_fwd"
ASIA = {"KORU", "EWY", "SKHY", "DRAM", "EWJ", "EWT", "TSM", "UMC", "BABA", "KSTR"}  # Seoul, Tokyo, Taipei, Hong Kong or Shanghai trade between the bet's entry and its exit
LATE = {"LYTE", "TWST"}                                                          # no outside price before Monday 04:00 New York since 11 December 2026
ENOUGH, LEVEL = 12, .02


def word(net):
    if len(net) < ENOUGH or np.mean(net) <= 0:
        return "NULL"
    return "PASS" if size.tstat(net) >= student.ppf(1 - LEVEL, len(net) - 1) else "NULL"


def kept(t):
    return t[~t.coin.str.split(":").str[-1].isin(ASIA | LATE)]


def line(name, w):
    e, a = w["equal"], w.acc_equal
    return (f"{name}: {len(w)} week-ends, {e.mean():+.1f} bp of the gross after costs (t {size.tstat(e):+.2f}, deviation {e.std():.0f}); "
            f"a small account {a.mean():+.0f} bp of the capital a week-end (deviation {a.std():.0f}, worst {a.min():+.0f}, best {a.max():+.0f})")


def look(journal, parent, lane):
    out, said = Path(lane) / "results/read.txt", Path(parent) / "results/word.txt"
    if out.exists():
        sys.exit("already read")
    if not said.exists():
        sys.exit("R1416 has not given its last word")
    first = said.read_text().splitlines()[0]
    n = int(re.match(r"word at (\d+): (PASS|NULL)\b", first)[1])
    w = main.scored(journal)
    ok = w[w.status == "ok"][:n]
    t = pd.read_csv(Path(journal) / "trades.csv").rename(columns={"net_1x": "net"})
    t["friday"] = t.friday.astype(str).str[:10]
    t = t[t.friday.isin(ok.friday)]
    a, b = size.weekends(t), size.weekends(kept(t))
    if len(ok) != n or list(a.index) != list(ok.friday) or not np.allclose(a["equal"], ok.net_1x.astype(float), rtol=0, atol=1e-6):
        sys.exit("the trades do not give back R1416's net on each week-end")
    text = [f"word: {word(b['equal'])}", "R1416: " + first, line("all contracts", a), line("home market shut", b)]
    o = main.opening(parent)
    net = b["equal"][b.index >= o].to_numpy() if o else []
    text.append("since the public opening: " + (main.line(net, o) if len(net) else "none"))
    text += [f"  {f} all {a['equal'][f]:+.1f}, home market shut {b['equal'].get(f, float('nan')):+.1f}" for f in a.index]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))
    return text


def seen():
    import run_late_hours as r
    import run_xyzwinter as x
    r.LAST = "2026-11-06"
    w, late = pd.read_parquet(r.DATA / "winter.parquet"), r.listed()
    d = r.moves(pd.concat([w[w.t < late.t.min()], late]), x.days("2025-12-05", "2026-04-24") + x.days("2026-05-01", "2026-11-06"))
    g = d.groupby("friday")
    d = d.assign(rel_bp=d.move - g.move.transform("median"), n=g.coin.transform("size"))
    d = d[(d.rel_bp.abs() >= size.MOVE) & (d.n >= size.LEAST)]
    return d.assign(side=-np.sign(d.rel_bp).astype(int), net=lambda q: q.side * q.after - size.COST)


def design():
    t = seen()
    k = t[t.coin.isin(ASIA)]
    a, b, c = size.weekends(t), size.weekends(kept(t)), size.weekends(t[~t.coin.isin(ASIA)])
    for part, (x, z) in {"all weeks read": ("2025", "2027"), "winter": ("2025", "2026-04-30"), "1 May to 11 September": ("2026-05-01", "2026-09-11"), "since 18 September": ("2026-09-18", "2027")}.items():
        print(part)
        for name, v in (("all contracts", a), ("home market shut", b), ("less the ten of Asia only", c), ("the ten of Asia alone", size.weekends(k))):
            print("  " + line(name, v[(v.index >= x) & (v.index <= z)]))
    rng, names = np.random.default_rng(1420), sorted(set(t.coin))
    q = np.array([[size.tstat(v), v.std()] for v in (size.weekends(t[~t.coin.isin(set(rng.choice(names, len(ASIA), False)))])["equal"] for _ in range(200))])
    print(f"ten contracts taken out at random, 200 draws: t as high as without the ten of Asia {np.mean(q[:, 0] >= size.tstat(c['equal'])):.1%}, deviation as low {np.mean(q[:, 1] <= c['equal'].std()):.1%}")
    j = a.join(b, rsuffix="_b", how="inner")
    x, y = j["equal"].to_numpy(), j.equal_b.to_numpy()
    print(f"link between the two books, week-end by week-end: {np.corrcoef(x, y)[0, 1]:.2f}\npower, 4,000 draws of 30 week-ends in pairs; R1416 as PASS at 20 (p .01) or 30 (p .04)")
    p = lambda v: student.sf(size.tstat(v), len(v) - 1)  # noqa: E731
    for part in (1, .5, .25, 0):
        u, v, o = x - (1 - part) * x.mean(), y - (1 - part) * y.mean(), []
        for _ in range(4000):
            i = rng.integers(0, len(x), 30)
            m = 20 if p(u[i][:20]) < .01 else 30 if p(u[i]) < .04 else 0
            o.append((m > 0, word(v[i][:m or 30]) == "PASS"))
        o = np.array(o)
        print(f"  {part:.0%} of the gain left: R1416 {o[:, 0].mean():.1%}, this {o[:, 1].mean():.1%}, either {o.any(1).mean():.1%}, this one only {(o[:, 1] & ~o[:, 0]).mean():.1%}")


if __name__ == "__main__":
    if sys.argv[1:] == ["design"]:
        design()
    elif sys.argv[1:] == ["look"]:
        parent = main.LANE
        for main.LANE in (LANE, parent):
            main.frozen()                                                        # this page and its inputs, then R1416's
        look(main.JOURNAL, parent, LANE)
    else:
        print(__doc__)
