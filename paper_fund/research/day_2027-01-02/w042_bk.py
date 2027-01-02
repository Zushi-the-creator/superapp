import sys,pickle,numpy as np,warnings,time;warnings.filterwarnings('ignore')
S='/tmp/claude-0/s/407773499896/scratchpad/';bk=sys.argv[1];seeds=int(sys.argv[2]);dead=len(sys.argv)>3
src=open('/home/user/superapp/paper_fund/research/books_bt.py').read().split('def stat(r)')[0];sys.argv=['x',S+'h3/hist.npz'];exec(src)
P_=pickle.load(open('pd.pkl' if dead else 'p.pkl','rb'));z_=np.load('hd.npz' if dead else 'h.npz');O,C=z_['O'],z_['C']
col,h,when,off=dict(switch=(2,90,'danger',range(0,90,10)),breakout=(4,90,'always',range(0,90,10)),monthly=(3,21,'always',(0,2,4,7,9,11,14,16,18)),weekly_mom=(3,5,'always',range(9)))[bk]
MODE=None;rem=[]
def picks(kind,i,N,rng):
    u=P_[i];j=u[col]
    if MODE=='var':rem.append(u[1][j[:N]].mean() if len(j) else 0);j=j[~u[1][j]]
    if MODE=='rnd':b=np.zeros(len(u[0]),bool);b[rng.choice(len(b),int(u[1].sum()),False)]=True;j=j[~b[j]]
    return u[0][j[:N]]
m=np.searchsorted(D,np.datetime64('2022-01-01'))-1;s0=355;e0=n-3
def go(mode,seed=0):
    global MODE;MODE=mode;o=[]
    for a,x in enumerate(off):
        r=sim('x',10,h,x,when,1.,seed*100+a);q=r[3];G=lambda a,b:((q[b]/q[a])**(252/(b-a))-1)*100;dd=lambda a,b:(q[a:b+1]/np.maximum.accumulate(q[a:b+1])-1).min()*100
        o.append((G(s0,m),G(m,e0),dd(s0,m),dd(m,e0),r[0],r[1],np.diff(np.log(q[s0:e0+1])).std()*1587))
    return np.array(o)
t=time.time();a=go(None);b=go('var');med=lambda z:np.round(np.median(z,0),1);g=np.median(b-a,0)
print(bk,'dead' if dead else '','cols: 16-21, 22-26 growth, falls, whole CAGR, whole fall, vol');print('  current ',med(a));print('  filtered',med(b),'| median paired diff',g.round(1),'| starts better',(b>a)[:,:2].sum(0),'| picks removed %.0f%%'%(np.mean(rem)*100))
if seeds:
    R=np.array([np.median(go('rnd',s+1)-a,0) for s in range(seeds)]);print('  random removal diff: median',np.median(R[:,:2],0).round(1),'5-95%',np.percentile(R[:,:2],[5,95],0).round(1).tolist(),'| filter percentile 16-21 %.0f, 22-26 %.0f, whole %.0f'%tuple((R[:,c]<g[c]).mean()*100 for c in(0,1,4)))
print('  sec %.0f'%(time.time()-t),flush=True)
