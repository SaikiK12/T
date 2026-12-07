import pandas as pd, numpy as np
R='./'  # run from the repo root
d=pd.read_csv(R+'experiments/jlphedge_v1/results/gate0/daily.csv',parse_dates=['day'])
J=d[d.book=='J'].set_index('day')['net']; G=d[d.book=='G'].set_index('day')['net']
L=pd.read_csv(R+'experiments/dexvault_v1/results/gate0/llp_periods.csv',parse_dates=['day']).set_index('day')['return']
H=pd.read_csv(R+'experiments/dexvault_v1/results/gate0/hlp_periods.csv',parse_dates=['day'])
# HLP: period starting at 'day' lasting 'days'? check: first row 2025-01-01 days 14 -> period start. spread evenly per day
rows=[]
for _,r in H.iterrows():
    n=int(round(r.days)); g=(1+r['return'])**(1/n)-1
    for k in range(n): rows.append((r.day-pd.Timedelta(days=n-k),g))
Hd=pd.Series(dict(rows)).sort_index()
print('HLP daily-spread', Hd.index.min().date(), Hd.index.max().date(), len(Hd))
D=pd.DataFrame({'J':J,'G':G,'LLP':L,'HLP':Hd})
def bpd(s): s=s.dropna(); return s.mean()*1e4
for per,(a,b) in {'2025-04..12':('2025-04-01','2025-12-31'),'2026 to 11-09':('2026-01-01','2026-11-09'),'12m to 11-09 (crash in)':('2025-10-01','2026-09-30')}.items():
    x=D[a:b]
    mix=x[['LLP','HLP']].dropna().mean(axis=1)
    mix4=x.dropna().mean(axis=1)
    print(per,' '.join(f'{c}:{bpd(x[c]):.2f}' for c in D),'| HLP+LLP:%.2f'%bpd(mix),'| all4:%.2f'%bpd(mix4), 'n',len(x.dropna()))
# monthly corr 2025-04..2026-10
M=D['2025-04-01':'2026-10-31'].resample('MS').mean()*1e4
print(M.round(2).to_string())
print('monthly corr\n',M.corr().round(2))
# crash fortnight 2025-10-01..10-14 sums
c=D['2025-10-01':'2025-10-14'].sum()*1e4; print('crash fortnight bp', c.round(0).to_dict())
# worst day per book and worst day of mixes since 2025-04
x=D['2025-04-01':'2026-11-09']
print('worst day bp', (x.min()*1e4).round(0).to_dict(), 'HLP+LLP', round(x[['LLP','HLP']].dropna().mean(axis=1).min()*1e4), 'all4', round(x.dropna().mean(axis=1).min()*1e4))
# daily sd 2026 and t of mean for mixes
y=D['2026-01-01':'2026-11-09']
for nm,s in [('LLP',y.LLP),('HLP+LLP',y[['LLP','HLP']].dropna().mean(axis=1)),('all4',y.dropna().mean(axis=1))]:
    s=s.dropna(); print(nm,'2026 bp/day %.2f sd %.1f bp naive t %.1f'%(s.mean()*1e4,s.std()*1e4,s.mean()/s.std()*np.sqrt(len(s))))
# --- added: HLP and all books vs funding, and JELLY window
f=pd.read_parquet(R+'data/fundingRate/BTCUSDT.parquet')
def fund(sym):
    f=pd.read_parquet(R+f'data/fundingRate/{sym}.parquet'); f['t']=pd.to_datetime(f.t,unit='ms'); f=f.set_index('t')
    return f['rate'].resample('MS').sum()/f['interval_h'].resample('MS').sum()*8760*100
F=pd.concat([fund(s) for s in ['BTCUSDT','ETHUSDT','SOLUSDT']],axis=1).mean(axis=1)
MM=(D['2025-04-01':'2026-09-30'].resample('MS').mean()*1e4).assign(fund3=F)
print('spearman with 3-coin funding, monthly 2025-04..2026-09 (n=%d):'%len(MM.dropna()), MM.corr('spearman')['fund3'].round(2).to_dict())
print('JELLY window LLP', ' '.join(f'{k.strftime("%m-%d")}:{v*1e4:+.0f}' for k,v in L['2025-03-24':'2025-03-30'].items()))
print(H[(H.day>='2025-03-10')&(H.day<='2025-04-16')].assign(bp=lambda x:x['return']*1e4)[['day','days','bp']].round(1).to_string())
