import sys; S='/tmp/claude-0/s/407773499896/scratchpad/'; sys.dont_write_bytecode=True; sys.path.insert(0,S+'res17'); sys.argv=['x',S+'res17/ffall']
import numpy as np, fr
from fr import mk,rf,bigmom,dng,net,D as FD,P
OF=range(0,81,10); TECH=fr.tech.copy()
def tb(s,L=63): k=len(s)//L;q=s[:k*L].reshape(k,L).sum(1);return q.mean()/q.std(ddof=1)*k**.5
def decomp(r,on,s,f):
    """daily log lead over SPY split in round/wait; alpha with a separate beta in each part. pts per calendar year of the whole period, t"""
    o=[];g=np.log1p(r)-np.log1p(s)
    for w in(on,~on):
        x=np.where(w,g,0);b=np.cov((r-f)[w],(s-f)[w])[0,1]/(s-f)[w].var(ddof=1);a=np.where(w,(r-f)-b*(s-f),0);o+=[x.mean()*25200,tb(x),b,a.mean()*25200,tb(a)]
    x=g;return o+[x.mean()*25200,tb(x)]
def show(q): q=np.median(np.array(q),0);return f'ROUNDS lead {q[0]:+.1f} t {q[1]:+.2f}, beta {q[2]:.2f} alpha {q[3]:+.1f} t {q[4]:+.2f} | WAIT lead {q[5]:+.1f} t {q[6]:+.2f}, beta {q[7]:.2f} alpha {q[8]:+.1f} t {q[9]:+.2f} | TOTAL {q[10]:+.1f} t {q[11]:+.2f}'
B={'XLK/tech':TECH,'SPY/market':mk,'half':(TECH+mk)/2,'T-bills':rf}
def mixnet(r,s,f,yr_a,yr_z):
    b=np.cov(r-f,s-f)[0,1]/(s-f).var(ddof=1);m=np.zeros(fr.n);m[yr_a:yr_z]=f+b*(s-f);return b,net(m,0,yr_a,yr_z)[0]
for nm,a,z in P:
    print('==',nm,'tech held, market held',[round(net(x,0,a,z,True)[0],1) for x in(TECH,mk)]);base=None
    for v,t in B.items():
        fr.tech=t;R=[fr.sim(dng,bigmom,a+o,z,want=True) for o in OF];med=lambda **k:np.median([fr.sim(dng,bigmom,a+o,z,**k)[0] for o in OF])
        R0=R[0];r=np.where(R0[3],bigmom[a:z],t[a:z]);lg=np.diff(np.log(R0[2]),prepend=0);base=lg if base is None else base
        b,mx=mixnet(r,mk[a:z],rf[a:z],a,z);ex=r-rf[a:z];lev=''
        print(f'{v:10} {np.median([x[0] for x in R]):.1f}% fall {np.median([x[1] for x in R]):.0f} Sharpe {ex.mean()/ex.std()*252**.5:.2f} stop {med(stop=True):.1f} ({sum(x[1]<=-50 for x in R)}/9 stopped) late {med(lag=1):.1f} t_vs_XLK {tb(lg-base) if v!="XLK/tech" else 0:+.2f} beta {b:.2f} mix {mx:.1f} rounds {len(R0[4])} wait {100-R0[3].mean()*100:.0f}%')
        if v in('XLK/tech','SPY/market'):
            q=[]
            for x,o in zip(R,OF):
                rr=np.where(x[3],bigmom[a+o:z],t[a+o:z]).copy()
                for s_,e_ in x[4]:rr[s_-a-o]-=.001;rr[min(e_,z)-1-a-o]-=.001
                q.append(decomp(rr,x[3],mk[a+o:z],rf[a+o:z]))
            print('    ',show(q),flush=True)
fr.tech=TECH
# ---- ten names
src=open(S+'res17/hi.py').read();src=src[src.index('src='):src.index("offs=range")].replace("assert 'HC *' in src","src=src.replace('t = .25 *','t = TX *');TX=.25")
sys.argv=['x',S+'h3/hist.npz'];G={};exec(src,G)
n,O,C,D,iX,iS=(G[k] for k in('n','O','C','D','iX','iS'));Ox,Cx,Os,Cs=(x.astype(float).copy() for x in(O[:,iX],C[:,iX],O[:,iS],C[:,iS]))
di=np.array([int(str(x).replace('-','')) for x in D]);ix=np.clip(np.searchsorted(FD,di),0,len(FD)-1);f=rf[ix];print('== hist; T-bill days after French end',(di>FD[-1]).sum())
def syn(w,wb=0):
    c=np.ones(n);o=np.ones(n)
    for t in range(1,n):
        ov=sum(k*(oo[t]/cc[t-1]-1) for k,oo,cc in w);cl=sum(k*(cc[t]/cc[t-1]-1) for k,_,cc in w);o[t]=c[t-1]*(1+ov);c[t]=c[t-1]*(1+cl+wb*f[t])
    return o,c
V={'XLK/tech':(Ox,Cx),'SPY/market':(Os,Cs),'half':syn([(.5,Ox,Cx),(.5,Os,Cs)]),'T-bills':syn([],1)}
i0=261;sp=np.r_[0,Cs[1:]/Cs[:-1]-1];tx=lambda p:((1+.75*(p[-1]/p[i0]-1))**(252/(n-i0))-1)*100;print('held taxed XLK SPY',tx(Cx),tx(Cs));base=None
yrs=np.array([int(str(x)[:4]) for x in D])
def taxed(x,y):
    v=b=1.;cf=0
    for q in np.unique(y):v*=np.prod(1+x[y==q]);g=v-b-cf;cf=max(-g,0);v-=.25*max(g,0);b=v
    return (v**(252/len(x))-1)*100
for v,(o,c) in V.items():
    O[:,iX]=o;C[:,iX]=c;G['TX']=.25;G['HC']=0
    R=[G['sim']('mom',10,90,k,'danger') for k in range(0,90,10)];L=[G['sim']('mom',10,90,k,'danger',lag=1) for k in range(0,90,10)];e=R[0][3][262:n-1];lg=np.diff(np.log(e));base=lg if base is None else base
    G['TX']=0;Q=[];
    for k in range(0,90,10):
        x=G['sim']('mom',10,90,k,'danger');e=x[3];a=262+k;z=n-2;r=e[a:z]/e[a-1:z-1]-1;on=np.zeros(n,bool)
        for s,t,*_ in x[4]:on[np.searchsorted(D,s):np.searchsorted(D,t)+1]=1
        Q.append(decomp(r,on[a:z],sp[a:z],f[a:z]))
        if k==0:b=np.cov(r-f[a:z],sp[a:z]-f[a:z])[0,1]/(sp-f)[a:z].var(ddof=1);mx=taxed(f[a:z]+b*(sp-f)[a:z],yrs[a:z]);ex=r-f[a:z];sh=ex.mean()/ex.std()*252**.5;wt=1-on[a:z].mean();LG=x[4]
    dl=lg-base;ok=~np.isnan(dl)
    print(f'{v:10} {np.median([x[0] for x in R]):.1f}% fall {np.median([x[1] for x in R]):.0f} Sharpe {sh:.2f} stop {np.median([G["st"](x) for x in R]):.1f} ({sum(x[1]<=-50 for x in R)}/9) late {np.median([x[0] for x in L]):.1f} t_vs_XLK {tb(dl[ok]) if v!="XLK/tech" else 0:+.2f} beta {b:.2f} mix {mx:.1f} rounds {len(LG)} wait {wt*100:.0f}%')
    if v in('XLK/tech','SPY/market'):print('    ',show(Q),flush=True)
# per-round reading
def t1(x):x=np.array(x);return f'{x.mean()*100:+.1f} sd {x.std(ddof=1)*100:.0f} t {x.mean()/x.std(ddof=1)*len(x)**.5:.2f} n {len(x)}'
rs=[];rb=[];rx=[]
for s,t,x,_,full in LG:
    if not full:continue
    a,z=np.searchsorted(D,s),np.searchsorted(D,t);P_=G['picks']('mom',a-1,10,None);q=G['carry'](C[a:z,P_]/O[a,P_]).mean(1);d=q[1:]/q[:-1]-1-f[a+1:z];m=sp[a+1:z]-f[a+1:z];b=np.cov(d,m)[0,1]/m.var(ddof=1)
    S_=Os[z]/Os[a];rs.append(np.log(1+x)-np.log(S_));rx.append(np.log(1+x)-np.log(Ox[z]/Ox[a]));rb.append(np.log(1+x)-np.log(1+b*(S_-1)+(1-b)*f[a:z].sum()))
print('PER ROUND vs SPY',t1(rs),'| SPY same beta',t1(rb),'| XLK',t1(rx))
