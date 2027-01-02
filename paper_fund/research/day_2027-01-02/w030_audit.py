import numpy as np,warnings,math;warnings.filterwarnings('ignore')
Z=np.load('/tmp/claude-0/s/407773499896/scratchpad/h3/hist.npz');D=Z['dates'];O,C,V=Z['O'].copy(),Z['C'],Z['DV'];tk=list(Z['tickers']);n=len(D)
O[~((O>0)&(abs(np.log(O/C))<.5))]=np.nan;H=21
ix=[];ex={w:[] for w in(10,60,'r10','r60','c10')};trunc=0;bt={10:[],60:[]};U=[]
rg=np.random.default_rng(0)
nx={10:[],60:[]}
def pick(i,C,V,O=None,future=False):
    ok=np.isfinite(C[i-252:i+1]).all(0)&np.isfinite(V[i-62:i+1]).all(0);ok[:2]=False
    if future: ok&=np.isfinite(O[i])&np.isfinite(O[i+1])
    dv=np.where(ok,V[i-62:i+1].mean(0),-1);u=np.argsort(-dv,kind='stable')[:600]
    u=u[abs(np.diff(np.log(C[i-252:i+1,u]),axis=0)).max(0)<1.4]
    m=C[i-21,u]/C[i-252,u]-1
    return u,u[np.argsort(-m,kind='stable')]
ch=0
for i in range(260,n-1-H):
    u,p=pick(i,C,V,O,True);q=pick(i,C,V)[1]
    ch+=len(set(p[:10])-set(q[:10]))
    f=O[i+1+H]/O[i+1]-1
    for j in u[np.isnan(f[u])]:
        k=C[i+1:i+1+H,j];k=k[np.isfinite(k)];f[j]=k[-1]/O[i+1,j]-1 if len(k) else 0
    b=f[u].mean();ix.append(i);U.append(b)
    for w in(10,60):
        ex[w].append(f[p[:w]].mean()-b);ex['r%d'%w].append(f[rg.choice(u,w,False)].mean()-b)
        g=f[q[:w]];nx[w].append(np.nanmean(g)-b)
    ex['c10'].append(np.sort(f[u])[-10:].mean()-b)
def nw(x,L):
    e=x-x.mean();T=len(x);s=e@e/T
    for l in range(1,L+1): s+=2*(1-l/(L+1))*(e[l:]@e[:-l])/T
    return math.sqrt(s)  # long run sd per day-step
ix=np.array(ix);U=np.array(U);yr=D[ix].astype('M8[Y]').astype(int)+1970
print(D[ix[0]],D[ix[-1]],'picks changed by next-open filter per day',ch/len(ix))
def need(ir,z):return 12*(z/ir)**2 if ir>0 else float('inf')
def line(nm,x):
    x=np.array(x);a=x.mean()*12
    # independent: 21 non-overlapping offsets
    sd=np.sqrt(np.mean([x[o::H].var(ddof=1) for o in range(H)]))*math.sqrt(12)
    l=nw(x,42)*math.sqrt(252)/H; l6=nw(x,126)*math.sqrt(252)/H
    print(f'{nm:10} excess {a*100:+6.1f}%/y noise nonoverlap {sd*100:5.1f} NW42 {l*100:5.1f} NW126 {l6*100:5.1f} IR {a/l:+.2f} t {a/l*math.sqrt(len(x)/252):.2f} months z2.8 {need(a/l,2.8):.0f} z3.2 50% {need(a/l,3.2):.0f} z4.04 80% {need(a/l,4.04):.0f} |net12bp {need((a-.0144)/l,2.8):.0f}')
    return a,l
for k in ex:line(str(k),ex[k])
for w in(10,60):
    line(f'nofilt{w}',nx[w]);x=np.array(ex[w])
    beta=np.cov(x,U)[0,1]/U.var(ddof=1);line(f'expostB{w}',x-beta*U);print('  beta of excess',beta)
    for a,b in((2016,2021),(2022,2027),(2016,2018),(2019,2021),(2022,2024),(2025,2027)):line(f'{w} {a}-{b}',x[(yr>=a)&(yr<=b)])
