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

CUT = 50.0                       # dollars: smaller shares are not paid
SEASONS = {"early 2025": 32627, "spring 2025": 32721, "autumn 2025": 32813, "spring 2026": 32916, "summer 2026": 33022,
           "autumn 2026, not closed": 33121}
TURNS = 260 / 64                 # rounds a year / rounds open at once: how often a stake is paid in a year


def board(path):
    """(pool in dollars, final or not, entrants) of a saved prize table."""
    d = json.loads(Path(path).read_text())
    d = d[0] if isinstance(d, list) else d
    rows = [dict(name=e["user"]["username"], s=e["score"], n=e["contribution_count"], cover=e["coverage"],
                 prize=e["prize"] or 0.0, site=e["user"]["username"].startswith("metac-"), out=e["excluded"])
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


def one_more(rows, score, pool):
    """Prize of an entrant with this score, added to the table."""
    return shares([r["s"] for r in rivals(rows)] + [score], pool)[-1]


def contests(folder):
    out = {}
    for name, i in SEASONS.items():
        pool, final, rows = board(folder / f"board_{i}.json")
        most = max(r["n"] for r in rows)
        real = rivals(rows)
        active = [r for r in real if r["n"] >= most / 2]
        paid = [r["prize"] for r in real if r["prize"] > 0]
        gap = max((abs(a - r["prize"]) for a, r in zip(shares([r["s"] for r in real], pool), real)), default=0) if paid else None
        full = max(r["cover"] for r in rows)
        site = sorted(((r["name"], r["s"] / r["cover"] * full) for r in rows
                       if r["site"] and r["cover"] >= .35 * full), key=lambda x: -x[1])
        agents = [(n, s) for n, s in site if any(w in n for w in ("agent-", "claude-code", "codex"))]
        plain = [(n, s) for n, s in site if (n, s) not in agents and "autocast" not in n]
        out[name] = dict(
            final=final, pool=pool, ranked=len(real), active=len(active), paid=len(paid),
            middle_prize=round(st.median(paid)) if paid else None, largest=round(max(paid)) if paid else None,
            largest_gap_to_real_prizes=None if gap is None else round(gap, 2), pool_per_active=round(pool / len(active)),
            prize_at={p: round(one_more(rows, p * most, pool)) for p in (10, 15, 20, 25)},
            best_plain_prompt=(plain[0][0], round(one_more(rows, plain[0][1], pool))) if plain else None,
            agents={n: round(one_more(rows, s, pool)) for n, s in agents},
            autocast={n: round(one_more(rows, s, pool)) for n, s in site if "autocast" in n})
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
                  and any(w in r["name"] for w in ("agent-claude", "agent-gpt", "claude-code", "codex", "agent-gemini-4-argon"))]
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
        years[f"{a} to {b}"] = dict(in_coins=round(100 * (g - 1), 1), coin=round(100 * (c - 1), 1), in_dollars=round(100 * (g * c - 1), 1))
    acc = [a for a in json.loads((folder / "accounts_8.json").read_text()) if float(a["nmrStaked"] or 0) > 0 and a["return1y"] is not None]
    r1 = np.array([float(a["return1y"]) for a in acc])
    w = np.array([float(a["nmrStaked"]) for a in acc])
    got = dict(years=years, new_rule_rounds=len(new), new_rule_mean=round(100 * float(np.mean([r["x"] for r in new])), 1),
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
