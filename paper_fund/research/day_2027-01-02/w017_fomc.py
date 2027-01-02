import numpy as np, pandas as pd
ev={2015:'1-28 3-18 4-29 6-17 7-29 9-17 10-28 12-16',2016:'1-27 3-16 4-27 6-15 7-27 9-21 11-2 12-14',
2017:'2-1 3-15 5-3 6-14 7-26 9-20 11-1 12-13',2018:'1-31 3-21 5-2 6-13 8-1 9-26 11-8 12-19',
2019:'1-30 3-20 5-1 6-19 7-31 9-18 10-30 12-11',2020:'1-29 4-29 6-10 7-29 9-16 11-5 12-16',
2021:'1-27 3-17 4-28 6-16 7-28 9-22 11-3 12-15',2022:'2-2',}
ev[2022]='1-26 3-16 5-4 6-15 7-27 9-21 11-2 12-14'
ev[2023]='2-1 3-22 5-3 6-14 7-26 9-20 11-1 12-13'
ev[2024]='1-31 3-20 5-1 6-12 7-31 9-18 11-7 12-18'
ev[2025]='1-29 3-19 5-7 6-18 7-30 9-17 10-29 12-10'
ev[2026]='1-28 3-18 4-29 6-17 7-29 9-16 10-28 12-9'
z=np.load('/tmp/claude-0/s/407773499896/scratchpad/h3/hist.npz')
D=pd.DatetimeIndex(z['dates']);tk=list(z['tickers']);O=z['O'];C=z['C']
E=pd.DatetimeIndex([f'{y}-{x}' for y in ev for x in ev[y].split()]);ix=D.get_indexer(E)
print('events',len(E),'missing from sessions',(ix<0).sum(), E[ix<0]); 
n=len(D);isE=np.zeros(n,bool);isE[ix]=1
near=np.zeros(n,bool)
for i in ix: near[max(0,i-2):i+3]=1
wd=D.weekday.values;yr=D.year.values
W={'W1 oD-1>oD':(-1,'O',0,'O'),'W2 oD-1>cD':(-1,'O',0,'C'),'W3 oD>cD':(0,'O',0,'C'),'W4 oD>oD+1':(0,'O',1,'O')}
for a in ('SPY','XLK'):
  P={'O':O[:,tk.index(a)].astype(float),'C':C[:,tk.index(a)].astype(float)}
  for w,(i0,p0,i1,p1) in W.items():
    r=np.full(n,np.nan);k=np.arange(1,n-1);r[k]=P[p1][k+i1]/P[p0][k+i0]-1
    out=[]
    for lo,hi in((2015,2020),(2021,2026)):
      m=(yr>=lo)&(yr<=hi)&np.isfinite(r)
      base={q:r[m&~near&(wd==q)] for q in range(5)}
      e=m&isE; x=r[e]-np.array([base[q].mean() for q in wd[e]])
      c=np.concatenate([base[q]-base[q].mean() for q in set(wd[e])])
      t=x.mean()/np.sqrt(x.var(ddof=1)/len(x)+c.var(ddof=1)/len(c))
      net=r[e].mean()-.001
      out.append(f"{lo}: n={len(x)} gross {r[e].mean()*1e4:+.1f}bp net {net*1e4:+.1f} aftertax {(net*.75 if net>0 else net)*1e4:+.1f} vsctl {x.mean()*1e4:+.1f} t={t:+.2f} tnet={net/(r[e].std(ddof=1)/len(x)**.5):+.2f} win {np.mean(r[e]>.001):.0%}")
    print(a,w,'|',' || '.join(out))
