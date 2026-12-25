"""Are the lab's own rules too strict, too loose or biased? (RULE1, M599, 2026-12-22; read in docs/GATES_ADDENDA.md)

usage: python scripts/rule_check.py gate     the money gate on books of known edge, five payoff shapes
       python scripts/rule_check.py bayes    what a t read in this lab is worth, by group of families
       python scripts/rule_check.py pairs    the same rule on its first data, then on data nobody had read
       python scripts/rule_check.py worlds   gate, t >= 2 and evidence_stake on made-up books, nine worlds (about a minute)
       python scripts/rule_check.py turn     the proposed money rule when an edge turns, and on empty books read again and again
       python scripts/rule_check.py lean     evidence_stake on empty books outside its assumptions: linked results, a loss 3 times the one told
       python scripts/rule_check.py stop     when to close a carry book: trailing means against an alarm, made-up lives and R525's seen pairs

`registry/headline_t.csv`: the headline t of every FINDINGS that prints one, signed by its hypothesis, read on 2026-12-22 by two
readers; every quote was checked against its page. 139 of 288 pages print none, so the table is not the whole lab.
Bayes: Efron's model, t ~ N(true t, 1), the law of true t fitted without a shape (Kiefer-Wolfowitz by EM); Tweedie's formula with a
kernel density as the second opinion (Efron and Hastie, eq. 20.37). Chen and Dim (arXiv 2311.10685v3) do it on 136,000 strategies."""
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.gate import go_real                                    # noqa: E402
from scripts.stake_kelly import evidence_stake                  # noqa: E402

GRID = np.linspace(-8, 12, 401)
PAYERS = {"carry", "settle", "carry_tradfi"}
SD = 0.05                                                       # one trade's standard deviation, share of a full stake
SHAPES = {"equal, 50% winners": (.50, -.15), "rare big gains, 25%": (.25, -.10), "trend-like, 40%": (.40, -.12),
          "rare big losses, 90%": (.90, -.30), "hidden loss, 98%": (.98, -.40)}       # winners at zero edge, imagined worst
# (share of empty books, edge scale in sd, share of the edge left when money starts, prior told to the rule, claimed gain and worst loss told, times the truth)
# the last two are told wrong: too low a prior; twice the gain and half the worst loss
WORLDS = [(.85, .12, 1., .15), (.85, .12, .3, .15), (.95, .06, 1., .15), (1., .12, 1., .15), (.85, .12, 0., .15), (.50, .12, .3, .5),
          (.50, .12, 1., .5), (.50, .12, 1., .15), (.85, .12, .3, .15, 2., .5)]


def rows():
    fam = {r["lane"]: r["family"] for r in csv.DictReader(open(ROOT / "registry/lane_families.csv"))}
    path = {r["id"]: r["path"].rstrip("/").split("/")[-1] for r in csv.DictReader(open(ROOT / "registry/rounds.csv"))}
    return [{**r, "family": fam.get(path.get(r["id"], ""), "?")} for r in csv.DictReader(open(ROOT / "registry/headline_t.csv"))]


def fit(z, steps=3000):
    """The law of the true t that makes the read t's most likely, on GRID."""
    a = np.exp(-0.5 * (np.clip(z, -8, 12)[:, None] - GRID) ** 2)
    g = np.full(GRID.size, 1 / GRID.size)
    for _ in range(steps):
        w = a * g
        g = (w / w.sum(1, keepdims=True)).mean(0)
    return g


def posterior(t, g):
    """(expected true t, P(true t > 1), P(true t > 0)) for each t read."""
    w = np.exp(-0.5 * (np.atleast_1d(t)[:, None] - GRID) ** 2) * g
    w /= w.sum(1, keepdims=True)
    return w @ GRID, w[:, GRID > 1].sum(1), w[:, GRID > 0].sum(1)


def tweedie(z, at, h=0.6):
    k = np.exp(-0.5 * ((at[:, None] - z) / h) ** 2)
    return at + (k * (z - at[:, None]) / h ** 2).sum(1) / k.sum(1)


def bayes():
    ok = [r for r in rows() if r["t"] and r["kind"] != "best_of_many"]
    at = np.array([1, 1.5, 2, 2.5, 2.8, 3.5])
    for name, grp in (("carry and settle", [r for r in ok if r["family"] in PAYERS]),
                      ("every other family", [r for r in ok if r["family"] not in PAYERS])):
        z = np.array([float(r["t"]) for r in grp])
        g = fit(z)
        m, p, _ = posterior(at, g)
        print(f"{name}: {len(z)} tests, median t {np.median(z):.2f}")
        for lab, v in (("t read", at), ("expected true t", m), ("  by Tweedie", tweedie(z, at)), ("P(true t > 1)", p)):
            print(f"  {lab:16s}", " ".join(f"{x:5.2f}" for x in v))
        for lab, st in (("fresh rows only", "fresh"), ("first-look rows", "insample")):
            y = np.array([float(r["t"]) for r in grp if r["stage"] == st])
            print(f"  {lab} ({len(y)}): expected true t at 2.0 and 2.8", *(f"{x:.2f}" for x in posterior(np.array([2, 2.8]), fit(y))[0]))
        no = [r for r in grp if r["verdict_read"] in ("NULL", "FAIL")]
        _, big, some = posterior(np.array([float(r["t"]) for r in no]), g)
        print(f"  refused: {len(no)}; more likely than not to hold a true t above 1: {[(r['id'], r['t']) for r, x in zip(no, big) if x > .5]}; "
              f"above 0: {(some > .5).sum()} (the fit cannot tell a tiny edge from none)")


def pairs():
    """The rule picked on its first window, then the first window that played no part in the choice (pair_clean; eight pairs that a
    critic refused on 2026-12-22 are marked no). Gains in each lane's own unit, so only their ratio is compared."""
    p = [r for r in rows() if r["pair_clean"] == "yes" and float(r["t_first"]) >= 2]
    t = np.array([(float(r["t_first"]), float(r["t_fresh"])) for r in p])
    kept = {r["id"]: float(r["gain_fresh"]) / float(r["gain_first"]) for r in p}
    print(f"{len(p)} rules read at t >= 2 on their first data. On fresh data: {(t[:, 1] > 0).sum()} above zero, {(t[:, 1] >= 2).sum()} at t >= 2; "
          f"median t {np.median(t[:, 0]):.2f} then {np.median(t[:, 1]):.2f}")
    v = np.array(list(kept.values()))
    print(f"share of the gain kept, whatever the length of the window: median {np.median(v):.2f}, from {v.min():.2f} to {v.max():.2f}")
    print(" ", ", ".join(f"{k} {x:.2f}" for k, x in sorted(kept.items(), key=lambda q: q[1])))


def law(p0):
    return np.sqrt((1 - p0) / p0), -np.sqrt(p0 / (1 - p0))


def clear(z, bar=2.0, worst=None):
    """The mean is `bar` standard errors above zero, with one imagined worst loss added to the record when it is told."""
    if worst is not None:
        z = np.append(z, worst)
    return z.mean() * np.sqrt(z.size) >= bar * max(z.std(ddof=1), 1e-9)


def gate(n_books=2000):
    rng = np.random.default_rng(1)
    print("share of books each rule opens at one look; true edge per trade in sd: 0, +0.10, +0.20. The 55% gate, t >= 2, t >= 2 with one worst loss added")
    for n in (20, 60, 200):
        for k, (p0, worst) in SHAPES.items():
            w, l = law(p0)
            x = [[np.where(rng.random(n) < min(1, p0 + e / (w - l)), w, l) * SD for _ in range(n_books)] for e in (0, .1, .2)]
            out = [np.mean([go_real(v)["pass"] for v in b]) for b in x] + [np.mean([clear(v, worst=h) for v in b]) for h in (None, worst) for b in x]
            print(f"  {n:3d} trades  {k:22s}", " | ".join(" ".join(f"{v:5.2f}" for v in out[i:i + 3]) for i in (0, 3, 6)))
    print("the repair offered first, mean above zero and a fall under 20%, five shapes together, by size of a trade")
    for sd in (.01, .02, .05):
        for n in (20, 200):
            out = []
            for e in (0, .1, .2):
                x = [np.where(rng.random(n) < min(1, p0 + e / (law(p0)[0] - law(p0)[1])), *law(p0)) * sd
                     for p0, _ in SHAPES.values() for _ in range(n_books // 5)]
                out.append(np.mean([v.mean() > 0 and fall(v) < .20 for v in x]))
            print(f"  {sd:.0%} a trade, {n:3d} trades", " ".join(f"{x:5.2f}" for x in out))


def fall(x):
    c = np.cumsum(x)
    return (np.maximum.accumulate(np.maximum(c, 0)) - c).max()


def world(arg, books=300, paper=60, real=250, step=10):
    seed, (empty, tau, left, prior, *wrong) = arg
    more, less = wrong or (1., 1.)
    rng = np.random.default_rng((0, 1, 2, 3, 4, 5, 6, 6, 1)[seed])    # the wrongly told worlds replay the seventh and the second
    res = {k: [] for k in ("gate", "gate re-read", "t2 re-read", "t2 capped", "t2 capped + worst", "stake")}
    for p0, worst in SHAPES.values():
        w, l = law(p0)
        for _ in range(books):
            e = abs(rng.normal(0, tau)) if rng.random() > empty else -.03
            later = e if e < 0 else (left * e if left else -.03)
            x, y = (np.where(rng.random(n) < min(1, p0 + m / (w - l)), w, l) * SD for n, m in ((paper, e), (real, later)))
            f = {k: np.empty(real) for k in res}
            f["gate"][:] = go_real(x)["pass"]
            cap = min(1.0, .20 / -worst)
            for j in range(0, real, step):
                z = np.concatenate([x, y[:j]])
                f["gate re-read"][j:j + step] = go_real(z)["pass"]
                f["t2 re-read"][j:j + step] = yes = clear(z)
                f["t2 capped"][j:j + step] = cap * yes
                f["t2 capped + worst"][j:j + step] = cap * clear(z, worst=worst)
                f["stake"][j:j + step] = evidence_stake(y[:j], x, claimed=more * .12 * SD, prior=prior, sd=SD, worst=less * worst, cost=.03 * SD)["stake"]
            for k, v in f.items():
                r = v * y
                res[k].append((r.sum(), np.log(np.maximum(1 + r, .01)).sum(), fall(r) > .5))
    return (empty, tau, left, prior, more, less), {k: 100 * np.mean(v, 0) for k, v in res.items()}


def worlds():
    print("60 trades on paper, 250 with money. Per book: gain % of the stake, growth %, share of books falling by half")
    with ProcessPoolExecutor() as ex:
        for (e, t, left, prior, more, less), r in ex.map(world, enumerate(WORLDS)):
            told = f", gain told x{more:g}, worst loss x{less:g}" if more != 1 else ""
            print(f"  {e:.0%} empty, edge {t} sd, {left:.0%} of it left; prior told {prior:.2f}{told}\n     ",
                  " | ".join(f"{k} {a:+.1f} {b:+.1f} {c:.1f}%" for k, (a, b, c) in r.items()))


def proposed(z, paper, worst, step=10, size=1):
    """The proposed rule on one book: results summed by `size`, one worst loss added, read every `step`. Returns the stake of each real trade."""
    f, cap = np.zeros(z.size - paper), min(1.0, .20 / -worst)
    for j in range(0, f.size, step):
        a = z[:paper + j]
        a = a[:a.size // size * size].reshape(-1, size).sum(1)
        f[j:j + step] = cap * (a.size >= 20 and clear(a, worst=worst * (2 if size > 1 else 1)))
    return f


def turn(books=1000, paper=60, good=250, bad=250):
    rng = np.random.default_rng(12)
    print(f"an edge of +0.2 sd for {paper} paper and {good} real trades, then -0.2 sd for {bad}: books staked at the turn, share of the bad time still staked, gain before, after")
    for name in ("equal, 50% winners", "trend-like, 40%", "rare big losses, 90%"):
        (p0, worst), out = SHAPES[name], []
        w, l = law(p0)
        for _ in range(books):
            z = np.r_[np.where(rng.random(paper + good) < p0 + .2 / (w - l), w, l), np.where(rng.random(bad) < p0 - .2 / (w - l), w, l)] * SD
            f = proposed(z, paper, worst)
            if f[good - 1]:
                out.append(((f[good:] > 0).mean(), (f * z[paper:])[:good].sum(), (f * z[paper:])[good:].sum()))
        m = np.mean(out, 0)
        print(f"  {name:22s} {len(out) / books:.0%}  {m[0]:.0%}  {100 * m[1]:+.0f}% then {100 * m[2]:+.0f}% of the stake")
    print("empty books (-0.03 sd a trade), 250 real trades: ever staked, mean gain, worst book, % of the stake")
    week = lambda k: SD * np.sqrt(.5) * (np.repeat(rng.normal(size=k // 5), 5) + rng.normal(size=k)) - .03 * SD
    for name, make, size in (("separate", lambda k: SD * rng.normal(size=k) - .03 * SD, 1), ("linked, read one by one", week, 1), ("linked, summed by week", week, 5)):
        out = []
        for _ in range(books):
            z = make(paper + good)
            f = proposed(z, paper, -.15, size=size)
            out.append((f.any(), (f * z[paper:]).sum()))
        e, g = np.array(out).T
        print(f"  {name:24s} {e.mean():.1%}  {100 * g.mean():+.2f}  {100 * g.min():+.0f}")


def lean(books=400, paper=60, real=250, step=10):
    """Books that lose 0.03 sd a trade; half the variance shared inside each week of 5 trades, then a rare loss never seen on paper."""
    rng = np.random.default_rng(3)
    week = lambda k: SD * np.sqrt(.5) * (np.repeat(rng.normal(size=k // 5), 5) + rng.normal(size=k)) - .03 * SD
    rare = lambda k, p, big: np.where(rng.random(k) < p, -big, 0) + .6 * SD * rng.normal(size=k) + p * big - .03 * SD
    cases = (("separate results", lambda k: SD * rng.normal(size=k) - .03 * SD, -.15, 1), ("linked, read trade by trade", week, -.15, 1),
             ("linked, summed by week", week, -.15, 5), ("rare loss of 120%, told 40%", lambda k: rare(k, .003, 1.2), -.40, 1))
    print("empty books, prior told 0.15: gain % of the stake, mean stake, worst book")
    for name, make, worst, size in cases:
        out = []
        for _ in range(books):
            z = make(paper + real)
            x, y, f = z[:paper], z[paper:], np.empty(real)
            for j in range(0, real, step):
                a, b = (v.reshape(-1, size).sum(1) for v in (y[:j], x))
                f[j:j + step] = evidence_stake(a, b, claimed=.12 * SD * size, prior=.15, sd=SD * size ** .5, cost=.03 * SD * size,
                                               worst=worst * (2 if size > 1 else 1))["stake"]
            out.append(((f * y).sum(), f.mean()))
        g, m = np.array(out).T
        print(f"  {name:28s} {100 * g.mean():+5.2f}%  {m.mean():.3f}  {100 * g.min():+.0f}%")


def alarm(x, floor, cap, patience, frac=.8):
    """First day (1, 2, ...) an alarm rings on each row of daily gains, or 10**6: M = L(M + 1), L = 1 + frac (floor - min(x, cap)) / (cap - floor), rings at `patience`.
    Shin, Ramdas, Rinaldo, "E-detectors", arXiv 2203.03532, eq. 13 and 15: a book whose expected gain is the floor or more, given its past, rings after `patience` days or more on average
    (needed every day, and on the capped gain: with memory 0.7 in the payments the average falls to 151 days for 365 asked)."""
    m, hit = np.zeros(len(x)), np.zeros(x.shape, bool)
    for i in range(x.shape[1]):
        m = (1 + frac * (floor - np.minimum(x[:, i], cap)) / (cap - floor)) * (m + 1)
        hit[:, i] = m >= patience
    return np.where(hit.any(1), hit.argmax(1) + 1, 10**6)


def trailing(x, days, floor):
    """First day the mean of the last `days` is under the floor."""
    c = np.cumsum(np.pad(x, ((0, 0), (1, 0))), 1)
    hit = (c[:, days:] - c[:, :-days]) / days < floor
    return np.where(hit.any(1), hit.argmax(1) + days, 10**6)


def stop(cash=1.21, days=750, books=3000):
    rng, d = np.random.default_rng(7), np.arange(days)
    rules = {"never": lambda x: np.full(len(x), 10**6)}
    rules |= {f"mean of {w} days under {n}": lambda x, w=w, f=f: trailing(x, w, f) for n, f, ws in (("cash", cash, (30, 60, 90, 180)), ("zero", 0, (30, 60, 90))) for w in ws}
    rules |= {f"alarm at {a}": lambda x, a=a: alarm(x, cash, 30, a) for a in (100, 365, 1500)} | {"alarm at 365, stake 0.5": lambda x: alarm(x, cash, 30, 365, .5)}
    die = rng.integers(100, 600, books)[:, None]
    lives = {"dies in a day": np.where(d < die, 4., 0.), "half gone every 170 d": np.tile(4 * .5 ** (d / 170), (books, 1)),
             "asleep 60 days": np.where((d >= die) & (d < die + 60), 0., 4.), "lives": np.full((books, days), 4.), "pays cash": np.full((books, days), cash)}
    for noise, memory, sd in (("payments, sd 5, memory 0.7", .7, 5), ("whole gain, sd 15, no memory", 0, 15)):
        print(f"\n{noise}: bp over cash in {days} days, closed once and for all; last column, middle day of a closure when the book pays exactly cash")
        e = rng.normal(size=(books, days + 100))
        for i in range(1, days + 100):
            e[:, i] = memory * e[:, i - 1] + (1 - memory ** 2) ** .5 * e[:, i]
        for name, f in rules.items():
            t = {k: f(mu + sd * e[:, 100:]) for k, mu in lives.items()}
            print(f"  {name:30s}" + "".join(f"{k}: {((lives[k] - cash) * (d < t[k][:, None])).sum(1).mean():6.0f}  " for k in list(lives)[:4]) + f"{np.median(t['pays cash']):8.0f}")
    with open(ROOT / "experiments/gap_breadth_v1/results/pair_daily_net_1x.csv") as f:
        rows = list(csv.DictReader(f))
    print("\nR525's twelve seen pairs, daily gains, costs once: bp over cash, closed once and for all")
    for name, f in rules.items():
        got = []
        for pair in list(rows[0])[1:]:
            x = np.array([1e4 * float(r[pair]) for r in rows if r[pair]])
            got.append((x[:f(x[None])[0]] - cash).sum())
        print(f"  {name:30s}" + " ".join(f"{g:6.0f}" for g in got) + f"  all {sum(got):7.0f}")


if __name__ == "__main__":
    {"gate": gate, "bayes": bayes, "pairs": pairs, "worlds": worlds, "turn": turn, "lean": lean, "stop": stop}[sys.argv[1]]()
