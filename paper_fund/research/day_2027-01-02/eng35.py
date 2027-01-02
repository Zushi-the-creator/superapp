import re,sys,numpy as np
D,D2,B=sys.argv[1:4]
def load(f,pat=r'\d{6}'):
    out=[];rows=[]
    for l in open(f,encoding='latin1'):
        p=[x.strip() for x in l.split(',')]
        if re.fullmatch(pat,p[0]) and len(p)>1: rows.append([float(x) for x in p if x!=''])
        elif rows: out.append(np.array(rows));rows=[]
    if rows: out.append(np.array(rows))
    return out
a=load(D+'/49_Industry_Portfolios.csv');wo=load(D+'/49_Industry_Portfolios_Wout_Div.csv')[0]
t12=load(D+'/12_Industry_Portfolios.csv')[0];t12w=load(D+'/12_Industry_Portfolios_Wout_Div.csv')[0]
F=load(D+'/F-F_Research_Data_Factors.csv')[0];d=F[:,0].astype(int);n=len(d);assert (a[0][:,0]==d).all() and (t12[:,0]==d).all()
mk=(F[:,1]+F[:,4])/100;rf=F[:,4]/100
R=a[0][:,1:]/100;P=wo[:,1:]/100;M=a[2][:,1:]*a[3][:,1:];bad=(R<-.99)|(a[2][:,1:]<=0)|(a[3][:,1:]<=0);R[bad]=P[bad]=0;M[bad]=0
div=(M*(R-P)).sum(1)/M.sum(1);tr=t12[:,6]/100;tdiv=tr-t12w[:,6]/100
txt=open(D+'/49_Industry_Portfolios.csv',encoding='latin1').read().split('Value-Weighted Average of BE/ME')[1]
BE={int(l[:6]):np.array([float(x) for x in l.split(',')[1:] if x.strip()]) for l in txt.split('\n') if re.match(r'\s*\d{4},',l)}
FD=load(D2+'/F-F_Research_Data_Factors_daily.csv',r'\d{8}')[0];dd_=FD[:,0].astype(int);first={};cnt={}
for q,r in zip(dd_,(FD[:,1]+FD[:,4])/100): first.setdefault(q//100,r);cnt[q//100]=cnt.get(q//100,0)+1
d1=np.array([first.get(x,np.nan) for x in d]);nd=np.array([cnt.get(x,21) for x in d]);print('months without daily data',d[np.isnan(d1)]);d1=np.nan_to_num(d1)
ix=lambda y:int(np.searchsorted(d,y))
# signals, key = row index of July, known at end of June
pr=np.cumprod(1+mk-div);J=[i for i in range(12,n) if d[i]%100==7]
DY=np.array([(div[i-12:i]*np.r_[1,pr][i-12:i]).sum()/pr[i-1] for i in J])
BM=[]
for i in J:
    x=BE[d[i]//100];ok=(x>-5)&(M[i]>0);BM.append((x*M[i])[ok].sum()/M[i][ok].sum())
BM=np.array(BM);TB=np.array([rf[i-12:i].sum() for i in J])
pc=lambda x,L=999:np.array([(lambda h:(h<=h[-1]).mean())(x[max(0,k+1-L):k+1]) for k in range(len(x))])
p1=(pc(DY)+pc(BM))/2;p40=(pc(DY,40)+pc(BM,40))/2
def ct():
    w=[]
    for k,i in enumerate(J):
        if k<15: w.append(1.);continue
        y=np.array([np.prod(1+mk[j:j+12])-np.prod(1+rf[j:j+12]) for j in J[:k]]);x=DY[:k];s=max(np.cov(x,y)[0,1]/x.var(ddof=1),0);f=max(y.mean()+s*(DY[k]-x.mean()),0);h=(mk-rf)[max(0,i-240):i];w.append(min(f/(3*h.var()*12),1))
    return np.array(w)
V={'V1 DY+BM 50-100':.5+.5*p1,'V2 DY':.5+.5*pc(DY),'V3 BM':.5+.5*pc(BM),'V4 DY+BM 0-100':p1,'V5 last 40y':.5+.5*p40,'V6 Campbell-Th':ct(),'V7 DY-Tbill':.5+.5*pc(DY-TB),'V8 extreme only':np.where(p1<.2,.5,1.)}
Jx=np.array(J)
def sim(w,a,z,r=mk,dv=div,tax=.25,c=.0005,first=d1,path=False):
    """w: array on J, or float fixed mix; trades at close of first July trading day"""
    fx=np.isscalar(w);W=w if fx else w[np.searchsorted(Jx,a,'right')-1];h=W*(1-c);b=W;q=(1-W)*(1-c);cf=gy=inc=0.;vp=1.;o=[];to=0
    gq=0. # bill principal has no gain
    for i in range(a,z):
        x1,x=first[i],r[i]
        if d[i]%100==7 and i>a and not(fx and w==1):
            f1=rf[i]/nd[i];h*=1+x1;q*=1+f1;inc+=q*f1/(1+f1);T=w if fx else w[np.searchsorted(Jx,i)]
            v=h+q;m=T*v-h;k=2*c*abs(m);to+=abs(m)/v
            if m<0: g=-m/h*(h-b);gy+=g-k;b*=1+m/h
            else: b+=m;gy-=k
            h+=m;q-=m+0
            s=1-k/v;h*=s;q*=s
            rr=(1+x)/(1+x1)-1;f2=rf[i]-f1
        else: rr=x;f2=rf[i]
        e=h*dv[i];inc+=e;b+=e;h*=1+rr;inc+=q*f2;q*=1+f2
        if d[i]%100==12 or i==z-1:
            if i==z-1: gy+=h-b-c*(h+q);h*=1-c;q*=1-c
            if gy>=0: u=min(cf,gy);cf-=u;t=tax*(gy-u+inc)
            else: u=min(-gy,inc);cf+=-gy-u;t=tax*(inc-u)
            s=1-t/(h+q);h*=s;q*=s;b*=s;gy=inc=0.
        v=h+q;o.append(v/vp-1);vp=v
    return (np.array(o),to/((z-a)/12)) if path else (vp**(12/(z-a))-1)*100
def etf(f):
    q={}
    for l in open(f'{B}/{f}.csv'): x,c=l.split(',');q[int(x[:7].replace('-',''))]=float(c)
    return np.array([np.nan]+[q[d[i]]/q[d[i-1]]-1 if d[i] in q and d[i-1] in q else np.nan for i in range(1,n)])
def etf1(f):
    o=np.zeros(n);last=None;cur=None
    for l in open(f'{B}/{f}.csv'):
        x,c=l.split(',');m=int(x[:7].replace('-',''));c=float(c)
        if m!=cur and last and m<=d[-1]:o[ix(m)]=c/last-1
        cur=m;last=c
    return o
spy,xlk,s1,x1=etf('SPY'),etf('XLK'),etf1('SPY'),etf1('XLK')
def ols(y,x,Lg=12):
    X=np.c_[np.ones(len(x)),x];b=np.linalg.lstsq(X,y,rcond=None)[0];e=y-X@b;Q=X*e[:,None];m=Q.T@Q
    for L in range(1,Lg+1):G=Q[L:].T@Q[:-L];m+=(1-L/(Lg+1))*(G+G.T)
    I=np.linalg.inv(X.T@X);return b[0]*1200,b[0]/(I@m@I)[0,0]**.5,b[1]
fall=lambda r:((c:=np.cumprod(1+r))/np.maximum.accumulate(np.r_[1,c])[1:]-1).min()*100
if __name__=='__main__':
    print('DY now %.2f%% BM %.2f pct DY %.0f BM %.0f | DY 1982 %.2f%% 2000 %.2f%% | cap weighted check corr %.4f'%(DY[-1]*100,BM[-1],pc(DY)[-1]*100,pc(BM)[-1]*100,DY[J.index(ix(198207))]*100,DY[J.index(ix(200007))]*100,np.corrcoef((M*R).sum(1)/M.sum(1),mk)[0,1]))
    print('weights now',{k:round(float(w[-1]),2) for k,w in V.items()})
    A,C,G,E,Z=ix(194607),ix(198901),ix(200807),ix(199901),n;best=None
    for nm,a,z in(('SELECT 1946-07..1988-12',A,C),('CHECK 1989-01..2026-10',C,Z),('SUB 2008-07+',G,Z),('1999+',E,Z),('FULL 1946+',A,Z)):
        print('\n==',nm,'market held net %.1f fall %.0f'%(sim(1.,a,z),fall(mk[a:z])),'' if a<E else 'SPY %.1f XLK %.1f'%(sim(1.,a,z,spy,div,first=s1),sim(1.,a,z,xlk,tdiv,first=x1)));sc={}
        for k,w in V.items():
            g,to=sim(w,a,z,tax=0,path=True);y=g-rf[a:z];al=ols(y,(mk-rf)[a:z]);sc[k]=al[1];net=sim(w,a,z)
            s=f'{k:16} net {net:5.2f} fall {fall(g):4.0f} avg beta {al[2]:.2f} alpha {al[0]:+.2f} t {al[1]:+.2f} turn {to*100:.0f}%'
            for q,r,dv,f in [('mkt',mk,div,d1)]+([('SPY',spy,div,s1),('XLK',xlk,tdiv,x1)] if a>=E else []):
                be=ols(y,r[a:z]-rf[a:z]);sv=min(y.std()/(r-rf)[a:z].std(),1);s+=f' | {q} mix same beta {sim(float(min(be[2],1)),a,z,r,dv,first=f):.2f} same vol {sim(float(sv),a,z,r,dv,first=f):.2f}'
            print(s)
        if best is None: best=max(sc,key=sc.get);print('SELECTED',best)
    for k in dict.fromkeys(['V1 DY+BM 50-100',best]):
        w=V[k]
        for nm,a,z in(('select',A,C),('check',C,Z)):
            lo=np.searchsorted(Jx,a,'right')-1;hi=np.searchsorted(Jx,z-1,'right');m=sim(w,a,z);x=[]
            for s in range(1,hi-lo): u=w.copy();u[lo:hi]=np.roll(w[lo:hi],s);x.append(sim(u,a,z))
            x=np.array(x);be=ols(sim(w,a,z,tax=0,path=True)[0]-rf[a:z],(mk-rf)[a:z])[2]
            q=np.array([[sim(w,i,i+120),sim(float(be),i,i+120),sim(1.,i,i+120)] for i in range(a,z-119)])
            print(k,nm,f'net {m:.2f} beats {np.mean(m>x)*100:.0f}% of {len(x)} shifts (median {np.median(x):.2f}) | 10y starts {len(q)}: mean rule/same-beta mix/market {q.mean(0).round(1)} median {np.median(q,0).round(1)} beats mix {np.mean(q[:,0]>q[:,1])*100:.0f}% market {np.mean(q[:,0]>q[:,2])*100:.0f}%')
