# own data loader + own engine; own paths (not theirs)
from d import *
def load(f,c):
    o={}
    for l in open(B+'r2/ff/'+f,encoding='latin1'):
        p=l.split(',')
        if re.fullmatch(r'\s*\d{8}\s*',p[0]):
            k=int(p[0])
            if k in o:break
            o[k]=[float(p[j])/100 for j in c]
    return o
m_=load('10_Portfolios_Prior_12_2_Daily.csv',[10]);i_=load('12_Industry_Portfolios_Daily.csv',[6]);f_=load('F-F_Research_Data_Factors_daily.csv',[1,4])
dd=sorted(set(m_)&set(i_)&set(f_));S=np.array([sum(f_[k]) for k in dd]);RF=np.array([f_[k][1] for k in dd]);X=np.array([i_[k][0] for k in dd]);K=np.array([m_[k][0] for k in dd]);DD=np.array(dd)
Z=np.load('k.npz');kk=Z['KK'][:,0];dt=np.load(B+'h3/hist.npz')['dates'][1:];di=np.array([int(str(z).replace('-','')) for z in dt]);_,a,b=np.intersect1d(DD,di,return_indices=True)
y=kk[b];g=~np.isnan(y);be=np.cov(K[a][g],y[g])[0,1]/K[a][g].var(ddof=1);e=y[g]-be*K[a][g];e-=e.mean()
dS,dX=.0375,.03   # placeholder replaced below
def engine(S,X,K,dS,dX,after,delay=1,c=.0005,stop=.5,A=None,F=None):
    """after 'cash','spy' ; A: alternative asset. stop seen at close t, sold/bought `delay` sessions later (still exposed meanwhile). per-lot tax, yearly settle"""
    H,N=S.shape;w=np.cumprod(1+S-dS/252,0);w=np.vstack([np.ones(N),w]);D=np.zeros((H,N),bool)
    for t in range(H): q=w[t+1]/w[max(0,t-250):t+2].max(0);D[t]=(q<=.93)&(q>.85)
    v=np.ones(N);b=v.copy();g=np.zeros(N);left=np.zeros(N,int);pk=v.copy();st=np.zeros(N,int)  # st 0 alive,1 waiting,2 done
    wt=np.zeros(N,int);m=np.zeros(N);at=np.full(N,-1);A=S if A is None else A;vs=np.zeros(N)
    for t in range(H):
        ins=left>0;done=st==2
        r=np.where(done,A[t] if after=='spy' else 0,np.where(ins,K[t],X[t]));v=v*(1+r)
        y=np.where(done,dS if after=='spy' else 0,np.where(ins,0,dX))/252;v,b=v*(1-.25*y),b+.75*v*y
        left=np.where(ins,left-1,0)
        # execute pending stop
        ex=(st==1)&(wt<=0);wt-=1;n=v*(1-c*(2 if after=='spy' else 1));g=np.where(ex,g+n-b,g);b=np.where(ex,n,b);v=np.where(ex,n,v);st=np.where(ex,2,st);left=np.where(ex,0,left)
        al=st==0;roll=al&((ins&(left==0))|((left==0)&D[t]));n=v*(1-2*c);g=np.where(roll,g+n-b,g);b=np.where(roll,n,b);v=np.where(roll,n,v);left=np.where(al&(left==0)&D[t],90,left)
        if t%252==251: x=.25*np.maximum(g,0);b=b*(1-x/v);v=v-x;g=np.minimum(g,0)
        pk=np.maximum(pk,v);m=np.minimum(m,v/pk-1);hit=(st==0)&(v<=stop*pk)
        st=np.where(hit,1,st);wt=np.where(hit,delay-1,wt);at=np.where(hit,t,at);vs=np.where(hit,v,vs)
        if delay==0:
            n=v*(1-c*(2 if after=='spy' else 1));g=np.where(hit,g+n-b,g);b=np.where(hit,n,b);v=np.where(hit,n,v);st=np.where(hit,2,st);left=np.where(hit,0,left)
    return v-.25*np.maximum(g+v-b,0),m,at,vs
def hold(S,dS):
    v=np.ones(S.shape[1]);b=v.copy()
    for r in S:v=v*(1+r);y=v*dS/252;v=v-.25*y;b=b+.75*y
    return v-.25*np.maximum(v-b,0)
import io,contextlib
from m import data
with contextlib.redirect_stdout(io.StringIO()):_d=data()
dS,dX=_d['A'][5:7]
if __name__=='__main__':
    H=2520;N=1500;L=len(S);G=np.random.default_rng(77);print(DD[0],DD[-1],'beta %.2f'%be,'yields',round(dS,4),round(dX,4),'mkt %.3f bills %.3f'%(S.mean()*252,RF.mean()*252))
    def P(bl,edge,mk=None):
        nb=-(-H//bl);ix=(G.integers(0,L,(nb,N)).repeat(bl,0)[:H]+np.tile(np.arange(bl),nb)[:H,None])%L;j=(G.integers(0,len(e),(120,N)).repeat(21,0)+np.tile(np.arange(21),120)[:,None])%len(e)
        mu=S.mean() if mk is None else mk
        return S[ix]-S.mean()+mu,X[ix]-X.mean()+mu+edge*.0136/252,np.maximum(be*(K[ix]-K.mean())+e[j]+mu+edge*(.0136+.0082/.43)/252,-.95),RF[ix]
    def sh(nm,p,delay=1):
        c,mc,at,vs=engine(*p[:3],dS,dX,'cash',delay);s,ms,_,_=engine(*p[:3],dS,dX,'spy',delay);h=hold(p[0],dS);z=at>=0;d=(s-c)*100
        q=s[z]/c[z]
        print(f'{nm:42} stop {z.mean()*100:3.0f}% | cash mean/med/p5 {c.mean()*100:.0f}/{np.median(c)*100:.0f}/{np.percentile(c,5)*100:.0f} | SPY {s.mean()*100:.0f}/{np.median(s)*100:.0f}/{np.percentile(s,5)*100:.0f} | dmean {d.mean():+.1f} se {d.std()/N**.5:.1f} | SPY worse in {np.mean(s<c-1e-9)*100:.0f}% | held {h.mean()*100:.0f}/{np.median(h)*100:.0f}, below held {np.mean(c<h)*100:.0f}->{np.mean(s<h)*100:.0f}% | fall med {np.median(mc)*100:.0f}->{np.median(ms)*100:.0f} worst {mc.min()*100:.0f}->{ms.min()*100:.0f}; share over 60%: {np.mean(ms<-.6)*100:.0f}, 75%: {np.mean(ms<-.75)*100:.0f}',flush=True)
    for bl in(126,756):
        for ed in(0,1):sh(f'block {bl} edge {ed}',P(bl,ed))
    p=P(126,0);sh('same paths, fill same close',p,0);sh('same paths, fill next close',p,1)
    sh('market mean = bills (no premium)',P(126,0,RF.mean()));sh('market mean = 0',P(126,0,0.))
    sh('market mean = 2%/y',P(126,0,.02/252))
    st=np.arange(0,L-H,126);N=len(st)*6;s6=st.repeat(6);ix=s6[None]+np.arange(H)[:,None];j=(G.integers(0,len(e),(120,N)).repeat(21,0)+np.tile(np.arange(21),120)[:,None])%len(e)
    sh('REAL ORDER 1927-2026',(S[ix],X[ix],np.maximum(be*K[ix]-(be-1)*K.mean()+e[j],-.95),RF[ix]))
    c,*_=engine(S[ix],X[ix],np.maximum(be*K[ix]-(be-1)*K.mean()+e[j],-.95),dS,dX,'cash');s,*_=engine(S[ix],X[ix],np.maximum(be*K[ix]-(be-1)*K.mean()+e[j],-.95),dS,dX,'spy');yy=DD[s6]//10000
    print({f'{u}-{w}':round(float((s-c)[(yy>=u)&(yy<=w)].mean()*100),1) for u,w in((1927,1931),(1932,1945),(1946,1962),(1963,1974),(1975,1990),(1991,2001),(2002,2016))})
