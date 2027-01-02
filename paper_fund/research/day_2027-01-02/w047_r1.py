from e import *
p=C[:,iX];tx=lambda a:((1+.75*(p[-1]/p[a]-1))**(252/(n-1-a))-1)*100;print('XLK taxed at end',round(tx(261),1),'pre-tax halves',[round(((p[z]/p[a])**(252/(z-a))-1)*100,1) for a,z in((341,m-1),(m-1,n-1))],'DANGER days',DG[261:].mean().round(2),'half days',HF[261:].mean().round(2))
RR={}
for d in(False,True):
    l=' +27 dead' if d else ''
    for st in(0,.5):
        for a in(0,1):RR[d,st,a]=line(f'main {"XLK" if a else "now"}{l} stop {st}',[book(a,o,dead=d,stop=st) for o in off])
for a in(0,1):RR['mix',a]=line(f'WHOLE MIX 40/40/20 {"XLK" if a else "now"} +dead stop .5',[book(a,o,core=.4,lab=.2,main0=.4) for o in off])
RR['sw']=line('switch book 10 names +dead',[book(1,o,ns=10) for o in off])
RR['br']=line('breakout book 10 +dead',[book(0,o,ns=10,brkonly=True) for o in off])
def mon(r):
    e=r['eq'];g=np.flatnonzero(np.isfinite(e));mo=D[g].astype('M8[M]').astype(int);la=np.r_[np.flatnonzero(np.diff(mo)),len(g)-1];return {int(mo[j]):e[g[j]] for j in la}
def rets(r):q=mon(r);k=sorted(q);return {b:q[b]/q[a]-1 for a,b in zip(k,k[1:])}
xm={};g=np.arange(n);mo=D.astype('M8[M]').astype(int);la=np.r_[np.flatnonzero(np.diff(mo)),n-1];xm={int(mo[b]):p[b]/p[a]-1 for a,b in zip(la,la[1:])}
def cc(A,Bk,ex=True):
    o=[]
    for a,b in zip(A,Bk):
        x,y=rets(a),rets(b);k=[z for z in x if z in y and z in xm];o.append(np.corrcoef([x[z]-ex*xm[z] for z in k],[y[z]-ex*xm[z] for z in k])[0,1])
    return round(float(np.median(o)),2)
noS={k:[book(*v[0],o,**v[1],stop=0) for o in off] for k,v in dict(now=((0,),{}),alt=((1,),{}),sw=((1,),dict(ns=10)),br=((0,),dict(ns=10,brkonly=True))).items()}
print('corr of monthly excess over XLK, no stop: alt~switch',cc(noS['alt'],noS['sw']),'now~switch',cc(noS['now'],noS['sw']),'now~breakout',cc(noS['now'],noS['br']),'alt~breakout',cc(noS['alt'],noS['br']))
ov=[]
for a,s in zip(noS['alt'],noS['sw']):
    A={(t,j) for t,j,_ in a['ent']};S={(t,j) for t,j,_ in s['ent']};ov.append(len(A&S)/len(A))
print('share of alt purchases that switch buys the same day',np.round(ov,2),'entry days per alt run',[len({t for t,*_ in a['ent']}) for a in noS['alt']],'buys by rule, now',[sum(k=='mom' for *_,k in a['ent'])/len(a['ent']) for a in noS['now']][:3])
# paired monthly gain t
for z in(0,4,8):
    x,y=rets(noS['alt'][z]),rets(noS['now'][z]);k=sorted(x);d=np.array([x[q]-y[q] for q in k]);e=d-d.mean();N=len(d);v=e@e/N
    for l in range(1,7):v+=2*(1-l/7)*(e[l:]@e[:-l])/N
    print('start',z,'gain a year, arithmetic %.1f pts t %.2f (%d months)'%(d.mean()*1200,d.mean()/np.sqrt(v/N),N))
