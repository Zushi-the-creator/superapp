import sys,io,contextlib
F='/home/user/superapp/paper_fund/research/odds_fit.py'
sys.argv=[F,'/tmp/claude-0/s/407773499896/scratchpad/odds/a.npz']
s=open(F).read().split("print('OUT OF SAMPLE")[0]
g={'__file__':F,'__name__':'x'};exec(compile(s,F,'exec'),g)
import numpy as np
A,i,Y,v,HZ,LIVE,RU,odds,D,DG=[g[k] for k in 'A i Y v HZ LIVE RU odds D DG'.split()]
mon=D[i].astype('M8[M]').astype(int)
def cl(y,p,m):  # cluster-by-group se of mean(y-p), plus wider blocks
  d=y-p;u,ix=np.unique(m,return_inverse=True);s=np.bincount(ix,d-d.mean());k=len(u);return d.mean(),np.sqrt((s**2).sum()*k/max(k-1,1))/len(d),k
def rep(name,P,h):
  P=np.array(P,float);w,b,f,x,mo,r,dd=P.T;y=f>0
  B=max(1,round(h/21));blk=mo//(5 if h==90 else 1)
  e,se,k=cl(y,w,mo);e2,se2,k2=cl(y,w,blk);eb,sb,_=cl(f>x,b,blk)
  auc=lambda s,t:(lambda o:(o[t].mean()-(t.sum()-1)/2)/(~t).sum())(s.argsort(kind='stable').argsort().astype(float))
  print(f'{name} h{h} n={len(P)} win said {w.mean():.3f} got {y.mean():.3f} gap {e*100:+.1f} se_mon {se*100:.1f}({k}) se_blk {se2*100:.1f}({k2}) | beat said {b.mean():.3f} got {(f>x).mean():.3f} gap {eb*100:+.1f} se {sb*100:.1f} | Brier {np.mean((w-y)**2):.4f} const50 .2500 base {np.mean((y.mean()-y)**2):.4f} AUC {auc(w+np.random.default_rng(0).random(len(w))*1e-9,y):.3f}')
  for lo,hi in((0,.45),(.45,.475),(.475,.5),(.5,.525),(.525,.55),(.55,.575),(.575,1)):
    m=(w>=lo)&(w<hi)
    if m.sum()>=30:
      e,se,k=cl(y[m],w[m],blk[m]);print(f'    {lo:.3f}-{hi:.3f} n={m.sum()} said {w[m].mean()*100:.1f} got {y[m].mean()*100:.1f} gap {e*100:+.1f} se {se*100:.1f} clusters {k}')
def pred(y0,sel,M,h,a):
  odds.M=M;out=[];f=A[:,13+3*a]-.0012;x=A[:,14+3*a]-.001
  for k in LIVE[h]:
    c=A[:,7+RU.index(k)]
    for j in np.flatnonzero(sel&(c>0)&~np.isnan(f)):
      w,b,_=odds.chance(k,v[j],h,danger=DG[j]);out.append((w,b,f[j],x[j],mon[j],RU.index(k),DG[j]))
  return out
g['CORR']=1
M=g['build'](i[Y==2021].min(),2021);print('SPLIT fit<=2020 test 2021-26')
for a,h in enumerate(HZ):rep('split',pred(0,Y>=2021,M,h,a),h)
W={h:[] for h in HZ}
for y in range(2019,2027):
  M=g['build'](i[Y==y].min(),y)
  for a,h in enumerate(HZ):W[h]+=pred(0,Y==y,M,h,a)
print('WALK 2019-26')
for h in HZ:rep('walk',W[h],h)
P=np.array(W[90]);yy=1970+P[:,4]//12
print('h90 by year',[(int(q),round(P[yy==q,0].mean()*100),round((P[yy==q,2]>0).mean()*100)) for q in np.unique(yy)])
for r in LIVE[90]:m=P[:,5]==RU.index(r);print(r,round(P[m,0].mean()*100,1),round((P[m,2]>0).mean()*100,1))
