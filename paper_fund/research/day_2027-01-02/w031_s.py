import sys,io,contextlib,re,numpy as np,warnings; warnings.filterwarnings('ignore')
B='/tmp/claude-0/s/407773499896/scratchpad/'; sys.argv=['x',B+'h3/hist.npz']
exec(open('/home/user/superapp/paper_fund/research/books_bt.py').read().split('def stat(r)')[0])
r=sim('mom',10,90,0,'danger'); act=[];days=0; cx=C[:,iX].astype(float)
def bask(i,h=90):
    e=min(i+h,n-2); P=picks('mom',i,10,None); q=carry(C[i+1:e+1,P]/O[i+1,P]).mean(1); q=np.r_[1,q]; x=np.r_[O[i+1,iX],cx[i+1:e+1]]; return q[1:]/q[:-1]-1, x[1:]/x[:-1]-1, e
for a,b,*_ in r[4]:
    i=np.searchsorted(D,a)-1; y,x,e=bask(i); act.append((y-x).sum()-.002); days+=len(y)
act=np.array(act); r_=r; yrs=(n-261)/252; q=days/252/yrs; raw=act.sum()/yrs; sw=raw-.05*q; sesw=act.std(ddof=1)*np.sqrt(len(act))/yrs
print(f'switch: rounds {len(act)}, share in stocks {q:.2f}, active {raw*100:.1f} pts/yr, after deduction {sw*100:.1f}, se {sesw*100:.1f}')
# residual series
sy=C[:,iS].astype(float); RY=[];RX=[];RS=[]
for off in range(0,90,10):
    i=260+off
    while i<n-3: y,x,e=bask(i); RY.append(y[1:]);RX.append(x[1:]);RS.append((sy[i+2:e+1]/sy[i+1:e]-1)); i=e
Y,X_,S_=map(np.concatenate,(RY,RX,RS)); A=np.c_[np.ones(len(Y)),S_,X_]; co=np.linalg.lstsq(A,Y,rcond=None)[0]; res=Y-A@co; res-=res.mean(); print('basket betas SPY,XLK',co[1:].round(2),'resid vol %.0f%%'%(res.std()*1587))
ld=lambda f:dict((l.split(',')[0],float(l.split(',')[1])) for l in open(B+f'bench/{f}.csv')); s,x=ld('SPY'),ld('XLK'); ds=[d for d in sorted(x) if d in s]; s=np.array([s[d] for d in ds]); x=np.array([x[d] for d in ds]); rs=s[1:]/s[:-1]-1; rx=x[1:]/x[:-1]-1
mth=np.array([int(d[:4])*12+int(d[5:7]) for d in ds[1:]]); m_=np.array([(rx-rs)[mth==k].sum() for k in np.unique(mth)]); xe=m_.mean()*12; sex=m_.std(ddof=1)*12/np.sqrt(len(m_)); 
beta=np.cov(rs,rx)[0,1]/rs.var(ddof=1)
rf=[float(l.split(',')[4]) for l in open(B+'res6/data/F-F_Research_Data_Factors.csv') if re.match(r'^(1999|20\d\d)\d\d,',l)]; rf=np.mean(rf)*12/100; erp=rs.mean()*252-rf
sr=Z['SPYRAW']; dyS=(np.log(sy[-1]/sy[0])-np.log(sr[-1]/sr[0]))/((n-1)/252)
def fr(f):
    o={}
    for l in open(B+'res6/data/'+f):
        p=l.split(',')
        if re.match(r'^20\d{4}$',p[0]) and p[0] not in o and p[0]>='201501': o[p[0]]=float(p[6])
    return o
a_,b_=fr('12_Industry_Portfolios.csv'),fr('12_Industry_Portfolios_Wout_Div.csv'); dyX=np.mean([a_[k]-b_[k] for k in a_])*12/100
print(f'XLK-SPY arithmetic {xe*100:.1f} pts/yr se {sex*100:.1f}, beta {beta:.2f}, SPY mean {rs.mean()*25200:.1f}, rf {rf*100:.1f}, premium {erp*100:.1f}; dividend yields SPY {dyS*100:.2f} XLK {dyX*100:.2f}')
def post(m,se,m0,sd): w=sd**2/(sd**2+se**2); return m0+w*(m-m0),sd*np.sqrt(1-w),w
# real windows
f=lambda p,dy,a,z:1+.75*(p[z]/p[a]*np.exp(-.25*dy*(z-a)/252)-1); W=[(f(s,dyS,a,a+2520),f(x,dyX,a,a+2520)) for a in range(0,len(s)-2520,21)]; W=np.array(W); print('real 10y windows',len(W),'XLK below SPY %.0f%%'%(100*np.mean(W[:,1]<W[:,0])),'XLK>10%% below SPY %.0f%%'%(100*np.mean(W[:,1]<.9*W[:,0])),'mean SPY,XLK',W.mean(0).round(2))
N=4000;H=2520; g=np.random.default_rng(11); L=len(rs); ix=((g.integers(0,L,(H//126,N)).repeat(126,0)+np.tile(np.arange(126),H//126)[:,None])%L); ir_=((g.integers(0,len(res),(H//21,N)).repeat(21,0)+np.tile(np.arange(21),H//21)[:,None])%len(res))
Rs=rs[ix]; X0=rx[ix]-rx.mean()+rs.mean(); EPS=co[1]*(Rs-rs.mean())+co[2]*(X0-rs.mean())+res[ir_]; z1,z2=g.standard_normal((2,N))
price=np.cumprod(1+Rs-dyS/252,0); dang=np.zeros((H,N),bool); pk=np.r_[np.ones((1,N)),price]
from collections import deque
for t in range(H): w=pk[max(0,t-250):t+2].max(0); d=price[t]/w-1; dang[t]=(d<=-.07)&(d>-.15)
def hold(R,dy):
    v=np.ones(N);b=np.ones(N)
    for t in range(H): v=v*(1+R[t]); nd=.0+v*dy/252; v-=.25*nd; b+=.75*nd
    return v-.25*(v-b)   # final loss gives no refund of value below: allowed to net elsewhere
def switch(Rx,ed,stop=.5,res0=1.):
    v=np.full(N,1.);b=v.copy();gy=np.zeros(N);left=np.zeros(N,int);peak=v.copy();dead=np.zeros(N,bool);ins=0
    for t in range(H):
        st=left>0; r=np.where(st,rs.mean()+(Rx[t]*0)+EPS[t]*res0+ed,Rx[t]); r=np.where(dead,0,r); v=v*(1+np.maximum(r,-.95)); nd=np.where(dead,0,v*dyX/252); v-=.25*nd;b+=.75*nd; ins+=st.mean()
        left=np.where(st,left-1,0); end=st&(left==0); go=(left==0)&dang[t]&~dead&(t<H-1)
        x_=end|go; gy+=np.where(x_,v*.999-b,0); v=np.where(x_,v*.999,v); b=np.where(x_,v,b); left=np.where(go,90,left)
        if (t+1)%252==0: tx=.25*np.maximum(gy,0); k=1-tx/v; v*=k; b*=k; gy=np.minimum(gy,0)
        peak=np.maximum(peak,v); k=~dead&(v<=stop*peak); gy+=np.where(k,v-b,0); b=np.where(k,v,b); dead|=k; left=np.where(dead,0,left)
    gy+=v-b; return v-.25*np.maximum(gy,0),dead.mean(),ins/H
VS=hold(Rs,dyS); VS=np.where(VS<0,0,VS)
SP={'SPY100':(1,0,0),'SPY50 XLK50':(.5,.5,0),'XLK100':(0,1,0),'45/45/SW10':(.45,.45,.1),'50/25/SW25':(.5,.25,.25),'SW100':(0,0,1)}
mid=post(sw,sesw,0,.024)
SC=[(k,post(xe,sex,0,sd),post(sw,sesw,0,sd)) for k,sd in (('sceptical',.012),('middle',.024),('optimistic',.048))]+[('mid, XLK edge 0',(0,0,0),mid),('mid, beta paid',post(xe,sex,(beta-1)*erp,.024),mid),('mid, XLK history',(xe,0,1),mid)]
for nm,px,ps in SC:
    e=px[0]+px[1]*z1; d=ps[0]+ps[1]*z2; Rx=X0+e/252; VX=hold(Rx,dyX); VW,dead,ins=switch(Rx,(e+d/q)/252)
    print(f'\n{nm}: XLK edge {px[0]*100:+.2f}+-{px[1]*100:.1f} (weight on data {px[2]:.2f}), switch edge {ps[0]*100:+.2f}+-{ps[1]*100:.1f} ({ps[2]:.2f}); switch stopped {dead*100:.0f}%, in stocks {ins:.2f}'); ok=[]
    for k,w in SP.items():
        V=w[0]*VS+w[1]*VX+w[2]*VW; R=V/VS; p=np.mean(R<.9); ok.append((V.mean(),k) if p<=.10 else (0,k))
        print(f'  {k:12} mean {V.mean()*100:5.0f}k median {np.median(V)*100:5.0f}k p5 {np.percentile(V,5)*100:4.0f}k | below SPY {np.mean(R<.99999)*100:3.0f}% | >10% below {p*100:3.0f}% | p5 ratio to SPY {np.percentile(R,5):.2f}')
    u=VX/VS; q10=np.percentile(u,10); print('  within limit ->',max(ok)[1],'| largest XLK share inside the limit %.0f%%'%min(100,10/(1-q10) if q10<.9 else 100),'| mean at that share %.0fk'%(100*(VS.mean()+min(1,.1/(1-q10))*(VX.mean()-VS.mean()))))
    if nm=='middle':
        print('  CHECK switch without stop: mean %.0fk median %.0fk'%tuple(100*np.array([(a:=switch(Rx,(e+d/q)/252,0)[0]).mean(),np.median(a)])),'| time in stocks %.2f'%switch(Rx,(e+d/q)/252,0)[2]); dd=[]; v=np.cumprod(1+Rx,0); pk2=np.maximum.accumulate(v,0); print('  CHECK paths where XLK itself falls 50%%: %.0f%%, SPY %.0f%%'%(100*np.mean((v/pk2).min(0)<=.5),100*np.mean(((c_:=np.cumprod(1+Rs,0))/np.maximum.accumulate(c_,0)).min(0)<=.5)),'| stock leg switched off (XLK only, same stop): stopped %.0f%%'%(100*switch(Rx,0,.5,0.)[1].mean()))
        r1=np.diff(np.log(v),axis=0); print('  CHECK vol XLK %.0f%% basket %.0f%%; 90d active sd sim %.2f, real rounds %.2f'%(r1.std()*1587,EPS.std()*1587,(EPS-X0)[:90].sum(0).std(),act.std(ddof=1)),'| peak falls of the real switch',round(r_[1]) )
