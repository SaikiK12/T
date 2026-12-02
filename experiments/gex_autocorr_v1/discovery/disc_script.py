"""R540 discovery, 2023 only, with the frozen script's own functions (run before the freeze; prints DISC only)."""
import sys, time, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/T")
import numpy as np
from scripts import run_gex_autocorr as G
s = time.time()
frames = {c: G.coin_frame(c, sym) for c, sym in G.COINS.items()}
print(f"built in {time.time() - s:.0f} s")
w = G.window(frames, *G.DISC)
for c, d in w.items():
    print(c, "days", int(d.ac5.notna().sum()), "gib median %+.3f sd %.3f share short %.2f" % (d.gib.median(), d.gib.std(), (d.gib < 0).mean()),
          "mech5 median %+.3f" % d.mech5.median(), "ac5 mean %+.4f" % d.ac5.mean())
for h in G.HS:
    r = G.fit(w, h)
    print(f"DISC h{h}: pooled {r['slope']:+.4f} (se {r['se']:.4f}, t {r['t']:+.2f}) | "
          + " | ".join(f"{c} {r[c]['slope']:+.4f} (se {r[c]['se']:.4f}, t {r[c]['t']:+.2f})" for c in G.COINS))
r = G.fit(w, 5, x="gib"); print(f"DISC gib linear h5: pooled {r['slope']:+.4f} (t {r['t']:+.2f})", {c: round(r[c]['t'], 2) for c in G.COINS})
ex = {c: d.drop(columns=["mech5"]).rename(columns={"mech_ex5": "mech5"}) for c, d in w.items()}
r = G.fit(ex, 5); print(f"DISC ex-blocks h5: pooled {r['slope']:+.4f} (t {r['t']:+.2f})", {c: round(r[c]['t'], 2) for c in G.COINS})
pl = G.placebo(w, 5, n=200)
r5 = G.fit(w, 5)
print("DISC placebo h5: pct below %.3f, p05 %+.4f p95 %+.4f" % (np.mean(pl < r5["slope"]), np.quantile(pl, .05), np.quantile(pl, .95)))
print("DISC decide (for the record, decides nothing):", G.decide(r5, G.fit(ex, 5)))
