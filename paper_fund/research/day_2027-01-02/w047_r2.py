from e import *
mx=dict(core=.4,lab=.2,main0=.4)
q=lambda a,**k:[book(a,o,**{**mx,**k}) for o in off]
def pair(nm,**k):
    A,N=q(1,**k),q(0,**k);f=lambda R:[r['cagr'] for r in R];g=np.array(f(A))-f(N);h=[np.array([hf(r,*w) for r in A])-[hf(r,*w) for r in N] for w in((341,m-1),(m-1,n-1))]
    print(f'{nm:22} now {np.median(f(N)):.1f} alt {np.median(f(A)):.1f} | gain med {np.median(g):+.1f} [{g.min():+.1f}..{g.max():+.1f}] wins {sum(g>0)}/9 | halves {np.median(h[0]):+.1f} ({sum(h[0]>0)}/9) {np.median(h[1]):+.1f} ({sum(h[1]>0)}/9) | worst fall {min(r["dd"] for r in N):.0f} -> {min(r["dd"] for r in A):.0f} stops {sum(r["stop"] is not None for r in N)} -> {sum(r["stop"] is not None for r in A)}',flush=True);return A,N
A,N_=pair('base, whole mix');pair('entry a day later',lag=1);pair('hold 63',h=63);pair('hold 126',h=126);pair('no correlation rule',cor=False);pair('no half size',half=False)
# remove 10 best names of each
def best(R):
    w={}
    for r in R:
        for t,j,_ in r['ent']:w[j]=w.get(j,0)+Cf[min(t+90,n-1),j]/O[t,j]-1
    return sorted(w,key=lambda z:-w[z])[:10]
b1,b2=best(A),best(N_);import e as E
_r=E.rank
def ban(b):E.rank=lambda k,i,d:[j for j in _r(k,i,d) if j not in b]
import builtins
globals()['book'].__globals__['rank']=lambda k,i,d:[j for j in _r(k,i,d) if j not in b1];a=q(1);book.__globals__['rank']=lambda k,i,d:[j for j in _r(k,i,d) if j not in b2];nn=q(0);book.__globals__['rank']=_r
print('without each ones 10 best names: now %.1f alt %.1f'%(np.median([r['cagr'] for r in nn]),np.median([r['cagr'] for r in a])),[T[j] for j in b1])
# random names in DANGER
rg=np.random.default_rng(1);rr=[]
for z in range(5):
    book.__globals__['rank']=lambda k,i,d:list(np.random.default_rng([z,i]).permutation(_r('mom',i,d) if 0 else ca.setdefault(('all',i),[int(x) for x in np.argsort(-np.where(np.isfinite(C[i-252:i+1]).all(0)&np.isfinite(V[i-62:i+1]).all(0)&(np.arange(len(T))>1),V[i-62:i+1].mean(0),-1))[:600]])))
    rr+=[r['cagr'] for r in q(1)]
book.__globals__['rank']=_r;print('alt with RANDOM 5 in DANGER: med %.1f [%.1f..%.1f]'%(np.median(rr),min(rr),max(rr)))
# reference blends
p=C[:,iX];f=lambda a,w:((w*(1+.75*(p[-1]/p[a]-1))+1-w)**(252/(n-1-a))-1)*100;print('40+40 XLK +20 cash: %.1f'%np.median([f(261+o,.8) for o in off]))
def mm(r,o):
    e=r['eq'];g=np.flatnonzero(np.isfinite(e));mo=D[g].astype('M8[M]').astype(int);la=np.r_[np.flatnonzero(np.diff(mo)),len(g)-1];return np.diff(np.log(e[g[la]])),np.diff(np.log(p[g[la]]))
R2=[]
for o,a,nw in zip(off,A,N_):
    s=mm(book(1,o,ns=10),o);b_=mm(book(0,o,ns=10,brkonly=True,stop=0),o)
    for w,r in(('alt',a),('now',nw)):
        y,x=mm(r,o)
        for lab,Z in(('XLK+switch',np.c_[np.ones(len(y)),x,s[0]]),('XLK+switch+breakout',np.c_[np.ones(len(y)),x,s[0],b_[0]])):
            co=np.linalg.lstsq(Z,y,rcond=None)[0];R2.append((w,lab,1-np.var(y-Z@co)/np.var(y),co[0]*1200))
for w in('alt','now'):
    for lab in('XLK+switch','XLK+switch+breakout'):print('mix',w,'explained by the books',lab,'R2 %.3f leftover %.1f pts/y'%tuple(np.median([(r[2],r[3]) for r in R2 if r[:2]==(w,lab)],0)))
for nm,*pp in(('mid',.05,.20,-.85,.05),('high',.08,.35,-1.,0.)):
    o_=[];
    for z in range(8):
        for o in off:o_.append([book(a,o,inj=pp,rg=np.random.default_rng([z,o]),**mx) for a in(0,1)])
    c_=np.array([[r['cagr'] for r in w] for w in o_]);s_=np.array([[r['stop'] is not None for r in w] for w in o_]);print(f'deaths {nm}: now {np.median(c_[:,0]):.1f} [5% {np.percentile(c_[:,0],5):.1f}] alt {np.median(c_[:,1]):.1f} [5% {np.percentile(c_[:,1],5):.1f}] alt better {np.mean(c_[:,1]>c_[:,0])*100:.0f}% | below XLK 19.9: {np.mean(c_<19.9,0).round(2)} stopped {s_.mean(0).round(2)}')
