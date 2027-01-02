import pickle,re,requests,os,sys,time,threading,collections,numpy as np
from concurrent.futures import ThreadPoolExecutor
H='/tmp/claude-0/s/407773499896/scratchpad/hist_dead/';D=H+'data/px/';os.makedirs(D,exist_ok=True);CNT=H+'data/requests.txt'
KEY=re.search(r'os\.environ\.get\("TIINGO_API_KEY",\s*"([^"]+)"',open('/home/user/superapp/backend/data_cache.py').read()).group(1)
CAP=int(sys.argv[1]);n=int(open(CNT).read()) if os.path.exists(CNT) else 7
P,nl=pickle.load(open(H+'data/plan.pkl','rb'));J=[];seen=set()
def q(i,key):
    if i not in seen:seen.add(i);J.append((i,key))
def nlq(k,x):
    t=k[0]
    if k[1]>='2026' or (np.datetime64(k[2])-np.datetime64(k[1])).astype(int)<60:return
    if x['nrows']==1 or not x['ms']:q(t,k)
    else:
        m=[a[0] for a in x['ms'] if not a[2]] or ([] if len(x['ms'])<x['nrows'] else [a[0] for a in x['ms']])
        for a in m:q(a,k)
        if not m:miss.append((k,round(x['p'])))
miss=[]
for t in 'SIVBQ FRCB SBNY BBBYQ CPPRQ HTZGQ DNRCQ OAS LKNCY FSRNQ'.split():q(t,(t,'',''))
I=sorted(P.items(),key=lambda a:-np.nan_to_num(a[1][1]['r']));N=sorted([a for a in nl if not re.search('acquisition',a[1]['nm'],re.I)],key=lambda a:a[1]['p'])
for lo,hi in((.3,1e9),):
    for k,(pr,x) in I:
        if x['r']>=lo:q(k[0],k)
for k,x in N:
    if x['p']<50:nlq(k,x)
for k,(pr,x) in I:
    if x['r']>=.17:q(k[0],k)
for k,x in N:
    if 50<=x['p']<100:nlq(k,x)
for k,(pr,x) in I:
    if pr==2:q(k[0],k)
for k,(pr,x) in I:q(k[0],k)
print('planned',len(J),'miss reused',len(miss),miss[:60]);pickle.dump((J,miss),open(H+'data/jobs.pkl','wb'))
if CAP==0:sys.exit()
lk=threading.Lock();stop=[];S=requests.Session();S.headers.update({'Authorization':'Token '+KEY});S.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=15));by=[0]
def g(j):
    global n
    f=D+j[0]+'.csv'
    if os.path.exists(f):return 'have'
    with lk:
        if stop or n>=CAP:return 'cap'
        n+=1;open(CNT,'w').write(str(n))
    try:
        r=S.get(f'https://api.tiingo.com/tiingo/daily/{j[0]}/prices',params=dict(startDate='2015-01-01',format='csv'),timeout=40)
        if r.status_code==429:stop.append(1);return 429
        if r.ok and not r.text.startswith('date,'):
            if 'allocation' in r.text or 'limit' in r.text.lower():stop.append(1);return 'LIMIT'
            return 'nodata'
        if r.ok:open(f,'w').write(r.text);by[0]+=len(r.content)
        return r.status_code
    except Exception:return 'err'
t=time.time()
with ThreadPoolExecutor(12) as ex:o=list(ex.map(g,J))
print(collections.Counter(o),'requests',n,'MB',by[0]/1e6,round(time.time()-t))
