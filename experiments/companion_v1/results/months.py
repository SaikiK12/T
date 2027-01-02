"""Seven methods side by side: what each would have given by month on 2,000 (euros or dollars, the rate is left out), on months already read. Input of the owner's notebook (scripts/calepin.py).

usage: python -W ignore experiments/companion_v1/results/months.py > registry/calepin.csv     (about 6 minutes; needs the private copies in data/)"""
import contextlib
import io
import sys
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(R), str(R / "scripts"), str(R / "experiments/far_still_v1/results"), str(R / "experiments/four_books_v1/results"), str(R / "experiments/vol_week_v1/results"), str(Path(__file__).parent)]
CARRY = "2025-12 6.5 2026-01 14.0 2026-02 8.9 2026-03 7.1 2026-04 5.2 2026-05 4.7 2026-06 7.9 2026-07 3.1 2026-08 4.1 2026-09 3.1 2026-10 1.8".split()     # bp a day at 3 times the costs, docs/reviews/yields_20261203.md:28


def verified_months():
    """Frozen or book months that a rerun must not overwrite: R1439 winter, R1450 book exits."""
    import ast
    import re
    people = {}
    line = (R / "experiments/people_patient_v1/results/read.txt").read_text(encoding="utf-8").splitlines()[5]
    for month, value in re.findall(r"(20\d\d-\d\d) ([+-]\d+)", line):
        people[month] = int(value)
    text = (R / "experiments/push_exit_v1/results/first.txt").read_text(encoding="utf-8").splitlines()
    chosen = ast.literal_eval(re.search(r"months (\{.*\})", text[4]).group(1))
    fresh = ast.literal_eval(re.search(r"months (\{.*\})", text[16]).group(1))
    push = {m: int(v) for m, v in chosen.items()}
    for m, v in fresh.items():
        push[m] = push.get(m, 0) + int(v) if m in chosen else int(v)
    return people, push


def people(j):
    """R1440's rule at Paradex, lots of 2,000, our price 300 ms old."""
    import run_people_fwd as w
    g, n = w.g, w.n
    g.LOT = 2000.
    c, d, f, _ = j
    if len(w.missing(j)[2]):
        return d, c, None
    x, b, m = n.day(c, d, f)
    return d, c, g.money(w.play(x, b, w.fair(j, x, b, m)), b, m)[0]


def push():
    """R1449's robot: the read year, then the 82 days of its first look."""
    from scripts import run_catch_push as r
    s = []
    for src in ("catch_push_seen", "catch_push"):
        p, c = r.load(R / "data" / src)
        d = r.account(r.orders(p, c), (int(c.index[0] // 24), int(c.index[-1] // 24)))[0]
        s.append(d.set_axis(pd.to_datetime(d.index, unit="D")))
    return pd.concat(s).groupby(level=0).sum()


def weekend():
    """R1425's orders, only those that 700 dollars or more of real trades went through (served.py)."""
    import run_resting_fwd as F
    import served as S
    from concurrent.futures import ProcessPoolExecutor
    J = F.closures("2025-12-05", "2026-11-06")
    with ProcessPoolExecutor(3) as p:
        q = pd.DataFrame([x for r in p.map(S.one, J) for x in r], columns="start coin side bar bare price beyond atp forced minute deepest".split())
    q = q[q.beyond >= 700]
    s = (F.SHARE * (q.bare - F.COST)).groupby(pd.to_datetime(q.start)).sum().reindex(pd.DatetimeIndex([pd.Timestamp(a) for a, _ in J]), fill_value=0.)
    return s * .2


if __name__ == "__main__":
    with contextlib.redirect_stdout(io.StringIO()):
        import desk
        import mix_carry as M
        desk.people, desk.A = people, "2025-10-01"
        P, W, K = desk.paradex(), weekend(), desk.kraken()
    by = lambda s: s.groupby(s.index.to_period("M")).sum()                       # noqa: E731
    four = M.K * 2000
    k = pd.Series({pd.Period(a): .2 * float(b) * pd.Period(a).days_in_month for a, b in zip(CARRY[::2], CARRY[1::2])})
    k[pd.Period("2026-11")] = .2 * -1.3 * 15                                     # the same line: 1 to 15 November
    k[pd.Period("2026-12")] = .2 * 3.38 * 30                                     # R510's thirty days, 20 November to 19 December, closing paid
    out = {"weekend": by(W), "people": by(P[P.index < "2026-12-28"]), "carry": k, "push": by(push()), "trend": by(four.trend), "insurance": by(four.sale), "fear": by(four.vol), "volunteer": by(K["2026-10":])}
    t = pd.DataFrame(out).loc["2025-12":"2026-12"].round(0)
    people_m, push_m = verified_months()
    for month, value in people_m.items():
        key = pd.Period(month)
        if key in t.index:
            t.loc[key, "people"] = value
    for month, value in push_m.items():
        key = pd.Period(month)
        if key in t.index:
            t.loc[key, "push"] = value
    print("month," + ",".join(t))
    for m, r in t.iterrows():
        print(f"{m}," + ",".join("" if pd.isna(v) else f"{v + 0.:.0f}" for v in r))
