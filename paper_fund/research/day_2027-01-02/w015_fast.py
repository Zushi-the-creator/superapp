import numpy as np,warnings,sys,time;warnings.filterwarnings('ignore')
R='/tmp/claude-0/s/407773499896/scratchpad/'
def load(dead=False,chrd=False):
    Z=np.load(R+'h3/hist.npz');D=Z['dates'];T=list(Z['tickers']);O,C,DV=(Z[k] for k in('O','C','DV'))
    if chrd:
        i=np.searchsorted(D,np.datetime64('2020-11-20'))
        for a in(O,C,DV): a[:i,T.index('CHRD')]=np.nan
    if dead:
        d=np.load('/home/user/superapp/paper_fund/research/dead/hist_dead_partial.npz',allow_pickle=True);o,c,v=d['O'],d['C'].copy(),d['DV'];assert (d['dates']==D).all()
        for j in range(c.shape[1]):
            e=np.flatnonzero(np.isfinite(c[:,j]))[-1];c[e+1:,j]=c[e,j];o[e+1:,j]=c[e,j]
        k=[j for j,t in enumerate(d['tickers']) if t not in T];O=np.c_[O,o[:,k]];C=np.c_[C,c[:,k]];DV=np.c_[DV,v[:,k]];T+=['+'+d['tickers'][j] for j in k]
    return D,T,np.where((O>0)&(abs(np.log(O/C))<.5),O,np.nan),C,DV
def build(D,T,O,C,DV):
    n=len(D);P={}
    for i in range(260,n-2):
        dv=DV[i-62:i+1].mean(0);dv[:2]=np.nan if T[:2]==['SPY','XLK'] else 1/0;w0=C[i-252:i+1]
        dv=np.where(np.isnan(w0).any(0)|np.isnan(dv)|np.isnan(O[i])|np.isnan(O[i+1]),-1,dv);U=np.argpartition(-dv,600)[:600];w=w0[:,U];L=np.diff(np.log(w),axis=0);k=abs(L).max(0)<1.4;U,w,L=U[k],w[:,k],L[:,k]
        P[i]=U[np.argsort(-(w[-22]/w[0]-1)/L.std(0))[:10]]
    return P
def run(D,O,C,P,h,mode=None,seeds=1):
    n=len(D);yr=D.astype('M8[Y]').astype(int);out=[]
    Q={}
    for i in P:
        if i+1+h>=n: continue
        p=P[i];q=C[i+1:i+1+h,p]/O[i+1,p];q=np.where(np.isnan(q),1,q);x=O[i+1+h,p]/O[i+1,p];Q[i]=np.r_[q,np.where(np.isnan(x),q[-1],x)[None]]
    for s in range(seeds):
        rg=np.random.default_rng(s)
        for ph in range(h):
            V=V0=pk=1.;hit=None;I=[i for i in range(260+ph,n-2,h) if i in Q];y=None
            for i in I:
                if y is not None and yr[i]!=y:
                    V-=.25*max(0,V-V0);V0=max(V,V0)
                    if V<=.5*pk and not NOSTOP: hit=V;break
                y=yr[i];q=Q[i]
                if mode=='hair5': q=q*(.95**(np.minimum(np.arange(1,h+2),h)/252))[:,None]
                elif mode:
                    tot,fs,L,g=mode;ta=np.flatnonzero(rg.random(10)<1-np.exp(-tot*h/252))
                    if len(ta):
                        q=q.copy()
                        for j in ta: d=rg.integers(h);q[d:,j]=(q[d-1,j] if d else 1)*(1+(L if rg.random()<fs else g))
                m=q.mean(1);e=V*m;e[-1]=V*(m[-1]-.0012)
                pm=np.maximum(pk,np.maximum.accumulate(e));b=np.flatnonzero(e<=.5*pm)
                if len(b) and hit is None and not NOSTOP: hit=e[b[0]];break
                pk=pm[-1];V=e[-1]
            V=hit if hit is not None else V-.25*max(0,V-V0);out.append((V**(252/h/len(I))*100-100,hit is not None))
    return np.array(out)
NOSTOP=False
if __name__=='__main__':
    t0=time.time();X=load();P=build(*X);D,T,O,C,DV=X;print('built',round(time.time()-t0))
    for nm,h,ns in(('weekly_mom',5,20),('monthly',21,8)):
        for s,m in(('base',None),('low',(.03,.1,-.7,.1)),('mid',(.05,.2,-.85,.05)),('high',(.08,.35,-1.,0.)),('hair5','hair5')):
            k=ns if isinstance(m,tuple) else 1;NOSTOP=True;a=run(D,O,C,P,h,m,k);NOSTOP=False;r=run(D,O,C,P,h,m,k);print(f"{nm} {s:5} nostop {np.median(a[:,0]):.1f} | stop {np.median(r[:,0]):.1f} [{np.percentile(r[:,0],5):.1f}..{np.percentile(r[:,0],95):.1f}] stopped {r[:,1].mean()*100:.0f}% beats19.8 {np.mean(r[:,0]>19.8)*100:.0f}% {time.time()-t0:.0f}s",flush=True)
