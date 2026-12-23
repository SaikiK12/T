#!/usr/bin/env python3
"""What skill is paid when no capital is lent: free forecasting contests (M605) and sellers of predictions (M604).

contests: Metaculus's public prize tables of its robot contests. The pool is shared by the square of the total score among
those whose share is 50 dollars or more; the rule rebuilt here is checked against the prizes really paid, then used to say
what one more entrant with a given score would have received.
numerai: every resolved round of Numerai's stock contest: what all stakers earned together, in the site's coin and in
dollars; whether an account's skill in early rounds tells its later one; what the rule of January 2027 pays.

The two sites' tables stay in data/ (their terms forbid republishing them); only sums are printed.

usage: python scripts/measure_skill_pay.py contests [--data data/contests_202612]
       python scripts/measure_skill_pay.py numerai  [--data data/numerai_202612]
"""
import argparse
import json
import math
import statistics as st
from pathlib import Path

import numpy as np
import pandas as pd

CUT = 50.0                       # dollars: smaller shares are not paid
SEASONS = {"early 2025": 32627, "spring 2025": 32721, "autumn 2025": 32813, "spring 2026": 32916, "summer 2026": 33022,
           "autumn 2026, not closed": 33121}
LEADING = ("agent-claude", "agent-gpt", "claude-code", "codex", "agent-gemini-4-argon")          # plain agents on a leading model
TOTAL = 306                      # questions of the autumn 2026 season
TURNS = 260 / 64                 # rounds a year / rounds open at once: how often a stake is paid in a year


def board(path):
    """(pool in dollars, final or not, entrants) of a saved prize table."""
    d = json.loads(Path(path).read_text())
    d = d[0] if isinstance(d, list) else d
    rows = [dict(name=e["user"]["username"], s=e["score"], n=e["contribution_count"], cover=e["coverage"],
                 prize=e["prize"] or 0.0, site=e["user"]["username"].startswith("metac-"), out=e["excluded"],
                 se=None if e["ci_lower"] is None else (e["ci_upper"] - e["ci_lower"]) / 3.92)          # the site's own 95% interval
            for e in d["entries"] if e["user"]]
    return float(d["prize_pool"]), d["finalized"], rows


def shares(scores, pool, cut=CUT):
    """Prize of each score: pool x score^2 / sum of the squares paid, the smallest dropped until each share reaches `cut`."""
    order = sorted((s for s in scores if s > 0), reverse=True)
    total = 0.0
    paid = 0
    for s in order:
        if pool * s * s / (total + s * s) < cut:
            break
        total += s * s
        paid += 1
    floor = order[paid - 1] if paid else math.inf
    return [pool * s * s / total if s >= floor else 0.0 for s in scores]


def rivals(rows):
    """Those who can be paid: the site's own robots are ranked beside them but take no prize."""
    return [r for r in rows if not r["out"] and not r["site"]]


def one_more(rows, score, pool, crowd=1):
    """Prize of an entrant with this score, added to the table; `crowd`: how many copies of today's rivals it meets."""
    return shares([r["s"] for r in rivals(rows)] * crowd + [score], pool)[-1]


def rule_gap(real, pool):
    """(unpaid entrants whose score earned a prize, largest gap in dollars between the rule and the prizes paid to the others)."""
    if not any(r["prize"] for r in real):
        return None
    unpaid = [r for a, r in zip(shares([r["s"] for r in real], pool), real) if a and not r["prize"]]
    rest = [r for r in real if r not in unpaid]
    return len(unpaid), round(max(abs(a - r["prize"]) for a, r in zip(shares([r["s"] for r in rest], pool), rest)), 2)


def at_the_end(rows, points, pool, total, draws=2000, seed=7):
    """A season in progress carried to `total` questions: prize (middle, 5%, 95%) of an entrant with `points` a question.
    Each rival's skill is its score so far pulled to the crowd's mean by its error, then the remaining questions are drawn."""
    done = max(r["n"] for r in rows)
    r = [x for x in rivals(rows) if x["se"] is not None and x["n"] >= 5]
    x, e = np.array([a["s"] for a in r]) / done, np.array([a["se"] for a in r]) / done
    v = max(x.var(ddof=1) - (e ** 2).mean(), 1e-9)
    w, left, rng, got = v / (v + e ** 2), total - done, np.random.default_rng(seed), []
    for _ in range(draws):
        skill = rng.normal(x.mean() + w * (x - x.mean()), np.sqrt(v * (1 - w)))
        end = x * done + left * skill + rng.normal(size=len(x)) * e * done * math.sqrt(left / done)
        got.append(shares(list(end) + [points * total], pool)[-1])
    return [round(float(q)) for q in np.percentile(got, [50, 5, 95])]


def lasting_rank(a, b):
    """Rank correlation of the score a question between two seasons, for rivals who answered half of both."""
    def table(rows):
        most = max(r["n"] for r in rows)
        return {r["name"]: r["s"] / r["cover"] for r in rivals(rows) if r["n"] >= most / 2 and r["cover"]}
    a, b = table(a), table(b)
    both = sorted(set(a) & set(b))
    rk = [np.argsort(np.argsort([t[n] for n in both])) for t in (a, b)]
    return len(both), round(float(np.corrcoef(rk)[0, 1]), 2)


def same_robots(old, new, pool):
    """The site's own robots present in two seasons: how many, how many would be paid in each, sum of their prizes in each."""
    def prizes(rows):
        full = max(r["cover"] for r in rows)
        return {r["name"]: one_more(rows, r["s"] / r["cover"] * full, pool) for r in rows if r["site"] and r["cover"] >= .35 * full}
    a, b = prizes(old), prizes(new)
    both = [n for n in a if n in b]
    return dict(robots=len(both), paid=[sum(t[n] > 0 for n in both) for t in (a, b)], dollars=[round(sum(t[n] for n in both)) for t in (a, b)])


def contests(folder):
    out = {}
    for name, i in SEASONS.items():
        pool, final, rows = board(folder / f"board_{i}.json")
        most = max(r["n"] for r in rows)
        real = rivals(rows)
        active = [r for r in real if r["n"] >= most / 2]
        paid = [r["prize"] for r in real if r["prize"] > 0]
        full = max(r["cover"] for r in rows)
        site = sorted(((r["name"], r["s"] / r["cover"] * full) for r in rows
                       if r["site"] and r["cover"] >= .35 * full), key=lambda x: -x[1])
        agents = [(n, s) for n, s in site if any(w in n for w in ("agent-", "claude-code", "codex"))]
        plain = [(n, s) for n, s in site if (n, s) not in agents and "autocast" not in n]
        out[name] = dict(
            final=final, pool=pool, ranked=len(real), active=len(active), paid=len(paid),
            middle_prize=round(st.median(paid)) if paid else None, largest=round(max(paid)) if paid else None,
            unpaid_and_largest_gap=rule_gap(real, pool), pool_per_active=round(pool / len(active)),
            error_of_a_total=round(math.sqrt(st.mean(r["se"] ** 2 for r in active))) if active[0]["se"] else None,
            prize_at={p: round(one_more(rows, p * most, pool)) for p in (10, 15, 20, 25)},
            best_plain_prompt=(plain[0][0], round(one_more(rows, plain[0][1], pool))) if plain else None,
            agents={n: round(one_more(rows, s, pool)) for n, s in agents},
            autocast={n: round(one_more(rows, s, pool)) for n, s in site if "autocast" in n})
        if not final:
            kinds = {"claude": ("agent-claude", "claude-code"), "leading": LEADING, "all": ("",)}
            out[name]["at_the_end_15_points"] = at_the_end(rows, 15, pool, TOTAL)
            out[name]["a_year_if_crowd_is"] = {k: {c: round(3 * st.mean(one_more(rows, s, pool, c) for n, s in agents if any(w in n for w in ws)))
                                                   for c in (1, 2, 4)} for k, ws in kinds.items()}
    names = list(SEASONS)[2:]
    tables = [board(folder / f"board_{SEASONS[n]}.json")[2] for n in names]
    out["rank_lasts"] = {f"{a} to {b}": lasting_rank(x, y) for a, b, x, y in zip(names, names[1:], tables, tables[1:])}
    out["same_robots_summer_to_autumn"] = same_robots(tables[-2], tables[-1], 50000.0)
    return out


def mini(folder):
    """The two-week contests: entrants, and the mean prize of the site's own plain agents."""
    start = {str(x["id"]): x for x in json.loads((folder / "mini_list.json").read_text())}
    out = {}
    for f in sorted(folder.glob("mini_[0-9]*.json"), key=lambda f: start[f.stem[5:]]["start_date"]):
        pool, final, rows = board(f)
        real = rivals(rows)
        most = max(r["n"] for r in rows)
        agents = [r for r in rows if r["n"] >= .6 * most and r["site"]
                  and any(w in r["name"] for w in LEADING)]
        got = [one_more(rows, r["s"], pool) for r in agents]
        out[start[f.stem[5:]]["start_date"][:10]] = dict(
            active=sum(r["n"] >= most / 2 for r in real), paid=sum(r["prize"] > 0 for r in real),
            agents=len(got), agents_paid=sum(g > 0 for g in got), agents_mean=round(st.mean(got), 1) if got else None)
    return out


def day_price(folder):
    p = json.loads((folder / "nmr_usd.json").read_text())
    days = sorted(p)
    def at(day):
        return float(p[max(d for d in days if d <= day)][1])
    return at


def by_month(rounds, coin, first, last):
    """All stakers together in dollars, month by month: rounds [(day resolved, gain per coin staked)], coin(day) in dollars."""
    ends = [str(d.date()) for d in pd.date_range(first, last, freq="ME")]
    g = np.array([math.prod(1 + x for d, x in rounds if a < d <= b) * coin(b) / coin(a) - 1 for a, b in zip(ends, ends[1:])])
    days = (pd.Timestamp(ends[-1]) - pd.Timestamp(ends[0])).days
    total = float(np.prod(1 + g))
    return dict(months=len(g), mean=round(100 * float(g.mean()), 1), spread=round(100 * float(g.std(ddof=1)), 1),
                errors_from_zero=round(float(g.mean() / g.std(ddof=1) * math.sqrt(len(g))), 1),
                above_zero=round(100 * float((g > 0).mean())), worst=round(100 * float(g.min()), 1), best=round(100 * float(g.max()), 1),
                skew=round(float(((g - g.mean()) ** 3).mean() / g.std() ** 3), 1), bp_a_day=round(1e4 * math.log(total) / days, 1),
                bp_a_day_without_best=round(1e4 * math.log(total / (1 + g.max())) / days, 1))


def hedge(folder, a, b):
    """What the seller of Binance's contract on the coin received from day a (excluded) to day b, in percent a year (below zero: paid)."""
    pay = pd.concat(pd.read_csv(f) for f in sorted((folder / "nmr_funding").glob("*.zip")))
    day = pd.to_datetime(pay["calc_time"], unit="ms").dt.strftime("%Y-%m-%d")
    return round(100 * float(pay["last_funding_rate"][(day > a) & (day <= b)].sum()) / (pd.Timestamp(b) - pd.Timestamp(a)).days * 365.25, 1)


def numerai(folder):
    rounds = [r for r in json.loads((folder / "rounds_8.json").read_text()) if r["roundResolved"]]
    for r in rounds:
        r["x"] = float(r["totalPayout"]) / float(r["totalAtStake"])
        r["end"] = r["roundResolveTime"][:10]
    old = [r for r in rounds if r["roundNumber"] < 1343]
    new = [r for r in rounds if r["roundNumber"] >= 1343]
    coin = day_price(folder)
    years = {}
    for a, b in (("2023-08-31", "2024-08-31"), ("2024-08-31", "2025-08-31"), ("2025-08-31", "2026-08-31"), ("2023-08-31", "2026-08-31")):
        g = math.prod(1 + r["x"] for r in old if a < r["end"] <= b)
        c = coin(b) / coin(a)
        years[f"{a} to {b}"] = dict(in_coins=round(100 * (g - 1), 1), coin=round(100 * (c - 1), 1), in_dollars=round(100 * (g * c - 1), 1),
                                 hedge_a_year=hedge(folder, a, b))
    acc = [a for a in json.loads((folder / "accounts_8.json").read_text()) if float(a["nmrStaked"] or 0) > 0 and a["return1y"] is not None]
    r1 = np.array([float(a["return1y"]) for a in acc])
    w = np.array([float(a["nmrStaked"]) for a in acc])
    got = dict(years=years, months_in_dollars=by_month([(r["end"], r["x"]) for r in old], coin, "2023-08-31", "2026-08-31"), new_rule_rounds=len(new), new_rule_mean=round(100 * float(np.mean([r["x"] for r in new])), 1),
               stakers_with_a_year=len(acc), middle_1y=round(float(np.median(r1)), 1), above_zero=round(100 * float((r1 > 0).mean())),
               weighted_1y=round(float((r1 * w).sum() / w.sum()), 1), largest_stake_share=round(100 * float(w.max() / w.sum())))
    # does skill last?
    def table(n):
        return {m["modelName"]: m for m in json.loads((folder / f"models_{n}.json").read_text())["models"]}
    early, late = [table(n) for n in (1000, 1050, 1100, 1150)], [table(n) for n in (1250, 1300, 1343)]
    lasting, seen = {}, {}
    for m in set.intersection(*(set(t) for t in early + late)):          # there in every round; copies of one model once
        seen.setdefault(tuple(t[m]["corr60"] for t in early + late), m)
    for key in ("corr60", "mmc60", "bmc"):
        def mean(ts, m):
            v = [t[m][key] for t in ts]
            return None if None in v else float(np.mean(v))
        xy = np.array([(a, b) for a, b in ((mean(early, m), mean(late, m)) for m in seen.values()) if a is not None and b is not None])
        rk = np.argsort(np.argsort(xy, axis=0), axis=0)
        lasting[key] = (len(xy), round(float(np.corrcoef(rk.T)[0, 1]), 2))
    got["rank_correlation_early_to_late"] = lasting
    # January's rule on past rounds, scores before neutralizing
    jan = {}
    for n in (1000, 1050, 1100, 1150, 1200, 1250, 1300, 1325, 1343, 1350, 1356, 1362):
        m = [x for x in table(n).values() if x["bmc"] is not None and x["mmc60"] is not None]
        pay = np.array([np.clip(16 * x["bmc"] + 32 * x["mmc60"], -1, 2) for x in m])
        s = np.array([float(x["selectedStakeValue"] or 0) for x in m])
        z = np.array([x["mmc60"] for x in m])
        jan[n] = dict(middle=round(float(np.median(pay)), 3), by_stake=round(float((pay * s).sum() / s.sum()), 3),
                      originality_by_stake=round(float((z * s).sum() / s.sum()), 4))
    got["january_rule"] = jan
    got["january_mean"] = dict(middle=round(float(np.mean([v["middle"] for v in jan.values()])), 3),
                               by_stake=round(float(np.mean([v["by_stake"] for v in jan.values()])), 3))
    return got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["contests", "numerai"])
    ap.add_argument("--data")
    a = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    if a.what == "contests":
        f = Path(a.data or root / "data" / "contests_202612")
        print(json.dumps(dict(seasons=contests(f), two_weeks=mini(f)), indent=1))
    else:
        print(json.dumps(numerai(Path(a.data or root / "data" / "numerai_202612")), indent=1))


if __name__ == "__main__":
    main()
