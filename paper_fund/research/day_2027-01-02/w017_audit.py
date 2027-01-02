import numpy as np,pandas as pd
src=open('/home/user/superapp/paper_fund/research/day_2027-01-02/w017_fomc.py').read().split("z=np")[0]
ns={};exec(src,ns);E=[pd.Timestamp(f'{y}-{x}') for y in ns['ev'] for x in ns['ev'][y].split()]
z=np.load('/tmp/claude-0/s/407773499896/scratchpad/h3/hist.npz');t=list(z['tickers']);D=pd.DatetimeIndex(z['dates'])
rng=np.random.default_rng(1)
for a in('SPY','XLK'):
  o=pd.Series(z['O'][:,t.index(a)].astype(float),D);c=pd.Series(z['C'][:,t.index(a)].astype(float),D)
  S={'W1':o/o.shift(1)-1,'W2':c/o.shift(1)-1,'W3':c/o-1,'W4':o.shift(-1)/o-1,'late oD-2>oD':o/o.shift(2)-1,'cD-1>cD':c/c.shift(1)-1,'cheat':None}
  for w,s in S.items():
    if s is None: continue
    for lo,hi in((2015,2020),(2021,2026)):
      e=[d for d in E if lo<=d.year<=hi];x=s.loc[e].dropna();q=s[(s.index.year>=lo)&(s.index.year<=hi)&~s.index.isin(e)].dropna()
      dm=x-q.groupby(q.index.weekday).mean().reindex(x.index.weekday).values
      bs=[q.sample(len(x),random_state=int(k)).mean() for k in rng.integers(1e9,size=1000)]
      print(a,w,lo,len(x),f'gross {x.mean()*1e4:.1f}bp net {x.mean()*1e4-10:.1f} tnet {(x.mean()-.001)/x.sem():.2f} vsctl {dm.mean()*1e4:.1f} t {dm.mean()/dm.sem():.2f} randpct {np.mean(np.array(bs)<x.mean()):.2f}')
