"""Round 2: the switch with real momentum ETFs (no survivorship bias, one trade instead of ten). Usage: etf_switch.py"""
import json, numpy as np, requests, time
def get(t):
    r = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}', params=dict(period1=1104537600, period2=int(time.time()), interval='1d'), headers={'User-Agent': 'Mozilla/5.0'}, timeout=20).json()['chart']['result'][0]; q = r['indicators']['quote'][0]; a = np.array(r['indicators']['adjclose'][0]['adjclose'], float); o, c = np.array(q['open'], float), np.array(q['close'], float)
    return {int(x) // 86400: (o[i] * a[i] / c[i], a[i], c[i]) for i, x in enumerate(r['timestamp'])}
P = {t: get(t) for t in ('SPY', 'XLK', 'QQQ', 'MTUM', 'SPMO', 'PDP', 'QMOM', 'SMH')}; days = sorted(P['SPY']); spy = np.array([P['SPY'][d][2] for d in days]); dd = np.array([spy[i] / spy[max(0, i - 251):i + 1].max() - 1 for i in range(len(days))]); dt = np.array(days, 'M8[D]'); yr = dt.astype('M8[Y]').astype(int)
def sim(base, alt, h=90, lo=.07, a=0, hi=.15):
    i = a; v = 1.; cost = 1.; cur = base; end = None; cv = []; gy = 0.; c = .0005; nsw = 0; ent = P[base][days[i]][0]
    while i < len(days) - 1:
        d = days[i + 1]; tgt = cur
        if cur == base and alt and -hi < dd[i] <= -lo: tgt, end = alt, i + h
        elif cur == alt and alt and i >= end and not (-hi < dd[i] <= -lo): tgt = base
        elif cur == alt and alt and i >= end: end = i + h
        if tgt != cur: v *= P[cur][d][0] / P[cur][days[i]][1] * (1 - c) if d in P[cur] else 1; gy += v - cost; v *= 1 - c; cost = v; v *= P[tgt][d][1] / P[tgt][d][0]; cur = tgt; nsw += 1
        else: v *= P[cur][d][1] / P[cur][days[i]][1]
        if yr[i + 1] != yr[min(i + 2, len(days) - 1)] and gy > 0: t = .25 * gy; cost *= 1 - t / v; v -= t; gy = 0.
        cv.append(v); i += 1
    v -= .25 * max(gy + v - cost, 0); cv = np.array(cv); return v ** (252 / len(cv)) * 100 - 100, (cv / np.maximum.accumulate(cv) - 1).min() * 100, nsw
for alt in ('PDP', 'MTUM', 'SPMO', 'QMOM', 'SMH', 'QQQ'):
    a = max(252, days.index(min(P[alt])) + 1); print(f'\n{alt} since {dt[a]}:  XLK held {sim("XLK", None, a=a)[0]:.1f}% ({sim("XLK", None, a=a)[1]:.0f}) | {alt} held {sim(alt, None, a=a)[0]:.1f}% | SPY held {sim("SPY", None, a=a)[0]:.1f}%')
    for lo in (.05, .07, .10): print(f'  fall {lo*100:.0f}%: ' + ' | '.join(f'h{h} {x[0]:.1f}% ({x[1]:.0f}) {x[2]} trades' for h in (42, 63, 90, 126) for x in [sim('XLK', alt, h, lo, a)]))
