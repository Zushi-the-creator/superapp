from run import *
# engine check: 100% XLK, no trades, must equal buy and hold
r,_=sim(xo[:,None],xc[:,None],lambda i:np.ones(1),rfE,c15,N,cost=0,step=10**6);print('engine',np.prod(1+r[1:]),xc[-1]/xc[c15])
A=[];
for o in range(21):
    r,_=sim(O,C,TW((252,),1),rfE,c15+o,N);x=xr[c15+o:];f=blk(rfE[c15+o:]);y=blk(r)-f;X=blk(x)-f;Z=np.c_[np.ones(len(X)),X];c=np.linalg.lstsq(Z,y,rcond=None)[0];e=y-Z@c;A.append((c[0]*1200,c[0]/np.sqrt(e@e/(len(y)-2)*np.linalg.inv(Z.T@Z)[0,0])))
A=np.array(A);print('21 starts alpha med/min/max',np.median(A,0),A.min(0),A.max(0))
So,Sc=mat(SU);SR=np.zeros_like(Sc);SR[1:]=Sc[1:]/Sc[:-1]-1
# combo with right tax: XLK deferred, sleeve taxed yearly, rebalanced at year end (only sleeve-side tax; XLK trims taxed on average gain)
y=D.astype('M8[Y]').astype(int)
for nm,W,OO,CC in(('T',TW((252,),1),O,C),('B',BW(SR,np.nan_to_num(sr),3),So,Sc)):
    s,_=sim(OO,CC,W,rfE,c15,N);k=.7;a,bas,b,loss,cv=.7,.7,.3,0,[];g0=.3
    for i in range(len(s)):
        a*=1+xr[c15+i];b*=1+s[i]
        last=i==len(s)-1
        if last or y[c15+i+1]!=y[c15+i]:
            g=b-g0-loss;t=a+b
            if last:sell=a
            else:sell=max(a-.7*t,0)
            g+=sell*(1-bas/a);bas*=1-sell/a;loss=max(-g,0);tax=.25*max(g,0)
            if not last:
                buy=max(.7*t-a,0);a+=buy-sell;bas+=buy;b=t-a-tax-.0005*(buy+sell)
            else:a=0;b=t-tax
            g0=b
        cv.append(a+b)
    cv=np.array(cv);ret=cv[1:]/cv[:-1]-1;x=xr[c15:];kk=.7*0+np.std(.7*x+.3*s)/x.std();q=taxed(rfE[c15:]+kk*(x-rfE[c15:]),rfE[c15:],D[c15:],False,False)
    print('combo',nm,'after tax %.1f dd %.0f | XLK@%.2f %.1f dd %.0f'%((cv[-1]**(252/len(s))-1)*100,(cv/np.maximum.accumulate(cv)-1).min()*100,kk,q[0],q[1]))
s,_=sim(O,C,TW((252,),1),rfE,c15,N)
for Y in(2018,2020,2022,2025,2026):
    m=y[c15:]==Y-1970;print(Y,'T %.1f XLK %.1f AQMIX %.1f'%tuple(100*(np.prod(1+z[m])-1) for z in(s,xr[c15:],rt(al('AQMIX')[1])[c15:])))
