import re,requests,time
KEY=re.search(r'os\.environ\.get\("TIINGO_API_KEY",\s*"([^"]+)"',open('/home/user/superapp/backend/data_cache.py').read()).group(1)
s=requests.Session();s.headers.update({'Authorization':'Token '+KEY,'Content-Type':'application/json'})
B='https://api.tiingo.com/'
for u,p in [('tiingo/fundamentals/meta',{}),('tiingo/daily/MON',{}),('tiingo/daily/TWTR/prices',dict(startDate='2015-01-01',format='csv')),('tiingo/daily/BBBYQ',{})]:
    r=s.get(B+u,params=p,timeout=40);print(u,r.status_code,len(r.content),r.text[:400].replace('\n','|'))
    if r.status_code==429:break
    if 'meta' in u and r.ok: open('/tmp/claude-0/s/407773499896/scratchpad/hist_dead/data/meta.json','w').write(r.text)
