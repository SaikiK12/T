"""M583 (PROP1): what is a challenge ticket worth to a trader whose trades have no edge before costs?

Everything is in % of the account. A ticket buys D of someone else's money to lose. Each trade risks r, aims at m*r, costs
c*r. Zero edge: a win has probability 1/(1+m). Drift -c*r and variance m*r^2 a trade, so theta = 2c/(m r), and
  one phase (target T, fixed loss D):   p = (e^(theta D) - 1)/(e^(theta(D+T)) - 1)     -> D/(D+T) without cost
  funded, all profits withdrawn, a new account after each reward:   W = (1 - e^(-theta D))/theta   -> D without cost
  value of the ticket = p1 * p2 * split * W, plus the fee refunded at the first reward, less the fee.
The cost of a trade matters only through c/m: small costs against a wide stop, and large wins against the loss.

`simulate` plays the FTMO 2-step rules trade by trade: 10% then 5% targets, fixed 10% loss, 5% a day, 4 trading days a phase,
one position at a time, rewards every 14 days (10 trading days) on a closed profit of at least 0.2%, 80% split, fee back with
the first reward, two years at most. Sources of the rules: docs/archive/PROP_FIRMS.md.

usage: python scripts/prop_ticket.py
"""
import numpy as np


def formula(c, m=2.0, r=1.0, D=10.0, targets=(10.0, 5.0), split=0.8):
    th = 2 * c / (m * r)
    if th < 1e-9:
        return float(np.prod([D / (D + t) for t in targets])), D * split
    p = np.prod([np.expm1(th * D) / np.expm1(th * (D + t)) for t in targets])
    return float(p), float(-np.expm1(-th * D) / th * split)


def with_edge(sharpe, vol, D=0.10, targets=(0.10, 0.05), split=0.8):
    """A book of annual Sharpe `sharpe` after costs and annual volatility `vol`, no time limit: chance of passing both phases, rewards
    in total as a share of the account, years to the end of the phases, and rewards a year while funded. Only sharpe/vol sets the first two."""
    lam, mu = 2 * sharpe / vol, sharpe * vol
    ps = [np.expm1(-lam * D) / np.expm1(-lam * (D + t)) for t in targets]
    years = (targets[0] * ps[0] - D * (1 - ps[0])) / mu + ps[0] * (targets[1] * ps[1] - D * (1 - ps[1])) / mu
    return float(np.prod(ps)), float(np.prod(ps) * split * np.expm1(lam * D) / lam), float(years), split * mu


def walk(sharpe, vol, n=4000, years=30, D=0.10, targets=(0.10, 0.05), split=0.8, seed=0):
    """The same by daily steps, rewards every 21 days: chance of passing, rewards in total, years in the phases."""
    g = np.random.default_rng(seed)
    x, ph, paid, t = np.zeros(n), np.zeros(n, int), np.zeros(n), np.zeros(n)
    T = np.array([*targets, np.inf, np.inf])
    passed = np.zeros(n, bool)
    for d in range(252 * years):
        on = ph < 3
        if not on.any():
            break
        t += ph < 2
        x = np.where(on, x + sharpe * vol / 252 + vol / np.sqrt(252) * g.standard_normal(n), x)
        ph[on & (x <= -D)] = 3
        up = (ph < 2) & (x >= T[ph])
        passed |= up & (ph == 1)
        ph[up] += 1
        x[up] = 0
        if d % 21 == 20:
            f = (ph == 2) & (x > 0)
            paid[f] += split * x[f]
            x[f] = 0
    return float(passed.mean()), float(paid.mean()), float(t.mean() / 252)


def replay(daily, scale=1.0, n=4000, years=6, D=0.10, stop=0.05, targets=(0.10, 0.05), split=0.8, cycle=10, block=5, seed=0):
    """A ticket played with a book's own daily returns (a numpy array, drawn in blocks of `block` days), times `scale`: chance of passing, rewards in
    total as a share of the account, count of rewards, years in the phases, share of accounts lost by the end. A day at or below -`stop` ends it."""
    g = np.random.default_rng(seed)
    k = 252 * years // block
    r = scale * daily[(g.integers(0, len(daily) - block + 1, (n, k))[:, :, None] + np.arange(block)).reshape(n, -1)]
    x, ph, paid, count, since, t = np.zeros(n), np.zeros(n, int), np.zeros(n), np.zeros(n, int), np.zeros(n, int), np.zeros(n)
    T, passed = np.array([*targets, np.inf, np.inf]), np.zeros(n, bool)
    for d in range(r.shape[1]):
        on = ph < 3
        t += ph < 2
        x += np.where(on, r[:, d], 0)
        ph[on & ((x <= -D) | (r[:, d] <= -stop))] = 3
        up = (ph < 2) & (x >= T[ph])
        passed |= up & (ph == 1)
        ph[up] += 1
        x[up], since[up] = 0, 0
        since += ph == 2
        pay = (ph == 2) & (since >= cycle) & (x >= 0.002)
        paid[pay] += split * x[pay]
        count[pay] += 1
        x[pay], since[pay] = 0, 0
    return float(passed.mean()), float(paid.mean()), float(count.mean()), float(t.mean() / 252), float((ph == 3).mean())


def simulate(c, m=2.0, r=1.0, per_day=1, edge=0.0, n=20000, days=520, D=10.0, daily=5.0, targets=(10.0, 5.0),
             split=0.8, cycle=10, seed=0):
    """Per ticket: passed both phases, rewards (in % of the account, before refusal), count, trading days used.
    `edge` is added to the expectancy of a trade, in R. A trade risks at most the room left, and aims no further than the target."""
    g = np.random.default_rng(seed)
    x = np.zeros(n)                     # balance against the start of the current account
    phase = np.zeros(n, int)            # 0, 1: evaluation; 2: funded; 3: over
    traded = np.zeros(n, int)
    paid = np.zeros(n)
    count = np.zeros(n, int)
    used = np.zeros(n, int)
    passed = np.zeros(n, bool)
    T = np.array([*targets, np.inf, np.inf])
    for _ in range(days):
        live = phase < 3
        if not live.any():
            break
        used += live
        start = x.copy()
        for _ in range(per_day):
            on = live & (x > start - daily + r + 1e-9) & (x < T[phase]) & (x > -D + 1e-9)
            risk = np.minimum(r, (x + D) / (1 + c))
            win = np.minimum(m * risk, np.where(phase < 2, T[phase] - x + c * risk, np.inf))
            win = np.maximum(win, 0.2 * risk)
            p = (risk + edge * risk) / np.maximum(risk + win, 1e-12)
            x = np.where(on, x + np.where(g.random(n) < p, win, -risk) - c * risk, x)
        traded += live
        dead = live & (x <= -D + 1e-9)
        phase[dead] = 3
        up = live & ~dead & (phase < 2) & (x >= T[phase] - 1e-9) & (traded >= 4)
        passed |= up & (phase == 1)
        phase[up] += 1
        x[up] = 0
        traded[up] = 0
        pay = live & ~dead & ~up & (phase == 2) & (traded >= cycle) & (x >= 0.2)
        paid[pay] += split * x[pay]
        count[pay] += 1
        x[pay] = 0
        traded[pay] = 0
    return passed, paid, count, used


def ticket(paid, count, fee, refuse=0.0, seed=1):
    """Net result of a ticket in % of the account; each reward is refused with probability `refuse`, and refusal ends the account."""
    g = np.random.default_rng(seed)
    if refuse:
        keep = np.minimum(count, g.geometric(refuse, len(count)) - 1)
        frac = np.where(count > 0, keep / np.maximum(count, 1), 0)
        return paid * frac + fee * (keep > 0) - fee
    return paid + fee * (count > 0) - fee


def main():
    print("against FTMO's published figures: rewards per ticket, mean reward and rewards per ticket in % of the account (cost 0.03 R, no refusal)")
    for m in (1, 2, 3):
        _, paid, k, _ = simulate(0.03, m)
        print(f"  {m}:1 | {k.mean():.2f} | {paid.sum() / k.sum():.2f} | {paid.mean():.2f}")
    print("with an edge, in R a trade (3:1, cost 0.03 R): passed, paid at least once, rewards in % of the account")
    for e in (0.0, 0.05, 0.10, 0.15):
        ok, paid, k, _ = simulate(0.03, 3, edge=e)
        print(f"  {e:4.2f} | {ok.mean():.2f} | {np.mean(k > 0):.2f} | {paid.mean():.2f}")
    print("a slow book with an edge, no time limit: Sharpe after costs, volatility | passed, rewards in % of the account, years in the phases: formula | daily steps")
    for S, v in ((0.1, 0.10), (0.3, 0.10), (0.3, 0.05), (0.5, 0.10), (0.5, 0.20), (1.0, 0.10)):
        P, W, y, rate = with_edge(S, v)
        q = walk(S, v)
        print(f"  {S:.1f} {v:.0%} | {P:.2f} {100 * W:5.1f} {y:4.1f} | {q[0]:.2f} {100 * q[1]:5.1f} {q[2]:4.1f} | {100 * rate:.1f}% of the account a year once funded")
    print("cost in R, reward:risk | pass formula, simulated | paid at least once | rewards, % of account: formula, simulated | days used, median")
    for m in (1, 2, 3):
        for c in (0.0, 0.03, 0.10, 0.20):
            P, W = formula(c, m)
            ok, paid, k, used = simulate(c, m)
            print(f"  {c:4.2f}  {m}:1 | {P:5.3f} {ok.mean():5.3f} | {np.mean(k > 0):5.3f} | {P * W:5.2f} {paid.mean():5.2f} | {np.median(used):4.0f}")
    print("\nFTMO 2-step, risk 1%, reward 3:1, one trade a day: net per ticket in euros, and the share of tickets that lose the fee")
    for acc, fee in ((10000, 89), (10000, 71.2), (100000, 540)):
        for c in (0.03, 0.06, 0.10):
            _, paid, k, used = simulate(c, 3)
            row = []
            for q in (0, 0.25, 0.5, 0.75):
                v = ticket(paid, k, 100 * fee / acc, q) * acc / 100
                row.append(f"{v.mean():7.0f} ({np.mean(v < 0):.0%})")
            print(f"  {acc:6d} fee {fee:5.1f} cost {c:.2f} R | refused 0, 25, 50, 75%: " + " ".join(row) + f" | trading days, mean {used.mean():.0f}")


if __name__ == "__main__":
    main()
