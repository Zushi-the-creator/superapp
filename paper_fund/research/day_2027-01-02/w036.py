import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from eng35 import *
import csv
G=[(int(x[0].replace('-','')),float(x[1])) for x in list(csv.reader(open(sys.argv[4])))[1:] if x[1] not in('','.')];gd=np.array([x[0] for x in G]);gy=np.array([x[1] for x in G])
days=dd_.astype(int);ld={}
for q in days: ld.setdefault(q//100,[]).append(q)
sp=np.full(n,np.nan) # sp[i] = spread known before month i starts
for i in range(1,n):
    if d[i-1]>=196201:
        q=ld[d[i-1]][-2];k=np.searchsorted(gd,q,'right')-1;assert q-gd[k]<100;sp[i]=gy[k]-rf[i-1]*1200
S0=ix(196203)
def band(lo,hi,out=0.):
    w=np.ones(n);s=1.
    for i in range(S0-1,n):
        if sp[i]<lo:s=out
        elif sp[i]>hi:s=1.
        w[i]=s
    return w
inv=np.nan_to_num(sp,nan=9)<0;rec=np.array([inv[max(0,i-12):i].any() for i in range(n)]) # last 12 months before i
v1=band(0,.25);v8=np.ones(n);s=1.
for i in range(S0-1,n):
    t=min(max(sp[i]/1.5,0),1)
    if abs(t-s)>=.25 or(t in(0.,1.) and abs(t-s)>.1):s=t
    v8[i]=s
W={'V1 band':v1,'V2 no band':band(0,0),'V3 12m after':np.where(inv|rec,0.,1.),'V4 half out':band(0,.25,.5),'V5 6m late':np.r_[np.ones(6),v1[:-6]],'V6 below .5':band(.5,.75),'V7 re-steepen':np.where(~inv&rec,0.,1.),'V8 sliding':v8}
def sm(w,a,z,r=mk,dv=div,tax=.25,c=.0005,first=d1,path=False):
    h=w[a]*(1-c);b=w[a]*1.;q=(1-w[a])*(1-c);cf=gy_=inc=0.;vp=1.;o=[];to=0
    for i in range(a,z):
        rr,f2=r[i],rf[i]
        if i>a and w[i]!=w[i-1]:
            x1=first[i];f1=rf[i]/nd[i];h*=1+x1;q*=1+f1;inc+=q*f1/(1+f1);v=h+q;m=w[i]*v-h;k=2*c*abs(m);to+=abs(m)/v
            if m<0:gy_+=-m/h*(h-b)-k;b*=1+m/h
            else:b+=m;gy_-=k
            h+=m;q-=m;s=1-k/v;h*=s;q*=s;rr=(1+r[i])/(1+x1)-1;f2=rf[i]-f1
        e=h*dv[i];inc+=e;b+=e;h*=1+rr;inc+=q*f2;q*=1+f2
        if d[i]%100==12 or i==z-1:
            if i==z-1:gy_+=h-b-c*(h+q);h*=1-c;q*=1-c
            if gy_>=0:u=min(cf,gy_);cf-=u;t=tax*(gy_-u+inc)
            else:u=min(-gy_,inc);cf+=-gy_-u;t=tax*(inc-u)
            s=1-t/(h+q);h*=s;q*=s;b*=s;gy_=inc=0.
        v=h+q;o.append(v/vp-1);vp=v
    return (np.array(o),to/((z-a)/12)) if path else (vp**(12/(z-a))-1)*100
A,C,E,Z=S0,ix(200206),ix(199901),n
print('engine check, w=1:',round(sm(np.ones(n),C,Z),3),'=',round(sim(1.,C,Z),3),'| spread now %.2f'%sp[-1])
ep=[];
for i in range(S0-1,n):
    if v1[i]<v1[i-1]:ep.append([int(d[i]),None])
    if v1[i]>v1[i-1] and ep:ep[-1][1]=int(d[i])
print('V1 out periods',ep);best=None
for nm,a,z in(('SELECT 1962-03..2002-05',A,C),('CHECK 2002-06..2026-10',C,Z),('1999+',E,Z),('FULL',A,Z)):
    print('\n==',nm,'market held net %.2f fall %.0f'%(sim(1.,a,z),fall(mk[a:z])),'' if a<E else 'SPY %.2f XLK %.2f'%(sim(1.,a,z,spy,div,first=s1),sim(1.,a,z,xlk,tdiv,first=x1)));sc={}
    for k,w in W.items():
        g,to=sm(w,a,z,tax=0,path=True);y=g-rf[a:z];al=ols(y,(mk-rf)[a:z]);sc[k]=al[1]
        s=f'{k:13} net {sm(w,a,z):5.2f} pretax {(np.prod(1+g)**(12/(z-a))-1)*100:5.2f} fall {fall(g):4.0f} in {w[a:z].mean()*100:.0f}% beta {al[2]:.2f} alpha {al[0]:+.2f} t {al[1]:+.2f} turn {to*100:.0f}%'
        for q,r,dv,f in [('mkt',mk,div,d1)]+([('SPY',spy,div,s1),('XLK',xlk,tdiv,x1)] if a>=E else []):
            be=ols(y,r[a:z]-rf[a:z]);sv=min(y.std()/(r-rf)[a:z].std(),1);s+=f' | {q} mix beta {sim(float(min(be[2],1)),a,z,r,dv,first=f):.2f} vol {sim(float(sv),a,z,r,dv,first=f):.2f}'
        print(s)
    if best is None:best=max(sc,key=sc.get);print('SELECTED',best)
for k in dict.fromkeys(['V1 band',best]):
    w=W[k]
    for nm,a,z in(('select',A,C),('check',C,Z)):
        m=sm(w,a,z);x=[]
        for s in range(3,z-a,3):u=w.copy();u[a:z]=np.roll(w[a:z],s);x.append(sm(u,a,z))
        x=np.array(x);be=ols(sm(w,a,z,tax=0,path=True)[0]-rf[a:z],(mk-rf)[a:z])[2]
        q=np.array([[sm(w,i,i+120),sim(float(be),i,i+120),sim(1.,i,i+120)] for i in range(a,z-119)])
        print(k,nm,f'net {m:.2f} beats {np.mean(m>x)*100:.0f}% of {len(x)} shifts (median {np.median(x):.2f}) | {len(q)} 10y starts mean rule/mix/market {q.mean(0).round(1)} median {np.median(q,0).round(1)} beats mix {np.mean(q[:,0]>q[:,1])*100:.0f}% market {np.mean(q[:,0]>q[:,2])*100:.0f}%')
print('\ncrashes, market / rule (avg weight), pretax')
for nm,a,z in(('1973-74',197301,197409),('1987',198709,198711),('2000-02',200004,200209),('2007-09',200711,200902),('2020',202002,202003),('2022',202201,202209)):
    i,j=ix(a),ix(z)+1;print(nm,f'mkt {100*np.prod(1+mk[i:j])-100:.0f}',{k:(round(float(100*np.prod(1+sm(W[k],i,j,tax=0,path=True)[0])-100)),round(float(W[k][i:j].mean()),2)) for k in dict.fromkeys(['V1 band',best])})
