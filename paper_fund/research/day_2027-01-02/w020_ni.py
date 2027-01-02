"""PRE-REGISTERED 2027-01-02 before any result. W020.
Pontiff & Woodgate, J.Finance 63(2), April 2008: companies whose split-adjusted share count shrinks beat issuers.
PRIMARY N1: top size quintile (NYSE), net share issues NEGATIVE, cap weighted, re-picked each June, long only. Turnover assumed 50%/yr (stress x2).
Costs, tax, benchmarks, Newey-West as vp.py. Split: to 2008-04 / from 2008-05; 2015+ on its own.
PASS = all: (a) after-tax > market before, after, and 2015+; (b) full t excess >= 3.2; (c) CAPM alpha t >= 2 after publication; (d) Sharpe > tech, full and after;
 (e) after publication beats >= 90% of all 63 one/two/three-cell books of the 7 large-company issuance cells.
VARIANTS (none may replace N1): N2 two largest size quintiles, NegNI; N3 half N1 + half large high-profitability (ME5xOP5), also t against profitability alone;
 N4 N1 equal-weighted stocks; N5 large NegNI+ZeroNI+LoNI; N6 large without the two highest issuance groups."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/407773499896/scratchpad/res6')
from vp2 import *
def get(f):
    v,e,k,m=[al(X) for X in load(D+'/'+f)[:4]]; 
    for X in (v,e,k,m): assert (X[:,0]==d).all()
    v=v[:,1:]/100;e=e[:,1:]/100;w=k[:,1:]*m[:,1:];b=v<-.9;v[b]=np.nan;e[e<-.9]=np.nan;w[b]=0;return v,e,w,k[:,1:]
V,E,W,N=get('25_Portfolios_ME_NI_5x5.csv'); v2,_,w2,_=get('25_Portfolios_ME_OP_5x5.csv'); op=v2[:,24]
assert V.shape[1]==35 and v2.shape[1]==25
bk=lambda c:np.nansum(W[:,c]*V[:,c],1)/W[:,c].sum(1)
chk=bk(list(range(35))); big=bk(list(range(28,35))); print('missing',np.isnan(V).sum(),'| all cells - market %/yr',round((chk-mk).mean()*1200,2),'corr',round(np.corrcoef(chk,mk)[0,1],4))
n1=V[:,28]; S={'N1 PRIMARY big NegNI':(n1,.5),'N2 ME4+5 NegNI':(bk([21,28]),.5),'N3 half N1 half OP5':((n1+op)/2,.4),'N4 N1 equal stocks':(E[:,28],.55),'N5 Neg+Zero+Lo':(bk([28,29,30]),.35),'N6 no big issuers':(bk([28,29,30,31,32]),.2),'(ref) OP5 alone':(op,.25),'(ref) big all':(big,.05)}
pub=np.searchsorted(d,200805); per={'full':(0,n),'before':(0,pub),'after':(pub,n),'2015+':(y15,n)}
subs=[list(c) for k in (1,2,3) for c in itertools.combinations(range(28,35),k)]
for pn,(a,z) in per.items():
    print(f'\n== {pn} {d[a]}-{d[z-1]}: market {net(mk,0,a,z):.1f} sh {sh(mk,a,z):.2f} dd {dd(mk[a:z]):.0f} | tech {net(tech,0,a,z):.1f} sh {sh(tech,a,z):.2f} dd {dd(tech[a:z]):.0f}')
    for k,(r,to) in S.items():
        c=r-2*to*.0005/12; A=ols((c-rf)[a:z],(mk-rf)[a:z]); sv=(c-rf)[a:z].std(); eqv=lambda q:((np.prod(1+rf[a:z]+(q-rf)[a:z]*sv/(q-rf)[a:z].std()))**(12/(z-a))-1)*100
        L=lambda q:tt((np.log1p(c)-np.log1p(q))[a:z])
        print(f'{k:22} net {net(r,to,a,z):5.1f} (to x2 {net(r,2*to,a,z):.1f}, fund .62% {net(r,0,a,z,fee=.0062):.1f}) sh {sh(c,a,z):.2f} dd {dd(c[a:z]):.0f} | t mkt {L(mk):+.2f} tech {L(tech):+.2f} op5 {L(op):+.2f} big {L(big):+.2f} | alpha {A[0]:+.2f} t {A[1]:+.2f} beta {A[2]:.2f} | pretax {((np.prod(1+c[a:z]))**(12/(z-a))-1)*100:.1f} same-risk mkt {eqv(mk):.1f} tech {eqv(tech):.1f}')
    C=np.array([net(bk(q),.5,a,z) for q in subs]); print(f'control: N1 beats {np.mean(net(n1,.5,a,z)>C)*100:.0f}% of {len(C)}, median {np.median(C):.1f} | 7 cells Neg,Zero,Lo..Hi:',[round(net(V[:,i],.5,a,z),1) if not np.isnan(V[a:z,i]).any() else 'gap' for i in range(28,35)])
print('\nfirms per big cell, latest',N[-1,28:],'min NegNI',N[:,28].min(),'at',d[N[:,28].argmin()])
