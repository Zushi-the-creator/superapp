"""Engine tests on real past bars. Usage: test_fund.py DATADIR"""
import json, fund, scan
mk = lambda orders, start: dict(start_capital=dict(core=40000, main=40000, lab=20000), benchmark_start=None, trades=[], orders=orders, last_mark=dict(asof=start))
o = lambda t, s, b, h, sig: dict(signal=sig, sleeve=s, ticker=t, side='BUY', budget=b, hold=h, reason='x')
sig = '2026-07-15'; P0 = mk([o('XLK', 'core', 40000, None, sig)] + [o(t, 'main', 8000, 90, sig) for t in ('SNDK', 'DELL', 'MPC')] + [o(t, 'lab', 2000, 21, sig) for t in ('MU', 'OKTA', 'TXG', 'BE')], sig)
P, log, err, bk = fund.run(P0); T = P['trades']; print('\n'.join(log)); print(err, P['last_mark'])
assert not err and P0['trades'] == []
b = {t['ticker']: t for t in T if t['side'] == 'BUY'}; s = {t['ticker']: t for t in T if t['side'] == 'SELL'}
day = next(d for d in scan.cal if d > sig); assert all(t['date'] == day for t in b.values())          # next open, never the signal close
assert scan.cal.index(s['DELL']['date']) - scan.cal.index(day) == 90 and scan.cal.index(s['MU']['date']) - scan.cal.index(day) == 21
sp = [t for t in T if t['side'] == 'SPLIT']; print('splits', sp)
for t in s:   # position return must equal the split-adjusted bar return
    r = s[t]['qty'] * s[t]['price'] / (b[t]['qty'] * b[t]['price']); q = fund.bar(t, s[t]['date'])[1] / fund.bar(t, day)[1] * .9995 / 1.0005; assert abs(r / q - 1) < 1e-3, (t, r, q)
assert b['SNDK']['price'] * b['SNDK']['qty'] <= 8000 and sum(t['side'] == 'DIV' for t in T) >= 2
assert abs(sum(P['last_mark']['sleeves'].values()) - P['last_mark']['total']) < .01
P2, log2, err2, _ = fund.run(P); assert not log2 and P2['trades'] == T                                   # re-running a day changes nothing
n = [o('XLK', 'core', 3000, None, sig) for _ in range(12)]; f = [t['fee'] for t in fund.run(mk(n, sig))[0]['trades'] if t['side'] == 'BUY']; assert f == [0] * 10 + [1] * 2
m = fund.run(mk([o('NOPE', 'lab', 2000, 21, sig)], sig), lambda t: ([], []))[0]; assert not m['trades'] and not m['orders'] and 'cancelled' in ' '.join(m['last_mark']['warnings'])   # never filled without a price, never silent
live = json.load(open(fund.ROOT + '/portfolio.json')); assert fund.run(live)[1] == [] or live['last_mark']['asof'] < scan.ASOF   # nothing may fill on the signal day
F = dict(forecasts=[dict(made=sig, sleeve='main', kind='beats', tickers=['SNDK', 'DELL', 'MPC'], bench='XLK', p=.6), dict(made=sig, sleeve='lab', kind='up', tickers=['MU'], bench='SPY', p=.6)]); print(fund.score(F, P), F['forecasts'])
mb = mk([o('XLK', s, 1000, None, sig) for s in ('core', 'main') for _ in range(8)], sig); mb['books'] = dict(a=['core'], b=['main', 'lab']); assert all(t['fee'] == 0 for t in fund.run(mb)[0]['trades'] if t['side'] == 'BUY')   # free trades counted per book
sw = mk([o('XLK', 'main', 40000, None, sig)], sig); sw2 = fund.run(sw)[0]; sw2['orders'] = [dict(signal='2026-09-30', sleeve='main', ticker='XLK', side='SELL', reason='switch'), o('MPC', 'main', 20000, None, '2026-09-30')]; sw2['last_mark']['asof'] = '2026-09-30'
x = [t for t in fund.run(sw2)[0]['trades'] if t['side'] in ('BUY', 'SELL')]; assert [(t['side'], t['ticker']) for t in x] == [('BUY', 'XLK'), ('SELL', 'XLK'), ('BUY', 'MPC')] and x[1]['date'] == x[2]['date']   # sell funds the buy at the same open
print('ALL TESTS PASSED')
