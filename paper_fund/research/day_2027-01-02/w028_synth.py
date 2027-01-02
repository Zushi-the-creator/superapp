"""known answer: a stock = beta x SPY + (1-beta) x bill + add a year (+ noise), traded by all nine books on their real schedules"""
import sys, json, csv, os, numpy as np, datetime as dt, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hurdle
H = os.path.dirname(os.path.abspath(__file__)); F = H + '/hist.json'
if not os.path.exists(F):
    O = {}
    for t in ('SPY', '^IRX', 'XLK'):
        r = requests.get('https://query1.finance.yahoo.com/v8/finance/chart/' + t.replace('^', '%5E'), params=dict(range='10y', interval='1d'), headers={'User-Agent': 'Mozilla/5.0'}, timeout=20); r.raise_for_status(); x = r.json()['chart']['result'][0]; q = x['indicators']['quote'][0]
        O[t] = [[dt.datetime.fromtimestamp(s + x['meta']['gmtoffset'], dt.timezone.utc).strftime('%Y-%m-%d'), *v] for s, *v in zip(x['timestamp'], q['open'], q['high'], q['low'], q['close'], q['volume'], x['indicators']['adjclose'][0]['adjclose']) if None not in v]
    json.dump(O, open(F, 'w'))
def make(name, beta=1.3, add=0., noise=0., slip=0., seed=1, days=None):
    B = json.load(open(F)); S = B['SPY'][-days:] if days else B['SPY']; B['SPY'] = S; cal = [r[0] for r in S]; irx = {r[0]: r[4] for r in B['^IRX']}; rng = np.random.default_rng(seed); c = 100.; syn = []; v = list(irx.values())[0]
    for i, r in enumerate(S):
        f = r[6] / r[4]
        if i:
            p = S[i - 1]; v = irx.get(p[0], v); rf = v / 100 * (dt.date.fromisoformat(r[0]) - dt.date.fromisoformat(p[0])).days / 360; on = r[1] * f / p[6] - 1; o = c * (1 + rf + beta * (on - rf)); full = r[6] / p[6] - 1; c = c * (1 + rf + beta * (full - rf) + add / 252 + noise / 252 ** .5 * rng.standard_normal())
        else: o = c
        syn.append([r[0], o, max(o, c), min(o, c), c, 1, c])
    B['SYN'] = syn; X = {t: {r[0]: r for r in B[t]} for t in ('SYN', 'XLK')}
    # raw SPY close is not dividend adjusted; XLK raw without DIV rows is enough for the waiting time
    books = dict(mix=['core', 'main', 'lab'], **{b: [b] for b in ('switch', 'breakout', 'revision', 'random', 'daily', 'weekly_mom', 'weekly_panic', 'monthly')}); cap = {s: 100000 for s in books if s != 'mix'} | dict(core=40000, main=40000, lab=20000); TR = []; EQ = {d: {} for d in cal}
    for g, L in books.items():
        led = hurdle.Ledger(sum(cap[s] for s in L)); plan = {}   # session -> (sell, buy name, due)
        if g == 'mix': seq = [(1, 'SYN', None)]
        else:
            hold = dict(daily=1, weekly_mom=5, weekly_panic=5, monthly=21).get(g, 90); seq = []; i = 1
            while i < len(cal):
                seq.append((i, 'SYN', i + hold)); i += hold
                if g in ('switch', 'random', 'revision'): seq.append((i, 'XLK', None)); i += 40
        seq = {i: (t, e) for i, t, e in seq}; s = L[0]
        for i, d in enumerate(cal):
            def tr(**k): TR.append(dict(id=len(TR) + 1, date=d, sleeve=s, fee=0, **k)); led.do(TR[-1])
            if i in seq:
                for (_, t), q in list(led.q.items()):
                    if q: tr(ticker=t, side='SELL', qty=q, price=X[t][d][1] * (1 - slip))
                owe = hurdle.T({y: v for y, v in led.Y.items() if y < d[:4]}) - led.paid
                if owe > .01: tr(ticker='TAX', side='TAX', qty=1, price=owe)
                t, e = seq[i]; px = X[t][d][1] * (1 + slip); v = led.cash - max(0, hurdle.T(led.Y) - led.paid); tr(ticker=t, side='BUY', qty=v / px, price=px, signal=cal[i - 1], exit_due=(cal[e] if e and e < len(cal) else '2099-01-01') if e else None)
            EQ[d][g] = led.cash + sum(q * X[t][d][4] for (_, t), q in led.q.items()) - max(0, hurdle.T(led.Y) - led.paid)
    D = f'{H}/case_{name}'; os.makedirs(D, exist_ok=True); json.dump(dict(books=books, start_capital=cap, trades=TR), open(D + '/portfolio.json', 'w')); json.dump(B, open(D + '/bars.json', 'w'))
    with open(D + '/equity.csv', 'w') as h: w = csv.DictWriter(h, ['date', *books]); w.writeheader(); [w.writerow(dict(date=d, **EQ[d])) for d in cal[1:]]
if __name__ == '__main__':
  for n, k in dict(zero={}, plus5=dict(add=.05), cost=dict(slip=.0005), noise=dict(noise=.2), few=dict(days=50), two=dict(days=100)).items(): make(n, **k)
