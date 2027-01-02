import numpy as np,requests,os,sys,time
from concurrent.futures import ThreadPoolExecutor
S='/tmp/claude-0/s/407773499896/scratchpad/';D=S+'hist_dead/data/finra/';os.makedirs(D,exist_ok=True)
d=np.load(S+'h3/hist.npz')['dates'];d=d[d>=np.datetime64('2015-12-28')][::5]
J=[]
for x in d:
    y=str(x).replace('-','')
    J+=[p+y for p in (['CNMSshvol'] if y>'20180810' else ['FNSQshvol','FNYXshvol'])]
stop=[]
def g(f):
    if stop or os.path.exists(D+f): return 0
    try:
        r=requests.get(f'https://cdn.finra.org/equity/regsho/daily/{f}.txt',timeout=30)
        if r.status_code==200: open(D+f,'wb').write(r.content);return 200
        if r.status_code==429: stop.append(1)
        return r.status_code
    except Exception as e: return -1
t=time.time()
with ThreadPoolExecutor(8) as ex: o=list(ex.map(g,J))
import collections;print(len(J),collections.Counter(o),[j for j,q in zip(J,o) if q not in(0,200)][:8],time.time()-t)
