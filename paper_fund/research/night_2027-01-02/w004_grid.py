import sys; sys.path.insert(0,'/tmp/claude-0/s/407773499896/scratchpad/imp_lab')
from eng import *
M,X=paths(P); TAB={}
e=[book(M,X,1,260+o,n-1) for o in range(H)];u=[st(book(M,X,1,260+o,n-1,stop=False)[0]) for o in range(H)]
print('sanity K=1 full 2016-26: no stop %.1f%% [%.1f..%.1f] MDD %.0f | stop %.1f%% hit %d/21  (published 19.2 [11.0..24.7] MDD67; stop 7.6)'%(np.median([a[0] for a in u]),min(a[0] for a in u),max(a[0] for a in u),np.median([a[2] for a in u]),np.median([st(a[0])[0] for a in e]),sum(a[1] for a in e)))
for p,w in PER.items():
    print(p,D[w[0]],D[w[1]],'| K  CAGRmed [min max] sdStart Sharpe worstfall stopped | no-stop CAGR fall | XLK eqrisk CAGR Sharpe lev | starts beating it')
    for K in KS:
        a=run(M,X,K,w);TAB[p,K]=(np.median(a[:,0]),a[:,0].std(),np.median(a[:,1]),np.median(a[:,0]-a[:,4]),a[:,0].min())
        print(f'{K:3} {np.median(a[:,0]):5.1f} [{a[:,0].min():5.1f} {a[:,0].max():5.1f}] {a[:,0].std():4.1f} {np.median(a[:,1]):5.2f} {np.median(a[:,2]):4.0f} {int(a[:,3].sum()):2}/21 | {np.median(a[:,7]):5.1f} sd {a[:,7].std():.1f} {np.median(a[:,8]):4.0f} | {np.median(a[:,4]):5.1f} {np.median(a[:,5]):5.2f} {np.median(a[:,6]):.2f}x | {int((a[:,0]>a[:,4]).sum())}')
p1,p2=PER;b=max(KS,key=lambda K:TAB[p1,K][2]);k=KS.index(b);nb=KS[max(0,k-1):k+2];print('chosen on 2016-21:',b,'neighbourhood',nb)
for p in PER: print(p,'neighbour median CAGR, sdStart, Sharpe, gap to XLK, worst start',np.round(np.median([TAB[p,K] for K in nb],0),2),'| K=1',np.round(TAB[p,1],2))
rk=lambda v:np.argsort(np.argsort(v))
for c,nm in ((2,'Sharpe'),(0,'CAGR'),(1,'sdStart')):print('rank corr selection/validation',nm,round(np.corrcoef(rk([TAB[p1,K][c] for K in KS]),rk([TAB[p2,K][c] for K in KS]))[0,1],2))
