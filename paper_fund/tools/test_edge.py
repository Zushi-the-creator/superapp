"""Abnormal days found by the execution audit. Usage: test_edge.py DATADIR"""
import copy, fund, scan, plan
B0 = fund.B; cal = scan.cal; i0 = cal.index('2026-11-02'); sig, d1, d2, d3 = cal[i0:i0 + 4]
def mk(orders=(), trades=(), cash=100000, asof=sig): return dict(start_capital=dict(a=cash), books=dict(a=['a']), benchmark_start=None, trades=list(trades), orders=list(orders), last_mark=dict(asof=asof, sleeves=dict(a=cash)))
def o(t, side='BUY', b=20000, h=1, s=sig): return dict(signal=s, sleeve='a', ticker=t, side=side, budget=b, hold=h, reason='news' if side == 'SELL' else 'x')
none = lambda t: ([], [])
def until(day, P, ev=none):
    k = cal.index(day) + 1; fund.cal = scan.cal = cal[:k]; fund.ASOF = scan.ASOF = day; fund.B = scan.B = {t: [r for r in B[t] if r[0] <= day] for t in B}; r = fund.run(P, ev); fund.cal = scan.cal = cal; return r
T = ['MU', 'DELL', 'XLK', 'SPY', '^VIX']; B = {t: list(B0[t]) for t in T}
B['MU'] = [r for r in B['MU'] if r[0] != d2]                                         # halted on its exit day
P = until(d2, mk([o('MU'), o('DELL')]))[0]; assert [t['ticker'] for t in P['trades'] if t['side'] == 'SELL'] == ['DELL'] and P['last_mark']['warnings']; P, _, err, _ = until(d3, P); assert not err and any(t['side'] == 'SELL' and t['ticker'] == 'MU' and t['date'] == d3 for t in P['trades'])
B['MU'] = [r for r in B0['MU'] if r[0] != d1]                                        # no open on the entry day
P = until(d1, mk([o('MU', h=5)]))[0]; assert P['orders'] and not P['trades']; P = until(d2, P)[0]; assert P['trades'][0]['date'] == d2 and P['trades'][0]['exit_due'] == scan.session_after(d1, 5)   # leaves with its cohort
B['MU'] = [r for r in B0['MU'] if r[0] <= d1]; P, _, err, _ = until(d3, mk([o('MU', h=None)])); assert not err and 'no price since' in ' '.join(P['last_mark']['warnings'])   # delisted
B['MU'] = B0['MU']; late = lambda day: (lambda t: ([(d2, 1.)], []) if t == 'DELL' and scan.ASOF >= day else ([], []))                       # dividend posted one day late
P = until(d2, mk([o('DELL', h=None)]), late(d3))[0]; assert not [t for t in P['trades'] if t['side'] == 'DIV']; P = until(d3, P, late(d3))[0]; x = [t for t in P['trades'] if t['side'] == 'DIV']; assert len(x) == 1 and x[0]['ex'] == d2; assert len([t for t in until(cal[i0 + 5], P, late(d3))[0]['trades'] if t['side'] == 'DIV']) == 1
def boom(t): raise OSError
B['MU'] = [[r[0], *[x / 4 for x in r[1:5]], *r[5:]] if r[0] >= d2 else r for r in B0['MU']]                                        # 4:1 split on the exit day, event feed down, posted a day later
P = until(d2, mk([o('MU')]), boom)[0]; assert not [t for t in P['trades'] if t['side'] == 'SELL']
B['MU'] = [[r[0], *[x / 4 for x in r[1:5]], *r[5:]] for r in B0['MU']]; P, _, err, _ = until(d3, P, lambda t: ([], [(d2, 4.)])); v = P['last_mark']['total']; assert not err and [t['side'] for t in P['trades']] == ['BUY', 'SPLIT', 'SELL'] and abs(v / 100000 - 1) < .05, v
B['MU'] = B0['MU']; F = dict(forecasts=[dict(made=sig, sleeve='a', kind='beats', tickers=['DELL', 'NOPE'], bench='XLK', p=.5)]); fund.score(F, until(d3, mk([o('DELL'), o('NOPE')]))[0]); assert F['forecasts'][0]['result'] in (0, 1)   # cancelled name does not hide the forecast
assert not until(d2, mk([o('DELL', h=None)]), boom)[2]                                # Yahoo events down: warning, not a crash
P = until(d1, mk([o('NOPE', 'SELL'), o('DELL')]))[0]; assert not P['orders']          # SELL of a name not held is dropped
x = [t['qty'] * t['price'] for t in until(d1, mk([o(t, b=60000) for t in ('MU', 'DELL')]))[0]['trades']]; assert abs(x[0] - x[1]) < 1000 and sum(x) < 100000   # short of cash: both shrink
y = lambda g: dict(a=dict(year=g, div={}, tax=0.)); assert fund.tax_owed(y({'2026': 20000}), ['a']) == 5000 and fund.tax_owed(dict(a=dict(year={'2026': 20000, '2027': -10000}, div={}, tax=5000.)), ['a']) == 0 and fund.tax_owed(y({'2026': -10000, '2027': 20000}), ['a']) == 2500
tr = [dict(id=1, date='2025-11-03', sleeve='a', ticker='DELL', side='BUY', qty=10, price=100., fee=0), dict(id=2, date='2025-12-01', sleeve='a', ticker='DELL', side='SELL', qty=10, price=200., fee=0)]; P = until(d1, mk(trades=tr))[0]; assert [(t['side'], t['price']) for t in P['trades'][2:]] == [('TAX', 250.0)] and not until(d2, P)[0]['trades'][3:]   # last year's tax is paid once
scan.B = fund.B = B0; fund.ASOF = scan.ASOF = cal[-1]; F = scan.feats(); live = lambda **k: dict(start_capital=dict(core=0, main=40000, lab=0, switch=0, breakout=0, revision=0, random=0), books={}, trades=[], orders=[], last_mark=dict(sleeves=dict.fromkeys(('core', 'main', 'lab', 'switch', 'breakout', 'revision', 'random'), 40000.))) | k
names = lambda P: [o['ticker'] for o in plan.plan(P, F, dict(state='DANGER'), {})[0] if o['sleeve'] == 'main']; a = names(live())
assert a[0] not in names(live(orders=[dict(sleeve='main', ticker=a[0], side='SELL', signal='x')])) and a[1] not in names(live(vetoes=[dict(name=a[1], until='2999')]))    # sold or vetoed names stay out
# 2027-01-02: fixes from the readiness audit
fund.cal = scan.cal = cal; B = {t: list(B0[t]) for t in T}; B['MU'] = [[r[0], *[x / 4 for x in r[1:5]], *r[5:]] if r[0] >= d2 else r for r in B0['MU']]
P = until(d1, mk([o('MU')]), none)[0]; P['orders'] = [o('MU', s=d1)]; P = until(d2, P, none)[0]; assert not P['orders'] and sum(t['side'] == 'BUY' for t in P['trades']) == 1   # old lot not sold: the new lot is not bought
B['MU'] = B0['MU']; B['XLK'] = [[r[0], *[x / 2 for x in r[1:5]], *r[5:]] for r in B0['XLK']]; P = mk([o('MU', h=None)]); P['benchmark_start'] = dict(date=d1, SPY=fund.bar('SPY', d1)[1], XLK=next(r for r in B0['XLK'] if r[0] == d1)[1]); x = until(d3, P, lambda t: ([], [(d2, 2.)]) if t == 'XLK' else ([], []))[0]['last_mark']['bench_pct']['XLK']; assert abs(x) < 15, x   # a split of the benchmark is not a loss
import tempfile, os; R0 = plan.ROOT; plan.ROOT = tempfile.mkdtemp(); Q = dict(books=dict(a=['a'], b=['b']), start_capital=dict(a=100000, b=100000)); open(plan.ROOT + '/equity.csv', 'w').write('date,a,b,spy_pct,xlk_pct,state\n1,90000,90000,0,0,x\n2,48000,60000,0,0,x\n3,51000,61000,0,0,x\n'); assert plan.stopped(Q) == {'a'}; plan.ROOT = R0   # permanent, measured from the start capital
# 2027-01-02: fixes from the rules audit
B['MU'], B['XLK'] = B0['MU'], B0['XLK']; P = until(d3, mk([o('MU', h=None)]))[0]; r = [x[:2] for x in fund.ROWS]; m = P['last_mark']['books']['a']; assert [d for d, _ in r] == [d1, d2, d3] and abs(r[-1][1]['a'] - m['value'] + max(0, m['tax_due'])) < .02   # three sessions booked at once: three rows, the last one equals the mark
for d, x in r[:-1]: assert abs(until(d, mk([o('MU', h=None)]))[0]['last_mark']['books']['a']['value'] - x['a']) < .02   # the same as if every shift had run
late = lambda h: until(d1, mk([dict(o('DELL'), created=f'{d1}T{h}+00:00')]))[0]; assert late('14:20:00')['trades'] and not late('14:31:00')['trades']   # 09:20 and 09:31 in New York, winter time
scan.B = fund.B = B0; fund.ASOF = scan.ASOF = cal[-1]; old = {'2020-01-01': {t: dict(recom='5', target='1') for t in F}}; assert plan.plan(live(), F, dict(state='FULL'), old)[0] == plan.plan(live(), F, dict(state='FULL'), {})[0]   # analyst data older than 10 days is ignored
print('ALL TESTS PASSED')
# tax: a loss of the same year offsets dividends, a carried loss offsets gains only
for y, d, want in [({'2027': 100}, {'2027': 20}, 30), ({'2027': -100}, {'2027': 20}, 0), ({'2027': -100}, {'2028': 20}, 5), ({'2027': -100, '2028': 150}, {'2028': 20}, 17.5), ({'2027': -100, '2028': 50}, {'2027': 20, '2028': 8}, 2)]:
    got = fund.tax_owed({'a': dict(year=y, div=d, tax=0)}, ['a']); assert got == want, (y, d, got)
print('dividend tax ok')
