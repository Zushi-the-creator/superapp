import pandas as pd,numpy as np,io,re
D='/tmp/claude-0/s/407773499896/scratchpad/res6/data/'
def sec(f,name):
    L=open(D+f,encoding='latin1').read().split('\n')
    i=next(k for k,l in enumerate(L) if name in l); i+=1
    while not L[i].startswith(','): i+=1
    j=i+1
    while re.match(r'\s*\d{6},',L[j]): j+=1
    x=pd.read_csv(io.StringIO('\n'.join(L[i:j])),index_col=0,skipinitialspace=True); x.columns=x.columns.str.strip(); return x
def grp(f):
    r=sec(f,'Average Value Weighted Returns -- Monthly'); n=sec(f,'Number of Firms in Portfolios'); m=sec(f,'Average Market Cap')
    assert list(r.columns)==list(n.columns)==list(m.columns) and (r.index==n.index).all() and (r.index==m.index).all()
    return r.where(r>-99)/100,n,m
ff=pd.read_csv(io.StringIO('\n'.join([',a,b,c,rf']+[l for l in open(D+'F-F_Research_Data_Factors.csv') if re.match(r'\d{6},',l)])),index_col=0)
M=(ff.a+ff.rf)/100; RF=ff.rf/100; T=sec('12_Industry_Portfolios.csv','Average Value Weighted Returns -- Monthly')['BusEq']/100
r,n,m=grp('32_Portfolios_ME_BEME_OP_2x4x4.csv'); print(list(r.columns)[16:])
c3=[r.columns[16+4*b+o] for b,o in((2,3),(3,2),(3,3))]; print('V1 cells',c3)
cap=(n*m)[c3]; V1=(r[c3].fillna(0)*cap).sum(1)/cap.where(r[c3].notna()).sum(1)
g=np.log(m/m.shift()).iloc[:, 16:]; mask=(m.index%100!=7)
print('cap growth corr with same-month ret',round(np.corrcoef(g[mask].fillna(0).values.ravel(),r.iloc[:,16:][mask].fillna(0).values.ravel())[0,1],3),'previous-month ret',round(np.corrcoef(g[mask].iloc[1:].fillna(0).values.ravel(),r.iloc[:,16:].shift()[mask].iloc[1:].fillna(0).values.ravel())[0,1],3))
q,k,w=grp('25_Portfolios_ME_NI_5x5.csv'); print(list(q.columns)[28:]); N1=q.iloc[:,28]
print('firms V1',n[c3].iloc[[-1]].values,'share of V1 cap',(cap.iloc[-1]/cap.iloc[-1].sum()).round(2).values,'| V1 firms last Oct by yr',n[c3].sum(1).iloc[::-24].head(7).to_dict())
# own tax model: units, explicit lots, FIFO not average basis
def net(x,to,div,tax=.25,cost=.0005):
    p=1.;lots=[[1-cost,1.]];cf=0
    for ym,ret in x.items():
        y=div/12; p*=1+ret-y               # ex-dividend price; dividend paid in cash, taxed, reinvested
        u=sum(l[0] for l in lots); lots.append([u*p/(p)*y/(1+ret-y)*(1-tax)*(1),p]) if y else 0
        if ym%100==6 and to:
            u=sum(l[0] for l in lots); s=u*to; gain=0; out=s
            while out>1e-12:
                z=min(out,lots[0][0]); gain+=z*(p-lots[0][1]); lots[0][0]-=z; out-=z
                if lots[0][0]<1e-12: lots.pop(0)
            gain+=cf; cf=min(gain,0); cash=s*p*(1-2*cost)-tax*max(gain,0); lots.append([cash/p,p])
    u=sum(l[0] for l in lots); gain=sum(l[0]*(p-l[1]) for l in lots)+cf
    return ((u*p*(1-cost)-tax*max(gain,0))**(12/len(x))-1)*100
def nw(y):
    e=(y-y.mean()).values;s=e@e+2*sum((1-L/7)*(e[L:]@e[:-L]) for L in range(1,7)); return y.mean()*len(e)/s**.5
for nm,R,to,cut in(('V1',V1,.45,201305),('N1',N1,.5,200805)):
  for lab,a,b in(('before',0,cut-1),('after',cut,999999),('2015+',201501,999999)):
    f=lambda s:s[(s.index>=R.index[0])&(s.index>=a)&(s.index<=b)]
    x,mk,t=f(R),f(M),f(T); base=net(mk,0,.02)
    print(nm,lab,'| own rule/mkt/tech %.1f %.1f %.1f'%(net(x,to,.02),base,net(t,0,.02)),'| pretax %.1f %.1f %.1f'%tuple(((1+s).prod()**(12/len(s))-1)*100 for s in(x,mk,t)),'| rule turnover 0/20/30/50/100:',[round(net(x,z,.02),1) for z in(0,.2,.3,.5,1)],
     '| best case rule to0 div0 %.1f vs mkt div4%% %.1f'%(net(x,0,0),net(mk,0,.04)),'| realistic div rule3 mkt2 tech1: %.1f %.1f %.1f'%(net(x,to,.03),base,net(t,0,.01)),'| tech & mkt taxed at same turnover: %.1f %.1f'%(net(mk,to,.02),net(t,to,.02)),'t pre %.2f'%nw(np.log1p(x)-np.log1p(mk)))
print('---')
for cut,lab in((200805,'after'),(201501,'2015+')):
    x=N1[N1.index>=cut]; mk=M.reindex(x.index)
    for dm in (.02,.03):
        b=net(mk,0,dm); print(lab,'mkt&rule div',dm,'mkt %.2f'%b,{z:round(net(x,z,dm)-b,2) for z in(0,.05,.08,.1,.15,.2,.25,.3,.5)})
x=N1[N1.index>=200805]; rf=RF.reindex(x.index); mk=M.reindex(x.index)-rf; t=T.reindex(x.index)-rf; y=x-rf
X=np.c_[np.ones(len(y)),mk]; b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y.values-X@b; Q=X*e[:,None]; S=Q.T@Q
for L in range(1,7): G=Q[L:].T@Q[:-L]; S+=(1-L/7)*(G+G.T)
I=np.linalg.inv(X.T@X); s=lambda q:q.mean()/q.std()*12**.5
print('N1 after, ZERO cost/turnover: alpha %.2f t %.2f, sharpe %.2f tech %.2f'%(b[0]*1200,b[0]/(I@S@I)[0,0]**.5,s(y),s(t)),'full t %.2f'%nw((np.log1p(N1)-np.log1p(M.reindex(N1.index)))))
k=q.iloc[:,28:]; k=k[k.index>=200805]; import itertools
c=(n*0+1); cw=(grp('25_Portfolios_ME_NI_5x5.csv')[1]*grp('25_Portfolios_ME_NI_5x5.csv')[2]).iloc[:,28:].reindex(k.index)
v=[((1+(k.iloc[:,list(j)]*cw.iloc[:,list(j)]).sum(axis=1)/cw.iloc[:,list(j)].sum(axis=1)).prod()) for z in(1,2,3) for j in itertools.combinations(range(7),z)]; print('pretax control: N1 beats',round(np.mean(v[0]>np.array(v))*100),'% of',len(v))
