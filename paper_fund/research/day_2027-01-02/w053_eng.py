import numpy as np
Z=np.load('/tmp/claude-0/s/407773499896/scratchpad/res21/rk.npz');D=Z['D'];O=Z['O'];C=Z['C'];X=int(Z['X']);SR=Z['SR'];n=len(D);yr=D.astype('M8[Y]').astype(int)+1970;mo=D.astype('M8[M]').astype(int)
dd=np.array([SR[i]/SR[max(0,i-251):i+1].max()-1 for i in range(n)]);DG=(dd<=-.07)&(dd>-.15);s2=np.array([SR[max(0,i-199):i+1].mean() for i in range(n)]);HALF=~DG&((dd<=-.15)|((SR<s2)&(SR>=.98*s2)))
L_={k:[[int(q) for q in r if q>=0] for r in Z[k]] for k in('mom','brk','mv','rev5','vsd','rnd')}
BK=dict(switch=('mom',90,10),random=('rnd',90,10),breakout=('brk',90,10),mix=('mix',90,5),monthly=('mv',21,10),weekly_mom=('mv',5,10),weekly_panic=('vsd',5,10),daily=('rev5',1,10))
def sim(book,var,i0,e,tax=.25,cost=1,stop=False):
    """signal close i, trades open i+1; everything sold at open e. Returns final value, equity at closes, trades"""
    kind,h,N=BK[book];c=.0005*cost;q={};cb={};core=0.;S=dict(cash=100000.,g=0.,car=0.,unp=0.,nt=0,paid=0.);cnt={};eq=np.full(n,np.nan);sw=book in('switch','random');pk=1e5;dead=False;nh=0
    def fee(t): S['nt']+=1;m=mo[t];cnt[m]=cnt.get(m,0)+1;return cost*(cnt[m]>10)
    def sell(p,t,f=1.):
        a=q[p]*f*O[t,p]*(1-c)-fee(t);b=cb[p]*f;S['cash']+=a;S['g']+=a-b;q[p]*=1-f;cb[p]*=1-f
        if f==1: del q[p],cb[p]
    def buy(p,t,usd):
        if usd<50: return
        a=(usd-fee(t))/(O[t,p]*(1+c));q[p]=q.get(p,0)+a;cb[p]=cb.get(p,0)+usd;S['cash']-=usd
    owed=lambda:S['unp']+tax*max(S['g']+S['car'],0)
    def turn(): x=S['g']+S['car'];S['unp']+=tax*max(x,0);S['car']=min(x,0);S['g']=0.
    def pay():
        if 0<S['unp']<=S['cash']: S['cash']-=S['unp'];S['paid']+=S['unp'];S['unp']=0.
    i=i0;nxt=i0;lab=0.
    if book=='mix': core=40000*(1-c)/O[i0+1,X];lab=20000.;S['cash']-=60000;cc=40000.
    while i<e-1:
        t=i+1
        if yr[t]!=yr[i] and i>i0: turn();pay()
        roll=i>=nxt and not dead
        if sw and roll and list(q)==[X] and not DG[i]: roll=False
        if dead and q: 
            for p in list(q): sell(p,t)
            if core: S['cash']+=core*O[t,X]*(1-c);S['g']+=core*O[t,X]*(1-c)-cc;core=0.
            pay()
        elif roll:
            ow=owed();V=S['cash']+sum(a*O[t,p] for p,a in q.items())-ow
            if sw and not DG[i]: L=[X];NN=1;tg=V
            else:
                k='brk' if kind=='mix' and not DG[i] else 'mom' if kind=='mix' else kind;L=L_[k][i];NN=N;tg=V/N*(.5 if kind=='mix' and HALF[i] else 1)
                nxt=i+h
            keep=[p for p in q if p in L[:NN*(2 if var=='E' else 1)]] if var in('D','E','F') else []
            for p in list(q):
                if p not in keep: sell(p,t)
            keep=sorted(keep,key=L.index)[:NN];new=[p for p in L if p not in keep][:NN-len(keep)]
            if var!='F':
                for p in keep:
                    v=q[p]*O[t,p]
                    if v>tg: sell(p,t,1-tg/v)
            pay()
            W=[(p,tg) for p in new]+([(p,tg-q[p]*O[t,p]) for p in keep if q[p]*O[t,p]<tg-1] if var!='F' else [])
            av=max(0,S['cash']);w=sum(a for _,a in W);f=min(1,av/w) if w else 0
            for p,a in W: buy(p,t,a*f)
        elif var in('A','B','C') and yr[min(i+2,n-1)]!=yr[i] and yr[t]==yr[i] and q and S['g']+S['car']>0 and i<e-3:
            k='brk' if kind=='mix' and not DG[i] else 'mom' if kind=='mix' else kind;Q=[p for p in L_[k][i]]
            for p in list(q):
                if C[i,p]*q[p]<.98*cb[p] and not(p==X and var!='C'):
                    b4=S['cash'];sell(p,t);usd=S['cash']-b4;nh+=1;r=p if var=='C' else X if var=='B' else next((z for z in Q if z not in q and z!=p),X);buy(r,t,usd)
            if var=='C' and core and C[i,X]*core<.98*cc: a=core*O[t,X]*(1-c);S['g']+=a-cc;cc=a;core=a*(1-c)/O[t,X];nh+=1
        eq[t]=S['cash']+lab+core*C[t,X]+sum(a*C[t,p] for p,a in q.items())-owed();pk=max(pk,eq[t])
        if stop and eq[t]<=.5*pk: dead=True
        i+=1
    if yr[e]!=yr[i]: turn()
    for p in list(q): sell(p,e)
    if core: a=core*O[e,X]*(1-c);S['g']+=a-cc;S['cash']+=a
    F=S['cash']+lab-owed();eq[e]=F;return (F/1e5)**(252/(e-i0-1))*100-100,eq,S['nt']/((e-i0)/252),nh
m=int(np.searchsorted(D,np.datetime64('2022-01-01')));PER=[(260,m-1),(m,n-1)];OFF=range(0,99,11)
