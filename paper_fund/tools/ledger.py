"""The books and their tax, from the ledger alone. Needs no prices, so the engine and the page share the same rules."""
TAX = .25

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
