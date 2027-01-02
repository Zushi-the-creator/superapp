import sys,numpy as np
H='/home/user/superapp/paper_fund/research/books_bt.py'
sys.argv=['x','/tmp/claude-0/s/407773499896/scratchpad/h3/hist.npz']
exec(open(H).read().split('def stat(r)')[0]); _p=picks
def picks(kind,i,N,rng): return _p(('mom' if DANGER[i] else 'brk') if kind=='main' else kind,i,N,rng)
p=xlk;print(D[0],D[-1],'XLK tax end',round(((1+.75*(p[-1]/p[261]-1))**(252/(n-261))-1)*100,1))
def half(r,a,z):return (r[3][z]/r[3][a])**(252/(z-a))*100-100
m=np.searchsorted(D,np.datetime64('2022-01-01'))
for nm,k,N,w in(('main now: B in DANGER, A else','main',5,'always'),('main alt: B in DANGER, XLK else','mom',5,'danger'),('switch','mom',10,'danger'),('breakout10','brk',10,'always')):
    R=[sim(k,N,90,o,w) for o in range(0,90,10)]
    print(nm,'CAGR med',round(np.median([r[0] for r in R]),1),[round(f(r[0] for r in R),1) for f in(min,max)],'worst DD',round(min(r[1] for r in R)),'med DD',round(np.median([r[1] for r in R])),'16-21/22-26',round(np.median([half(r,355,m) for r in R]),1),round(np.median([half(r,m,n-3) for r in R]),1),flush=True)
