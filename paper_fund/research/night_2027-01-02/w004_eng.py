import sys,numpy as np,warnings; warnings.filterwarnings('ignore')
Z=np.load('/tmp/claude-0/s/407773499896/scratchpad/h3/hist.npz');D,O,C=(Z[k] for k in('dates','O','C'));T=list(Z['tickers']);iX=T.index('XLK');n=len(D);yr=D.astype('M8[Y]').astype(int)+1970
O=np.where((O>0)&(np.abs(np.log(O/C))<.5),O,np.nan)
q=np.load('/tmp/claude-0/s/407773499896/scratchpad/imp_lab/picks.npz');P,R=q['P'],q['R']; H=21; KS=(1,2,3,4,5,7,10,21)
def paths(pk,N=10,ban=()):
    M=np.full((n,H),np.nan);X=np.full(n,np.nan)           # M[i,d]= close of day i+1+d / entry open; X[i]= exit open i+1+H / entry
    for i in range(260,n-1):
        p=[a for a in pk[i] if a not in ban][:N];w=C[i+1:i+1+H][:,p].astype(float)
        for d in range(1,len(w)):w[d]=np.where(np.isnan(w[d]),w[d-1],w[d])
        o=O[i+1,p];o=np.where(np.isnan(o),C[i,p],o);w=np.where(np.isnan(w),o,w);M[i,:len(w)]=(w/o).mean(1)
        if i+1+H<n:e=O[i+1+H,p];X[i]=(np.where(np.isnan(e),w[-1],e)/o).mean()
    return M,X
def book(M,X,K,s,z,stop=True,slip=.0005,lag=0,fee=1.,y=yr,entry=1):
    """first signal at close s; last close z. returns daily equity from s to z, last point after selling and tax; stopped flag"""
    V=np.zeros(K);B=np.zeros(K);cash=np.full(K,1e5/K);sig=np.full(K,-1);nxt=s+1+np.round(np.arange(K)*H/K).astype(int);cf=0.;g=0.;eq=[1e5];free=10;pk=1e5;cnt=0
    for t in range(s+1,z+1):
        if y[t]!=y[t-1]:
            tx=.25*max(g+cf,0);cf=min(g+cf,0);g=0.;tot=(eq[-1]);f=1-tx/tot;V*=f;B*=f;cash*=f
        if (t-s-1)%21==0:free=10
        for j in np.flatnonzero(nxt==t):
            if sig[j]>=0:
                v=V[j]*X[sig[j]];k=max(0,10-free);free=max(0,free-10);v=v*(1-slip)-k*fee;g+=v-B[j];cash[j]=v;V[j]=0
            i=t-1-lag;k=max(0,10-free);free=max(0,free-10);c=cash[j]-k*fee;B[j]=cash[j];V[j]=c*(1-slip);cash[j]=0;sig[j]=t-1;nxt[j]=t+H
        m=sum(V[j]*M[sig[j],t-1-sig[j]] for j in range(K) if sig[j]>=0);e=m+cash.sum();pk=max(pk,e);hit=stop and e<=.5*pk
        if hit or t==z:
            g+=m*(1-slip)-B.sum();e=m*(1-slip)+cash.sum()-.25*max(g+cf,0);eq.append(e)
            if t<z:eq+= [e]*(z-t)
            return np.array(eq),hit
        eq.append(e)
def st(e):
    x=np.diff(np.log(e));return (e[-1]/e[0])**(252/len(x))*100-100,x.mean()/max(x.std(),1e-9)*252**.5,(e/np.maximum.accumulate(e)-1).min()*100,x.std()*252**.5*100
def xl(s,z,vol):
    """XLK at the same volatility, 3.5% financing, 25% tax at the end, same 50% stop"""
    a=C[s+1:z+1,iX].astype(float);r=np.r_[a[0]/O[s+1,iX]-1,np.diff(a)/a[:-1]];L=vol/(np.log1p(r).std()*252**.5*100);w=np.r_[1,np.cumprod(1+L*r-(L-1)*.035/252)]
    h=np.flatnonzero(w/np.maximum.accumulate(w)<=.5)
    if len(h):w[h[0]:]=w[h[0]]
    w[-1]-=.25*max(w[-1]-1,0);return (*st(w)[:2],L)
ix=lambda d:int(np.searchsorted(D,np.datetime64(d)))
PER={'2016-21':(ix('2016-01-20'),ix('2022-01-01')-1),'2022-26':(ix('2022-01-01')-1,n-1)}
def run(M,X,K,per,**k):
    s,z=per;A=[];
    for o in range(H):
        e,h=book(M,X,K,s+o,z,**k);u=book(M,X,K,s+o,z,**{**k,'stop':False})[0];r=st(e);q_=st(u);x=xl(s+o,z,q_[3]);A.append((*r[:3],h,x[0],x[1],x[2],q_[0],q_[2]))
    return np.array(A,float)
