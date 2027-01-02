# inject delistings / haircut into the live switch sim (sim() of books_bt.py, one line patched) 
import sys,numpy as np
R='/tmp/claude-0/s/407773499896/scratchpad/'; src=open('/home/user/superapp/paper_fund/research/books_bt.py').read().split('def stat(r)')[0]
src=src.replace("sys.argv[1]","'%sh3/hist.npz'%R"); old="x = np.where(np.isnan(x), q[-1], x); got"; assert old in src
src=src.replace(old,"x = np.where(np.isnan(x), q[-1], x) * HOOK(e - i, len(P)); got"); exec(src)
H=lambda f:globals().__setitem__('HOOK',f); none=lambda h,k:1.
def inj(lam,L,rg): return lambda h,k: np.where(rg.random(k)<1-np.exp(-lam*h/252),1+L,1.)
def hair(b): return lambda h,k:(1-b)**(h/252)
H(none); offs=range(0,90,10); base=[sim('mom',10,90,o,'danger') for o in offs]; print('switch base med',np.median([a[0] for a in base]).round(1),'off0',round(base[0][0],1)); L0=base[0][4]
st=sum((min(b,D[-1])-a).astype(int) for a,b,*_ in L0)/(D[-1]-D[261]).astype(int); print('share of time in stocks',round(st,2),'cohorts',len(L0))
BK=(('switch',10,90,'mom','danger'),('breakout',10,90,'brk','always'),('mom5 h90',5,90,'mom','always'))
for nm,N,h,k,w in BK:
    H(none); b0=np.median([sim(k,N,h,o,w)[0] for o in offs]); out=[f"{nm:9} base {b0:.1f}"]; B={o:sim(k,N,h,o,w)[0] for o in offs}
    for b in (.01,.02,.03,.05,.07): H(hair(b)); out.append(f'hair{b*100:.0f}: {np.median([sim(k,N,h,o,w)[0] for o in offs]):.1f}')
    for lam,L in SC if 'SC' in globals() else ((.003,-.55),(.01,-.55),(.026,-.55),(.026,-1.),(.052,-.55),(.052,-1.)):
        v=[]
        for s in range(40): H(inj(lam,L,np.random.default_rng(s))); v+=[sim(k,N,h,o,w)[0]-B[o] for o in offs]
        out.append(f'inj {lam*100:.1f}%/yr {L*100:.0f}%: {np.mean(v):.1f} [{np.percentile(v,5):.1f}..{np.percentile(v,95):.1f}]')
    print(' | '.join(out),flush=True)
# control: a dead certain -100% must kill, zero rate must be exact
H(inj(0,-1,np.random.default_rng(0))); print('control zero rate diff:',sim('mom',10,90,0,'danger')[0]-base[0][0]); H(inj(1e9,-1,np.random.default_rng(0))); print('control all die:',sim('mom',10,90,0,'danger')[0])
