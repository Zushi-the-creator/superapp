import json,collections,datetime as dt
B=json.load(open('../q3/bars.json'));D=json.load(open('tv.json'))
P=json.load(open('/home/user/superapp/paper_fund/portfolio.json'));own=sorted({o['ticker'] for o in P['orders']}|{'SPY','XLK','QQQ'})
own+= [t for t in B if t not in own and t[0]!='^'][:60-len(own)]
print('times',collections.Counter((dt.datetime.utcfromtimestamp(v[0]['time']).isoformat() if v[0]['time'] else None) for v in D.values()).most_common(5))
print('modes',collections.Counter(v[0]['update_mode'] for v in D.values()),'last_update',collections.Counter(str(v[0]['last_bar_update_time']) for v in D.values()).most_common(4))
S=[r[0] for r in B['SPY'][-3:]][::-1];print(S)
for nm,L in(('sample',own),('all',[t for t in B if t in D])):
  for k,s in enumerate(('','[1]','[2]')):
    out=[]
    for j,f in enumerate(('open','high','low','close','volume')):
      ds=[]
      for t in L:
        y=next((r for r in B[t] if r[0]==S[k]),None)
        if not y or t not in D or D[t][0].get(f+s) is None: continue
        ds.append((abs(D[t][0][f+s]/y[j+1]-1) if y[j+1] else 9,abs(D[t][0][f+s]-y[j+1]),t,D[t][0][f+s],y[j+1]))
      ds.sort(reverse=True)
      if f!='volume': out.append(f"{f} n{len(ds)} exact {sum(d[1]<.00501 for d in ds)} >0.1% {sum(d[0]>.001 for d in ds)} >0.3% {sum(d[0]>.003 for d in ds)} worst {[(d[2],round(d[3],3),round(d[4],3)) for d in ds[:5]]}")
      else: out.append(f"vol median {ds[len(ds)//2][0]:.4%} >1% {sum(d[0]>.01 for d in ds)} >5% {sum(d[0]>.05 for d in ds)} worst {[(d[2],d[3],d[4]) for d in ds[:3]]}")
    print('==',nm,S[k]);print('\n'.join(out))
