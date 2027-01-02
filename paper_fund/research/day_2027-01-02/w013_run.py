import numpy as np,pickle,warnings;warnings.filterwarnings('ignore')
P=pickle.load(open('etf.pkl','rb'));L=open('fr/F-F_Research_Data_Factors_daily.csv').read().split('\n')
ff=[l.split(',') for l in L if l[:8].strip().isdigit() and l.count(',')>=4]
fd=np.array([f"{x[0][:4]}-{x[0][4:6]}-{x[0][6:8]}" for x in ff],'M8[D]');mk=np.array([[float(x[1]),float(x[4])] for x in ff])/100
L=open('fr/49_Industry_Portfolios_Daily.csv').read().split('\n')[10:26369]
I=[l.split(',') for l in L if l[:8].strip().isdigit()];id_=np.array([f"{x[0][:4]}-{x[0][4:6]}-{x[0][6:8]}" for x in I],'M8[D]');IR=np.array([x[1:] for x in I],float);IR[IR<-99]=np.nan;IR/=100
days=P['SPY'][0];D=days.astype('M8[D]')
def al(t):
    m=dict(zip(P[t][0],zip(P[t][1],P[t][2])));x=np.array([m.get(d,(np.nan,)*2) for d in days]);c=x[:,1]
    for i in range(1,len(c)):
        if np.isnan(c[i]):c[i]=c[i-1]
    o=np.where(np.isnan(x[:,0]),c,x[:,0]);return o,c
rfE=np.zeros(len(D));j=np.searchsorted(fd,D);ok=j<len(fd);rfE[ok]=mk[j[ok],1];rfE[~ok]=mk[-1,1]
def sim(O,C,W,rf,a,b,off=0,cost=.0005,late=0,step=21,fill='o'):
    n=O.shape[1];pos=np.zeros(n);v=1.;r=np.zeros(b-a);pend=None;to=0
    for i in range(a,b):
        v0=v;on=np.nan_to_num(O[i]/C[i-1]-1);dy=np.nan_to_num(C[i]/O[i]-1)
        fin=(v-pos.sum())*rf[i]-.005/252*-pos[pos<0].sum()-.01/252*max(pos[pos>0].sum()-v,0)
        def tr(pos,v):
            k=pend*v;t=abs(k-pos).sum();return k,v-t*cost,t/v
        go=(i-a-off-late)%step==0 and i-a>=off+late
        if i==a or go: pend=np.nan_to_num(W(i-1-late))
        if (i==a or go) and fill=='o':
            v+=(pos*on).sum();pos,v,t=tr(pos*(1+on),v);to+=t;v+=(pos*dy).sum();pos=pos*(1+dy)
        else:
            x=np.nan_to_num(C[i]/C[i-1]-1);v+=(pos*x).sum();pos=pos*(1+x)
            if i==a or go: pos,v,t=tr(pos,v);to+=t
        v+=fin;r[i-a]=v/v0-1
    return r,to/((b-a)/252)
def taxed(r,rf,dt,yearly=True,stop=True):
    v=b=pk=1.;loss=0;dead=False;cv=[];y=dt.astype('M8[Y]').astype(int)
    for i in range(len(r)):
        v*=1+(rf[i] if dead else r[i]);pk=max(pk,v)
        if stop and v<pk*.5:dead=True
        if i==len(r)-1 or(yearly and y[i+1]!=y[i]):
            g=v-b-loss;loss=max(-g,0);v-=.25*max(g,0);b=v
        cv.append(v)
    cv=np.array(cv);return (v**(252/len(r))-1)*100,(cv/np.maximum.accumulate(cv)-1).min()*100,dead
def blk(r,s=21):n=len(r)//s*s;return np.prod(1+r[:n].reshape(-1,s),1)-1
def rep(nm,r,x,spy,rf,dt,yearly=True,to=0):
    g=~np.isnan(r)&~np.isnan(x);r,x,spy,rf,dt=r[g],x[g],spy[g],rf[g],dt[g]
    f=blk(rf);y=blk(r)-f;X=blk(x)-f;A=np.c_[np.ones(len(X)),X];co=np.linalg.lstsq(A,y,rcond=None)[0];e=y-A@co;se=np.sqrt(e@e/(len(y)-2)*np.linalg.inv(A.T@A)[0,0])
    k=r.std()/x.std();c,dd,de=taxed(r,rf,dt,yearly);q=rf+k*(x-rf)-.01/252*max(k-1,0);cx,dx,_=taxed(q,rf,dt,False,False);k2=r.std()/spy.std();cs=taxed(rf+k2*(spy-rf)-.01/252*max(k2-1,0),rf,dt,False,False)[0]
    dn=X<0;z=blk(r)-blk(q);print(f"{nm:30}{dt[0]}..{dt[-1]} net {c:5.1f}% vol {r.std()*1587.5:4.1f} dd {dd:4.0f}{'STOP' if de else ''} | XLK@{k:.2f} {cx:5.1f}% dd{dx:4.0f} (t diff {z.mean()/z.std(ddof=1)*len(z)**.5:+.1f}) SPY eq {cs:4.1f}% | alpha {co[0]*1200:+.1f}%/y t{co[0]/se:+.2f} corr {np.corrcoef(X,y)[0,1]:+.2f} | XLK down: {blk(r)[dn].mean()*100:+.2f}%/blk, pos {np.mean(blk(r)[dn]>0)*100:.0f}% | turn {to:.0f}",flush=True);return co[0]/se,c-cx
TU='SPY EFA EEM TLT IEF GLD DBC UUP FXY FXE'.split();SU='XLP XLU XLV XLY XLF XLI XLB XLE XLK'.split()
def mat(u):z=[al(t) for t in u];return np.c_[tuple(a for a,_ in z)],np.c_[tuple(b for _,b in z)]
O,C=mat(TU);R=np.zeros_like(C);R[1:]=C[1:]/C[:-1]-1
def TW(lb,ls):
    def f(i):
        s=np.mean([np.sign(C[i]/C[i-l]-1) for l in lb],0);s=s if ls else np.maximum(s,0);X=R[i-62:i+1];w=s/X.std(0);g=abs(w).sum()
        if not g>0:return w*0
        w/=g;return w*min(.12/np.sqrt(w@np.cov(X.T)@w*252),2)
    return f
def BW(R,m,n):
    def f(i):
        X=R[i-251:i+1];M=m[i-251:i+1];ok=~np.isnan(X).any(0);b=np.where(ok,((X-X.mean(0))*(M-M.mean())[:,None]).mean(0)/M.var(),np.nan)*.6+.4;o=np.argsort(b);o=o[:ok.sum()];k=min(n,ok.sum()//3);w=np.zeros(len(b));lo,hi=o[:k],o[-k:]
        w[lo]=1/k/b[lo].mean();w[hi]=-1/k/b[hi].mean();return w
    return f
xo,xc=al('XLK');sc=al('SPY')[1];rt=lambda c:np.r_[np.nan,c[1:]/c[:-1]-1];xr,sr=rt(xc),rt(sc)
c15=np.searchsorted(D,np.datetime64('2015-01-01'));t0=np.searchsorted(D,np.datetime64('2008-04-01'));N=len(D)
if __name__=='__main__':
    for nm,a,b in(('EARLY',t0,c15),('FINAL',c15,N)):
        print('==',nm,'XLK 100%% after tax %.1f%%  SPY %.1f%%'%(taxed(xr[a:b],rfE[a:b],D[a:b],False,False)[0],taxed(sr[a:b],rfE[a:b],D[a:b],False,False)[0]))
        for lb in((252,),(126,),(21,63,252)):
            for ls in(1,0):
                r,to=sim(O,C,TW(lb,ls),rfE,a,b);rep(f"T {lb} {'L/S' if ls else 'L/flat'}{' PRIMARY' if lb==(252,) and ls else ''}",r,xr[a:b],sr[a:b],rfE[a:b],D[a:b],to=to)
                if lb==(252,) and ls:Tp=r
        So,Sc=mat(SU);SR=np.zeros_like(Sc);SR[1:]=Sc[1:]/Sc[:-1]-1;a2=max(a,300) if nm=='FINAL' else 300
        r,to=sim(So,Sc,BW(SR,np.nan_to_num(sr),3),rfE,a2,b);rep('B 9 sector ETFs 3/3',r,xr[a2:b],sr[a2:b],rfE[a2:b],D[a2:b],to=to);Bp=r[a-a2:] if a>a2 else r
        for q,s in(('T',Tp),('B',Bp)):
            x=xr[a:b];cb=.7*x+.3*s-.0005*.5/252;rep('COMBO 70 XLK 30 '+q+' (tax yearly)',cb,x,sr[a:b],rfE[a:b],D[a:b])
    print('== FRENCH 49 (tech = BusEq proxy: mean Softw/Hardw/Chips)')
    h=[k.strip() for k in open('fr/49_Industry_Portfolios_Daily.csv').read().split('\n')[9].split(',')[1:]];ti=[h.index(k) for k in('Hardw','Softw','Chips')]
    j=np.searchsorted(fd,id_);F=mk[j];m=F.sum(1);tx=np.nanmean(IR[:,ti],1);Cf=np.cumprod(1+np.nan_to_num(IR),0);a63=np.searchsorted(id_,np.datetime64('1927-08-01'));e14=np.searchsorted(id_,np.datetime64('2015-01-01'))
    for n in(16,10):
        for a,b in((a63,e14),(e14,len(id_))):
            r,to=sim(Cf,Cf,BW(IR,m,n),F[:,1],a,b,fill='c');rep(f"B French {n}/{n}{' PRIMARY' if n==16 else ''}",r,tx[a:b],m[a:b],F[a:b,1],id_[a:b],to=to)
    print('== FUNDS')
    for t in 'AQMIX AMFAX WTMF DBMF KMLM CTA BTAL'.split():
        r=rt(al(t)[1]);a=max(c15,np.searchsorted(D,P[t][0][0].astype('int64').astype('M8[D]'))+1);rep(t,r[a:],xr[a:],sr[a:],rfE[a:],D[a:],False)
    print('== CHECKS T primary FINAL')
    for nm,kw in(('double cost',dict(cost=.001)),('day late',dict(late=1))):
        r,to=sim(O,C,TW((252,),1),rfE,c15,N,**kw);rep(nm,r,xr[c15:],sr[c15:],rfE[c15:],D[c15:],to=to)
