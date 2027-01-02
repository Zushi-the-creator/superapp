import numpy as np,re,sys,time
B='/tmp/claude-0/s/407773499896/scratchpad/'
def load(f):
    o=[]
    for l in open(B+'r2/ff/'+f,encoding='latin1'):
        p=l.split(',')
        if re.fullmatch(r'\s*\d{8}\s*',p[0]):
            if o and int(p[0])<=o[-1][0]:break
            o.append([int(p[0])]+[float(z) for z in p[1:]])
    return np.array(o)
def mon(f,c,lo):
    o={}
    for l in open(B+'res6/data/'+f):
        p=l.split(',')
        if re.match(r'^\d{6}$',p[0].strip()) and p[0] not in o and int(p[0])>=lo:o[p[0]]=float(p[c])
    return o
def data():
    M,I,F=load('10_Portfolios_Prior_12_2_Daily.csv'),load('12_Industry_Portfolios_Daily.csv'),load('F-F_Research_Data_Factors_daily.csv')
    d=np.intersect1d(np.intersect1d(M[:,0],I[:,0]),F[:,0]);q=lambda A:A[np.isin(A[:,0],d)]
    M,I,F=q(M),q(I),q(F);S=(F[:,1]+F[:,4])/100;X=I[:,6]/100;K=M[:,10]/100;rf=F[:,4]/100
    assert ((K>-.9)&(X>-.9)).all()
    Z=np.load(B+'bt11/k.npz');kk=Z['KK'];g=Z['g'];dt=np.load(B+'h3/hist.npz')['dates'][1:];dd=np.array([int(str(z).replace('-','')) for z in dt])
    _,i1,i2=np.intersect1d(d,dd,return_indices=True);y=kk[i2,0];a=K[i1];u=~np.isnan(y);Q=np.c_[np.ones(u.sum()),a[u]];co=np.linalg.lstsq(Q,y[u],rcond=None)[0];e=y[u]-Q@co
    rb=np.full(len(dd),np.nan);rb[i2]=rf[i1]
    print('French',d[0],d[-1],len(d),'basket beta to decile %.2f leftover vol %.2f'%(co[1],e.std()*252**.5),'bill dates missing in B',int(np.isnan(rb[g]).sum()),end=' | ')
    rb=np.where(np.isnan(rb),np.nanmean(rb),rb)
    a_,b_=mon('12_Industry_Portfolios.csv',6,192701),mon('12_Industry_Portfolios_Wout_Div.csv',6,192701);dX=np.mean([a_[k]-b_[k] for k in a_])*.12
    al=[mon(f,c,192701) for f in('12_Industry_Portfolios.csv','12_Industry_Portfolios_Wout_Div.csv') for c in range(1,13)];dS=np.mean([al[c][k]-al[c+12][k] for c in range(12) for k in a_])*.12
    print('yields A: market %.3f XLK-like %.3f'%(dS,dX),'bill A %.3f B %.3f market mean A %.3f'%(rf.mean()*252,rb[g].mean()*252,S.mean()*252))
    return dict(A=(S,X,K*co[1],rf,e-e.mean(),dS,dX),B=(Z['rs'][g],Z['rx'][g],kk[g],rb[g],None,.0165,.0092))
def paths(D,w,bl,edge,N,H,G):
    S,X,K,rf,e,dS,dX=D[w];L=len(S);m=S.mean() if w=='A' else .10/252;mx=m+(.0136/252 if edge else 0);mk=mx+(.0082/.43/252 if edge else 0)
    nb=-(-H//bl);ix=(G.integers(0,L,(nb,N)).repeat(bl,0)[:H]+np.tile(np.arange(bl),nb)[:H,None])%L
    if w=='A':
        n2=-(-H//21);j=(G.integers(0,len(e),(n2,N)).repeat(21,0)[:H]+np.tile(np.arange(21),n2)[:H,None])%len(e);k=K[ix]-K.mean()+e[j]
    else:k=(K-K.mean(0))[ix,G.integers(0,9,(nb,N)).repeat(bl,0)[:H]]
    return S[ix]-S.mean()+m,X[ix]-X.mean()+mx,np.maximum(k+mk,-.95),rf[ix],dS,dX
def rmax(p):
    a=p.copy()
    def sh(a,k):
        z=a.copy();z[k:]=np.maximum(a[k:],a[:-k]);return z
    for k in(1,2,4,8,16,32,64,124):a=sh(a,k)
    return a
def danger(S,dS):
    H,N=S.shape;p=np.vstack([np.ones(N),np.cumprod(1+S-dS/252,0)]);mx=rmax(p)
    q=p/mx-1;return ((q<=-.07)&(q>-.15))[1:],p
def sim(S,X,K,F,dS,dX,DG,stop,after,c=.0005,track=False):
    """after: 0 cash, 1 bills, 2 SPY, 3 XLK. L>0 in stocks."""
    H,N=S.shape;v=np.ones(N);b=v.copy();g=np.zeros(N);L=np.zeros(N,int);pk=v.copy();dead=np.zeros(N,bool);m=np.zeros(N);rd=np.zeros(N,int);hit={s:np.full(N,-1) for s in(.5,.4)}
    A,y=[(None,0),(F,None),(S,dS/252),(X,dX/252)][after]
    for t in range(H):
        k=L>0;r=np.where(k,K[t],X[t]);dv=np.where(k,0,dX/252)
        if A is None:r=np.where(dead,0,r);dv=np.where(dead,0,dv)
        else:r=np.where(dead,A[t],r);dv=np.where(dead,F[t] if y is None else y,dv)
        v=v*(1+r);dv=v*dv;v-=.25*dv;b=b+.75*dv
        L=np.maximum(L-1,0);end=k&(L==0);rd+=end;go=(L==0)&~dead&DG[t];tr=end|go
        n=np.where(tr,v*(1-2*c),v);g+=np.where(tr,n-b,0);b=np.where(tr,n,b);v=n;L=np.where(go,90,L)
        if t%252==251:tx=.25*np.maximum(g,0);b*=1-tx/v;v=v-tx;g=np.minimum(g,0)
        pk=np.maximum(pk,v);q=v/pk;m=np.minimum(m,q-1)
        if track:
            for s in hit:hit[s]=np.where((hit[s]<0)&(q<=s),rd,hit[s])
        if stop:
            h=~dead&(q<=stop);n=np.where(h,v*(1-c*(1 if after<2 else 2)),v);g+=np.where(h,n-b,0);b=np.where(h,n,b);v=n;dead|=h;L[h]=0
    return v-.25*np.maximum(g+v-b,0),dead,m,rd,hit
def hold(S,dS):
    v=np.ones(S.shape[1]);b=v.copy()
    for r in S:v=v*(1+r);dv=v*dS/252;v=v-.25*dv;b=b+.75*dv
    return v-.25*np.maximum(v-b,0)
