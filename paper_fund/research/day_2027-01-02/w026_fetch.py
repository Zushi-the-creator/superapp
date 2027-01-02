import urllib.request,json,time,csv
for t in ['XLK','SPY','QQQ']:
    u=f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2=1798761600&interval=1d'
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'})))['chart']['result'][0]
    d=[(time.strftime('%Y-%m-%d',time.gmtime(a)),c) for a,c in zip(r['timestamp'],r['indicators']['adjclose'][0]['adjclose']) if c]
    csv.writer(open(t+'.csv','w')).writerows(d); print(t,d[0],d[-1]); time.sleep(1)
