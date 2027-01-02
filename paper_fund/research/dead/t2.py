import re,requests,pickle,csv,json
KEY=re.search(r'os\.environ\.get\("TIINGO_API_KEY",\s*"([^"]+)"',open('/home/user/superapp/backend/data_cache.py').read()).group(1)
H='/tmp/claude-0/s/407773499896/scratchpad/hist_dead/'
s=requests.Session();s.headers.update({'Authorization':'Token '+KEY})
C,un,N,by,meta,cut,d=pickle.load(open(H+'data/cand.pkl','rb'))
for u,p in [('iex',{}),('tiingo/daily/prices',{}),('tiingo/daily/US000000000296/prices',dict(startDate='2018-05-20',format='csv'))]:
    r=s.get('https://api.tiingo.com/'+u,params=p,timeout=60);print(u,r.status_code,len(r.content),r.text[:300])
    if r.status_code==429:break
    if u=='iex' and r.ok:
        J=r.json();open(H+'data/iex.json','w').write(r.text);T={x['ticker'].upper():x for x in J};print(len(J),sum(c[0] in T for c in C),{t:T.get(t) for t in('TWTR','CELG')})
Q=[t for t in by if re.fullmatch('[A-Z]{4}Q',t) and any(r['startDate']<'2026' and r['endDate']>'2016' for r in by[t])]
U={x[0]:x for x in un}
print('Q',len(Q)); hit=[(q,[u for u in U if len(u)>=2 and q.startswith(u[:3]) and U[u][1]<60],by[q][0]['startDate'],by[q][0]['endDate'],meta.get(q,[('','')])[0][1]) for q in Q]
hit=[h for h in hit if h[1]];print(len(hit));print('\n'.join(map(str,hit[:400:3])))
