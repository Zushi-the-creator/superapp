from eng import *
for b in ('monthly','weekly_mom','weekly_panic','daily'):
  for a,e in PER:
    r=lambda v,tx,co:np.array([sim(b,v,a+o,e,tx,co)[0] for o in OFF]); d=r('D',0,1)-r('',0,1); x=r('D',.25,0)-r('',.25,0); tot=r('D',.25,1)-r('',.25,1)
    print(b,str(D[a+1])[:4],'D cost saved before tax',round(np.median(d),2),'min',round(d.min(),2),'| tax deferral alone',round(np.median(x),2),'min',round(x.min(),2),'| both, all starts',np.round(np.sort(tot),2))
    # independent count: share of a basket repeated at the next roll
    k,h,N=BK[b];print('   overlap top10 with next roll',round(np.mean([len(set(L_[k][i][:10])&set(L_[k][i+h][:10]))/10 for i in range(a,e-h)]),2))
