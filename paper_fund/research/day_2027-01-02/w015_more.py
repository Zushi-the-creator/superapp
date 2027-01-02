import numpy as np
exec(open('long.py').read().split("if __name__")[0]); offs=range(0,90,10)
med=lambda r:np.median([x[0] for x in r]); S_=lambda r:(round(np.median([stp(x)[0] for x in r]),1),round(np.mean([stp(x)[1] for x in r])*100))
HOOK=inj(1e9,1,-.99,0,np.random.default_rng(0));print('control all die switch',sim('mom',10,90,0,'danger')[0])
HOOK=none;b=sim('mom',10,90,0,'danger');print('XLK taxed',((1+.75*(xlk[-1]/xlk[261]-1))**(252/(n-261))-1)*100,'share of sessions in stocks',sum((z-a).astype(int) for a,z,*_ in b[4])/(D[-1]-D[261]).astype(int),'MDD',round(min(sim('mom',10,90,o,'danger')[1] for o in offs),1))
for fr in(.01,.02,.03,.04,.05,.07,.1):
    r=[]
    for z in range(20): HOOK=inj(fr,1,-.85,0,np.random.default_rng(z));r+=[sim('mom',10,90,o,'danger') for o in offs]
    print('switch failures/yr',fr,'nostop',round(med(r),1),'mean',round(np.mean([x[0] for x in r]),1),'stop med,%',S_(r),'mean with stop',round(np.mean([stp(x)[0] for x in r]),1))
for hc in(.05,.07,.1,.13,.16):
    HOOK=lambda q:(q*(1-hc)**(np.arange(1,len(q)+1)/252)[:,None],np.zeros(q.shape[1],bool));HX=(1-hc)**(90/252);r=[sim('mom',10,90,o,'danger') for o in offs];print('hair',hc,round(med(r),1),S_(r))
HX=1.;HOOK=none;cnt={}
for a,*_ in b[4]:
    i=np.searchsorted(D,a)-1;e=min(i+91,n-1)
    for p in _p('mom',i,10,None): cnt[p]=cnt.get(p,0)+np.nan_to_num(O[e,p]/O[i+1,p],nan=1)-1
top=tuple(sorted(cnt,key=lambda p:-cnt[p])[:10]);r=[sim('mom',10,90,o,'danger',ban=top) for o in offs];print('no10',round(med(r),1),S_(r))
for nm,*p in SC: 
    r=[]
    for z in range(10): HOOK=inj(*p,np.random.default_rng(z));r+=[sim('mom',10,90,o,'danger',ban=top) for o in offs]
    print('no10',nm,round(med(r),1),S_(r))
HOOK=h5;HX=.95**(90/252);r=[sim('mom',10,90,o,'danger',ban=top) for o in offs];print('no10 hair5',round(med(r),1),S_(r));HX=1.;HOOK=none
# switch rewrite, independent, no stop, one tax per calendar year
def mine(off):
    i=260+off;V=1.;inx=False;u=0;cost=0;g=0
    u=(1-.0005)/O[i+1,1 if T[1]=='XLK' else iX];cost=1.;cash=0
    while i<n-2:
        if not DANGER[i]: i+=1;continue
        e=min(i+90,n-2);W=u*O[i+1,iX]*.9995;g+=W-cost
        w=C[i-252:i+1];dv=DV[i-62:i+1].mean(0);dv[[iS,iX]]=np.nan;ok=~np.isnan(w).any(0)&~np.isnan(dv)&~np.isnan(O[i+1]);U=np.flatnonzero(ok);U=U[np.argsort(-dv[U])[:600]];U=U[np.abs(np.diff(np.log(w[:,U]),axis=0)).max(0)<1.4]
        P=U[np.argsort(-w[-22,U]/w[0,U])[:10]];x=O[e+1,P]/O[i+1,P];l=C[e,P]/O[i+1,P];x=np.where(np.isnan(x),np.where(np.isnan(l),1,l),x);G=W*.9995*x.mean()*.9995;g+=G-W
        if yr[e+1]!=yr[i+1] or e==n-2: t=.25*max(g,0);G-=t;g=0 if t else g
        u=G*.9995/O[e+1,iX];cost=G;i=e
    return (u*O[n-1,iX])**(252/(n-1-260-off))*100-100
print('rewrite',round(np.median([mine(o) for o in offs]),1),'engine',28.3)
# dead names
import fast
D2,T2,O2,C2,DV2=fast.load(dead=True);O,C,DV,T=O2,C2,DV2,T2;new=[j for j,t in enumerate(T) if t.startswith('+')]
cache.clear();print('dead added',len(new))
for nm,k,N,w in (('switch','mom',10,'danger'),('breakout','brk',10,'always'),('mom5','mom',5,'always'),('main','main',5,'always')):
    r=[sim(k,N,90,o,w) for o in offs];print(nm,'with dead names: nostop',round(med(r),1),'stop',S_(r))
for k,N in(('mom',10),('brk',10)):
    H_={};
    for i in range(260,n-92):
        if k=='mom' and not DANGER[i]: continue
        for p in _p(k,i,N,None):
            if p in new: H_.setdefault(T[p],[]).append(O[i+91,p]/O[i+1,p]-1)
    print(k,'picks of dead names',{t:(len(v),f'{np.mean(v)*100:+.0f}%',f'min {min(v)*100:+.0f}%') for t,v in H_.items()})
