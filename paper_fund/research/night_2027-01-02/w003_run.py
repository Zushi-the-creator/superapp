from w003_ab import *
import time;T0=time.time()
ix=lambda s:int(np.searchsorted(days,np.datetime64(s)))
C=P['XLK'][:,1]
def rep(name,e,fv,to,dead,a,b,quiet=0,**kw):
    s=stats(e,fv,RF[a:b]);o=f"{name:38} {days[a]}..{days[b-1]} aftertax {s['cagr']:5.1f}% vol {s['vol']:4.1f} Sh {s['sh']:.2f} dd {s['dd']:4.0f} turn {to:4.1f}{' STOPPED' if dead else ''}"
    out={}
    for t in('XLK','SPY','QQQ'):
        k,q=match(P[t],s['vol'],RF,yr,a,b,stop=9,**kw);tt=tb(s['r'],q['r']);o+=f" | {t}@k{k:.2f} {q['cagr']:5.1f}% dd {q['dd']:.0f} diff {s['cagr']-q['cagr']:+.1f} t{tt:+.1f}";out[t]=(s['cagr']-q['cagr'],tt)
    b0=hold(P['XLK'],1.,RF,yr,a,b,stop=9);sb=stats(b0[0],b0[1],RF[a:b]);al_=alpha(s['r']-RF[a:b],sb['r']-RF[a:b])
    if not quiet: print(o,f"| alpha {al_[0]:+.1f}%/y t{al_[1]:+.1f} beta {al_[2]:.2f}",flush=True)
    return out,s
sel,fin,end=ix('2000-01-03'),ix('2015-01-02'),N
print('BENCH');
for t in('XLK','SPY','QQQ'):
    for a,b in((sel,fin),(ix('2006-01-03'),fin),(fin,end)):
        q=hold(P[t],1.,RF,yr,a,b,stop=9);s=stats(q[0],q[1],RF[a:b]);print(t,days[a],days[b-1],f"aftertax {s['cagr']:.1f} vol {s['vol']:.1f} Sh {s['sh']:.2f} dd {s['dd']:.0f}{' stopped' if q[3] else ''}")
def grid(G,wf,O,Cm,a):
    S={};Ws={}
    for g in G:
        W=Ws[g]=wf(g);r=sim(O,Cm,W,RF,yr,a,fin);S[g]=stats(r[0],r[1],RF[a:fin])
    sc={g:np.median([S[q]['sh'] for q in nb(G,g)]) for g in G};pk=max(G,key=lambda g:sc[g]);return S,Ws,sc,pk
def after(tag,G,Ws,S,pk,O,Cm,a):
    print('PICK',tag,pk)
    for x,y in((a,fin),(fin,end)):
        for kw,nm in(({}, 'pick'),(dict(cost=.001),'double cost'),(dict(lag=1),'1 day late')): r=sim(O,Cm,Ws[pk],RF,yr,x,y,**kw);o=rep(tag+' '+nm,*r,x,y)
    h=[]
    st=list(range(fin,fin+252,4))
    for q in st:
        r=sim(O,Cm,Ws[pk],RF,yr,q,end);h.append(rep('',*r,q,end,quiet=1)[0]['XLK'][0])
    print(f'start days {len(st)}: diff vs equal-risk XLK median {np.median(h):+.1f} range {min(h):+.1f}..{max(h):+.1f}, positive {np.mean(np.array(h)>0)*100:.0f}%')
    F=[]
    for g in G:
        r=sim(O,Cm,Ws[g],RF,yr,fin,end);o,s=rep('',*r,fin,end,quiet=1);F.append((S[g]['sh'],s['sh'],o['XLK'][0],o['XLK'][1]));print(' ',g,f"select Sh {S[g]['sh']:.2f} final Sh {s['sh']:.2f} aftertax {s['cagr']:.1f} diffXLK {o['XLK'][0]:+.1f} t{o['XLK'][1]:+.1f}")
    F=np.array(F);print(f'  grid: final diff>0 in {(F[:,2]>0).sum()} of {len(F)}, corr select/final Sharpe {np.corrcoef(F[:,0],F[:,1])[0,1]:+.2f}')
if 'A' in sys.argv[1]:
    O,Cm=P['XLK'][:,:1],P['XLK'][:,1:2]
    S,Ws,sc,pk=grid(GA,lambda g:volw(C,*g),O,Cm,sel);after('A',GA,Ws,S,pk,O,Cm,sel)
if 'B' in sys.argv[1]:
    def asm(g): ts=['XLK',g[0]]+(['GLD'] if g[1] else []);return np.stack([P[t][:,0] for t in ts],1),np.stack([P[t][:,1] for t in ts],1)
    a=ix('2006-01-03');S={};Ws={}
    def wf(g,off=0): O,Cm=asm(g);R=np.full_like(Cm,np.nan);R[1:]=Cm[1:]/Cm[:-1]-1;return sleeves(R,Cm,g,g[2],g[3],off)
    def first(Cm,g,a):
        x=Cm[a-252:a]/Cm[a-253:a-1]-1;q=np.full(Cm.shape[1],0.)
        if g[2]=='fix': return np.array([.6,.2,.2] if g[1] else [.6,.4])
        q=1/np.nanstd(x,0);return q/q.sum()
    for g in GB: O,Cm=asm(g);W=Ws[g]=wf(g);W[a-1]=W[np.flatnonzero(~np.isnan(W[:a,0]))[-1]] if (~np.isnan(W[:a,0])).any() else first(Cm,g,a);r=sim(O,Cm,W,RF,yr,a,fin);S[g]=stats(r[0],r[1],RF[a:fin])
    sc={g:np.median([S[q]['sh'] for q in nb(GB,g)]) for g in GB};pk=max(GB,key=lambda g:sc[g]);print('PICK B',pk);O,Cm=asm(pk)
    for x,y in((a,fin),(fin,end)):
        for kw,nm in(({}, 'pick'),(dict(cost=.001),'double cost'),(dict(lag=1),'1 day late')): rep('B '+nm,*sim(O,Cm,Ws[pk],RF,yr,x,y,**kw),x,y)
        # levered version: scale to XLK past vol (expanding), decided at each rebalance
        W=Ws[pk].copy();R=np.full_like(Cm,np.nan);R[1:]=Cm[1:]/Cm[:-1]-1
        for i in np.flatnonzero(~np.isnan(W[:,0])):
            w=W[i];v=(R[max(1,i-251):i+1]@w).std();vx=R[max(1,i-251):i+1,0].std();W[i]=w*min(3,vx/v)
        rep('B levered to XLK 252d vol, max 3x',*sim(O,Cm,W,RF,yr,x,y),x,y)
    h=[]
    for off in range(0,pk[3],max(1,pk[3]//32)):
        W=wf(pk,off);h.append(rep('',*sim(O,Cm,W,RF,yr,fin,end),fin,end,quiet=1)[0]['XLK'][0])
    print(f'rebalance-day offsets {len(h)}: diff median {np.median(h):+.1f} range {min(h):+.1f}..{max(h):+.1f}')
    n=0
    for g in GB:
        Og,Cg=asm(g);o,s=rep('',*sim(Og,Cg,Ws[g],RF,yr,fin,end),fin,end,quiet=1);n+=o['XLK'][0]>0;print(' ',g,f"select Sh {S[g]['sh']:.2f} final Sh {s['sh']:.2f} aftertax {s['cagr']:.1f} diffXLK {o['XLK'][0]:+.1f} t{o['XLK'][1]:+.1f} diffSPY {o['SPY'][0]:+.1f}")
    print('  final diff>0 in',n,'of',len(GB))
print('sec',round(time.time()-T0))
