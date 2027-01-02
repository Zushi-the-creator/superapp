import pickle,numpy as np,time
from math import erf,sqrt
Ph=lambda z:.5*(1+erf(z/sqrt(2)))
D,R,act,DG,coh=pickle.load(open('r.pkl','rb')); K=['mix','switch','breakout','random','daily','weekly_mom','weekly_panic','monthly']; n=len(D)
A=np.column_stack([R[k] for k in K]+[R['XLK'],R['universe']]); ok=~np.isnan(A).any(1); A=A[ok]; ac=act[ok]; d=D[ok]; L=np.log1p(A); E=L[:,:8]-L[:,[8]]
print(d[0],d[-1],len(d),'switch active',ac.mean().round(2))
def wk(x): m=len(x)//5*5; return x[:m].reshape(-1,5,*x.shape[1:]).sum(1)
W=wk(E); aw=ac[:len(ac)//5*5].reshape(-1,5).mean(1)>.5
print('book         annual excess(log) | TE | IR | years to t=2, t=3.2 | needed edge for 80% power (t=2 one-sided 1.65+.84) at 3,6,12 mo | P(ahead of XLK) 3,6,12 mo if hist edge true')
for j,k in enumerate(K):
    w=W[aw,j] if k in('switch','random') else W[:,j]; mu=W[:,j].mean()*52*(1 if k not in('switch','random') else 1); ma=w.mean()*52; te=w.std()*sqrt(252/5)
    ir=ma/te
    print(f'{k:13}{"active " if k in("switch","random") else "       "} {ma*100:+6.1f} {te*100:5.1f} {ir:+.2f} | t2 {(2/ir)**2:6.1f}y t3.2 {(3.2/ir)**2:6.0f}y | need', *[f'{2.49*te*sqrt(T)*100/T:.0f}%/y' for T in (.25,.5,1)],'|',*[f'{Ph(ir*sqrt(T)):.2f}' for T in (.25,.5,1)])
print('last 24 months TE', *(f'{k} {W[-104:,j].std()*sqrt(50.4)*100:.0f}' for j,k in enumerate(K)))
print('corr weekly excess vs XLK, switch/random when active'); print('          ',*[k[:7].rjust(8) for k in K]); c=np.corrcoef(W[aw].T); c2=np.corrcoef(W.T)
for i,k in enumerate(K): print(k.rjust(12),*[f'{(c if k in("switch","random") or K[j] in("switch","random") else c2)[i,j]:8.2f}' for j in range(8)])
G=wk(L); rr=np.corrcoef(G[:,:9].T); print('raw return corr: weekly_mom-monthly',rr[5,7].round(2),'switch-mix(active)',np.corrcoef(G[aw][:,[1,0]].T)[0,1].round(2),'switch-monthly(active)',np.corrcoef(G[aw][:,[1,7]].T)[0,1].round(2),'mix-XLK',rr[0,8].round(2))
ev=np.linalg.eigvalsh(c2); ca=np.linalg.eigvalsh(c); print('effective independent bets', (ev.sum()**2/(ev**2).sum()).round(1),'active weeks',(ca.sum()**2/(ca**2).sum()).round(1),'of 8 (revision=0)')
# luck: demeaned joint block bootstrap of ACTIVE weeks (live fund starts in DANGER), 4-week blocks
rng=np.random.default_rng(0)
def boot(X,w,B=20000):
    nb=int(np.ceil(w/4)); s=rng.integers(0,len(X)-4,(B,nb)); ix=(s[:,:,None]+np.arange(4)).reshape(B,-1)[:,:w]; return X[ix].sum(1)
Z=W-W.mean(0); Wa=W.copy()
for lab,w in (('3mo',12),('6mo',25),('12mo',50)):
    S=boot(Z,w); be=(np.exp(S)-1)*100
    T=boot(W,w); truth=np.argmax(W.mean(0)); 
    print(lab,'NO SKILL: best book ahead of XLK by median %.0f pts, any >10pts %.0f%%; switch beats XLK&random %.0f%%; >=1 of 5 non-control long/fast books beats both %.0f%%'%(np.median(be.max(1)),(be.max(1)>10).mean()*100,((S[:,1]>0)&(S[:,1]>S[:,3])).mean()*100,((S[:,[0,1,2,4,5,6,7]]>np.maximum(0,S[:,[3]])).any(1)).mean()*100),
      '| HIST EDGES TRUE: truly best (%s) is ranked first %.0f%%'%(K[truth],(T.argmax(1)==truth).mean()*100))
# controls
U=wk(L[:,9]-L[:,8]); print('TE of switch minus random basket (active) %.0f%%, minus universe mean %.0f%%; weekly_mom minus random %.0f, minus universe %.0f; random minus universe %.0f'%tuple(x.std()*sqrt(50.4)*100 for x in ((W[:,1]-W[:,3])[aw],(W[:,1]-U)[aw],(W[:,5]-W[:,3])[aw],(W[:,5]-U)[aw],(W[:,3]-U)[aw])))
print('weekly-monthly gap: TE %.0f%%, edge %.1f%%/y'%((W[:,5]-W[:,7]).std()*sqrt(50.4)*100,(W[:,5]-W[:,7]).mean()*50.4*100))
print('closed cohorts per year',len(coh)/((n-261)/252),'inactive share (identical to XLK)',1-ac.mean())
