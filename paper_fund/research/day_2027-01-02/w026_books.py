import numpy as np,re
s=open('/home/user/superapp/paper_fund/research/books_bt.py').read().split('def stat(r)')[0].replace('sys.argv[1]',"'/tmp/claude-0/s/407773499896/scratchpad/h3/hist.npz'")
exec(s); offs=range(0,90,10)
tx=lambda p:((1+.75*(p[-1]/p[261]-1))**(252/(n-261))-1)*100; print('held, taxed at end: XLK',round(tx(xlk),1),'SPY',round(tx(spy),1))
iS=list(T).index('SPY'); iK=iX
def run(nm,kind,N,h,when,base):
    global iX
    iX=base; R=[sim(kind,N,h,o,when,1.) for o in offs]; eq=R[0][3]; k=np.flatnonzero(~np.isnan(eq)); ms=k[::21]; e=np.diff(np.log(eq[ms])); out=[]
    for b in (xlk,spy):
        m=np.diff(np.log(b[ms])); d=e-m; q=len(d)//3; B3=d[:q*3].reshape(q,3).sum(1); be=np.cov(e,m)[0,1]/m.var(ddof=1); a=(e-be*m)[:q*3].reshape(q,3).sum(1); out.append((d.mean()*1200,B3.mean()/B3.std(ddof=1)*q**.5,be,a.mean()/a.std(ddof=1)*q**.5))
    c=[a[0] for a in R]; print(f'{nm:26} after tax {np.median(c):.1f}% fall {np.median([a[1] for a in R]):.0f}% | vs XLK {out[0][0]:+.1f}/y t {out[0][1]:.2f} | vs SPY {out[1][0]:+.1f}/y t {out[1][1]:.2f} beta {out[1][2]:.2f} alpha t {out[1][3]:.2f}')
run('switch, waits in XLK','mom',10,90,'danger',iK); run('switch, waits in SPY','mom',10,90,'danger',iS)
run('momentum 10 always','mom',10,90,'always',iK); run('breakout','brk',10,90,'always',iK)
