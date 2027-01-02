"""PRE-REGISTERED 2027-01-02 before any result. W026: do winners held 12 or 24 months beat the market after tax?
Sources: Jegadeesh-Titman JF 2001 (winners' edge reverses in months 13-60); Moskowitz-Grinblatt JF Aug 1999 (industry momentum).
LIBRARY LIMIT: every momentum-decile and size x momentum file is re-sorted MONTHLY, so a stock-level 12-24 month hold cannot be built. True holds are possible only with the industry portfolios (delisted included).
RULE: rank 49 value-weighted industries on months -12..-2 (latest month skipped), buy top k equally, let them drift; at the re-pick sell only names that left the list; proceeds split over the new names.
PRIMARY V1: top 5 of 49, hold 12 months. Book started at the first month of each period; 12 (24) re-pick phases, medians over phases.
V2 24 months; V3 top 10, 12 months; V4 top 5, yearly check, a winner is kept while it ranks in the top half; V5 top 3 of 12 broad industries, 12 months. S1-S3: our own data, switch held 180/252/504 (exploration). Total 8.
Costs .05%/side. Tax 25%: gains when realised, each January, losses carried; actual dividends (with minus without dividend files) taxed yearly, offset only by same-year losses; all sold at the end. Market and tech held, same treatment.
SPLIT: 1927-07..1999-08, 1999-09..2026-10, 2015+.
PASS hurdle 1 (market) = after-tax return above market before AND after AND 2015+; t of excess >= 3.2 full; CAPM alpha t >= 2 after publication; return above the market scaled to the same volatility, after and 2015+;
 beats >= 90% of random picks of the same mechanism after publication; V2 and V3 same sign. Hurdle 2 (tech) = after-tax above tech after publication AND above tech at the same volatility. 'Proven' needs both.
DECAY CHECK (no variant): excess over the market of the top 5 in months 1-12, 13-24, 25-36 after the pick."""
import re,sys,numpy as np
D='/tmp/claude-0/s/407773499896/scratchpad/res6/data/'; s=.0005
def load(f,k=7):
    out=[];rows=[]
    for l in open(D+f+'.csv',encoding='latin1'):
        p=[x.strip() for x in l.split(',')]
        if re.fullmatch(r'\d{6}',p[0]) and len(p)>2: rows.append([float(x) for x in p if x!=''])
        elif rows:
            out.append(np.array(rows)); rows=[]
            if len(out)==4: break
    return out
def ret(f): x=load(f); d=x[0][:,0].astype(int); R=x[0][:,1:]/100; R[R<-.99]=np.nan; return d,R,x[2][:,1:]*x[3][:,1:]
d,R49,_=ret('49_Industry_Portfolios'); dx,X49,_=ret('49_Industry_Portfolios_Wout_Div'); d2,R12,W12=ret('12_Industry_Portfolios'); d3,X12,_=ret('12_Industry_Portfolios_Wout_Div'); F=load('F-F_Research_Data_Factors')[0]
assert (d==dx).all() and (d==d2).all() and (d==d3).all() and (F[:,0]==d).all()
mk=(F[:,1]+F[:,4])/100; rf=F[:,4]/100; N=len(d); yr=d//100; Y49=np.clip(R49-X49,0,None); Y12=np.clip(R12-X12,0,None); W12=np.where(W12>0,W12,0); my=(W12*np.nan_to_num(Y12)).sum(1)/W12.sum(1); tech=R12[:,5]; ty=Y12[:,5]
print('dividend yield %/yr market, tech: since 1927',round(my.mean()*1200,2),round(ty.mean()*1200,2),'since 2015',round(my[d>=201501].mean()*1200,2),round(ty[d>=201501].mean()*1200,2))
def sig(R,i):  # known before month i: months i-12..i-2
    q=R[i-12:i-1]; return np.where(np.isnan(q).any(0)|np.isnan(R[i]),-9,np.prod(1+np.nan_to_num(q),0)-1)   # a name without a price in month i cannot be bought
def book(R,Y,a,z,H,ph,pick,tax=.25):
    """value path after costs and tax; pick(i,held)->index array"""
    M=R.shape[1]; c=pick(a,None); v=np.zeros(M);b=np.zeros(M); v[c]=(1-s)/len(c); b[c]=1/len(c); g=dv=car=0.; path=np.empty(z-a); to=0
    for i in range(a,z):
        if i>a:
            if yr[i]!=yr[i-1]:
                lo=max(-g,0); tg=max(max(g,0)+car,0); car=min(max(g,0)+car,0)-max(lo-dv,0); t=tax*(tg+max(dv-lo,0)); g=dv=0.
                if t>0: f=t/(v.sum()*(1-s)); g+=f*(v.sum()*(1-s)-b.sum()); v=v*(1-f); b=b*(1-f)
            if (i-a)%H==ph:
                new=pick(i,np.flatnonzero(v>0)); out=np.setdiff1d(np.flatnonzero(v>0),new); add=np.setdiff1d(new,np.flatnonzero(v>0))
                if len(out) and len(add): p=v[out].sum()*(1-s); g+=p-b[out].sum(); to+=v[out].sum()/v.sum(); v[out]=0;b[out]=0; v[add]=p*(1-s)/len(add); b[add]=p/len(add)
        r=np.nan_to_num(R[i]); y=v*np.nan_to_num(Y[i]); v=v*(1+r); b=b+y; dv+=y.sum(); path[i-a]=v.sum()
    p=v.sum()*(1-s); gg=g+p-b.sum(); lo=max(-gg,0); fin=p-tax*(max(max(gg,0)+car,0)+max(dv-lo,0)); return fin,path,to/((z-a)/12)
def top(R,k): return lambda i,h:np.argsort(-sig(R,i),kind='stable')[:k]
def keep(R,k):
    def f(i,h):
        x=sig(R,i); o=np.argsort(-x,kind='stable'); 
        if h is None: return o[:k]
        rank=np.empty(len(x));rank[o]=np.arange(len(x)); half=(x>-9).sum()/2; st=[j for j in h if rank[j]<half]; return np.array(st+[j for j in o if j not in st][:k-len(st)])
    return f
def rnd(R,k,rg): return lambda i,h:rg.choice(np.flatnonzero(sig(R,i)>-9),k,False)
V={'V1 PRIMARY top5/49 12m':(R49,Y49,12,top(R49,5)),'V2 top5/49 24m':(R49,Y49,24,top(R49,5)),'V3 top10/49 12m':(R49,Y49,12,top(R49,10)),'V4 top5 keep in top half':(R49,Y49,12,keep(R49,5)),'V5 top3/12 12m':(R12,Y12,12,top(R12,3))}
def ols(y,x):
    X=np.c_[np.ones(len(y)),x] if x is not None else np.ones((len(y),1)); b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@b; Q=X*e[:,None]; M=Q.T@Q
    for L in range(1,13): G=Q[L:].T@Q[:-L]; M+=(1-L/13)*(G+G.T)
    I=np.linalg.inv(X.T@X); return b[0]*1200,b[0]/(I@M@I)[0,0]**.5,(b[1] if x is not None else 0)
ann=lambda w,m:(w**(12/m)-1)*100; dd=lambda r:((c:=np.cumprod(1+r))/np.maximum.accumulate(np.r_[1,c])[1:]-1).min()*100; sh=lambda r,q:(r-q).mean()/(r-q).std()*12**.5
if __name__=='__main__':
    ix=lambda x:int(np.searchsorted(d,x)); 
    for nm,a,z in (('FULL',ix(192708),N),('BEFORE',ix(192708),ix(199909)),('AFTER',ix(199909),N),('2015+',ix(201501),N)):
        m=z-a; one=lambda r,y:book(r[:,None],y[:,None],a,z,10**6,-1,lambda i,h:np.array([0]))[0]; am,at=ann(one(mk,my),m),ann(one(tech,ty),m); M,T,q=mk[a:z],tech[a:z],rf[a:z]
        print(f'\n== {nm} {d[a]}-{d[z-1]}: after tax market {am:.1f} (Sharpe {sh(M,q):.2f} fall {dd(M):.0f}) tech {at:.1f} ({sh(T,q):.2f} {dd(T):.0f})',flush=True)
        for k,(R,Y,H,pk) in V.items():
            o=[book(R,Y,a,z,H,p,pk) for p in range(H)]; af=np.array([ann(x[0],m) for x in o]); w=[book(R,Y,a,z,H,p,pk,0.)[1] for p in range(H)]; r=np.mean([np.r_[x[0],x[1:]/x[:-1]]-np.r_[1,np.ones(m-1)] for x in w],0)
            ex=ols(r-M,None);et=ols(r-T,None); al=ols(r-q,M-q); sc=lambda B:ann(np.prod(1+q+(B-q)*(r-q).std()/(B-q).std()),m)
            print(f'{k:26} after tax {np.median(af):5.1f} [{af.min():.1f}..{af.max():.1f}] phases above mkt {np.mean(af>am)*100:.0f}% tech {np.mean(af>at)*100:.0f}% | Sh {sh(r,q):.2f} fall {dd(r):.0f} | t mkt {ex[1]:+.2f} tech {et[1]:+.2f} | alpha {al[0]:+.2f} t {al[1]:+.2f} beta {al[2]:.2f} | pretax {ann(np.prod(1+r),m):.1f} same-risk mkt {sc(M):.1f} tech {sc(T):.1f} | turnover {np.mean([x[2] for x in o]):.2f}',flush=True)
        if nm in('AFTER','2015+'):
            rg=np.random.default_rng(3); x=np.array([ann(book(R49,Y49,a,z,12,j%12,rnd(R49,5,rg))[0],m) for j in range(240)]); pr=np.median([ann(book(R49,Y49,a,z,12,p,top(R49,5))[0],m) for p in range(12)]); print(f'random 5 of 49, 12m: median {np.median(x):.1f}; V1 beats {np.mean(pr>x)*100:.0f}% of 240')
    print('\nDECAY: top 5 minus market, %/yr (t) in months 1-12, 13-24, 25-36 after the pick; overlapping monthly picks')
    for nm,a,z in (('BEFORE',ix(192708),ix(199909)),('AFTER',ix(199909),N),('2015+',ix(201501),N)):
        o=[]
        for lo in (0,12,24):
            e=np.array([np.mean([np.nanmean(R49[i,np.argsort(-sig(R49,i-j),kind='stable')[:5]]) for j in range(lo,lo+12) if i-j>=12+1])-mk[i] for i in range(max(a,50),z)]); y=ols(e,None); o.append(f'{y[0]:+.1f} ({y[1]:+.1f})')
        print(' ',nm,' | '.join(o))
