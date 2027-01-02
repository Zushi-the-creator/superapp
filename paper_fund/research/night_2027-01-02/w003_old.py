"""Older checks: French BusEq + FRED 10y. Close-to-close, signal acts two closes later."""
import re,w003_ab as ab;from w003_ab import *
def ff(n):
    rows=[];
    for l in open('../r2/ff/'+n,encoding='latin1'):
        p=[x.strip() for x in l.split(',')]
        if re.fullmatch(r'\d{8}',p[0]): rows.append([float(x) for x in p if x!=''])
        elif rows: break
    return np.array(rows)
F=ff('F-F_Research_Data_Factors_daily.csv');I=ff('12_Industry_Portfolios_Daily.csv');hdr=[l for l in open('../r2/ff/12_Industry_Portfolios_Daily.csv',encoding='latin1') if 'BusEq' in l][0];c=[x.strip() for x in hdr.split(',')].index('BusEq')
d=np.intersect1d(F[:,0],I[:,0]);F=F[np.isin(F[:,0],d)];I=I[np.isin(I[:,0],d)]
g=[l.strip().split(',') for l in open('dgs10.csv')][1:];gd=np.array([int(x[0].replace('-','')) for x in g if x[1] not in('','.')]);gy=np.array([float(x[1]) for x in g if x[1] not in('','.')])/100
rf=F[:,4]/100;mk=F[:,1]/100+rf;te=I[:,c]/100;y=gy[np.clip(np.searchsorted(gd,d,side='right')-1,0,None)];n=len(d)
br=np.zeros(n)
for i in range(1,n):
    a,b=y[i-1],y[i];m=20;dur=a/2*sum((1+b/2)**-np.arange(1,m+1))+(1+b/2)**-m;br[i]=dur-1+a/252
yr=(d//10000).astype(int);W0=lambda r:np.cumprod(1+r)
px={'tech':W0(te),'mkt':W0(mk),'bond':W0(br)}
# fill at close i+1: open of day i+1 := close of day i+1 -> shift so that O[i]=C[i]
def go(name,Cs,W,a,b):
    e,fv,to,dd=sim(Cs,Cs,W,rf,yr,a,b);s=stats(e,fv,rf[a:b]);o=f"{name:34} {int(d[a])}-{int(d[b-1])} aftertax {s['cagr']:.1f} Sh {s['sh']:.2f} dd {s['dd']:.0f} turn {to:.1f}{' STOPPED' if dd else ''}"
    for t in('tech','mkt'):
        p=np.stack([px[t]]*2,1);k,q=match(p,s['vol'],rf,yr,a,b,stop=9);o+=f" | {t}@k{k:.2f} {q['cagr']:.1f} diff {s['cagr']-q['cagr']:+.1f} t{tb(s['r'],q['r']):+.1f}"
    print(o)
j=lambda x:int(np.searchsorted(d,x));E=[19640102,19800102,20000103,20150102,20270101]
T=px['tech'];W=volw(T,63,1.5,.25,1);W2=volw(T,21,1.5,.25,1)
for a,b in list(zip(E,E[1:]))+[(19640102,20000103)]: go('A pick on French tech',T[:,None],W,j(a),j(b))
Cs=np.stack([T,px['bond']],1);R=np.full_like(Cs,np.nan);R[1:]=Cs[1:]/Cs[:-1]-1
for wt in('iv','fix'):
    W=sleeves(R,Cs,None,wt,63,start=300)
    for a,b in list(zip(E,E[1:]))+[(19640102,20000103)]: go(f'B tech+10y {wt}',Cs,W,j(a),j(b))
