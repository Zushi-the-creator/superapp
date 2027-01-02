"""W040 leverage on the market. DESIGN.txt first. python3 -I w040.py <scratchpad> [spread]"""
import re,sys,numpy as np,time
S=sys.argv[1]; SP=float(sys.argv[2]) if len(sys.argv)>2 else .005; FEE=.0087; F0=.0009; t0=time.time()
def tabs(f,pat,k):
    out=[];rows=[]
    for l in open(f,encoding='latin1'):
        p=[x.strip() for x in l.split(',')]
        if re.fullmatch(pat,p[0]) and len(p)>2: rows.append([float(x) for x in p if x])
        elif rows:
            out.append(np.array(rows));rows=[]
            if len(out)>=k: break
    if rows and len(out)<k: out.append(np.array(rows))
    return out
F=tabs(S+'/r2/ff/F-F_Research_Data_Factors_daily.csv',r'\d{8}',1)[0]; I=tabs(S+'/r2/ff/12_Industry_Portfolios_Daily.csv',r'\d{8}',1)[0]
d=F[:,0].astype(int); i=np.searchsorted(I[:,0],d); i=np.minimum(i,len(I)-1); assert (I[i,0]==d).all(); mk=(F[:,1]+F[:,4])/100; rf=F[:,4]/100; te=I[i,6]/100; assert te.min()>-.9
W=tabs(S+'/res6/data/12_Industry_Portfolios.csv',r'\d{6}',4); X=tabs(S+'/res6/data/12_Industry_Portfolios_Wout_Div.csv',r'\d{6}',1)[0]; w=W[2][:,1:]*W[3][:,1:]; dv=(W[0][:,1:]-X[:,1:])/100; dm=np.maximum((w*dv).sum(1)/w.sum(1),0); dt=np.maximum(dv[:,5],0)
ym=d//100; u,inv,c=np.unique(ym,return_inverse=True,return_counts=True); k=np.searchsorted(W[0][:,0],u); assert (W[0][k,0]==u).all(); dM=(dm[k]/c)[inv]; dT=(dt[k]/c)[inv]
yr=d//10000; _,iv,cy=np.unique(yr,return_inverse=True,return_counts=True); cy=np.maximum(cy,250); py=1/cy[iv]
def px(t):
    a=[l.split(',') for l in open(f'{S}/bench/{t}.csv')]; return {int(x[0].replace('-','')):float(x[1]) for x in a}
s,q=px('SPY'),px('XLK'); J=[z for z in range(1,len(d)) if d[z]>=19990101 and all(v in p for p in (s,q) for v in (d[z],d[z-1]))]; J=np.array(J)
ms=np.array([s[d[z]]/s[d[z-1]]-1 for z in J]); ts=np.array([q[d[z]]/q[d[z-1]]-1 for z in J])
DS={'FRENCH 1926+':dict(d=d,m=mk-F0*py,g=mk,t=te-F0*py,rf=rf,dm=dM,dt=dT,py=py),'SPY/XLK 1999+':dict(d=d[J],m=ms,g=ms+F0*py[J],t=ts,rf=rf[J],dm=dM[J],dt=dT[J],py=py[J])}
def two(D): return 2*D['g']-(D['rf']+SP*D['py'])-FEE*D['py']
def lev(D,L): return (2-L)*D['m']+(L-1)*two(D)
NM=['SPY held','XLK held','SPY taxed yearly','1.25 Y','1.5 Y','2.0 Y','MIX Y','1.25 S','1.5 S','2.0 S','MIX S']
def sim(D,ix):
    """ix days x paths. returns end values (start 100) and worst falls per variant"""
    P=ix.shape[1]; cut=np.linspace(0,len(ix),11).astype(int); E={};Fa={}
    dd=D['dm'][ix]
    def run(r,div,mode):
        v=np.full(P,1-.0005); b=np.ones(P)*(1); cf=np.zeros(P); pk=np.ones(P); mf=np.zeros(P)
        for a,z in zip(cut[:-1],cut[1:]):
            G=np.cumprod(1+r[a:z]-.25*div[a:z],0)*v; p=np.maximum(np.maximum.accumulate(G,0),pk); mf=np.minimum(mf,(G/p-1).min(0)); pk=p[-1]; b=b+.75*(G*div[a:z]).sum(0); v=G[-1]
            if mode=='Y': g=v-b+cf; v=v-.25*np.maximum(g,0)-.0; cf=np.minimum(g,0); b=v.copy(); 
        v=v*.9995; return (v-.25*np.maximum(v-b+cf,0))*100,mf
    m,t=D['m'][ix],D['t'][ix]; z2=two(D)[ix]; zero=np.zeros_like(dd)
    E['SPY held'],Fa['SPY held']=run(m,dd,'S'); E['XLK held'],Fa['XLK held']=run(t,D['dt'][ix],'S'); E['SPY taxed yearly'],Fa['SPY taxed yearly']=run(m,dd,'Y')
    for L in (1.25,1.5,2.):
        r=lev(D,L)[ix]
        for mo in 'YS': n=f'{L} {mo}'; E[n],Fa[n]=run(r,(2-L)*dd,mo)
    for mo in 'YS':
        A=np.full(P,.73*.9995);B=np.full(P,.27*.9995);ba=np.full(P,.73);bb=np.full(P,.27);cf=np.zeros(P);pk=np.ones(P);mf=np.zeros(P)
        for j,(a,z) in enumerate(zip(cut[:-1],cut[1:])):
            Ga=np.cumprod(1+m[a:z]-.25*dd[a:z],0)*A; Gb=np.cumprod(1+z2[a:z],0)*B; G=Ga+Gb; p=np.maximum(np.maximum.accumulate(G,0),pk); mf=np.minimum(mf,(G/p-1).min(0)); pk=p[-1]
            ba=ba+.75*(Ga*dd[a:z]).sum(0); A,B=Ga[-1],Gb[-1]
            if j==9: break
            T=A+B; fa=np.clip(1-.73*T/A,0,1); fb=np.clip(1-.27*T/B,0,1)
            if mo=='Y': fa=fb=np.ones(P)
            g=fa*(A-ba)+fb*(B-bb)+cf; tax=.25*np.maximum(g,0); cf=np.minimum(g,0); co=.0005*(np.abs(A-.73*T)+np.abs(B-.27*T)); ba=ba*(1-fa);bb=bb*(1-fb); ka=(1-fa)*A;kb=(1-fb)*B; N=T-tax-co; A,B=.73*N,.27*N
            ba=ba+np.maximum(A-ka,0);bb=bb+np.maximum(B-kb,0)
        v=(A+B)*.9995; E['MIX '+mo]=(v-.25*np.maximum(v-ba-bb+cf,0))*100; Fa['MIX '+mo]=mf
    return E,Fa
if __name__=='__main__':
    D=DS['FRENCH 1926+']; y=D['d']
    c=lambda r,n:(np.prod(1+r)**(1/n)-1)*100
    print('CHECK L=1 minus market fund',np.abs(lev(D,1.)-D['m']).max(),'| dividend yield 1926-50 %.1f%%, 1999+ %.1f%%'%(D['dm'][y<19510101].sum()/24.5*100,D['dm'][y>=19990101].sum()/27.8*100),'| corr French market/SPY',round(np.corrcoef(mk[J],ms)[0,1],4))
    B=DS['SPY/XLK 1999+']; n=(B['d']>20160630)&(B['d']<=20260630)
    for lab,a,z,Y,pub,ix in (('1y',20250630,20260630,1,39.02,22.32),('3y',20230630,20260630,3,33.36,20.59),('5y',20210630,20260630,5,18.39,13.40),('10y',20160630,20260630,10,23.96,15.50),('since 2006-06-19',20060619,20260630,20.03,15.82,11.50)):
        n=(B['d']>a)&(B['d']<=z); print(f'FUND CHECK {lab}: index fact sheet {ix} mine {c(B["g"][n],Y):.2f} | SSO fact sheet {pub} formula {c(two(B)[n],Y):.2f}')
    be=B; print('BETA to SPY since 1999: XLK %.2f'%(np.cov(be['t'],be['m'])[0,1]/be['m'].var()))
    OK={n:True for n in NM[3:]}
    for lab,D in DS.items():
        dd=D['d']; mo=dd//100; st=np.nonzero(np.r_[True,mo[1:]!=mo[:-1]])[0]; n=len(dd); cells=[]
        R=[]
        for a in st:
            z=np.searchsorted(dd,dd[a]+100000)
            if dd[a]+100000<=dd[-1]+1: R.append(sim(D,np.arange(a,z)[:,None]))
        cells.append((f'real windows {len(R)}',{k:np.concatenate([x[0][k] for x in R]) for k in NM},{k:np.concatenate([x[1][k] for x in R]) for k in NM}))
        for b in (126,756):
            g=np.random.default_rng(40+b); ss=g.integers(0,n,(2520//b,2000)); ix=((ss[:,None,:]+np.arange(b)[None,:,None])%n).reshape(-1,2000); e,f=[dict() for _ in '12']
            pr=[sim(D,ix[:,h:h+500]) for h in range(0,2000,500)]; cells.append((f'blocks {b}',{k:np.concatenate([x[0][k] for x in pr]) for k in NM},{k:np.concatenate([x[1][k] for x in pr]) for k in NM}))
        for cl,E,Fa in cells:
            print(f'\n== {lab} {cl}: $100 after 10y after tax\nname mean median p5 | below SPY% below XLK% | fall median worst | 50% stop hit%')
            for k in NM:
                e=E[k]; h=np.mean(Fa[k]<=-.5)*100; x=''
                if k in OK:
                    fl=[c_ for c_,v in (('mean',e.mean()>max(E['SPY held'].mean(),E['XLK held'].mean())),('median',np.median(e)>max(np.median(E['SPY held']),np.median(E['XLK held']))),('p5',np.quantile(e,.05)>=np.quantile(E['SPY held'],.05)-2),('stop',h<=5)) if not v]; OK[k]&=not fl; x='fails '+','.join(fl) if fl else 'ok'
                print(f'{k:17} {e.mean():.0f} {np.median(e):.0f} {np.quantile(e,.05):.0f} | {np.mean(e<E["SPY held"])*100:.0f} {np.mean(e<E["XLK held"])*100:.0f} | {np.median(Fa[k])*100:.0f} {Fa[k].min()*100:.0f} | {h:.0f} {x}')
    print('\nPASS ALL SIX:',[k for k in OK if OK[k]]); D=DS['FRENCH 1926+']; y=D['d']
    for nm,a,l in (('1929',19290903,19330301),('1973',19730111,19750101),('2000',20000324,20030401),('2007',20071009,20090401)):
        i0=np.searchsorted(y,a,'right'); lo=np.searchsorted(y,l); z=np.searchsorted(y,a+100000,'right'); e,f=sim(D,np.arange(i0,z)[:,None]); o=[]
        for k,r in (('1.0',D['m']),('1.25',lev(D,1.25)),('1.5',lev(D,1.5)),('2.0',lev(D,2.)),('tech',D['t'])): G=np.r_[1,np.cumprod(1+r[i0:lo])]; A=np.cumprod(1+r[i0:]); bk=np.nonzero(A>=1)[0]; bk=bk[bk>20]; o.append(f'{k}: {((G/np.maximum.accumulate(G)).min()-1)*100:.0f}% back {y[i0+bk[0]]//100 if len(bk) else "never"}')
        print(nm,' | '.join(o),'| $100 10y later after tax, tax at sale: SPY %.0f 1.25 %.0f 1.5 %.0f 2.0 %.0f tech %.0f'%tuple(e[k][0] for k in ('SPY held','1.25 S','1.5 S','2.0 S','XLK held')))
    print('full period a year, before tax',{L:round(c(lev(D,L) if L>1 else D['m'],100.33),1) for L in (1.,1.25,1.5,2.)},'tech',round(c(D['t'],100.33),1),'| 1999+',{L:round(c(lev(B,L) if L>1 else B['m'],28),1) for L in (1.,1.25,1.5,2.)},'XLK',round(c(B['t'],28),1)); print('sec',round(time.time()-t0))
