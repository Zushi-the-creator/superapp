from m import *;sys.path.insert(0,B+'bt11');D=data();G=np.random.default_rng(5)
import d as au
for w in'AB':
    P=paths(D,w,126,0,500,2520,G);DG,p=danger(P[0],P[4]);N=500
    q=np.array([p[t+1]/p[max(0,t-250):t+2].max(0)-1 for t in range(2520)]);print('danger mismatch',((q<=-.07)&(q>-.15)!=DG).sum())
    a=au.sim(P[0],P[1],P[2],dS=P[4],dX=P[5]);f=sim(*P,DG,.5,0);print(w,'auditor stopped/mean/med',a[1].mean(),a[0].mean().round(3),np.median(a[0]).round(3),'mine',f[1].mean(),f[0].mean().round(3),np.median(f[0]).round(3))
    t=sim(*P,DG,.5,1);print('bills<cash paths',(t[0]<f[0]-1e-9)[f[1]].sum(),'of',f[1].sum(),'max gap',(f[0]-t[0]).max());z=sim(*P,DG,0,0,track=True);print('hit .5 agrees',((z[4][.5]>=0)==f[1]).mean())
