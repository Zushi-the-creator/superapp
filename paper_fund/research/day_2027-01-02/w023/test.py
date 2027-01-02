import json,copy,datetime as dt,sys
import backup as K
B=json.load(open('../q3/bars.json'));P=json.load(open('/home/user/superapp/paper_fund/portfolio.json'))
must=sorted({o['ticker'] for o in P['orders']}|{'SPY','XLK','^VIX'})
base={t:[r for r in b if r[0]<'2026-12-31'] for t,b in B.items()}
memo={};
def ask(w,b):
    k=json.dumps([w,b]);memo[k]=memo.get(k) or K._ask(w,b);return copy.deepcopy(memo[k])
R,D=K.backup(list(B),'2026-12-31',base,must,ask=ask)
ok=sum(all(abs(R[t][j]-B[t][-1][j])<=max(.0051,.001*B[t][-1][j]) for j in range(1,5)) for t in R)
print('rows',len(R),'of',len(B),'all four prices match',ok,'dropped',D);print(R['XLK'],R['^VIX'])
K.time.sleep=lambda s:0
def neg(n,f):
    try: r=f();print('NOT REFUSED',n,{t:v for t,v in r[1].items() if t in('MU','PLTR')})
    except RuntimeError as e:print('refused',n,'|',str(e)[:170])
neg('before close',lambda:K.backup(list(B),'2026-12-31',base,must,now=dt.datetime(2026,12,31,16,10,tzinfo=K.NY),ask=ask))
full=B; neg('stale',lambda:K.backup(list(B),'2027-01-04',full,must,now=dt.datetime(2027,1,4,17,tzinfo=K.NY),ask=ask))
s=dict(base);s['MU']=[[r[0],*[x*2 for x in r[1:5]],r[5],r[6]*2] for r in base['MU']];neg('split in ordered name',lambda:K.backup(list(B),'2026-12-31',s,must,ask=ask))
a=dict(base);a['PLTR']=base['PLTR'][:-1]+[[base['PLTR'][-1][0],base['PLTR'][-1][1]*1.01,*base['PLTR'][-1][2:]]];neg('adjusted open',lambda:K.backup(list(B),'2026-12-31',a,must,ask=ask))
g={t:b[:-1] for t,b in base.items()};neg('gap of two sessions',lambda:K.backup(list(B),'2026-12-31',g,must,ask=ask))
import os
os.makedirs('mon',exist_ok=True);os.makedirs('fri',exist_ok=True)
json.dump({t:base[t]+[R[t]] for t in R},open('fri/bars.json','w'));json.dump({t:b+[['2027-01-04',*b[-1][1:]]] for t,b in B.items()},open('mon/bars.json','w'))
for d in('mon','fri'):os.system(f'cp ../q3/names.json {d}/')
z={t:b[-260:] for t,b in B.items()};import gzip
print('260-row gz MB',len(gzip.compress(json.dumps({t:[[r[0]]+[round(x,4) for x in r[1:]] for r in b] for t,b in z.items()}).encode()))/1e6)
