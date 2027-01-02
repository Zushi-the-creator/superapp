import numpy as np
z=np.load('/tmp/claude-0/s/407773499896/scratchpad/hist.npz',allow_pickle=True); O,C,D,d=z['O'],z['C'],z['DV'],z['dates']
g=np.random.default_rng(7); X={k:[] for k in('rnd60','rnd10','mom60','mom10')}
i0=np.searchsorted(d,np.datetime64('2017-01-01'))
for i in range(i0,len(d)-23,21):
    dv=np.nanmedian(D[i-20:i+1],0); ok=(C[i]>10)&np.isfinite(O[i+1])&np.isfinite(O[i+22])&np.isfinite(C[i-252])&np.isfinite(dv)
    u=np.where(ok)[0]; u=u[np.argsort(-dv[u])[:600]]; r=O[i+22,u]/O[i+1,u]-1; r=np.clip(r,-1,3)
    m=C[i-21,u]/C[i-252,u]; s=np.argsort(-m); b=r.mean()
    for n in(60,10):
        X[f'rnd{n}'].append([r[g.choice(600,n,False)].mean()-b for _ in range(200)]); X[f'mom{n}'].append([r[s[:n]].mean()-b])
print(d[i0],d[-1],'months',len(X['rnd60']))
for k,v in X.items():
    sd=np.mean(np.std(np.array(v),0,ddof=1)); print(k,round(sd*100,2),{f'{e}bp':round((2.8*sd/e*1e4)**2) for e in(8,20,50,100)})
