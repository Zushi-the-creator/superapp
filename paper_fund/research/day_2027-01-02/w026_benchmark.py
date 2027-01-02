import csv,re,numpy as np
def rd(t): return {a:float(b) for a,b in csv.reader(open(t+'.csv'))}
S={t:rd(t) for t in ('XLK','SPY','QQQ')}; D=sorted(set.intersection(*[set(s) for s in S.values()])); P={t:np.array([S[t][d] for d in D]) for t in S}; n=len(D)
print('common',D[0],D[-1]); cg=lambda p,a,b:((p[b]/p[a])**(252/(b-a))-1)*100
ix=lambda s:next((i for i,d in enumerate(D) if d>=s),n-1)
for a,b in [(D[0],D[-1]),(D[0],'2009-12-31'),('1999-12-31','2014-12-31'),('2000-03-27','2017-01-01'),('2010-01-01',D[-1]),('2016-12-30',D[-1]),('2021-12-31',D[-1]),('2023-12-29',D[-1]),('2025-12-31',D[-1])]:
    i,j=ix(a),ix(b); print(D[i],D[j],*[f'{t} {cg(P[t],i,j):.1f}' for t in P])
for t in P: h=np.maximum.accumulate(P[t]); dd=P[t]/h-1; k=dd.argmin(); pk=P[t][:k+1].argmax(); rec=next((D[i] for i in range(k,n) if P[t][i]>=P[t][pk]),None); print(t,f'max fall {dd.min()*100:.0f}%',D[pk],D[k],'recovered',rec)
for y in (1,3,5,10):
    w=252*y; e=np.array([cg(P['XLK'],i,i+w)-cg(P['SPY'],i,i+w) for i in range(0,n-w,5)]); print(y,'y windows XLK beats SPY',f'{(e>0).mean()*100:.0f}% median {np.median(e):.1f} worst {e.min():.1f} best {e.max():.1f}')
R={t:np.diff(np.log(P[t])) for t in P}; W=n//21; m=lambda r:np.array([r[i*21:(i+1)*21].sum() for i in range((n-1)//21)]); x,s=m(R['XLK']),m(R['SPY'])
for nm,z in (('all',slice(None)),('from 2010',slice(ix('2010-01-01')//21,None)),('before 2010',slice(0,ix('2010-01-01')//21))):
    a,b=x[z],s[z]; be=np.cov(a,b)[0,1]/b.var(ddof=1); al=a-be*b; e=a-b; print(nm,f'beta {be:.2f} excess/y {e.mean()*1200:.1f} t {e.mean()/e.std(ddof=1)*len(e)**.5:.2f} alpha/y(rf=0) {al.mean()*1200:.1f} t {al.mean()/al.std(ddof=2)*len(a)**.5:.2f} vol {a.std()*12**.5*100:.0f}/{b.std()*12**.5*100:.0f}')
# French monthly industries
def fr(f,skip=0):
    rows=[];hdr=None;prev=None
    for l in open(f,encoding='latin1'):
        p=[q.strip() for q in l.split(',')]
        if re.fullmatch(r'\d{6}',p[0]):
            if not rows: hdr=prev
            rows.append([float(q) for q in p if q!=''])
        elif rows: break
        if l.strip(): prev=[q for q in p if q]
    return hdr,np.array(rows)
R6='/tmp/claude-0/s/407773499896/scratchpad/res6/data/'; h,I=fr(R6+'12_Industry_Portfolios.csv'); _,F=fr(R6+'F-F_Research_Data_Factors.csv')
mo=sorted(set(I[:,0])&set(F[:,0])); I=I[np.isin(I[:,0],mo)]; F=F[np.isin(F[:,0],mo)]; mk=np.log1p((F[:,1]+F[:,4])/100); L=np.log1p(I[:,1:]/100); N=len(mk); tc=h.index('BusEq'); print('French',mo[0],mo[-1],h)
cm=np.vstack([np.zeros(12),np.cumsum(L,0)]); ck=np.r_[0,np.cumsum(mk)]; an=lambda v,y:(np.exp(v/y)-1)*100
print('tech',an(cm[-1,tc],N/12).round(1),'market',an(ck[-1],N/12).round(1)); 
for a,b in ((192607,194912),(195001,196912),(197001,198912),(199001,200912),(201001,202612)):
    k=[i for i,q in enumerate(mo) if a<=q<=b]; i,j=k[0],k[-1]+1; yy=(j-i)/12; o=np.argsort(-(cm[j]-cm[i])); print(a,b,f'tech {an(cm[j,tc]-cm[i,tc],yy):.1f} market {an(ck[j]-ck[i],yy):.1f} tech rank {list(o).index(tc)+1}/12 best {h[o[0]]} {an(cm[j,o[0]]-cm[i,o[0]],yy):.1f}')
for y in (5,10,20):
    w=12*y; e=(cm[w:,tc]-cm[:-w,tc])-(ck[w:]-ck[:-w]); print(f'tech beats market in {y}y windows {(e>0).mean()*100:.0f}%')
# hindsight: industry that led last 10y, next 10y vs market
for p in (5,10):
    w=12*p; g=[];c=[]
    for i in range(w,N-w+1,12):
        b=(cm[i]-cm[i-w]).argmax(); g.append(an(cm[i+w,b]-cm[i,b],p)-an(ck[i+w]-ck[i],p)); c.append(h[b])
    g=np.array(g); print(f'leader of last {p}y, next {p}y excess: mean {g.mean():.1f} median {np.median(g):.1f} wins {(g>0).mean()*100:.0f}% n {len(g)} starts, {len(g)//p} independent')
