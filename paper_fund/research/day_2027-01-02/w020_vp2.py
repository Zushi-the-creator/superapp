"""PRE-REGISTERED 2027-01-02 before any result.
Idea: Novy-Marx, JFE 108(1), April 2013: rank LARGE stocks on value + profitability together, long only, once a year (June).
PRIMARY V1: big half (NYSE median), BM quartile + OP quartile >= 7 (3 of 16 cells), cap weighted across cells. Held, yearly rebalance.
Costs .05%/side; turnover assumed 45%/yr (French gives none), stress 90%. Tax 25%: on dividends when paid (2%/yr assumed for all books) and on gains realised
 by the rebalance (average basis, losses carried), rest at the end. Benchmarks: market and tech (BusEq) held, same dividend tax.
Split: to 2013-04 / from 2013-05; and 2015-01..end.
PASS = all: (a) after-tax return > market before AND after publication AND 2015+; (b) full-period t of excess >= 3.2; (c) CAPM alpha t >= 2 after publication;
 (d) higher Sharpe than tech, full period and after publication; (e) beats >= 90% of all 560 3-cell books of the same 16 cells after publication (control).
VARIANTS (none may replace V1): V2 corner 4+4; V3 sum>=6; V4 V1 equal weight across cells; V5 profitability only (OP4); V6 value only (BM4); V7 V1 equal-weighted stocks."""
import re, sys, numpy as np, itertools
D=sys.argv[1]
def load(f):
    out=[];rows=[];title=''
    for l in open(f,encoding='latin1'):
        p=[x.strip() for x in l.split(',')]
        if re.fullmatch(r'\d{6}',p[0]) and len(p)>1: rows.append([float(x) for x in p if x!=''])
        elif rows:
            if len(out)<4: out.append(np.array(rows))
            rows=[]
    if rows and len(out)<4: out.append(np.array(rows))
    return out
P=load(D+'/32_Portfolios_ME_BEME_OP_2x4x4.csv'); F=load(D+'/F-F_Research_Data_Factors.csv')[0]; T=load(D+'/12_Industry_Portfolios.csv')[0]
vw,ew,nf,mc=P[:4]; d=vw[:,0].astype(int); n=len(d)
al=lambda X:X[np.searchsorted(X[:,0],d)]
F=al(F);T=al(T);assert (F[:,0]==d).all() and (T[:,0]==d).all() and (mc[:,0]==d).all()
mk=(F[:,1]+F[:,4])/100; rf=F[:,4]/100; tech=T[:,6]/100
V=vw[:,1:]/100;E=ew[:,1:]/100;W=nf[:,1:]*mc[:,1:]; print('missing cells',(V<-.9).sum(), 'tech col check', open(D+'/12_Industry_Portfolios.csv').read().split('\n')[11][:90])
V[V<-.9]=np.nan;E[E<-.9]=np.nan;W[np.isnan(V)]=0
def book(c,R=V,eq=False):
    c=list(c); w=(~np.isnan(R[:,c])*1. if eq else W[:,c]); return np.nansum(w*R[:,c],1)/w.sum(1)
al32=book(range(32)); print('check: all 32 cells cap weighted minus market, %/yr',round((al32-mk).mean()*1200,2),'corr',round(np.corrcoef(al32,mk)[0,1],4))
cell=lambda b,o:16+4*b+o; cells=[(b,o) for b in range(4) for o in range(4)]
pick=lambda f:[cell(b,o) for b,o in cells if f(b+1,o+1)]
S={'V1 PRIMARY sum>=7':(book(pick(lambda b,o:b+o>=7)),.45),'V2 corner 4+4':(book(pick(lambda b,o:b+o==8)),.6),'V3 sum>=6':(book(pick(lambda b,o:b+o>=6)),.35),
'V4 V1 equal cells':(book(pick(lambda b,o:b+o>=7),eq=True),.5),'V5 OP4 only':(book(pick(lambda b,o:o==4)),.25),'V6 BM4 only':(book(pick(lambda b,o:b==4)),.35),'V7 V1 equal stocks':(np.nansum(nf[:,1:][:,pick(lambda b,o:b+o>=7)]*E[:,pick(lambda b,o:b+o>=7)],1)/nf[:,1:][:,pick(lambda b,o:b+o>=7)].sum(1),.55)}
def net(r,to,a,z,div=.02,tax=.25,fee=0.):
    v=b=1-.0005;cf=0
    for i in range(a,z):
        v*=1+r[i]-fee/12; dv=v*div/12*tax; v-=dv; b+=v*div/12*(1-tax) 
        if d[i]%100==6 and to:
            g=to*(v-b); b+=g; x=g+cf; t=tax*max(x,0); cf=min(x,0); c=2*to*.0005*v; v-=t+c; b-=t
    v-=.0005*v; v-=tax*max(v-b+cf,0); return (v**(12/(z-a))-1)*100
def ols(y,x):
    X=np.c_[np.ones(len(x)),x];b=np.linalg.lstsq(X,y,rcond=None)[0];e=y-X@b;Q=X*e[:,None];M=Q.T@Q
    for L in range(1,7): G=Q[L:].T@Q[:-L]; M+=(1-L/7)*(G+G.T)
    I=np.linalg.inv(X.T@X); return b[0]*1200,b[0]/(I@M@I)[0,0]**.5,b[1]
def tt(y): return ols(y,np.zeros((len(y),0)))if 0 else (lambda e:y.mean()/((e@e+2*sum((1-L/7)*(e[L:]@e[:-L]) for L in range(1,7)))**.5/len(y)))(y-y.mean())
sh=lambda r,a,z:(r-rf)[a:z].mean()/(r-rf)[a:z].std()*12**.5
dd=lambda r:((c:=np.cumprod(1+r))/np.maximum.accumulate(np.r_[1,c])[1:]-1).min()*100
pub=np.searchsorted(d,201305);y15=np.searchsorted(d,201501)
per={'full':(0,n),'before':(0,pub),'after':(pub,n),'2015+':(y15,n)}
if __name__=='__main__':
    for pn,(a,z) in per.items():
        print(f'\n== {pn} {d[a]}-{d[z-1]}'); mt,te=net(mk,0,a,z),net(tech,0,a,z); print(f'market {mt:.1f} sh {sh(mk,a,z):.2f} dd {dd(mk[a:z]):.0f} | tech {te:.1f} sh {sh(tech,a,z):.2f} dd {dd(tech[a:z]):.0f}')
        for k,(r,to) in S.items():
            c=r-2*to*.0005/12; ex=(np.log1p(c)-np.log1p(mk))[a:z]; A=ols((c-rf)[a:z],(mk-rf)[a:z]); sv=(c-rf)[a:z].std(); eqv=lambda q:((np.prod(1+rf[a:z]+(q-rf)[a:z]*sv/(q-rf)[a:z].std()))**(12/(z-a))-1)*100
            print(f'{k:20} net {net(r,to,a,z):5.1f} (to x2 {net(r,2*to,a,z):.1f}, div 3% {net(r,to,a,z,.03):.1f}, held fund .25% fee {net(r,0,a,z,fee=.0025):.1f}) sh {sh(c,a,z):.2f} dd {dd(c[a:z]):.0f} | t mkt {tt(ex):+.2f} t tech {tt((np.log1p(c)-np.log1p(tech))[a:z]):+.2f} | alpha {A[0]:+.2f} t {A[1]:+.2f} beta {A[2]:.2f} | pretax {((np.prod(1+c[a:z]))**(12/(z-a))-1)*100:.1f} vs same-risk market {eqv(mk):.1f} tech {eqv(tech):.1f}')
        C=np.array([net(book(q),.45,a,z) for q in itertools.combinations(range(16,32),3)]); v=net(*S['V1 PRIMARY sum>=7'],a,z); print(f'control: V1 beats {np.mean(v>C)*100:.0f}% of 560 books, median {np.median(C):.1f}')
    c=pick(lambda b,o:b+o>=7); print('\nfirms in V1 cells, latest',nf[-1,1:][c],'of big',nf[-1,17:].sum(),'min since 63',nf[:,1:][:,c].sum(1).min())
    r=S['V1 PRIMARY sum>=7'][0]; Y=d//100; print('calendar V1-mkt 2013+:',{int(y):round(float(np.prod(1+r[Y==y])-np.prod(1+mk[Y==y]))*100,1) for y in range(2013,d[-1]//100+1)})
