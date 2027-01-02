import sys,numpy as np,pickle,warnings;warnings.filterwarnings('ignore')
S='/tmp/claude-0/s/407773499896/scratchpad/';sys.argv=['x',S+'h3/hist.npz'];exec(open('/home/user/superapp/paper_fund/research/books_bt.py').read().split('def stat(r)')[0])
P_=pickle.load(open('p.pkl','rb'));f=lambda w,k:np.median([sim(k,10,90,o,w)[0] for o in range(0,90,10)])
print('repo picks: switch %.1f breakout %.1f'%(f('danger','mom'),f('always','brk')))
print('universe same set', np.mean([len(set(P_[i][0])^set(uni(i)['U'])) for i in range(260,3000,50)]))
base=picks
def picks(kind,i,N,rng):
    u=P_[i];U=u[0];w=C[i-252:i+1,U].astype(float);m=w[-22]/w[0]-1
    ok=np.ones(len(U),bool) if FL=='none' else np.isin(np.arange(len(U)),u[2]) if FL=='both' else C[i,U]>=15
    j=np.flatnonzero(ok);return U[j[np.argsort(-m[j],kind='stable')[:N]]]
for FL in('none','px','both'):print('mine, switch, filters',FL,round(f('danger','x'),1))
# independent look at the filter: forward 21/90-day return of the dropped fifth against the rest, equal weight, all days
for h in(21,90):
    r=[];
    for i in range(355,n-2-h):
        U,hv=P_[i][:2];q=O[i+1+h,U]/O[i+1,U]-1;r.append((i,np.nanmean(q[hv])-np.nanmean(q[~hv])))
    r=np.array(r);y=yr[r[:,0].astype(int)];print(h,'day return, top-variance fifth minus the rest: 16-21 %+.2f, 22-26 %+.2f points a holding'%tuple(r[m_,1].mean()*100 for m_ in(y<2022,y>=2022)))
