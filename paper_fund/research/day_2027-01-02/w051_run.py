import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
S='/tmp/claude-0/s/407773499896/scratchpad/'
z=np.load(S+'h3/hist.npz');T=[str(t) for t in z['tickers']];D=pd.DatetimeIndex(z['dates']);O=z['O'].astype(float);DV=z['DV'].astype(float)
d=pd.read_parquet(S+'imp_data/stock_dividend_events.parquet');d['s']=d.symbol.str.replace('.','-',regex=False);d['dt']=pd.to_datetime(d.report_date);d=d[(d.dt<='2026-12-31')&(d.dt>='2014-01-01')]
d=d[pd.to_numeric(d.amount,errors='coerce')>0].drop_duplicates(['s','dt'])
ix={t:i for i,t in enumerate(T)};d=d[d.s.isin(ix)];d['j']=d.s.map(ix);d['m']=d.dt.dt.year*12+d.dt.dt.month-1
M0=2014*12;nM=13*12;EX=np.zeros((nM,len(T)),bool);EX[d.m-M0,d.j]=True
mon=D.year*12+D.month-1;first=[int(np.argmax(mon==m)) for m in range(2016*12,2027*12)]+[len(D)-1]   # last round ends at last open
months=np.arange(2016*12,2027*12);OO=pd.DataFrame(O).ffill(limit=5).values   # gaps only
dvs=pd.DataFrame(DV).rolling(63,min_periods=40).mean().values
spy,xlk=ix['SPY'],ix['XLK'];R=[]
for a,b in zip(first[:-1],first[1:]): R.append(OO[b]/OO[a]-1)
R=np.array(R);R[~np.isfinite(R)]=np.nan
def univ(i,k):
    a=first[i]-1;v=np.where(np.isfinite(dvs[a])&np.isfinite(z_C[a])&np.isfinite(R[i]),dvs[a],0);v[[spy,xlk]]=0;u=np.argsort(-v)[:k];return u[v[u]>0]
z_C=z['C'];UN=[univ(i,600) for i in range(132)]
# R finite: names without an open at the end are dropped; count them
lost=sum(int((np.isfinite(O[first[i]])&~np.isfinite(R[i])&(np.nan_to_num(dvs[first[i]-1])>np.sort(np.nan_to_num(dvs[first[i]-1]))[-600])).sum()) for i in range(132));print('names lost inside a month',lost)
def sig(i,lag=0):
    k=months[i]-M0-lag;h=EX[k-12:k];n=h.sum(0);pay=(n>=1)&(n<=8);return pay,np.where(n>=3,EX[k-3],EX[k-12])&pay
def book(sel):
    g=[];c=[];w0=np.zeros(len(T))
    for i,s in enumerate(sel):
        w=np.zeros(len(T));w[s]=1/len(s);c.append(5e-4*np.abs(w-w0).sum());r=np.nan_to_num(R[i]);g.append(w@r);w0=w*(1+r)/(1+w@r)
    return np.array(g),np.array(c)
t=lambda x:x.mean()/x.std(ddof=1)*len(x)**.5
yr=months//12
def tax(r,y,each=True):
    v=1.;base=1.;cf=0.
    for Y in np.unique(y):
        s=v;v*=np.prod(1+r[y==Y])
        if each:
            g=v-s+cf;v-=.25*max(g,0);cf=min(g,0)
    if not each:v-=.25*(v-1)
    return v**(1/len(np.unique(y)))-1
def alpha(x,m):
    X=np.c_[np.ones(len(m)),m];b,*_=np.linalg.lstsq(X,x,rcond=None);e=x-X@b;V=np.linalg.inv(X.T@X)*(e@e)/(len(m)-2);return b[0]*12,b[0]/V[0,0]**.5,b[1]
PE={'sel':yr<2022,'chk':yr>=2022,'all':yr>0};rs,rx=R[:,spy],R[:,xlk]
def rep(nm,net,p):
    for q,k in PE.items():
        e=net[k]-p[k];a=alpha(net[k],rs[k]);print(f"{nm:9s}{q} net/yr after tax {tax(net[k],yr[k])*100:5.1f} | P {tax(p[k],yr[k])*100:5.1f} SPY {tax(rs[k],yr[k],False)*100:5.1f} XLK {tax(rx[k],yr[k],False)*100:5.1f} | vs P {e.mean()*1200:+.2f}/yr t {t(e):+.2f} sd {e.std()*12**.5*100:.1f} | alpha SPY {a[0]*100:+.1f} t {a[1]:+.2f} beta {a[2]:.2f} | vs SPY t {t(net[k]-rs[k]):+.2f}")
res={};rng=np.random.default_rng(51)
for nm,top in (('V1',600),('V2',200)):
    U=[u[:top] for u in UN];P=[u[sig(i)[0][u]] for i,u in enumerate(U)];Q=[u[sig(i)[1][u]] for i,u in enumerate(U)]
    hit=np.mean([EX[months[i]-M0][q].mean() for i,q in enumerate(Q)]);oth=np.mean([EX[months[i]-M0][np.setdiff1d(p,q)].mean() for i,(p,q) in enumerate(zip(P,Q))])
    g,c=book(Q);gp,cp=book(P);print(nm,'names',np.mean([len(q) for q in Q]),'of payers',np.mean([len(p) for p in P]),f'ex-date came in month {hit:.2f}, others {oth:.2f}; cost/yr {c.mean()*1200:.2f}% P {cp.mean()*1200:.2f}%')
    rep(nm,g-c,gp-cp);res[nm]=(g-c,gp-cp)
    for q,k in PE.items():print('   gross vs P',q,f'{(g-gp)[k].mean()*1200:+.2f}/yr t {t((g-gp)[k]):+.2f}')
    rd=np.array([[R[i][rng.choice(p,len(q),replace=False)].mean() for i,(p,q) in enumerate(zip(P,Q))] for _ in range(500)])
    for q,k in PE.items():print('   beats random',q,(g[k].mean()>rd[:,k].mean(1)).mean())
    for L in (1,2):
        QL=[u[(EX[months[i]-M0-3-L]&(EX[months[i]-M0-12:months[i]-M0].sum(0)>=3)&sig(i)[0])[u]] for i,u in enumerate(U)];gl,_=book(QL);print('   months after',L,[f'{(gl-gp)[k].mean()*1200:+.2f} t {t((gl-gp)[k]):+.2f}' for k in PE.values()])
# daily books
ev=d.sort_values('dt').groupby('j').dt.apply(lambda s:s.values);ROO=OO[1:]/OO[:-1]-1;days=D.values
inU=np.zeros((len(D),len(T)),bool);pay=np.zeros_like(inU)
for i,u in enumerate(UN):
    inU[first[i]:first[i+1],u]=True;pay[first[i]:first[i+1]]=sig(i)[0]
def daily(W):
    H=np.zeros_like(inU)
    for j,x in ev.items():
        n=len(x)
        for q in range(n):
            N=len({(pd.Timestamp(y).year,pd.Timestamp(y).month) for y in x[max(0,q-14):q+1] if y>x[q]-np.timedelta64(364,'D')})
            if not 1<=N<=8: continue
            e=np.searchsorted(days,x[q]+np.timedelta64(91 if N>=3 else 364,'D'));k=np.searchsorted(days,x[q])
            if e<len(D): H[max(e-W,k+1,0):e,j]=True
    return H&inU&pay
def dbook(H):
    w0=np.zeros(len(T));o=[];cst=0
    for i in range(first[0],len(D)-1):
        r=ROO[i];s=H[i]&np.isfinite(r);w=s/max(s.sum(),1)
        # trade only names entering/leaving, others scaled: charge full |dw|
        c=5e-4*np.abs(w-w0).sum();r=np.nan_to_num(r);p=w@r;o.append((1+p)*(1-c)-1);cst+=c;w0=w*(1+r)/(1+p)
    o=np.array(o);mm=mon[first[0]:len(D)-1];return np.array([np.prod(1+o[mm==m])-1 for m in months]),cst/11
p,_=dbook(pay&inU)
p=res['V1'][1]
for nm,W in (('V3',15),('V4',30)):
    H=daily(W);x,c=dbook(H);print(nm,'names',H[first[0]:].sum(1).mean(),f'cost/yr {c*100:.2f}%');rep(nm,x,p);res[nm]=(x,p)
k=PE['sel'];print('chosen',max(res,key=lambda n:t((res[n][0]-res[n][1])[k])))
