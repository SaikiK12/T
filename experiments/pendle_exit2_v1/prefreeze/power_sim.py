import sys,random; sys.path.insert(0,'scripts'); sys.path.insert(0,'.')
import run_pendle_exit2 as x, run_pendle_pt as rp
rp.B_BOOT=2000
recs=x.load_r551()
nb=[r['market'] for r in recs if rp.in_book(r) and r['exit_status']=='no price']
rng=random.Random(554)
for m in (0,2,4,6,8,10,14,29):
    res=[]
    for trial in range(6 if 0<m<29 else 1):
        hit=set(rng.sample(nb,m))
        new=[]
        for r in recs:
            y=dict(r)
            if r['market'] in nb:
                v = 0.1*(r['a0'] or 1) if r['market'] in hit else r['v2']
                y['v1']=y['v2']=v
            new.append(y)
        # summarise uses B_BOOT default arg bound at def time; acceptable
        out,_=rp.summarise(new)
        res.append((out['verdict'][:6], round(out['y_book_1x']['v2'],2), round(out['null_low_v2'],2), round(out['threshold_v1'],2), round(out['y_book_1x']['v1'],2)))
    print(m,res)
