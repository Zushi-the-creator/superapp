"""python3 -B test_w038.py : applies both patches to a fresh copy of tools/ and checks them on known answers. No network."""
import os,sys,json,csv,shutil,subprocess,copy,importlib.util,numpy as np
H=os.path.dirname(os.path.abspath(__file__));X=H+'/../exe4';SRC='/home/user/superapp/paper_fund/tools'
shutil.rmtree(H+'/t',ignore_errors=True);os.makedirs(H+'/t/paper_fund');shutil.copytree(SRC,H+'/t/paper_fund/tools')
for p in('hurdle','fills'):subprocess.run(['patch','-p1','-s','-i',f'{H}/{p}.patch'],cwd=H+'/t',check=True)
def load(n,f):s=importlib.util.spec_from_file_location(n,f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
new=load('hn',H+'/t/paper_fund/tools/hurdle.py');old=load('ho',H+'/a/paper_fund/tools/hurdle.py');F=load('fi',H+'/t/paper_fund/tools/fills.py')
def rd(c):D=f'{X}/case_{c}/';return json.load(open(D+'portfolio.json')),list(csv.DictReader(open(D+'equity.csv'))),json.load(open(D+'bars.json'))
mx=lambda o,k='risk':max((abs(r[k])*100 for r in o['rounds'] if k in r),default=float('nan'));av=lambda o,k='risk':np.mean([r[k] for r in o['rounds'] if k in r])*100
Z=rd('zero');a=new.analyse(*Z);b=old.analyse(*Z)
print('1 exactly 1.3xSPY: average score, points a round, old|new:',{g:(round(av(b[g]),4),round(av(a[g]),4)) for g in a});assert all(abs(av(a[g]))<.002 for g in a)
for c in('plus5','cost','noise'):
    q=rd(c);n,o=new.analyse(*q),old.analyse(*q);print('  ',c,'old|new',{g:(round(av(o[g]),3),round(av(n[g]),3)) for g in('mix','breakout','switch','monthly')})
# 2 splits: real prices and quantities before the split, restated bars. Each ticker of its own
B=Z[2];cal=[r[0] for r in B['SPY']];I={d:i for i,d in enumerate(cal)}
def book(splits,yld=0.,mul=1.,keep=True,loss=None):
    """breakout with two staggered slots, all money invested. splits={ticker:[(session,ratio)]}; yld=quarterly dividend; returns P,E,B"""
    S=copy.deepcopy(B['SYN']);k=1.;T=[]
    for i,r in enumerate(S):
        if i and i%63==20:
            k*=1-yld
        T.append([r[0],*[v*k for v in r[1:5]],1,r[6]])
    bars={'SPY':B['SPY'],'^IRX':B['^IRX'],'XLK':B['XLK']};nm=('AA','BB')
    f=lambda t,i:np.prod([q for j,q in splits.get(t,[]) if j>i] or [1.])
    for t in nm:bars[t]=[[r[0],*[v/f(t,-1) for v in r[1:5]],1,r[6]] for r in T]
    L=new.Ledger(1e5);TR=[];E=[]
    def tr(d,t,s,q,p,**kw):TR.append(dict(id=len(TR)+1,date=d,sleeve='breakout',ticker=t,side=s,qty=q,price=p,fee=0,**kw));L.do(TR[-1])
    # bars restated by ALL splits (f(-1)); real price on day i = restated x splits still to come... restated = real/f(i) after scaling
    real=lambda t,i,c:T[i][c]/f(t,-1)*f(t,i)
    for i,d in enumerate(cal):
        if not i:continue
        for t in nm:
            q=L.q[('breakout',t)]
            for j,r in splits.get(t,[]):
                if j==i and q>1e-9:tr(d,t,'SPLIT',q*(r-1),0)
            q=L.q[('breakout',t)]
            if yld and i%63==20 and q>1e-9:
                tr(d,t,'DIV',q,real(t,i,1)*yld/(1-yld)*(T[i-1][4]*(1-yld)/T[i][1] if 0 else 1))
        go=[t for t,o in zip(nm,(1,46)) if i==1 or (i>1 and (i-o)%90==0)]
        for t in go:
            q=L.q[('breakout',t)]
            if q>1e-9:tr(d,t,'SELL',q,real(t,i,1))
        owe=new.T({y:v for y,v in L.Y.items() if y<d[:4]})-L.paid
        if owe>.01 and L.cash>=owe:tr(d,'TAX','TAX',1,owe)
        fut=max(0,new.T(L.Y)-L.paid)
        if (go or yld and i%63==20) and L.cash-fut>1:
            m=(L.cash-fut)/len(go or nm)
            for t in go or nm:tr(d,t,'BUY',m/real(t,i,1),real(t,i,1),signal=cal[i-1],exit_due='2099-01-01' if go else None)
        E.append(dict(date=d,breakout=L.cash+sum(q*real(t,i,4) for (_,t),q in L.q.items() if q>1e-9)-max(0,new.T(L.Y)-L.paid)))
    return dict(books=dict(breakout=['breakout']),start_capital=dict(breakout=1e5),trades=TR),E,bars
sp={'AA':[(70,4.),(300,.2),(1000,2.)],'BB':[(70,1.5),(150,3.),(1500,10.)]}
base,spl=book({}),book(sp);n0,n1,o0=new.analyse(*base)['breakout'],new.analyse(*spl)['breakout'],old.analyse(*base)['breakout']
try:o1='old %.3f, worst %.1f'%(av(old.analyse(*spl)['breakout']),mx(old.analyse(*spl)['breakout'],'spy'))
except Exception as e:o1='old crashes '+type(e).__name__
d=max(abs(x[k]-y[k]) for x,y in zip(n0['rounds'],n1['rounds']) for k in('risk','spy','net') if k in x)
print('2 two slots, 6 splits (three after a sale):',len(n1['rounds']),'rounds; score without splits %.4f, with %.4f, largest difference %.1e |'%(av(n0),av(n1),d),o1,'points');assert d<1e-9 and abs(av(n1))<.01
# same but the last split long after the sale of the lot in question is inferred, not booked: count
# 3 New Year
T=new.T;hand=lambda Y:T(Y)
def one(rows,cap=100000,z=None,px=None):
    """one fixed window Oct 2025 -> +90 sessions, SPY flat and ^IRX 0, so the benchmark gains nothing"""
    c=[d for d in cal if d>='2025-08-01'][:200];fl=lambda p:[[d,p(d),p(d),p(d),p(d),1,p(d)] for d in c]
    bars={'SPY':fl(lambda d:100.),'^IRX':fl(lambda d:0.),'AA':fl(px)};P=dict(books=dict(breakout=['s']),start_capital=dict(s=cap),trades=[dict(id=i,sleeve='s',fee=0,date=c[j],ticker=t,side=s,qty=q,price=p,signal='x',exit_due='2099-01-01') for i,(j,t,s,q,p) in enumerate(rows)])
    return P,[dict(date=d,breakout=cap) for d in c],bars,c
rng=np.random.default_rng(0)
def noisy(r):   # equity needs movement in SPY for a beta: only the plain-SPY score is read here
    return r
import warnings;warnings.filterwarnings('ignore')
# round 2 starts at session 91 (Dec 2025): open loss 10,000 and 2,000 dividends in 2025; the loss is realised the day after the start, in 2025; the round ends in 2026 with no gain
px=lambda d:100. if d<'2025-09-01' else 90.
R=[(1,'AA','BUY',1000,100.),(40,'AA','DIV',1000,2.),(92,'AA','SELL',1000,90.)];P,E,BB,c=one(R,px=px);print('  round',c[91],'->',c[181])
def bt(m):r=m.analyse(P,E,BB)['breakout']['rounds'][1];return (r['spy_untaxed']-r['spy']),r
V0=100000-10000+2000-500   # invested money: 2025 dividend tax set aside
for lab,m in(('old',old),('new',new)):
    r=bt(m)[1];print(f"3 {lab}: book gain 0, SPY gain 0 -> benchmark tax ${-(r['spy_untaxed']-r['spy'])*V0:+,.0f}, score ${r['spy']*V0:+,.0f}")
assert abs(bt(new)[1]['spy'])<1e-12
# held over New Year: both owe the same, score 0
P['trades']=P['trades'][:2];r=bt(new)[1];print('  loss still held at the end: score $%+.0f (new)'%(r['spy']*V0));assert abs(r['spy'])<1e-12
# profit in the old year must still be taxed: +10,000 sold in the old year, benchmark 0 -> worth 7,500
P,E,BB,c=one([(1,'AA','BUY',1000,100.),(92,'AA','SELL',1000,110.)],px=lambda d:100. if d<=c[91] else 110.);r=bt(new)[1];print('  book +10,000 realised before New Year, SPY 0: score $%+.0f, must be +7500'%(r['spy']*1e5));assert abs(r['spy']*1e5-7500)<1
# dividends all the way
q=book(sp,yld=.01);print('  1.3xSPY, 1%% dividend a quarter, splits: old %.4f new %.4f, worst round new %.3f'%(av(old.analyse(*book({},yld=.01))['breakout']),av(new.analyse(*q)['breakout']),mx(new.analyse(*q)['breakout'])))
# 4 waiting, independent count from the trades
P,E,BB=Z;XO={r[0]:r for r in BB['XLK']}
TR=[t for t in P['trades'] if t['sleeve']=='switch' and t['ticker']=='XLK'];g=1.;n=0;o=None
for t in TR:
    if t['side']=='BUY':o=t
    elif o:g*=t['price']/o['price'];n+=I[t['date']]-I[o['date']];o=None
if o:g*=XO[cal[-1]][4]/o['price'];n+=len(cal)-I[o['date']]
w=a['switch']['wait'];print('4 waiting: tool',w['sessions'],'sessions %.2f%% before tax; hand'%(w['book']*100),n,'%.2f%%; in XLK'%(g*100-100),w['xlk'],'of',w['of']);assert w['sessions']==n==w['xlk'] and abs(w['book']-(g-1))<.01*g,(w,g)
# 5 fills
exec("import json,numpy as np\n"+(lambda s:s[s.index('def edge'):s.index('tot=')])(open(H+'/../imp_exec/spread.py').read()))
M=json.load(open(H+'/../imp_exec/one.json'));bad=0;n=0
for t,D in M.items():
    for k,m in D.items():
        m=[[i*60,*z[1:]] for i,z in enumerate(m[:31])];tr=dict(id=1,date=k,sleeve='daily',ticker=t,side='BUY',price=m[0][1]*1.0005);r=F.row(tr,m);n+=1;bad+=abs(r[16]-edge(np.array([z[1:6] for z in m[1:30]],float))[1]*1e8)>.06
print('5 fills: rows',n,'len',len(r),'spread differs from the W008 code:',bad);assert not bad and len(r)==18
def rows(v,n=20):return [dict(sleeve='daily',date=f'd{i:02}',ticker=f't{j}',s2_bp2=str(v[i]+(-1)**j*300)) for i in range(n) for j in range(10)]
for v in(np.r_[[90,110]*10],np.r_[[300,340]*10],np.r_[[-900,1500]*10]):print('  ',F.decide(rows(v)))
print('  ',F.decide(rows(np.r_[[300]*19],19)))
for r in new.analyse(*q)['breakout']['rounds']:
    if abs(r.get('risk',0))>.001:print(r['a'],r['z'],{k:round(r[k]*100,3) for k in('risk','risk_pretax')},round(r['beta'],3))
