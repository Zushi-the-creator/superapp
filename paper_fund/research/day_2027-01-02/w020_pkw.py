import json,urllib.request,time,numpy as np
D={}
for t in ['PKW','SPY','XLK']:
    q=urllib.request.Request(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1160000000&period2=1798848000&interval=1mo',headers={'User-Agent':'Mozilla/5.0'})
    try:j=json.load(urllib.request.urlopen(q,timeout=15))['chart']['result'][0]
    except Exception as e: print(t,e); break
    D[t]={time.strftime('%Y-%m',time.gmtime(s+43200)):a for s,a in zip(j['timestamp'],j['indicators']['adjclose'][0]['adjclose']) if a}; print(t,min(D[t]),max(D[t]),j['meta']['regularMarketPrice'])
    time.sleep(1)
for t in ['PKW']:
    if t not in D or 'XLK' not in D: continue
    m=sorted(set(D[t])&set(D['SPY'])&set(D['XLK'])); R={k:np.array([D[k][b]/D[k][a]-1 for a,b in zip(m,m[1:])]) for k in (t,'SPY','XLK')}; y=12/(len(m)-1)
    e=R[t]-R['SPY']; print(t,m[0],m[-1],{k:(round((np.prod(1+v)**y-1)*100,1),'vol',round(v.std()*12**.5*100,1)) for k,v in R.items()},'t vs SPY',round(e.mean()/e.std(ddof=1)*len(e)**.5,2))
for s in ('2008-04','2014-12','2021-12'):
    m=[x for x in sorted(set(D['PKW'])&set(D['SPY'])&set(D['XLK'])) if x>=s]; y=12/(len(m)-1); R={k:np.array([D[k][b]/D[k][a]-1 for a,b in zip(m,m[1:])]) for k in D}
    e=R['PKW']-R['SPY']; f=R['PKW']-R['XLK']; print('since end',s,len(m),{k:(round(float((np.prod(1+v)**y-1)*100),1),'vol',round(float(v.std()*12**.5*100),1),'dd',round(float(((c:=np.cumprod(1+v))/np.maximum.accumulate(np.r_[1,c])[1:]-1).min()*100))) for k,v in R.items()},'t SPY',round(e.mean()/e.std(ddof=1)*len(e)**.5,2),'t XLK',round(f.mean()/f.std(ddof=1)*len(f)**.5,2))
