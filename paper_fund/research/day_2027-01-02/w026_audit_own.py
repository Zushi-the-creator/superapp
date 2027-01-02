import csv,numpy as np
D='/tmp/claude-0/s/407773499896/scratchpad/res6/data/'
def sec(f,n=0):
    o={};c=-1;prev=False
    for p in csv.reader(open(D+f,encoding='latin1')):
        k=p[0].strip() if p else ''; ok=k.isdigit() and len(k)==6
        if ok and not prev:c+=1
        prev=ok
        if ok and c==n:o[int(k)]=[float(x) for x in p[1:] if x.strip()]
        if c>n:break
    return o
T,X=sec('49_Industry_Portfolios.csv'),sec('49_Industry_Portfolios_Wout_Div.csv');F=sec('F-F_Research_Data_Factors.csv')
d=sorted(T);R=np.array([T[k] for k in d]);P=np.array([X[k] for k in d])
bad=(R<=-99)|(P<=-99);print('missing cells',bad.sum(),'after 199909',bad[d.index(199909)-12:].sum(),'last missing',d[np.where(bad.any(1))[0].max()],'other odd min',R[~bad].min())
R=R/100;P=P/100;R[bad]=np.nan;P[bad]=np.nan
mk=np.array([(F[k][0]+F[k][3])/100 for k in d])
def pick(i,k=5,hist=None,skip=1):
    # only rows before i; eligible if all 11 months valid
    H=R[:i] if hist is None else hist
    w=H[len(H)-12:len(H)-1] if skip==1 else H[len(H)-12:]
    g=np.exp(np.log1p(w).sum(0)); g[np.isnan(g)]=-np.inf
    return list(np.argsort(-g,kind='stable')[:k])
rg=np.random.default_rng(1);ok=0
import sys;sys.argv=['x'];sys.path.insert(0,'/home/user/superapp/paper_fund/research/day_2027-01-02');sys.dont_write_bytecode=True
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): import w026_hold as W
S=rg.integers(20,len(d),60)
for i in S: ok+=set(W.top(W.R49,5)(i,None))==set(pick(i,hist=R[:i].copy()))
print('same picks truncated',ok,'/ 60; all months', sum(set(W.top(W.R49,5)(i,None))==set(pick(i)) for i in range(13,len(d))),'/',len(d)-13)
def run(a,z,H,ph,pf,mode='drift',c=.0005,tx=.25):
    # lots as dict name->[value,basis]; cash pots handled explicitly
    L={j:[(1-c)/5,1/5] for j in pf(a)};G=0;dv=0;CF=0;path=[]
    def tax():
        nonlocal G,dv,CF
        net=G
        if net>=0: 
            use=min(net,CF);CF-=use;t=tx*(net-use+dv)
        else:
            use=min(-net,dv);CF+=-net-use;t=tx*(dv-use)
        G=dv=0;return t
    for i in range(a,z):
        if i>a and d[i]%100==1:
            t=tax();V=sum(v[0] for v in L.values())
            if t>0:
                q=t/(V*(1-c))
                for v in L.values():G+=q*(v[0]*(1-c)-v[1]);v[0]*=1-q;v[1]*=1-q
        if i>a and (i-a)%H==ph:
            new=pf(i);out=[j for j in L if j not in new];add=[j for j in new if j not in L];p=0
            for j in out:v=L.pop(j);p+=v[0]*(1-c);G+=v[0]*(1-c)-v[1]
            for j in add:L[j]=[p/len(add)*(1-c),p/len(add)]
        for j,v in L.items():
            r,x=R[i,j],P[i,j]
            if r!=r:continue
            y=max(r-x,0)*v[0];v[0]*=1+r;v[1]+=y;dv+=y
        path.append(sum(v[0] for v in L.values()))
    for v in L.values():G+=v[0]*(1-c)-v[1]
    V=sum(v[0] for v in L.values())*(1-c);return ((V-tax())**(12/(z-a))-1)*100
N=len(d)
def rep(nm,a,z,H,pf,**k):
    o=[run(a,z,H,p,pf,**k) for p in range(H)];print(f'{nm:30} {np.median(o):.2f} [{min(o):.1f}..{max(o):.1f}]',flush=True)
for nm,s,e in(('full',192708,N),('before',192708,d.index(199909)),('after',199909,N),('2015+',201501,N)):
    rep(nm+' 12m',d.index(s),e,12,pick); rep(nm+' 24m',d.index(s),e,24,pick)
a=d.index(199909)
rep('after no skip -12..-1',a,N,12,lambda i:pick(i,skip=0));rep('after one month later',a,N,12,lambda i:pick(i-1));rep('after top10-ish cost x4',a,N,12,pick,c=.002);rep('after no tax',a,N,12,pick,tx=0)
def cheat(i):
    g=np.nan_to_num(np.prod(1+R[i:i+12],0));return list(np.argsort(-g)[:5])
rep('cheat next 12m',a,N,12,cheat)
