import sys,json,numpy as np,warnings,pickle;warnings.filterwarnings('ignore')
S='/tmp/claude-0/s/407773499896/scratchpad/';k_=json.load(open('k.json'))
Z=np.load(S+'h3/hist.npz');D,T,O,C,DV=(Z[k] for k in('dates','tickers','O','C','DV'));dead=len(sys.argv)>1
n0=len(T)
if dead:
    Y=np.load(S+'hist_dead/hist_dead_partial.npz',allow_pickle=True);keep=~np.isin(Y['tickers'],T)
    O,C,DV=(np.hstack([a,Y[q][:,keep]]) for a,q in((O,'O'),(C,'C'),(DV,'DV')));T=np.r_[T,Y['tickers'][keep]];print('dead names added',keep.sum())
n=len(D);iS,iX=[list(T).index(x) for x in('SPY','XLK')]
O=np.where((O>0)&(np.abs(np.log(O/C))<.5),O,np.nan)
pc=np.vstack([np.full((1,C.shape[1]),np.nan),C[:-1]]);o_=np.where(np.isnan(O),C,O)
tr=np.maximum(np.maximum(o_,C),pc)-np.minimum(np.minimum(o_,C),pc)
Cf=C.copy()
for i in range(1,n): Cf[i]=np.where(np.isnan(C[i]),Cf[i-1],C[i])
spy=Z['SPYRAW'];dd=np.array([spy[i]/np.nanmax(spy[max(0,i-251):i+1])-1 for i in range(n)]);dang=(dd<=-.07)&(dd>-.15)
yr=D.astype('M8[Y]').astype(int)+1970;mth=D.astype('M8[M]').astype(int)
LIM=(8,10,12,15,20,999);H=(21,90);R={};bind={};BL=[];i0=int(np.searchsorted(D,np.datetime64('2016-01-01')))
for i in range(max(i0,252),n-2):
    w=C[i-252:i+1];dv=DV[i-62:i+1].mean(0);dv[[iS,iX]]=np.nan
    dv=np.where(np.isnan(w).any(0)|np.isnan(dv)|np.isnan(O[i])|np.isnan(O[i+1]),-1,dv);U=np.argpartition(-dv,600)[:600];w=w[:,U];L=np.diff(np.log(w),axis=0);g=np.abs(L).max(0)<1.4;U,w,L=U[g],w[:,g],L[:,g]
    atr=tr[i-13:i+1,U].mean(0)/C[i,U]*100*k_;m=w[-22]/w[0]-1;sc=dict(momB=m,momV=m/L.std(0))
    F={h:np.where(np.isnan(O[i+1+h,U]),Cf[i+1+h,U],O[i+1+h,U])/O[i+1,U]-1-.001 for h in H if i+1+h<n}
    for nm,s in sc.items():
        for N,px in((10,0),(5,0),(10,1)):
            if N==5 and nm!='momB':continue
            ok0=C[i,U]>=((15 if nm=='momB' else 10) if px else 0);P={}
            for x in((8,10,12,15,20,999) if (N,px)==(10,0) else(15,999)):
                j=np.flatnonzero(ok0&(atr<x));P[x]=p=j[np.argsort(-s[j],kind='stable')[:N]]
                for h in F:R.setdefault((nm,N,px,h,x),[]).append((i,F[h][p].mean(),F[h].mean(),O[i+1+h,iX]/O[i+1,iX]-1))
            if not px:
                out=[q for q in P[999] if atr[q]>=15];bind.setdefault((nm,N),[]).append((i,len(out),(atr>=15).sum()))
                inn=[q for q in P[15] if q not in P[999]]
                for h in F:
                    if out:BL.append((nm,N,h,i,F[h][out],F[h][inn],[T[U[q]] for q in out]))
def t_(x,ix,h):
    b=mth[ix]//(2 if h==21 else 6);u=np.unique(b);y=np.array([x[b==z].mean() for z in u]);return (y.mean()/y.std(ddof=1)*np.sqrt(len(y)) if y.std()>0 else 0.),len(u)
A={k:np.array(v) for k,v in R.items()}
def per(a,h):ix=a[:,0].astype(int);return ix,{'sel':D[np.minimum(ix+1+h,n-1)]<np.datetime64('2022-01-01'),'val':yr[ix]>=2022}
print('\nbinding: share of dates a top name has ATR>=15, mean names blocked; names in 600')
for k,v in bind.items():
    v=np.array(v);y=yr[v[:,0]];print(k,f'{(v[:,1]>0).mean()*100:.0f}% of days, {v[:,1].mean():.2f} names; in 600 {v[:,2].mean():.1f}; DANGER days {(v[dang[v[:,0]],1]>0).mean()*100:.0f}%',{int(q):f'{(v[y==q,1]>0).mean()*100:.0f}%' for q in np.unique(y)})
def cmp(key):
    nm,N,px,h=key;a,b=A[key+(999,)],A[key+(15,)];ix,pp=per(a,h);d=a[:,1]-b[:,1];o=f'{key} none-15 (pp/trade):'
    for q,m in list(pp.items())+[('all',ix>0),('DANGER',dang[ix])]:
        t,nb=t_(d[m],ix[m],h);o+=f' {q} {d[m].mean()*100:+.2f} t{t:+.2f} (n{m.sum()} b{nb})'
    print(o)
for nm in('momB','momV'):
    for h in H:
        Q={}
        for q in('sel','val'):Q[q]=[]
        for x in LIM:
            a=A[nm,10,0,h,x];ix,pp=per(a,h)
            for q,m in pp.items():Q[q].append(((a[m,1]-a[m,2]).mean()*100,(a[m,1]-a[m,3]).mean()*100))
        print('\n',nm,'h',h,'limits',LIM)
        rk=lambda z:np.argsort(np.argsort(z))
        for q in Q:
            e=np.array(Q[q])[:,0];nb=[np.median([e[j] for j in(i-1,i+1) if 0<=j<6]) for i in range(6)];print(q,'excess vs 600',e.round(2),'| vs XLK',np.array(Q[q])[:,1].round(2),'| neighbour score',np.round(nb,2))
        print('rank corr',round(np.corrcoef(rk(np.array(Q['sel'])[:,0]),rk(np.array(Q['val'])[:,0]))[0,1],2));cmp((nm,10,0,h));
        for x in(8,10,12,20):
            a,b=A[nm,10,0,h,x],A[nm,10,0,h,15];ix,pp=per(a,h);print(f'   {x}-15:',*[f'{q} {(a[m,1]-b[m,1]).mean()*100:+.2f} t{t_((a[m,1]-b[m,1]),ix[m],h)[0]:+.2f}' for q,m in pp.items()])
        cmp((nm,10,1,h))
cmp(('momB',5,0,90))
print('\nblocked names vs replacements; survivorship break-even')
for nm,h in(('momB',21),('momB',90),('momV',21),('momV',90)):
    q=[b for b in BL if b[:3]==(nm,10,h)];a=np.concatenate([b[4] for b in q]);c=np.concatenate([b[5] for b in q])
    import collections;cc=collections.Counter(t for b in q for t in b[6]);print(nm,h,f'blocked mean {a.mean()*100:+.1f}% med {np.median(a)*100:+.1f}% <-50%: {(a<-.5).mean()*100:.1f}% | replacement mean {c.mean()*100:+.1f}% med {np.median(c)*100:+.1f}% | gap {(a.mean()-c.mean())*100:+.1f}pp | names {len(cc)} top',cc.most_common(6))
if dead: print({nm:collections.Counter(t for b in BL if b[:3]==(nm,10,21) for t in b[6] if t in set(T[n0:])) for nm in('momB','momV')})
