"""Number of trades by hour only (no price kept): when do the eleven contracts wake up on Sunday night and Monday, before and after 25 October? Three contracts of the main list beside."""
import json,time,urllib.request,numpy as np,pandas as pd
at=lambda d:int(pd.Timestamp(d,tz="UTC").timestamp()*1000)
def q(b):
    for k in range(7):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request("https://api.hyperliquid.xyz/info",json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=30))
            if d is not None: return d
        except Exception: pass
        time.sleep(2*(k+1))
rows=[]
for c in "BB BIRD BOT BX DKNG EBAY NCLD SHAZ URNM ZM RIVN GME HIMS COST LLY".split():
    for a,b in (("2026-06-01","2026-08-20"),("2026-08-20","2026-11-09 04:00")):
        rows+=[(c,x["t"],int(x["n"])) for x in q({"type":"candleSnapshot","req":{"coin":"xyz:"+c,"interval":"1h","startTime":at(a),"endTime":at(b)-1}}) or []]; time.sleep(.3)
t=pd.DataFrame(rows,columns=["c","t","n"]).drop_duplicates(["c","t"]); d=pd.to_datetime(t.t,unit="ms",utc=True).dt.tz_convert("America/New_York"); t["d"],t["h"]=d.dt.dayofweek,d.dt.hour; t["late"]=d>=pd.Timestamp("2026-10-25",tz="America/New_York")

order=[(6,h) for h in range(16,24)]+[(0,h) for h in range(0,12)]
for late in (False,True):
    g=t[t.late==late]; p=g.groupby(["c","d","h"]).n.mean().unstack([1,2])
    print("\nfrom 25 October" if late else "\n1 June to 24 October: mean trades an hour, Sunday 16h to Monday 11h New York"); print(p[[o for o in order if o in p.columns]].round(0).astype("Int64").to_string())
