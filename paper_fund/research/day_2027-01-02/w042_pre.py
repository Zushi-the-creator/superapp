# per day: 600 names in volume order, drop flag for variance, ordered candidate lists per book. arg: dead
import sys,json,pickle,numpy as np,warnings;warnings.filterwarnings('ignore')
S='/tmp/claude-0/s/407773499896/scratchpad/';k_=json.load(open(S+'lab5/k.json'));dead=len(sys.argv)>1
Z=np.load(S+'h3/hist.npz');D,T,O,C,DV=(Z[k] for k in('dates','tickers','O','C','DV'))
if dead:
    Y=np.load(S+'hist_dead/hist_dead_partial.npz',allow_pickle=True);q=~np.isin(Y['tickers'],T);O,C,DV=(np.hstack([a,Y[z][:,q]]).astype('f4') for a,z in((O,'O'),(C,'C'),(DV,'DV')));T=np.r_[T,Y['tickers'][q]];print('dead added',q.sum())
n=len(D);O=np.where((O>0)&(np.abs(np.log(O/C))<.5),O,np.nan);pc=np.vstack([np.full((1,C.shape[1]),np.nan),C[:-1]]);o_=np.where(np.isnan(O),C,O)
tr=np.maximum(np.maximum(o_,C),pc)-np.minimum(np.minimum(o_,C),pc);out={}
fin=np.cumsum(np.isnan(C),0);dvc=np.cumsum(np.nan_to_num(DV.astype('f8')),0);dvn=np.cumsum(np.isnan(DV),0)
for i in range(260,n-2):
    dv=(dvc[i]-dvc[i-63])/63;dv=np.where((fin[i]-(fin[i-253] if i>252 else 0)>0)|(dvn[i]-dvn[i-63]>0)|np.isnan(O[i+1]),-1,dv);dv[:2]=-1
    U=np.argpartition(-dv,600)[:600];U=U[dv[U]>0];w=C[i-252:i+1,U].astype('f8');L=np.diff(np.log(w),axis=0);g=np.abs(L).max(0)<1.4;U,w,L=U[g],w[:,g],L[:,g]
    atr=tr[i-13:i+1,U].mean(0)/C[i,U]*100*k_;r60=np.diff(w[-61:],axis=0)/w[-61:-1];var=r60.var(0,ddof=1);px=C[i,U];hv=var>np.quantile(var,.8);ok=(atr<15)
    m=w[-22]/w[0]-1;mv=m/L.std(0);o=lambda s,k:(j:=np.flatnonzero(k))[np.argsort(-s[j],kind='stable')]
    out[i]=(U,hv,o(m,ok&(px>=15)),o(mv,ok&(px>=10)),o(atr,ok&(px>=10)&(w[-1]/w[1:].max(0)>=.95)&(w[-1]>w[-50:].mean(0))))
pickle.dump(out,open('pd.pkl' if dead else 'p.pkl','wb'));np.savez('hd.npz' if dead else 'h.npz',O=O,C=C)
v=[x[1].mean() for x in out.values()];print('days',len(out),'pool',np.mean([len(x[0]) for x in out.values()]).round(),'dropped',np.mean(v).round(3))
