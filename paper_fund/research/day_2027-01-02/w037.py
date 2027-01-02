"""W037 broad sweep. Design in DESIGN.txt, written before the run. Usage: python3 -I w037.py <scratchpad>"""
import re,sys,time,numpy as np
from math import erf
t0=time.time(); S=sys.argv[1]; A=S+'/r2/ff/'; B=S+'/res6/data/'
def load(f):
    out=[];rows=[];hdr=None;last=None
    for l in open(f,encoding='latin1'):
        p=[x.strip() for x in l.rstrip().rstrip(',').split(',')]
        if len(out)<4 and re.fullmatch(r"\d{6}",p[0]) and len(p)>1: rows.append([float(x) for x in p])
        elif len(out)<4:
            if rows: out.append((last,np.array(rows))); rows=[]
            if len(p)>1 and p[0]=='': last=p[1:]
    if rows and len(out)<4: out.append((last,np.array(rows)))
    return out
F=load(B+'F-F_Research_Data_Factors.csv')[0][1]; F=F[F[:,0]>=196307]; D=F[:,0].astype(int); N=len(D); mk=(F[:,1]+F[:,4])/100; rf=F[:,4]/100
def al(X):
    o=np.full((N,X.shape[1]-1),np.nan); i={int(a):k for k,a in enumerate(D)}
    for r in X:
        if int(r[0]) in i: o[i[int(r[0])]]=r[1:]
    return o
Y=dict(size=1981,val=1985,mom=1993,ac=1996,var=2006,ni=2008,inv=2008,op=2013,ind=1999)
TO=dict(size=.15,val=.35,op=.25,inv=.7,ni=.5,ac=.8,mom=3.,var=2.,ind=.05)
files=[('Prior10',A+'10_Portfolios_Prior_12_2.csv',['mom'],0),('MExPrior',A+'25_Portfolios_ME_Prior_12_2.csv',['size','mom'],5),('MExVAR',A+'25_Portfolios_ME_VAR_5x5.csv',['size','var'],5),
('MExOP',B+'25_Portfolios_ME_OP_5x5.csv',['size','op'],5),('MExNI',B+'25_Portfolios_ME_NI_5x5.csv',['size','ni'],5),('BMxOP',B+'32_Portfolios_ME_BEME_OP_2x4x4.csv',['size','val','op'],2),
('OPxINV',A+'32_Portfolios_ME_OP_INV_2x4x4.csv',['size','op','inv'],2),('AC',A+'Portfolios_Formed_on_AC.csv',['ac'],0),('NI',A+'Portfolios_Formed_on_NI.csv',['ni'],0),('OP',A+'Portfolios_Formed_on_OP.csv',['op'],0),
('VAR',A+'Portfolios_Formed_on_VAR.csv',['var'],0),('Ind12',B+'12_Industry_Portfolios.csv',['ind'],0),('Ind49',B+'49_Industry_Portfolios.csv',['ind'],0)]
name=[];fam=[];V=[];E=[];yr=[];to=[];cs=[];tiny=[]
def add(nm,f,v,e,ch,s,ns):
    name.append(nm);fam.append(f);V.append(v);E.append(e);yr.append(max(Y[c] for c in ch));to.append(sum(TO[c] for c in ch))
    c=.0005;t=False
    if ns==5: c=[.005,.0025,.001,.0005,.0005][s];t=s==0
    if ns==2: c=[.0025,.0005][s];t=s==0
    cs.append(c);tiny.append(t)
for f,p,ch,ns in files:
    L=load(p); h=L[0][0]; v,e=al(L[0][1]),al(L[1][1]); v[v<-99]=np.nan;e[e<-99]=np.nan;v/=100;e/=100; k=v.shape[1]; assert len(h)==k,(f,len(h),k)
    for j in range(k): add(f+':'+h[j],f,v[:,j],e[:,j],ch,j//(k//ns) if ns else None,ns)
    if f in('MExOP','BMxOP','OPxINV'):
        nf,mc=al(L[2][1]),al(L[3][1]); w=np.where(np.isnan(v)|(mc<0),0,nf*mc); g=lambda c:np.nansum(w[:,c]*v[:,c],1)/w[:,c].sum(1); ge=lambda c:np.nansum(np.where(np.isnan(e[:,c]),0,nf[:,c])*e[:,c],1)/nf[:,c].sum(1)
        a=g(list(range(k))); print('CHECK',f,'all cells - market %/yr',round((a-mk).mean()*1200,2),'corr',round(np.corrcoef(a,mk)[0,1],4))
        sets={'MExOP':[('SIZE Q%d'%(s+1),list(range(5*s,5*s+5)),['size'],s,5) for s in range(5)],'BMxOP':[('VALUE %s BM%d'%('SB'[s],b+1),[16*s+4*b+o for o in range(4)],['size','val'],s,2) for s in range(2) for b in range(4)],
              'OPxINV':[('INVEST %s INV%d'%('SB'[s],b+1),[16*s+4*o+b for o in range(4)],['size','inv'],s,2) for s in range(2) for b in range(4)]}[f]
        for nm,c,cc,s,nn in sets: add(nm,nm.split()[0],g(c),ge(c),cc,s,nn)
V=np.array(V).T;E=np.array(E).T;yr=np.array(yr);to=np.array(to);cs=np.array(cs);tiny=np.array(tiny);fam=np.array(fam);name=np.array(name);G=len(name); print('groups',G,'months',N,D[0],D[-1])
def stats(X,x,M):
    """per column alpha(monthly), beta, NW6 t, resid sd; M mask"""
    n=M.sum(0); xb=(M*x[:,None]).sum(0)/n; yb=(M*X).sum(0)/n; xc=(x[:,None]-xb)*M; yc=(X-yb)*M; sx=(xc**2).sum(0)/n; b=(xc*yc).sum(0)/n/sx; a=yb-b*xb; e=yc-b*xc
    u=e*(1-xc*xb/sx); q=(u**2).sum(0)
    for L in range(1,7): q=q+2*(1-L/7)*(u[L:]*u[:-L]).sum(0)
    return a,b,a/(q**.5/n),(e**2).sum(0)**.5/(n-2)**.5,e
yy=D//100; POST=yy[:,None]>yr; PRE=~POST; x=mk-rf
def prep(R,mult=1):
    miss=(np.isnan(R)&POST).sum(0)/POST.sum(0); ok=miss<=.05; C=np.where(np.isnan(R),mk[:,None],R)-mult*2*to*cs/12; return C,ok,miss
p1=lambda t:np.array([.5*(1-erf(v/2**.5)) for v in t])
def bh(p,q):
    o=np.argsort(p); k=np.nonzero(p[o]<=q*np.arange(1,len(p)+1)/len(p))[0]; r=np.zeros(len(p),bool); 
    if len(k): r[o[:k[-1]+1]]=True
    return r
def rk(v): return np.argsort(np.argsort(v)).astype(float)
def taxed(C,j,b=None):
    r=C[:,j] if b is None else rf+b*x; m=POST[:,j]; v=1.;cf=0.
    for y in np.unique(yy[m]):
        g=v*(np.prod(1+r[m&(yy==y)])-1); z=g+cf; v+=g-.25*max(z,0); cf=min(z,0)
    return (v**(12/m.sum())-1)*100
def held(j):
    m=POST[:,j]; w=np.prod(1+mk[m]); return ((w-.25*(w-1))**(12/m.sum())-1)*100
ALT=int(sys.argv[2]) if len(sys.argv)>2 else 1000
segs=[1982,1986,1994,1997,2000,2007,2009,2014,2027]
def boot(C,ok,pre,nb,seed=1):
    a,b,t,s,e=stats(C-rf[:,None],x,POST); rng=np.random.default_rng(seed); Z=b*x[:,None]+e; out=[];rks=[]
    for _ in range(nb):
        ix=np.arange(N)
        for l,h in zip(segs[:-1],segs[1:]):
            q=np.nonzero((yy>=l)&(yy<h))[0]; n=len(q); st=rng.integers(0,n,n//6+1); ix[q]=q[((st[:,None]+np.arange(6)).ravel()[:n])%n]
        aa,_,tt,_,_=stats(Z[ix],x[ix],POST); out.append(tt[ok]); rks.append(np.corrcoef(rk(pre[ok]),rk(aa[ok]))[0,1])
    return np.array(out),np.array(rks)
if __name__=='__main__':
    for lab,R in (('VALUE-WEIGHTED (main)',V),('EQUAL-WEIGHTED (not tradable)',E)):
        C,ok,miss=prep(R); a,b,t,s,e=stats(C-rf[:,None],x,POST); pa,_,pt,_,_=stats(C-rf[:,None],x,PRE); T,RK=boot(C,ok,pa,ALT if R is V else 300)
        bar=np.quantile(T.max(1),.95); q=ok; h=bh(p1(t[q]),.10); mx=t[q].max(); ex=((C-mk[:,None])*POST).sum(0)/POST.sum(0)*1200
        print(f'\n== {lab}: tested {q.sum()} (excluded for gaps: {list(name[~ok])})'); print(f'largest t {mx:.2f} ({name[q][t[q].argmax()]}), luck bar 95% {bar:.2f}, median luck max {np.median(T.max(1)):.2f}, p of largest {np.mean(T.max(1)>=mx):.3f}; clear bar {(t[q]>=bar).sum()}; BH10 {h.sum()}, BH5 {bh(p1(t[q]),.05).sum()}')
        for c in (1.645,2.,3.2): k=(T>c).sum(1); print(f't>{c}: seen {(t[q]>c).sum()}, luck mean {k.mean():.1f}, luck 95% {np.quantile(k,.95):.0f}; t<-{c}: seen {(t[q]<-c).sum()}')
        rho=np.corrcoef(rk(pa[q]),rk(a[q]))[0,1]; print(f'before->after: groups with before t>2: {(pt[q]>2).sum()}, >3.2: {(pt[q]>3.2).sum()} | rank corr alpha {rho:+.2f}, luck 5-95% {np.quantile(RK,.05):+.2f}..{np.quantile(RK,.95):+.2f}, p {np.mean(RK>=rho):.3f}')
        top=pa>=np.quantile(pa[q],.9); z=q&top; print(f'top tenth before: alpha before {pa[z].mean()*1200:+.1f} after {a[z].mean()*1200:+.1f} | all: before {pa[q].mean()*1200:+.1f} after {a[q].mean()*1200:+.1f}, raw excess after {ex[q].mean():+.1f}, share raw excess>0 {np.mean(ex[q]>0)*100:.0f}%')
        for f in np.unique(fam): z=q&(fam==f); r=np.corrcoef(rk(pa[z]),rk(a[z]))[0,1] if z.sum()>4 else np.nan; print(f'  {f:9} n {z.sum():2} since {yr[z][0]+1} maxt {t[z].max():+.2f} rank corr {r:+.2f}')
        C2=prep(R,2)[0]; a2=stats(C2-rf[:,None],x,POST)[0]; ho=[]
        for j in range(G):
            i=np.nonzero(POST[:,j])[0]; mm=np.zeros((N,1),bool); m2=mm.copy(); mm[i[:len(i)//2]]=1; m2[i[len(i)//2:]]=1; ho.append([stats(C[:,[j]]-rf[:,None],x,u)[0][0]*1200 for u in (mm,m2)])
        ho=np.array(ho); hh=np.zeros(G,bool);hh[np.nonzero(q)[0]]=h; surv=[]
        print('TOP 15 after: name | since | before a,t | after a t beta | raw exc | halves | 2x cost a | taxed group/same-beta/mkt held | yrs | flags')
        for j in np.argsort(np.where(q,-t,9))[:15 if R is V else 5]:
            g,k,m=taxed(C,j),taxed(C,j,b[j]),held(j); yn=(3.2*s[j]/a[j])**2/12; S1=t[j]>=bar and hh[j] and g>k and g>m and ho[j].min()>0 and a2[j]>0 and not tiny[j]; surv.append(S1)
            print(f'{name[j]:22}|{yr[j]+1}|{pa[j]*1200:+.1f} {pt[j]:+.1f}|{a[j]*1200:+.1f} {t[j]:+.2f} {b[j]:.2f}|{ex[j]:+.1f}|{ho[j][0]:+.1f} {ho[j][1]:+.1f}|{a2[j]*1200:+.1f}|{g:.1f}/{k:.1f}/{m:.1f}|{yn:.0f}|{"SMALL " if tiny[j] else ""}{"BH " if hh[j] else ""}{"SURVIVOR" if S1 else ""}')
        alls=[(taxed(C,j)>taxed(C,j,b[j]),taxed(C,j)>held(j)) for j in np.nonzero(q)[0]]; print('share after-tax above same-beta / above market held: %.0f%% / %.0f%%'%tuple(np.mean(alls,0)*100),'| SURVIVORS',sum(surv)); print('sec',round(time.time()-t0))
    # planted alpha
    C,ok,_=prep(V); a,b,t,s,e=stats(C-rf[:,None],x,POST); j=np.nonzero(name=='NI:< 0')[0][0]
    for add_ in (0,.02,.05): X=C-rf[:,None]-a; X[:,j]+=add_/12; tt=stats(X,x,POST); print('PLANT',add_,'-> alpha %.2f%% t %.2f'%(tt[0][j]*1200,tt[2][j]))
