import numpy as np,pandas as pd,re,warnings;warnings.filterwarnings('ignore')
z=np.load('../res3/px.npz');F={}
for t in('XLK','SPY','IEF','TLT','GLD'):
    d=pd.to_datetime(z[t+'_d']);a=z[t];F[t]=pd.DataFrame({'o':a[:,0]*a[:,2]/a[:,1],'c':a[:,2],'raw':a[:,1]},index=d)
ix=F['XLK'].index;irx=pd.Series(z['^IRX'][:,1],pd.to_datetime(z['^IRX_d'])).reindex(ix,method='ffill').shift(1).fillna(0)/100/252
def run(px,w,dates,reb,cost=5e-4,divtax=False,band=None):
    """own ledger: average cost, buy at open, cash at bill, borrow bill+1, yearly tax. returns daily r (pre final tax) and after-tax cagr"""
    o=pd.concat([F[t].o for t in px],axis=1).loc[dates].values;c=pd.concat([F[t].c for t in px],axis=1).loc[dates].values;rw=pd.concat([F[t].raw for t in px],axis=1).loc[dates].values
    y=dates.year;rf=irx.loc[dates].values;n=len(px);q=np.zeros(n);B=np.zeros(n);cash=1.;G=0.;L=0.;E=[];go=True;w=np.array(w,float);last=0
    for i in range(len(dates)):
        if i and y[i]!=y[i-1]:
            net=G-L;cash-=.25*max(net,0);L=max(-net,0);G=0.
        if divtax and i:
            dv=q*c[i-1]*np.clip((c[i]/c[i-1])/(rw[i]/rw[i-1])-1,0,.02)*( (c[i]/c[i-1])/(rw[i]/rw[i-1])-1>2e-4);G+=dv.sum();B+=dv
        if go:
            v=cash+q@o[i];tg=w*v*(1-cost)/o[i];dq=tg-q
            for k in range(n):
                if dq[k]<0: f=-dq[k]/q[k];G+=-dq[k]*o[i,k]*(1-cost)-B[k]*f;B[k]*=1-f
                else:B[k]+=dq[k]*o[i,k]*(1+cost)
            cash-=dq@o[i]+np.abs(dq)@o[i]*cost;q=tg;last=i
        it=cash*(rf[i]+(0.01/252 if cash<0 else 0));cash+=it;G+=it;e=cash+q@c[i];E.append(e)
        go=(i+1-last>=reb) if band is None else abs(q@c[i]/e-w.sum())>band
    E=np.array(E);fin=E[-1]-.25*max(G-L+(q@c[-1])*(1-cost)-B.sum(),0)
    r=np.diff(np.r_[1,E])/np.r_[1,E[:-1]];return r,(fin**(252/len(r))-1)*100
def eq(px,w,a,b,reb=252,bench='XLK',**k):
    D=ix[(ix>=a)&(ix<=b)];r,g=run(px,w,D,reb,**k);kk=1.
    for _ in range(5):
        kw={x:v for x,v in k.items() if x!='band'};s,h=run([bench],[kk],D,1,band=.05,**kw);kk*=r.std()/s.std()
    e=np.log1p(r)-np.log1p(s);return g,h,g-h,tt(e),r.std()*1587.5,kk,e
def tt(e,L=21): m=len(e)//L;s=e[:m*L].reshape(m,L).sum(1);return s.mean()/s.std(ddof=1)*m**.5
f=lambda x:'after-tax %.1f vs eq-risk %.1f diff %+.2f t %+.2f vol %.1f k %.2f'%x[:6]
if __name__=='__main__':
    X=('XLK','IEF','GLD');W=(.6,.2,.2)
    for a,b in(('2006-01-03','2026-12-31'),('2006-01-03','2014-12-31'),('2015-01-02','2026-12-31')):
        print('60/20/20',a[:4],b[:4],f(eq(X,W,a,b)),'| div taxed',f(eq(X,W,a,b,divtax=True)))
    a,b='2006-01-03','2026-12-31'
    print('no gold 60/40',f(eq(('XLK','IEF'),(.6,.4),a,b)));print('no bonds 80/20 gold',f(eq(('XLK','GLD'),(.75,.25),a,b)));print('vs SPY',f(eq(X,W,a,b,bench='SPY')))
    print('XLK/IEF 60/40 FINAL',f(eq(('XLK','IEF'),(.6,.4),'2015-01-02',b)))
    full=eq(X,W,a,b)[6];D=ix[(ix>=a)&(ix<=b)];y=D.year
    print('yearly log diff %',{int(q):round(full[y==q].sum()*100,1) for q in np.unique(y)});yy=np.array([full[y==q].sum() for q in np.unique(y)]);print('t yearly',yy.mean()/yy.std(ddof=1)*len(yy)**.5,'drop year t range',*[round(f_([tt(full[y!=q]) for q in np.unique(y)]),2) for f_ in(min,max)])
    for s in range(2006,2018,2): print('start',s,f(eq(X,W,f'{s}-01-02',b)))
    # inverse-vol B pick, annual: weights from prior 252d
    # selection-aware: 16 cells replaced by 12 static mixes of own, centred block bootstrap
    cells=[(p,w) for bd in('IEF','TLT') for p,w in((('XLK',bd,'GLD'),(.6,.2,.2)),(('XLK',bd),(.6,.4)),(('XLK',bd,'GLD'),(.25,.5,.25)),(('XLK',bd),(.3,.7)))]
    Z=np.array([eq(p,w,a,b)[6] for p,w in cells]);ts=[tt(q) for q in Z];print('cells full-period t',np.round(ts,2))
    m=Z.shape[1]//21;S=Z[:,:m*21].reshape(len(Z),m,21).sum(2);S0=S-S.mean(1,keepdims=True);R=np.random.default_rng(0);mx=[];one=[]
    for _ in range(5000): s=S0[:,R.integers(0,m,m)];t=s.mean(1)/s.std(1,ddof=1)*m**.5;mx.append(t.max());one.append(t[0])
    print('P(one cell t>=obs)',np.mean(np.array(one)>=ts[0]),'P(max of 8 cells>=obs)',np.mean(np.array(mx)>=ts[0]))
