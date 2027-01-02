import sys;S='/tmp/claude-0/s/407773499896/scratchpad';sys.argv=['x',S];sys.path.insert(0,S+'/res13')
import w037 as w,numpy as np
for nm,mult in(('zero cost',0),('assumed',1)):
    C,ok,_=w.prep(w.V,mult);a,b,t,s,e=w.stats(C-w.rf[:,None],w.x,w.POST);pa=w.stats(C-w.rf[:,None],w.x,w.PRE)[0]
    for sd in(11,12):
        T,_=w.boot(C,ok,pa,1000,sd);m=T.max(1);l=T.min(1);print(nm,'seed',sd,'max t %.2f bar %.2f p %.3f | min t %.2f (%s) bar %.2f p %.3f'%(t.max(),np.quantile(m,.95),np.mean(m>=t.max()),t.min(),w.name[t.argmin()],np.quantile(l,.05),np.mean(l<=t.min())),flush=True)
        cl=[(w.name[j],round(a[j]*1200,1),round(t[j],2)) for j in np.argsort(t)[:8]]
    print(cl,'BH10 low side',w.bh(w.p1(-t),.1).sum(),'| joint count t<-2',(t<-2).sum(),'luck p %.3f'%np.mean((T<-2).sum(1)>=(t<-2).sum()),'t>2',(t>2).sum(),'p %.3f'%np.mean((T>2).sum(1)>=(t>2).sum()),'mean t %.2f p(hi) %.2f'%(t.mean(),np.mean(T.mean(1)>=t.mean())))
    nz=[j for j in range(w.G) if w.fam[j] not in('Ind12','Ind49')]
    print('drop industries: max %.2f p %.3f bar %.2f'%(t[nz].max(),np.mean(T[:,nz].max(1)>=t[nz].max()),np.quantile(T[:,nz].max(1),.95)))
    for k in('MExVAR:ME5 VAR5','MExVAR:BIG HiVAR'):
        if k in w.name:j=list(w.name).index(k);print(k,a[j]*1200,t[j])
