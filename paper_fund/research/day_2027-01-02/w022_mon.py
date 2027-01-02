import sys;S='/tmp/claude-0/s/407773499896/scratchpad/';sys.argv=['x',S+'d3'];sys.path.insert(0,'/home/user/superapp/paper_fund/tools')
import json,scan,signals
F=scan.feats();sc=signals.scores(F);P=json.load(open('/home/user/superapp/paper_fund/portfolio.json'));O=P['orders']
print('asof',scan.ASOF);U=sorted(F,key=lambda t:-F[t]['dv'])[:600]
print('ATR>=15 in 600:',[(t,round(F[t]['atr'],1),round(F[t]['px'],1),F[t]['mom'] and round(F[t]['mom'],2)) for t in U if F[t]['atr']>=15])
def B(x,n):return sorted([t for t in U if F[t]['mom'] is not None and F[t]['px']>=15 and F[t]['atr']<x],key=lambda t:-F[t]['mom'])[:n]
def R(r,x):return signals.top(sc,r,10,lambda t:F[t]['px']>=10 and F[t]['atr']<x)
def BR(x):return sorted([t for t in U if F[t]['px']>=10 and F[t]['atr']<x and F[t]['hi'] and F[t]['hi']>=.95 and F[t]['sma50']>0],key=lambda t:-F[t]['atr'])[:10]
fs=dict(main=lambda x:B(x,5),switch=lambda x:B(x,10),weekly_mom=lambda x:R('mom252_over_vol',x),monthly=lambda x:R('mom252_over_vol',x),daily=lambda x:R('rev5',x),weekly_panic=lambda x:R('volspike_down',x),breakout_preveto=BR)
for s,f in fs.items():
    o=[x['ticker'] for x in O if x['sleeve']==s.split('_pre')[0] and x['side']=='BUY'];b=f(15)
    print(s,'orders==15%:',set(o)==set(b),o if set(o)!=set(b) else '','|',{x:(sorted(set(f(x))-set(b)),sorted(set(b)-set(f(x)))) for x in(8,10,12,20,999)},'| max ATR held',round(max(F[t]['atr'] for t in b),1))
