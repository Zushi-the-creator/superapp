import urllib.request,json,time,re,numpy as np,pandas as pd
S='/tmp/claude-0/s/407773499896/scratchpad/'
P={}
for t in ('XLK','SPY','^IRX'):
    r=json.load(urllib.request.urlopen(urllib.request.Request(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2=1798848000&interval=1d',headers={'User-Agent':'Mozilla/5.0'})))['chart']['result'][0]
    P[t]=pd.Series(r['indicators']['adjclose'][0]['adjclose'],index=pd.to_datetime(r['timestamp'],unit='s').normalize()).dropna(); time.sleep(1)
p=pd.DataFrame({k:P[k] for k in('XLK','SPY')}).dropna(); p.to_pickle('p.pkl'); P['^IRX'].to_pickle('irx.pkl')
print(p.index[0],p.index[-1]); y=len(p)/252; print('cagr',((p.iloc[-1]/p.iloc[0])**(1/y)-1)*100)
def ols(a,b,lag=3):
    X=np.c_[np.ones(len(b)),b];B=np.linalg.lstsq(X,a,rcond=None)[0];e=a-X@B;XX=np.linalg.inv(X.T@X);S_=(X*e[:,None]).T@(X*e[:,None])
    for l in range(1,lag+1):
        G=(X[l:]*e[l:,None]).T@(X[:-l]*e[:-l,None]);S_+=(1-l/(lag+1))*(G+G.T)
    se=(XX@S_@XX)**.5;o=(e@e/(len(a)-2)*XX)**.5;return B[1],B[0]*1200,B[0]/o[0,0],B[0]/se[0,0]
m=p.resample('ME').last().pct_change().dropna(); rf=(P['^IRX'].resample('ME').last().shift(1)/1200).reindex(m.index).ffill()
for n,z in (('all',slice(None)),('<2010',slice(None,'2009')),('>=2010',slice('2010',None))):
    a,b,r=m.XLK[z],m.SPY[z],rf[z]; d=a-b; l=np.log1p(a)-np.log1p(b)
    print(n,len(a),'simple diff %.2f t %.2f | log diff %.2f t %.2f'%(d.mean()*1200,d.mean()/d.std()*len(d)**.5,l.mean()*1200,l.mean()/l.std()*len(d)**.5),'| rf',round(r.mean()*1200,2),'| beta,alpha,t,t_NW (rf) %.2f %.2f %.2f %.2f'%ols((a-r).values,(b-r).values),'| rf=0 %.2f %.2f %.2f %.2f'%ols(a.values,b.values),'| log rf=0 %.2f %.2f %.2f %.2f'%ols(np.log1p(a).values,np.log1p(b).values), 'sharpe',round(float((a-r).mean()/a.std()*12**.5),2),round(float((b-r).mean()/b.std()*12**.5),2))
w=2520;g=(p/p.shift(w)).dropna()**(.1)-1;e=(g.XLK-g.SPY)*100;print('10y daily windows n',len(e),'wins',(e>0).mean(),'median',e.median(),'nonoverlap',len(p)/w)
dd=p/p.cummax()-1;print(dd.min(),dd.idxmin()); pk=p.XLK[:'2000-12'].idxmax();print(pk,p.XLK['2003':][p.XLK['2003':]>=p.XLK[pk]].index[0])
def fr(f):
    rows=[];h=None;pv=None
    for l in open(f,encoding='latin1'):
        q=[x.strip() for x in l.split(',')]
        if re.fullmatch(r'\d{6}',q[0]):
            if not rows:h=pv
            rows.append([float(x) for x in q if x])
        elif rows:break
        if l.strip():pv=[x for x in q if x]
    return pd.DataFrame([r[1:] for r in rows],index=[int(r[0]) for r in rows],columns=h)
import glob
I=fr(S+'res6/data/12_Industry_Portfolios.csv');F=fr(S+'res6/data/F-F_Research_Data_Factors.csv');ix=I.index.intersection(F.index);I,F=I.loc[ix],F.loc[ix];mk=F['Mkt-RF']+F.RF;print(ix[0],ix[-1])
t=I.BusEq; print('tech alpha vs mkt 1926- beta,a,t,NW',np.round(ols((t-F.RF).values/100,F['Mkt-RF'].values/100),2)); d=np.log1p(t/100)-np.log1p(mk/100);print('log excess/y',d.mean()*1200,'t',d.mean()/d.std()*len(d)**.5)
L=np.log1p(I.values/100);M=np.log1p(mk.values/100);c=np.r_[np.zeros((1,12)),L.cumsum(0)];k=np.r_[0,M.cumsum()];tc=list(I.columns).index('BusEq')
e=(c[120:,tc]-c[:-120,tc])-(k[120:]-k[:-120]);print('10y tech wins',(e>0).mean(),'nonoverlap by offset (wins/n):',[((e[o::120]>0).sum(),len(e[o::120])) for o in range(0,120,24)])
ann=lambda v:(np.exp(v/10)-1)*100
def ld(i):
    b=(c[i]-c[i-120]).argmax();return ann(c[i+120,b]-c[i,b])-ann(k[i+120]-k[i]),I.columns[b]
al=np.array([ld(i)[0] for i in range(120,len(M)-119)]);print('leader all months mean',al.mean(),'median',np.median(al),'wins',(al>0).mean())
yr=np.array([ld(i)[0] for i in range(120,len(M)-119,12)]);print('yearly',len(yr),yr.mean(),np.median(yr))
T=[];
for o in range(0,120,12):
    x=np.array([ld(i)[0] for i in range(120+o,len(M)-119,120)]);T.append((len(x),round(x.mean(),2),round(x.mean()/x.std(ddof=1)*len(x)**.5,2)))
print('8 nonoverlap by start (n,mean,t)',T);print('offset0',[(int(ix[i]),ld(i)[1],round(ld(i)[0],1)) for i in range(120,len(M)-119,120)])
# random-industry control
rn=np.array([[ann(c[i+120,b]-c[i,b])-ann(k[i+120]-k[i]) for b in range(12)] for i in range(120,len(M)-119,12)]);print('average industry, same dates',rn.mean())
