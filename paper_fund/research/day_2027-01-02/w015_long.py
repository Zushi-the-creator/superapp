import sys,numpy as np,time
R='/tmp/claude-0/s/407773499896/scratchpad/';src=open('/home/user/superapp/paper_fund/research/books_bt.py').read().split('def stat(r)')[0]
src=src.replace('sys.argv[1]',"R+'h3/hist.npz'")
a="q = np.where(np.isnan(q), 1, q); eq";b="x = np.where(np.isnan(x), q[-1], x); got";assert a in src and b in src
src=src.replace(a,"q = np.where(np.isnan(q), 1, q); q, TA = HOOK(q); eq").replace(b,"x = np.where(np.isnan(x), q[-1], x); x = np.where(TA, q[-1], x*(HX if HX<1 else 1)); got")
exec(src);HX=1.
_p=picks
def picks(k,i,N,rng): return _p('mom' if DANGER[i] else 'brk',i,N,rng) if k=='main' else _p(k,i,N,rng)
none=lambda q:(q,np.zeros(q.shape[1],bool))
def inj(tot,fs,L,g,rg):
    def f(q):
        m,k=q.shape;ta=rg.random(k)<1-np.exp(-tot*m/252);q=q.copy()
        for j in np.flatnonzero(ta):
            d=rg.integers(m);q[d:,j]=(q[d-1,j] if d else 1)*(1+(L if rg.random()<fs else g))
        return q,ta
    return f
def h5(q): return q*.95**(np.arange(1,len(q)+1)/252)[:,None],np.zeros(q.shape[1],bool)
def stp(r):
    eq=r[3];k=np.flatnonzero(~np.isnan(eq));x=eq[k];h=np.flatnonzero(x/np.maximum.accumulate(x)<=.5)
    return (r[0],0) if not len(h) else (((x[h[0]]*.9995)**(252/(n-1-k[0]))-1)*100,1)
SC=(('low',.03,.10,-.70,.10),('mid',.05,.20,-.85,.05),('high',.08,.35,-1.,0.))
if __name__=='__main__':
    offs=range(0,90,10);t0=time.time()
    def show(nm,r): s=[stp(x) for x in r];print(f"{nm:22} nostop {np.median([x[0] for x in r]):5.1f} | stop {np.median([x[0] for x in s]):5.1f} [5-95% {np.percentile([x[0] for x in s],5):.1f}..{np.percentile([x[0] for x in s],95):.1f}] stopped {np.mean([x[1] for x in s])*100:.0f}% | beats 19.8: {np.mean([x[0]>19.8 for x in s])*100:.0f}% | {time.time()-t0:.0f}s",flush=True)
    for nm,k,N,w in (('switch','mom',10,'danger'),('breakout','brk',10,'always'),('mom5 always','mom',5,'always'),('main as rules','main',5,'always')):
        HOOK=none;HX=1.;show(nm+' base',[sim(k,N,90,o,w) for o in offs])
        for s,*p in SC:
            r=[]
            for z in range(20): HOOK=inj(*p,np.random.default_rng(z));r+=[sim(k,N,90,o,w) for o in offs]
            show(nm+' '+s,r)
        HOOK=h5;HX=.95**(90/252);show(nm+' hair5',[sim(k,N,90,o,w) for o in offs]);HX=1.
    HOOK=inj(1e9,1,-1.,0,np.random.default_rng(0));print('control all die',sim('mom',10,90,0,'danger')[0]);HOOK=inj(0,1,-1.,0,np.random.default_rng(0));print('control rate 0',sim('mom',10,90,0,'danger')[0]-(globals().__setitem__('HOOK',none) or sim('mom',10,90,0,'danger')[0]))
