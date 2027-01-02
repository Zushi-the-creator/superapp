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
    """Cash dividends and splits. 5 years for the benchmarks, 2 for the rest."""
    r = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}', params=dict(range='5y' if t in ('SPY', 'XLK') else '2y', interval='1d', events='div,split'), headers=UA, timeout=20); r.raise_for_status()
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
    out = {s: dict(cash=float(c), pos={}, cost={}, realized=0., year={}, div={}, tax=0.) for s, c in P['start_capital'].items()}
    for t in P['trades']:
        b, k, q, px, fee = out[t['sleeve']], t['ticker'], t['qty'], t['price'], t.get('fee', 0); b['pos'].setdefault(k, 0); b['cost'].setdefault(k, 0.)
        if t['side'] == 'BUY': b['cash'] -= q * px + fee; b['pos'][k] += q; b['cost'][k] += q * px + fee
        elif t['side'] == 'SELL':
            c = b['cost'][k] * q / b['pos'][k]; b['cash'] += q * px - fee; g = q * px - fee - c; b['realized'] += g; y = t['date'][:4]; b['year'][y] = b['year'].get(y, 0) + g; b['pos'][k] -= q; b['cost'][k] -= c
        elif t['side'] == 'DIV': b['cash'] += q * px; b['realized'] += q * px; y = t['date'][:4]; b['div'][y] = b['div'].get(y, 0) + q * px
        elif t['side'] == 'SPLIT': b['pos'][k] += q
        elif t['side'] == 'TAX': b['cash'] -= px; b['tax'] += px
    return out

def tax_owed(bk, L, before='9999'):
    """25% of each calendar year's net gain for the sleeves in L, minus tax already paid. Never negative. A loss carried from an earlier year offsets gains only; a loss of the same year also offsets dividends. before='2028' = only finished years."""
    carry = tot = 0.
    for y in sorted({y for s in L for k in ('year', 'div') for y in bk[s][k] if y < before}):
        g, d = (sum(bk[s][k].get(y, 0) for s in L) for k in ('year', 'div')); off = min(d, max(0, -g)); net = g + off + carry; tot += TAX * (max(net, 0) + d - off); carry = min(net, 0)
    return round(max(0, tot - sum(bk[s]['tax'] for s in L)), 2)

def held_since(P, s, t):
    """Date of the buy that opened the current position."""
    q, d = 0, '9999'
    for x in P['trades']:
        if x['sleeve'] == s and x['ticker'] == t and x['side'] in ('BUY', 'SELL', 'SPLIT'):
            if x['side'] == 'BUY' and q < 1e-6: d = x['date']
            q += x['qty'] * (-1 if x['side'] == 'SELL' else 1)
    return d

def held_before(P, s, t, day):
    return sum(x['qty'] * (-1 if x['side'] == 'SELL' else 1) for x in P['trades'] if x['sleeve'] == s and x['ticker'] == t and x['side'] in ('BUY', 'SELL', 'SPLIT') and x['date'] < day)

def group(P, s): return next((b for b, L in P.get('books', {}).items() if s in L), 'all')

ROWS = []   # one marked row per session, also for sessions booked late: the 50% stop reads them
def run(P, ev=events):
    ROWS.clear()
    P = copy.deepcopy(P); log, err, warn, down = [], [], [], set(); raw = ev
    @functools.lru_cache(None)
    def ev(t):
        try: return raw(t)
        except Exception as e: down.add(t); warn.append(f'no dividend/split data for {t} ({type(e).__name__}); missed events are booked on a later run'); return [], []
    def add(**k):
        if k['side'] in ('BUY', 'SELL'): k['fee'] = 0 if sum(t['side'] in ('BUY', 'SELL') and t['date'][:7] == k['date'][:7] and group(P, t['sleeve']) == group(P, k['sleeve']) for t in P['trades']) < FREE else 1
        P['trades'].append(dict(id=len(P['trades']) + 1, **k)); log.append(f"{k['side']} {k['ticker']} {k['qty']} @ {k['price']} ({k['sleeve']}, {k['date']})")
    last = P['last_mark']['asof']
    for day in [d for d in cal if d > last]:
        bk = book(P)   # 1. splits, dividends for shares held before the open
        for s, t in dict.fromkeys((x['sleeve'], x['ticker']) for x in P['trades'] if x['side'] == 'BUY' and x['date'] < day and (bk[x['sleeve']]['pos'][x['ticker']] or x['date'] >= cal[max(0, cal.index(day) - 130)])):
            div, spl = ev(t); done = {(x['side'], x['ex']) for x in P['trades'] if x['sleeve'] == s and x['ticker'] == t and x.get('ex')}   # late-posted events are still booked, once
            for d, r in sorted(spl):
                q = bk[s]['pos'][t]
                if d <= day and ('SPLIT', d) not in done and q and held_since(P, s, t) < d: add(date=day, ex=d, sleeve=s, ticker=t, side='SPLIT', qty=round(q * (r - 1), 6), price=0, source='Yahoo')
            for d, a in sorted(div):
                q = held_before(P, s, t, d) if d < day else book(P)[s]['pos'][t]
                if d <= day and ('DIV', d) not in done and q > 0: add(date=day, ex=d, sleeve=s, ticker=t, side='DIV', qty=q, price=round(a * after(ev, t, d), 6), source='Yahoo ex-date')
        bk = book(P)   # 2. exits at the open
        due = {}
        for t in P['trades']:
            if t['side'] == 'BUY' and t.get('exit_due'): due[t['sleeve'], t['ticker']] = t['exit_due']
        sells = {(o['sleeve'], o['ticker']): o for o in P['orders'] if o['side'] == 'SELL' and o['signal'] < day}
        for o in [o for o in sells.values() if not bk[o['sleeve']]['pos'].get(o['ticker'])]: P['orders'].remove(o); warn.append(f"SELL {o['ticker']} ({o['sleeve']}) dropped: not held")
        for s, b in bk.items():
            for t, q in b['pos'].items():
                o = sells.get((s, t))
                if q and (o or due.get((s, t), '9') <= day):
                    r = bar(t, day)
                    if not r: warn.append(f'no price to SELL {t} on {day}: retried at the next open'); continue
                    i = cal.index(day); pc = next((x[4] for x in reversed(B[t]) if x[0] < day), r[1]); first = (o and o['signal'] == cal[i - 1]) or due.get((s, t)) == day
                    if not 1 / 1.35 < r[1] / pc < 1.35 and (t in down or first) and not any(x['side'] == 'SPLIT' and x['date'] == day and x['ticker'] == t and x['sleeve'] == s for x in P['trades']):
                        warn.append(f'{t} ({s}) opened {r[1] / pc * 100 - 100:+.0f}% on {day} and no split is recorded: possible unposted split, exit waits for the next session. Check a second source')
                        for x in [x for x in P['orders'] if x['side'] == 'BUY' and x['sleeve'] == s and x['ticker'] == t and x['signal'] < day]: P['orders'].remove(x); warn.append(f'BUY {t} ({s}) dropped: its old lot could not be sold')   # two lots of one name must never mix
                        continue
                    add(date=day, sleeve=s, ticker=t, side='SELL', qty=q, price=round(r[1] * after(ev, t, day) * (1 - SLIP), 4), source='Yahoo open', reason=o['reason'] if o else 'timer')
                    if o: P['orders'].remove(o)
        bk = book(P)   # 3. tax of finished years, as soon as a sleeve has the cash
        for g, L in (P.get('books') or {'all': list(bk)}).items():
            owe = tax_owed(bk, L, day[:4]); s = max(L, key=lambda s: bk[s]['cash'])
            if owe > 0 and bk[s]['cash'] >= owe: add(date=day, sleeve=s, ticker='TAX', side='TAX', qty=1, price=owe, source='25% of net realized gains of finished years')
        bk = book(P); todo = [o for o in P['orders'] if o['side'] == 'BUY' and o['signal'] < day]; want = {}   # 4. buys; if cash is short every order shrinks equally
        for o in list(todo):   # an order written after its own open would know the price
            c = o.get('created')
            if c and dt.datetime.fromisoformat(c).astimezone(ZoneInfo('America/New_York')).strftime('%Y-%m-%d %H:%M') >= scan.session_after(o['signal'], 1) + ' 09:30' or not c and o['signal'] > '2026-12-31': todo.remove(o); P['orders'].remove(o); warn.append(f"BUY {o['ticker']} ({o['sleeve']}) refused: written after its open, or without a time")
        for o in todo: want[o['sleeve']] = want.get(o['sleeve'], 0) + o['budget']
        for o in todo:
            r = bar(o['ticker'], day)
            if not r:
                late = sum(o['signal'] < d <= day for d in cal) >= 3 or o.get('hold') == 1; warn.append(f"no price to BUY {o['ticker']} ({o['sleeve']}) on {day}: " + ('cancelled' if late else 'retried at the next open'))
                if late: P['orders'].remove(o)
                continue
            px = round(r[1] * after(ev, o['ticker'], day) * (1 + SLIP), 4); q = int(min(o['budget'] * min(1, max(0, bk[o['sleeve']]['cash'] - 15) / want[o['sleeve']]), book(P)[o['sleeve']]['cash'] - 1) // px); P['orders'].remove(o)
            if q < 1: warn.append(f'cannot afford one share of {o["ticker"]} ({o["sleeve"]}), order dropped'); continue
            add(date=day, sleeve=o['sleeve'], ticker=o['ticker'], side='BUY', qty=q, price=px, source='Yahoo open', signal=o['signal'], reason=o['reason'], exp=o.get('exp'), exit_due=scan.session_after(scan.session_after(o['signal'], 1), o['hold']) if o.get('hold') else None)
            if not P['benchmark_start']: P['benchmark_start'] = dict(date=day, **{t: bar(t, day)[1] * after(ev, t, day) for t in ('SPY', 'XLK')})   # the price of that day, also when booked after a later split
        bk = book(P); row = {}   # 5. value of every book at this close, tax owed taken off
        for g, L in (P.get('books') or {'all': list(bk)}).items():
            v = 0
            for s in L: v += bk[s]['cash'] + sum(q * (bar(t, day) or next((x for x in reversed(B[t]) if x[0] < day), [0] * 6))[4] * after(ev, t, day) for t, q in bk[s]['pos'].items() if q and t in B)
            row[g] = round(v - max(0, tax_owed(bk, L)), 2)
        x = []
        for t in ('SPY', 'XLK'):
            d0 = (P['benchmark_start'] or {}).get('date'); x.append(round((bar(t, day)[4] * after(ev, t, day) + sum(a for d, a in ev(t)[0] if d0 < d <= day)) / P['benchmark_start'][t] * 100 - 100, 2) if d0 and bar(t, day) else None)
        ROWS.append([day, row, *x])
    bk = book(P); val = {}
    for s, b in bk.items():
        h = 0
        for t, q in b['pos'].items():
            if q:
                r = B.get(t, [[None] * 6])[-1]
                if r[4] is None: err.append(f'no price at all for {t}'); continue
                if r[0] != ASOF: warn.append(f'{t} ({s}) has no price since {r[0]}: marked at that close. Halt or delisting? see ROUTINE.md')
                h += q * r[4]
            if q < 0: err.append(f'short {t}')
        if b['cash'] < -.01: err.append(f'negative cash {s}')
        val[s] = round(b['cash'] + h, 2)
    books = {}
    for g in P.get('books') or {'all': list(val)}:
        L = (P.get('books') or {'all': list(val)})[g]; v = sum(val[s] for s in L); cap = sum(P['start_capital'][s] for s in L); due = tax_owed(bk, L); books[g] = dict(value=round(v, 2), pct=round((v / cap - 1) * 100, 2), tax_due=due, pct_after_tax=round(((v - due) / cap - 1) * 100, 2))
    bench = {}
    if P['benchmark_start']:
        for t in ('SPY', 'XLK'):
            d0 = P['benchmark_start']['date']; dv = sum(a for d, a in ev(t)[0] if d0 < d <= ASOF); bench[t] = round(((B[t][-1][4] + dv) / (P['benchmark_start'][t] / after(ev, t, d0)) - 1) * 100, 2)   # the start price is restated for later splits
    P['last_mark'] = dict(asof=ASOF, total=round(sum(val.values()), 2), sleeves=val, books=books, bench_pct=bench, bench_pct_after_tax={t: round(x - TAX * max(x, 0), 2) for t, x in bench.items()})
    if warn: P['last_mark']['warnings'] = list(dict.fromkeys(warn))
    return P, log, err, bk

def unchanged_history():
    """Committed trades, forecasts and journal text must survive as an exact prefix."""
    bad = []
    g = lambda f: subprocess.run(['git', '-C', ROOT, 'show', f'HEAD:./{f}'], capture_output=True, text=True)
    for f, key in (('portfolio.json', 'trades'), ('forecasts.json', 'forecasts')):
        o = g(f)
        if o.returncode == 0:
            a, b = json.loads(o.stdout)[key], json.load(open(f'{ROOT}/{f}'))[key]
            strip = lambda r: {k: v for k, v in r.items() if k not in ('result', 'brier', 'void')} if key == 'forecasts' else r
            if [strip(x) for x in a] != [strip(x) for x in b[:len(a)]] or any(x.get('result') is not None and x != y for x, y in zip(a, b)): bad.append(f'{f} history changed')
            if key == 'forecasts':
                T = json.load(open(f'{ROOT}/portfolio.json'))['trades']
                bad += [f"forecast {y['id']} voided after its first fill" for x, y in zip(a, b) if y.get('void') and not x.get('void') and any(t['side'] == 'BUY' and t['sleeve'] == y['sleeve'] and t.get('signal') == y['made'] and (y['kind'] == 'beats' or t['ticker'] == y['tickers'][0]) for t in T)]
    for f in ('journal.md', 'equity.csv', 'shadow_picks.csv'):
        o = g(f)
        if o.returncode == 0 and not open(f'{ROOT}/{f}', encoding='utf8').read().startswith(o.stdout.rstrip()): bad.append(f'{f} history changed')
    return bad

def score(F, P):
    """Forecast: {id,made,kind up|beats,ticker|basket,bench,hold,p}. Starts at the BUY fill, due at the exit open."""
    for f in F['forecasts']:
        if f.get('result') is not None or f.get('void'): continue
        r = []; live = [t for t in f['tickers'] if any(x['side'] == 'BUY' and x['ticker'] == t and x['sleeve'] == f['sleeve'] and x.get('signal') == f['made'] for x in P['trades']) or any(x['ticker'] == t and x['sleeve'] == f['sleeve'] and x['signal'] == f['made'] for x in P['orders'])]   # names never filled are left out
        if not live: f['void'] = f'never bought, {ASOF}'; continue
        for t in live or ['-']:
            b = next((x for x in P['trades'] if x['side'] == 'BUY' and x['ticker'] == t and x['sleeve'] == f['sleeve'] and x.get('signal') == f['made']), None)
            s = b and next((x for x in P['trades'] if x['side'] == 'SELL' and x['ticker'] == t and x['sleeve'] == f['sleeve'] and x['date'] > b['date']), None)
            if not s: break
            r.append((s['qty'] * s['price'] / (b['qty'] * b['price']) - 1) - ((bar(f['bench'], s['date'])[1] / bar(f['bench'], b['date'])[1] - 1) if f['kind'] == 'beats' else 0))
        else: f['result'] = int(sum(r) / len(r) > 0); f['brier'] = round((f['p'] - f['result']) ** 2, 4)
    done = [f for f in F['forecasts'] if f.get('result') is not None]
    return f"forecasts {len(F['forecasts'])}, void {sum('void' in f for f in F['forecasts'])}, scored {len(done)}" + (f", Brier {sum(f['brier'] for f in done)/len(done):.3f} (coin flip 0.250)" if done else '')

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
    for w in m.get('warnings', []): print('WARNING', w)
    print('benchmarks % before tax', m['bench_pct'], 'if sold and taxed now', m.get('bench_pct_after_tax'), '|', score(F, P))
    if err: sys.exit('CHECK FAILED, nothing written: ' + '; '.join(err))
    print('CHECK OK')
    if not DRY and m['asof'] != P0['last_mark']['asof']:
        json.dump(P, open(f'{ROOT}/portfolio.json', 'w'), indent=1, ensure_ascii=False); json.dump(F, open(f'{ROOT}/forecasts.json', 'w'), indent=1, ensure_ascii=False)
        new = not os.path.exists(f'{ROOT}/equity.csv')
        with open(f'{ROOT}/equity.csv', 'a', newline='') as h:
            w = csv.writer(h, lineterminator='\n')
            if new: w.writerow(['date', *m['books'], 'spy_pct', 'xlk_pct', 'state'])
            for d, v, sp, xl in ROWS[:-1]: w.writerow([d, *v.values(), sp, xl, 'booked late'])
            w.writerow([ASOF, *[v['value'] - max(0, v['tax_due']) for v in m['books'].values()], m['bench_pct'].get('SPY'), m['bench_pct'].get('XLK'), scan.market()['state']])
