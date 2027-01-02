from m import *;D=data()
for w in'AB':
  for bl in(126,252,756):
    P=paths(D,w,bl,0,2000,2520,np.random.default_rng([34,bl,0,w=='A']));DG,p=danger(P[0],P[4]);L=np.zeros(2000,int);a=b=0.;c=0
    for t in range(2520):
        k=L>0;a+=(P[2][t]-P[1][t])[k].sum();c+=k.sum();L=np.maximum(L-1,0);L=np.where((L==0)&DG[t],90,L)
    print(w,bl,'basket minus XLK while in stocks, points a year %.1f'%(a/c*25200),'share in stocks %.2f'%(c/2520/2000))
