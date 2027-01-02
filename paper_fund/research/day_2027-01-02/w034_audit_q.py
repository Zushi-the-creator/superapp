from own import *
H=2520;N=1500;L=len(S);G=np.random.default_rng(8);nb=-(-H//126);ix=(G.integers(0,L,(nb,N)).repeat(126,0)[:H]+np.tile(np.arange(126),nb)[:H,None])%L;j=(G.integers(0,len(e),(120,N)).repeat(21,0)+np.tile(np.arange(21),120)[:,None])%len(e)
mu=S.mean();KK=np.maximum(be*(K[ix]-K.mean())+e[j]+mu,-.95);p=(S[ix],X[ix]-X.mean()+mu,KK)
c,_,at,vs=engine(*p,dS,dX,'cash');print('switch: stopped within 20/40/60/250 sessions',[round(float(np.mean((at>=0)&(at<t))*100),2) for t in(20,40,60,250)],'median stop year',np.median(at[at>=0])/252)
# always-in-stocks book
v=np.cumprod(1+KK,0);q=(v/np.maximum.accumulate(np.maximum(v,1),0)).min(0)
for t in(20,40,60):w=v[:t];print('always 10 stocks, stop inside',t,round(float(np.mean((w/np.maximum(np.maximum.accumulate(w,0),1)).min(0)<=.5)*100),2),'%')
# triviality: gain explained by stop value x SPY growth over what is left
s,*_=engine(*p,dS,dX,'spy');z=at>=0;cs=np.vstack([np.ones(N),np.cumprod(1+p[0],0)]);gr=(cs[-1]/cs[np.minimum(at+2,H),np.arange(N)])[z]
pred=vs[z]*(gr-1);d=(s-c);print('gain vs (stop value x SPY growth after stop): corr %.4f, mean gain %.1f pred before tax %.1f'%(np.corrcoef(d[z],pred)[0,1],d[z].mean()*100,pred.mean()*100),'| years left',((H-at[z])/252).mean())
print('mean of 5 strong rounds then 5 SPY rounds');import sys;sys.path.insert(0,'/home/user/superapp/paper_fund/tools');import hurdle
ok=0;M=20000;
for nm,f in(('5 real + 5 SPY',lambda x:np.c_[x[:,:5],np.full((len(x),5),-.0002)]),('10 real',lambda x:x)):
    for m in(0,.10):
        x=f(G.normal(m,.08,(M,10)));t=x.mean(1)/x.std(1,ddof=1)*10**.5;print(nm,'true excess',m,'pass',np.mean(t>hurdle.crit(10)).round(4))
