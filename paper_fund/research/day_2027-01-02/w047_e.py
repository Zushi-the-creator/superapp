import numpy as np,warnings,time;warnings.filterwarnings('ignore')
B='/tmp/claude-0/s/407773499896/scratchpad/'
Z=np.load(B+'h3/hist.npz');D=Z['dates'];n=len(D);T=list(Z['tickers']);nL=len(T)
X_=np.load(B+'hist_dead/hist_dead_partial.npz',allow_pickle=True);dn=[str(t) for t in X_['tickers']];print('dead names already in the live file:',[t for t in dn if t in T])
O,C,V=[np.hstack([Z[k],X_[k]]).astype(float) for k in('O','C','DV')];T+=dn
O[~((O>0)&(abs(np.log(O/C))<.5))]=np.nan
for j in range(nL,len(T)):   # dead: stale tail cut when volume is gone
    V[:,j]=np.where(np.isfinite(C[:,j]),np.nan_to_num(V[:,j]),np.nan)
iS,iX=0,1;sr=Z['SPYRAW'];yy=D.astype('M8[Y]').astype(int)+1970
pk=np.array([sr[max(0,i-251):i+1].max() for i in range(n)]);dd=sr/pk-1;s2=np.array([sr[max(0,i-199):i+1].mean() for i in range(n)]);g2=sr/s2-1
DG=(dd<=-.07)&(dd>-.15);HF=~DG&((dd<=-.15)|((g2<0)&(g2>=-.02)))
L=np.full_like(C,np.nan);L[1:]=np.log(C[1:]/C[:-1]);Cf=C.copy()
for t in range(1,n):Cf[t]=np.where(np.isfinite(C[t]),C[t],Cf[t-1])
ca={}
def rank(kind,i,dead):
    k=(kind,i,dead)
    if k in ca:return ca[k]
    w=C[i-252:i+1];ok=np.isfinite(w).all(0)&np.isfinite(V[i-62:i+1]).all(0);ok[:2]=False
    if not dead:ok[nL:]=False
    dv=np.where(ok,V[i-62:i+1].mean(0),-1);u=np.argsort(-dv,kind='stable')[:600];u=u[dv[u]>0];l=L[i-251:i+1,u];a=abs(l).max(0)<1.4;u=u[a];l=l[:,a];w=w[:,u];v=abs(l[-14:]).mean(0);q=v*1.4<.15
    if kind=='mom':s=w[-22]/w[0]-1
    elif kind=='brk':s=v.copy();q&=(w[-1]/w.max(0)>=.95)&(w[-1]>w[-50:].mean(0))
    o=np.argsort(-s,kind='stable');ca[k]=[int(z) for z in u[o] if 1][:0] or [int(u[z]) for z in o if q[z]][:60];return ca[k]
def corr(i,a,b):x,y=L[i-59:i+1,a],L[i-59:i+1,b];m=np.isfinite(x)&np.isfinite(y);return np.corrcoef(x[m],y[m])[0,1] if m.sum()>30 else 0
c=.0005
def book(alt,start,ns=5,h=90,dead=True,core=0.,lab=0.,stop=.5,lag=0,cor=True,half=True,inj=None,rg=None,main0=1.,brkonly=False,xbeta=None):
    """main part with ns separate places + a core of XLK held + lab cash. alt: XLK in an empty place outside DANGER. equity BEFORE tax owed but after tax paid; stop on the whole book after tax owed."""
    i0=260+start;cash=main0;S={} # slot-> [id,units,cost,age,deadflag]
    eq=np.full(n,np.nan);gy=0.;xk=0.;xc=0.;ck=core*(1-c)/O[i0+1,iX] if core else 0;cc=core;dead_=False;stopped=None;ent=[]
    peak=main0+core+lab;tp=0.
    for t in range(i0+1,n):
        s=t-1-lag   # signal close
        o=lambda j:O[t,j] if np.isfinite(O[t,j]) else Cf[t-1,j]
        if dead_:eq[t]=cash;continue
        # exits at the open
        for k in list(S):
            j,u,co,age,fx=S[k]
            if age>=h or not np.isfinite(C[t:t+5,j]).any():
                p=u*(o(j) if fx is None else fx)*(1-c);cash+=p;gy+=p-co;del S[k]
        free=ns-len(S);D0=DG[s]
        if free:
            kind='mom' if (D0 and not brkonly) else ('brk' if not alt else None)
            val=cash+xk*o(iX)+sum(u*(o(j) if fx is None else fx) for j,u,co,a,fx in S.values());val-=.25*max(gy,0)
            sz=val/ns*(.5 if (half and HF[s] and kind=='brk') else 1)
            if kind:
                have=[v[0] for v in S.values()];R=[]
                for j in rank(kind,s,dead):
                    if len(R)>=free:break
                    if j in have or not np.isfinite(O[t,j]):continue
                    if cor and kind=='brk' and any(corr(s,j,q)>=.7 for q in have+R):continue
                    R.append(j)
                need=sz*len(R)
                if xk and cash<need:
                    f=min(1,(need-cash)/(xk*o(iX)));p=xk*f*o(iX)*(1-c);cash+=p;gy+=p-xc*f;xk*=1-f;xc*=1-f
                for j in R:
                    b=min(sz,cash)
                    if b<=1e-9:break
                    k=next(k for k in range(ns) if k not in S);fx=None;S[k]=[j,b*(1-c)/O[t,j],b,0,None];cash-=b;ent.append((t,j,kind))
            if alt and cash>1e-6:
                nx=cash;xk+=nx*(1-c)/o(iX);xc+=nx;cash=0.
        mv=0
        for v in S.values():
            v[3]+=1
            if inj and v[4] is None and rg.random()<1-np.exp(-inj[0]/252):v[4]=Cf[t,v[0]]*(1+(inj[2] if rg.random()<inj[1] else inj[3]))
            mv+=v[1]*(Cf[t,v[0]] if v[4] is None else v[4])
        if t==n-1 or yy[t+1]!=yy[t]:
            tx=.25*max(gy,0);gy=min(gy,0)
            if tx>cash and xk:
                p=min(xk*C[t,iX],tx-cash);f=p/(xk*C[t,iX]);gy+=p-xc*f;xk*=1-f;xc*=1-f;cash+=p
            cash-=tx   # may go slightly negative until the next sale
        e=cash+xk*C[t,iX]+mv+ck*C[t,iX]+lab-.25*max(gy,0);eq[t]=e;peak=max(peak,e)
        if stop and e<=stop*peak and t<n-1:
            u=t+1;p=xk*O[u,iX]*(1-c)+ck*O[u,iX]*(1-c)+sum(v[1]*((O[u,v[0]] if np.isfinite(O[u,v[0]]) else Cf[t,v[0]]) if v[4] is None else v[4]) for v in S.values())*(1-c);gy+=p-xc-cc*(ck>0)-sum(v[2] for v in S.values());cash+=p+lab-.25*max(gy,0);S={};xk=ck=0;dead_=True;stopped=t
    if not dead_:
        g=gy+xk*C[-1,iX]-xc+(ck*C[-1,iX]-cc if ck else 0)+mv-sum(v[2] for v in S.values());fin=cash+xk*C[-1,iX]+mv+ck*C[-1,iX]+lab-.25*max(g,0)
    else:fin=cash
    y0=main0+core+lab;yr=(n-1-i0)/252;q=eq[i0+1:];r=np.maximum.accumulate(np.r_[y0,q])[1:]
    return dict(cagr=((max(fin,1e-9)/y0)**(1/yr)-1)*100,dd=(q/r-1).min()*100,eq=eq,stop=stopped,ent=ent)
m=int(np.searchsorted(D,np.datetime64('2022-01-01')))
def hf(r,a,z):e=r['eq'];return ((e[z]/e[a])**(252/(z-a))-1)*100
def line(nm,R):
    f=lambda v:f'{np.median(v):5.1f} [{min(v):.1f}..{max(v):.1f}]'
    print(f'{nm:44} {f([r["cagr"] for r in R])} | 16-21 {f([hf(r,341,m-1) for r in R])} 22-26 {f([hf(r,m-1,n-1) for r in R])} | fall med {np.median([r["dd"] for r in R]):.0f} worst {min(r["dd"] for r in R):.0f} stopped {sum(r["stop"] is not None for r in R)}/{len(R)}',flush=True);return R
off=range(0,90,10)
