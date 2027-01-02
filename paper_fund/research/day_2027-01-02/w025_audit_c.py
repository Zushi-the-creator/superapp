# hand check of the needed edge: closed-form per-year loop, 15%/yr XLK, 10 years; plus exact fund-tax timing
def need(h,fee,rounds=None,g=.15,Y=10,s=.0005,core=0,TX=.25,pay='jan'):
    tgt=1e5*(1+.75*((1+g)**Y*(1-s)**2-1)) if TX else 1e5*(1+g)**Y*(1-s)**2
    n=rounds or 252/h
    def f(e):
        V=1e5*(1-core);C=1e5*core*(1-s)
        for y in range(Y):
            b=V; G=(1+g)*(1+e); ps=(1-s)**2
            V=V*G*ps**n-fee*n*(1 if y>=0 else 0); V-=TX*max(V-b,0)
        c=C*(1+g)**Y*(1-s); return V+c-TX*(c-1e5*core if core else 0)
    lo,hi=-.2,2
    for _ in range(60):
        m=(lo+hi)/2
        if f(m)<tgt: lo=m
        else: hi=m
    return lo*100
for nm,a in (('daily',(1,20-120/252)),('weekly',(5,20-120/50.4)),('monthly',(21,10)),('90d',(90,10)),('switch 2.6 sells',(0,1,2.6)),('mix active',(90,10))):
    print(nm,[round(need(*a,g=g,Y=Y,core=.4*(nm[:3]=='mix')),1) for g,Y in((.08,10),(.15,5),(.15,10),(.20,10))],'no tax',round(need(*a,TX=0),1),'no fee',round(need(a[0],0,*a[2:]),1))
print('daily turnover cost alone', (1/(.9995**2)**252-1)*100, 'fees $/yr', 252*20-120)
