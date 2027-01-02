import sys,re
src=open('/home/user/superapp/paper_fund/research/books_bt.py').read(); src=src[:src.index("offs = range")]
src=src.replace("got = buy * (1 - c) ** 2 * x.mean()","got = buy * (1 - c) ** 2 * x.mean() * (1 - HC * (e - i) / 252)"); assert 'HC *' in src
HC=0.; exec(src)
sm=np.array([sr[max(0,i-199):i+1].mean() for i in range(n)]);D0=DANGER.copy();b=sr<sm
EX={'V0':b&False,'V1':b,'V2':b&(dd>=-.2),'V3':(dd<=-.07)&(dd>=-.2)}
def st(r):
    e=r[3];e=e[~np.isnan(e)];q=e/np.maximum.accumulate(np.maximum(e,1))-1
    if q.min()>-.5:return r[0]
    return (e[np.flatnonzero(q<=-.5)[0]]**(252/(n-262))-1)*100
offs=range(0,90,10);print('XLK taxed once',((1+.75*(xlk[-1]/xlk[261]-1))**(252/(n-261))-1)*100,'SPY',((1+.75*(spy[-1]/spy[261]-1))**(252/(n-261))-1)*100)
R0=None
for v,ex in EX.items():
    DANGER=D0|ex;o=v
    for nm,hc,lg in(('base',0,0),):
        HC=hc;r=[sim('mom',10,90,k,'danger',lag=lg) for k in offs];o+=f' | {nm} med {np.median([x[0] for x in r]):.1f} [{min(x[0] for x in r):.1f}..{max(x[0] for x in r):.1f}] stop {np.median([st(x) for x in r]):.1f} fall {np.median([x[1] for x in r]):.0f}'
        if nm=='base':
            G=[x for x in r[0][4] if x[4]];g=np.array([np.log1p(x[2])-np.log1p(x[3]) for x in G]);e=r[0][3][262:n-3];x=e[1:]/e[:-1]-1;s=spy[263:n-3]/spy[262:n-4]-1
            b_=np.cov(x,s)[0,1]/s.var(ddof=1);o+=f' beta {b_:.2f} rounds {len(r[0][4])} closed {len(g)} gap {g.mean()*100:+.1f} sd {g.std(ddof=1)*100:.0f} t {g.mean()/g.std(ddof=1)*len(g)**.5:.2f}'
            L=[(str(a),round(c*100),round(d*100)) for a,_,c,d,_ in r[0][4]]
    print(v,'rounds/yr',len(r[0][4])/((n-261)/252),'NEED-like (sd/mean)^2',(g.std(ddof=1)/g.mean())**2);0 and print('   ',L,flush=True)
HC=0;rng=np.random.default_rng(1)
for v in('V1','V2'):
    L_=(EX[v]&~D0)[260:];V_=(DANGER:=D0|EX[v],sim('mom',10,90,0,'danger')[0])[1];C_=[]
    for k in rng.integers(200,len(L_)-200,60):DANGER=D0.copy();DANGER[260:]|=np.roll(L_,k);C_.append(sim('mom',10,90,0,'danger')[0])
    print('control',v,round(V_,1),'mean',round(np.mean(C_),1),'beats',np.mean(V_>np.array(C_)))
