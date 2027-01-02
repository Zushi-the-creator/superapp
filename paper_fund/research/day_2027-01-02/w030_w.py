import numpy as np,csv,warnings,time; warnings.filterwarnings('ignore'); t0=time.time()
Z=np.load('/tmp/claude-0/s/407773499896/scratchpad/h3/hist.npz'); D,O,C,DV=(Z[k] for k in('dates','O','C','DV')); T=list(Z['tickers']); n=len(D)
O=np.where((O>0)&(np.abs(np.log(O/C))<.5),O,np.nan)
S=np.zeros(len(T),int); lab={r['ticker']:r['sector'] for r in csv.DictReader(open('/home/user/superapp/paper_fund/snapshots/2027-01-02.csv'))}; names=sorted(set(lab.values())); S=np.array([names.index(lab[t])+1 if t in lab else 0 for t in T])
bad=np.cumsum(np.vstack([np.zeros(len(T)),np.isnan(C)]),0); LC=np.log(C); Cf=C.copy()
R={'mom252':21,'mom252_over_vol':5,'high52':21,'rev5':1,'volspike_down':5}; WD=(10,20,40,60,100); out={k:[] for k in R}; cov=[]
for i in range(260,n-2):
    dv=DV[i-62:i+1].mean(0); dv[[0,1]]=np.nan; ok=(bad[i+1]-bad[i-252]==0)&~np.isnan(dv)&~np.isnan(O[i])&~np.isnan(O[i+1]); dv=np.where(ok,dv,-1)
    U=np.argpartition(-dv,600)[:600]; L=np.diff(LC[i-252:i+1,U],axis=0); k=np.abs(L).max(0)<1.4; U,L=U[k],L[:,k]; w=C[i-252:i+1,U]; c=w[-1]
    m=L.mean(1); mm=m-m.mean(); beta=(mm@L)/(mm@mm); vr=DV[i,U]/DV[i-20:i,U].mean(0); mo=w[-22]/w[0]-1
    s=dict(mom252=mo,mom252_over_vol=mo/L.std(0),high52=c/w[1:].max(0),rev5=1-c/w[-6],volspike_down=np.where(L[-1]<-.02,vr,-9)); cov.append((S[U]>0).mean()); F={}
    for nm,h in R.items():
        if i+1+h>=n: continue
        if h not in F:
            f=O[i+1+h,U]/O[i+1,U]-1
            for j in np.flatnonzero(np.isnan(f)):
                q=C[i+1:i+1+h,U[j]]; q=q[~np.isnan(q)]; f[j]=q[-1]/O[i+1,U[j]]-1 if len(q) else 0
            b=f.mean(); sm=np.array([f[S[U]==g].mean() if g and (S[U]==g).any() else b for g in range(len(names)+1)]); F[h]=(f,b,sm[S[U]])
        f,b,sec=F[h]; x=s[nm]; p=np.argsort(-x,kind='stable')[:100]; p=p[x[p]>-9]; row=[i,len(p)]
        for a in WD:
            q=p[:a]; row+=[f[q].mean()-b,f[q].mean()-beta[q].mean()*b,(f[q]-sec[q]).mean(),beta[q].mean()] if len(q)>=min(a,5) or len(q) else [0,0,0,1]
        out[nm].append(row)
np.savez('w.npz',dates=D,**{k:np.array(v) for k,v in out.items()}); print('label coverage first/last year',np.mean(cov[:250]).round(2),np.mean(cov[-250:]).round(2),'sec',round(time.time()-t0))
