import re,numpy as np
A='/tmp/claude-0/s/407773499896/scratchpad/r2/ff/'
def blocks(f):
    out=[];prev=False;h=None
    for l in open(A+f,encoding='latin1'):
        p=[z.strip() for z in l.split(',')];m=bool(re.fullmatch(r'\d{6}',p[0]))
        if m:
            if not prev:out.append((h,{}))
            out[-1][1][int(p[0])]=[float(z) for z in p[1:1+len(h)]]
        elif p[0]=='' and len(p)>2:h=[z for z in p[1:] if z]
        prev=m
    return out
V=blocks('25_Portfolios_ME_VAR_5x5.csv');M=blocks('25_Portfolios_ME_Prior_12_2.csv');N=blocks('Portfolios_Formed_on_NI.csv');F=blocks('F-F_Research_Data_Factors.csv')[0]
T=sorted(set(V[0][1])&set(M[0][1])&set(N[0][1])&set(F[1]));T=[t for t in T if t>=196307];Y=np.array(T)//100
g=lambda b:np.where((a:=np.array([b[1][t] for t in T]))<-99,np.nan,a)
f=g(F);mk,rf=f[:,0],f[:,3];vw,ew,nf,cap=[g(V[i]) for i in range(4)]
def ols(y,X,L=6):
    X=np.c_[np.ones(len(y)),X];I=np.linalg.inv(X.T@X);b=I@X.T@y;e=y-X@b;q=X*e[:,None];S=q.T@q
    for l in range(1,L+1):G=q[l:].T@q[:-l];S+=(1-l/(L+1))*(G+G.T)
    return b,b/np.sqrt(np.diag(I@S@I))
P=(('1963-2006',Y<=2006),('2007-2026',Y>2006),('2016-2021',(Y>=2016)&(Y<2022)),('2022-2026',Y>=2022))
print('last month',T[-1])
def show(nm,d):
    for p,m in P:b,t=ols(d[m],mk[m]);r,tr=ols(d[m],np.zeros((m.sum(),0)));print(f'  {nm:40} {p} raw {r[0]*12:+6.1f}/y t {tr[0]:+.2f} | CAPM alpha {b[0]*12:+6.1f} t {t[0]:+.2f}')
for s,nm in((4,'biggest fifth'),(3,'2nd biggest')):
    j=slice(5*s,5*s+5);n,c=nf[:,j],cap[:,j];w=np.vstack([(n*c)[:1],(n*c)[:-1]]);print(nm,'names in high-variance fifth, last year',n[-12:,4].mean().round(),'of',n[-12:].sum(1).mean().round())
    a=vw[:,j];show(nm+' HiVAR-rest, value wt',a[:,4]-(a*w)[:,:4].sum(1)/w[:,:4].sum(1));a=ew[:,j];show(nm+' HiVAR-rest, equal wt',a[:,4]-(a*n)[:,:4].sum(1)/n[:,:4].sum(1))
mv,me=g(M[0]),g(M[1]);a=vw[:,20:25];hv=a[:,4]-a[:,:4].mean(1)
for p,m in P[:2]:
    for nm,r in(('BIG HiPRIOR vw',mv[:,24]),('BIG HiPRIOR ew',me[:,24])):
        k=m&~np.isnan(r);b,t=ols((r-rf)[k],np.c_[mk[k],hv[k]]);b0,t0=ols((r-rf)[k],mk[k]);print(nm,p,f'CAPM alpha {b0[0]*12:+.1f} t {t0[0]:+.2f}; with HiVAR-rest factor: alpha {b[0]*12:+.1f} loading {b[2]:+.2f} t {t[2]:+.1f}')
h=N[0][0];ni=g(N[0]);show('heavy issuers Hi 20 (all sizes) - market',ni[:,h.index('Hi 20')]-mk-rf)
