"""Shadow lab: 16 rules x 3 holds (1, 5, 21 sessions) tested forward every day at no cost. Usage: shadow.py DATADIR [--write]
Appends today's picks to shadow_picks.csv BEFORE the next open, then scores every earlier row: buy next open, sell h sessions later, net of 0.12%.
Control = the equal-weight 600-stock universe stored the same day, i.e. the exact expected value of a random basket."""
import sys, csv, os, numpy as np, scan, signals, fund
FN = f'{fund.ROOT}/shadow_picks.csv'; COST = .0012
rows = list(csv.reader(open(FN)))[1:] if os.path.exists(FN) else []
if '--write' in sys.argv and not any(r[0] == scan.ASOF for r in rows):
    if not scan.before_open(): sys.exit('STOP: the next session already opened, picks would be look-ahead')
    F = scan.feats(); sc = signals.scores(F); assert len(sc['rev1']) > 400, 'universe too small, data problem'; new = [[scan.ASOF, 'UNIVERSE', ' '.join(sorted(sc['rev1']))]] + [[scan.ASOF, n, ' '.join(signals.top(sc, n))] for n in signals.NAMES]
    with open(FN, 'a', newline='') as h:
        w = csv.writer(h, lineterminator='\n')
        if not rows: w.writerow(['signal_date', 'rule', 'tickers'])
        w.writerows(new)
    rows += new; print('picks recorded for', scan.ASOF)
ix = {d: i for i, d in enumerate(scan.cal)}; op = {}; gone = set()
def ret(t, a, b):
    if t not in op: op[t] = {r[0]: r[1] for r in scan.B.get(t, [])}
    x, y = op[t].get(a), op[t].get(b)
    if not x or not y: gone.add(t); return np.nan
    return y / x - 1
days = sorted({r[0] for r in rows if r[0] in ix}); P = {(r[0], r[1]): r[2].split() for r in rows}; out = []
for h in (1, 5, 21):
    D = [d for d in days if ix[d] + 1 + h < len(scan.cal)]
    if not D: continue
    w = {d: (scan.cal[ix[d] + 1], scan.cal[ix[d] + 1 + h]) for d in D}; uni = {d: np.nanmean([ret(t, *w[d]) for t in P[d, 'UNIVERSE']]) for d in D}; x = {d: ret('XLK', *w[d]) for d in D}
    for n in signals.NAMES:
        g = [d for d in D if P.get((d, n))]; r = np.array([np.nanmean([ret(t, *w[d]) for t in P[d, n]]) - COST for d in g])
        if not len(g): continue
        e = r - np.array([uni[d] for d in g]) + COST; k = len(g) / h; t = e.mean() / e.std(ddof=1) * np.sqrt(k) if k >= 3 and e.std() else float('nan')   # overlapping days count once per h
        out.append((h, n, len(g), k, r.mean(), e.mean(), (r - np.array([x[d] for d in g])).mean(), t))
print(f'shadow days {len(days)}; independent periods = days / hold; 48 tests, so |t| must exceed about 3.2')
for h, n, d, k, r, e, x, t in sorted(out, key=lambda z: (z[0], -z[5])): print(f'h{h:<2} {n:16} days {d:3} periods {k:5.1f} net {r*1e4:+6.0f}bp vs universe {e*1e4:+6.0f} vs XLK {x*1e4:+6.0f} t {t:+.1f}')
if gone: print('no price for (check for delisting, do not ignore):', sorted(gone)[:20])
