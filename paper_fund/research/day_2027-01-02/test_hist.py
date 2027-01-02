import sys,time,numpy as np; from skill import *
Z=np.load('feat.npz'); S={k:Z[k] for k in Z}; t0=time.time(); rng=np.random.default_rng(7); R,XL,SP,cell,vq,dang=(S[k] for k in('R','XL','SP','cell','vq','dang')); nd=len(dang); Hs=(1,5,21,90); COST=.001
# skill-free rules
M=(cell>=0).sum(1); S['SF_random']=np.array([rng.choice(m,10,False) for m in M]); S['SF_cluster']=S['nb']; S['SF_highvol']=np.array([rng.choice(np.flatnonzero(v==4),10,False) for v in vq])
def series(p,j,days): return [(a,)+s+(s[0]-COST-XL[a,j],) for a in days if not np.isnan(XL[a,j]) and (s:=score(R[a,j],p[a],cell[a],rng))]
A=[]
def block(x,h,step):   # se from blocks of one hold
    x=np.asarray(x,float); b=max(1,h//step); g=np.array([x[i:i+b].mean() for i in range(0,len(x)-b+1,b)]); return g.std(ddof=1)/np.sqrt(len(g)),len(g)
print('SKILL-FREE: chance to look good on one basket | P(beat XLK) | pct_all >50 >80 >95 | pct_like >50 >80 >95 || after k independent baskets share with z>1.64 (all, like)')
def run(nm,j,st,days,tag=''):
    q=np.array(series(S[nm],j,days)); z=np.vectorize(lambda u:ND.inv_cdf(min(max(u,.0005),.9995)))(q[:,2:4]); return q,z
for nm,j,st in A:
    q,z=run(nm,j,st,range(0,nd,st)); h=max(1,Hs[j]//st); f=lambda c:' '.join(f'{(q[:,c]>u).mean()*100:3.0f}' for u in(.5,.8,.95)); ks=[]
    for k in(5,10,20):
        w=[z[s:s+k*h:h].sum(0)/k**.5 for s in range(len(z)-(k-1)*h)]; ks.append(f'k={k}: '+(' '.join(f'{u*100:.0f}' for u in(np.array(w)>1.64).mean(0)) if len(w)>50 else '-'))
    print(f'{nm:11} h{Hs[j]:<3} n={len(q)} beatXLK {(q[:,4]>0).mean()*100:.0f}% | {f(2)} | {f(3)} || '+' ; '.join(ks))
print('\nBOOKS, past: P(beat XLK)+-se | mean excess | pct_all, pct_like mean | z mean, sd | baskets for 80% power at z 1.64 / 3.2 | P(one pick is up)',round(time.time()-t0))
main=S['mom'][:,:5]; S['mom5']=main
BK=[('daily','rev5',0,1,0),('weekly_mom','mom_vol',1,1,0),('weekly_panic','volspike_down',1,1,0),('monthly','mom_vol',2,1,0),('breakout','brk',3,2,0),('switch DANGER','mom',3,1,1),('main5 DANGER','mom5',3,1,1),('main5 normal(brk5)','brk',3,2,2),('random all','SF_random',3,2,0),('random DANGER','SF_random',3,1,1),('switch all','mom',3,2,0)]
for b,nm,j,st,mode in BK:
    days=range(0,nd,st) if mode==0 else np.flatnonzero(dang) if mode==1 else np.flatnonzero(~dang)[::st]; 
    if mode==2: S['b5']=S['brk'][:,:5]; nm='b5'
    q,z=run(nm,j,st,days); win=q[:,4]>0; d=q[:,0].astype(int)
    # independent groups: calendar blocks of one hold (at least)
    g=d//max(Hs[j],1); u=np.unique(g); m=lambda x:np.array([x[g==v].mean() for v in u]); se=lambda x:(mm:=m(x)).std(ddof=1)/len(mm)**.5; zl=z[:,1]; mu,sd=zl.mean(),zl.std()
    need=[int(np.ceil(((c+.84*sd)/mu)**2)) if mu>.02 else None for c in(1.64,3.2)]
    up=[]; ut=[]
    for a in d: p=S[nm][a]; r=R[a,j][p[p>=0]]; up.append(np.nanmean(r-COST>0))
    half=S['day'][d]; yr=S['dates'][half].astype('M8[Y]').astype(int)+1970; w=[f'{win[s].mean()*100:.0f}' if s.sum() else '-' for s in(yr<2022,yr>=2022)]
    print(f'{b:19} h{Hs[j]:<2} days {len(q):4} blocks {len(u):4} | {win.mean()*100:.1f}+-{se(win*1.)*100:.1f} (16-21 {w[0]}, 22-26 {w[1]}) | {q[:,4].mean()*100:+.2f} med {np.median(q[:,4])*100:+.2f} | {q[:,2].mean()*100:.0f} {q[:,3].mean()*100:.0f} | {mu:+.2f} t={mu/se(zl):+.1f} sd {sd:.2f} | {need} | up {np.mean(up)*100:.1f}+-{se(np.array(up))*100:.1f}')
print('XLK up 90d',np.nanmean(XL[:-91,3]>0).round(3),'sec',round(time.time()-t0))
