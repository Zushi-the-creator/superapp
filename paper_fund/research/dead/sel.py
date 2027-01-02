import pickle,json,re,numpy as np,collections
H='/tmp/claude-0/s/407773499896/scratchpad/hist_dead/'
C,un,N,by,meta,cut,d=pickle.load(open(H+'data/cand.pkl','rb'))
L={x['ticker'].upper():x for x in json.load(open(H+'data/iex.json'))}
BAD=re.compile(r'\bwarrants?\b|\brights?\b|\bunits?\b|\bETF\b|\bETN\b|\bfund\b|preferred|\bnotes?\b|iShares|ProShares|Direxion|iPath|VelocityShares',re.I)
q={}
def add(key,row,p,pk,why,sym):
    x=L.get(row['ticker']);lp=x and x['timestamp'][:10]==row['endDate'] and x['tngoLast'] or None
    nm=''
    ms=meta.get(row['ticker'],[])
    if len(ms)==1:nm=ms[0][1] or ''
    if BAD.search(nm):return
    q[(row['ticker'],row['startDate'],row['endDate'])]=dict(sym=sym,p=p,pk=pk,lp=lp,r=(lp or np.nan)/max(p,.01),ex=row['exchange'],nm=nm,why=why,ms=ms,nrows=len(by[row['ticker']]))
for s,p,pk,mx,a,b,rows in C:
    for r in rows:
        if r['assetType']!='Stock' or (r['endDate']>='2026-12-28' and r['exchange'] in('NYSE','NASDAQ','AMEX','NYSE MKT','NYSE ARCA','BATS') and False):continue
        if r['startDate']>b or r['endDate']<a:continue
        add(s,r,p,pk,'dead' if r['endDate']<'2026-12-28' else 'alive',s)
U={x[0]:x for x in un}
for t in by:
    if re.fullmatch('[A-Z]{4}Q',t):
        u=[u for u in U if len(u)>=2 and t.startswith(u[:3]) and U[u][1]<100]
        if u and t[3] not in 'W':
            u=min(u,key=lambda u:U[u][1])
            for r in by[t]:
                if r['endDate']>='2016' and r['startDate']<U[u][5]: add(t,r,U[u][1],U[u][2],'Q',u)
v=list(q.items());rr=np.array([x['r'] for _,x in v])
print(len(v),collections.Counter(x['why'] for _,x in v),'nolast',np.isnan(rr).sum(),collections.Counter(x['why'] for _,x in v if np.isnan(x['r'])))
for t in(2,1,.7,.5,.3,.2,.1,.05,.02):print(t,(rr>=t).sum(),[sum(1 for _,x in v if x['r']>=t and x['why']==w) for w in('dead','alive','Q')])
pickle.dump(q,open(H+'data/q.pkl','wb'))
for k,x in v:
    if x['why']=='alive' and x['r']>=.5:print(k[0],x['ex'],x['nm'][:25],end='; ')
print()
for t in 'FRC SBNY ENDP SYMC JCP CHK HTZ RAD WFT DNR YELL BBBY SQ DISCA'.split():print(t,U.get(t),[(k,x['p'],x['lp']) for k,x in v if x['sym']==t])
