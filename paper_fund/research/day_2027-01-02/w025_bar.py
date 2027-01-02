"""W025. Needed edge = extra return a year over XLK, before costs and tax, so that a $100k book ends with the same after-tax money as XLK bought once and sold at the end.
No strategy is tested. Fixed first: slippage .05%/side, $1 a trade after 10 free a month, 25% of each calendar year's net gain, losses carried, paid at the book's next sale after the year turns; XLK taxed once at the end
(as the fund does; dividend tax ignored for both). breakout, and revision once snapshots exist: full turnover every 90 sessions. switch/random: XLK -> 10 stocks 90 sessions -> XLK, 1.3 rounds a year (13 in about 10-11 years, experiments.md).
mix: 40% XLK never sold, 60% full turnover every 90 (lab hold is not in rules.md: assumption). Edge for mix shown on the active 60% and on the whole book.
Fee per full turnover event: 20 trades less the free ones."""
import json,numpy as np
s=.0005
FEE={1:20-120/252,5:20-120/50.4,21:20-120/12,42:10.,63:10.,90:10.,126:10.,252:10.,504:10.,'sw':1.}
def sim(R,Y,e,ev,fee,core=0.):
    """R: K x H daily XLK return, Y: year labels K x (H+1), ev: K x H bool (sell+rebuy at the end of day j), e: edge per start"""
    K,H=R.shape; c=np.full(K,core*1e5*(1-s)); cb=core*1e5; v=np.full(K,(1-core)*1e5*(1-s)); b=np.full(K,(1-core)*1e5); gy=np.zeros(K);car=np.zeros(K);owe=np.zeros(K);ed=(1+e)**(1/252)
    for j in range(H):
        t=Y[:,j+1]!=Y[:,j]
        if t.any(): n=gy+car; owe=np.where(t,owe+.25*np.maximum(n,0),owe); car=np.where(t,np.minimum(n,0),car); gy=np.where(t,0,gy)
        v=v*(1+R[:,j])*ed; c=c*(1+R[:,j]); q=ev[:,j]
        if q.any() and j<H-1: p=v*(1-s)-fee/2; gy=np.where(q,gy+p-b,gy); nb=p-owe; v=np.where(q,nb*(1-s)-fee/2,v); b=np.where(q,nb,b); owe=np.where(q,0,owe)
    p=v*(1-s)+c*(1-s); g=gy+car+p-b-cb; return p-owe-.25*np.maximum(g,0)
def hold(R): x=np.prod(1+R,1)*(1-s)**2; return 1e5*(x-.25*np.maximum(x-1,0))
def solve(R,Y,ev,fee,core,target):
    lo=np.full(len(R),-.5);hi=np.full(len(R),1.5)
    for _ in range(22): m=(lo+hi)/2; up=sim(R,Y,m,ev,fee,core)<target; lo=np.where(up,m,lo); hi=np.where(up,hi,m)
    return (lo+hi)/2*100
def evs(h,K,H,rnds=1.3):
    E=np.zeros((K,H),bool)
    if h=='sw':
        per=252/rnds; x=per-90
        while x<H: E[:,int(x)]=1; E[:,min(H-1,int(x)+90)]=1; x+=per
    else: E[:,h-1::h]=1
    return E
B={'daily':(1,0),'weekly (mom, panic)':(5,0),'monthly':(21,0),'breakout, revision':(90,0),'switch, random':('sw',0),'mix (active 60%)':(90,.4)}
def const(r,yrs): H=int(252*yrs); return np.full((1,H),(1+r)**(1/252)-1),(np.arange(H+1)//252)[None]
if __name__=='__main__':
    print('ARITHMETIC needed edge, points a year: XLK 8/15/20% for 1,3,5,10 years')
    for k,(h,co) in B.items():
        o=[]
        for r in (.08,.15,.20):
            o.append(' '.join(f'{solve(*const(r,y),evs(h,1,252*y),FEE[h],co,hold(const(r,y)[0]))[0]:5.1f}' for y in (1,3,5,10)))
        print(f'{k:22}',' | '.join(o))
    print('split at 15%, 10y: with tax 0 the costs alone need:'); 
    for k,(h,co) in B.items():
        R,Y=const(.15,10); ev=evs(h,1,2520); tgt=1e5*np.prod(1+R,1)*(1-s)**2
        g=lambda e: sim(R,np.zeros_like(Y),e,ev,FEE[h],co)  # single tax year: compare pre-tax by grossing up the one final tax
        lo,hi=-.1,1.
        for _ in range(30):
            m=(lo+hi)/2; a=g(np.array([m]))[0]; pre=(a-25000)/.75 if a>1e5 else a
            lo,hi=(m,hi) if pre<tgt[0] else (lo,m)
        print('  ',k,round(lo*100,1))
    print('hold length, whole book, XLK 15%, 5y / 10y:',{h:tuple(round(float(solve(*const(.15,y),evs(h,1,252*y),FEE[h],0,hold(const(.15,y)[0]))[0]),1) for y in (5,10)) for h in (1,5,21,42,63,90,126,252,504)})
    for co in (0,.2,.4,.6,.8): x=solve(*const(.15,10),evs(90,1,2520),FEE[90],co,hold(const(.15,10)[0]))[0]; print(f'  90-day book with {co*100:.0f}% XLK never sold: active part {x:.2f}, whole book about {x*(1-co):.2f}')
    # past edge implied by the measured after-tax return, XLK 22.6% a year, 11 years
    print('PAST implied edge before costs and tax (XLK 22.6%, 11y; XLK after tax',round(float((hold(const(.226,11)[0])[0]/1e5)**(1/11)*100-100),1),'); needed / past / gap')
    for k,h,xs in (('switch','sw',(28.3,28.4)),('breakout',90,(16.1,12.5,7.2)),('monthly',21,(19.2,20.8,7.6)),('weekly_mom',5,(19.1,20.5,7.0)),('weekly_panic',5,(7.2,8.2,-.8)),('daily',1,(-1.5,.8,-3.7)),('random','sw',(12.,))):
        R,Y=const(.226,11); ev=evs(h,1,2772); nd=solve(R,Y,ev,FEE[h],0,hold(R))[0]; print(f'  {k:13} needed {nd:.1f} | past',[(x,round(float(solve(R,Y,ev,FEE[h],0,np.array([1e5*(1+x/100)**11]))[0]),1)) for x in xs])
    # simulation on real XLK, real SPY DANGER closes
    P=json.load(open('px.json')); d=P['XLK']['d']; a=np.array(P['XLK']['a']); sp=dict(zip(P['SPY']['d'],P['SPY']['c'])); sd=P['SPY']['d']; sc=np.array(P['SPY']['c']); dd={sd[i]:sc[i]/sc[max(0,i-251):i+1].max()-1 for i in range(len(sd))}
    ret=a[1:]/a[:-1]-1; yr=np.array([int(x[:4]) for x in d]); dang=np.array([-.15<dd[x]<=-.07 for x in d]); n=len(ret)
    print(f'\nREAL XLK {d[0]}-{d[-1]}, every 21st session as start; book holds XLK itself on its own schedule. median needed edge [10-90%]; after-tax gap with no edge')
    for y in (1,3,5,10):
        H=252*y; st=np.arange(0,n-H,21); R=np.stack([ret[q:q+H] for q in st]); Y=np.stack([yr[q:q+H+1] for q in st]); T=hold(R); med=np.median(np.prod(1+R,1)**(1/y)-1)
        print(f' {y}y, {len(st)} starts, median XLK {med*100:.1f}%')
        for k,(h,co) in B.items():
            if h=='sw':
                ev=np.zeros(R.shape,bool); inb=0
                for w,q in enumerate(st):
                    j=0
                    while j<H-1:
                        if dang[q+j]: ev[w,j]=1; z=min(j+90,H-1); ev[w,z]=1; inb+=z-j; j=z
                        else: j+=1
                ex=f' rounds a year {ev.sum()/2/len(st)/y:.2f}, time in stocks {inb/ev.size*100:.0f}%'
            else: ev=evs(h,len(st),H); ex=''
            x=solve(R,Y,ev,FEE[h],co,T); f=sim(R,Y,np.zeros(len(st)),ev,FEE[h],co); gp=((np.maximum(f,1)/1e5)**(1/y)-(T/1e5)**(1/y))*100; ar=solve(*const(med,y),evs(h,1,H),FEE[h],co,hold(const(med,y)[0]))[0]
            print(f'   {k:22} {np.median(x):5.1f} [{np.percentile(x,10):.1f}..{np.percentile(x,90):.1f}] arithmetic at the same XLK return {ar:.1f} | gap {np.median(gp):+.1f}{ex}',flush=True)
