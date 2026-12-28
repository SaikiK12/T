import sys; sys.argv=['x','none']; sys.path[:0]=['/tmp/claude-0/s/502728273239/scratchpad/conf/crit3']
from fw import *
from lab import money
a=np.array([acc(r.book(w,u,d)) for w,u,d,n in P])
for W in (.12,.18,.24): print(W,money.decide(a/1e4,W))
for M in (16,14,13): r.MOST=M; x=np.array([acc(r.book(w,u,d)) for w,u,d,n in P]); print('most',M,x.mean(),T(x))
r.MOST=16
# a contract whose step is inflated by a split: u+124 on one name, each closure (random name)
rng=np.random.default_rng(0); m=[]
for k in range(30):
    x=[]
    for w,u,d,n in P: v=u.copy(); v[rng.integers(len(v))]+=124; x.append(acc(r.book(w,v,d)))
    m.append(np.mean(x))
print('split in every closure',np.mean(m),np.std(m)); print('alive',[len(w[0]) for w,_,_,_ in P][:6])
