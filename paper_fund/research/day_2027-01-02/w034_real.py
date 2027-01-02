# extra check, not in the pass line: windows in real historical order, own means, 20 noise draws
from m import *;D=data();S,X,K,rf,e,dS,dX=D['A'];L=len(S);H=2520;G=np.random.default_rng(3)
M=load('10_Portfolios_Prior_12_2_Daily.csv');c=K.std()/(M[:,10].std()/100);K2=K-(c-1)/c*K.mean()
st=np.arange(0,L-H,126).repeat(10);ix=st[None]+np.arange(H)[:,None];N=len(st);j=(G.integers(0,len(e),(120,N)).repeat(21,0)+np.tile(np.arange(21),120)[:,None])%len(e)
k=K2[ix]+e[j]
for nm,ded in(('real means',0),('basket minus 5 points a year',.05/252)):
    P=(S[ix],X[ix],np.maximum(k-ded,-.95),rf[ix],dS,dX);DG,_=danger(P[0],dS);Hh=hold(P[0],dS);print(nm,'windows',N//10,'SPY med %.0f'%(np.median(Hh)*100))
    for n,v in zip(('V1 cash','V2 bills','V3 SPY','V4 XLK','V5 60%','V6 none'),[(.5,0),(.5,1),(.5,2),(.5,3),(.4,0),(0,0)]):
        f,d,m,r,_=sim(*P,DG,*v);print(f'  {n:8} mean {f.mean()*100:.0f} med {np.median(f)*100:.0f} p5 {np.percentile(f,5)*100:.0f} <SPY {np.mean(f<Hh)*100:.0f}% stopped {d.mean()*100:.0f}% worst {m.min()*100:.0f}')
