import numpy as np,warnings,time;warnings.filterwarnings('ignore')
Z=np.load('/tmp/claude-0/s/407773499896/scratchpad/hist.npz',allow_pickle=True);D,O,C,DV=(Z[k] for k in('dates','O','C','DV'));T=list(Z['tickers']);ex=[T.index('SPY'),T.index('XLK')];n=len(D)
O=np.where((O>0)&(np.abs(np.log(O/C))<.5),O,np.nan);yr=D.astype('M8[Y]').astype(int)+1970
K={('rev5',1):[],('mom',5):[],('vspd',5):[],('mom',21):[]};P={k:{} for k in K}
for i in range(260,n-2):
    dv=DV[i-62:i+1].mean(0);dv[ex]=np.nan;bad=np.isnan(C[i-252:i+1]).any(0)|np.isnan(dv)|np.isnan(O[i])|np.isnan(O[i+1]);U=np.argpartition(-np.where(bad,-1,dv),600)[:600];w=C[i-252:i+1][:,U];L=np.diff(np.log(w),axis=0);k=np.abs(L).max(0)<1.4;U,w,L=U[k],w[:,k],L[:,k]
    vr=DV[i,U]/DV[i-20:i,U].mean(0);s={'rev5':1-w[-1]/w[-6],'mom':(w[-22]/w[-253]-1)/L.std(0),'vspd':np.where(L[-1]<-.02,vr,-9)}
    for(nm,h)in K:
        if i+1+h>=n:continue
        x=s[nm];p=np.argpartition(-x,10)[:10];q=U[p[x[p]>-9]];P[nm,h][i]=q;K[nm,h].append((i,np.nanmean(O[i+1+h,q]/O[i+1,q]-1) if len(q) else 0.,len(q)>0))
print(D[261],D[-1]);side=(0,2.5,5,7.5,10,15,20,30,50)
print('after-tax CAGR (median start day) | with 50% stop ; cost bp per side, $1 fee per order kept:',side)
for(nm,h),v in K.items():
    a=np.array(v,float);g=a[:,1].mean()*1e4;r1,r2=[],[]
    for c in side:
        o,st=[],[]
        for p in range(h):
            V=V0=1.;e=[1.];I=a[p::h,0].astype(int);X=a[p::h,1]-(2*c+2)*1e-4*a[p::h,2]
            for k,i in enumerate(I):
                if k and yr[i]!=yr[I[k-1]]:V-=.25*max(0,V-V0);V0=max(V,V0);e.append(V)
                q=P[nm,h][i]
                if h>1 and len(q):z=C[i+1:i+h,q]/O[i+1,q];e.extend(V*np.nanmean(z,1))
                V*=1+X[k];e.append(V)
            V-=.25*max(0,V-V0);e=np.array(e);hit=np.flatnonzero(e/np.maximum.accumulate(e)<=.5);f=252/h/len(X);o.append(V**f*100-100);st.append((e[hit[0]] if len(hit) else V)**f*100-100)
        r1.append(np.median(o));r2.append(np.median(st))
    z=np.array(r1);be=next((side[j]+(side[j+1]-side[j])*z[j]/(z[j]-z[j+1]) for j in range(len(side)-1) if z[j]>0>=z[j+1]),None)
    print(nm,h,f'gross {g:.1f}bp/round, sides/yr {504/h:.0f} |',' '.join(f'{x:+.1f}' for x in r1),'| stop',' '.join(f'{x:+.1f}' for x in r2),'| zero at',be if be is None else round(be,1))
