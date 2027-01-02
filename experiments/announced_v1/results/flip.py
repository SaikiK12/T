"""The other half: when a followed order has run its whole length and moved the price, take the opposite side at its end for 55 minutes. Learning days."""
import pathlib,sys; sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[3]),str(pathlib.Path(__file__).resolve().parents[3]/"scripts")]
import numpy as np,pandas as pd, run_announced_orders as ann
o,d,ids,cost=ann.load(); A,B="2025-10-01","2026-06-30"; p=ann.pick(o,d,ids,A,B).reset_index(drop=True); x=pd.read_parquet(ann.DATA/"binance_minutes.parquet"); PX={s:dict(zip(g.t.to_numpy("int64").tolist(),g.o)) for s,g in x.groupby("sym")}; M=ann.M
def px(s,t):
    c=PX.get(s,{})
    for i in range(5):
        if t+i*M in c: return c[t+i*M]
def play(p,least=30,H=55,how=("finished",),K=4,own=True):
    held={}; R=[]; q=p[p.how.isin(how)].sort_values("e")
    for z in q.itertuples():
        held={c:e for c,e in held.items() if e>z.e}
        if z.sym in held or len(held)>=K: continue
        a,b=px(z.sym,z.n),px(z.sym,z.e)
        if not a or not b: continue
        g=1 if z.buy else -1
        if g*1e4*(b/a-1)<least: continue
        c=px(z.sym,z.e+H*M)
        if not c: continue
        held[z.sym]=z.e+H*M; R.append((pd.Timestamp(z.e,unit="ms").strftime("%Y-%m-%d"),z.coin,z.who,-g*1e4*(c/b-1)-max(cost[z.sym],ann.FLOOR),H))
    return pd.DataFrame(R,columns="day coin who bp held".split())
def line(n,r):
    g=ann.daily_gain(r,A,B); y=g.groupby(g.index.str[:7]).mean(); print(f"{n:34s} {len(r):5d} lines {r.bp.mean():+6.1f} bp {(r.bp>0).mean():.0%} {g.mean():+6.2f} $ a day t {ann.t(g):+.1f} worst {g.min():+.0f} best {g.max():+.0f}; "+" ".join(f"{v:+.0f}" for v in y)); return g
f,_=ann.play(p,lambda z:{t:(PX[z.sym][t],1.) for t in (*range(z.n,z.n+5*M,M),*range(z.e,z.e+60*M,M)) if t in PX.get(z.sym,{})},cost); F=line("follow",f)
G=line("flip, moved 30 bp",play(p)); print("link by day",round(np.corrcoef(F,G)[0,1],2)); S=F+G; print(f"both {S.mean():+.2f} t {ann.t(S):+.1f} worst {S.min():+.0f}")
for l in (-1e9,0,15,50,80,120): line(f"  moved {l:.0f}",play(p,l))
for h in (15,30,120): line(f"  {h} minutes",play(p,30,h))
line("  cancelled ones too",play(p,30,55,("finished","terminated")))
z=play(p); w=z.groupby("who").bp.agg(["mean","size"]); print("accounts",len(w),(w["mean"][w["size"]>=5]>0).mean().round(2),"largest",z.who.value_counts(normalize=True).iloc[0].round(2),"without it",z[z.who!=z.who.value_counts().index[0]].bp.mean().round(1),"without best 10 days",round(G.sort_values().iloc[:-10].sum()/len(G),2))
