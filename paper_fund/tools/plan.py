"""Turns the written rules into orders for the next open. Usage: plan.py DATADIR [--veto T1,book:T2] [--why "reason"] [--write]
Run after fund.py. --veto = names the news/earnings check rejected (give the reason in journal.md). 'book:T' rejects T in that sleeve only. Without --write it only prints."""
import sys, json, glob, csv, hashlib, datetime as dt
import fund, scan, signals, odds
ROOT = fund.ROOT; arg = lambda k: sys.argv[sys.argv.index(k) + 1].split(',') if k in sys.argv else []
FAST = dict(daily=('rev5', 1), weekly_mom=('mom252_over_vol', 5), weekly_panic=('volspike_down', 5), monthly=('mom252_over_vol', 21))   # mechanical: price >= 10, ATR < 15, no news or earnings veto
# P(one stock ends up) comes from the tested chance model in odds.py.
# P(equal-weight basket beats XLK over the hold), set before entry. mix/switch: 6 of 13 closed cohorts but 71% of all DANGER start days, survivor-biased -> shrunk toward 0.5.
P_BEAT = dict(mix=.50, switch=.50, breakout=.45, revision=.50, random=.37, daily=.46, weekly_mom=.51, weekly_panic=.47, monthly=.52)   # from 2027-01-02: corrected by the coach's base rates (W009), new forecasts only

def snapshots():
    L = sorted(glob.glob(f'{ROOT}/snapshots/*.csv')); return {f[-14:-4]: {r['ticker']: r for r in csv.DictReader(open(f))} for f in L}

def ranking(F, kind, veto, S, seed):
    U = sorted(F, key=lambda t: -F[t]['dv'])[:600]; ok = [t for t in U if t not in veto and F[t]['px'] >= 10 and F[t]['atr'] < 15]
    if kind == 'mom': return sorted([t for t in ok if F[t]['mom'] is not None and F[t]['px'] >= 15], key=lambda t: -F[t]['mom'])
    if kind == 'random': return sorted(ok, key=lambda t: hashlib.sha256(f'{seed}:{t}'.encode()).hexdigest())   # order does not depend on vetoes
    last = S[max(S)] if S else {}
    if kind == 'brk':
        rate = lambda t: 6 - float(last[t]['recom']) if last.get(t, {}).get('recom') else None      # Finviz 1=buy..5=sell -> ours 5=buy
        return sorted([t for t in ok if F[t]['hi'] and F[t]['hi'] >= .95 and F[t]['sma50'] > 0 and (rate(t) is None or rate(t) >= 3.5)], key=lambda t: -F[t]['atr'])
    old = [d for d in S if 26 <= (dt.date.fromisoformat(max(S)) - dt.date.fromisoformat(d)).days <= 45] if S else []
    if kind == 'rev' and old:
        o = S[min(old)]; ch = {}
        for t in ok:
            a, b = o.get(t, {}).get('target'), last.get(t, {}).get('target')
            if a and b and float(a) > 0 and .5 < float(b) / float(a) < 2: ch[t] = float(b) / float(a) - 1     # outside = split or data error
        return sorted([t for t in ch if ch[t] > 0], key=lambda t: -ch[t])
    return []

def stopped(P):
    """Books that ever closed 50% below their own peak, start capital included. Permanent: everything is sold at the next open and nothing is bought again (rules.md)."""
    try: R = list(csv.DictReader(open(f'{ROOT}/equity.csv')))
    except FileNotFoundError: return set()
    out = set()
    for b, L in P['books'].items():
        pk = sum(P['start_capital'][s] for s in L)
        for r in R:
            v = float(r[b]); pk = max(pk, v)
            if v <= .5 * pk: out.add(b)
    return out

def plan(P, F, mk, S, veto=()):
    if S and (dt.date.fromisoformat(scan.ASOF) - dt.date.fromisoformat(max(S))).days > 10: S = {}   # old analyst data is no data: no ratings and no revision signal
    nxt = scan.session_after(scan.ASOF, 1); bk = fund.book(P); O, notes = [], []; danger, stop = mk['state'].startswith('DANGER'), mk['state'].startswith('NO BUYS'); half = .5 if mk['state'].startswith('HALF') else 1
    last = {(t['sleeve'], t['ticker']): t.get('exit_due') for t in P['trades'] if t['side'] == 'BUY'}   # latest buy only: a name can return in a later cohort
    due = {k for k, d in last.items() if d and d <= nxt} | {(o['sleeve'], o['ticker']) for o in P['orders'] if o['side'] == 'SELL'}
    held = lambda s: [t for t, q in bk[s]['pos'].items() if q and (s, t) not in due]
    val = dict(P['last_mark']['sleeves']); bkv = P['last_mark'].get('books', {})
    for g, L in P.get('books', {}).items():
        if len(L) == 1: val[L[0]] -= bkv.get(g, {}).get('tax_due', 0)     # tax owed is not ours to invest
    val['main'] -= bkv.get('mix', {}).get('tax_due', 0)   # the mix pays its tax from main
    recent = (dt.date.fromisoformat(scan.ASOF) - dt.timedelta(30)).isoformat()
    veto = [*veto, *(v['name'] for v in P.get('vetoes', []) if v['until'] >= scan.ASOF), *(f"{t['sleeve']}:{t['ticker']}" for t in P['trades'] if t['side'] == 'SELL' and t['date'] >= recent and t.get('reason') not in ('timer', 'switch to stocks')),
            *(f"{o['sleeve']}:{o['ticker']}" for o in P['orders'] if o['side'] == 'SELL')]   # a name sold on news is not bought back for 30 days
    def buy(s, t, usd, hold, why): O.append(dict(signal=scan.ASOF, sleeve=s, ticker=t, side='BUY', budget=round(usd, 2), hold=hold, reason=why))
    def fill(s, L, n, usd, why, corr=False):
        have = held(s); k = 0
        for r, t in enumerate(L, 1):
            if k >= n: break
            if t in have: continue
            if corr and any(scan.corr(t, h) >= .7 for h in have): notes.append(f'{s}: {t} skipped, correlation >= 0.7'); continue
            buy(s, t, usd, 90, f'{why} rank {r}')
            if corr and not (S and S[max(S)].get(t, {}).get('recom')): notes.append(f'{s}: {t} has no rating in the snapshot, check >= 3.5 by hand')
            have.append(t); k += 1
        if k < n: notes.append(f'{s}: only {k} of {n} slots filled')
    R = lambda k, s='': ranking(F, k, {v.split(':')[-1] for v in veto if ':' not in v or v.split(':')[0] == s}, S, scan.ASOF)
    if not held('core') and bk['core']['cash'] > 1000: buy('core', 'XLK', 40000, None, 'core')
    if not stop:
        n = 5 - len(held('main'))
        if n > 0: fill('main', R('mom', 'main') if danger else R('brk', 'main'), n, val['main'] / 5 * (1 if danger else half), 'rule B' if danger else 'rule A', corr=not danger)
        n = 10 - len(held('breakout'))
        if n > 0: fill('breakout', R('brk', 'breakout'), n, val['breakout'] / 10, 'rule A', corr=True)
    for s, kind, go in (('switch', 'mom', danger), ('random', 'random', danger), ('revision', 'rev', True)):
        h = held(s)
        if [t for t in h if t != 'XLK']: continue                       # cohort still running
        L = R(kind, s) if go and not stop else []
        if len(L) >= 10:
            if 'XLK' in h: O.append(dict(signal=scan.ASOF, sleeve=s, ticker='XLK', side='SELL', reason='switch to stocks'))
            fill(s, L, 10, val[s] / 10, {'mom': 'rule B', 'random': 'random draw', 'rev': 'target revision'}[kind])
        elif 'XLK' not in h: buy(s, 'XLK', val[s], None, 'XLK while no signal')
    sc = signals.scores(F)
    for s, (rule, hold) in FAST.items():
        if s not in bk or [t for t in held(s) if t != 'XLK'] or stop: continue
        L = signals.top(sc, rule, 10, lambda t: F[t]['px'] >= 10 and F[t]['atr'] < 15)
        for r, t in enumerate(L, 1): buy(s, t, val[s] / 10, hold, f'{rule} rank {r}')
        if len(L) < 10: notes.append(f'{s}: only {len(L)} names')
    return O, notes

def p_beat(b): c = odds.basket(b, odds.danger(scan.B, scan.ASOF)); return round(c[1], 2) if c else P_BEAT[b]   # the chance model; revision has no history yet

def p_up(t, reason): return round(odds.chance(odds.kind(reason), odds.vol(scan.B[t]), 90, danger=odds.danger(scan.B, scan.ASOF))[0], 2) if len(scan.B.get(t, [])) > 61 else .5

def forecasts(P, O, start):
    out = []
    for s in P['start_capital']:
        L = [o['ticker'] for o in O if o['sleeve'] == s and o['side'] == 'BUY' and o['hold']]; hold = FAST[s][1] if s in FAST else 90
        if L: out.append(dict(made=scan.ASOF, sleeve=s, kind='beats', tickers=L, bench='XLK', hold=hold, p=p_beat(fund.group(P, s))))
        if L and hold == 90: out += [dict(made=scan.ASOF, sleeve=s, kind='up', tickers=[t], bench='SPY', hold=90, p=p_up(t, next(o['reason'] for o in O if o['sleeve'] == s and o['ticker'] == t))) for t in L]
    return [dict(id=start + i, **f) for i, f in enumerate(out, 1)]

if __name__ == '__main__':
    P = json.load(open(f'{ROOT}/portfolio.json')); FC = json.load(open(f'{ROOT}/forecasts.json')); mk = scan.market()
    if P['last_mark']['asof'] != scan.ASOF: sys.exit('run fund.py first')
    if mk['vix_date'] != scan.ASOF: sys.exit(f"STOP: VIX is from {mk['vix_date']}, the market state cannot be set")
    if '--write' in sys.argv and not scan.before_open(): sys.exit('STOP: the next session already opened, orders would be look-ahead')
    dead = stopped(P); dsl = {s for b in dead for s in P['books'][b]}; busy = {o['sleeve'] for o in P['orders'] if o['side'] == 'BUY'} | {s for b in dead for s in P['books'][b]}   # pending buys are left alone; stopped books buy nothing
    if dead: print('STOPPED at 50% drawdown:', dead)
    partial = []   # the rest of this basket is already bought: only the one pending order goes
    redo = {}   # a veto on a name that is still a pending buy of a long book: rebuild that sleeve's orders
    for v in arg('--veto'):
        for o in P['orders']:
            if o['side'] == 'BUY' and o['ticker'] == v.split(':')[-1] and (':' not in v or v.split(':')[0] == o['sleeve']) and o['sleeve'] not in FAST:
                if any(t['side'] == 'BUY' and t['sleeve'] == o['sleeve'] and t.get('signal') == o['signal'] for t in P['trades']): partial.append(o)
                else: redo[o['sleeve']] = [x for x in P['orders'] if x['sleeve'] == o['sleeve'] and x['side'] == 'BUY']
    P['orders'] = [o for o in P['orders'] if not (o['sleeve'] in redo and o['side'] == 'BUY')]; busy -= set(redo) - {s for b in dead for s in P['books'][b]}
    O, notes = plan(P, scan.feats(), mk, snapshots(), arg('--veto')); O = [o for o in O if o['sleeve'] not in busy]; print(mk['state'])
    gone = partial + [o for o in P['orders'] if o['side'] == 'BUY' and o['sleeve'] in dsl]; P['orders'] = [o for o in P['orders'] if o not in gone]; bk = fund.book(P)
    O += [dict(signal=scan.ASOF, sleeve=s, ticker=t, side='SELL', reason='50% stop') for s in dsl for t, q in bk[s]['pos'].items() if q and not any(o['side'] == 'SELL' and o['sleeve'] == s and o['ticker'] == t for o in P['orders'])]
    for o in O: print(f"{o['sleeve']:9} {o['side']:4} {o['ticker']:6} {o.get('budget', ''):>9} hold {o.get('hold')} | {o['reason']}")
    print('\n'.join(notes))
    if '--write' in sys.argv:
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'); [o.update(created=now) for o in O]; have = {(o['sleeve'], o['ticker'], o['side']) for o in P['orders']}; O = [o for o in O if (o['sleeve'], o['ticker'], o['side']) not in have]
        P['vetoes'] = [v for v in P.get('vetoes', []) if v['until'] >= scan.ASOF] + [dict(name=v, made=scan.ASOF, until=(dt.date.fromisoformat(scan.ASOF) + dt.timedelta(30)).isoformat()) for v in arg('--veto')]
        P.setdefault('cancelled', []).extend(o | dict(cancelled=now) for o in gone)
        for f in FC['forecasts']:
            if f['kind'] == 'up' and any(o['sleeve'] == f['sleeve'] and o['signal'] == f['made'] and o['ticker'] == f['tickers'][0] for o in gone): f['void'] = f.get('void') or f'never bought, {scan.ASOF}'
        why = sys.argv[sys.argv.index('--why') + 1] if '--why' in sys.argv else ''; assert why or not arg('--veto'), '--veto needs --why "reason, source, link"'
        with open(f'{ROOT}/vetoes.csv', 'a', newline='') as h:   # kept for ever, so that we can measure whether vetoes help: vetoed name against its replacement
            w = csv.writer(h, lineterminator='\n')
            for v in arg('--veto'):
                t = v.split(':')[-1]
                for s in ({o['sleeve'] for L in redo.values() for o in L if o['ticker'] == t} | {o['sleeve'] for o in partial if o['ticker'] == t}) or {v.split(':')[0] if ':' in v else ''}:
                    was = {o['ticker'] for o in redo.get(s, [])}; w.writerow([scan.ASOF, s, t, 'veto', scan.B[t][-1][4] if t in scan.B else '', ' '.join(o['ticker'] for o in O if o['sleeve'] == s and o['side'] == 'BUY' and o['ticker'] not in was), why])
            for x in notes:
                if 'skipped, correlation' in x and x.split(':')[0] not in busy: s, t = x.split(': ')[0], x.split(': ')[1].split()[0]; w.writerow([scan.ASOF, s, t, 'correlation', scan.B[t][-1][4], '', x])
        P['orders'] += O; new = forecasts(P, O, 0)
        for s, L in redo.items():
            P.setdefault('cancelled', []).extend(o | dict(cancelled=now) for o in L if (o['ticker']) not in {x['ticker'] for x in O if x['sleeve'] == s}); keep = {x['ticker'] for x in O if x['sleeve'] == s}
            for f in FC['forecasts']:
                if f['sleeve'] == s and f['made'] == L[0]['signal'] and (f['kind'] == 'beats' or f['tickers'][0] not in keep): f['void'] = f.get('void') or f'basket changed by a veto before entry, {scan.ASOF}'
            new = [f for f in new if f['sleeve'] != s or f['kind'] == 'beats' or f['tickers'][0] not in {o['ticker'] for o in L}]
        FC['forecasts'] += [f | dict(id=len(FC['forecasts']) + i) for i, f in enumerate(new, 1)]
        json.dump(P, open(f'{ROOT}/portfolio.json', 'w'), indent=1, ensure_ascii=False); json.dump(FC, open(f'{ROOT}/forecasts.json', 'w'), indent=1, ensure_ascii=False); print('written', len(O), 'orders')
