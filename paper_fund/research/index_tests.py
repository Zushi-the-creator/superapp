"""SPY since 1993 (no survivorship). (1) turn-of-month E002, (2) what the SPY state says about the next 90 sessions (the rule gap)."""
import requests, numpy as np, pandas as pd, time
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
def y(t):
    x = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}', params=dict(period1=0, period2=int(time.time()), interval='1d'), headers=UA, timeout=20).json()['chart']['result'][0]
    q = x['indicators']['quote'][0]; d = pd.to_datetime(np.array(x['timestamp']) + x['meta']['gmtoffset'], unit='s').normalize()
    return pd.DataFrame(dict(o=q['open'], c=q['close'], a=x['indicators']['adjclose'][0]['adjclose']), index=d).dropna()
s, v = y('SPY'), y('%5EVIX'); r = s.a.pct_change(); rng = np.random.default_rng(1)
print('SPY', s.index[0].date(), s.index[-1].date(), len(s))
m = s.index.to_period('M'); fromstart = s.groupby(m).cumcount(); toend = s[::-1].groupby(m[::-1]).cumcount()[::-1]
tom = (toend == 0) | (fromstart <= 2)
print('\n(1) turn of month: last day + first 3. mean daily %, diff t; net per cycle after 0.10% round trip')
for a, b in (('1993', '2005'), ('2006', '2026'), ('2016', '2026')):
    w = slice(a, b); x, z = r[w][tom[w]].dropna(), r[w][~tom[w]].dropna(); d = x.mean() - z.mean(); t = d / np.sqrt(x.var() / len(x) + z.var() / len(z))
    cyc = (1 + r[w][tom[w]]).groupby((pd.Series(m, s.index)[w][tom[w]] + (toend[w][tom[w]] == 0).astype(int).values)).prod() - 1 - .001
    print(f'{a}-{b} TOM {x.mean()*100:.3f} other {z.mean()*100:.3f} diff {d*100:+.3f} t={t:+.2f} | cycles {len(cyc)} net mean {cyc.mean()*100:+.2f}% win {(cyc>0).mean()*100:.0f}%')
hi = s.c.rolling(252).max(); dd = s.c / hi - 1; gap = s.c / s.c.rolling(200).mean() - 1; vx = v.c.reindex(s.index).ffill()
st = pd.Series('FULL', s.index)
st[(gap < 0) & (gap >= -.02)] = 'HALF: <=2% under SMA200'; st[gap < -.02] = 'GAP: >2% under SMA200'; st[dd < -.20] = 'GAP: dd>20%'
st[(dd <= -.15) & (dd >= -.20)] = 'HALF: dd15-20'; st[(dd <= -.07) & (dd > -.15)] = 'DANGER'; st[vx > 40] = 'VIX>40'; st[dd.isna()] = None
f = s.a.shift(-91) / s.a.shift(-1) - 1
mn = s.a[::-1].rolling(90).min()[::-1].shift(-1) / s.a - 1
print('\n(2) next 90 sessions of SPY by rule state. episodes = runs separated by >=20 sessions')
for k, g in pd.DataFrame(dict(st=st, f=f, mn=mn)).dropna().groupby('st'):
    p = np.array([s.index.get_loc(i) for i in g.index]); ep = np.concatenate([[0], np.cumsum(np.diff(p) >= 20)]); e = g.f.groupby(ep).mean().values
    bs = [rng.choice(e, len(e)).mean() for _ in range(2000)]
    print(f'{k:26} days {len(g):5} eps {len(e):3} mean {g.f.mean()*100:+5.1f}% ep-mean {e.mean()*100:+5.1f} [{np.percentile(bs,5)*100:+.1f},{np.percentile(bs,95)*100:+.1f}] up {(g.f>0).mean()*100:.0f}% p10 {g.f.quantile(.1)*100:+.1f} sd {g.f.std()*100:.1f} worst-low p10 {g.mn.quantile(.1)*100:.0f}%')
