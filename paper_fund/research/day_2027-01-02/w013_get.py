import json,time,requests,numpy as np,pickle
P={}
for t in 'SPY XLK EFA EEM TLT IEF GLD SLV DBC USO UNG DBA UUP FXE FXY FXB FXA VNQ HYG BIL XLP XLU XLV XLY XLF XLI XLB XLE AQMIX AMFAX DBMF KMLM CTA WTMF BTAL ^VIX'.split():
    r=requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}',params=dict(period1=883612800,period2=int(time.time()),interval='1d'),headers={'User-Agent':'Mozilla/5.0'},timeout=20)
    if r.status_code in(403,429): print('STOP',t,r.status_code);break
    try:
        j=r.json()['chart']['result'][0];q=j['indicators']['quote'][0];a=np.array(j['indicators'].get('adjclose',[{'adjclose':q['close']}])[0]['adjclose'],float)
        o=np.array(q['open'],float);c=np.array(q['close'],float)
        P[t]=(np.array(j['timestamp'])//86400,o*a/c,a);print(t,len(c),np.datetime64(int(P[t][0][0]),'D'),np.datetime64(int(P[t][0][-1]),'D'),int(np.isnan(a).sum()),end=' | ')
    except Exception as e: print('ERR',t,repr(e)[:60])
    time.sleep(.3)
pickle.dump(P,open('etf.pkl','wb'))
