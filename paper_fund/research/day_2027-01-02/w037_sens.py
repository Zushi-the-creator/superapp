"""Robustness after the main run (counted): zero cost, double cost, block 12, value year 1992, one common window 2014+, hand check of the top group, power."""
import sys; sys.path.insert(0,sys.argv[1]+'/res13'); import w037 as w, numpy as np
def line(lab,C,ok,nb=300):
    pa=w.stats(C-w.rf[:,None],w.x,w.PRE)[0]; a,b,t,s,e=w.stats(C-w.rf[:,None],w.x,w.POST); T,RK=w.boot(C,ok,pa,nb,7); r=np.corrcoef(w.rk(pa[ok]),w.rk(a[ok]))[0,1]; bar=np.quantile(T.max(1),.95)
    print(f'{lab:22} max t {t[ok].max():.2f} {w.name[t.argmax()]:12} bar {bar:.2f} clear {(t>=bar).sum()} BH10 {w.bh(w.p1(t),.1).sum()} | rank {r:+.2f} p {np.mean(RK>=r):.2f}'); return a,t,s,bar
C,ok,_=w.prep(w.V); a,t,s,bar=line('base, seed 7',C,ok)
n=w.POST.sum(0); se=s/n**.5*1200; print('alpha needed for 80%% chance to clear bar: median %.1f%%/yr, best tenth %.1f'%(np.median((bar+.84)*se),np.quantile((bar+.84)*se,.1)))
line('zero cost',w.prep(w.V,0)[0],ok); line('double cost',w.prep(w.V,2)[0],ok)
ninety2=np.array([(f=='VALUE') for f in w.fam]); P0=w.POST.copy(); w.POST=np.where(ninety2,w.yy[:,None]>1992,P0); w.PRE=~w.POST; line('value year 1992',C,ok)
w.POST=np.repeat((w.yy>2013)[:,None],w.G,1); w.PRE=~w.POST; line('all groups 2014+',C,ok); w.POST=P0; w.PRE=~P0
tech=w.V[:,list(w.name).index('Ind12:BusEq')]
for nm in ('VAR:Dec 2','OPxINV:BIG HiOP LoINV','Ind49:Smoke','Ind49:Guns'):
    j=list(w.name).index(nm); m=P0[:,j]; y=(C[:,j]-w.rf)[m]; X=np.c_[np.ones(m.sum()),w.x[m]]; c,*_=np.linalg.lstsq(X,y,rcond=None); e=y-X@c; Q=X*e[:,None]; M=Q.T@Q
    for L in range(1,7): g=Q[L:].T@Q[:-L]; M+=(1-L/7)*(g+g.T)
    I=np.linalg.inv(X.T@X); d=(C[:,j]-tech)[m]; X2=np.c_[X,(tech-w.rf)[m]]; c2=np.linalg.lstsq(X2,y,rcond=None)[0]; raw=(C[:,j]-w.mk)[m]
    cg=lambda q:(np.prod(1+q)**(12/len(q))-1)*100
    print(f'{nm}: hand alpha {c[0]*1200:.2f} t {c[0]/(I@M@I)[0,0]**.5:.2f} | pretax {cg(C[m,j]):.1f} market {cg(w.mk[m]):.1f} tech {cg(tech[m]):.1f} | raw excess t (plain) {raw.mean()/raw.std()*len(raw)**.5:.2f} vs tech {d.mean()/d.std()*len(d)**.5:.2f} | track vol {raw.std()*12**.5*100:.1f} resid vol {e.std()*12**.5*100:.1f} | years to t3.2: raw {(3.2*raw.std()/raw.mean())**2/12:.0f}, alpha {(3.2*e.std()/c[0])**2/12:.0f}, alpha halved {(6.4*e.std()/c[0])**2/12:.0f} | turnover assumed {w.to[j]:.2f}')
