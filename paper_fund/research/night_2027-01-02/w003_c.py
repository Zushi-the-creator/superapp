"""Idea C. Expected earnings window from last year's 8-K 2.02 date + 364 days. Open-to-open returns."""
import numpy as np,pickle,json,itertools,sys
z=np.load('../h3/hist.npz');t=z['tickers'];ea=pickle.load(open('ea.pkl','rb'));DV=np.nan_to_num(z['DV']).astype(float);O=z['O'].astype(float);C=z['C'].astype(float);D=z['dates'].astype('datetime64[D]')
k=np.isin(t,list(ea));t=t[k];n=len(D)
c=np.cumsum(DV,0);L63=np.zeros_like(DV);L63[63:]=c[63:]-c[:-63];rank=(-L63).argsort(1).argsort(1)[:,k]<300 ; C=C[:,k];O=O[:,k]
O[O<=0]=np.nan
R=np.zeros_like(C);R[1:]=C[1:]/C[:-1]-1;R=np.nan_to_num(R);v=np.cumsum(R*R,0);V=np.zeros_like(C);V[63:]=(v[63:]-v[:-63])
oo=np.full_like(O,np.nan);oo[:-1]=O[1:]/O[:-1]-1;oo[np.abs(oo)>.6]=np.nan   # return earned from open i to open i+1
ok=rank&(C>10)
med=np.array([np.median(V[i][ok[i]]) if ok[i].any() else 0 for i in range(n)]);hv=ok&(V>med[:,None])
ev=[[np.datetime64(a) for a,_ in ea[x][0]] for x in t];print('names',len(t),'events 8-K 2.02',sum(map(len,ev)))
def mask(pre,post,shift=364,actual=False):
    M=np.zeros_like(ok)
    for j,e in enumerate(ev):
        for a in e:
            i=int(np.searchsorted(D,a+(0 if actual else shift)))
            if i<n: M[max(i+pre,0):i+post+1,j]=True
    return M
def book(M,U,cost=.0005,lag=0):
    """position held open i..i+1 = expected-window day i, universe known at close i-1"""
    r=np.full(n,np.nan);b=r.copy();pv=None;pb=None;cnt=np.zeros(n);TO=0;TB=0;nn=0
    for i in range(252,n-1):
        u=U[i-1-lag]&~np.isnan(oo[i]);m=M[i-lag]&u;q=m.sum();cnt[i]=q;bw=u/u.sum();w=m/max(q,10)+bw*(1-min(q,10)/10)
        to=np.abs(w-pv).sum() if pv is not None else 1;tb_=np.abs(bw-pb).sum() if pb is not None else 1
        x=np.where(u,oo[i],0);r[i]=w@x-cost*to;b[i]=bw@x-cost*tb_;g=w*(1+x);pv=g/g.sum();g=bw*(1+x);pb=g/g.sum();TO+=to;nn+=1
    return r,b,cnt,TO/nn*252
from w003_ab import P,days,tb,alpha,RF
yr=D.astype('datetime64[Y]').astype(int)+1970
def px(s):
    a=np.full(n,np.nan);j=np.searchsorted(days,D);q=(j<len(days));a[q]=P[s][j[q],0];r=np.full(n,np.nan);r[:-1]=a[1:]/a[:-1]-1;return r
rfd=RF[np.clip(np.searchsorted(days,D),0,len(days)-1)]
X={s:px(s) for s in('XLK','SPY','QQQ')}
def tax(r,y,held=False):
    v=1.;b=1.;cf=0
    if held: v=np.prod(1+r);v-=.25*max(v-1,0)
    else:
        for q in np.unique(y):
            v*=np.prod(1+r[y==q]);g=v-b-cf;x=.25*max(g,0);cf=max(-g,0);v-=x;b=v
    return (v**(252/len(r))-1)*100
def line(nm,r,b,cnt,to,a,z):
    rr,bb=r[a:z],b[a:z];s=f"{nm:30} {D[a]}..{D[z-1]} names {cnt[a:z].mean():.0f} turn {to:.0f} | pretax {(np.prod(1+rr)**(252/len(rr))-1)*100:.1f} EW {(np.prod(1+bb)**(252/len(bb))-1)*100:.1f} t_EW {tb(rr,bb):+.2f} | aftertax {tax(rr,yr[a:z]):.1f} vol {rr.std()*252**.5*100:.0f} Sh {rr.mean()/rr.std()*252**.5:.2f}"
    for q in X:
        x=X[q][a:z];kk=rr.std()/x.std();m=kk*x+(1-kk)*rfd[a:z]-(max(kk-1,0)*.01/252);s+=f" | {q} held {tax(x,yr[a:z],1):.1f} eqrisk k{kk:.2f} {tax(m,yr[a:z],1):.1f} t{tb(rr,m):+.1f}"
    return s,rr.mean()/rr.std()*252**.5,tb(rr,bb)
s0,s1,s2=[int(np.searchsorted(D,np.datetime64(x))) for x in('2016-01-04','2021-01-04','2026-12-31')]
G=list(itertools.product(((-10,10),(-5,1),(-1,1)),('all','hv')));B={};S={}
for g in G: B[g]=book(mask(*g[0]),ok if g[1]=='all' else hv);S[g]=line(str(g),*B[g],s0,s1)
nb=lambda g:[q for q in G if (q[1]==g[1] and abs([x[0] for x in G[::2]].index(q[0])-[x[0] for x in G[::2]].index(g[0]))<=1) or q[0]==g[0]]
pk=max(G,key=lambda g:np.median([S[q][1] for q in nb(g)]));print('SELECT');[print(S[g][0][:230]) for g in G];print('PICK',pk);U=ok if pk[1]=='all' else hv
print('FINAL');print(line('pick',*B[pk],s1,s2)[0])
print(line('gross, cost 0',*book(mask(*pk[0]),U,cost=0),s1,s2)[0][:170]);print(line('double cost',*book(mask(*pk[0]),U,cost=.001),s1,s2)[0][:170]);print(line('1 day late',*book(mask(*pk[0]),U,lag=1),s1,s2)[0][:170]);print(line('placebo +45d',*book(mask(*pk[0],shift=364+45),U),s1,s2)[0][:170]);print(line('actual date (cheats)',*book(mask(*pk[0],actual=True),U),s1,s2)[0][:170])
print('other cells FINAL');[print(line(str(g),*B[g],s1,s2)[0][:170]) for g in G if g!=pk]
# how well does the expected date hit
h=[];
for e in ev:
    e=np.array(e)
    for a in e:
        f=a+364
        if f<=np.datetime64('2026-12-20') and len(e): h.append(np.abs((e-f).astype(int)).min())
h=np.array(h);print('expected vs actual: within 3 days',round((h<=3).mean()*100),'%, within 7',round((h<=7).mean()*100),'%')
