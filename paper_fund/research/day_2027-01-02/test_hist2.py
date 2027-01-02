import time; src=open('test_hist.py').read(); exec(src[:src.index("print('SKILL-FREE")]); exec(src[src.index('def run('):src.index('for nm,j,st in A')]); exec(src[src.index('def block'):src.index("print('SKILL")])
for j,st in((0,1),(1,1),(2,1),(3,2)):
    q,z=run('SF_cluster',j,st,range(0,nd,st)); h=max(1,Hs[j]//st); W=z[:,1].std(); o=[]
    for k in(1,5,10,20): w=np.array([z[s:s+k*h:h,1].sum()/k**.5/1.45 for s in range(len(z)-(k-1)*h)]); o.append(f'k={k} {(w>1.64).mean()*100:.1f}%')
    print('cluster h',Hs[j],'sd z like',round(W,2),'| after WIDTH 1.45, z>1.64:',' '.join(o),'| mean percentile >60 after k=5:',round(np.mean([q[s:s+5*h:h,3].mean()>.6 for s in range(len(q)-4*h)])*100),'%')
W=1.45; need=lambda mu,c,sd=W:int(np.ceil(((c*W+.84*sd)/mu)**2))
print('baskets for 80% power if typical percentile is 60/70/80:',{p:(need(ND.inv_cdf(p),1.64),need(ND.inv_cdf(p),3.2)) for p in(.6,.7,.8)})
for b,mu,sd in(('weekly_mom',.11,1.59),('monthly',.21,1.59),('breakout',.24,1.25),('switch',.92,1.35),('switch at half the past edge',.46,1.35),('main5',.75,1.30),('main5 half',.375,1.3)): print(b,need(mu,1.64,sd),need(mu,3.2,sd))
S['mom5']=S['mom'][:,:5]
def up(nm,days,lab):
    U,g=[],[]
    for a in days:
        p=S[nm][a]; r=R[a,3][p[p>=0]]
        if np.isnan(XL[a,3]) or len(r)<5: continue
        U.append((r-COST>0).mean()); g.append(a//90)
    U=np.array(U); g=np.array(g); u=np.unique(g); p=U.mean(); de=U.var()/(p*(1-p)); ex=[(a,np.nanmean(R[a,3][S[nm][a][S[nm][a]>=0]])-COST-XL[a,3]>0) for a in days if not np.isnan(XL[a,3]) and (S[nm][a]>=0).sum()>=5]
    print(f'{lab}: days {len(U)} blocks {len(u)} up {p*100:.1f}% | beat XLK {np.mean([e[1] for e in ex])*100:.1f}% | one basket of up-calls is worth {1/de:.1f} independent calls')
D=np.flatnonzero(dang); N=np.flatnonzero(~dang)
for nm in('SF_random','brk','mom'): up(nm,D,nm+' DANGER'); up(nm,N,nm+' normal')
# entry cohorts as the book really trades in DANGER: 90-day cohorts, all start offsets
for nm in('mom','mom5','SF_random'):
    c=[]; i=0
    while i<nd:
        if dang[i] and not np.isnan(XL[i,3]): p=S[nm][i]; c.append(np.nanmean(R[i,3][p[p>=0]])-COST-XL[i,3]>0); i+=90
        else: i+=1
    print(nm,'real cohorts',len(c),'beat XLK',sum(c))
for p in(.45,.54): d=abs(p-.5); print('Brier: forecasts needed to tell p',p,'from a coin flip, if p is exactly right:',round((2.48*2*d*(p*(1-p))**.5/d**2)**2))
# cross-check random base rate out of period, by exact probabilities of 1,000 baskets
yr=S['dates'][S['day']].astype('M8[Y]').astype(int)+1970; o={}
for a in range(0,nd,5):
    if np.isnan(XL[a,3]): continue
    r=R[a,3]; ok=np.flatnonzero(~np.isnan(r)); o.setdefault(yr[a],[]).append((draw(r,[ok]*10,rng)-COST>XL[a,3]).mean())
print('random basket beats XLK over 90d, by entry year:',{y:round(np.mean(v)*100) for y,v in o.items()},'all',round(np.mean(sum(o.values(),[]))*100,1))
print(round(time.time()-t0),'sec')
