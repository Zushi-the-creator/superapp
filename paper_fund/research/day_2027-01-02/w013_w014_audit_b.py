import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
Z=np.load('/tmp/claude-0/s/407773499896/scratchpad/h3/hist.npz');D,O,C,V=[Z[k] for k in('dates','O','C','DV')];T=list(Z['tickers']);raw=Z['SPYRAW'];n=len(D)
# exits/entries: raw open, else last known close (no name silently dropped)
Cf=pd.DataFrame(C).ffill().values;OO=np.where(O>0,O,Cf);OF=np.where((O>0)&(abs(np.log(O/C))<.5),O,np.nan)
rows=[];miss=[0,0]
for i in range(263,n-2):
    w=C[:i+1][-253:];dv=V[:i+1][-63:].mean(0);dv[:2]=np.nan;ok=~np.isnan(w).any(0)&~np.isnan(dv)
    def go(ok,px,cnt=0):
        u=np.where(ok)[0];u=u[np.argsort(-dv[u])[:600]];l=np.diff(np.log(w[:,u].astype(float)),axis=0);g=abs(l).max(0)<1.4;u,l=u[g],l[:,g]
        F=l[:231];tot=F.sum(0);bd=F.argmax(0);best=F[bd,range(len(u))];wd=l.copy();wd[bd,range(len(u))]=np.nan
        S={'b90':tot,'d90':tot-best,'w90':tot-F.min(0),'b21':np.expm1(tot)/l.std(0),'d21':np.expm1(tot-best)/np.nanstd(wd,0)};r={}
        rng=np.random.default_rng(i);S['x90']=np.where(np.arange(len(u))==rng.choice(np.argsort(-tot)[:10]),-9,tot)
        for k,s in S.items():
            h=int(k[1:]);p=u[np.argsort(-s)[:10]]
            if i+1+h<n:
                q=px[i+1+h,p]/px[i+1,p];r[k]=np.nanmean(q)-1
                if cnt and k=='b90':miss[0]+=np.isnan(OF[i+1+h,p]).sum();miss[1]+=10
        return r
    A=go(ok&~np.isnan(OF[i+1]),OF);B=go(ok,OO,1)
    dd=raw[i]/raw[i-251:i+1].max()-1
    rows.append(dict(i=i,dd=dd,**{'o_'+k:v for k,v in A.items()},**{'c_'+k:v for k,v in B.items()}))
d=pd.DataFrame(rows);m=D.astype('M8[M]').astype(int)[d.i];pos=dict(sel=(d.i+91<np.searchsorted(D,np.datetime64('2022-01-01'))),val=D[d.i]>=np.datetime64('2022-01-01'),all=d.i>0)
G={'any':d.i>0,'DANGER':(d.dd<=-.07)&(d.dd>-.15),'not':~((d.dd<=-.07)&(d.dd>-.15)),'dd<-7':d.dd<=-.07}
for e in('o','c'):
  for k,b in(('d90','b90'),('w90','b90'),('x90','b90'),('d21','b21')):
    x=d[f'{e}_{k}']-d[f'{e}_{b}'];bl=m//(6 if '90' in k else 2)
    for gn,g in G.items():
        if k!='d90' and gn!='any':continue
        s=f'{e} {k}-{b} {gn:6}'
        for pn,p in pos.items():
            z=x[g&p].dropna();y=z.groupby(bl[z.index]).mean();s+=f' | {pn} {z.mean()*1e4:+.0f}bp t {y.mean()/y.std()*len(y)**.5:+.1f} blk {len(y)}'
        print(s)
print('missing 90d exit opens',miss);d.to_pickle('d.pkl')
