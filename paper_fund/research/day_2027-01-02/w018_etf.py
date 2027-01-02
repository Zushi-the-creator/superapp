import json,urllib.request,time,numpy as np
D={}
for t in ['AVLV','DFLV','QVAL','COWZ','SPY','XLK']:
    q=urllib.request.Request(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1400000000&period2=1798848000&interval=1mo',headers={'User-Agent':'Mozilla/5.0'})
    try:j=json.load(urllib.request.urlopen(q,timeout=15))['chart']['result'][0]
    except Exception as e: print(t,e); break
    D[t]={time.strftime('%Y-%m',time.gmtime(s+43200)):a for s,a in zip(j['timestamp'],j['indicators']['adjclose'][0]['adjclose']) if a}; print(t,min(D[t]),max(D[t]),j['meta']['regularMarketPrice'])
    time.sleep(1)
for t in ['AVLV','DFLV','QVAL','COWZ']:
    if t not in D or 'XLK' not in D: continue
    m=sorted(set(D[t])&set(D['SPY'])&set(D['XLK'])); R={k:np.array([D[k][b]/D[k][a]-1 for a,b in zip(m,m[1:])]) for k in (t,'SPY','XLK')}; y=12/(len(m)-1)
    e=R[t]-R['SPY']; print(t,m[0],m[-1],{k:(round((np.prod(1+v)**y-1)*100,1),'vol',round(v.std()*12**.5*100,1)) for k,v in R.items()},'t vs SPY',round(e.mean()/e.std(ddof=1)*len(e)**.5,2))
