"""After the read, no word: what a challenge of the firm Propr would be worth to the week-end book. python experiments/xyzwinter_v1/results/ticket.py
Weeks already read (18 of last winter, 18 of May to September 2026), the 22 contracts of the rule that the firm lists (its page of 2026-12-25), its fees,
the book's cost at 5,000 dollars (Sundays 15 November to 20 December), entry at the next trade. The firm's rules: https://www.propr.xyz/rules (same day)."""
import numpy as np
import pandas as pd

import controls as C

W = C.W
# bp in and out: the firm's fee (3.0 a side, 0.9 for CRCL HOOD NBIS TSM IREN NET) and the measured book at 5,000 dollars
COST = {"CRCL": 4.7, "HOOD": 6.3, "NBIS": 6.7, "NVDA": 7.3, "MU": 7.3, "GOOGL": 7.3, "AAPL": 7.5, "SNDK": 7.6, "TSM": 7.6, "TSLA": 7.6, "META": 7.8, "MSTR": 8.1,
        "MSFT": 8.1, "AMZN": 8.3, "INTC": 8.4, "EWY": 8.4, "AMD": 8.6, "COIN": 10.1, "PLTR": 10.4, "ORCL": 11.0, "IREN": 13.7, "NET": 21.5}
# targets, daily loss limit, loss limit, account and fee in dollars
TICKETS = {"Classic 1-Step": ((.10,), .03, .06, 25_000, 275), "1-Step Max without a daily limit": ((.10,), 9, .05, 25_000, 438), "Turbo 1-Step": ((.09,), .03, .03, 25_000, 125)}


def play(p, days, gross, cap):
    """By week-end, in bp of the account: amount held, gain before and after costs, and the sum of every leg's worst point inside the four hours (a bound, not a path)."""
    d = C.at(p, days, 48)
    d["rel"] = d.move - d.groupby("friday").move.transform("median")
    px, out = {c: g.set_index("t") for c, g in p.groupby("coin")}, []
    for f, g in d.groupby("friday"):
        g = g[g.coin.isin(COST)] if len(g) >= W.LEAST else g[:0]
        up, down = g[g.rel <= -W.MOVE], g[g.rel >= W.MOVE]
        side = min(gross / 2, cap * min(len(up), len(down)))
        row = np.zeros(3)
        for leg, sign in ((up, 1), (down, -1)):
            for r in leg.itertuples() if side else ():
                x = px[r.coin].loc[int(f.value // 10 ** 6) + 3 * W.DAY]
                row += side / len(leg) * np.array([sign * r.after_next, COST[r.coin], 1e4 * ((x.l / x.o - 1) if sign > 0 else (1 - x.h / x.o))])
        out.append((2 * side, row[0], row[0] - row[1], row[2] - row[1]))
    return pd.DataFrame(out, columns="held gross net low".split())


def ticket(x, rules, keep, low=.81, refuse=0., weeks=46, n=20_000):
    """A year of a ticket, week-ends drawn at random. keep: share of the mean gain before costs that survives; low: share of the bound taken as the worst point
    (0.81: the hourly bound over the four-hour bound, 12 summer week-ends). Every profit of 0.5% is asked for at once; a refusal ends the account."""
    targets, daily, room, account, fee = rules
    g, on = np.random.default_rng(0), (x.held > 0).to_numpy()
    cut = (1 - keep) * x.gross.mean() / on.mean() * on
    end = (x.net.to_numpy() - cut) / 1e4
    worst = np.minimum((low * x.low.to_numpy() - cut / 2) / 1e4, np.minimum(end, 0))
    draw, e, ph, live, paid = g.integers(0, len(x), (n, weeks)), np.ones(n), np.zeros(n, int), np.ones(n, bool), np.zeros(n)
    for w in range(weeks):
        r, l = end[draw[:, w]], worst[draw[:, w]]
        live &= (e + l > e * (1 - daily)) & (e + l > 1 - room)
        e = np.where(live, e + r, e)
        up = live & (ph < len(targets)) & (e >= 1 + np.array([*targets, 9])[ph])
        ph[up], e[up] = ph[up] + 1, 1
        ask = live & (ph == len(targets)) & ~up & (e >= 1.005)
        no = ask & (g.random(n) < refuse)
        live &= ~no
        paid[ask & ~no] += .8 * (e[ask & ~no] - 1)
        e[ask] = 1
    return (ph == len(targets)).mean(), (paid > 0).mean(), paid.mean() * account - fee


if __name__ == "__main__":
    parts = [(pd.read_parquet(W.DATA / "winter.parquet"), W.days(W.FIRST, W.LAST)), (pd.read_parquet(W.DATA / "seen.parquet"), W.days("2026-05-01", "2026-09-25"))]
    for gross, cap in ((2, .3), (4, .3), (4, .5)):
        both = [play(p, d, gross, cap) for p, d in parts]
        x = pd.concat(both)
        print(f"\nbook at most {gross} x the account, one contract at most {cap} x: held {x.held.mean():.2f} x; net a week-end " + ", ".join(f"{k} {b.net.mean():+.0f} bp (t {W.tstat(b.net):+.1f})" for k, b in zip(("winter", "summer"), both))
              + f"; worst {x.net.min():+.0f}; week-ends whose bound passes -300 bp: {(x.low < -300).sum()} of {len(x)}")
        for name, r in TICKETS.items():
            for keep in (1, .5, 0):
                a, b, q = ticket(x, r, keep), ticket(x, r, keep, low=0), ticket(x, r, keep, refuse=.5)
                print(f"  {name}, {r[4]} dollars for {r[3]:,}: gain kept {keep:3.0%} | passed {a[0]:.0%} (four-hour closes only {b[0]:.0%}), paid once {a[1]:.0%} | net of the fee after a year {a[2]:+,.0f} dollars (closes only {b[2]:+,.0f}), one reward in two refused {q[2]:+,.0f}")
    print("\nany book, no clock: Sharpe after costs, yearly volatility | passed | years to pass or fail | rewards of one ticket over its whole life, share of the account, nothing refused (loss room 6%, target 10%, 80% paid)")
    for s in (.5, 1, 2):
        for v in (.05, .10, .15):
            k = 2 * s / v
            p = np.expm1(-k * .06) / np.expm1(-k * .16)
            print(f"  {s:3.1f} {v:4.0%} | {p:.0%} | {(.10 * p - .06 * (1 - p)) / (s * v):.1f} | {p * .8 * np.expm1(k * .06) / k:.1%}")
