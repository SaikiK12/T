"""After the read, no word: what the book asks of a small account. python experiments/xyzwinter_v1/results/margin.py
For a cap on one contract (share of capital), the net a week-end, the mean amount really held and the worst points inside the four hours."""
import numpy as np
import pandas as pd

import controls as C

W = C.W
AGAINST = []                                                        # per cent, each leg's worst minute inside the four hours


def play(p, days, gross, cap):
    d = C.at(p, days, 48)
    d["rel"] = d.move - d.groupby("friday").move.transform("median")
    px, out = {c: g.set_index("t") for c, g in p.groupby("coin")}, []
    for f, g in d.groupby("friday"):
        up, down = g[g.rel <= -W.MOVE], g[g.rel >= W.MOVE]
        if len(g) < W.LEAST or up.empty or down.empty:
            continue
        side = min(gross / 2, cap * min(len(up), len(down)))                     # the two sides stay equal
        gain = low = big = 0.0
        for leg, sign in ((up, 1), (down, -1)):
            each = side / len(leg)
            big = max(big, each)
            for r in leg.itertuples():
                x = px[r.coin].loc[int(f.value // 10 ** 6) + 3 * W.DAY]
                gain += each * (sign * r.after_next - W.COST)                    # entry at the next trade, the hard reading
                low += each * 1e4 * ((x.l / x.o - 1) if sign > 0 else (1 - x.h / x.o))
                AGAINST.append(100 * ((x.l / x.o - 1) if sign > 0 else (1 - x.h / x.o)))
        out.append((f, 2 * side, gain, low, big))
    return pd.DataFrame(out, columns="friday held gain low big".split()).set_index("friday")


if __name__ == "__main__":
    for lab, f, days in (("winter", "winter", W.days(W.FIRST, W.LAST)), ("May to September", "seen", W.days("2026-05-01", "2026-09-25"))):
        p = pd.read_parquet(W.DATA / f"{f}.parquet")
        AGAINST.clear()
        play(p, days, 2.9, .15)
        a = -np.array(AGAINST)
        print(f"{lab}: of {len(a)} legs, {(a > 2.5).sum()} went more than 2.5% against, {(a > 5).sum()} more than 5%, {(a > 10).sum()} more than 10%, {(a > 15).sum()} more than 15%, worst {a.max():.1f}%")
        for gross, cap in ((2.9, 9), (2.9, .3), (2.9, .15), (1, .15)):
            x = play(p, days, gross, cap)
            k = 0.2 * 45 / 365
            print(f"{lab:17s} {gross} x capital, one contract at most {cap:>4} x: held {x.held.mean():.2f} x, {x.gain.mean():+6.1f} bp of capital a week-end (t {W.tstat(x.gain):+.2f}), {x.gain.mean() * k:+.2f} euros a day on 2,000 before the cash its margin gives up, "
                  f"worst week-end {x.gain.min() * .2:+.0f} euros, every leg at its worst minute together {x.low.min() / 100:+.1f}% of capital, largest leg {x.big.max():.2f} x")
