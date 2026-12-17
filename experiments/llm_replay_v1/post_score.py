"""R563 post-score decomposition, written after the score (descriptive, not a test).

Reads results/trades.csv and results/calls.csv, recomputes each call card's 7d and 30d momentum at its decision time
with the frozen feats(), and prints the week, unit and momentum-baseline tables FINDINGS.md quotes.
Run: python post_score.py > results/post_score.txt
"""
import numpy as np, pandas as pd

import amend1  # noqa: F401  (patches the schedule)
import replay as r
R = r.HERE / "results"
T = pd.read_csv(R / "trades.csv"); C = pd.read_csv(R / "calls.csv")
sched = r.schedule(False)
k = len(r.read_orders(False))
trades, calls, acts = r.rebuild(False, k)
# momentum direction of each call's card at its decision time
mom = []
for c in calls:
    f = r.feats(c["sym"], c["D"])
    mom.append({"m7": 1 if f["r7"] >= 0 else -1, "m30": 1 if f["r30"] >= 0 else -1, "sym": c["sym"]})
M = pd.DataFrame(mom)
C = pd.concat([C, M], axis=1)
C["agree7"] = (C.dir == C.m7)
for name in ("m7", "m30"):
    C[f"X_{name}"] = C[name] * C.Y
    C[f"Xmn_{name}"] = C[name] * (C.Y - C.groupby("step").Y.transform("mean"))
print("calls n", len(C), "| my dir = 7d momentum", round(C.agree7.mean(), 3), "| my longs", round((C.dir == 1).mean(), 3))
print("call X: mine %+.3f | 7d mom %+.3f | 30d mom %+.3f | always long %+.3f" % (C.X.mean(), C.X_m7.mean(), C.X_m30.mean(), C.Y.mean()))
print("market-neutral X: mine %+.3f | 7d mom %+.3f | 30d mom %+.3f" % (C.X_mn.mean(), C.Xmn_m7.mean(), C.Xmn_m30.mean()))
p_mine, _ = r.flip_p(C.X_mn, C.week); p_m7, _ = r.flip_p(C.Xmn_m7, C.week)
d = C.X_mn - C.Xmn_m7
print("week flip p (up): mine %.4f, 7d mom %.4f; mine minus mom %+.3f" % (p_mine, p_m7, d.mean()))
dis = C[~C.agree7]
print("calls against 7d momentum: n %d, X %+.3f, X_mn %+.3f" % (len(dis), dis.X.mean(), dis.X_mn.mean()))
ag = C[C.agree7]
print("calls with 7d momentum: n %d, X %+.3f, X_mn %+.3f" % (len(ag), ag.X.mean(), ag.X_mn.mean()))
mixed = C.groupby("step").dir.transform(lambda s: s.nunique() > 1)
print("steps with mixed call directions: %d of %d; X_mn on them %+.3f (n %d)" % (C[mixed].step.nunique(), C.step.nunique(), C[mixed].X_mn.mean(), mixed.sum()))
print("\nby week (calls):")
W = C.groupby("week").agg(n=("X", "size"), X=("X", "mean"), X_mn=("X_mn", "mean"), Y=("Y", "mean"), longs=("dir", lambda s: (s == 1).mean()))
print(W.round(3).to_string())
print("\nby week (trades):")
f = T[T.status == "closed"]
TW = T.groupby("week").agg(orders=("X", "size"), X=("X", "mean"), gl=("gross_long", "mean"), longs=("dir", lambda s: (s == 1).mean()))
TW["filled"] = f.groupby("week").size(); TW["net1_R"] = f.groupby("week").net1.sum(); TW["cap1_pct"] = f.groupby("week").cap1.sum() * 100
print(TW.round(3).to_string())
print("\nunit shares (trades, cap1):")
tot = f.cap1.sum()
for u in ("week", "id"):
    g = f.groupby(u).cap1.sum().sort_values()
    print(f"  {u}: total {tot*100:+.2f}%, best {g.index[-1]} {g.iloc[-1]*100:+.2f}%, without it {(tot-g.iloc[-1])*100:+.2f}%; worst {g.index[0]} {g.iloc[0]*100:+.2f}%, without it {(tot-g.iloc[0])*100:+.2f}%")
b = f.sort_values("cap1")
print(f"  trade: best {b.tid.iloc[-1]} {b.id.iloc[-1]} {b.cap1.iloc[-1]*100:+.2f}%, without it {(tot-b.cap1.iloc[-1])*100:+.2f}%")
print("\nfills: orders", len(T), "filled", len(f), "by entry:", T.groupby("entry").status.apply(lambda s: f"{(s=='closed').sum()}/{len(s)}").to_dict())
print("net R by entry type:", f.groupby("entry").net1.agg(["size", "mean"]).round(3).to_dict())
print("net R by dir:", f.groupby("dir").net1.agg(["size", "mean"]).round(3).to_dict())
print("exit kinds:", f.kind.value_counts().to_dict())
print("cost per filled trade (R): 1x->0 gross diff", round((f.gross - f.net1).mean(), 3), "| 2x-1x", round((f.net1 - f.net2).mean(), 3))
print("break-even hit for mean win/loss: %.3f vs hit %.3f" % (-f.net1[f.net1<=0].mean()/(f.net1[f.net1>0].mean()-f.net1[f.net1<=0].mean()), (f.net1>0).mean()))
C.to_csv(R / "calls_mom.csv", index=False)

# ---- the market-neutral call line against momentum
d = C.X_mn - C.Xmn_m7
print("mine minus 7d-mom market-neutral: %+.3f, week flip p up %.4f" % (d.mean(), r.flip_p(d, C.week)[0]))
w = C.groupby("week").X_mn.sum().idxmax()
Cw = C[C.week != w]
print("X_mn without best week %d: %+.3f (p %.4f); 7d mom %+.3f" % (w, Cw.X_mn.mean(), r.flip_p(Cw.X_mn, Cw.week)[0], Cw.Xmn_m7.mean()))
h = C.step < 41
for lab, g in (("steps 1-41", C[h]), ("steps 42-81", C[~h])):
    print(lab, "X %+.3f X_mn %+.3f mom7 X_mn %+.3f" % (g.X.mean(), g.X_mn.mean(), g.Xmn_m7.mean()))
print("X_mn by conf:", C.groupby("conf").X_mn.agg(["size", "mean"]).round(3).to_dict())
print("X_mn by dir:", C.groupby("dir").X_mn.agg(["size", "mean"]).round(3).to_dict())
# 12 week sums of X_mn
print("week sums X_mn:", C.groupby("week").X_mn.sum().round(2).tolist())

# ---- added after the critic (2026-12-17): standard errors, subsets, shape without the best trade
from scipy import stats


def clustered(x, w):
    """Mean, week-clustered SE and one-sided Student p (weeks - 1 df) of x."""
    d = pd.DataFrame({"x": np.asarray(x, float), "w": np.asarray(w)})
    n, m = len(d), d.x.mean()
    g = d.groupby("w").x.agg(["sum", "size"])
    G = len(g)
    se = np.sqrt(((g["sum"] - m * g["size"]) ** 2).sum()) / n * np.sqrt(G / (G - 1))
    return m, se, stats.t.sf(m / se, G - 1)


m, se, p = clustered(C.X_mn, C.week)
print("X_mn week-clustered: mean %+.3f SE %.3f, one-sided t p %.3f (11 df)" % (m, se, p))
print("week 6 share of the X_mn sum: %.2f" % (C[C.week == 6].X_mn.sum() / C.X_mn.sum()))
for c in (1, 2):
    m, se, p = clustered(C[C.conf == c].X_mn, C[C.conf == c].week)
    print("conf %d: n %d, X_mn %+.3f SE %.3f" % (c, (C.conf == c).sum(), m, se))
for lab, g in (("against 7d momentum", dis), ("with 7d momentum", ag)):
    print("%s: n %d, X_mn %+.3f (flip p %.3f); momentum's X_mn on them %+.3f" % (
        lab, len(g), g.X_mn.mean(), r.flip_p(g.X_mn, g.week)[0], g.Xmn_m7.mean()))
b = f.net1.idxmax()
g = f.drop(b)
print("filled trades without the best: n %d, mean net1 %+.3f R, skew %+.2f" % (len(g), g.net1.mean(), g.net1.skew()))
print("orders gross: mine %+.3f R, mirror %+.3f R" % (T.gross.mean(), T.gross_mirror.mean()))
print("funding and other drag at 1x per filled trade: gross - net1 %+.4f R, net1 - net2 %+.4f R" % (
    (f.gross - f.net1).mean(), (f.net1 - f.net2).mean()))
print("calls per step:", C.groupby("step").size().value_counts().sort_index().to_dict())
m, se, p = clustered(C.X, C.week)
print("H3 calls X week-clustered: mean %+.3f SE %.3f" % (m, se))
