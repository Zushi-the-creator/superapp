"""Ideas A and B. ETF: signal close i, fill open i+1. See DESIGN.txt. Usage ab.py"""
import numpy as np,itertools,sys
z=np.load('px.npz')
days=z['XLK_d'];days=days[np.isin(days,z['SPY_d'])];N=len(days)
def al(t):
    d=z[t+'_d'];a=z[t];o=np.full((N,2),np.nan);k=np.searchsorted(d,days);ok=(k<len(d));ok[ok]&=d[k[ok]]==days[ok];a=a[k[ok]]
    o[ok,0]=a[:,0]*a[:,2]/a[:,1];o[ok,1]=a[:,2];return o
P={t:al(t) for t in('XLK','SPY','QQQ','IEF','TLT','GLD')}
i=np.clip(np.searchsorted(z['^IRX_d'],days,side='right')-1,0,None);RF=np.clip(z['^IRX'][i,1],0,None)/100/252
yr=days.astype('datetime64[Y]').astype(int)+1970
def sim(O,C,W,rf,yr,a,b,cost=.0005,fin=.01,tax=.25,lag=0,stop=.5):
    """O,C: T x K adjusted prices. W[i]: target weights decided at close i (nan row = no trade), filled at open i+1+lag. Returns equity at closes a..b-1, net of cost and yearly tax; final liquidation tax in last value separately."""
    K=O.shape[1];sh=np.zeros(K);bas=np.zeros(K);cash=1.;real=0.;cf=0.;eq=[];pk=1.;dead=False;to=0.;OO=O.tolist() if 0 else O
    for i in range(a,b):
        if i>a and yr[i]!=yr[i-1]:
            g=real+cf
            if g>0: cash-=tax*g;cf=0.
            else: cf=g
            real=0.
        j=i-1-lag
        w=None
        if i==a: 
            q=max(j,0)
            while q>0 and np.isnan(W[q,0]): q-=1
            w=W[q]
        elif j>=0 and not np.isnan(W[j,0]): w=W[j]
        if dead: w=np.zeros(K) if sh.any() else None
        if w is not None:
            o=O[i];v=cash+(sh*o).sum();new=w*v*(1-cost)/o if v>0 else sh*0
            for k in range(K):
                d=new[k]-sh[k]
                if d<0: real+=-d*(o[k]*(1-cost)-bas[k]);cash+=-d*o[k]*(1-cost)
                elif d>0: bas[k]=(bas[k]*sh[k]+d*o[k]*(1+cost))/new[k];cash-=d*o[k]*(1+cost)
                to+=abs(d)*o[k]/v
            sh=new
        it=cash*(rf[i] if cash>0 else rf[i]+fin/252);cash+=it;real+=it
        v=cash+(sh*C[i]).sum();eq.append(v);pk=max(pk,v)
        if v<pk*(1-stop): dead=True
    g=real+cf+(sh*(C[b-1]*(1-cost)-bas)).sum();fv=v-tax*max(g,0)
    return np.array(eq),fv,to/((b-a)/252),dead
def stats(e,fv,rf):
    r=np.diff(np.r_[1,e])/np.r_[1,e[:-1]];x=r-rf;n=len(r);return dict(cagr=(fv**(252/n)-1)*100,vol=r.std()*252**.5*100,sh=x.mean()/x.std()*252**.5,dd=(e/np.maximum.accumulate(e)-1).min()*100,r=r)
def hold(p,k,rf,yr,a,b,**kw):
    O,C=p[:,:1],p[:,1:2];W=np.full((len(O),1),np.nan);W[max(a-1,0)]=k
    if abs(k-1)>1e-9:
        cur=k;v=C[:,0]
        for i in range(a+1,b):
            g=v[i]/v[i-1]
            if g==g: cur=cur*g/(cur*g+1-cur)
            if abs(cur-k)>.05: W[i]=k;cur=k
    return sim(O,C,W,rf,yr,a,b,**kw)
def match(p,vol,rf,yr,a,b,**kw):
    k=1.
    for _ in range(4):
        q=hold(p,k,rf,yr,a,b,**kw);s=stats(q[0],q[1],rf[a:b]);k*=vol/s['vol']
    return k,s
def tb(r,b,L=21):
    e=np.log1p(r)-np.log1p(b);m=len(e)//L;s=e[:m*L].reshape(m,L).sum(1);return s.mean()/s.std(ddof=1)*m**.5
def alpha(r,b,L=10):
    X=np.c_[np.ones(len(b)),b];B=np.linalg.lstsq(X,r,rcond=None)[0];u=(r-X@B)[:,None]*X;S=u.T@u
    for l in range(1,L+1): g=u[l:].T@u[:-l];S+=(1-l/(L+1))*(g+g.T)
    I=np.linalg.inv(X.T@X);V=I@S@I;return B[0]*252*100,B[0]/V[0,0]**.5,B[1]
def volw(C,L,cap,band,tr,start=252):
    """target weight path; only from past closes"""
    r=np.r_[0,np.diff(C)/C[:-1]];n=len(C);c1=np.cumsum(r);c2=np.cumsum(r*r);cc=np.cumsum(C);W=np.full((n,1),np.nan);cur=-9;ex=np.nan;acc=[0.,0]
    for i in range(L,n):
        v=((c2[i]-c2[i-L])/L-((c1[i]-c1[i-L])/L)**2)**.5;acc[0]+=v;acc[1]+=1
        if i<start: continue
        w=min(cap,acc[0]/acc[1]/max(v,1e-5))
        if tr and C[i]<(cc[i]-cc[i-200])/200: w=0.
        if cur==-9 or abs(w-cur)>band or (w==0 and cur!=0): W[i]=w;cur=w
    return W
GA=list(itertools.product((21,63),(1.,1.5),(.10,.25),(0,1)))
GB=list(itertools.product(('IEF','TLT'),(0,1),('iv','fix'),(63,252)))
def sleeves(R,Cs,g,wt,h,off=0,start=260):
    n,K=Cs.shape;W=np.full((n,K),np.nan);fx=np.array([.6,.2,.2] if K==3 else [.6,.4])
    for i in range(start+off,n,h):
        x=R[i-251:i+1]
        if np.isnan(x).any(): continue
        if wt=='fix': W[i]=fx
        else: s=1/x.std(0);W[i]=s/s.sum()
    return W
def nb(G,g): return [q for q in G if sum(x!=y for x,y in zip(q,g))<=1]
