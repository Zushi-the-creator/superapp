import sys; sys.path.insert(0,'/home/user/superapp/paper_fund/research'); sys.dont_write_bytecode=True
from century import *
from multiprocessing import set_start_method
sma=np.array([W[max(0,i-199):i+1].mean() for i in range(n)]); dng=(dd<=-.07)&(dd>-.15); b200=W<sma
EX={'V0':np.zeros(n,bool),'V1':b200,'V2':b200&(dd>=-.20),'V3':(dd<=-.07)&(dd>=-.20)}
H=90; c=.0005
def sim(trig,alt,a,z,stop=False,lag=0,want=False):
    """French closes: signal i, in the new holding from close i+1+lag"""
    V=B=1.;gy=0.;r=np.zeros(z-a);i=a;st=a;inn=False;ev=[];nx=np.flatnonzero(trig[:z])
    while True:
        k=np.searchsorted(nx,i)
        if k==len(nx) or nx[k]+2+lag>=z: break
        s=nx[k]+2+lag;e=min(s+H,z);ev.append((s,e));i=e-2-lag if e<z else z
        if e>=z:break
    on=np.zeros(z-a,bool)
    for s,e in ev:on[s-a:e-a]=1
    x=np.where(on,alt[a:z],tech[a:z]); sell={s-a for s,_ in ev}|{e-a for _,e in ev if e<z}
    marks=sorted(sell|set((np.flatnonzero(np.diff(yr[a:z]))+1).tolist())|{z-a}); p=0;eq=np.empty(z-a)
    for q in marks:
        g=np.cumprod(1+x[p:q]); eq[p:q]=V*g; V=eq[q-1]
        if q in sell: V*=(1-c)**2; gy+=V-B;B=V
        if q==z-a or yr[a+q]!=yr[a+q-1]:
            if q==z-a: gy+=V-B
            t=.25*max(gy,0)
            if gy>0: gy=0.
            f=t/V; V-=t;B*=1-f
        p=q
    dr=eq/np.maximum.accumulate(np.maximum(eq,1))-1
    if stop and dr.min()<=-.5: j=dr.argmin() if 0 else np.flatnonzero(dr<=-.5)[0]; eq[j:]=eq[j];V=eq[j]
    R=(V**(252/(z-a))*100-100,dr.min()*100)
    return (*R,eq,on,ev) if want else R
P=[('64-94',a0,m),('95-26',m,n)]; OF=range(0,81,10)
def med(t,alt,a,z,**k): q=[sim(t,alt,a+o,z,**k) for o in OF]; return np.median([x[0] for x in q]),np.median([x[1] for x in q])
if __name__=='__main__':
    print(D[a0],D[m],D[-1]); 
    for nm,a,z in P: print(nm,'market held/tech held',[np.round(net(x,0,a,z,True),2) for x in(mk,tech)])
    for an,alt in(('LARGE',bigmom),('ALL',mom)):
        for v,ex in EX.items():
            t=dng|ex;o=f'{an} {v} '
            for nm,a,z in P:
                R=sim(t,alt,a,z,want=True);R0=sim(dng,alt,a,z,want=True);r=np.where(R[3],alt[a:z],tech[a:z]);r0=np.where(R0[3],alt[a:z],tech[a:z])
                lg=lambda R:np.diff(np.log(R[2]),prepend=0);d=lg(R)-lg(R0);k=len(d)//63;s=d[:k*63].reshape(k,63).sum(1);tt=s.mean()/s.std(ddof=1)*k**.5 if v!='V0' else 0
                xm=mk[a:z]-rf[a:z];be=np.cov(r-rf[a:z],xm)[0,1]/xm.var(ddof=1);bm=np.zeros(n);bm[a:z]=rf[a:z]+be*xm
                # rounds: momentum minus tech per round
                q=np.array([np.log1p(alt[s:e]).sum()-np.log1p(tech[s:e]).sum() for s,e in R[4] if e-s==H]);qm=np.array([np.log1p(alt[s:e]).sum()-np.log1p(mk[s:e]).sum() for s,e in R[4] if e-s==H])
                o+=f'|| {nm} med {med(t,alt,a,z)[0]:.1f}% fall {med(t,alt,a,z)[1]:.0f} stop {med(t,alt,a,z,stop=True)[0]:.1f} late {med(t,alt,a,z,lag=1)[0]:.1f} t_vs_V0 {tt:+.2f} beta {be:.2f} mix {net(bm,0,a,z)[0]:.1f} rounds {len(R[4])} ({len(R[4])/((z-a)/252):.2f}/y) time {R[3].mean()*100:.0f}% perround-tech {q.mean()*100:+.1f} sd {q.std(ddof=1)*100:.0f} t {q.mean()/q.std(ddof=1)*len(q)**.5:.2f} -mkt {qm.mean()*100:+.1f} t {qm.mean()/qm.std(ddof=1)*len(qm)**.5:.2f} '
            print(o,flush=True)
    # where added days sit: fwd gap by state, momentum-tech per 90 days, daily state -> next-day gap
    print('daily large mom minus tech / minus mkt, %/yr by prior state')
    g=bigmom-tech;g2=bigmom-mk
    for nm,s in(('DANGER',dng),('<200 not DANGER',b200&~dng),('<200, fall<7',b200&(dd>-.07)),('<200, fall15-20',b200&(dd<=-.15)&(dd>=-.2)),('<200 fall>20',b200&(dd<-.2)),('above 200, fall<7',~b200&(dd>-.07))):
        print(nm,*[f'{p}: {s[a:z].mean()*100:.0f}% of days {g[a+2:z][s[a:z-2]].mean()*25200:+.1f} / {g2[a+2:z][s[a:z-2]].mean()*25200:+.1f}' for p,a,z in P])
    rng=np.random.default_rng(1)
    for v in('V1','V2','V3'):
        for nm,a,z in P:
            L=(EX[v]&~dng)[a:z];V=sim(dng|EX[v],bigmom,a,z)[0];C=[]
            for k in rng.integers(300,z-a-300,300): t=dng.copy();t[a:z]|=np.roll(L,k);C.append(sim(t,bigmom,a,z)[0])
            print(f'control {v} {nm}: {V:.2f} vs shifted mean {np.mean(C):.2f}, beats {np.mean(V>np.array(C))*100:.0f}%',flush=True)
