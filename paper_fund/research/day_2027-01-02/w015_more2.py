import fast,numpy as np
from fast import *
X=load();P=build(*X);A=load(chrd=True);P2=build(*A);print('CHRD: days with changed picks',sum(set(P[i])!=set(P2[i]) for i in P));j=X[1].index('CHRD');rk=[(X[4][i-62:i+1]).mean(0) for i in range(1400,3010,10)];print('CHRD best liquidity rank',min(int((r>r[j]).sum()) for r in rk))
m=A[0]<np.datetime64('2020-11-20');print('removed bars',np.isfinite(X[3][m,j]).sum(),'left before',np.isfinite(A[3][m,j]).sum(),'first bar',A[0][np.flatnonzero(np.isfinite(A[3][:,j]))[0]])
E_=load(dead=True);P3=build(*E_);D,T=E_[:2]
for nm,h in(('weekly',5),('monthly',21)):
    fast.NOSTOP=True;b=np.median(run(D,X[2],X[3],P,h)[:,0]);c=np.median(run(D,E_[2],E_[3],P3,h)[:,0]);fast.NOSTOP=False;r=run(D,E_[2],E_[3],P3,h);print(nm,'nostop',round(b,1),'with dead',round(c,1),'stop',np.median(r[:,0]).round(1))
    fast.NOSTOP=True;print('  nostop low/mid/high/hair5',[round(np.median(run(D,X[2],X[3],P,h,mm,4)[:,0]),1) for mm in((.03,.1,-.7,.1),(.05,.2,-.85,.05),(.08,.35,-1.,0.),'hair5')]);fast.NOSTOP=False
    H={}
    for i in P3:
        if i+1+h<len(D):
            for p in P3[i]:
                if T[p][0]=='+':H.setdefault(T[p],[]).append(E_[2][i+1+h,p]/E_[2][i+1,p]-1)
    print('  ',{t:(len(v),f'{np.nanmean(v)*100:+.1f}%',f'min {np.nanmin(v)*100:+.0f}%') for t,v in H.items()})
