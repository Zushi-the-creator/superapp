import pickle,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
S='/tmp/claude-0/s/407773499896/scratchpad/res4/'
P=pickle.load(open(S+'etf.pkl','rb'));TU='SPY EFA EEM TLT IEF GLD DBC UUP FXY FXE'.split();ix=P['SPY'][0]
g=lambda t,k:pd.Series(P[t][k],P[t][0]).groupby(level=0).last().reindex(ix)
C=pd.DataFrame({t:g(t,2) for t in TU+['XLK']}).ffill();O=pd.DataFrame({t:g(t,1) for t in TU+['XLK']}).fillna(C)
D=pd.to_datetime(ix,unit='D')
L=[l.split(',') for l in open(S+'fr/F-F_Research_Data_Factors_daily.csv') if l[:8].strip().isdigit() and l.count(',')>=4]
rf=pd.Series([float(x[4])/100 for x in L],pd.to_datetime([x[0].strip() for x in L])).reindex(D).ffill().bfill().values
print('rf ends',L[-1][0],'data',D[-1].date())
c,o=C[TU].values,O[TU].values;R=np.zeros_like(c);R[1:]=c[1:]/c[:-1]-1;x=np.r_[0,C.XLK.values[1:]/C.XLK.values[:-1]-1]
crf=np.cumprod(1+rf);yrs=D.year.values
a=np.searchsorted(D,pd.Timestamp('2015-01-01'));N=len(D)
def w(i,exc=False,sgn=1,truth=None,lb=252):
    s=c[i]/c[i-lb]-(crf[i]/crf[i-lb] if exc else 1);s=sgn*np.sign(s)
    if truth is not None:s=truth
    X=R[i-62:i+1];q=s/X.std(0);q/=abs(q).sum();return q*min(.12/np.sqrt(q@np.cov(X.T)@q*252),2)
def run(a,off=0,cost=.0005,fee=1,late=0,**k):   # share-based
    V=1.;cash=1.;sh=np.zeros(10);out=[];cheat=k.pop('cheat',0);rnd=k.pop('rnd',None)
    for i in range(a,N):
        if (i-a-off)%21==0 or i==a:
            eq=cash+sh@o[i];kk=dict(k)
            if cheat:kk['truth']=np.sign(c[min(i+20,N-1)]/o[i]-1)
            if rnd is not None:kk['truth']=rnd.choice([-1,1],10)
            n=w(i-1-late,**kk)*eq/o[i];cash-=(n-sh)@o[i]+cost*abs((n-sh)*o[i]).sum();sh=n
        p=sh*c[i];v=cash+p.sum();cash+=cash*rf[i]-fee*(.005/252*-p[p<0].sum()+.01/252*max(p[p>0].sum()-v,0));out.append(cash+p.sum())
    return np.diff(np.r_[1,out])/np.r_[1,out[:-1]]
def tax(r,y,yearly=1):
    v=b=1;l=0
    for i in range(len(r)):
        v*=1+r[i]
        if i==len(r)-1 or(yearly and y[i+1]!=y[i]):G=v-b-l;l=max(-G,0);v-=.25*max(G,0);b=v
    return (v**(252/len(r))-1)*100
def st(nm,r,a):
    X=x[a:];f=rf[a:];k=r.std()/X.std();m=len(r)//21*21;B=lambda z:np.prod(1+z[:m].reshape(-1,21),1)-1
    y=B(r)-B(f);h=B(X)-B(f);A=np.c_[np.ones(len(h)),h];q=np.linalg.lstsq(A,y,rcond=None)[0];e=y-A@q;se=np.sqrt(e@e/(len(y)-2)*np.linalg.inv(A.T@A)[0,0])
    print(f"{nm:18} gross {((1+r).prod()**(252/len(r))-1)*100:5.1f} tax {tax(r,yrs[a:]):5.1f} deferred {tax(r,yrs[a:],0):5.1f} vol {r.std()*1587:4.1f} XLK@{k:.2f} {tax(f+k*(X-f),yrs[a:],0):5.1f} alpha {q[0]*1200:+.1f} t {q[0]/se:+.2f} corr {np.corrcoef(h,y)[0,1]:+.2f} Sharpe {(r-f).mean()/(r-f).std()*15.87:.2f} 2022 {((1+r[yrs[a:]==2022]).prod()-1)*100:+.1f}",flush=True)
st('base',run(a),a);st('excess signal',run(a,exc=True),a);st('no cost/fin fee',run(a,cost=0,fee=0),a);st('flipped sign',run(a,sgn=-1),a);st('day late',run(a,late=1),a);st('cheat',run(a,cheat=1),a)
z=[run(a,rnd=np.random.default_rng(s)) for s in range(25)];print('random signs mean Sharpe',np.mean([(r-rf[a:]).mean()/r.std()*15.87 for r in z]),np.std([(r-rf[a:]).mean()/r.std()*15.87 for r in z]))
a0=np.searchsorted(D,pd.Timestamp('2008-04-01'));st('since 2008',run(a0),a0)
st('since 2008 excess',run(a0,exc=True),a0)
