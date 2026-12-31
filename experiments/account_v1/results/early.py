"""Start small at the first pass, or wait for the second? Every rule of registry/headline_t.csv read twice on days that do not touch (pair_clean = yes).
A purse is what one lead may lose. The path between the two known ends (0 and the second t) is taken as a Brownian bridge: chance to touch the end of the purse on the way = exp(-2 s (s + x) / k^2).
usage: python experiments/account_v1/results/early.py"""
import pandas as pd,numpy as np
d=pd.read_csv("registry/headline_t.csv"); d=d[(d.pair_clean=="yes")&d.t_first.notna()&d.t_fresh.notna()]
rng=np.random.default_rng(1)
def pay(t,k,stop=1.):  # k: swing of the whole second window, in purses
    x=t*k; p=np.where(x<=-stop,1,np.exp(-2*stop*(stop+x)/k**2)); return -stop*p+x*(1-p)
drop={"R1445","R1446"}
for name,y in (("t first >= 2",d[d.t_first>=2]),("t first >= 1.4",d[d.t_first>=1.4]),("2026-12 lanes, >=1.4",d[(d.t_first>=1.4)&(d.id.str[1:].astype(int)>=1400)]),(">=2 without tonight's two",d[(d.t_first>=2)&~d.id.isin(drop)])):
    t=y.t_fresh.values; print(f"{name}: {len(t)} rules, {(t>0).mean():.0%} above zero, mean t {t.mean():+.2f}")
    for k in (.5,1,2):
        g=pay(t,k); b=rng.choice(g,(20000,len(g))).mean(1); s=np.sort(g)[::-1]; print(f"   swing {k} purse: {g.mean():+.2f} purses a lead (error {b.std():.2f}, chance under zero {np.mean(b<0):.0%}), without the two best {s[2:].mean():+.2f}, purses lost whole or nearly {np.mean(g<-.9):.0%}")
