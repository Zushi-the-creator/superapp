import numpy as np,warnings;warnings.filterwarnings('ignore')
FF='/tmp/claude-0/s/407773499896/scratchpad/r2/ff/'
def load(n):
    L=open(FF+f'{n}_Industry_Portfolios_Daily.csv').read().split('\n')[9:];nm=[x.strip() for x in L[0].split(',')[1:]];r=[]
    for l in L[1:]:
        p=l.split(',')
        if not p[0].strip().isdigit():break
        r.append([float(x) for x in p])
    a=np.array(r);x=a[:,1:];x[x<=-99]=np.nan;return a[:,0].astype(int),x/100,nm
d,X49,_=load(49);d2,X12,n12=load(12);assert (d==d2).all()
M=np.array([[float(x) for x in l.split(',')] for l in open(FF+'F-F_Research_Data_Factors_daily.csv') if l[:8].isdigit()]);assert (M[:,0]==d).all()
mk=(M[:,1]+M[:,4])/100;rf=M[:,4]/100
ym=d//10000*12+d//100%100-1;y0=1926;nY=101
late=np.r_[ym[0],ym[:-1]]   # a day belongs to the month of the day before: in and out one session late
def comp(x,lab):
    x=x.reshape(len(d),-1);o=np.full((nY*12,x.shape[1]),np.nan)
    for m in np.unique(lab):
        o[m-y0*12]=np.prod(1+x[lab==m],0)-1
    return o
mkt=comp(mk,ym)[:,0];RF=comp(rf,ym)[:,0];tech=comp(X12[:,n12.index('BusEq')],ym)[:,0]
D={49:(comp(X49,ym),comp(X49,late)),12:(comp(X12,ym),comp(X12,late))}
idx=np.arange(10*12,100*12+10);yr=idx//12+y0   # 1936-01..2026-10
PE={'1936-79':yr<1980,'1980-26':yr>=1980,'2004-26':yr>=2004}
def table(R,last,kind):   # score[y][calendar month] per industry
    E=(R-np.nanmean(R,1,keepdims=True)).reshape(nY,12,-1);out=np.full(E.shape,np.nan)
    for y in range(6,nY):
        h=E[max(0,y-last):y-1];n=np.isfinite(h).sum(0);s=np.nansum(h,0);same=np.where(n>=5,s/n,np.nan)
        ot=(s.sum(0)-s)/(n.sum(0)-n);out[y]=same if kind=='same' else np.where(n>=5,ot if kind=='other' else same-ot,np.nan)
    return out
def picks(R,T,k,cm=None):
    P=[]
    for i in idx:
        s=T[i//12,i%12 if cm is None else cm[i]];s=np.where(np.isfinite(R[i])&np.isfinite(R[i-1]),s,np.nan);P.append(np.argsort(-np.nan_to_num(s,nan=-9))[:k])
    return P
def book(R,P):
    w0=np.zeros(R.shape[1]);g=[];c=[]
    for i,p in zip(idx,P):
        w=np.zeros(len(w0));w[p]=1/len(p);c.append(5e-4*abs(w-w0).sum());r=np.nan_to_num(R[i]);a=w@r;g.append(a);w0=w*(1+r)/(1+a)
    return np.array(g),np.array(c)
t=lambda x:x.mean()/x.std(ddof=1)*len(x)**.5
def tax(r,y,each=True):
    v=1.;cf=0.
    for Y in np.unique(y):
        s=v;v*=np.prod(1+r[y==Y])
        if each:g=v-s+cf;v-=.25*max(g,0);cf=min(g,0)
    if not each:v-=.25*(v-1)
    return (v**(12/len(y))-1)*100
def al(x,m):
    Z=np.c_[np.ones(len(m)),m];b=np.linalg.lstsq(Z,x,rcond=None)[0];e=x-Z@b;V=np.linalg.inv(Z.T@Z)*(e@e)/(len(m)-2);return b[0]*1200,b[0]/V[0,0]**.5,b[1]
mk_,rf_,te=mkt[idx],RF[idx],tech[idx]
def ew(R):
    return book(R,[np.where(np.isfinite(R[i])&np.isfinite(R[i-1]))[0] for i in idx])
def run(n,last,k,kind):
    R,L=D[n];T=table(R,last,kind);P=picks(R,T,k);g,c=book(R,P);gl,cl=book(L,P);return dict(R=R,T=T,g=g,net=g-c,c=c,late=gl-cl,k=k)
EW={n:(lambda a,b:(a[0]-a[1],b[0]-b[1],a[0]))(ew(D[n][0]),ew(D[n][1])) for n in (49,12)}
def show(nm,b,n):
    for q,k in PE.items():
        x=(b['net']-EW[n][0])[k];a=al((b['net']-rf_)[k],(mk_-rf_)[k]);l=(b['late']-EW[n][1])[k];gg=(b['g']-EW[n][2])[k]
        print(f"{nm} {q} vs EW gross {gg.mean()*1200:+.2f} t {t(gg):+.2f} net {x.mean()*1200:+.2f} t {t(x):+.2f} late {l.mean()*1200:+.2f} t {t(l):+.2f} sd {x.std()*12**.5*100:.1f} yrs3.2 {(3.2/(t(x)/(len(x)/12)**.5))**2 if x.mean()>0 else float('inf'):.0f} | alpha {a[0]:+.2f} t {a[1]:+.2f} beta {a[2]:.2f} | aftertax {tax(b['net'][k],yr[k]):.1f} EW {tax(EW[n][0][k],yr[k]):.1f} mkt {tax(mk_[k],yr[k],False):.1f} tech {tax(te[k],yr[k],False):.1f} | cost {b['c'][k].mean()*1200:.2f}")
V={'A':(10,5,'same'),'B':(10,10,'same'),'C':(20,5,'same'),'D':(20,10,'same'),'E':(20,10,'diff'),'O':(20,10,'other')};B={v:run(49,*a) for v,a in V.items()}
for v in B:show(v,B[v],49)
s=PE['1936-79'];ch=max('ABCDE',key=lambda v:t((B[v]['net']-EW[49][0])[s]));b=B[ch];print('CHOSEN',ch)
for q,k in PE.items():x=(b['net']-B['O']['net'])[k];print(' vs O',q,f'{x.mean()*1200:+.2f} t {t(x):+.2f}')
# lookup: gross return if calendar month c had been looked up
G=np.array([[np.nanmean(b['R'][i][np.argsort(-np.nan_to_num(np.where(np.isfinite(b['R'][i])&np.isfinite(b['R'][i-1]),b['T'][i//12,c],np.nan),nan=-9))[:b['k']]]) for c in range(12)] for i in idx]);assert np.allclose(G[np.arange(len(idx)),idx%12],b['g'])
rng=np.random.default_rng(52);sh=[]
for _ in range(500):
    c=np.zeros(len(idx),int)
    for y in np.unique(yr):
        while True:
            p=rng.permutation(12)
            if (p!=np.arange(12)).all():break
        c[yr==y]=p[idx[yr==y]%12]
    sh.append(G[np.arange(len(idx)),c])
sh=np.array(sh)
for q,k in PE.items():m=sh[:,k].mean(1);print(' beats shuffles',q,(b['g'][k].mean()>m).mean(),f"shuffle mean vs EW {(m.mean()-EW[49][2][k].mean())*1200:+.2f}")
last,k_,kd=V[ch];show('12ind',run(12,last,3,kd),12)
