"""PRE-REGISTERED 2027-01-02 before any result. W021 tax-loss harvesting with a genuinely different twin fund.
Source: Chaudhuri, Burnham, Lo, FAJ 76(3) 2020 (1.08%/yr before costs, .82% with wash-sale rule; single stocks, 35% short vs 15% long US rates, outside gains).
WHERE GAINS COME FROM (rules.md: tax per book, dividends count as realised gain): breakout + 4 fast books sell everything within 90 days, nothing to harvest;
 switch/random/revision sell XLK themselves; only mix (40% XLK never sold + 60% active) has both a held fund and yearly gains. Plain XLK holder: dividends only.
RULE: at a close where the held fund is >= X% under its average cost and >= 21 sessions since the last swap, sell all at the next open and buy the twin; same test later for the twin.
BOOK 'mix': 40 core fund + 60 active proxy = SPY total return, fully realised every 90 sessions (no skill assumed), no transfers; tax each January from the active part (that is where cash is).
BOOK 'hold': 100 fund; tax each January by selling units. Dividends reinvested. Tax 25% of yearly net, losses carried; all sold and taxed at the end, unused losses worth 0. Cost .05%/side.
TEST: every 5th session as start, exactly 15 years. Gain = after-tax %/yr with rule minus without, same start.
TAX-ONLY = the gain minus the same gain at tax 0 (removes twin-vs-fund price difference and costs).
VARIANTS: H1 PRIMARY mix XLK/VGT 10%; H2 5%; H3 20%; H4 hold XLK/VGT 10%; H5 hold SPY/VTI 10%; H6 mix XLK/IYW 10% (from 2000).
PASS = H1: median gain >= +.10%/yr AND worse-than-nothing paths <= 10% AND tax-only median >= +.10 AND H2,H3 medians > 0."""
import json,numpy as np
P=json.load(open('/tmp/claude-0/s/407773499896/scratchpad/res6/px.json')); s=.0005
def arr(t,days):
    p=P[t];ix={d:i for i,d in enumerate(p['d'])};j=[ix[d] for d in days]
    return np.array(p['o'],float)[j],np.array(p['c'],float)[j],np.array([p['div'].get(d,0.) for d in days]),np.array(p['a'],float)[j]
def due(g,dv,c,tax,strict):
    if not strict: n=g+dv+c; return tax*np.maximum(n,0),np.minimum(n,0)
    # strict reading: this year's loss may offset this year's dividends, a carried loss only later sale gains
    lo=np.maximum(-g,0); left=np.maximum(lo-dv,0); tg=np.maximum(np.maximum(g,0)+c,0); nc=np.minimum(np.maximum(g,0)+c,0)-left
    return tax*(tg+np.maximum(dv-lo,0)),nc
def run(A,B,X,mix,tax,harvest,H=3780,strict=False):
    days=sorted(set(P[A]['d'])&set(P[B]['d'])&set(P['SPY']['d'])); N=len(days); a,b=arr(A,days),arr(B,days); m=arr('SPY',days)[3]; yr=np.array([int(x[:4]) for x in days])
    for q,t in ((a,A),(b,B)): 
        g=np.abs(q[0][1:]/q[1][:-1]-1).max(); assert g<.2,(t,g)
    O=np.stack([a[0],b[0]]);C=np.stack([a[1],b[1]]);V=np.stack([a[2],b[2]])
    st=np.arange(0,N-H,5); K=len(st); k=np.arange(K); f=np.zeros(K,int); w=40. if mix else 100.
    u=w*(1-s)/C[0,st]; cb=np.full(K,w); mv=np.full(K,60*(1-s) if mix else 0.); mb=np.full(K,60. if mix else 0.)
    gy=np.zeros(K);dy=np.zeros(K);car=np.zeros(K);last=np.full(K,-99);pend=np.zeros(K,bool);ns=np.zeros(K);lh=np.zeros(K);paid=np.zeros(K)
    for i in range(1,N):
        on=(i>st)&(i<=st+H)
        if not on.any(): continue
        # swap at open
        z=on&pend
        if z.any():
            pr=u*O[f,i]*(1-s); g=pr-cb; gy[z]+=g[z]; lh[z]-=g[z]; f[z]=1-f[z]; u[z]=pr[z]*(1-s)/O[f,i][z]; cb[z]=pr[z]; last[z]=i; ns[z]+=1; pend[:]=False
        # dividend (ex-date): owner of the fund at the previous close gets it; a swap at today's open sells ex-dividend, so the old fund's dividend is still ours
        h=np.where(z,1-f,f); un=np.where(z,0,u); D=V[h,i]*on
        if z.any(): un[z]=(pr/(O[h,i]*(1-s)))[z]
        D=D*un; dy+=D; u+=D*(1-s)/C[f,i]; cb+=D
        if mix:
            r=m[i]/m[i-1]; mv=np.where(on,mv*r,mv); q=on&((i-st)%90==0); v2=mv*(1-s); gy[q]+=(v2-mb)[q]; mv[q]=v2[q]*(1-s); mb[q]=v2[q]
        if yr[i]!=yr[i-1]:
            # everything realised before today belongs to last year; today's own flows (rare) are included, same in both arms
            t,nc=due(gy,dy,car,tax,strict); t=t*on; car=np.where(on,nc,car); gy=np.where(on,0,gy); dy=np.where(on,0,dy); paid+=t
            if mix: fr=t/np.maximum(mv,1e-9); gy+=fr*(mv-mb); mb*=1-fr; mv-=t
            else: vv=u*C[f,i]*(1-s); fr=t/vv; gy+=fr*(vv-cb); cb*=1-fr; u*=1-fr
        if harvest: pend=on&(C[f,i]*u<cb*(1-X))&(i-last>=21)&(i<st+H)
        e=i-H
        if e in st or (e>=0 and e%5==0 and e//5<K):
            j=e//5; v=u[j]*C[f[j],i]*(1-s); mm=mv[j]*(1-s); g=gy[j]+v-cb[j]+(mm-mb[j] if mix else 0)
            out[j]=v+mm-due(g,dy[j],car[j],tax,strict)[0]
    return days,st,out.copy(),ns,lh
fin=np.zeros(5000);out=np.zeros(5000)
if __name__=='__main__':
    for strict in (False,True):
     print('\n##### carried losses offset dividends (rules.md)' if not strict else '\n##### STRICT check: carried losses do NOT offset dividends')
     for nm,A,B,X,mix in (('H1 PRIMARY mix XLK/VGT 10%','XLK','VGT',.10,1),('H2 mix 5%','XLK','VGT',.05,1),('H3 mix 20%','XLK','VGT',.20,1),('H4 hold XLK/VGT 10%','XLK','VGT',.10,0),('H5 hold SPY/VTI 10%','SPY','VTI',.10,0),('H6 mix XLK/IYW 10%','XLK','IYW',.10,1)):
          R={}
          for tx in (.25,0.):
              for h in (1,0): d,st,o,ns,lh=run(A,B,X,mix,tx,h,strict=strict); R[tx,h]=(o[:len(st)]/100)**(1/15)*100-100; 
              if tx: d,st,o1,NS,LH=run(A,B,X,mix,tx,1,strict=strict); o0=run(A,B,X,mix,tx,0,strict=strict)[2]; usd=(o1-o0)[:len(st)]*1000
          g=R[.25,1]-R[.25,0]; t=g-(R[0.,1]-R[0.,0]); K=len(st); q=lambda x:f'median {np.median(x):+.3f} mean {x.mean():+.3f} p5 {np.percentile(x,5):+.3f} worse {np.mean(x<-1e-9)*100:.0f}% same {np.mean(abs(x)<=1e-9)*100:.0f}%'
          print(f'{nm} | {K} starts {d[st[0]]}..{d[st[-1]]} last end {d[st[-1]+3780]} | nothing: {np.median(R[.25,0]):.2f}%/yr\n   gain {q(g)}\n   tax-only {q(t)} p95 {np.percentile(t,95):+.3f} | final $ on 100k median {np.median(usd):+.0f} | swaps mean {NS.mean():.1f} none {np.mean(NS==0)*100:.0f}% | loss taken per 100 median {np.median(LH):.1f}')
          Y=np.array([int(d[i][:4]) for i in st]); print('   by start year median gain/tax-only:',{int(y):(round(float(np.median(g[Y==y])),2),round(float(np.median(t[Y==y])),2)) for y in np.unique(Y)},flush=True)

    d,st,o,_,_=run('XLK','VGT',.1,0,0.,0); ad=arr('XLK',d)[3]; w=o[:len(st)]/100; x=ad[st+3780]/ad[st]; print('engine check, tax 0, no rule, final vs Yahoo adjusted close: max gap %/yr',round(float(np.abs(w**(1/15)-x**(1/15)).max()*100),3))
    ad2=arr('VGT',d)[3]; y=ad2[st+3780]/ad2[st]; print('VGT minus XLK, 15y windows, %/yr: median',round(float(np.median(y**(1/15)-x**(1/15))*100),2))
