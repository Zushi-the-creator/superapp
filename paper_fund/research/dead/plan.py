import pickle,json,re,numpy as np,collections
H='/tmp/claude-0/s/407773499896/scratchpad/hist_dead/'
q=pickle.load(open(H+'data/q.pkl','rb'));C,un,N,by,meta,cut,d=pickle.load(open(H+'data/cand.pkl','rb'))
main={'NYSE','NASDAQ','AMEX','NYSE MKT','NYSE ARCA','BATS'}
P={}
SP=re.compile(r'acquisition|SPAC|merger corp',re.I)
def put(k,x,pr):
    if k not in P:P[k]=(pr,x)
nl=[]
for k,x in q.items():
    if x['why']=='alive' and x['ex'] in main: continue
    nan=np.isnan(x['r'])
    if not nan and x['r']>=.12: put(k,x,1)
    elif nan and x['why']=='dead':
        nl.append((k,x))
    if x['why']=='Q' and x['p']<25: put(k,x,2)
    if x['ex'] not in main and x['p']<7: put(k,x,2)
print('now',len(P),'nolast dead',len(nl),'len yrs',collections.Counter(k[1][:4]>='2020' for k,_ in nl))
for c in(20,50,80,120,200):print(c,sum(x['p']<c for _,x in nl),sum(x['p']<c and not SP.search(x['nm']) and k[2]>'2016-02' and k[1]<'2026' for k,x in nl))
print([(k,round(x['p']),x['nm'][:20],x['nrows']) for k,x in sorted(nl,key=lambda a:a[1]['p'])[:60]])
for t in ['SIVBQ','FRCB','BBBYQ','JCPNQ','CPPRQ','SHLDQ','HTZGQ','CHKAQ','SUNEQ','SUNE','LKNCY','EVGRF','DNRCQ','WLL','OAS','LINE','LINEQ','SBNY','PCG','MNKKQ','INTEQ','FTRCQ','FTR','WINMQ','NKLAQ','NKLA','FSRNQ','SAVEQ','FLYYQ','CNCE','LTHM']: print(t,[(r['exchange'],r['startDate'],r['endDate']) for r in by.get(t,[])],any(k[0]==t for k in P))
pickle.dump((P,nl),open(H+'data/plan.pkl','wb'))
