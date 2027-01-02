from m import *;D=data();w=sys.argv[1];NM=['V1 cash','V2 bills','V3 SPY','V4 XLK','V5 60%','V6 none'];VV=[(.5,0),(.5,1),(.5,2),(.5,3),(.4,0),(0,0)]
for bl in(126,252,756):
  for e in(0,1):
    P=paths(D,w,bl,e,2000,2520,np.random.default_rng([34,bl,e,w=='A']));DG,_=danger(P[0],P[4]);H=hold(P[0],P[4]);R=[sim(*P,DG,*v) for v in VV];f0=R[0][0];print(f'{w} block {bl} edge {"middle" if e else "zero"} SPY held mean {H.mean()*100:.0f} med {np.median(H)*100:.0f} p5 {np.percentile(H,5)*100:.0f} | rounds done by V6 in 10y {R[5][3].mean():.1f}')
    st=lambda f:(f.mean()*100,np.median(f)*100,np.percentile(f,5)*100,np.mean(f<H)*100);z=st(f0)
    for n,r in zip(NM,R):
        s=st(r[0]);x=(r[0]-f0)*100;se=x.std()/2000**.5;ok=(x.mean()>2*se,s[1]>=z[1]-1e-9,s[2]>=z[2]-2,s[3]<=z[3]+1e-9)
        print(f'  {n:8} mean {s[0]:4.0f} med {s[1]:4.0f} p5 {s[2]:5.1f} <SPY {s[3]:5.1f}% | stopped {r[1].mean()*100:3.0f}% fall med {np.median(r[2])*100:.0f} worst {r[2].min()*100:.0f} | dmean {x.mean():+.1f} se {se:.1f} '+''.join('Y' if o else 'n' for o in ok),flush=True)
