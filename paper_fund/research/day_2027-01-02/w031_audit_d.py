import numpy as np,re,warnings;warnings.filterwarnings('ignore')
B='/tmp/claude-0/s/407773499896/scratchpad/'
def sim(S,X,K,dS=.0165,dX=.0092,stop=.5,c=.0005):
    """own switch engine. S,X,K daily total returns, H x N. first 251 rows of danger use path so far. returns final, stopped, mdd, time in stocks, in-stock share of stop"""
    H,N=S.shape;p=np.cumprod(1+S-dS/252,0);p=np.vstack([np.ones(N),p])
    D=np.empty((H,N),bool)
    for t in range(H): q=p[t+1]/p[max(0,t-250):t+2].max(0)-1;D[t]=(q<=-.07)&(q>-.15)
    v=np.ones(N);b=np.ones(N);g=np.zeros(N);L=np.zeros(N,int);pk=np.ones(N);dead=np.zeros(N,bool);m=np.zeros(N);ins=0;dst=0
    for t in range(H):
        k=L>0;v=v*(1+np.where(dead,0,np.where(k,K[t],X[t])));dv=np.where(dead|k,0,.25*v*dX/252);v-=dv
        ins+=k.mean();L=np.maximum(L-1,0);idle=(L==0)&~dead;go=idle&D[t];tr=(k&(L==0)|go)&~dead
        n=np.where(tr,v*(1-2*c),v);g+=np.where(tr,n-b,0);b=np.where(tr,n,b);v=n;L=np.where(go,90,L)
        if t%252==251:
            tx=.25*np.maximum(g,0);b*=1-tx/v;v-=tx;g=np.minimum(g,0)
        pk=np.maximum(pk,v);m=np.minimum(m,v/pk-1);h=~dead&(v<=stop*pk);dst+=(h&k).sum();g+=np.where(h,v-b,0);b=np.where(h,v,b);dead|=h;L[h]=0
    f=v-.25*np.maximum(g+v-b,0);return f,dead,m,ins/H,dst/max(1,dead.sum())
def rep(nm,r,S=None):
    f,d,m,i,ds=r;print(f'{nm:58} stopped {d.mean()*100:5.1f}% | MDD med {np.median(m)*100:4.0f} worst {m.min()*100:4.0f} | mean {f.mean():.2f} med {np.median(f):.2f} | in stocks {i:.2f} | stops while in stocks {ds*100:.0f}%',flush=True)
