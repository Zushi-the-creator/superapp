import fast,numpy as np
from fast import *
X=load();A=load(chrd=True);D,T,O,C,DV=X;j=T.index('CHRD');P=build(*X);P2=build(*A)
d=[i for i in P if set(P[i])!=set(P2[i])];print([str(D[i]) for i in d],'CHRD picked old',[str(D[i]) for i in P if j in P[i]],'new',sum(j in P2[i] for i in P2))
tp=[i for i in range(260,len(D),5) if (lambda r:(r>r[j]).sum()<600)(np.nan_to_num(DV[i-62:i+1].mean(0)))];print('CHRD in top600 dates',D[tp[0]],D[tp[-1]],len(tp),'before splice',sum(D[i]<np.datetime64('2020-11-20') for i in tp));print('OAS path',[(str(D[i]),round(float(C[i,j]),3)) for i in range(260,1485,120)])
fast.NOSTOP=True
for h in(5,21): print(h,np.median(run(D,O,C,P,h)[:,0]),np.median(run(D,A[2],A[3],P2,h)[:,0]))
exec(open('long.py').read().split("if __name__")[0]);HOOK=none
f=lambda:[round(float(np.median([sim(k,N,90,o,w)[0] for o in range(0,90,10)])),2) for k,N,w in(('mom',10,'danger'),('brk',10,'always'),('mom',5,'always'))]
a=f();pi=[k for k in('mom','brk') for i in range(260,1480) if j in _p(k,i,10,None)];cache.clear();O,C,DV=A[2],A[3],A[4];print('switch,brk,mom5 before',a,'after',f(),'OAS pick-days',pi.count('mom'),pi.count('brk'))
