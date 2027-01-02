# own W004: share-level ledger, own picks without any use of day i+1
import numpy as np,warnings,time;warnings.filterwarnings('ignore');t0=time.time()
Z=np.load('../h3/hist.npz');D=Z['dates'].astype('M8[D]');C=Z['C'].astype(float);O=Z['O'].astype(float);V=Z['DV'].astype(float);T=list(Z['tickers']);n=len(D);bx=[T.index('SPY'),T.index('XLK')]
O=np.where((O>0)&(np.abs(np.log(O/C))<.5),O,np.nan);yr=D.astype('M8[Y]').astype(int)
def pick(C,V,O,i):
    h=C[i-252:i+1];m=V[i-62:i+1].mean(0);m[bx]=np.nan;ok=np.isfinite(h).all(0)&np.isfinite(m);m[~ok]=-1;u=np.argsort(-m)[:600];L=np.diff(np.log(h[:,u]),axis=0);s=(h[231,u]/h[0,u]-1)/L.std(0);s[np.abs(L).max(0)>=1.4]=-99;return u[np.argsort(-s)[:10]]
Q=np.load('../imp_lab/picks.npz')['P'][:,:10];days=range(260,n-1)
P={i:pick(C,V,O,i) for i in days}
ov=[len(set(P[i])&set(Q[i])) for i in days];print('pick overlap with lab: mean %.2f of 10, identical days %.1f%%'%(np.mean(ov),100*np.mean(np.array(ov)==10)),round(time.time()-t0))
rg=np.random.default_rng(5);bad=0
for i in rg.choice(list(days),40,False):
    C2=C[:i+1].copy();bad+=set(pick(C2,V[:i+1],None,i))!=set(P[i])
print('truncation mismatches',bad,'of 40')
CF=C.copy()
for i in range(1,n): CF[i]=np.where(np.isnan(CF[i]),CF[i-1],CF[i])
def sim(K,s,z,stop=True,fee=1.,pk=P):
    sl=[dict(c=1e5/K,q=None,p=None,b=0.,t=s+1+round(j*21/K)) for j in range(K)];g=cf=0.;E=[1e5];top=1e5;nf=10;hit=False
    for t in range(s+1,z+1):
        if yr[t]!=yr[t-1]:
            x=.25*max(g+cf,0);cf=min(g+cf,0);g=0;f=1-x/E[-1]
            for a in sl:
                a['c']*=f;a['b']*=f
                if a['q'] is not None:a['q']=a['q']*f
        if (t-s-1)%21==0:nf=10
        for a in sl:
            if a['t']!=t:continue
            if a['q'] is not None:
                o=np.where(np.isnan(O[t,a['p']]),CF[t-1,a['p']],O[t,a['p']]);pay=max(0,10-nf);nf=max(0,nf-10);v=a['q']@o*.9995-pay*fee;g+=v-a['b'];a['c']=v
            p=pk[t-1];o=np.where(np.isnan(O[t,p]),CF[t-1,p],O[t,p]);pay=max(0,10-nf);nf=max(0,nf-10);a['b']=a['c'];a['q']=(a['c']-pay*fee)*.9995/10/o;a['p']=p;a['c']=0.;a['t']=t+21
        m=sum(a['q']@CF[t,a['p']] for a in sl if a['q'] is not None);e=m+sum(a['c'] for a in sl);top=max(top,e)
        if (stop and e<=top/2) or t==z:
            hit=t<z or hit;g+=m*.9995-sum(a['b'] for a in sl if a['q'] is not None);e+=-m*.0005-.25*max(g+cf,0);E+=[e]*(z-t+1);break
        E.append(e)
    E=np.array(E);r=np.diff(np.log(E));return (E[-1]/E[0])**(252/len(r))*100-100,r.mean()/r.std()*252**.5
I=lambda d:int(np.searchsorted(D,np.datetime64(d)))
for nm,s,z in(('2016-21',I('2016-01-20'),I('2022-01-01')-1),('2022-26',I('2022-01-01')-1,n-1)):
    base=None
    for K in(1,2,3,5):
        a=np.array([sim(K,s+o,z) for o in range(21)]);u=np.array([sim(K,s+o,z,stop=False) for o in range(21)])
        if K==1:base=a;bu=u
        print(nm,'K',K,'stop CAGR med %.1f mean %.1f sd %.1f Sh %.2f | no stop med %.1f mean %.1f sd %.1f | mean minus K1 %+.2f / %+.2f'%(np.median(a[:,0]),a[:,0].mean(),a[:,0].std(),np.median(a[:,1]),np.median(u[:,0]),u[:,0].mean(),u[:,0].std(),(a-base)[:,0].mean(),(u-bu)[:,0].mean()),flush=True)
print(round(time.time()-t0),'s')
