import numpy as np,warnings,sys;warnings.filterwarnings('ignore')
Z=np.load(sys.argv[1]);D,O,C,DV=[Z[k] for k in('dates','O','C','DV')];T=list(Z['tickers']);n=len(D);s,x=T.index('SPY'),T.index('XLK');raw=Z['SPYRAW']
y=D.astype('M8[Y]').astype(int);O=np.where((O>0)&(abs(np.log(O/C))<.5),O,np.nan)
ddn=np.array([raw[i]/raw[max(0,i-251):i+1].max()-1 for i in range(n)]);G=(ddn<=-.07)&(ddn>-.15);mem={}
def pk(i):   # no data after close i
    if i not in mem:
        w=C[i-252:i+1];a=DV[i-62:i+1].mean(0);a=np.where(np.isnan(w).any(0)|np.isnan(a),-1,a);a[[s,x]]=-1
        u=np.argsort(-a)[:600];w=w[:,u];u=u[(abs(np.diff(np.log(w),axis=0)).max(0)<1.4)];mem[i]=u[np.argsort(-(C[i-21,u]/C[i-252,u]))[:10]]
    return mem[i]
def sim(h,st,ban=(),c=.0005):
    u=(1-c)/O[st+1,x];bas=1.;i=st;g=0;eq=[];tr=[]
    while i<n-2:
        if not G[i]: eq.append((i+1,u*C[i+1,x]));i+=1;continue
        e=min(i+h,n-2);V=u*O[i+1,x]*(1-c);g+=V-bas;p=[j for j in pk(i) if O[i+1,j]==O[i+1,j]]
        q=C[i+1:e+1,p]/O[i+1,p];q[0]=np.where(np.isnan(q[0]),1,q[0])
        for t in range(1,len(q)):q[t]=np.where(np.isnan(q[t]),q[t-1],q[t])
        m=q.mean(1);eq+=[(i+1+t,V*(1-c)*m[t]) for t in range(len(m))]
        f=O[e+1,p]/O[i+1,p];f=np.where(np.isnan(f),q[-1],f).mean();W=V*(1-c)**2*f;g+=W-V;tr.append((D[i+1],D[e+1],f-1,O[e+1,x]/O[i+1,x]-1))
        if y[e+1]!=y[i+1] or e==n-2:
            t=.25*max(g,0);W-=t
            if t>0:g=0
        u=W*(1-c)/O[e+1,x];bas=W;i=e
    v=np.array([b for _,b in eq]);dn=v/np.maximum.accumulate(v)-1;k=dn.argmin()
    return ((u*O[n-1,x])**(252/(n-1-st))-1)*100,dn.min()*100,D[eq[k][0]],tr
print(D[0],D[-1],n)
for h in(75,90,105,115,120,123,126,129,132,135,150,168,180,200,216,252,378,504):
    r=[sim(h,260+o) for o in range(0,90,10)];a=[q[0] for q in r];L=r[0][3];f=[q[1] for q in r]
    print(h,f'med {np.median(a):.1f} [{min(a):.1f}..{max(a):.1f}] fall worst {min(f):.0f} med {np.median(f):.0f} trough {r[0][2]} rounds {len(L)} ahead {sum(t[2]>t[3] for t in L)}',flush=True)
for h in(90,126,180,252):print(h,[(str(t[0]),f'{t[2]*100:+.0f}/{t[3]*100:+.0f}') for t in sim(h,260)[3]])
