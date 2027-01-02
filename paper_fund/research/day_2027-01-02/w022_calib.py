import sys,json,numpy as np,collections
S='/tmp/claude-0/s/407773499896/scratchpad/'
B=json.load(open(S+'d3/bars.json'))
Z=np.load(S+'h3/hist.npz');TS=set(Z['tickers'])
P=[];A=[]
for t,r in B.items():
    if t[0]=='^' or len(r)<64 or t not in TS: continue
    a=np.array([x[1:6] for x in r],float);o,h,l,c,v=a.T
    tr=np.maximum(h[1:],c[:-1])-np.minimum(l[1:],c[:-1]); pr=np.maximum(np.maximum(o[1:],c[1:]),c[:-1])-np.minimum(np.minimum(o[1:],c[1:]),c[:-1])
    dv=np.array([(c*v)[max(0,i-62):i+1].mean() for i in range(len(c))])
    for i in range(63,len(c),5):
        if dv[i]>1e8: P.append(pr[i-14:i].mean()/c[i]*100);A.append(tr[i-14:i].mean()/c[i]*100)
P,A=np.array(P),np.array(A);hi=A>8
print(len(P),'corr',np.corrcoef(P,A)[0,1],'median ratio all',np.median(A/P),'ATR>8',np.median(A[hi]/P[hi]),'ATR 12-20',np.median((A/P)[(A>12)&(A<20)]))
k=np.median((A/P)[(A>12)&(A<20)])
for x in(8,10,12,15,20):
    a,b=A>=x,P*k>=x;print(x,'real',a.sum(),'proxy',b.sum(),'both',(a&b).sum())
json.dump(float(k),open('k.json','w'))
