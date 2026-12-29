# After the read: why December gives nothing. Services, dollars, gain a service, by month and coin; people's dollars; how thin the book is.
import sys; sys.path[:0] = [str(__import__("pathlib").Path(__file__).resolve().parents[3] / "scripts"), str(__import__("pathlib").Path(__file__).resolve().parents[3])]
import numpy as np,pandas as pd,run_people_coins as k
from concurrent.futures import ProcessPoolExecutor
def one(j):
    r=k.day(j); c,d,folder,_=j; x,b,m=k.n.day(c,d,folder); p=x[x.kind=="RPI"]; f=k.w.play(x,b,k.w.fair(j,x,b,m)); far=0.
    return {"coin":c,"month":d[:7],"gain":r["gain"],"services":r["services"],"usd":r["usd"],"people":r["people"],"prints":len(p),"days":1,"open":int((f.usd*0+1).sum()) if len(f) else 0}
if __name__=="__main__":
    with ProcessPoolExecutor(3) as p: a=pd.DataFrame(p.map(one,k.jobs(k.DAYS),chunksize=8))
    t=a.groupby("month").sum(numeric_only=True); n=a.groupby("month").apply(lambda z:z.days.sum()/6,include_groups=False)
    t["gain a day"]=t.gain/n; t["services a day"]=t.services/n; t["dollars a day"]=t.usd/n; t["people a day"]=t.people/n; t["bp of what is served"]=1e4*t.gain/t.usd; t["served/people"]=t.usd/t.people
    print(t.drop(columns=["days","open"]).round(3).T.to_string())
    print(a.pivot_table(index="coin",columns="month",values="gain",aggfunc="sum").round(0).to_string()); print(a.pivot_table(index="coin",columns="month",values="services",aggfunc="sum").to_string()); print((a.pivot_table(index="coin",columns="month",values="people",aggfunc="mean")/1e3).round(1).to_string())
