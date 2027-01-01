"""Paper-fund engine. Usage: fund.py DATADIR [--dry]   (run after the close, after fetch.py)
Fills pending orders at the first open AFTER their signal date, sells at the open on exit_due, books splits and dividends, marks to the
last close, scores due forecasts, appends equity.csv, then checks every invariant. Writes nothing if any check fails.
Trade row: id,date,sleeve,ticker,side BUY|SELL|DIV|SPLIT|TAX,qty,price,fee,... BUY/SELL price includes slippage; DIV price = cash per share;
SPLIT qty = shares added; TAX price = amount, qty 1."""
import sys, json, os, csv, subprocess, copy, functools, datetime as dt
from zoneinfo import ZoneInfo
import requests
import scan
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); DRY = '--dry' in sys.argv; SLIP = .0005; FREE = 10; TAX = .25
B = scan.B; cal = scan.cal; ASOF = scan.ASOF
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}

def bar(t, d): return next((r for r in B.get(t, []) if r[0] == d), None)

def events(t):
    r = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}', params=dict(range='1y', interval='1d', events='div,split'), headers=UA, timeout=20); r.raise_for_status()
    x = r.json()['chart']['result'][0]; e = x.get('events', {}); day = lambda s: dt.datetime.fromtimestamp(s + x['meta']['gmtoffset'], dt.timezone.utc).strftime('%Y-%m-%d')
    return [(day(v['date']), v['amount']) for v in e.get('dividends', {}).values()], [(day(v['date']), v['numerator'] / v['denominator']) for v in e.get('splits', {}).values()]

def after(ev, t, day):
    """Yahoo restates old prices for later splits; multiply by this to get the price actually traded on `day`."""
    k = 1.
    for d, r in ev(t)[1]:
        if day < d <= ASOF: k *= r
    return k

def book(P):
    """cash, positions, realized gain per sleeve from the ledger alone (average cost)."""
    out = {s: dict(cash=float(c), pos={}, cost={}, realized=0.) for s, c in P['start_capital'].items()}
    for t in P['trades']:
        b, k, q, px, fee = out[t['sleeve']], t['ticker'], t['qty'], t['price'], t.get('fee', 0); b['pos'].setdefault(k, 0); b['cost'].setdefault(k, 0.)
        if t['side'] == 'BUY': b['cash'] -= q * px + fee; b['pos'][k] += q; b['cost'][k] += q * px + fee
        elif t['side'] == 'SELL':
            c = b['cost'][k] * q / b['pos'][k]; b['cash'] += q * px - fee; b['realized'] += q * px - fee - c; b['pos'][k] -= q; b['cost'][k] -= c
        elif t['side'] == 'DIV': b['cash'] += q * px; b['realized'] += q * px
        elif t['side'] == 'SPLIT': b['pos'][k] += q
        elif t['side'] == 'TAX': b['cash'] -= px
    return out

def group(P, s): return next((b for b, L in P.get('books', {}).items() if s in L), 'all')

def run(P, ev=events):
    ev = functools.lru_cache(None)(ev)
    P = copy.deepcopy(P); log, err = [], []
    def add(**k):
        if k['side'] in ('BUY', 'SELL'): k['fee'] = 0 if sum(t['side'] in ('BUY', 'SELL') and t['date'][:7] == k['date'][:7] and group(P, t['sleeve']) == group(P, k['sleeve']) for t in P['trades']) < FREE else 1
        P['trades'].append(dict(id=len(P['trades']) + 1, **k)); log.append(f"{k['side']} {k['ticker']} {k['qty']} @ {k['price']} ({k['sleeve']}, {k['date']})")
    last = P['last_mark']['asof']
    for day in [d for d in cal if d > last]:
        bk = book(P)   # 1. splits, dividends for shares held before the open
        for s, b in bk.items():
            for t, q in b['pos'].items():
                if not q: continue
                div, spl = ev(t)
                for d, r in spl:
                    if d == day: add(date=day, sleeve=s, ticker=t, side='SPLIT', qty=round(q * (r - 1), 6), price=0, source='Yahoo'); q *= r
                for d, a in div:
                    if d == day: add(date=day, sleeve=s, ticker=t, side='DIV', qty=q, price=round(a * after(ev, t, day), 6), source='Yahoo ex-date')
        bk = book(P)   # 2. exits at the open
        due = {}
        for t in P['trades']:
            if t['side'] == 'BUY' and t.get('exit_due'): due[t['sleeve'], t['ticker']] = t['exit_due']
        sells = {(o['sleeve'], o['ticker']): o for o in P['orders'] if o['side'] == 'SELL' and o['signal'] < day}
        for s, b in bk.items():
            for t, q in b['pos'].items():
                o = sells.get((s, t))
                if q and (o or due.get((s, t), '9') <= day):
                    r = bar(t, day)
                    if not r: err.append(f'no bar to SELL {t} on {day}'); continue
                    add(date=day, sleeve=s, ticker=t, side='SELL', qty=q, price=round(r[1] * after(ev, t, day) * (1 - SLIP), 4), source='Yahoo open', reason=o['reason'] if o else 'timer')
                    if o: P['orders'].remove(o)
        for o in [o for o in P['orders'] if o['side'] == 'BUY' and o['signal'] < day]:   # 3. buys
            r = bar(o['ticker'], day)
            if not r: err.append(f'no bar to BUY {o["ticker"]} on {day}'); continue
            px = round(r[1] * after(ev, o['ticker'], day) * (1 + SLIP), 4); q = int(min(o['budget'], book(P)[o['sleeve']]['cash'] - 1) // px); P['orders'].remove(o)
            if q < 1: err.append(f'cannot afford {o["ticker"]}'); continue
            add(date=day, sleeve=o['sleeve'], ticker=o['ticker'], side='BUY', qty=q, price=px, source='Yahoo open', signal=o['signal'], reason=o['reason'], exp=o.get('exp'), exit_due=scan.session_after(day, o['hold']) if o.get('hold') else None)
            if not P['benchmark_start']: P['benchmark_start'] = dict(date=day, SPY=bar('SPY', day)[1], XLK=bar('XLK', day)[1])
    bk = book(P); val = {}
    for s, b in bk.items():
        h = 0
        for t, q in b['pos'].items():
            if q:
                r = B.get(t, [[None] * 6])[-1]
                if r[0] != ASOF: err.append(f'no fresh price {t}')
                else: h += q * r[4]
            if q < 0: err.append(f'short {t}')
        if b['cash'] < -.01: err.append(f'negative cash {s}')
        val[s] = round(b['cash'] + h, 2)
    books = {}
    for g in P.get('books') or {'all': list(val)}:
        L = (P.get('books') or {'all': list(val)})[g]; gain = sum(bk[s]['realized'] for s in L); paid = sum(t['price'] for t in P['trades'] if t['side'] == 'TAX' and t['sleeve'] in L)
        v = sum(val[s] for s in L); cap = sum(P['start_capital'][s] for s in L); due = round(max(0, gain * TAX) - paid, 2); books[g] = dict(value=round(v, 2), pct=round((v / cap - 1) * 100, 2), tax_due=due, pct_after_tax=round(((v - due) / cap - 1) * 100, 2))
    bench = {}
    if P['benchmark_start']:
        for t in ('SPY', 'XLK'):
            d0 = P['benchmark_start']['date']; dv = sum(a for d, a in ev(t)[0] if d0 < d <= ASOF); bench[t] = round(((B[t][-1][4] + dv) / bar(t, d0)[1] - 1) * 100, 2)
    P['last_mark'] = dict(asof=ASOF, total=round(sum(val.values()), 2), sleeves=val, books=books, bench_pct=bench)
    return P, log, err, bk

def unchanged_history():
    """Committed trades, forecasts and journal text must survive as an exact prefix."""
    bad = []
    g = lambda f: subprocess.run(['git', '-C', ROOT, 'show', f'HEAD:./{f}'], capture_output=True, text=True)
    for f, key in (('portfolio.json', 'trades'), ('forecasts.json', 'forecasts')):
        o = g(f)
        if o.returncode == 0:
            a, b = json.loads(o.stdout)[key], json.load(open(f'{ROOT}/{f}'))[key]
            strip = lambda r: {k: v for k, v in r.items() if k not in ('result', 'brier')} if key == 'forecasts' else r
            if [strip(x) for x in a] != [strip(x) for x in b[:len(a)]] or any(x.get('result') is not None and x != y for x, y in zip(a, b)): bad.append(f'{f} history changed')
    for f in ('journal.md', 'equity.csv', 'shadow_picks.csv'):
        o = g(f)
        if o.returncode == 0 and not open(f'{ROOT}/{f}', encoding='utf8').read().startswith(o.stdout.rstrip()): bad.append(f'{f} history changed')
    return bad

def score(F, P):
    """Forecast: {id,made,kind up|beats,ticker|basket,bench,hold,p}. Starts at the BUY fill, due at the exit open."""
    for f in F['forecasts']:
        if f.get('result') is not None: continue
        r = []
        for t in f['tickers']:
            b = next((x for x in P['trades'] if x['side'] == 'BUY' and x['ticker'] == t and x['sleeve'] == f['sleeve'] and x.get('signal') == f['made']), None)
            s = b and next((x for x in P['trades'] if x['side'] == 'SELL' and x['ticker'] == t and x['sleeve'] == f['sleeve'] and x['date'] > b['date']), None)
            if not s: break
            r.append((s['qty'] * s['price'] / (b['qty'] * b['price']) - 1) - ((bar(f['bench'], s['date'])[1] / bar(f['bench'], b['date'])[1] - 1) if f['kind'] == 'beats' else 0))
        else: f['result'] = int(sum(r) / len(r) > 0); f['brier'] = round((f['p'] - f['result']) ** 2, 4)
    done = [f for f in F['forecasts'] if f.get('result') is not None]
    return f"forecasts {len(F['forecasts'])}, scored {len(done)}" + (f", Brier {sum(f['brier'] for f in done)/len(done):.3f} (coin flip 0.250)" if done else '')

if __name__ == '__main__':
    now = dt.datetime.now(ZoneInfo('America/New_York'))
    if ASOF == str(now.date()) and (now.hour, now.minute) < (16, 15): sys.exit('STOP: last bar is an unfinished session')
    P0 = json.load(open(f'{ROOT}/portfolio.json')); F = json.load(open(f'{ROOT}/forecasts.json'))
    P, log, err, bk = run(P0); err += unchanged_history(); m = P['last_mark']
    print(json.dumps(scan.market())); print('\n'.join(log) or 'no fills')
    for s, b in bk.items():
        print(f"{s:9} {m['sleeves'][s]:10.2f} ({(m['sleeves'][s]/P['start_capital'][s]-1)*100:+.2f}%) cash {b['cash']:.2f}  orders {[(o['side'], o['ticker']) for o in P['orders'] if o['sleeve'] == s]}")
        for t, q in b['pos'].items():
            if q: print(f"   {t:5} {q:g} x {B[t][-1][4]:.2f} = {q*B[t][-1][4]:.0f} ({q*B[t][-1][4]/b['cost'][t]*100-100:+.1f}%)")
    for g, v in m['books'].items(): print(f'BOOK {g:9}', v)
    print('benchmarks %', m['bench_pct'], '|', score(F, P))
    if err: sys.exit('CHECK FAILED, nothing written: ' + '; '.join(err))
    print('CHECK OK')
    if not DRY and m['asof'] != P0['last_mark']['asof']:
        json.dump(P, open(f'{ROOT}/portfolio.json', 'w'), indent=1, ensure_ascii=False); json.dump(F, open(f'{ROOT}/forecasts.json', 'w'), indent=1, ensure_ascii=False)
        new = not os.path.exists(f'{ROOT}/equity.csv')
        with open(f'{ROOT}/equity.csv', 'a', newline='') as h:
            w = csv.writer(h, lineterminator='\n')
            if new: w.writerow(['date', *m['books'], 'spy_pct', 'xlk_pct', 'state'])
            w.writerow([ASOF, *[v['value'] - max(0, v['tax_due']) for v in m['books'].values()], m['bench_pct'].get('SPY'), m['bench_pct'].get('XLK'), scan.market()['state']])
