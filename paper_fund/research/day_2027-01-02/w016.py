"""DESIGN fixed before running. Offline, cached 8-K 2.02 FILING dates. Signal close i, buy open i+1, sell open i+1+h, 0.05%/side.
NEAR = a 2.02 filing dated 0-7 calendar days after the buy date. Unit: same-signal-day mean(NEAR)-mean(OTHER), averaged per signal month, t over months (+Newey-West lag 4, 90-session overlap).
PRIMARY V1: union of MOM top20 + BRK top20, every session, h=90. V2 MOM only. V3 BRK only. V4 window 1-7. V5 top10 each. V6 h=10.
TAIL: share losing >15% at any close in the first 10 sessions. KEEP needs V1 t>=2 in favour of the veto or a clear tail gain; else unproven/drop."""
import re,json,numpy as np,sys
S='/tmp/claude-0/s/407773499896/scratchpad/'
src=open('/home/user/superapp/paper_fund/research/books_bt.py').read().split('def sim(')[0]
sys.argv=['x',S+'h3/hist.npz']; exec(src)
E={t:np.array(v,'M8[D]') for t,v in json.load(open(S+'imp_news/e.json')).items()}; Dd=D.astype('M8[D]')
a0=np.searchsorted(Dd,np.datetime64('2025-01-02'))-1
R=[];miss=[0,0]
for i in range(a0,n-12):
    pk={k:list(picks(k,i,20,None)) for k in('mom','brk')}
    for p in set(pk['mom'])|set(pk['brk']):
        miss[1]+=1
        if T[p] not in E: miss[0]+=1; continue
        d=Dd[i+1]; g=(E[T[p]]-d).astype(int); g=g[g>=0]; g=g[0] if len(g) else 999
        if g==999 and Dd[-1]-d<np.timedelta64(8,'D'): continue
        o=O[i+1,p]; f=lambda h:(O[i+1+h,p]/o*.9995**2-1) if i+1+h<n else np.nan
        rk=lambda k:pk[k].index(p) if p in pk[k] else 99
        R.append((i,p,g,rk('mom'),rk('brk'),f(90),f(10),np.nanmin(C[i+1:i+11,p])/o-1<-.15))
R=np.array(R,float); M=Dd[R[:,0].astype(int)].astype('M8[M]').astype(int)
print('picks',len(R),'no cached dates',miss,'signals',D[a0],D[n-13],'| lost 90d exits (nan though in range)',int(np.isnan(R[R[:,0]+91<n,5]).sum()))
def run(nm,sel,col,lo=0):
    ok=sel&~np.isnan(R[:,col]); x=R[ok]; m=M[ok]; near=(x[:,2]>=lo)&(x[:,2]<=7); dif={};nn=0;a=[];b=[]
    for i in np.unique(x[:,0]):
        q=x[:,0]==i; u=x[q&near,col]; v=x[q&~near,col]
        if len(u) and len(v): dif.setdefault(m[q][0],[]).append(u.mean()-v.mean()); nn+=len(u); a.append(u.mean()); b.append(v.mean())
    y=np.array([np.mean(dif[k]) for k in sorted(dif)]); k=len(y); e=y-y.mean(); s=(e**2).sum()
    nw=s+2*sum((1-l/5)*(e[l:]*e[:-l]).sum() for l in range(1,min(5,k)))
    print(f'{nm:22} near {np.mean(a)*100:6.2f}% other {np.mean(b)*100:6.2f}% | month diff {y.mean()*100:+6.2f}pp med {np.median(y)*100:+.2f} t {y.mean()/(y.std(ddof=1)/k**.5):+.2f} NW {y.mean()/(nw**.5/k):+.2f} months {k} pos {(y>0).sum()} days {len(a)} near-picks {nn} names {len(set(x[near,1]))}',flush=True)
al=np.ones(len(R),bool); mo=R[:,3]<99; br=R[:,4]<99
run('V1 PRIMARY h90',al,5);run('V2 MOM20',mo,5);run('V3 BRK20',br,5);run('V4 window1-7',al,5,1);run('V5 top10s',(R[:,3]<10)|(R[:,4]<10),5);run('V6 h10',al,6);run('TAIL <-15% in 10s',al,7)
