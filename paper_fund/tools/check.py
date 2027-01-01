"""Recompute cash from the trade ledger, mark holdings to the last close and verify cash + holdings = value.
Usage: check.py DATADIR.  Trade row: {id,date,sleeve,ticker,side:BUY|SELL|DIV|TAX,qty,price,fee,source,reason,exit_due}
price = fill INCLUDING 0.05% slippage. DIV/TAX: price = cash amount (positive), qty = 1."""
import sys, json, os
P = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'portfolio.json')))
B = json.load(open(sys.argv[1] + '/bars.json')); asof = B['SPY'][-1][0]; tot = 0; ok = True; months = {}
for s, cap in P['start_capital'].items():
    cash, pos = cap, {}
    for t in (t for t in P['trades'] if t['sleeve'] == s):
        q, px, fee = t['qty'], t['price'], t.get('fee', 0)
        sign = {'BUY': -1, 'SELL': 1, 'DIV': 1, 'TAX': -1}[t['side']]
        cash += sign * q * px - fee
        if t['side'] in ('BUY', 'SELL'): pos[t['ticker']] = pos.get(t['ticker'], 0) - sign * q
    for t, q in pos.items():
        if q < 0 or (q and (t not in B or B[t][-1][0] != asof)): ok = False; print('ERROR: bad quantity or no fresh price:', t, q)
    hold = sum(q * B[t][-1][4] for t, q in pos.items() if q and t in B); tot += cash + hold
    if cash < -0.01: ok = False; print('ERROR: negative cash in', s)
    print(f'{s:5} cash {cash:10.2f} + holdings {hold:10.2f} = {cash+hold:10.2f} ({(cash+hold)/cap*100-100:+.2f}%)', {t: q for t, q in pos.items() if q})
for t in P['trades']:
    if t['side'] in ('BUY', 'SELL'): months[t['date'][:7]] = months.get(t['date'][:7], 0) + 1
m = P['last_mark']
print(f'TOTAL {tot:.2f} at {asof}; trades per month {months} (fee $1 each after 10)')
if m['asof'] == asof and abs(m['total'] - tot) > .01: ok = False; print('ERROR: last_mark says', m['total'])
if P['benchmark_start']:
    for b in ('SPY', 'XLK'): print(b, f"{(B[b][-1][4] / P['benchmark_start'][b] - 1) * 100:+.2f}% price only, since {P['benchmark_start']['date']}; add dividends")
print('CHECK', 'OK' if ok else 'FAILED'); sys.exit(not ok)
