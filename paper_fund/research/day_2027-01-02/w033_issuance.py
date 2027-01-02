import re,sys,numpy as np
D=sys.argv[1];B=sys.argv[2]
def load(f):
    out=[];rows=[]
    for l in open(D+'/'+f,encoding='latin1'):
        p=[x.strip() for x in l.split(',')]
        if re.fullmatch(r'\d{6}',p[0]) and len(p)>1: rows.append([float(x) for x in p if x!=''])
        elif rows: out.append(np.array(rows));rows=[]
    if rows: out.append(np.array(rows))
    return out
def ind(n):
    a=load(f'{n}_Industry_Portfolios.csv');b=load(f'{n}_Industry_Portfolios_Wout_Div.csv')
    assert all((x[:,0]==a[0][:,0]).all() for x in a[:4]+b[:1])
    R=a[0][:,1:]/100;P=b[0][:,1:]/100;N=a[2][:,1:].copy();S=a[3][:,1:].copy()
    bad=(R<-.99)|(N<=0)|(S<=0)
    for x in(R,P,N,S): x[bad]=np.nan
    return a[0][:,0].astype(int),R,P,N,N*S
d,R,P,N,M=ind(49);_,R2,P2,N2,M2=ind(12)
F=load('F-F_Research_Data_Factors.csv')[0];assert (F[:,0]==d).all()
mk=(F[:,1]+F[:,4])/100;rf=F[:,4]/100;n=len(d)
W=np.nan_to_num(M);cw=np.nansum(W*R,1)/W.sum(1);mdiv=np.nansum(W*(R-P),1)/W.sum(1)
def iss(R,P,N,M,L,kind='iss'):
    """signal per July row i: known at end of June"""
    sg={}
    for i in range(L,n):
        if d[i]%100==7:
            s=np.log(M[i]/M[i-L])-np.log1p(P[i-L:i]).sum(0) if kind=='iss' else np.log(N[i]/N[i-L])
            s=np.where(N[i]>=10,s,np.nan); sg[i]=s
    return sg
s12=iss(R,P,N,M,12);s36=iss(R,P,N,M,36);sN=iss(R,P,N,M,12,'n');t12=iss(R2,P2,N2,M2,12)
def low(sg,k,M,cap=False,ex=0):
    T={}
    for i,s in sg.items():
        o=[j for j in np.argsort(np.where(np.isnan(s),9e9,s)) if not np.isnan(s[j])]
        if len(o)<2*max(k,1): continue
        c=o[:-ex] if ex else o[:k]; w=np.zeros(len(s)); w[c]=M[i,c] if cap else 1; T[i+1]=w/w.sum() # trade at start of August
    return T
V={'V1 low10':(low(s12,10,M),R,P),'V2 low5':(low(s12,5,M),R,P),'V3 low15':(low(s12,15,M),R,P),'V4 low10 36m':(low(s36,10,M),R,P),'V5 low10 cap':(low(s12,10,M,True),R,P),
'V6 low3of12':(low(t12,3,M2),R2,P2),'V7 ex high10 cap':(low(s12,0,M,True,10),R,P),'V8 low10 firms':(low(sN,10,M),R,P)}
def one(r,dv): # held single asset
    return None,r[:,None],(r-dv)[:,None]
HB={'market':one(mk,mdiv),'tech BusEq':one(R2[:,5],R2[:,5]-P2[:,5])}
def latest(T,a): return T[max(k for k in T if k<=a)]
def sim(T,R,P,a,z,tax=.25,c=.0005,path=False):
    w=np.ones(1) if T is None else latest(T,a); h=w*(1-c);b=w*1.;cash=0;cf=0.;gy=0.;dy=0.;r=[];vp=1.;to=0.
    for i in range(a,z):
        if T is not None and i in T and i>a:
            v=h.sum();tg=T[i]*v;q=tg-h;sl=np.maximum(-q,0);by=np.maximum(q,0);f=np.divide(sl,h,out=np.zeros_like(h),where=h>0)
            cost=c*(sl.sum()+by.sum());gy+=(f*(h-b)).sum()-cost;b=b*(1-f)+by;h=tg*(1-cost/v);to+=sl.sum()/v
        x=np.nan_to_num(R[i]);p=np.nan_to_num(P[i]);dv=h*(x-p);dy+=dv.sum();b+=dv;h=h*(1+x)
        if d[i]%100==12 or i==z-1:
            if i==z-1: v=h.sum();gy+=v*(1-c)-b.sum();h*=1-c
            # same-year loss offsets dividends; carried loss offsets gains only
            if gy>=0: u=min(cf,gy);cf-=u;t=tax*(gy-u+dy)
            else: u=min(-gy,dy);cf+=-gy-u;t=tax*(dy-u)
            v=h.sum();h*=1-t/v;b*=1-t/v;gy=dy=0.
        v=h.sum();r.append(v/vp-1);vp=v
    return (np.array(r),to/((z-a)/12)) if path else (vp**(12/(z-a))-1)*100
def ols(y,x):
    X=np.c_[np.ones(len(x)),x];b=np.linalg.lstsq(X,y,rcond=None)[0];e=y-X@b;Q=X*e[:,None];m=Q.T@Q
    for L in range(1,7):G=Q[L:].T@Q[:-L];m+=(1-L/7)*(G+G.T)
    I=np.linalg.inv(X.T@X);return b[0]*1200,b[0]/(I@m@I)[0,0]**.5,b[1]
def tt(e): e0=e-e.mean();return e.mean()/((e0@e0+2*sum((1-L/7)*(e0[L:]@e0[:-L]) for L in range(1,7)))**.5/len(e))
dd=lambda r:((c:=np.cumprod(1+r))/np.maximum.accumulate(np.r_[1,c])[1:]-1).min()*100
ix=lambda ym:int(np.searchsorted(d,ym))
A0=ix(196508);PB=ix(201205);Z=n
def etf(f):
    q={}
    for l in open(f'{B}/{f}.csv'):
        a,c=l.split(',');q[int(a[:7].replace('-',''))]=float(c)
    o=np.full(n,np.nan)
    for i in range(1,n):
        if d[i] in q and d[i-1] in q:o[i]=q[d[i]]/q[d[i-1]]-1
    return o
spy,xlk=etf('SPY'),etf('XLK')
HB['SPY']=one(spy,mdiv);HB['XLK']=one(xlk,R2[:,5]-P2[:,5])
def risk(r,b,bd,a,z,beta):
    """held/levered benchmark, monthly rebalanced, after-tax using benchmark's own held tax: after-tax monthly path scaled"""
    at=sim(None,*one(b,bd)[1:],a,z,path=True)[0];return (np.prod(1+rf[a:z]+beta*(at-rf[a:z]))**(12/(z-a))-1)*100
def row(k,T,R,P,a,z):
    g,to=sim(T,R,P,a,z,tax=0,path=True);at,_=sim(T,R,P,a,z,path=True);net=(np.prod(1+at)**(12/(z-a))-1)*100
    al=ols(g-rf[a:z],mk[a:z]-rf[a:z]);o=f'{k:17} net {net:5.1f} pretax {(np.prod(1+g)**(12/(z-a))-1)*100:5.1f} fall {dd(g):4.0f} alpha {al[0]:+5.2f} t {al[1]:+.2f} beta {al[2]:.2f} t-mkt {tt(np.log1p(g)-np.log1p(mk[a:z])):+.2f} turnover {to*100:.0f}%'
    sv=(g-rf[a:z]).std();bm=[('mkt',mk,mdiv)]+([('SPY',spy,mdiv),('XLK',xlk,R2[:,5]-P2[:,5])] if not np.isnan(spy[a:z]).any() else [])
    for nm,b,bd in bm:
        be=ols(g-rf[a:z],b[a:z]-rf[a:z]);o+=f' | {nm} same beta {risk(g,b,bd,a,z,be[2]):.1f} same vol {risk(g,b,bd,a,z,sv/(b-rf)[a:z].std()):.1f} (a t {be[1]:+.2f})'
    return o,al[1],net
if __name__=='__main__':
    print('checks: cap weighted 49 minus market %/yr',round((cw-mk)[A0:].mean()*1200,2),'corr',round(np.corrcoef(cw[A0:],mk[A0:])[0,1],4),'| div yield mkt',round(mdiv[PB:].mean()*1200,2),'| SPY corr',round(np.corrcoef(spy[ix(199901):],mk[ix(199901):])[0,1],4))
    ms=np.array([np.nanmedian(s12[i]) for i in s12 if i>=A0-2]);print('median industry issuance %/yr',round(np.median(ms)*100,2),'eligible industries now',int((~np.isnan(s12[max(s12)])).sum()))
    EW={i:np.where(np.isnan(s12[i-1]),0,1)/(~np.isnan(s12[i-1])).sum() for i in V['V1 low10'][0]}
    HI={};LOs=V['V1 low10'][0]
    for i in LOs:
        s=s12[i-1];o=np.argsort(np.where(np.isnan(s),-9e9,s))[::-1][:10];w=np.zeros(49);w[o]=.1;HI[i]=w
    best=None
    for pn,a,z in(('SELECT 1965-08..2012-04',A0,PB),('CHECK 2012-05..2026-10',PB,Z),('FULL',A0,Z),('1999-01..2026-10',ix(199901),Z)):
        print('\n==',pn);sc={}
        for k,v in V.items(): o,t,_=row(k,*v,a,z);sc[k]=t;print(o)
        if best is None: best=max(sc,key=sc.get);print('SELECTED:',best)
        print(row('(equal all)',EW,R,P,a,z)[0]);print(row('(high10 diag)',HI,R,P,a,z)[0])
        for k,v in HB.items():
            if not np.isnan(v[1][a:z]).any(): print(f'{k:17} net {sim(*v,a,z):.1f} fall {dd(v[1][a:z,0]):.0f}')
        l=sim(LOs,R,P,a,z,tax=0,path=True)[0]-sim(HI,R,P,a,z,tax=0,path=True)[0];print('low10 minus high10 %/yr',round(l.mean()*1200,2),'t',round(tt(l),2))
    rng=np.random.default_rng(33)
    for k in dict.fromkeys(['V1 low10',best]):
        T,RR,PP=V[k]
        for a,z in((A0,PB),(PB,Z)):
            if a==A0 or True:
                x=[]
                for _ in range(300):
                    Q={}
                    for i in T:
                        if i<a-12 or i>=z: continue
                        s=(t12 if k.startswith('V6') else s36 if '36' in k else sN if 'V8' in k else s12)[i-1];c=rng.choice(np.flatnonzero(~np.isnan(s)),(T[i]>0).sum(),False);w=np.zeros(len(s));w[c]=(M[i-1,c] if 'cap' in k else 1);Q[i]=w/w.sum()
                    x.append(sim(Q,RR,PP,a,z))
                me=sim(T,RR,PP,a,z);print(k,d[a],'net',round(me,1),'beats',round(np.mean(me>np.array(x))*100),'% of 300 random; random median',round(np.median(x),1))
        for a0,z0,nm in((A0,PB,'before'),(PB,Z,'after')):
            st=range(a0,z0-120+1);q=np.array([[sim(T,RR,PP,a,a+120),sim(*HB['market'],a,a+120),sim(*HB['tech BusEq'],a,a+120)] for a in st])
            print(k,nm,'10y starts',len(st),'mean rule/mkt/tech',q.mean(0).round(1),'median',np.median(q,0).round(1),'beats mkt in %',round((q[:,0]>q[:,1]).mean()*100))
    nm=open(D+'/49_Industry_Portfolios.csv').read().split('\n')[11].split(',')[1:];i=max(LOs);print('latest V1 picks',[nm[j].strip() for j in np.flatnonzero(LOs[i])],d[i])
