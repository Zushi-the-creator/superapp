from d import *
import time
Z=np.load(B+'h3/hist.npz');D,O,C,DV=(Z[k] for k in('dates','O','C','DV'));T=list(Z['tickers']);n=len(D);O=np.where((O>0)&(abs(np.log(O/C))<.5),O,np.nan)
ret=lambda p:p[1:]/p[:-1]-1
# own baskets, 9 offsets, always held, buy&hold 90
def pk(i):
    ok=np.isfinite(C[i-252:i+1]).all(0)&np.isfinite(DV[i-62:i+1]).all(0);ok[:2]=False;dv=np.where(ok,DV[i-62:i+1].mean(0),-1);u=np.argsort(-dv)[:600];u=u[abs(np.diff(np.log(C[i-252:i+1,u]),axis=0)).max(0)<1.4];return u[np.argsort(-(C[i-21,u]/C[i-252,u]))[:10]]
def path(i,e):
    P=pk(i);o=np.where(np.isfinite(O[i+1,P]),O[i+1,P],C[i+1,P]);q=C[i+1:e+1,P]/o
    for t in range(1,len(q)):q[t]=np.where(np.isfinite(q[t]),q[t],q[t-1])
    return q.mean(1)
s=C[:,0].astype(float);x=C[:,1].astype(float);rs=ret(s);rx=ret(x);ox=O[:,1]
off=[]
for o in range(0,90,10):
    k=np.full(n-1,np.nan);i=260+o
    while i<n-2:
        e=min(i+90,n-1);q=path(i,e);k[i:e]=np.r_[q[0]-1,q[1:]/q[:-1]-1];i=e
    off.append(k)
KK=np.array(off).T
# REAL: switch on the true path, EVERY start day with >= 5y and the longest windows, real basket bought that day
sr=Z['SPYRAW'];dd=np.array([sr[i]/sr[max(0,i-251):i+1].max()-1 for i in range(n)]);DG=(dd<=-.07)&(dd>-.15);cache={}
def real(st,end,mode='mom',extra=0):
    v=pkk=1.;m=0;i=st;stk=0;dat=None
    while i<end-1:
        if DG[i]:
            e=min(i+90,end)
            if i not in cache:cache[i]=path(i,min(i+90,n-1))
            q=cache[i][:e-i];w=v*(x[i+1]/x[i] if 0 else ox[i+1]/x[i])*.9995**2*q;stk+=len(q);i=e
        else:w=np.array([v*x[i+1]/x[i]]);i+=1
        for z in w:
            pkk=max(pkk,z)
            if z/pkk-1<m:m=z/pkk-1;dat=D[i]
        v=w[-1]
    return m,v,stk/(end-st),dat
R=[real(a,n-1) for a in range(260,n-1-252*5,1)];m=np.array([r[0] for r in R]);print('REAL 2016-26 to the end, every start day with >=5y:',len(m),'| stopped',(m<=-.5).sum(),'| MDD median %.3f worst %.3f'%(np.median(m),m.min()),'| share within 5 pts of the stop %.2f'%np.mean(m<-.45),'| in stocks',round(np.mean([r[2] for r in R]),2))
R2=np.array([real(a,n-1)[0] for a in range(260,520)]);print('longest windows (9.9-10.9y)',len(R2),'stopped %.1f%%'%(100*np.mean(R2<=-.5)),'worst',R2.min().round(3))
import collections;print('trough dates',collections.Counter(str(r[3])[:7] for r in R).most_common(4))
k=KK[:,0];g=~np.isnan(KK).any(1);print('basket vol',(np.nanstd(KK,0)*252**.5).round(2),'XLK vol 16-26 %.2f'%(rx[g].std()*252**.5),'basket always held MDD',[round(float((lambda p:(p/np.maximum.accumulate(p)).min()-1)(np.cumprod(1+KK[~np.isnan(KK[:,j]),j]))),2) for j in range(9)])
print('arith mean SPY XLK basket',(rs[g].mean()*252).round(3),(rx[g].mean()*252).round(3),(KK[g].mean()*252).round(3))
# joint bootstrap 2016-26, own
G=np.random.default_rng(4);gi=np.flatnonzero(g);a0,L0=gi[0],len(gi);H=2520;N=2000
def boot(bl,N=N):
    st=G.integers(0,L0,(-(-H//bl),N));return a0+((st.repeat(bl,0)[:H]+np.tile(np.arange(bl),-(-H//bl))[:H,None])%L0),G.integers(0,9,(-(-H//bl),N)).repeat(bl,0)[:H]
mu=KK[g].mean();mX=rx[g].mean();mS=rs[g].mean()
for bl in(21,126,252,756):
    ix,j=boot(bl);rep(f'2016-26 joint blocks {bl}, all means as in the past',sim(rs[ix],rx[ix],KK[ix,j]))
ix,j=boot(126);K=KK[ix,j]-mu
rep('  past minus 5 pts',sim(rs[ix],rx[ix],K+mu-.05/252));rep('  basket mean = XLK mean',sim(rs[ix],rx[ix],K+mX))
bt=np.cov(rs[g],KK[g].mean(1))[0,1]/rs[g].var();bx=np.cov(rs[g],rx[g])[0,1]/rs[g].var()
rep(f'  SPY 10%/y, XLK and basket = SPY mean (their null)',sim(rs[ix]-mS+.10/252,rx[ix]-mX+.10/252,K+.10/252))
rep(f'  SPY 10%/y, paid for beta ({bx:.2f},{bt:.2f}), premium 8',sim(rs[ix]-mS+.10/252,rx[ix]-mX+(.02+.08*bx)/252,K+(.02+.08*bt)/252))
np.savez('k.npz',KK=KK,rs=rs,rx=rx,g=g)
