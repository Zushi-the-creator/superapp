import numpy as np,csv,re,sys,time,warnings;warnings.filterwarnings('ignore')
from statistics import NormalDist
def rankdata(x):
    o=np.argsort(x,kind='stable');y=x[o];st=np.flatnonzero(np.r_[True,y[1:]!=y[:-1]]);en=np.r_[st[1:],len(x)];r=np.empty(len(x));r[o]=np.repeat((st+en+1)/2,en-st);return r
T0=time.time();H3,SN,FR=sys.argv[1:4]
Z=np.load(H3);D=Z['dates'];C=Z['C'];V=Z['DV'];O=Z['O'];tk=list(Z['tickers']);n=len(D);O=np.where((O>0)&(np.abs(np.log(O/C))<.5),O,np.nan)
iS,iX=tk.index('SPY'),tk.index('XLK');sec={r['ticker']:r['sector'] for r in csv.DictReader(open(SN))};names=sorted(set(sec.values()));sl=np.array([names.index(sec[t]) if t in sec else len(names) for t in tk]);K=len(names)+1
cells=[('mom252',21),('mom252',90),('mom252_over_vol',5),('mom252_over_vol',21),('rev5',1),('volspike_down',5),('high52',21),('high52',90)];HZ=(1,5,21,90);MS=('PLAIN','BETA','SECTOR')
IC={c:[] for c in cells};BK={c:[] for c in cells};TI={c:[] for c in cells};SD={h:[] for h in HZ};DEC=[];lab=[]
rng=np.random.default_rng(43);G=rng.standard_normal((len(tk),300)).astype('f4');PL={5:[],21:[],90:[]}
std=lambda x:(x-x.mean(0))/np.sqrt(((x-x.mean(0))**2).sum(0))
cv=np.nancumsum(V,0);nv=np.cumsum(np.isnan(V),0);nc=np.cumsum(np.isnan(C),0);Cf=C.copy()
for i in range(1,n):m=np.isnan(Cf[i]);Cf[i,m]=Cf[i-1,m]
for i in range(260,n-2):
    ok=(nc[i]-nc[i-253]==0)&(nv[i]-nv[i-63]==0)&~np.isnan(O[i])&~np.isnan(O[i+1]);ok[[iS,iX]]=False
    dv=np.where(ok,cv[i]-cv[i-63],-1);U=np.argpartition(-dv,600)[:600];w=C[i-252:i+1,U].astype(float);L=np.diff(np.log(w),axis=0);k=np.abs(L).max(0)<1.4;U,w,L=U[k],w[:,k],L[:,k];N=len(U)
    vr=V[i,U]/V[i-20:i,U].mean(0);mm=w[-22]/w[0]-1
    s={'mom252':w[-22]/w[0]-1,'rev5':-(w[-1]/w[-6]-1),'volspike_down':np.where(L[-1]<-.02,vr,-9),'high52':w[-1]/w[1:].max(0),'mom252_over_vol':(w[-22]/w[0]-1)/L.std(0)}
    u=L.mean(1);um=u-u.mean();be=um@(L-L.mean(0))/(um@um);X1=np.c_[np.ones(N),rankdata(be)/N];dm=np.zeros((N,K));dm[np.arange(N),sl[U]]=1;dm=dm[:,dm.sum(0)>0];X2=np.c_[dm,X1[:,1]];Q=[None,np.linalg.qr(X1)[0],np.linalg.qr(X2)[0]];lab.append((sl[U]<K-1).mean())
    RS={q:rankdata(x)/N for q,x in s.items()};RR={};F={}
    for h in HZ:
        if i+1+h>=n:continue
        f=O[i+1+h,U]/O[i+1,U]-1;b=np.isnan(f);f[b]=Cf[i+h,U[b]]/O[i+1,U[b]]-1;F[h]=f;r=rankdata(f)/N;RR[h]=[std(r)]+[std(r-q@(q.T@r)) for q in Q[1:]];SD[h].append((i,f.std(),np.std(np.clip(f,*np.percentile(f,[1,99])))))
        if h in PL:PL[h].append(RR[h][0]@std(G[U]))
    for c in cells:
        q,h=c
        if h not in F:continue
        r=RS[q];z=[std(r)]+[std(r-y@(y.T@r)) for y in Q[1:]];IC[c].append([i]+[a@b for a,b in zip(z,RR[h])])
        o=np.argsort(-s[q],kind='stable');f=F[h];p=o[:10];p=p[s[q][p]>-9];t=o[:60];t=t[s[q][t]>-9];m=f.mean()
        BK[c].append((i,f[p].mean()-m if len(p) else 0.,f[t].mean()-m if len(t) else 0.,len(p),f[o[::-1][:60]].mean()-m))
        TI[c].append((i,std(rankdata(s[q][t]))@std(rankdata(f[t])) if len(t)>=20 else np.nan))
    o=np.argsort(mm);f1=F.get(1)
    DEC.append([i]+[f1[x].mean() for x in np.array_split(o,10)])
print('days',len(lab),D[260],'sector label share %.2f'%np.mean(lab),'sec %.0f'%(time.time()-T0))
yr=D.astype('M8[Y]').astype(int)+1970;mo=D.astype('M8[M]').astype(int)
def ana(i,x,h):
    """per-day series -> mean, sd, yearly IR, t"""
    i=i.astype(int);g=~np.isnan(x);i,x=i[g],x[g];B={1:1,5:1,21:2,90:6}[h];b=mo[i]//B;y=np.array([x[b==u].mean() for u in np.unique(b) if (b==u).sum()>=10*B])
    ia=y.mean()/y.std(ddof=1)*(12/B)**.5;e=x-x.mean();T=len(x);Lg=max(21,2*h);v=e@e/T+2*sum((1-l/(Lg+1))*(e[l:]@e[:-l])/T for l in range(1,Lg+1));ib=x.mean()/v**.5*252**.5 if v>0 else 0
    ir=min((ia,ib),key=abs);return x.mean(),x.std(),ir,ir*(T/252)**.5
mon=lambda ir:12*(4.04/ir)**2 if ir>0 else np.inf
P={'S':lambda i:yr[i.astype(int)]<2022,'V':lambda i:yr[i.astype(int)]>=2022,'A':lambda i:i>0};R={}
for c in cells:
    a=np.array(IC[c]);k=np.array(BK[c]);t=np.array(TI[c]);print(f'\n{c[0]} h{c[1]}')
    for m,M in enumerate(MS):
        o=''
        for p,g in P.items():R[c,M,p]=q=ana(a[g(a[:,0]),0],a[g(a[:,0]),1+m],c[1]);o+=f' | {p} IC {q[0]:+.4f} sd {q[1]:.3f} t {q[3]:+.2f} months {mon(q[2]):.0f}'
        print(f'  {M:7}'+o)
    for nm,j in(('TOP10',1),('TOP60',2),('BOT60',4)):
        o=''
        for p,g in P.items():z=g(k[:,0]);R[c,nm,p]=q=ana(k[z,0],k[z,j],c[1]);o+=f' | {p} {q[0]*1e4:+.1f}bp ({q[0]*252/c[1]*100:+.1f}%/y) t {q[3]:+.2f} months {mon(q[2]):.0f}'
        print(f'  {nm:7}'+o)
    print('  IC inside top 60'+''.join(f' | {p} {q[0]:+.4f} t {q[3]:+.2f}' for p,g in P.items() for q in [ana(t[g(t[:,0]),0],t[g(t[:,0]),1],c[1])]))
best=max(((c,M) for c in cells for M in MS),key=lambda z:R[z[0],z[1],'S'][2]);v=R[best[0],best[1],'V'];b=R[best[0],'TOP10','V']
print('\nSELECTED',best,'select t %.2f'%R[best[0],best[1],'S'][3],'| check IC %+.4f t %+.2f months %.0f | top10 check months %.0f'%(v[0],v[3],mon(v[2]),mon(b[2])))
zb=np.mean([NormalDist().inv_cdf((q-.375)/600.25) for q in range(591,601)]);held=(((1.1**10-1)*.75+1)**.1-1);drag=held/.75-.10;print('\nLINK mean z of top 10 %.2f, tax drag %.2f%%/y'%(zb,drag*100))
for c in cells:
    h=c[1];s=np.array(SD[h]);o=''
    for p in 'SVA':
        g=P[p](s[:,0]);sd=s[g,2].mean();cost=.001;need=(cost+drag*h/252)/(zb*sd);q=R[c,'PLAIN',p];o+=f' | {p} sd {sd*100:.2f}% need IC cost {cost/(zb*sd):.4f} +tax {need:.4f} have {q[0]:+.4f}; top10 by line {q[0]*zb*sd*1e4:+.0f}bp real {R[c,"TOP10",p][0]*1e4:+.0f}bp needed {(cost+drag*h/252)*1e4:.0f}bp'
    print(c,o)
print('\nPLACEBO fixed random scores, sd of t and share |t|>2')
for h,x in PL.items():
    x=np.array(x);i=np.array([q[0] for q in SD[h]]);t=np.array([ana(i,x[:,j].astype(float),h)[3] for j in range(300)]);print(h,round(t.std(),2),round(np.mean(abs(t)>2),3))
rows=[]
for l in open(FR,encoding='latin1'):
    p=[x.strip() for x in l.split(',')]
    if re.fullmatch(r'\d{8}',p[0]) and len(p)>10:
        if rows and int(p[0])<rows[-1][0]:break
        rows.append([int(p[0])]+[float(x)/100 for x in p[1:11]])
A=np.array(rows);E=np.array(DEC);day=np.array([int(str(D[int(i)+1]).replace('-','')) for i in E[:,0]]);print('\nSURVIVORS momentum deciles, daily, %/y')
for nm,d,X in(('ours EW',day,E[:,1:]),('French VW',A[:,0].astype(int),A[:,1:])):
    for a,z in((20160101,20211231),(20220101,20261030)):
        g=(d>=a)&(d<=z);x=X[g];e=x-x.mean(1,keepdims=True);sl_=np.linspace(-1,1,10);y=(e*sl_).sum(1)/5;tt=lambda q:q.mean()/q.std()*len(q)**.5;print(nm,a//10000,'top %+.1f t %.1f | bottom %+.1f t %.1f | rank slope %+.1f t %.1f'%(e[:,9].mean()*25200,tt(e[:,9]),e[:,0].mean()*25200,tt(e[:,0]),y.mean()*25200,tt(y)))
for h in(1,5,21):hz=.01*h/252;print('1%%/y failures, score in top tenth, h%d: IC change %.5f; top 10 if they get 1/6 of them: %.1f%%/y at -60%% each'%(h,-hz*1.73*1.56,-6/6*.6/10*100))
print('sec %.0f'%(time.time()-T0))
